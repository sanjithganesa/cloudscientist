from datetime import datetime

from app.agents.investigator import InvestigatorAgent
from app.models.evidence import Evidence
from app.models.incident import Incident


# ---------------------------------------------------------
# 1. Create incident
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# 2. Create evidence
# ---------------------------------------------------------

evidence = [
    Evidence(
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="database_connections",
        value=495,
        description="Database connections increased from 50 to 495.",
    ),

    Evidence(
        source="CloudWatch Logs",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="application_error",
        value="Unable to acquire database connection",
        description="Application failed to acquire a database connection.",
    ),

    Evidence(
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="database_cpu",
        value=42,
        description="Database CPU utilization remained at 42%.",
    ),
]


# ---------------------------------------------------------
# 3. Create Investigator Agent
# ---------------------------------------------------------

agent = InvestigatorAgent()


# ---------------------------------------------------------
# 4. Run investigation
# ---------------------------------------------------------

result = agent.investigate(
    incident=incident,
    evidence=evidence,
)


# ---------------------------------------------------------
# 5. Display investigation summary
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("CLOUDSCIENTIST INVESTIGATION")
print("=" * 60)

print("\nIncident:")
print(f"  ID:       {result.incident.incident_id}")
print(f"  Service:  {result.incident.service}")
print(f"  Severity: {result.incident.severity}")


# ---------------------------------------------------------
# 6. Display summary
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("INVESTIGATION SUMMARY")
print("=" * 60)

print(result.summary)


# ---------------------------------------------------------
# 7. Display hypotheses
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("HYPOTHESES")
print("=" * 60)


for hypothesis in result.hypotheses:

    print("\n" + "-" * 60)

    print(f"Hypothesis: {hypothesis.title}")
    print(f"Confidence: {hypothesis.confidence:.2f}")

    print("\nExplanation:")
    print(f"  {hypothesis.explanation}")

    print("\nSupporting evidence:")

    for item in hypothesis.supporting_evidence:
        print(f"  ✓ {item}")

    print("\nContradicting evidence:")

    for item in hypothesis.contradicting_evidence:
        print(f"  ✗ {item}")

    print("\nMissing evidence:")

    for item in hypothesis.missing_evidence:
        print(f"  ? {item}")


# ---------------------------------------------------------
# 8. Display recommended next steps
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("RECOMMENDED NEXT STEPS")
print("=" * 60)

for step in result.recommended_next_steps:
    print(f"  → {step}")

print("\n" + "=" * 60)