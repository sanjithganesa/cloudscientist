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


def test_collect_observed_does_not_generate_default_evidence():

    incident = Incident(
        incident_id="OBS-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Generic application performance issue.",
    )

    agent = EvidenceAgent()

    evidence = agent.collect_observed(incident)

    assert evidence == []


def test_collect_observed_uses_explicit_evidence_profile():

    incident = Incident(
        incident_id="OBS-002",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Database performance issue.",
        evidence_profile={
            "database_connections": 495,
            "database_cpu": 35,
            "deployment": {
                "version": "v43",
                "service": "payment-api",
            },
        },
    )

    agent = EvidenceAgent()

    evidence = agent.collect_observed(incident)

    metrics = {
        item.metric: item.value
        for item in evidence
    }

    assert metrics["database_connections"] == 495
    assert metrics["database_cpu"] == 35
    assert metrics["deployment"]["version"] == "v43"

    assert [item.evidence_id for item in evidence] == [
        f"E{i}"
        for i in range(1, len(evidence) + 1)
    ]


def test_collect_observed_is_independent_of_ground_truth():

    from app.models.scenario import IncidentScenario

    incident = Incident(
        incident_id="OBS-003",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Database performance issue.",
        evidence_profile={
            "database_connections": 495,
            "database_cpu": 35,
        },
    )

    incident_h1 = incident.model_copy(
        update={
            "scenario": IncidentScenario.CONNECTION_POOL_EXHAUSTION
        }
    )

    incident_h2 = incident.model_copy(
        update={
            "scenario": IncidentScenario.DATABASE_CPU_SATURATION
        }
    )

    agent = EvidenceAgent()

    evidence_h1 = agent.collect_observed(incident_h1)
    evidence_h2 = agent.collect_observed(incident_h2)

    assert evidence_h1 == evidence_h2
def test_boolean_deployment_does_not_invent_metadata():
    from app.agents.collectors.deployment_collector import (
        DeploymentCollector,
    )

    incident = Incident(
        incident_id="OBS-004",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Deployment activity observed.",
        evidence_profile={
            "deployment": True,
        },
    )

    evidence = DeploymentCollector().collect(incident)

    assert len(evidence) == 1
    assert evidence[0].metric == "deployment"
    assert evidence[0].value == {"observed": True}
    assert "v42" not in str(evidence[0].value)
    assert "payment-api" not in str(evidence[0].value)