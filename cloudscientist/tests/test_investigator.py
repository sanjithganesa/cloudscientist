from datetime import datetime

from app.agents.investigator import InvestigatorAgent
from app.models.evidence import Evidence
from app.models.incident import Incident


def test_investigator_generates_hypotheses():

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

    evidence = [
        Evidence(
            source="CloudWatch",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                32,
            ),
            metric="database_connections",
            value=495,
            description=(
                "Database connections increased "
                "from 50 to 495."
            ),
        ),
        Evidence(
            source="CloudWatch Logs",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                32,
            ),
            metric="application_error",
            value=(
                "Unable to acquire "
                "database connection"
            ),
            description=(
                "Application failed to acquire "
                "a database connection."
            ),
        ),
        Evidence(
            source="CloudWatch",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                32,
            ),
            metric="database_cpu",
            value=42,
            description=(
                "Database CPU utilization "
                "remained at 42%."
            ),
        ),
        Evidence(
            source="Deployment System",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                25,
            ),
            metric="deployment",
            value={
                "version": "v42",
                "service": "payment-api",
            },
            description=(
                "Deployment version v42 "
                "was released."
            ),
        ),
    ]

    agent = InvestigatorAgent()

    result = agent.investigate(
        incident=incident,
        evidence=evidence,
    )

    #Thesis

    assert len(result.hypotheses) == 3

    assert (
        result.hypotheses[0].hypothesis_id
        == "H1"
    )

    assert (
        result.hypotheses[1].hypothesis_id
        == "H2"
    )

    assert (
        result.hypotheses[2].hypothesis_id
        == "H3"
    )

    # --------------------------------------------------
    # H1
    # --------------------------------------------------

    assert (
        result.hypotheses[0].title
        == "Database connection pool exhaustion"
    )

    assert (
        result.hypotheses[0].confidence
        == 0.87
    )

    # --------------------------------------------------
    # H2
    # --------------------------------------------------

    assert (
        result.hypotheses[1].title
        == "Database CPU saturation"
    )

    assert (
        result.hypotheses[1].confidence
        == 0.21
    )

    # --------------------------------------------------
    # H3
    # --------------------------------------------------

    assert (
        result.hypotheses[2].title
        == "Recent deployment caused "
        "application failure"
    )

    assert (
        result.hypotheses[2].confidence
        == 0.35
    )

    #Incidents

    assert (
        result.incident.incident_id
        == "INC-001"
    )

    #Evidence

    assert len(result.evidence) == 4

    # --------------------------------------------------
    # H3 temporal reasoning
    # --------------------------------------------------

    deployment_hypothesis = (
        result.hypotheses[2]
    )

    assert any(
        "5 minutes before"
        in item
        for item in (
            deployment_hypothesis
            .supporting_evidence
        )
    )

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    assert result.summary != ""

    assert (
        "Database connection pool exhaustion"
        in result.summary
    )

    #next step
    assert (
        len(result.recommended_next_steps)
        > 0
    )