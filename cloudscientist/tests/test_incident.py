from datetime import datetime

from app.models.incident import Incident


def test_incident_creation():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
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
        description="Payment API experiencing elevated latency and errors.",
    )

    assert incident.incident_id == "INC-001"
    assert incident.service == "payment-api"
    assert incident.severity == "HIGH"
    assert len(incident.symptoms) == 3