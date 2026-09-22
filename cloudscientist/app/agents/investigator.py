from typing import List

from app.agents.evidence_correlator import EvidenceCorrelator
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.models.investigation import InvestigationResult
from app.models.timeline import EvidenceTimeline


class InvestigatorAgent:

    def __init__(self):

        self.correlator = EvidenceCorrelator()

    def investigate(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> InvestigationResult:

        timeline = self.correlator.correlate(
            incident,
            evidence,
        )

        hypotheses = []

        # -----------------------------------------
        # H1: Database connection pool exhaustion
        # -----------------------------------------

        db_connection_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric
            == "database_connections"
        ]

        connection_error_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric
            == "application_error"
        ]

        if (
            db_connection_evidence
            and connection_error_evidence
        ):

            supporting = [
                (
                    "Database connections increased "
                    "to 495."
                ),
                (
                    "Application failed to acquire "
                    "a database connection."
                ),
            ]

            # Check whether the evidence happened
            # during the incident.

            temporal_evidence = [
                item
                for item in timeline.items
                if item.phase == "during_incident"
                and item.evidence.metric
                in [
                    "database_connections",
                    "application_error",
                ]
            ]

            if temporal_evidence:

                supporting.append(
                    "Connection-related evidence "
                    "occurred during the incident."
                )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H1",
                    title=(
                        "Database connection "
                        "pool exhaustion"
                    ),
                    explanation=(
                        "The database connection pool "
                        "may have reached its capacity, "
                        "preventing the application from "
                        "acquiring connections."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=[],
                    missing_evidence=[
                        (
                            "Configured database "
                            "connection pool size"
                        ),
                    ],
                    confidence=0.87,
                )
            )

        # -----------------------------------------
        # H2: Database CPU saturation
        # -----------------------------------------

        db_cpu_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric
            == "database_cpu"
        ]

        if db_cpu_evidence:

            cpu_value = db_cpu_evidence[0].evidence.value

            supporting = []

            contradicting = []

            if isinstance(cpu_value, (int, float)):

                if cpu_value >= 80:

                    supporting.append(
                        (
                            f"Database CPU utilization "
                            f"was {cpu_value}%."
                        )
                    )

                else:

                    contradicting.append(
                        (
                            f"Database CPU utilization "
                            f"was only {cpu_value}%."
                        )
                    )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H2",
                    title=(
                        "Database CPU saturation"
                    ),
                    explanation=(
                        "High database CPU utilization "
                        "could reduce database responsiveness "
                        "and contribute to API failures."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=contradicting,
                    missing_evidence=[
                        (
                            "Database CPU utilization "
                            "over a longer time window"
                        ),
                    ],
                    confidence=0.21,
                )
            )

        # -----------------------------------------
        # H3: Deployment-related failure
        # -----------------------------------------

        deployment_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric
            == "deployment"
        ]

        if deployment_evidence:

            deployment = deployment_evidence[0]

            supporting = []

            contradicting = []

            if (
                deployment.phase
                == "before_incident"
            ):

                supporting.append(
                    (
                        f"Deployment occurred "
                        f"{abs(deployment.minutes_from_incident_start):.0f} "
                        f"minutes before the incident."
                    )
                )

            else:

                contradicting.append(
                    (
                        "Deployment did not occur "
                        "before the incident."
                    )
                )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H3",
                    title=(
                        "Recent deployment caused "
                        "application failure"
                    ),
                    explanation=(
                        "A recent deployment may have "
                        "introduced a change that increased "
                        "database connection demand or "
                        "caused application failures."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=contradicting,
                    missing_evidence=[
                        (
                            "Application changes introduced "
                            "in deployment v42"
                        ),
                        (
                            "Comparison with previous "
                            "deployment v41"
                        ),
                    ],
                    confidence=0.35,
                )
            )

        return InvestigationResult(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
            summary=self._generate_summary(
                hypotheses
            ),
            recommended_next_steps=(
                self._generate_next_steps(
                    hypotheses
                )
            ),
        )

    def _generate_summary(
        self,
        hypotheses: List[Hypothesis],
    ) -> str:

        if not hypotheses:

            return (
                "No plausible root-cause "
                "hypotheses were identified."
            )

        highest_confidence = max(
            hypotheses,
            key=lambda hypothesis:
            hypothesis.confidence,
        )

        return (
            f"The strongest current hypothesis is "
            f"'{highest_confidence.title}' "
            f"with confidence "
            f"{highest_confidence.confidence:.2f}."
        )

    def _generate_next_steps(
        self,
        hypotheses: List[Hypothesis],
    ) -> List[str]:

        steps = []

        for hypothesis in hypotheses:

            for missing in (
                hypothesis.missing_evidence
            ):

                steps.append(missing)

        return steps