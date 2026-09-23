from typing import List

from app.models.challenge import HypothesisChallenge
from app.models.hypothesis import Hypothesis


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

            # -----------------------------------------
            # H1
            # -----------------------------------------

            if hypothesis.hypothesis_id == "H1":

                weaknesses.append(
                    (
                        "High database connections do not "
                        "prove that the configured connection "
                        "pool limit was reached."
                    )
                )

                alternative_explanations.append(
                    (
                        "A connection leak or unusually "
                        "long-lived connections could have "
                        "caused the increase."
                    )
                )

                required_evidence.append(
                    (
                        "Configured maximum database "
                        "connection pool size"
                    )
                )

                challenge = (
                    "The evidence supports increased "
                    "database connections and connection "
                    "acquisition failures, but does not "
                    "yet prove that the connection pool "
                    "was exhausted."
                )

            # -----------------------------------------
            # H2
            # -----------------------------------------

            elif hypothesis.hypothesis_id == "H2":

                weaknesses.append(
                    (
                        "Database CPU utilization was "
                        "only 42%, which is not consistent "
                        "with CPU saturation."
                    )
                )

                alternative_explanations.append(
                    (
                        "Database connection contention "
                        "could explain the symptoms without "
                        "CPU saturation."
                    )
                )

                required_evidence.append(
                    (
                        "Database CPU utilization over "
                        "a longer time window"
                    )
                )

                challenge = (
                    "The current evidence contradicts "
                    "CPU saturation because database CPU "
                    "remained at 42%."
                )

            # -----------------------------------------
            # H3
            # -----------------------------------------

            elif hypothesis.hypothesis_id == "H3":

                weaknesses.append(
                    (
                        "Temporal proximity between a "
                        "deployment and an incident does "
                        "not prove causation."
                    )
                )

                alternative_explanations.append(
                    (
                        "The incident may have been caused "
                        "by an independent database issue "
                        "that happened after the deployment."
                    )
                )

                required_evidence.extend(
                    [
                        (
                            "Changes introduced by "
                            "deployment v42"
                        ),
                        (
                            "Comparison with deployment v41"
                        ),
                    ]
                )

                challenge = (
                    "The deployment occurred shortly "
                    "before the incident, but temporal "
                    "correlation alone does not establish "
                    "that the deployment caused the failure."
                )

            else:

                challenge = (
                    "No specific challenge rules exist "
                    "for this hypothesis yet."
                )

            challenges.append(
                HypothesisChallenge(
                    hypothesis_id=(
                        hypothesis.hypothesis_id
                    ),
                    challenge=challenge,
                    weaknesses=weaknesses,
                    alternative_explanations=(
                        alternative_explanations
                    ),
                    required_evidence=(
                        required_evidence
                    ),
                )
            )

        return challenges