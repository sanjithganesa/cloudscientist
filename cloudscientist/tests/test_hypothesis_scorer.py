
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


def create_hypothesis(
    hypothesis_id="H1",
    supporting=None,
    contradicting=None,
    missing=None,
):
    return Hypothesis(
        hypothesis_id=hypothesis_id,
        title="Test",
        explanation="Test",
        supporting_evidence=supporting or [],
        contradicting_evidence=contradicting or [],
        missing_evidence=missing or [],
        confidence=0.0,
    )


def test_strong_supporting_evidence():
    result = HypothesisScorer().score(
        [create_hypothesis(supporting=["E1"])],
        create_evidence(),
    )

    assert result[0].confidence == 0.35


def test_evidence_strength_affects_score():
    result = HypothesisScorer().score(
        [create_hypothesis(supporting=["E1", "E2", "E3"])],
        create_evidence(),
    )

    assert result[0].confidence == 0.65


def test_strong_contradiction_reduces_score():
    result = HypothesisScorer().score(
        [
            create_hypothesis(
                supporting=["E1"],
                contradicting=["E1"],
            )
        ],
        create_evidence(),
    )

    assert result[0].confidence == 0.0


def test_missing_evidence_reduces_score():
    result = HypothesisScorer().score(
        [
            create_hypothesis(
                supporting=["E1"],
                missing=[
                    "Configured pool size",
                    "Connection leak metrics",
                ],
            )
        ],
        create_evidence(),
    )

    assert result[0].confidence == 0.25


def test_score_is_clamped_to_one():
    result = HypothesisScorer().score(
        [
            create_hypothesis(
                supporting=["E1", "E2", "E3"]
            )
        ],
        create_evidence(),
    )

    assert result[0].confidence <= 1.0


def test_unknown_supporting_evidence_is_rejected():
    try:
        HypothesisScorer().score(
            [create_hypothesis(supporting=["E99"])],
            create_evidence(),
        )
        assert False
    except ValueError as exc:
        assert "E99" in str(exc)


def test_unknown_contradicting_evidence_is_rejected():
    try:
        HypothesisScorer().score(
            [create_hypothesis(contradicting=["E99"])],
            create_evidence(),
        )
        assert False
    except ValueError as exc:
        assert "E99" in str(exc)


def test_active_and_maximum_connections_share_one_contribution():
    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp="2026-09-22T10:29:00",
            metric="database_active_connections",
            value=98,
            description="Active connections.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="metrics",
            timestamp="2026-09-22T10:29:00",
            metric="database_max_connections",
            value=100,
            description="Maximum connections.",
            strength="strong",
        ),
    ]

    hypothesis = create_hypothesis(supporting=["E1", "E2"])

    result = HypothesisScorer().score([hypothesis], evidence)

    assert result[0].confidence == 0.35


def test_application_error_is_a_separate_support_group():
    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp="2026-09-22T10:29:00",
            metric="database_active_connections",
            value=98,
            description="Active connections.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E2",
            source="metrics",
            timestamp="2026-09-22T10:29:00",
            metric="database_max_connections",
            value=100,
            description="Maximum connections.",
            strength="strong",
        ),
        Evidence(
            evidence_id="E3",
            source="CloudWatch Logs",
            timestamp="2026-09-22T10:31:00",
            metric="application_error",
            value="Connection pool exhausted",
            description="Application could not acquire a connection.",
            strength="strong",
        ),
    ]

    hypothesis = create_hypothesis(supporting=["E1", "E2", "E3"])

    result = HypothesisScorer().score([hypothesis], evidence)

    assert result[0].confidence == 0.70


def test_h2_scoring_remains_unchanged():
    hypothesis = create_hypothesis(
        hypothesis_id="H2",
        supporting=["E2"],
    )

    result = HypothesisScorer().score(
        [hypothesis],
        create_evidence(),
    )

    assert result[0].confidence == 0.20


def test_h1_missing_evidence_penalty_remains_unchanged():
    hypothesis = create_hypothesis(
        supporting=["E1", "E3"],
        missing=["Pool configuration"],
    )

    result = HypothesisScorer().score(
        [hypothesis],
        create_evidence(),
    )

    assert result[0].confidence == 0.40
