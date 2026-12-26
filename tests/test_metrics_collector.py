from datetime import datetime

from app.agents.collectors.metrics_collector import MetricsCollector
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


def make_incident(profile, scenario=None):
    return Incident(
        incident_id="TEST-METRICS",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 12, 18, 10, 0),
        symptoms=[],
        affected_services=["payment-api", "postgres-db"],
        description="Database incident",
        evidence_profile=profile,
        scenario=scenario,
    )


def test_collects_database_connections_and_cpu():
    incident = make_incident({
        "database_connections": 495,
        "database_cpu": 35,
    })

    evidence = MetricsCollector().collect(incident)

    assert len(evidence) == 2
    assert evidence[0].metric == "database_connections"
    assert evidence[0].value == 495
    assert evidence[1].metric == "database_cpu"
    assert evidence[1].value == 35


def test_empty_profile_does_not_use_ground_truth():
    incident = make_incident(
        profile={},
        scenario=IncidentScenario.CONNECTION_POOL_EXHAUSTION,
    )

    evidence = MetricsCollector().collect(incident)

    assert evidence == []


def test_collects_only_available_metrics():
    incident = make_incident({
        "database_cpu": 35,
    })

    evidence = MetricsCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].metric == "database_cpu"


def test_missing_profile_preserves_legacy_mode():
    incident = make_incident(
        profile=None,
        scenario=IncidentScenario.CONNECTION_POOL_EXHAUSTION,
    )

    evidence = MetricsCollector().collect(incident)

    assert len(evidence) == 2
    assert evidence[0].metric == "database_connections"
    assert evidence[1].metric == "database_cpu"
