#!/usr/bin/env python3
"""
Multi-Agent Demo — AWS Bedrock AgentCore + S3 + Athena
Usage:
    python main.py                 # interactive REPL
    python main.py demo-s3         # run S3 agent standalone
    python main.py demo-athena     # run Athena agent standalone
    python main.py demo-multi      # run full multi-agent orchestration
"""

import sys

from agents.s3_agent import create_s3_agent
from agents.athena_agent import create_athena_agent
from agents.orchestrator import create_orchestrator


# ---------------------------------------------------------------------------
# Individual demos
# ---------------------------------------------------------------------------

def demo_s3_agent() -> None:
    print("\n" + "=" * 60)
    print("DEMO 1 — S3 Specialist Agent (standalone)")
    print("=" * 60)
    agent = create_s3_agent()
    result = agent(
        "List all objects in my S3 bucket. "
        "Group them by file extension and tell me how many of each type there are."
    )
    print(result)


def demo_athena_agent() -> None:
    print("\n" + "=" * 60)
    print("DEMO 2 — Athena Specialist Agent (standalone)")
    print("=" * 60)
    agent = create_athena_agent()
    result = agent(
        "List all available databases, then show me the tables in the default database "
        "and describe the schema of the first table you find."
    )
    print(result)


def demo_multi_agent() -> None:
    print("\n" + "=" * 60)
    print("DEMO 3 — Multi-Agent Orchestration")
    print("=" * 60)
    orchestrator = create_orchestrator()

    # This query deliberately requires BOTH agents:
    #   1. s3_agent discovers what CSV files are available
    #   2. athena_agent queries the data
    #   3. s3_agent writes the summary back to S3
    query = (
        "I need a full data pipeline:\n"
        "1. Check what CSV files are in the S3 bucket under the 'data/' prefix.\n"
        "2. Run an Athena query that counts the rows in any table that matches "
        "   those file names.\n"
        "3. Write a short summary report (plain text) back to S3 at "
        "   'reports/row_counts.txt'."
    )
    result = orchestrator(query)
    print(result)


# ---------------------------------------------------------------------------
# Interactive REPL
# ---------------------------------------------------------------------------

def interactive_mode() -> None:
    print("\n" + "=" * 60)
    print("Multi-Agent Data Assistant  (type 'quit' to exit)")
    print("=" * 60)
    print("Example questions:")
    print("  • List all Parquet files in the data/ prefix of my bucket")
    print("  • Show me the tables in the sales database")
    print("  • What are the top 5 customers by revenue in the orders table?")
    print("  • Read the file data/config.json from S3")
    print()

    orchestrator = create_orchestrator()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        result = orchestrator(user_input)
        print(f"\nAssistant: {result}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "interactive"
    dispatch = {
        "demo-s3": demo_s3_agent,
        "demo-athena": demo_athena_agent,
        "demo-multi": demo_multi_agent,
        "interactive": interactive_mode,
    }
    fn = dispatch.get(mode)
    if fn is None:
        print(f"Unknown mode '{mode}'. Choose: {', '.join(dispatch)}")
        sys.exit(1)
    fn()
