
from typing import List

from app.models.hypothesis import Hypothesis
from app.models.challenge import HypothesisChallenge


class HypothesisChallenger:
    """Evaluate hypothesis evidence integrity and expose uncertainty."""

    def challenge(
        self,
        hypotheses: List[Hypothesis],
        evidence: list | None = None,
    ) -> List[HypothesisChallenge]:
        challenges = []

        evidence_items = evidence or []
        evidence_by_id = {
            item.evidence_id: item
            for item in evidence_items
        }
        known_ids = set(evidence_by_id)

        for hypothesis in hypotheses:
            weaknesses = []
            alternative_explanations = []
            required_evidence = list(hypothesis.missing_evidence)

            supporting = list(hypothesis.supporting_evidence)
            contradicting = list(hypothesis.contradicting_evidence)

            supporting_ids = set(supporting)
            contradicting_ids = set(contradicting)

            referenced_ids = supporting_ids | contradicting_ids
            unknown_ids = sorted(referenced_ids - known_ids)
            overlapping_ids = sorted(
                supporting_ids & contradicting_ids
            )

            # 1. Supporting evidence
            if not supporting:
                weaknesses.append(
                    "No supporting evidence is recorded for this hypothesis."
                )
                required_evidence.append(
                    "Collect evidence that directly tests the proposed cause."
                )
            else:
                weaknesses.append(
                    "Supporting evidence alone does not establish causation."
                )

            # 2. Evidence reference integrity
            if evidence is not None:
                if unknown_ids:
                    weaknesses.append(
                        "Some referenced evidence IDs were not supplied: "
                        f"{unknown_ids}."
                    )
                    required_evidence.extend(
                        f"Retrieve or verify evidence {evidence_id}."
                        for evidence_id in unknown_ids
                    )

                if overlapping_ids:
                    weaknesses.append(
                        "Evidence IDs appear as both supporting and "
                        f"contradicting: {overlapping_ids}."
                    )
                    required_evidence.append(
                        "Review the conflicting evidence classifications."
                    )

                duplicate_support = sorted(
                    evidence_id
                    for evidence_id in set(supporting)
                    if supporting.count(evidence_id) > 1
                )
                duplicate_contradicting = sorted(
                    evidence_id
                    for evidence_id in set(contradicting)
                    if contradicting.count(evidence_id) > 1
                )

                if duplicate_support or duplicate_contradicting:
                    weaknesses.append(
                        "Evidence references contain duplicates."
                    )

            # 3. Contradicting evidence
            if contradicting:
                weaknesses.append(
                    "Recorded contradicting evidence must be reconciled."
                )
                alternative_explanations.append(
                    "The proposed cause may not explain all observed evidence."
                )
            else:
                weaknesses.append(
                    "No contradicting evidence is recorded; this does not "
                    "establish that contradictory evidence is absent."
                )
                required_evidence.append(
                    "Search available metrics and logs for evidence that "
                    "could weaken or falsify this hypothesis."
                )

            # 4. Missing evidence
            if hypothesis.missing_evidence:
                weaknesses.append(
                    "Evidence required to verify the hypothesis remains "
                    "unavailable."
                )

            # 5. Alternative explanations
            alternative_explanations.append(
                "A different underlying condition may produce the same "
                "symptoms; compare competing hypotheses against the evidence."
            )

            # 6. Challenge summary
            if unknown_ids or overlapping_ids:
                challenge = (
                    f"'{hypothesis.title}' has evidence-reference integrity "
                    "issues that should be resolved before relying on it."
                )
            elif contradicting:
                challenge = (
                    f"'{hypothesis.title}' requires further investigation "
                    "because contradicting evidence is recorded."
                )
            elif not supporting:
                challenge = (
                    f"'{hypothesis.title}' lacks recorded supporting "
                    "evidence and should remain unconfirmed."
                )
            elif hypothesis.missing_evidence:
                challenge = (
                    f"'{hypothesis.title}' remains unconfirmed because "
                    "additional evidence is required."
                )
            else:
                challenge = (
                    f"'{hypothesis.title}' has supporting evidence, but "
                    "causation and competing explanations require "
                    "independent verification."
                )

            # 7. Deduplicate while preserving order
            weaknesses = list(dict.fromkeys(weaknesses))
            alternative_explanations = list(
                dict.fromkeys(alternative_explanations)
            )
            required_evidence = list(
                dict.fromkeys(required_evidence)
            )

            challenges.append(
                HypothesisChallenge(
                    hypothesis_id=hypothesis.hypothesis_id,
                    challenge=challenge,
                    weaknesses=weaknesses,
                    alternative_explanations=alternative_explanations,
                    required_evidence=required_evidence,
                )
            )

        return challenges