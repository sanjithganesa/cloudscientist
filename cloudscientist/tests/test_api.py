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

    assert data["incident"]["incident_id"] == "INC-001"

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

    # EvidenceAgent now generates:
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

    #Hypo

    assert len(data["hypotheses"]) == 3

    assert (
        data["hypotheses"][0]["title"]
        == "Database connection pool exhaustion"
    )

    assert (
        data["hypotheses"][0]["confidence"]
        == 0.87
    )

    assert (
        data["hypotheses"][1]["title"]
        == "Database CPU saturation"
    )

    assert (
        data["hypotheses"][1]["confidence"]
        == 0.21
    )

    assert (
    data["hypotheses"][2]["title"]
    == "Recent deployment caused application failure"
    ) 

    assert (
        data["hypotheses"][2]["confidence"]
        == 0.35
    )
    #Summary

    assert (
        "Database connection pool exhaustion"
        in data["summary"]
    )

    #next step

    assert len(
        data["recommended_next_steps"]
    ) > 0