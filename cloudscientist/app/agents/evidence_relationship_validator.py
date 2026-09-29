
from typing import List, Optional

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis


class EvidenceRelationshipValidator:
    """
    Conservatively validates evidence relationships before scoring.

    Evidence with no established relationship remains neutral:
    it is removed from supporting/contradicting lists rather than
    being forced into either category.
    """

    def validate(
        self,
        hypotheses: List[Hypothesis],
        evidence: List[Evidence],
    ) -> List[Hypothesis]:
        evidence_by_id = {
            item.evidence_id: item
            for item in evidence
        }

        if len(evidence_by_id) != len(evidence):
            raise ValueError("Duplicate evidence IDs detected.")

        validated = []

        for hypothesis in hypotheses:
            supporting = list(hypothesis.supporting_evidence)
            contradicting = list(hypothesis.contradicting_evidence)

            if len(supporting) != len(set(supporting)):
                raise ValueError(
                    f"Duplicate supporting evidence in "
                    f"{hypothesis.hypothesis_id}"
                )

            if len(contradicting) != len(set(contradicting)):
                raise ValueError(
                    f"Duplicate contradicting evidence in "
                    f"{hypothesis.hypothesis_id}"
                )

            overlap = set(supporting) & set(contradicting)

            if overlap:
                raise ValueError(
                    f"Evidence cannot support and contradict the same "
                    f"hypothesis: {sorted(overlap)}"
                )

            referenced_ids = set(supporting) | set(contradicting)

            unknown_ids = referenced_ids - set(evidence_by_id)

            if unknown_ids:
                raise ValueError(
                    f"Hypothesis {hypothesis.hypothesis_id} references "
                    f"unknown evidence IDs: {sorted(unknown_ids)}"
                )

            # Preserve the existing classifications unless a specific,
            # conservative neutrality rule applies.
            neutral_ids = set()

            for evidence_id in referenced_ids:
                item = evidence_by_id[evidence_id]

                if self._is_neutral_for_hypothesis(
                    hypothesis,
                    item,
                ):
                    neutral_ids.add(evidence_id)

            updated_supporting = [
                evidence_id
                for evidence_id in supporting
                if evidence_id not in neutral_ids
            ]

            updated_contradicting = [
                evidence_id
                for evidence_id in contradicting
                if evidence_id not in neutral_ids
            ]

            validated.append(
                hypothesis.model_copy(
                    update={
                        "supporting_evidence": updated_supporting,
                        "contradicting_evidence": updated_contradicting,
                    }
                )
            )

        return validated

    @staticmethod
    def _is_neutral_for_hypothesis(
        hypothesis: Hypothesis,
        evidence: Evidence,
    ) -> bool:
        """
        Apply only explicitly defined neutrality rules.

        Initial rule: moderate or low database CPU utilization does not,
        by itself, disprove connection pool exhaustion.

        This rule is intentionally narrow; other relationships require
        additional domain-specific rules.
        """
        hypothesis_text = (
            f"{hypothesis.title} {hypothesis.explanation}"
        ).lower()

        evidence_text = (
            f"{evidence.metric} {evidence.description} {evidence.source}"
        ).lower()

        is_pool_hypothesis = any(
            phrase in hypothesis_text
            for phrase in (
                "connection pool exhaustion",
                "connection pool exhausted",
                "connection exhaustion",
                "connection pool",
            )
        )

        is_cpu_evidence = any(
            phrase in evidence_text
            for phrase in (
                "database cpu",
                "db cpu",
                "cpu utilization",
                "cpu usage",
            )
        )

        if not (is_pool_hypothesis and is_cpu_evidence):
            return False

        cpu_value = EvidenceRelationshipValidator._numeric_value(
            evidence.value
        )

        # Conservative demonstration rule, based on the project's
        # observed example of database CPU at 42%.
        return cpu_value is not None and cpu_value < 80.0

    @staticmethod
    def _numeric_value(value) -> Optional[float]:
        if isinstance(value, bool):
            return None

        if isinstance(value, (int, float)):
            return float(value)

        if isinstance(value, str):
            cleaned = value.strip().replace("%", "")

            try:
                return float(cleaned)
            except ValueError:
                return None

        return None