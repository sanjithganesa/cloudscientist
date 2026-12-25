import boto3

from app.core.config import AWS_REGION
from app.core.llm import LLMClient


class BedrockLLM(LLMClient):
    def __init__(
        self,
        model_id: str,
        region_name: str = AWS_REGION,
    ):
        if not model_id or not model_id.strip():
            raise ValueError("BEDROCK_MODEL_ID must be configured.")

        if not region_name or not region_name.strip():
            raise ValueError("AWS_REGION must be configured.")

        self.model_id = model_id.strip()

        # Uses the standard AWS credential provider chain:
        # AWS profile, environment credentials, or an AWS runtime role.
        session = boto3.Session(region_name=region_name.strip())

        self.client = session.client("bedrock-runtime")

    def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        output_schema=None,
    ):
        response = self.client.converse(
            modelId=self.model_id,
            messages=[
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ],
            inferenceConfig={
                "maxTokens": max_tokens,
                "temperature": 0,
            },
        )

        text = response["output"]["message"]["content"][0]["text"]

        return {
            "text": text,
            "input_tokens": response["usage"]["inputTokens"],
            "output_tokens": response["usage"]["outputTokens"],
            "total_tokens": response["usage"]["totalTokens"],
            "latency_ms": response["metrics"]["latencyMs"],
        }