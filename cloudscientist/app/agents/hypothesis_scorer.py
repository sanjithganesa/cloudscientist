from typing import List

from app.models.hypothesis import Hypothesis


class HypothesisScorer:

    def score(
        self,
        hypotheses: List[Hypothesis],
    ) -> List[Hypothesis]:

        scored_hypotheses = []

        for hypothesis in hypotheses:

            score = 0.0

            #supporting evidence 

            supporting_count = len(
                hypothesis.supporting_evidence
            )

            score += (
                supporting_count * 0.20
            )

            # -----------------------------------------
            # Contradicting evidence
            # -----------------------------------------

            contradicting_count = len(
                hypothesis.contradicting_evidence
            )

            score -= (
                contradicting_count * 0.20
            )

            # -----------------------------------------
            # Missing evidence
            # -----------------------------------------

            missing_count = len(
                hypothesis.missing_evidence
            )

            score -= (
                missing_count * 0.05
            )

            # -----------------------------------------
            # Clamp score
            # -----------------------------------------

            score = max(
                0.0,
                min(1.0, score),
            )

            scored_hypotheses.append(
                hypothesis.model_copy(
                    update={
                        "confidence": round(
                            score,
                            2,
                        )
                    }
                )
            )

        return scored_hypotheses


#Simple formula (not the actual one)