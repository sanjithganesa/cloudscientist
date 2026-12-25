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

    # E4 establishes that a deployment occurred before
    # the incident, but does not establish causation.
    # Two missing evidence items = -0.10.
    # Score is clamped to 0.
    assert h3.confidence == 0.0

    assert h3.supporting_evidence == []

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
    assert deployment_edge.relationship == "temporally_associated_with"

    deployment_h3_support = [
        edge
        for edge in causal_edges
        if edge.source == "deployment-v42"
        and edge.target == "hypothesis-H3"
        and edge.relationship == "supports"
    ]

    assert deployment_h3_support == []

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

def test_investigator_detects_deployment_contradiction():
    incident = Incident(
        incident_id="INC-002",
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
        ],
        affected_services=[
            "payment-api",
        ],
        description=(
            "Payment API experiencing elevated "
            "latency and errors."
        ),
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="Deployment System",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                20,
            ),
            metric="deployment",
            value="none",
            description=(
                "No deployment occurred during "
                "the incident window."
            ),
        ),
    ]

    agent = InvestigatorAgent()

    result = agent.investigate(
        incident=incident,
        evidence=evidence,
    )

    h3 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H3"
    )

    assert h3.supporting_evidence == []

    assert h3.contradicting_evidence == [
        "E1",
    ]
def test_h2_high_cpu_supports_saturation():
    incident = Incident(
        incident_id="INC-H2-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-CPU-HIGH",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_cpu",
            value=91,
            description="Database CPU utilization was 91%.",
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h2 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H2"
    )

    assert h2.supporting_evidence == ["E-CPU-HIGH"]
    assert h2.contradicting_evidence == []


def test_h2_low_sustained_cpu_contradicts_saturation():
    incident = Incident(
        incident_id="INC-H2-002",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-CPU-LOW",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_cpu",
            value=42,
            description="Database CPU utilization remained at 42%.",
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h2 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H2"
    )

    assert h2.supporting_evidence == []
    assert h2.contradicting_evidence == ["E-CPU-LOW"]


def test_h2_low_snapshot_does_not_rule_out_saturation():
    incident = Incident(
        incident_id="INC-H2-003",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-CPU-SNAPSHOT",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_cpu",
            value=42,
            description="Database CPU utilization was 42%.",
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h2 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H2"
    )

    assert h2.supporting_evidence == []
    assert h2.contradicting_evidence == []

def test_h2_transient_cpu_peak_does_not_prove_saturation():
    incident = Incident(
        incident_id="INC-H2-004",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-CPU-PEAK",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_cpu",
            value=91,
            description=(
                "Database CPU peaked at 91% briefly "
                "before the incident and returned to normal."
            ),
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h2 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H2"
    )

    assert h2.supporting_evidence == []
    assert h2.contradicting_evidence == []


def test_h1_recognizes_pool_exhaustion_error_variants():
    incident = Incident(
        incident_id="INC-POOL-ERROR",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["HTTP 500 errors increased"],
        affected_services=["payment-api", "postgres-db"],
        description="Requests are failing because database connections cannot be acquired.",
    )

    error_messages = [
        "database connection acquisition timeout",
        "all database connections are in use",
    ]

    for error_message in error_messages:
        evidence = [
            Evidence(
                evidence_id="E3",
                source="CloudWatch Logs",
                timestamp=datetime(2026, 9, 22, 10, 32),
                metric="application_error",
                value=error_message,
                description=f"Application reported error: {error_message}.",
                strength="strong",
            )
        ]

        result = InvestigatorAgent().investigate(
            incident=incident,
            evidence=evidence,
        )

        h1 = result.hypotheses[0]

        assert "E3" in h1.supporting_evidence

