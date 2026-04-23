"""
Orchestrator Agent — the top-level agent in the multi-agent hierarchy.

It has no direct access to AWS APIs.  Instead it calls the S3 and Athena
specialist agents as tools, letting each handle its own domain.

Architecture:

    User ──► Orchestrator
                ├── s3_agent    (list / read / write S3 objects)
                └── athena_agent (run SQL queries via Athena)

When you pass an Agent instance inside the tools list, strands-agents
automatically exposes it as a callable tool whose description comes from
the agent's system prompt summary.
"""

from strands import Agent
from strands.models import BedrockModel
from agents.s3_agent import create_s3_agent
from agents.athena_agent import create_athena_agent
from config import DEFAULT_MODEL_ID, AWS_REGION

_SYSTEM_PROMPT = """You are a Data Orchestration Agent that answers complex data questions by coordinating two specialist sub-agents.

Sub-agents available to you:
1. s3_agent    — handles all Amazon S3 storage operations
2. athena_agent — handles all SQL analytics via Amazon Athena

Decision rules:
- Storage questions (what files exist? read/write a file) → delegate to s3_agent
- Analytics questions (SQL queries, schema exploration, aggregations) → delegate to athena_agent
- Complex questions that mix storage + analytics → call both in the right order:
    a. Use s3_agent to discover or stage the data.
    b. Use athena_agent to query it.
    c. Optionally use s3_agent to write results back to S3.

Always:
- Explain which sub-agent you are calling and why.
- Synthesise the sub-agents' responses into a single, clear answer for the user.
- If a sub-agent returns an error, diagnose the root cause and suggest a fix."""


def create_orchestrator() -> Agent:
    """Build the multi-agent orchestrator wiring S3 and Athena sub-agents."""
    s3_agent = create_s3_agent()
    athena_agent = create_athena_agent()

    return Agent(
        model=BedrockModel(model_id=DEFAULT_MODEL_ID, region_name=AWS_REGION),
        # Passing Agent objects directly turns them into callable tools
        tools=[s3_agent, athena_agent],
        system_prompt=_SYSTEM_PROMPT,
    )
