"""
S3 Tools — low-level tool functions used by the S3 specialist agent.

Each function is decorated with @tool so strands-agents can discover its
name, description (from the docstring), and parameter schema (from type hints).
"""

import boto3
from strands import tool
from config import AWS_REGION, S3_BUCKET_NAME

_s3 = boto3.client("s3", region_name=AWS_REGION)


@tool
def list_s3_objects(bucket: str = S3_BUCKET_NAME, prefix: str = "") -> dict:
    """List objects in an S3 bucket, optionally filtered by a key prefix.

    Args:
        bucket: S3 bucket name.
        prefix: Key prefix to filter results (e.g. "data/csv/").

    Returns:
        Dict with keys: bucket, prefix, objects (list of keys), count.
    """
    paginator = _s3.get_paginator("list_objects_v2")
    keys = []
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        keys.extend(obj["Key"] for obj in page.get("Contents", []))
    return {"bucket": bucket, "prefix": prefix, "objects": keys, "count": len(keys)}


@tool
def read_s3_object(bucket: str, key: str) -> dict:
    """Read the text content of an S3 object.

    Args:
        bucket: S3 bucket name.
        key: Full object key (path inside the bucket).

    Returns:
        Dict with keys: bucket, key, content, content_type, size_bytes.
    """
    resp = _s3.get_object(Bucket=bucket, Key=key)
    content = resp["Body"].read().decode("utf-8")
    return {
        "bucket": bucket,
        "key": key,
        "content": content,
        "content_type": resp.get("ContentType", "unknown"),
        "size_bytes": resp["ContentLength"],
    }


@tool
def write_s3_object(
    bucket: str, key: str, content: str, content_type: str = "text/plain"
) -> dict:
    """Write text content to an S3 object, creating or overwriting it.

    Args:
        bucket: S3 bucket name.
        key: Full object key (path inside the bucket).
        content: String content to store.
        content_type: MIME type, e.g. "text/csv" or "application/json".

    Returns:
        Dict confirming the write with keys: success, bucket, key, bytes_written.
    """
    body = content.encode("utf-8")
    _s3.put_object(Bucket=bucket, Key=key, Body=body, ContentType=content_type)
    return {
        "success": True,
        "bucket": bucket,
        "key": key,
        "bytes_written": len(body),
    }


@tool
def get_s3_object_metadata(bucket: str, key: str) -> dict:
    """Return metadata for an S3 object without downloading its body.

    Args:
        bucket: S3 bucket name.
        key: Full object key.

    Returns:
        Dict with size_bytes, last_modified, content_type, and any custom metadata.
    """
    resp = _s3.head_object(Bucket=bucket, Key=key)
    return {
        "bucket": bucket,
        "key": key,
        "size_bytes": resp["ContentLength"],
        "last_modified": str(resp["LastModified"]),
        "content_type": resp.get("ContentType", "unknown"),
        "custom_metadata": resp.get("Metadata", {}),
    }
