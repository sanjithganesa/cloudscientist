import os

from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "eu-west-3").strip()

# No default model ID: each customer must configure their own model.
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "").strip()

BEDROCK_ENABLED = bool(BEDROCK_MODEL_ID)