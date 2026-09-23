from app.agents.hypothesis_challenger import (
    HypothesisChallenger,
)
from app.models.hypothesis import Hypothesis


def test_challenger_generates_challenges():

    hypotheses = [
        Hypothesis(
            hypothesis_id="H1",
            title="Database connection pool exhaustion",
            explanation=(
                "Database connection pool "
                "may have reached capacity."
            ),
            supporting_evidence=[
                "Database connections increased.",
                "Connection acquisition failed.",
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Configured connection pool size",
            ],
            confidence=0.55,
        ),
        Hypothesis(
            hypothesis_id="H2",
            title="Database CPU saturation",
            explanation=(
                "High database CPU may have "
                "caused database problems."
            ),
            supporting_evidence=[],
            contradicting_evidence=[
                "Database CPU remained at 42%.",
            ],
            missing_evidence=[
                "Longer CPU history",
            ],
            confidence=0.0,
        ),
        Hypothesis(
            hypothesis_id="H3",
            title=(
                "Recent deployment caused "
                "application failure"
            ),
            explanation=(
                "Deployment v42 may have "
                "introduced a failure."
            ),
            supporting_evidence=[
                "Deployment occurred 5 minutes "
                "before the incident."
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Changes introduced by v42",
                "Comparison with v41",
            ],
            confidence=0.10,
        ),
    ]

    challenger = HypothesisChallenger()

    challenges = challenger.challenge(
        hypotheses
    )

    assert len(challenges) == 3


def test_h1_is_challenged():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Database connection pool exhaustion",
        explanation="Test.",
        supporting_evidence=[
            "Connections increased."
        ],
        contradicting_evidence=[],
        missing_evidence=[
            "Pool size"
        ],
        confidence=0.55,
    )

    challenger = HypothesisChallenger()

    result = challenger.challenge(
        [hypothesis]
    )

    challenge = result[0]

    assert challenge.hypothesis_id == "H1"

    assert (
        "does not yet prove"
        in challenge.challenge
    )

    assert len(
        challenge.weaknesses
    ) > 0

    assert len(
        challenge.alternative_explanations
    ) > 0

    assert len(
        challenge.required_evidence
    ) > 0


def test_h2_is_challenged_by_low_cpu():

    hypothesis = Hypothesis(
        hypothesis_id="H2",
        title="Database CPU saturation",
        explanation="Test.",
        supporting_evidence=[],
        contradicting_evidence=[
            "Database CPU remained at 42%."
        ],
        missing_evidence=[],
        confidence=0.0,
    )

    challenger = HypothesisChallenger()

    result = challenger.challenge(
        [hypothesis]
    )

    challenge = result[0]

    assert challenge.hypothesis_id == "H2"

    assert (
        "contradicts CPU saturation"
        in challenge.challenge
    )


def test_h3_challenges_correlation_vs_causation():

    hypothesis = Hypothesis(
        hypothesis_id="H3",
        title=(
            "Recent deployment caused "
            "application failure"
        ),
        explanation="Test.",
        supporting_evidence=[
            "Deployment occurred 5 minutes before "
            "the incident."
        ],
        contradicting_evidence=[],
        missing_evidence=[
            "Changes introduced by v42"
        ],
        confidence=0.10,
    )

    challenger = HypothesisChallenger()

    result = challenger.challenge(
        [hypothesis]
    )

    challenge = result[0]

    assert challenge.hypothesis_id == "H3"

    assert (
        "does not establish"
        in challenge.challenge
    )

    assert len(
        challenge.required_evidence
    ) == 2