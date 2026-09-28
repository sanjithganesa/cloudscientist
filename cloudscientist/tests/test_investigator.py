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
            evidence_id="E1",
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
            evidence_id="E3",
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
            evidence_id="E2",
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
            evidence_id="E4",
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

    # --------------------------------------------------
    # Hypotheses
    # --------------------------------------------------

    assert len(result.hypotheses) == 3

    assert result.hypotheses[0].hypothesis_id == "H1"
    assert result.hypotheses[1].hypothesis_id == "H2"
    assert result.hypotheses[2].hypothesis_id == "H3"

    # --------------------------------------------------
    # H1
    # --------------------------------------------------

    h1 = result.hypotheses[0]

    assert h1.title == "Database connection pool exhaustion"

    # E1 = moderate support  (+0.20)
    # E3 = moderate support  (+0.20)
    # Missing evidence      (-0.05)
    # Total                  = 0.35
    assert h1.confidence == 0.35

    assert h1.supporting_evidence == [
        "E1",
        "E3",
    ]

    assert h1.contradicting_evidence == []

    # --------------------------------------------------
    # H2
    # --------------------------------------------------

    h2 = result.hypotheses[1]

    assert h2.title == "Database CPU saturation"

    # E2 has CPU value 42, therefore it contradicts H2.
    # Moderate contradiction = -0.20
    # Missing evidence       = -0.05
    # Score is clamped to 0.
    assert h2.confidence == 0.0

    assert h2.supporting_evidence == []

    assert h2.contradicting_evidence == [
        "E2",
    ]

    # --------------------------------------------------
    # H3
    # --------------------------------------------------

    h3 = result.hypotheses[2]

    assert (
        h3.title
        == "Recent deployment caused application failure"
    )

    # E4 occurred before the incident.
    # Moderate support = +0.20
    # Two missing evidence items = -0.10
    # Total = 0.10
    assert h3.confidence == 0.10

    assert h3.supporting_evidence == [
        "E4",
    ]

    assert h3.contradicting_evidence == []

    # --------------------------------------------------
    # Incident
    # --------------------------------------------------

    assert result.incident.incident_id == "INC-001"

    # --------------------------------------------------
    # Evidence
    # --------------------------------------------------

    assert len(result.evidence) == 4

    # --------------------------------------------------
    # H3 temporal reasoning
    # --------------------------------------------------

    # Evidence references are now IDs.
    # Temporal information is represented by the
    # EvidenceTimeline / causal reasoning layer,
    # rather than being stored inside the hypothesis
    # evidence strings.

    causal_edges = result.causal_graph.edges

    deployment_edge = next(
        (
            edge
            for edge in causal_edges
            if edge.source == "deployment-v42"
        ),
        None,
    )

    assert deployment_edge is not None

    assert "E4" in deployment_edge.evidence

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    assert result.summary != ""

    assert (
        "Database connection pool exhaustion"
        in result.summary
    )

    # --------------------------------------------------
    # Recommended next steps
    # --------------------------------------------------

    assert len(result.recommended_next_steps) > 0