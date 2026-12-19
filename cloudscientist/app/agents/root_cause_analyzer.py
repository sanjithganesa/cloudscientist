from typing import List, Optional

from app.models.causal_graph import CausalGraph
from app.models.challenge import HypothesisChallenge
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.root_cause import RootCauseAnalysis


class RootCauseAnalyzer:
    """Produce an evidence-validated root-cause analysis."""

    def analyze(
        self,
        hypotheses: List[Hypothesis],
        challenges: List[HypothesisChallenge],
        causal_graph: CausalGraph,
        evidence: Optional[List[Evidence]] = None,
    ) -> RootCauseAnalysis:

        # 1. Handle incidents for which no hypotheses were generated.
        if not hypotheses:
            return RootCauseAnalysis(
                primary_hypothesis_id="NONE",
                primary_hypothesis="No plausible root cause identified",
                confidence=0.0,
                evidence_sufficiency="insufficient",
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

        # 2. Build an evidence lookup when evidence is supplied.
        evidence_by_id = (
            {item.evidence_id: item for item in evidence}
            if evidence is not None
            else None
        )

        # 3. Prefer hypotheses with at least one valid supporting
        # evidence reference when an evidence list is available.
        if evidence_by_id is not None:
            supported_hypotheses = [
                hypothesis
                for hypothesis in hypotheses
                if any(
                    evidence_id in evidence_by_id
                    for evidence_id in hypothesis.supporting_evidence
                )
            ]

            # If none of the hypotheses has verified supporting
            # evidence, do not arbitrarily select one as the root cause.
            #
            # This is important for ambiguous incidents such as:
            #   - moderately/high database connections
            #   - moderately/high database CPU
            #
            # where the telemetry is relevant but does not establish
            # which mechanism actually caused the incident.
            if not supported_hypotheses:
                return RootCauseAnalysis(
                    primary_hypothesis_id="NONE",
                    primary_hypothesis="No verified root cause identified",
                    confidence=0.0,
                    evidence_sufficiency="insufficient",
                    reasoning=[],
                    supporting_evidence=[],
                    contradicting_evidence=[],
                    unresolved_questions=[
                        (
                            "None of the proposed hypotheses has "
                            "verified supporting evidence."
                        ),
                        (
                            "Additional evidence is required to "
                            "distinguish between the competing hypotheses."
                        ),
                    ],
                    conclusion=(
                        "The available evidence is insufficient "
                        "to verify a root cause."
                    ),
                )

            candidates = supported_hypotheses

        else:
            # Preserve backward compatibility for legacy callers
            # that do not provide the observed evidence list.
            candidates = hypotheses

        # Among eligible candidates, identify the highest confidence.
        highest_confidence = max(
            hypothesis.confidence
            for hypothesis in candidates
        )

        top_candidates = [
            hypothesis
            for hypothesis in candidates
            if hypothesis.confidence == highest_confidence
        ]

        # Avoid arbitrarily selecting between equally ranked hypotheses.
        if len(top_candidates) > 1:
            candidate_names = [
                hypothesis.title
                for hypothesis in top_candidates
            ]

            return RootCauseAnalysis(
                primary_hypothesis_id="NONE",
                primary_hypothesis="Ambiguous root cause",
                confidence=0.0,
                evidence_sufficiency="insufficient",
                reasoning=[],
                supporting_evidence=[],
                contradicting_evidence=[],
                unresolved_questions=[
                    (
                        "Multiple hypotheses have equal highest confidence: "
                        + ", ".join(candidate_names)
                    ),
                    (
                        "Additional evidence is required to distinguish "
                        "between these hypotheses."
                    ),
                ],
                conclusion=(
                    "The investigation is ambiguous because multiple "
                    "hypotheses have equal confidence. No root cause "
                    "can be selected without additional evidence."
                ),
            )

        primary = top_candidates[0]

        # 4. Find the challenge associated with the selected hypothesis.
        primary_challenge = next(
            (
                challenge
                for challenge in challenges
                if challenge.hypothesis_id == primary.hypothesis_id
            ),
            None,
        )

        # 5. Collect references from the hypothesis and its graph edges.
        reasoning = list(primary.supporting_evidence)
        hypothesis_node_id = f"hypothesis-{primary.hypothesis_id}"

        for edge in causal_graph.edges:
            if (
                edge.source == hypothesis_node_id
                or edge.target == hypothesis_node_id
            ):
                reasoning.extend(edge.evidence)

        # Preserve order while removing duplicate references.
        reasoning = list(dict.fromkeys(reasoning))

        # 6. Begin with the hypothesis's evidence references.
        unresolved_questions = list(primary.missing_evidence)
        contradicting_evidence = list(
            primary.contradicting_evidence
        )

        unknown_ids = []

        # 7. Validate evidence references when evidence is available.
        if evidence_by_id is not None:
            referenced_ids = set(
                primary.supporting_evidence
                + primary.contradicting_evidence
                + reasoning
            )

            unknown_ids = sorted(
                referenced_ids - set(evidence_by_id)
            )

            for evidence_id in unknown_ids:
                unresolved_questions.append(
                    f"Evidence reference '{evidence_id}' "
                    "does not match any supplied evidence."
                )

            valid_ids = set(evidence_by_id)

            # Only return references that exist in the supplied evidence.
            reasoning = [
                evidence_id
                for evidence_id in reasoning
                if evidence_id in valid_ids
            ]

            supporting_evidence = [
                evidence_id
                for evidence_id in primary.supporting_evidence
                if evidence_id in valid_ids
            ]

            contradicting_evidence = [
                evidence_id
                for evidence_id in primary.contradicting_evidence
                if evidence_id in valid_ids
            ]

        else:
            # Backward compatibility for callers without an evidence list.
            supporting_evidence = list(
                primary.supporting_evidence
            )

        # 8. Incorporate the complete challenge for the selected hypothesis.
        if primary_challenge is not None:
            unresolved_questions.append(
                f"Hypothesis challenge: {primary_challenge.challenge}"
            )

            unresolved_questions.extend(
                primary_challenge.weaknesses
            )

            unresolved_questions.extend(
                f"Required evidence: {required}"
                for required in primary_challenge.required_evidence
            )

            unresolved_questions.extend(
                f"Alternative explanation: {alternative}"
                for alternative in (
                    primary_challenge.alternative_explanations
                )
            )

        # 9. Flag a lack of verified support.
        if not supporting_evidence:
            if evidence_by_id is not None:
                unresolved_questions.append(
                    "The selected hypothesis has no verified "
                    "supporting evidence reference."
                )
            else:
                unresolved_questions.append(
                    "The selected hypothesis has no supporting evidence."
                )

        # Preserve order and avoid repeated follow-up questions.
        unresolved_questions = list(
            dict.fromkeys(unresolved_questions)
        )

        # 10. Determine evidence limitations.
        has_contradictions = bool(contradicting_evidence)
        has_missing_evidence = bool(primary.missing_evidence)
        has_unknown_references = bool(unknown_ids)

        has_challenge_weaknesses = (
            primary_challenge is not None
            and bool(primary_challenge.weaknesses)
        )

        has_challenge_requirements = (
            primary_challenge is not None
            and bool(primary_challenge.required_evidence)
        )

        has_challenge_alternatives = (
            primary_challenge is not None
            and bool(primary_challenge.alternative_explanations)
        )

        has_unresolved_challenges = any(
            (
                has_challenge_weaknesses,
                has_challenge_requirements,
                has_challenge_alternatives,
            )
        )

        # 11. Build a conclusion that reflects the evidence limitations.
        if has_contradictions:
            conclusion = (
                f"'{primary.title}' has the highest confidence score "
                f"({primary.confidence:.2f}), but recorded contradictory "
                "evidence exists. The root cause remains unconfirmed."
            )

        elif has_unknown_references:
            conclusion = (
                f"'{primary.title}' has the highest confidence score "
                f"({primary.confidence:.2f}), but some evidence references "
                "could not be verified against the supplied evidence. "
                "The root cause remains unconfirmed."
            )

        elif not supporting_evidence:
            conclusion = (
                f"'{primary.title}' has the highest confidence score "
                f"({primary.confidence:.2f}), but no verified supporting "
                "evidence is available. The root cause remains unconfirmed."
            )

        elif (
            has_missing_evidence
            or has_unresolved_challenges
        ):
            conclusion = (
                f"'{primary.title}' is the leading hypothesis with a "
                f"confidence score of {primary.confidence:.2f}, but "
                "the investigation has unresolved evidence limitations "
                "or competing explanations. The root cause remains "
                "unconfirmed."
            )

        elif primary.confidence >= 0.70:
            conclusion = (
                f"Current evidence supports '{primary.title}' with a "
                f"confidence score of {primary.confidence:.2f}. "
                "This is a leading hypothesis, not a confirmed root cause."
            )

        elif primary.confidence >= 0.40:
            conclusion = (
                f"'{primary.title}' is the leading hypothesis with a "
                f"confidence score of {primary.confidence:.2f}, but "
                "the root cause remains unconfirmed."
            )

        else:
            conclusion = (
                f"Confidence in '{primary.title}' is limited "
                f"({primary.confidence:.2f}). Additional investigation "
                "is required."
            )

        # 12. Determine whether the available evidence is sufficient.
        evidence_sufficiency = (
            "sufficient"
            if (
                bool(supporting_evidence)
                and not has_contradictions
                and not has_unknown_references
                and not has_missing_evidence
                and not has_unresolved_challenges
            )
            else "insufficient"
        )

        # 13. Return the root-cause analysis.
        return RootCauseAnalysis(
            primary_hypothesis_id=primary.hypothesis_id,
            primary_hypothesis=primary.title,
            confidence=primary.confidence,
            evidence_sufficiency=evidence_sufficiency,
            reasoning=reasoning,
            supporting_evidence=supporting_evidence,
            contradicting_evidence=contradicting_evidence,
            unresolved_questions=unresolved_questions,
            conclusion=conclusion,
        )