from datetime import datetime

from app.agents.evidence_agent import EvidenceAgent
from app.agents.evidence_correlator import (
    EvidenceCorrelator,
)
from app.models.incident import Incident


def main():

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

    evidence_agent = EvidenceAgent()

    evidence = evidence_agent.collect(
        incident
    )

    correlator = EvidenceCorrelator()

    timeline = correlator.correlate(
        incident,
        evidence,
    )

    print("\n=== EVIDENCE TIMELINE ===\n")

    for item in timeline.items:

        print(
            f"{item.evidence.timestamp} | "
            f"{item.phase:16} | "
            f"{item.minutes_from_incident_start:+.1f} min | "
            f"{item.evidence.source} | "
            f"{item.evidence.metric}"
        )


if __name__ == "__main__":
    main()