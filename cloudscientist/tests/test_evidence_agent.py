from datetime import datetime

from app.agents.evidence_agent import EvidenceAgent
from app.models.incident import Incident


def test_evidence_agent_collects_evidence():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026,
            9,
            22,
            10,
            30,
        ),
        symptoms=[
            "API latency increased",
            "HTTP 500 errors increased",
            "database connections increased",
        ],
        affected_services=[
            "payment-api",
            "orders-api",
            "postgres-db",
        ],
        description=(
            "Payment API experiencing "
            "elevated latency and errors."
        ),
    )

    agent = EvidenceAgent()

    evidence = agent.collect(incident)

    assert len(evidence) == 4


def test_evidence_sources():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026,
            9,
            22,
            10,
            30,
        ),
        symptoms=[
            "API latency increased",
        ],
        affected_services=[
            "payment-api",
        ],
        description="Test incident.",
    )

    agent = EvidenceAgent()

    evidence = agent.collect(incident)

    sources = [
        item.source
        for item in evidence
    ]

    assert "CloudWatch" in sources

    assert "CloudWatch Logs" in sources

    assert "Deployment System" in sources