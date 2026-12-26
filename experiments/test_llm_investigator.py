import json

import pytest

from app.agents.llm_investigator import LLMInvestigator
from app.models.evidence import Evidence
from app.models.incident import Incident
from app.rag.models import (
    KnowledgeDocument,
    RetrievedDocument,
)


class MockLLM:

    def generate(
        self,
        prompt,
        max_tokens=1000,
        output_schema=None,
    ):
        return {
            "text": json.dumps(
                {
                    "hypotheses": [
                        {
                            "hypothesis_id": "H1",
                            "title": "Database Connection Pool Exhaustion",
                            "explanation": (
                                "High database connection usage combined "
                                "with connection acquisition failures "
                                "supports connection pool exhaustion."
                            ),
                            "supporting_evidence": [
                                "E1",
                                "E3",
                            ],
                            "contradicting_evidence": [
                                "E2",
                            ],
                            "missing_evidence": [
                                "Configured database pool size",
                            ],
                        },
                        {
                            "hypothesis_id": "H2",
                            "title": "Database CPU Saturation",
                            "explanation": (
                                "Database resource pressure could cause "
                                "query failures and increased latency."
                            ),
                            "supporting_evidence": [
                                "E2",
                            ],
                            "contradicting_evidence": [
                                "E1",
                            ],
                            "missing_evidence": [
                                "Database CPU utilization over time",
                            ],
                        },
                        {
                            "hypothesis_id": "H3",
                            "title": "Deployment-Induced Configuration Error",
                            "explanation": (
                                "A recent deployment could have introduced "
                                "a configuration problem affecting database "
                                "connections."
                            ),
                            "supporting_evidence": [
                                "E4",
                            ],
                            "contradicting_evidence": [],
                            "missing_evidence": [
                                "Configuration diff between versions",
                            ],
                        },
                    ]
                }
            ),
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "latency_ms": 0,
        }


def create_incident():
    return Incident(
        incident_id="TEST-001",
        service="payment-api",
        severity="HIGH",
        started_at="2026-09-22T10:30:00",
        symptoms=[
            "API latency increased",
            "HTTP 500 errors increased",
            "Database connections increased",
        ],
        affected_services=[
            "payment-api",
            "orders-api",
            "postgres-db",
        ],
        description=(
            "Payment API experiencing elevated latency "
            "and errors."
        ),
    )


def create_evidence():
    return [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp="2026-09-22T10:32:00",
            metric="database_connections",
            value=495,
            description=(
                "Database connection pool usage is extremely high."
            ),
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="metrics",
            timestamp="2026-09-22T10:32:00",
            metric="database_cpu",
            value=42,
            description=(
                "Database CPU utilization is moderate."
            ),
            strength="strong",
        ),
        Evidence(
            evidence_id="E3",
            source="logs",
            timestamp="2026-09-22T10:32:00",
            metric="application_error",
            value="Unable to acquire database connection",
            description=(
                "Application failed to acquire database connection."
            ),
            strength="strong",
        ),
        Evidence(
            evidence_id="E4",
            source="deployment",
            timestamp="2026-09-22T10:25:00",
            metric="deployment",
            value="v42",
            description=(
                "Application deployment v42 occurred shortly "
                "before the incident."
            ),
            strength="weak",
        ),
    ]


def create_knowledge():
    document = KnowledgeDocument(
        document_id="HIST-001",
        document_type="historical_incident",
        title="Database Connection Pool Exhaustion",
        content=(
            "Database connection pool exhaustion can cause "
            "applications to fail when acquiring connections."
        ),
    )

    return [
        RetrievedDocument(
            document=document,
            score=0.9,
        )
    ]


def test_llm_investigator_returns_three_hypotheses():

    investigator = LLMInvestigator(
        llm_client=MockLLM()
    )

    hypotheses = investigator.investigate(
        incident=create_incident(),
        evidence=create_evidence(),
        retrieved_knowledge=create_knowledge(),
    )

    assert len(hypotheses) == 3

    assert hypotheses[0].hypothesis_id == "H1"
    assert hypotheses[1].hypothesis_id == "H2"
    assert hypotheses[2].hypothesis_id == "H3"

    # Verify the LLM is returning evidence IDs,
    # not evidence descriptions.
    assert hypotheses[0].supporting_evidence == [
        "E1",
        "E3",
    ]

    assert hypotheses[0].contradicting_evidence == [
        "E2",
    ]


def test_llm_investigator_uses_valid_evidence_ids():

    evidence = create_evidence()

    investigator = LLMInvestigator(
        llm_client=MockLLM()
    )

    hypotheses = investigator.investigate(
        incident=create_incident(),
        evidence=evidence,
        retrieved_knowledge=create_knowledge(),
    )

    valid_ids = {
        item.evidence_id
        for item in evidence
    }

    for hypothesis in hypotheses:

        assert set(
            hypothesis.supporting_evidence
        ).issubset(valid_ids)

        assert set(
            hypothesis.contradicting_evidence
        ).issubset(valid_ids)


def test_llm_investigator_rejects_unknown_evidence_id():

    class InvalidMockLLM:

        def generate(
            self,
            prompt,
            max_tokens=1000,
            output_schema=None,
        ):
            return {
                "text": json.dumps(
                    {
                        "hypotheses": [
                            {
                                "hypothesis_id": "H1",
                                "title": "Test hypothesis",
                                "explanation": "Test explanation",
                                "supporting_evidence": [
                                    "E99"
                                ],
                                "contradicting_evidence": [],
                                "missing_evidence": [],
                            },
                            {
                                "hypothesis_id": "H2",
                                "title": "Test hypothesis 2",
                                "explanation": "Test explanation",
                                "supporting_evidence": [],
                                "contradicting_evidence": [],
                                "missing_evidence": [],
                            },
                            {
                                "hypothesis_id": "H3",
                                "title": "Test hypothesis 3",
                                "explanation": "Test explanation",
                                "supporting_evidence": [],
                                "contradicting_evidence": [],
                                "missing_evidence": [],
                            },
                        ]
                    }
                ),
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "latency_ms": 0,
            }

    investigator = LLMInvestigator(
        llm_client=InvalidMockLLM()
    )

    with pytest.raises(
        ValueError,
        match="unknown supporting evidence ID: E99",
    ):
        investigator.investigate(
            incident=create_incident(),
            evidence=create_evidence(),
            retrieved_knowledge=create_knowledge(),
        )