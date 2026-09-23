from fastapi.testclient import TestClient

from app.api.main import app


client = TestClient(app)


def test_investigate_endpoint():

    payload = {
        "incident_id": "INC-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": [
            "API latency increased",
            "HTTP 500 errors increased",
            "database connections increased",
        ],
        "affected_services": [
            "payment-api",
            "orders-api",
            "postgres-db",
        ],
        "description": (
            "Payment API experiencing elevated latency and errors."
        ),
    }

    response = client.post(
        "/api/v1/investigate",
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()

    # --------------------------------------------------
    # Incident
    # --------------------------------------------------

    assert (
        data["incident"]["incident_id"]
        == "INC-001"
    )

    assert (
        data["incident"]["service"]
        == "payment-api"
    )

    assert (
        data["incident"]["severity"]
        == "HIGH"
    )

    # --------------------------------------------------
    # Evidence
    # --------------------------------------------------

    # EvidenceAgent generates:
    # 1. database_connections
    # 2. database_cpu
    # 3. application_error
    # 4. deployment

    assert len(data["evidence"]) == 4

    # Database connections

    assert (
        data["evidence"][0]["source"]
        == "CloudWatch"
    )

    assert (
        data["evidence"][0]["metric"]
        == "database_connections"
    )

    assert (
        data["evidence"][0]["value"]
        == 495
    )

    # Database CPU

    assert (
        data["evidence"][1]["source"]
        == "CloudWatch"
    )

    assert (
        data["evidence"][1]["metric"]
        == "database_cpu"
    )

    assert (
        data["evidence"][1]["value"]
        == 42
    )

    # Application error

    assert (
        data["evidence"][2]["source"]
        == "CloudWatch Logs"
    )

    assert (
        data["evidence"][2]["metric"]
        == "application_error"
    )

    # Deployment

    assert (
        data["evidence"][3]["source"]
        == "Deployment System"
    )

    assert (
        data["evidence"][3]["metric"]
        == "deployment"
    )

    assert (
        data["evidence"][3]["value"]["version"]
        == "v42"
    )

    assert (
        data["evidence"][3]["value"]["service"]
        == "payment-api"
    )

    # --------------------------------------------------
    # Hypotheses
    # --------------------------------------------------

    assert len(data["hypotheses"]) == 3

    # H1

    assert (
        data["hypotheses"][0]["hypothesis_id"]
        == "H1"
    )

    assert (
        data["hypotheses"][0]["title"]
        == "Database connection pool exhaustion"
    )

    assert (
        data["hypotheses"][0]["confidence"]
        == 0.55
    )

    # H2

    assert (
        data["hypotheses"][1]["hypothesis_id"]
        == "H2"
    )

    assert (
        data["hypotheses"][1]["title"]
        == "Database CPU saturation"
    )

    assert (
        data["hypotheses"][1]["confidence"]
        == 0.0
    )

    # H3

    assert (
        data["hypotheses"][2]["hypothesis_id"]
        == "H3"
    )

    assert (
        data["hypotheses"][2]["title"]
        == "Recent deployment caused application failure"
    )

    assert (
        data["hypotheses"][2]["confidence"]
        == 0.10
    )

    # --------------------------------------------------
    # Challenges
    # --------------------------------------------------

    assert len(data["challenges"]) == 3

    # H1 Challenge

    assert (
        data["challenges"][0]["hypothesis_id"]
        == "H1"
    )

    assert (
        "does not yet prove"
        in data["challenges"][0]["challenge"]
    )

    assert (
        len(
            data["challenges"][0]["weaknesses"]
        )
        > 0
    )

    assert (
        len(
            data["challenges"][0][
                "alternative_explanations"
            ]
        )
        > 0
    )

    assert (
        len(
            data["challenges"][0][
                "required_evidence"
            ]
        )
        > 0
    )

    # H2 Challenge

    assert (
        data["challenges"][1]["hypothesis_id"]
        == "H2"
    )

    assert (
        "contradicts CPU saturation"
        in data["challenges"][1]["challenge"]
    )

    # H3 Challenge

    assert (
        data["challenges"][2]["hypothesis_id"]
        == "H3"
    )

    assert (
        "does not establish"
        in data["challenges"][2]["challenge"]
    )

    # --------------------------------------------------
    # Causal Graph
    # --------------------------------------------------

    assert "causal_graph" in data

    causal_graph = data["causal_graph"]

    # Nodes

    assert len(causal_graph["nodes"]) >= 6

    node_ids = {
        node["node_id"]
        for node in causal_graph["nodes"]
    }

    assert "deployment-v42" in node_ids

    assert (
        "database-connections"
        in node_ids
    )

    assert (
        "connection-failure"
        in node_ids
    )

    assert "http-500" in node_ids

    assert "api-latency" in node_ids

    assert (
        "h1-connection-pool"
        in node_ids
    )

    # Edges

    assert len(causal_graph["edges"]) >= 4

    edge_pairs = {
        (
            edge["source"],
            edge["target"],
        )
        for edge in causal_graph["edges"]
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

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    assert (
        "Database connection pool exhaustion"
        in data["summary"]
    )

    # --------------------------------------------------
    # Recommended next steps
    # --------------------------------------------------

    assert (
        len(
            data["recommended_next_steps"]
        )
        > 0
    )