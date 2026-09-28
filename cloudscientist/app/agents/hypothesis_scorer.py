from typing import Dict, List

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis


class HypothesisScorer:

    SUPPORT_WEIGHTS: Dict[str, float] = {
        "strong": 0.35,
        "moderate": 0.20,
        "weak": 0.10,
    }

    CONTRADICTION_WEIGHTS: Dict[str, float] = {
        "strong": 0.35,
        "moderate": 0.20,
        "weak": 0.10,
    }

    MISSING_EVIDENCE_PENALTY = 0.05

    def score(
        self,
        hypotheses: List[Hypothesis],
        evidence: List[Evidence],
    ) -> List[Hypothesis]:

        # ---------------------------------------------------------
        # Build evidence lookup
        # ---------------------------------------------------------

        evidence_by_id = {
            item.evidence_id: item
            for item in evidence
        }

        scored_hypotheses = []

        for hypothesis in hypotheses:

            score = 0.0

            # -----------------------------------------------------
            # Supporting evidence
            # -----------------------------------------------------

            for evidence_id in hypothesis.supporting_evidence:

                observed_evidence = evidence_by_id.get(
                    evidence_id
                )

                if observed_evidence is None:
                    raise ValueError(
                        f"Hypothesis "
                        f"{hypothesis.hypothesis_id} references "
                        f"unknown supporting evidence ID: "
                        f"{evidence_id}"
                    )

                score += self.SUPPORT_WEIGHTS[
                    observed_evidence.strength
                ]

            # -----------------------------------------------------
            # Contradicting evidence
            # -----------------------------------------------------

            for evidence_id in hypothesis.contradicting_evidence:

                observed_evidence = evidence_by_id.get(
                    evidence_id
                )

                if observed_evidence is None:
                    raise ValueError(
                        f"Hypothesis "
                        f"{hypothesis.hypothesis_id} references "
                        f"unknown contradicting evidence ID: "
                        f"{evidence_id}"
                    )

                score -= self.CONTRADICTION_WEIGHTS[
                    observed_evidence.strength
                ]

            # -----------------------------------------------------
            # Missing evidence
            # -----------------------------------------------------

            missing_count = len(
                hypothesis.missing_evidence
            )

            score -= (
                missing_count
                * self.MISSING_EVIDENCE_PENALTY
            )

            # -----------------------------------------------------
            # Clamp score
            # -----------------------------------------------------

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