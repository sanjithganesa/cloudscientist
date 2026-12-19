from datetime import datetime

from app.agents.investigator import InvestigatorAgent
from app.models.evidence import Evidence
from app.models.incident import Incident


def create_incident():
    return Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        ended_at=datetime(2026, 9, 22, 10, 45),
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
        description="Payment API experiencing elevated latency and errors.",
    )


def create_evidence():
    return [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 25),
            metric="database_connections",
            value=300,
            description="Database connections increased before incident.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch Logs",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="application_error",
            value="Unable to acquire database connection",
            description="Application failed to acquire a database connection.",
        ),
        Evidence(
            evidence_id="E3",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 50),
            metric="database_cpu",
            value=42,
            description="Database CPU utilization returned to normal.",
        ),
    ]


def test_investigator_generates_evidence_timeline():
    incident = create_incident()
    evidence = create_evidence()

    agent = InvestigatorAgent()

    result = agent.investigate(
        incident=incident,
        evidence=evidence,
    )

    timeline = result.evidence_timeline

    assert len(timeline.items) == 3

    timestamps = [
        item.evidence.timestamp
        for item in timeline.items
    ]
    assert timestamps == sorted(timestamps)

    phases = [
        item.phase
        for item in timeline.items
    ]
    assert phases == [
        "before_incident",
        "during_incident",
        "after_incident",
    ]

    minutes = [
        item.minutes_from_incident_start
        for item in timeline.items
    ]
    assert minutes == [-5.0, 2.0, 20.0]

    evidence_ids = [
        item.evidence.evidence_id
        for item in timeline.items
    ]
    assert evidence_ids == ["E1", "E2", "E3"]
