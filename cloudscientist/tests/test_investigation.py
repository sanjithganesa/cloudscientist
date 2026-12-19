from datetime import datetime

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.models.timeline import EvidenceTimeline
from app.models.investigation import InvestigationResult
from app.models.causal_graph import CausalGraph
from app.models.root_cause import RootCauseAnalysis
from app.models.evidence_quality import EvidenceQualityAssessment

def test_investigation_result_creation():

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

    evidence = [
    Evidence(
        evidence_id="E1",
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="database_connections",
        value=495,
        description="Database connections increased from 50 to 495.",
    ),
    Evidence(
        evidence_id="E3",
        source="CloudWatch Logs",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="application_error",
        value="Unable to acquire database connection",
        description="Application failed to acquire a database connection.",
    ),
    Evidence(
        evidence_id="E2",
        source="CloudWatch",
        timestamp=datetime(2026, 9, 22, 10, 32),
        metric="database_cpu",
        value=42,
        description="Database CPU utilization remained at 42%.",
    ),
]

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Database connection pool exhaustion",
        explanation=(
            "The application may have exhausted "
            "available database connections."
        ),
        supporting_evidence=[
            "Database connections increased from 50 to 495."
        ],
        contradicting_evidence=[
            "Database CPU remained normal."
        ],
        missing_evidence=[
            "Connection pool configuration."
        ],
        confidence=0.87,
    )

    result = InvestigationResult(
        incident=incident,
        evidence=evidence,
        evidence_timeline=EvidenceTimeline(items=[]),
        evidence_quality=EvidenceQualityAssessment(),
        hypotheses=[hypothesis],
        challenges=[],
        causal_graph=CausalGraph(
            nodes=[],
            edges=[],
        ),
        root_cause=RootCauseAnalysis(
            primary_hypothesis_id="H1",
            primary_hypothesis="Database connection pool exhaustion",
            confidence=0.87,
            evidence_sufficiency="insufficient",
            reasoning=[
                "Database connections increased from 50 to 495."
            ],
            supporting_evidence=[
                "Database connections increased from 50 to 495."
            ],
            contradicting_evidence=[
                "Database CPU remained normal."
            ],
            unresolved_questions=[
                "Connection pool configuration."
            ],
            conclusion=(
                "The evidence suggests database connection "
                "pool exhaustion."
            ),
        ),
        retrieved_knowledge=[],
        summary=(
            "The evidence suggests database connection "
            "pool exhaustion."
        ),
        recommended_next_steps=[
            "Inspect database connection pool configuration.",
            "Measure connection acquisition latency.",
        ],
    )

    assert result.incident.incident_id == "INC-001"
    assert len(result.evidence) == 3
    assert result.evidence[0].evidence_id == "E1"
    assert len(result.hypotheses) == 1
    assert result.hypotheses[0].confidence == 0.87
    assert len(result.recommended_next_steps) == 2