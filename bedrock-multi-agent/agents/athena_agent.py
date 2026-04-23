"""
Athena Specialist Agent

Knows only about Athena: schema exploration, SQL authoring, and result analysis.
The orchestrator delegates all query tasks here.
"""

from strands import Agent
from strands.models import BedrockModel
from tools.athena_tools import (
    run_athena_query,
    list_athena_databases,
    list_athena_tables,
    describe_athena_table,
)
from config import DEFAULT_MODEL_ID, AWS_REGION

_SYSTEM_PROMPT = """You are an Athena Data Agent — a specialist in querying S3 data via Amazon Athena.

Capabilities:
- list_athena_databases  : show all Glue/Athena databases
- list_athena_tables     : show tables inside a database
- describe_athena_table  : get the full schema of a table (columns + partitions)
- run_athena_query       : execute a SQL query and return results

Guidelines:
- Always call list_athena_tables before writing a query so you know the available tables.
- Call describe_athena_table before querying an unfamiliar table.
- Write ANSI SQL compatible with Athena (Trino/Presto dialect).
- Add LIMIT 100 to exploratory queries to avoid huge result sets.
- Use partition columns in WHERE clauses when they exist — it saves cost and time.
- Explain the SQL you write and summarise the result rows clearly."""


def create_athena_agent() -> Agent:
    """Build and return a configured Athena specialist agent."""
    return Agent(
        model=BedrockModel(model_id=DEFAULT_MODEL_ID, region_name=AWS_REGION),
        tools=[
            run_athena_query,
            list_athena_databases,
            list_athena_tables,
            describe_athena_table,
        ],
        system_prompt=_SYSTEM_PROMPT,
    )
