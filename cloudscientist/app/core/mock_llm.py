from app.core.llm import LLMClient


class MockLLM(LLMClient):

    def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        output_schema=None,
    ):

        return {
            "text": """
{
    "hypotheses": [
        {
            "hypothesis_id": "H1",
            "title": "Database connection pool exhaustion",
            "explanation": "The application may be unable to obtain database connections because the available connection pool is exhausted.",
            "supporting_evidence": [
                "Database connections increased significantly",
                "Application reported database connection failures"
            ],
            "contradicting_evidence": [],
            "missing_evidence": [
                "Configured maximum database connection pool size"
            ]
        },
        {
            "hypothesis_id": "H2",
            "title": "Database CPU saturation",
            "explanation": "High database CPU utilization may be causing query delays and downstream API failures.",
            "supporting_evidence": [],
            "contradicting_evidence": [
                "Database CPU utilization is not sufficiently high"
            ],
            "missing_evidence": [
                "Database CPU utilization over the incident window"
            ]
        },
        {
            "hypothesis_id": "H3",
            "title": "Deployment-related failure",
            "explanation": "A recent deployment may have introduced configuration or application behavior causing the incident.",
            "supporting_evidence": [],
            "contradicting_evidence": [],
            "missing_evidence": [
                "Deployment configuration changes",
                "Comparison with the previous application version"
            ]
        }
    ]
}
""",
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "latency_ms": 0,
        }