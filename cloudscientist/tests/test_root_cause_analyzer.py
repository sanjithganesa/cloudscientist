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

from app.models.hypothesis import Hypothesis


def test_root_cause_analyzer_identifies_primary_hypothesis():

    hypotheses = [
        Hypothesis(
            hypothesis_id="H1",
            title="Database connection pool exhaustion",
            explanation=(
                "The database connection pool may "
                "have reached its capacity."
            ),
            supporting_evidence=[
                "Database connections increased to 495.",
                "Application failed to acquire a database connection.",
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Configured database connection pool size",
            ],
            confidence=0.55,
        ),
        Hypothesis(
            hypothesis_id="H2",
            title="Database CPU saturation",
            explanation=(
                "High database CPU utilization "
                "could reduce responsiveness."
            ),
            supporting_evidence=[],
            contradicting_evidence=[
                "Database CPU utilization was only 42%."
            ],
            missing_evidence=[
                "Database CPU utilization over a longer time window"
            ],
            confidence=0.0,
        ),
        Hypothesis(
            hypothesis_id="H3",
            title="Recent deployment caused application failure",
            explanation=(
                "A recent deployment may have "
                "introduced a problematic change."
            ),
            supporting_evidence=[
                "Deployment occurred 5 minutes before the incident."
            ],
            contradicting_evidence=[],
            missing_evidence=[
                "Application changes introduced in deployment v42",
                "Comparison with deployment v41",
            ],
            confidence=0.10,
        ),
    ]

    challenges = [
        HypothesisChallenge(
            hypothesis_id="H1",
            challenge=(
                "The evidence does not yet prove "
                "that the pool was exhausted."
            ),
            weaknesses=[
                "Connection count alone does not prove exhaustion."
            ],
            alternative_explanations=[
                "A connection leak could explain the increase."
            ],
            required_evidence=[
                "Configured maximum database connection pool size"
            ],
        ),
        HypothesisChallenge(
            hypothesis_id="H2",
            challenge=(
                "The current evidence contradicts CPU saturation."
            ),
            weaknesses=[
                "CPU remained at 42%."
            ],
            alternative_explanations=[
                "Connection contention could explain the issue."
            ],
            required_evidence=[
                "Database CPU utilization over a longer time window"
            ],
        ),
        HypothesisChallenge(
            hypothesis_id="H3",
            challenge=(
                "Temporal correlation does not establish causation."
            ),
            weaknesses=[
                "Deployment timing alone is insufficient."
            ],
            alternative_explanations=[
                "An independent database issue may have occurred."
            ],
            required_evidence=[
                "Changes introduced by deployment v42",
                "Comparison with deployment v41",
            ],
        ),
    ]

    causal_graph = CausalGraph(
        nodes=[
            CausalNode(
                node_id="h1-connection-pool",
                node_type="hypothesis",
                label="Database connection pool exhaustion",
                description=(
                    "The database connection pool "
                    "may have reached capacity."
                ),
            )
        ],
        edges=[
            CausalEdge(
                source="database-connections",
                target="h1-connection-pool",
                relationship="supports",
                evidence=[
                    "Database connections increased to 495."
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
        == "H1"
    )

    assert (
        result.primary_hypothesis
        == "Database connection pool exhaustion"
    )

    assert result.confidence == 0.55

    assert (
        "Database connections increased to 495."
        in result.supporting_evidence
    )

    assert (
        "Configured database connection pool size"
        in result.unresolved_questions
    )

    assert (
        "Current evidence moderately supports"
        in result.conclusion
    )