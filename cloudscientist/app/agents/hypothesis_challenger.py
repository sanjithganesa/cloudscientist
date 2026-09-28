from typing import List

from app.models.hypothesis import Hypothesis
from app.models.challenge import HypothesisChallenge


class HypothesisChallenger:

    def challenge(
        self,
        hypotheses: List[Hypothesis],
    ) -> List[HypothesisChallenge]:

        challenges = []

        for hypothesis in hypotheses:

            weaknesses = []
            alternative_explanations = []
            required_evidence = []

            # --------------------------------------------------
            # 1. Supporting evidence
            # --------------------------------------------------

            if not hypothesis.supporting_evidence:

                weaknesses.append(
                    "The hypothesis currently has no "
                    "supporting evidence."
                )

            else:

                weaknesses.append(
                    "The available supporting evidence "
                    "does not independently prove causation."
                )

            # --------------------------------------------------
            # 2. Contradicting evidence
            # --------------------------------------------------

            if hypothesis.contradicting_evidence:

                weaknesses.append(
                    "The hypothesis has evidence that "
                    "contradicts part of its explanation."
                )

            # --------------------------------------------------
            # 3. Missing evidence
            # --------------------------------------------------

            if hypothesis.missing_evidence:

                required_evidence.extend(
                    hypothesis.missing_evidence
                )

                weaknesses.append(
                    "Important evidence required to "
                    "confirm the hypothesis is still missing."
                )

            # --------------------------------------------------
            # 4. Alternative explanation
            # --------------------------------------------------

            alternative_explanations.append(
                (
                    "Another underlying condition could "
                    "produce the same observed symptoms "
                    "without this hypothesis being the "
                    "primary cause."
                )
            )

            # --------------------------------------------------
            # 5. Generic challenge
            # --------------------------------------------------

            if hypothesis.contradicting_evidence:

                challenge = (
                    f"The hypothesis '{hypothesis.title}' "
                    "is not established because some "
                    "observed evidence contradicts it."
                )

            elif hypothesis.missing_evidence:

                challenge = (
                    f"The hypothesis '{hypothesis.title}' "
                    "is not yet proven because the available "
                    "evidence is incomplete."
                )

            elif hypothesis.supporting_evidence:

                challenge = (
                    f"The hypothesis '{hypothesis.title}' "
                    "has supporting evidence, but that "
                    "evidence does not yet prove causation."
                )

            else:

                challenge = (
                    f"The hypothesis '{hypothesis.title}' "
                    "currently lacks sufficient evidence."
                )

            # --------------------------------------------------
            # 6. Remove duplicates
            # --------------------------------------------------

            weaknesses = list(
                dict.fromkeys(weaknesses)
            )

            alternative_explanations = list(
                dict.fromkeys(
                    alternative_explanations
                )
            )

            required_evidence = list(
                dict.fromkeys(required_evidence)
            )

            # --------------------------------------------------
            # 7. Build challenge
            # --------------------------------------------------

            challenges.append(
                HypothesisChallenge(
                    hypothesis_id=hypothesis.hypothesis_id,
                    challenge=challenge,
                    weaknesses=weaknesses,
                    alternative_explanations=(
                        alternative_explanations
                    ),
                    required_evidence=required_evidence,
                )
            )

        return challenges