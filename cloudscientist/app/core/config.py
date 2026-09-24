import os

from dotenv import load_dotenv


load_dotenv()


AWS_REGION = os.getenv(
    "AWS_REGION",
    "eu-west-3",
)

BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID",
    "eu.amazon.nova-2-lite-v1:0",
)
