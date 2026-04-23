# Multi-Agent System with AWS Bedrock AgentCore, S3 & Athena

A complete, runnable tutorial that teaches you how to build multi-agent AI
systems using **AWS Bedrock AgentCore** (powered by the open-source
[strands-agents](https://github.com/strands-agents/sdk-python) SDK).

---

## What You Will Learn

| Concept | Where it appears |
|---------|-----------------|
| Creating a tool with `@tool` | `tools/s3_tools.py`, `tools/athena_tools.py` |
| Building a specialist agent | `agents/s3_agent.py`, `agents/athena_agent.py` |
| Wiring agents into a hierarchy | `agents/orchestrator.py` |
| Running agents standalone and composed | `main.py` |

---

## Architecture

```
User
 │
 ▼
Orchestrator Agent  (Claude via Bedrock)
 │                   ─ decides which sub-agent to call
 ├─► S3 Agent        ─ list / read / write S3 objects
 │       tools: list_s3_objects, read_s3_object,
 │               write_s3_object, get_s3_object_metadata
 │
 └─► Athena Agent    ─ SQL analytics on S3 data
         tools: run_athena_query, list_athena_databases,
                 list_athena_tables, describe_athena_table
```

The orchestrator never touches AWS APIs directly.  It routes work to the
right specialist, then synthesises their responses into a single answer.

---

## Prerequisites

### 1 — AWS Credentials

```bash
# Option A: environment variables
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_REGION=us-east-1

# Option B: AWS CLI profile (recommended)
aws configure
```

### 2 — Bedrock Model Access

In the AWS Console go to **Amazon Bedrock → Model access** and enable:

- `Anthropic Claude 3.5 Sonnet v2`  (model ID used by default)

### 3 — Python Environment

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4 — Environment Variables

```bash
export S3_BUCKET_NAME=your-data-bucket
export ATHENA_DATABASE=default
export ATHENA_OUTPUT_BUCKET=your-athena-results-bucket
export ATHENA_OUTPUT_PREFIX=athena-results/
```

---

## Project Structure

```
bedrock-multi-agent/
├── config.py                  # Centralised AWS / model settings
├── requirements.txt
│
├── tools/
│   ├── s3_tools.py            # @tool functions wrapping boto3 S3
│   └── athena_tools.py        # @tool functions wrapping boto3 Athena
│
├── agents/
│   ├── s3_agent.py            # Specialist: S3 storage
│   ├── athena_agent.py        # Specialist: SQL analytics
│   └── orchestrator.py        # Coordinator: routes to sub-agents
│
└── main.py                    # Runnable demos + interactive REPL
```

---

## Core Concepts Explained

### 1. Tools (`@tool`)

A **tool** is a Python function that an agent can call.  The `@tool`
decorator reads the function's **type hints** for the parameter schema and
its **docstring** for the description it shows to the model.

```python
# tools/s3_tools.py
from strands import tool

@tool
def list_s3_objects(bucket: str, prefix: str = "") -> dict:
    """List objects in an S3 bucket, optionally filtered by a key prefix.

    Args:
        bucket: S3 bucket name.
        prefix: Key prefix to filter results (e.g. "data/csv/").

    Returns:
        Dict with keys: bucket, prefix, objects (list of keys), count.
    """
    s3 = boto3.client("s3")
    paginator = s3.get_paginator("list_objects_v2")
    keys = []
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        keys.extend(obj["Key"] for obj in page.get("Contents", []))
    return {"bucket": bucket, "objects": keys, "count": len(keys)}
```

**Rules of thumb for tools:**
- Keep each tool focused on one action.
- Return a plain `dict` — the agent reads it as structured output.
- Use clear docstrings: the model reasons about tools using them.
- Use type hints: they become the JSON schema the model fills in.

---

### 2. Specialist Agents

A specialist agent has:
- A **model** (Claude on Bedrock)
- A **list of tools** it is allowed to use
- A **system prompt** that defines its role and constraints

```python
# agents/s3_agent.py
from strands import Agent
from strands.models import BedrockModel

def create_s3_agent() -> Agent:
    return Agent(
        model=BedrockModel(
            model_id="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            region_name="us-east-1",
        ),
        tools=[list_s3_objects, read_s3_object, write_s3_object, get_s3_object_metadata],
        system_prompt="You are an S3 Data Agent ...",
    )
```

Invoke it like a function:

```python
agent = create_s3_agent()
result = agent("List all CSV files in the data/ prefix")
print(result)
```

The agent will:
1. Decide it needs to call `list_s3_objects` with `prefix="data/"`.
2. Filter the results for `.csv` keys.
3. Return a natural-language answer with the list.

---

### 3. Multi-Agent Orchestration

The key insight: **an Agent can be passed as a tool to another Agent**.

strands-agents detects that the object in the `tools` list is an `Agent`
and automatically creates a tool whose description comes from that agent's
system prompt.

```python
# agents/orchestrator.py
from strands import Agent

def create_orchestrator() -> Agent:
    s3_agent     = create_s3_agent()
    athena_agent = create_athena_agent()

    return Agent(
        model=BedrockModel(...),
        tools=[s3_agent, athena_agent],   # <-- agents as tools
        system_prompt="""You are a Data Orchestration Agent.
Call s3_agent for storage tasks and athena_agent for SQL tasks.""",
    )
```

When the orchestrator receives a question like
*"What is the average revenue per region in the sales table?"* it will:

1. Recognise this is an analytics question.
2. Call `athena_agent` with the question as its prompt.
3. `athena_agent` calls `list_athena_tables`, `describe_athena_table`,
   then `run_athena_query` to write and execute the SQL.
4. The orchestrator receives the result and returns the answer to the user.

---

### 4. Multi-Step Pipelines

For tasks that cross domains, the orchestrator chains calls automatically:

```
User: "Read the schema from s3://my-bucket/schema.json and create
       an Athena table, then count the rows."

Orchestrator:
  1. → s3_agent: "Read s3://my-bucket/schema.json"
     ← {content: '{"columns": [...]}'}
  2. → athena_agent: "Create a table with this schema: ... then COUNT(*)"
     ← {rows: [{"count": 1_234_567}]}
  3. Final answer: "The table has 1,234,567 rows."
```

---

## Running the Examples

```bash
# Interactive REPL — talk to the orchestrator
python main.py

# S3 agent standalone
python main.py demo-s3

# Athena agent standalone
python main.py demo-athena

# Full multi-agent pipeline
python main.py demo-multi
```

---

## IAM Permissions Required

Attach a policy with at least these permissions to the role or user that
runs this code:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::your-data-bucket",
        "arn:aws:s3:::your-data-bucket/*",
        "arn:aws:s3:::your-athena-results-bucket",
        "arn:aws:s3:::your-athena-results-bucket/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "athena:StartQueryExecution",
        "athena:GetQueryExecution",
        "athena:GetQueryResults",
        "athena:ListDatabases",
        "athena:ListTableMetadata",
        "athena:GetTableMetadata"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["glue:GetDatabase", "glue:GetTable", "glue:GetTables"],
      "Resource": "*"
    }
  ]
}
```

---

## Key Design Patterns

### Pattern 1 — Single Responsibility per Agent
Each specialist agent does exactly one thing well.  The orchestrator does
not know how S3 or Athena work — it just routes.

### Pattern 2 — Describe-then-Act
The Athena agent always calls `list_athena_tables` and
`describe_athena_table` before writing a query.  This prevents hallucinated
column names.

### Pattern 3 — Limit First, Refine Later
All exploratory queries use `LIMIT 100`.  If the user needs more, a follow-up
query can remove the limit.

### Pattern 4 — Structured Tool Outputs
Tools return plain dicts, not strings.  The model can reason about structured
data far more reliably than it can parse embedded text.

---

## Extending the System

Add a new specialist agent in three steps:

1. **Write tools** in `tools/my_tools.py` using `@tool`.
2. **Create the agent** in `agents/my_agent.py` with `create_my_agent()`.
3. **Register it** in `agents/orchestrator.py` by adding it to `tools=[...]`.

The orchestrator's system prompt should be updated to describe the new
agent's capabilities so the model knows when to use it.
