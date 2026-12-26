from datetime import datetime

from app.agents.collectors.logs_collector import LogsCollector
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


def make_incident(description, symptoms=None, profile=None, scenario=None):
    return Incident(
        incident_id="TEST-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 12, 18, 10, 0),
        symptoms=symptoms or [],
        affected_services=["payment-api", "postgres-db"],
        description=description,
        evidence_profile=profile or {},
        scenario=scenario,
    )


def test_explicit_connection_failure_generates_observed_evidence():
    incident = make_incident(
        description=(
            "Requests cannot acquire database connections "
            "although database CPU utilization is low."
        ),
        symptoms=["connection acquisition failures"],
        profile={
            "database_connections": 495,
            "database_cpu": 35,
        },
    )

    evidence = LogsCollector().collect(incident)

    assert len(evidence) == 1

    item = evidence[0]

    assert item.source == "Incident Report"
    assert item.metric == "application_symptom"
    assert "database connection" in item.description.lower()
    assert item.strength == "moderate"


def test_vague_description_does_not_generate_log_evidence():
    incident = make_incident(
        description="Payment API experiencing elevated latency.",
        symptoms=["API latency increased"],
        profile={"database_connections": 120},
    )

    evidence = LogsCollector().collect(incident)

    assert evidence == []


def test_explicit_application_error_takes_precedence():
    incident = make_incident(
        description="Requests cannot acquire database connections.",
        symptoms=["connection acquisition failures"],
        profile={
            "application_error": "Unable to acquire database connection",
        },
    )

    evidence = LogsCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].source == "CloudWatch Logs"
    assert evidence[0].metric == "application_error"


def test_profile_mode_does_not_use_ground_truth_scenario():
    incident = make_incident(
        description="Payment API experiencing elevated latency.",
        profile={},
        scenario=IncidentScenario.CONNECTION_POOL_EXHAUSTION,
    )

    evidence = LogsCollector().collect(incident)

    assert evidence == []
