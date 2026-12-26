from app.agents.root_cause_analyzer import (
    RootCauseAnalyzer,
)

from app.models.causal_graph import (
    CausalEdge,
    CausalGraph,
    CausalNode,
)

from app.models.challenge import (
    HypothesisChallenge,
)

from app.models.hypothesis import (
    Hypothesis,
)

from datetime import datetime, timezone

from app.models.evidence import Evidence


def test_root_cause_analyzer_supports_arbitrary_hypothesis_ids():

    hypotheses = [
        Hypothesis(
            hypothesis_id="CUSTOM-101",
            title="Database connection leak",
            explanation=(
                "A connection leak consumed "
                "available database connections."
            ),
            supporting_evidence=[
                "E1",
                "E3",
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Connection lifecycle metrics",
            ],
            confidence=0.80,
        ),
        Hypothesis(
            hypothesis_id="CUSTOM-202",
            title="Database lock contention",
            explanation=(
                "Database locks prevented "
                "queries from completing."
            ),
            supporting_evidence=[
                "E2",
            ],
            contradicting_evidence=[
                "E3",
            ],
            missing_evidence=[
                "Database lock wait metrics",
            ],
            confidence=0.40,
        ),
    ]

    challenges = [
        HypothesisChallenge(
            hypothesis_id="CUSTOM-101",
            challenge=(
                "The hypothesis requires "
                "additional evidence."
            ),
            weaknesses=[
                "Connection leak is not proven."
            ],
            alternative_explanations=[
                "Connection pool exhaustion."
            ],
            required_evidence=[
                "Connection lifecycle metrics",
            ],
        ),
        HypothesisChallenge(
            hypothesis_id="CUSTOM-202",
            challenge=(
                "The hypothesis has contradictory evidence."
            ),
            weaknesses=[
                "Contradictory application evidence."
            ],
            alternative_explanations=[
                "Connection pool exhaustion."
            ],
            required_evidence=[
                "Database lock wait metrics",
            ],
        ),
    ]

    causal_graph = CausalGraph(
        nodes=[
            CausalNode(
                node_id="hypothesis-CUSTOM-101",
                node_type="hypothesis",
                label="Database connection leak",
                description=(
                    "A connection leak consumed "
                    "available connections."
                ),
            ),
            CausalNode(
                node_id="connection-failure",
                node_type="symptom",
                label="Connection failure",
                description=(
                    "Application could not acquire "
                    "a database connection."
                ),
            ),
        ],
        edges=[
            CausalEdge(
                source="hypothesis-CUSTOM-101",
                target="connection-failure",
                relationship="could_cause",
                evidence=[
                    "E3",
                ],
            )
        ],
    )

    analyzer = RootCauseAnalyzer()

    result = analyzer.analyze(
        hypotheses=hypotheses,
        challenges=challenges,
        causal_graph=causal_graph,
    )

    assert (
        result.primary_hypothesis_id
        == "CUSTOM-101"
    )

    assert (
        result.primary_hypothesis
        == "Database connection leak"
    )

    assert result.confidence == 0.80

    assert result.supporting_evidence == [
        "E1",
        "E3",
    ]

    assert result.contradicting_evidence == []

    assert "E3" in result.reasoning

    assert (
        "Connection lifecycle metrics"
        in result.unresolved_questions
    )


