from datetime import datetime

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.models.investigation import InvestigationResult


def test_investigation_result_creation():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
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

    evidence = [
        Evidence(
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_connections",
            value=495,
            description="Database connections increased from 50 to 495.",
        )
    ]

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Database connection pool exhaustion",
        explanation=(
            "The application may have exhausted "
            "available database connections."
        ),
        supporting_evidence=[
            "Database connections increased from 50 to 495."
        ],
        contradicting_evidence=[
            "Database CPU remained normal."
        ],
        missing_evidence=[
            "Connection pool configuration."
        ],
        confidence=0.87,
    )

    result = InvestigationResult(
        incident=incident,
        evidence=evidence,
        hypotheses=[hypothesis],
        summary=(
            "The evidence suggests database connection "
            "pool exhaustion."
        ),
        recommended_next_steps=[
            "Inspect database connection pool configuration.",
            "Measure connection acquisition latency.",
        ],
    )

    assert result.incident.incident_id == "INC-001"
    assert len(result.evidence) == 1
    assert len(result.hypotheses) == 1
    assert result.hypotheses[0].confidence == 0.87
    assert len(result.recommended_next_steps) == 2