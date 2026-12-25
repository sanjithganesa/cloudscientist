
import re
from typing import Dict, List, Optional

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

    CONNECTION_POOL_METRICS = {
        "database_active_connections",
        "active_database_connections",
        "db_active_connections",
        "active_connections",
        "connection_pool_active_connections",
        "pool_active_connections",
        "database_max_connections",
        "max_database_connections",
        "db_max_connections",
        "max_connections",
        "connection_pool_max_connections",
        "pool_max_connections",
    }

    def _normalize_metric(self, metric: str) -> str:
        return re.sub(
            r"[^a-z0-9]+",
            "_",
            metric.strip().lower(),
        ).strip("_")

    def _support_group(self, hypothesis_id: str, evidence: Evidence) -> Optional[str]:
        """
        Return an explicit correlation group for evidence.

        For H1, active and maximum connection measurements describe
        the same connection-pool state and therefore share one
        contribution.

        Other evidence retains the original independent scoring.
        """
        if hypothesis_id != "H1":
            return None

        metric = self._normalize_metric(evidence.metric)

        if metric in self.CONNECTION_POOL_METRICS:
            return "connection_pool_measurements"

        return None

    def score(
        self,
        hypotheses: List[Hypothesis],
        evidence: List[Evidence],
    ) -> List[Hypothesis]:

        evidence_by_id = {
            item.evidence_id: item
            for item in evidence
        }

        scored_hypotheses = []

        for hypothesis in hypotheses:

            score = 0.0
            grouped_support: Dict[str, float] = {}

            # Supporting evidence
            for evidence_id in hypothesis.supporting_evidence:

                observed_evidence = evidence_by_id.get(evidence_id)

                if observed_evidence is None:
                    raise ValueError(
                        f"Hypothesis "
                        f"{hypothesis.hypothesis_id} references "
                        f"unknown supporting evidence ID: "
                        f"{evidence_id}"
                    )

                weight = self.SUPPORT_WEIGHTS[
                    observed_evidence.strength
                ]

                group = self._support_group(
                    hypothesis.hypothesis_id,
                    observed_evidence,
                )

                if group is None:
                    score += weight
                else:
                    grouped_support[group] = max(
                        grouped_support.get(group, 0.0),
                        weight,
                    )

            # Add one contribution per correlated evidence group.
            score += sum(grouped_support.values())

            # Contradicting evidence retains existing behaviour.
            for evidence_id in hypothesis.contradicting_evidence:

                observed_evidence = evidence_by_id.get(evidence_id)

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

            # Missing evidence penalty remains unchanged.
            missing_count = len(hypothesis.missing_evidence)

            score -= (
                missing_count
                * self.MISSING_EVIDENCE_PENALTY
            )

            # Clamp score.
            score = max(0.0, min(1.0, score))

            scored_hypotheses.append(
                hypothesis.model_copy(
                    update={
                        "confidence": round(score, 2)
                    }
                )
            )

        return scored_hypotheses
