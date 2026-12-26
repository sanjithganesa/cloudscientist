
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
    ended_at=datetime(2026, 9, 22, 10, 45),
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
        evidence_id="E1",
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 25),
        metric="database_connections",
        value=300,
        description="Database connections started increasing before incident.",
    ),

    Evidence(
        evidence_id="E2",
        source="CloudWatch Logs",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="application_error",
        value="Unable to acquire database connection",
        description="Application failed to acquire a database connection.",
    ),

    Evidence(
        evidence_id="E3",
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 45),
        metric="database_cpu",
        value=42,
        description="Database CPU utilization returned to normal.",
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
# 5. Display incident
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("CLOUDSCIENTIST INVESTIGATION")
print("=" * 60)

print(f"Incident ID: {result.incident.incident_id}")
print(f"Service:     {result.incident.service}")
print(f"Severity:    {result.incident.severity}")
print(f"Started:     {result.incident.started_at}")
print(f"Ended:       {result.incident.ended_at}")


# ---------------------------------------------------------
# 6. Display investigation summary
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("INVESTIGATION SUMMARY")
print("=" * 60)

print(result.summary)


# ---------------------------------------------------------
# 7. Display evidence timeline
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("EVIDENCE TIMELINE")
print("=" * 60)

for item in result.evidence_timeline.items:

    print("\n" + "-" * 60)

    print(f"Evidence ID: {item.evidence.evidence_id}")
    print(f"Metric:      {item.evidence.metric}")
    print(f"Value:       {item.evidence.value}")
    print(f"Timestamp:   {item.evidence.timestamp}")
    print(f"Phase:       {item.phase}")

    print(
        "Minutes from incident start: "
        f"{item.minutes_from_incident_start:.2f}"
    )

    print(f"Description: {item.evidence.description}")


# ---------------------------------------------------------
# 8. Display hypotheses
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("HYPOTHESES")
print("=" * 60)

for hypothesis in result.hypotheses:

    print("\n" + "-" * 60)

    print(f"Hypothesis: {hypothesis.title}")
    print(f"Confidence: {hypothesis.confidence:.2f}")

    print("\nExplanation:")
    print(hypothesis.explanation)

    print("\nSupporting evidence:")
    for item in hypothesis.supporting_evidence:
        print(f"  [+] {item}")

    print("\nContradicting evidence:")
    for item in hypothesis.contradicting_evidence:
        print(f"  [-] {item}")

    print("\nMissing evidence:")
    for item in hypothesis.missing_evidence:
        print(f"  [?] {item}")


# ---------------------------------------------------------
# 9. Display root cause analysis
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("ROOT CAUSE ANALYSIS")
print("=" * 60)

root_cause = result.root_cause

print(f"Primary hypothesis: {root_cause.primary_hypothesis}")
print(f"Confidence:         {root_cause.confidence:.2f}")
print(f"Evidence sufficiency: {root_cause.evidence_sufficiency}")

print("\nConclusion:")
print(root_cause.conclusion)

print("\nReasoning:")
for reason in root_cause.reasoning:
    print(f"  - {reason}")


# ---------------------------------------------------------
# 10. Display recommended next steps
# ---------------------------------------------------------

print("\n" + "=" * 60)
print("RECOMMENDED NEXT STEPS")
print("=" * 60)

for step in result.recommended_next_steps:
    print(f"  -> {step}")


print("\n" + "=" * 60)
print("INVESTIGATION COMPLETED")
print("=" * 60)
