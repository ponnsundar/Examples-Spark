"""
Athena Tools — low-level tool functions used by the Athena specialist agent.

Query execution is synchronous from the caller's perspective: we poll Athena
until the query finishes, then return results in a simple dict structure.
"""

import time
import boto3
from strands import tool
from config import AWS_REGION, ATHENA_DATABASE, ATHENA_OUTPUT_BUCKET, ATHENA_OUTPUT_PREFIX

_athena = boto3.client("athena", region_name=AWS_REGION)
_OUTPUT_LOCATION = f"s3://{ATHENA_OUTPUT_BUCKET}/{ATHENA_OUTPUT_PREFIX}"
_POLL_INTERVAL_SEC = 1


def _wait_for_query(execution_id: str) -> dict:
    """Poll until a query finishes and return its final status dict."""
    while True:
        status = _athena.get_query_execution(QueryExecutionId=execution_id)
        state = status["QueryExecution"]["Status"]["State"]
        if state not in ("RUNNING", "QUEUED"):
            return status
        time.sleep(_POLL_INTERVAL_SEC)


@tool
def run_athena_query(query: str, database: str = ATHENA_DATABASE) -> dict:
    """Execute a SQL query against data in S3 using Amazon Athena.

    The function blocks until the query completes and returns all result rows.
    Use a LIMIT clause for large tables to keep response sizes manageable.

    Args:
        query: Standard SQL query string.
        database: Glue/Athena database to run the query against.

    Returns:
        Dict with: success, query_execution_id, columns, rows (list of dicts),
        row_count. On failure: success=False plus an error message.
    """
    resp = _athena.start_query_execution(
        QueryString=query,
        QueryExecutionContext={"Database": database},
        ResultConfiguration={"OutputLocation": _OUTPUT_LOCATION},
    )
    execution_id = resp["QueryExecutionId"]

    status = _wait_for_query(execution_id)
    state = status["QueryExecution"]["Status"]["State"]

    if state != "SUCCEEDED":
        reason = status["QueryExecution"]["Status"].get("StateChangeReason", "unknown")
        return {"success": False, "state": state, "error": reason,
                "query_execution_id": execution_id}

    results = _athena.get_query_results(QueryExecutionId=execution_id)
    raw_rows = results["ResultSet"]["Rows"]

    if not raw_rows:
        return {"success": True, "query_execution_id": execution_id,
                "columns": [], "rows": [], "row_count": 0}

    columns = [col["VarCharValue"] for col in raw_rows[0]["Data"]]
    rows = [
        {col: cell.get("VarCharValue") for col, cell in zip(columns, row["Data"])}
        for row in raw_rows[1:]
    ]
    return {
        "success": True,
        "query_execution_id": execution_id,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
    }


@tool
def list_athena_databases() -> dict:
    """List all Glue/Athena databases in the AWS account.

    Returns:
        Dict with keys: databases (list of names), count.
    """
    resp = _athena.list_databases(CatalogName="AwsDataCatalog")
    names = [db["Name"] for db in resp.get("DatabaseList", [])]
    return {"databases": names, "count": len(names)}


@tool
def list_athena_tables(database: str = ATHENA_DATABASE) -> dict:
    """List all tables inside a specific Athena/Glue database.

    Args:
        database: Database name to inspect.

    Returns:
        Dict with database name, tables (list of {name, type}), count.
    """
    resp = _athena.list_table_metadata(
        CatalogName="AwsDataCatalog", DatabaseName=database
    )
    tables = [
        {"name": t["Name"], "type": t.get("TableType", "unknown")}
        for t in resp.get("TableMetadataList", [])
    ]
    return {"database": database, "tables": tables, "count": len(tables)}


@tool
def describe_athena_table(database: str, table: str) -> dict:
    """Retrieve the full schema for an Athena table, including partition keys.

    Args:
        database: Database name.
        table: Table name.

    Returns:
        Dict with columns, partition_keys, and table_type.
    """
    resp = _athena.get_table_metadata(
        CatalogName="AwsDataCatalog", DatabaseName=database, TableName=table
    )
    meta = resp["TableMetadata"]
    return {
        "database": database,
        "table": table,
        "table_type": meta.get("TableType", "unknown"),
        "columns": [
            {"name": c["Name"], "type": c["Type"], "comment": c.get("Comment", "")}
            for c in meta.get("Columns", [])
        ],
        "partition_keys": [
            {"name": p["Name"], "type": p["Type"]}
            for p in meta.get("PartitionKeys", [])
        ],
    }