def test_h3_deployment_after_incident_does_not_support_hypothesis():
    incident = Incident(
        incident_id="INC-H3-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-DEPLOY",
            source="Deployment System",
            timestamp=datetime(2026, 9, 22, 10, 35),
            metric="deployment",
            value="v43",
            description="Deployment version v43 was released.",
        ),
        Evidence(
            evidence_id="E-ERROR",
            source="CloudWatch Logs",
            timestamp=datetime(2026, 9, 22, 10, 36),
            metric="application_error",
            value="Application startup failure",
            description=(
                "After deployment, application startup failure "
                "occurred due to invalid application configuration."
            ),
        ),
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h3 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H3"
    )

    assert h3.supporting_evidence == []


def test_h3_application_failure_before_deployment_does_not_support():
    incident = Incident(
        incident_id="INC-H3-002",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-DEPLOY",
            source="Deployment System",
            timestamp=datetime(2026, 9, 22, 10, 25),
            metric="deployment",
            value="v43",
            description="Deployment version v43 was released.",
        ),
        Evidence(
            evidence_id="E-ERROR",
            source="CloudWatch Logs",
            timestamp=datetime(2026, 9, 22, 10, 20),
            metric="application_error",
            value="Application startup failure",
            description=(
                "After deployment, application startup failure "
                "occurred due to invalid application configuration."
            ),
        ),
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h3 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H3"
    )

    assert h3.supporting_evidence == []
def test_h1_does_not_treat_incident_narrative_as_evidence():
    incident = Incident(
        incident_id="INC-H1-NARRATIVE",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=[
            "All database connections are in use",
            "Connection pool exhausted",
        ],
        affected_services=["payment-api", "postgres-db"],
        description=(
            "Requests are failing because the database "
            "connection pool is exhausted."
        ),
    )

    evidence = [
        Evidence(
            evidence_id="E-NEUTRAL",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_connections",
            value=40,
            description="Database connections measured at 40.",
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h1 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H1"
    )

    assert h1.supporting_evidence == []
    assert h1.contradicting_evidence == []

def test_h1_sufficient_connections_contradict_exhaustion():
    incident = Incident(
        incident_id="INC-H1-CONTRADICTION",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Payment API experiencing elevated latency.",
    )

    evidence = [
        Evidence(
            evidence_id="E-POOL-AVAILABLE",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_connections",
            value=40,
            description=(
                "Database connections remained well below "
                "the configured maximum of 200."
            ),
        )
    ]

    result = InvestigatorAgent().investigate(
        incident=incident,
        evidence=evidence,
    )

    h1 = next(
        hypothesis
        for hypothesis in result.hypotheses
        if hypothesis.hypothesis_id == "H1"
    )

    assert h1.supporting_evidence == []
    assert "E-POOL-AVAILABLE" in h1.contradicting_evidence

def test_h1_recognizes_active_and_maximum_connection_metrics():
    from datetime import datetime

    from app.agents.investigator import InvestigatorAgent
    from app.models.evidence import Evidence
    from app.models.incident import Incident

    incident = Incident(
        incident_id="INC-H1-TEST",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 12, 24, 10, 30),
        symptoms=["Database connection failures"],
        affected_services=["payment-api", "postgres-db"],
        description="Unable to acquire database connection.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=incident.started_at,
            metric="database_active_connections",
            value=495,
            description="Active database connections reported at 495.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=incident.started_at,
            metric="database_max_connections",
            value=500,
            description="Maximum database connection capacity reported at 500.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E3",
            source="CloudWatch Logs",
            timestamp=incident.started_at,
            metric="application_error",
            value="Unable to acquire database connection. Connection pool exhausted.",
            description="Application reported connection acquisition failure.",
            strength="strong",
        ),
    ]

    agent = InvestigatorAgent()

    h1 = next(
        hypothesis
        for hypothesis in agent._generate_hypotheses(
            incident,
            evidence,
        )
        if hypothesis.hypothesis_id == "H1"
    )

    assert h1.missing_evidence == []
    assert h1.supporting_evidence == ["E3"]
    assert h1.contradicting_evidence == []
