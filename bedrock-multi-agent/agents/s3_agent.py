"""
S3 Specialist Agent

Knows only about S3: listing, reading, writing, and inspecting objects.
The orchestrator delegates all storage tasks here.
"""

from strands import Agent
from strands.models import BedrockModel
from tools.s3_tools import (
    list_s3_objects,
    read_s3_object,
    write_s3_object,
    get_s3_object_metadata,
)
from config import DEFAULT_MODEL_ID, AWS_REGION

_SYSTEM_PROMPT = """You are an S3 Data Agent — a specialist in Amazon S3 storage.

Capabilities:
- list_s3_objects  : list keys in a bucket, optionally filtered by prefix
- read_s3_object   : download and return the text content of an object
- write_s3_object  : create or overwrite an object with text content
- get_s3_object_metadata : inspect size, type, and tags without downloading

Guidelines:
- Confirm bucket and key before every write operation.
- When listing, summarise the object types you see (CSV, JSON, Parquet, …).
- When reading structured files (CSV / JSON), briefly describe their shape.
- Always report sizes in human-readable form (KB / MB)."""


def create_s3_agent() -> Agent:
    """Build and return a configured S3 specialist agent."""
    return Agent(
        model=BedrockModel(model_id=DEFAULT_MODEL_ID, region_name=AWS_REGION),
        tools=[
            list_s3_objects,
            read_s3_object,
            write_s3_object,
            get_s3_object_metadata,
        ],
        system_prompt=_SYSTEM_PROMPT,
    )
