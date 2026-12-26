from app.models.hypothesis import Hypothesis


def test_hypothesis_creation():

    hypothesis = Hypothesis(
        hypothesis_id="H1",
        title="Database connection pool exhaustion",
        explanation=(
            "The application exhausted available database "
            "connections, causing requests to wait or fail."
        ),
        supporting_evidence=[
            "Database connections increased from 50 to 495.",
            "Application logs show connection acquisition failures.",
            "API latency increased at the same time.",
        ],
        contradicting_evidence=[
            "Database CPU remained around 42%."
        ],
        missing_evidence=[
            "Database connection pool configuration.",
            "Connection acquisition latency.",
        ],
        confidence=0.87,
    )

    assert hypothesis.hypothesis_id == "H1"
    assert hypothesis.title == "Database connection pool exhaustion"
    assert hypothesis.confidence == 0.87
    assert len(hypothesis.supporting_evidence) == 3
    assert len(hypothesis.contradicting_evidence) == 1
    assert len(hypothesis.missing_evidence) == 2

