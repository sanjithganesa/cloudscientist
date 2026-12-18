from datetime import datetime

from app.agents.collectors.deployment_collector import DeploymentCollector
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


def make_incident(profile, scenario=None):
    return Incident(
        incident_id="TEST-DEPLOYMENT",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 12, 18, 10, 0),
        symptoms=[],
        affected_services=["payment-api"],
        description="Deployment incident",
        evidence_profile=profile,
        scenario=scenario,
    )


def test_collects_deployment_metadata():
    incident = make_incident({
        "deployment": {
            "version": "v43",
            "service": "payment-api",
        }
    })

    evidence = DeploymentCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].metric == "deployment"
    assert evidence[0].value["version"] == "v43"


def test_empty_profile_does_not_use_ground_truth():
    incident = make_incident(
        profile={},
        scenario=IncidentScenario.DEPLOYMENT_FAILURE,
    )

    evidence = DeploymentCollector().collect(incident)

    assert evidence == []


def test_no_deployment_returns_empty_evidence():
    incident = make_incident({
        "database_connections": 100,
    })

    evidence = DeploymentCollector().collect(incident)

    assert evidence == []


def test_boolean_deployment_signal():
    incident = make_incident({
        "deployment": True,
    })

    evidence = DeploymentCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].metric == "deployment"


def test_missing_profile_preserves_legacy_mode():
    incident = make_incident(
        profile=None,
        scenario=IncidentScenario.DEPLOYMENT_FAILURE,
    )

    evidence = DeploymentCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].metric == "deployment"