def test_root_cause_analyzer_can_select_non_h1_hypothesis():

    hypotheses = [
        Hypothesis(
            hypothesis_id="CUSTOM-1",
            title="Connection leak",
            explanation="Test explanation.",
            supporting_evidence=["E1"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.30,
        ),
        Hypothesis(
            hypothesis_id="CUSTOM-2",
            title="Database lock contention",
            explanation="Test explanation.",
            supporting_evidence=["E2"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.85,
        ),
        Hypothesis(
            hypothesis_id="CUSTOM-3",
            title="Deployment issue",
            explanation="Test explanation.",
            supporting_evidence=["E3"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.20,
        ),
    ]

    challenges = []

    causal_graph = CausalGraph(
        nodes=[],
        edges=[
            CausalEdge(
                source="hypothesis-CUSTOM-2",
                target="database",
                relationship="could_cause",
                evidence=["E2"],
            )
        ],
    )

    analyzer = RootCauseAnalyzer()

    result = analyzer.analyze(
        hypotheses=hypotheses,
        challenges=challenges,
        causal_graph=causal_graph,
    )

    assert (
        result.primary_hypothesis_id
        == "CUSTOM-2"
    )

    assert (
        result.primary_hypothesis
        == "Database lock contention"
    )

    assert result.confidence == 0.85

    assert "E2" in result.reasoning


def test_root_cause_analyzer_handles_no_hypotheses():

    analyzer = RootCauseAnalyzer()

    result = analyzer.analyze(
        hypotheses=[],
        challenges=[],
        causal_graph=CausalGraph(
            nodes=[],
            edges=[],
        ),
    )

    assert (
        result.primary_hypothesis_id
        == "NONE"
    )

    assert result.confidence == 0.0

    assert (
        result.primary_hypothesis
        == "No plausible root cause identified"
    )

    assert len(
        result.unresolved_questions
    ) > 0

def test_root_cause_analyzer_flags_contradictory_evidence():
    hypothesis = Hypothesis(
        hypothesis_id="H-CONFLICT",
        title="Database CPU saturation",
        explanation="High CPU may explain elevated latency.",
        supporting_evidence=["E1"],
        contradicting_evidence=["E2"],
        missing_evidence=[],
        confidence=0.90,
    )

    challenge = HypothesisChallenge(
        hypothesis_id="H-CONFLICT",
        challenge="Contradictory evidence needs investigation.",
        weaknesses=["The evidence conflicts."],
        alternative_explanations=["A downstream dependency issue."],
        required_evidence=[],
    )

    result = RootCauseAnalyzer().analyze(
        hypotheses=[hypothesis],
        challenges=[challenge],
        causal_graph=CausalGraph(nodes=[], edges=[]),
    )

    assert result.primary_hypothesis_id == "H-CONFLICT"
    assert result.contradicting_evidence == ["E2"]
    assert "contradictory evidence" in result.conclusion.lower()
    assert (
        "The evidence conflicts."
        in result.unresolved_questions
    )


def test_root_cause_analyzer_filters_unknown_evidence_references():
    hypothesis = Hypothesis(
        hypothesis_id="H-UNKNOWN",
        title="Database CPU saturation",
        explanation="High CPU may cause latency.",
        supporting_evidence=["E1", "E-UNKNOWN"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.85,
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_cpu",
            value=94,
            description="Database CPU reached 94%.",
            strength="strong",
        )
    ]

    result = RootCauseAnalyzer().analyze(
        hypotheses=[hypothesis],
        challenges=[],
        causal_graph=CausalGraph(nodes=[], edges=[]),
        evidence=evidence,
    )

    assert result.supporting_evidence == ["E1"]
    assert "E-UNKNOWN" not in result.reasoning
    assert any(
        "E-UNKNOWN" in question
        for question in result.unresolved_questions
    )
    assert "unconfirmed" in result.conclusion.lower()


def test_root_cause_analyzer_preserves_legacy_call_without_evidence():
    hypothesis = Hypothesis(
        hypothesis_id="H-LEGACY",
        title="Database connection exhaustion",
        explanation="Connections may have been exhausted.",
        supporting_evidence=["E1"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.75,
    )

    result = RootCauseAnalyzer().analyze(
        hypotheses=[hypothesis],
        challenges=[],
        causal_graph=CausalGraph(nodes=[], edges=[]),
    )

    assert result.primary_hypothesis_id == "H-LEGACY"
    assert result.supporting_evidence == ["E1"]

def test_root_cause_analyzer_prefers_valid_supporting_references():
    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_cpu",
            value=94,
            description="Database CPU reached 94%.",
            strength="strong",
        )
    ]

    hypotheses = [
        Hypothesis(
            hypothesis_id="H-INVALID",
            title="Unsupported high-confidence hypothesis",
            explanation="The cause is uncertain.",
            supporting_evidence=["E-UNKNOWN"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.95,
        ),
        Hypothesis(
            hypothesis_id="H-VALID",
            title="Database CPU saturation",
            explanation="High CPU may explain latency.",
            supporting_evidence=["E1"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.75,
        ),
    ]

    result = RootCauseAnalyzer().analyze(
        hypotheses=hypotheses,
        challenges=[],
        causal_graph=CausalGraph(nodes=[], edges=[]),
        evidence=evidence,
    )

    assert result.primary_hypothesis_id == "H-VALID"
    assert result.supporting_evidence == ["E1"]

def test_root_cause_analyzer_handles_equal_confidence_hypotheses():
    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_connections",
            value=250,
            description="Database connections increased.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_cpu",
            value=90,
            description="Database CPU reached 90%.",
            strength="strong",
        ),
    ]

    hypotheses = [
        Hypothesis(
            hypothesis_id="H1",
            title="Connection pool exhaustion",
            explanation="Connections may be exhausted.",
            supporting_evidence=["E1"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.70,
        ),
        Hypothesis(
            hypothesis_id="H2",
            title="Database CPU saturation",
            explanation="High CPU may cause latency.",
            supporting_evidence=["E2"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.70,
        ),
    ]

    result = RootCauseAnalyzer().analyze(
        hypotheses=hypotheses,
        challenges=[],
        causal_graph=CausalGraph(nodes=[], edges=[]),
        evidence=evidence,
    )

    assert result.primary_hypothesis_id == "NONE"
    assert result.confidence == 0.0
    assert result.evidence_sufficiency == "insufficient"
    assert "ambiguous" in result.conclusion.lower()