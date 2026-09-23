from app.agents.hypothesis_scorer import (
    HypothesisScorer,
)
from app.models.hypothesis import Hypothesis


def test_hypothesis_scoring():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Database connection pool exhaustion",
        explanation=(
            "Database connection pool "
            "may have reached capacity."
        ),
        supporting_evidence=[
            "Database connections increased.",
            "Connection acquisition failed.",
            "Evidence occurred during incident.",
        ],
        contradicting_evidence=[],
        missing_evidence=[
            "Configured connection pool size",
        ],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    results = scorer.score(
        [hypothesis]
    )

    scored = results[0]

    assert scored.confidence == 0.55


def test_contradicting_evidence_reduces_score():

    hypothesis = Hypothesis(
        hypothesis_id="H2",
        title="Database CPU saturation",
        explanation=(
            "High CPU may have caused "
            "database responsiveness problems."
        ),
        supporting_evidence=[
            "Database CPU increased.",
        ],
        contradicting_evidence=[
            "Database CPU remained at 42%.",
        ],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    results = scorer.score(
        [hypothesis]
    )

    scored = results[0]

    assert scored.confidence == 0.0


def test_score_is_clamped_to_valid_range():

    hypothesis = Hypothesis(
        hypothesis_id="H3",
        title="Test hypothesis",
        explanation="Test.",
        supporting_evidence=[
            "Evidence 1",
            "Evidence 2",
            "Evidence 3",
            "Evidence 4",
            "Evidence 5",
            "Evidence 6",
        ],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.0,
    )

    scorer = HypothesisScorer()

    results = scorer.score(
        [hypothesis]
    )

    scored = results[0]

    assert scored.confidence == 1.0