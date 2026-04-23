import os

# AWS
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# Bedrock model — cross-region inference profile for higher availability
DEFAULT_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID",
    "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
)

# S3
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "your-data-bucket")
S3_PREFIX = os.getenv("S3_PREFIX", "data/")

# Athena
ATHENA_DATABASE = os.getenv("ATHENA_DATABASE", "default")
ATHENA_OUTPUT_BUCKET = os.getenv("ATHENA_OUTPUT_BUCKET", "your-athena-results-bucket")
ATHENA_OUTPUT_PREFIX = os.getenv("ATHENA_OUTPUT_PREFIX", "athena-results/")
