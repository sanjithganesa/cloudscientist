from datetime import datetime

from app.agents.causal_reasoner import CausalReasoner
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident


def test_causal_reasoner_builds_graph():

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
            "Database connections increased",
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
                "Deployment version v42 was released "
                "for payment-api."
            ),
        ),
    ]

    hypotheses = [
        Hypothesis(
            hypothesis_id="H1",
            title="Database connection pool exhaustion",
            explanation=(
                "The database connection pool may "
                "have reached its capacity."
            ),
            supporting_evidence=[
                "Database connections increased to 495.",
                "Application failed to acquire a database connection.",
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Configured database connection pool size",
            ],
            confidence=0.55,
        )
    ]

    reasoner = CausalReasoner()

    graph = reasoner.reason(
        incident=incident,
        evidence=evidence,
        hypotheses=hypotheses,
    )

    assert len(graph.nodes) >= 5
    assert len(graph.edges) >= 4

    node_ids = {
        node.node_id
        for node in graph.nodes
    }

    assert "deployment-v42" in node_ids
    assert "database-connections" in node_ids
    assert "connection-failure" in node_ids
    assert "http-500" in node_ids
    assert "api-latency" in node_ids
    assert "h1-connection-pool" in node_ids

    edge_pairs = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    assert (
        "deployment-v42",
        "database-connections",
    ) in edge_pairs

    assert (
        "database-connections",
        "h1-connection-pool",
    ) in edge_pairs

    assert (
        "h1-connection-pool",
        "connection-failure",
    ) in edge_pairs

    assert (
        "connection-failure",
        "http-500",
    ) in edge_pairs