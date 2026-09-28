from app.agents.hypothesis_scorer import HypothesisScorer
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis


def create_evidence():
    return [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp="2026-09-22T10:32:00",
            metric="database_connections",
            value=495,
            description="High database connections.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="metrics",
            timestamp="2026-09-22T10:32:00",
            metric="database_cpu",
            value=42,
            description="Moderate database CPU.",
            strength="moderate",
        ),
        Evidence(
            evidence_id="E3",
            source="deployment",
            timestamp="2026-09-22T10:25:00",
            metric="deployment",
            value="v42",
            description="Recent deployment.",
            strength="weak",
        ),
    ]


def test_strong_supporting_evidence():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=["E1"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    result = scorer.score(
        hypotheses=[hypothesis],
        evidence=create_evidence(),
    )

    assert result[0].confidence == 0.35


def test_evidence_strength_affects_score():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=["E1", "E2", "E3"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    result = scorer.score(
        hypotheses=[hypothesis],
        evidence=create_evidence(),
    )

    # 0.35 + 0.20 + 0.10
    assert result[0].confidence == 0.65


def test_strong_contradiction_reduces_score():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=["E1"],
        contradicting_evidence=["E1"],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    result = scorer.score(
        hypotheses=[hypothesis],
        evidence=create_evidence(),
    )

    # 0.35 - 0.35
    assert result[0].confidence == 0.0


def test_missing_evidence_reduces_score():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=["E1"],
        contradicting_evidence=[],
        missing_evidence=[
            "Configured pool size",
            "Connection leak metrics",
        ],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    result = scorer.score(
        hypotheses=[hypothesis],
        evidence=create_evidence(),
    )

    # 0.35 - (2 * 0.05)
    assert result[0].confidence == 0.25


def test_score_is_clamped_to_one():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=[
            "E1",
            "E2",
            "E3",
        ],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    result = scorer.score(
        hypotheses=[hypothesis],
        evidence=create_evidence(),
    )

    assert result[0].confidence <= 1.0


def test_unknown_supporting_evidence_is_rejected():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=["E99"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    try:
        scorer.score(
            hypotheses=[hypothesis],
            evidence=create_evidence(),
        )
        assert False
    except ValueError as exc:
        assert "E99" in str(exc)


def test_unknown_contradicting_evidence_is_rejected():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Test",
        explanation="Test",
        supporting_evidence=[],
        contradicting_evidence=["E99"],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    try:
        scorer.score(
            hypotheses=[hypothesis],
            evidence=create_evidence(),
        )
        assert False
    except ValueError as exc:
        assert "E99" in str(exc)