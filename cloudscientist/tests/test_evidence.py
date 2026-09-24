from datetime import datetime

from app.models.evidence import Evidence


def test_evidence_creation():

    evidence = Evidence(
        evidence_id="E1",
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="database_connections",
        value=495,
        description="Database connections increased from 50 to 495.",
    )

    assert evidence.evidence_id == "E1"
    assert evidence.source == "CloudWatch"
    assert evidence.metric == "database_connections"
    assert evidence.value == 495


def test_evidence_accepts_string_value():

    evidence = Evidence(
        evidence_id="E3",
        source="CloudWatch Logs",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="application_error",
        value="Unable to acquire database connection",
        description="Application failed to acquire a database connection.",
    )

    assert evidence.evidence_id == "E3"
    assert evidence.value == "Unable to acquire database connection"