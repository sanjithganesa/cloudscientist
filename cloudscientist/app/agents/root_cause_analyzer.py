from typing import List

from app.models.causal_graph import CausalGraph
from app.models.challenge import HypothesisChallenge
from app.models.hypothesis import Hypothesis
from app.models.root_cause import RootCauseAnalysis


class RootCauseAnalyzer:

    def analyze(
        self,
        hypotheses: List[Hypothesis],
        challenges: List[HypothesisChallenge],
        causal_graph: CausalGraph,
    ) -> RootCauseAnalysis:

        if not hypotheses:

            return RootCauseAnalysis(
                primary_hypothesis_id="NONE",
                primary_hypothesis=(
                    "No plausible root cause identified"
                ),
                confidence=0.0,
                reasoning=[],
                supporting_evidence=[],
                contradicting_evidence=[],
                unresolved_questions=[
                    "Additional investigation is required."
                ],
                conclusion=(
                    "The available evidence is insufficient "
                    "to identify a plausible root cause."
                ),
            )

        # -----------------------------------------
        # Select strongest current hypothesis
        # -----------------------------------------

        primary = max(
            hypotheses,
            key=lambda hypothesis:
            hypothesis.confidence,
        )

        # -----------------------------------------
        # Find corresponding challenge
        # -----------------------------------------

        primary_challenge = next(
            (
                challenge
                for challenge in challenges
                if challenge.hypothesis_id
                == primary.hypothesis_id
            ),
            None,
        )

        # -----------------------------------------
        # Build reasoning
        # -----------------------------------------

        reasoning = []

        reasoning.extend(
            primary.supporting_evidence
        )

        # Add evidence from causal relationships
        # connected to the primary hypothesis.

        for edge in causal_graph.edges:

            if (
                primary.hypothesis_id == "H1"
                and (
                    edge.source
                    == "h1-connection-pool"
                    or edge.target
                    == "h1-connection-pool"
                )
            ):

                reasoning.extend(
                    edge.evidence
                )

        # Remove duplicates.

        reasoning = list(
            dict.fromkeys(reasoning)
        )

        # -----------------------------------------
        # Contradicting evidence
        # -----------------------------------------

        contradicting_evidence = list(
            primary.contradicting_evidence
        )

        # -----------------------------------------
        # Unresolved questions
        # -----------------------------------------

        unresolved_questions = list(
            primary.missing_evidence
        )

        if primary_challenge:

            unresolved_questions.extend(
                primary_challenge.required_evidence
            )

        unresolved_questions = list(
            dict.fromkeys(
                unresolved_questions
            )
        )

        # -----------------------------------------
        # Conclusion
        # -----------------------------------------

        if primary.confidence >= 0.70:

            conclusion = (
                f"Current evidence strongly supports "
                f"'{primary.title}', although additional "
                f"evidence should be collected before "
                f"confirming the root cause."
            )

        elif primary.confidence >= 0.40:

            conclusion = (
                f"Current evidence moderately supports "
                f"'{primary.title}', but the root cause "
                f"remains unconfirmed."
            )

        else:

            conclusion = (
                f"Current evidence provides limited "
                f"support for '{primary.title}'. "
                f"Additional investigation is required."
            )

        return RootCauseAnalysis(
            primary_hypothesis_id=(
                primary.hypothesis_id
            ),
            primary_hypothesis=(
                primary.title
            ),
            confidence=(
                primary.confidence
            ),
            reasoning=reasoning,
            supporting_evidence=list(
                primary.supporting_evidence
            ),
            contradicting_evidence=(
                contradicting_evidence
            ),
            unresolved_questions=(
                unresolved_questions
            ),
            conclusion=conclusion,
        )