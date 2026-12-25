from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


class LogsCollector:

    def collect(self, incident: Incident) -> List[Evidence]:

        evidence = []

        # -----------------------------------------
        # Evidence profile mode
        # -----------------------------------------

        if incident.evidence_profile is not None:

            profile = incident.evidence_profile

            application_error = profile.get("application_error")

            # Explicit application logs take precedence.
            if application_error is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E3",
                        source="CloudWatch Logs",
                        timestamp=profile.get('application_error_timestamp'),
                        metric="application_error",
                        value=application_error,
                        description=(
                            f"Application reported error: "
                            f"{application_error}."
                        ),
                        strength="strong",
                    )
                )

                return evidence

            # -----------------------------------------
            # Observed incident symptom extraction
            # -----------------------------------------

            incident_text = " ".join(
                [incident.description, *incident.symptoms]
            ).lower()

            connection_failure_signals = (
                "connection acquisition failure",
                "connection acquisition failures",
                "cannot acquire database connection",
                "cannot acquire database connections",
                "unable to acquire database connection",
                "unable to acquire database connections",
                "failed to acquire database connection",
                "requests cannot acquire database connections",
            )

            matched_signal = next(
                (
                    signal
                    for signal in connection_failure_signals
                    if signal in incident_text
                ),
                None,
            )

            if matched_signal is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E3",
                        source="Incident Report",
                        timestamp=None,
                        metric="application_symptom",
                        value=matched_signal,
                        description=(
                            "Incident report describes a database connection "
                            f"acquisition symptom: {matched_signal}."
                        ),
                        strength="moderate",
                    )
                )

            return evidence

        # -----------------------------------------
        # Legacy scenario-based mode
        # -----------------------------------------

        scenario = incident.scenario

        if scenario == IncidentScenario.CONNECTION_POOL_EXHAUSTION:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(2026, 9, 22, 10, 32),
                    metric="application_error",
                    value="Unable to acquire database connection",
                    description=(
                        "Application failed to acquire "
                        "a database connection."
                    ),
                    strength="strong",
                )
            )

        elif scenario == IncidentScenario.DATABASE_CPU_SATURATION:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(2026, 9, 23, 10, 32),
                    metric="application_error",
                    value="Database query timeout",
                    description=(
                        "Application requests experienced "
                        "database query timeouts."
                    ),
                    strength="strong",
                )
            )

        elif scenario == IncidentScenario.DEPLOYMENT_FAILURE:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(2026, 9, 24, 10, 32),
                    metric="application_error",
                    value="Application configuration error",
                    description=(
                        "Application reported a configuration "
                        "error after deployment."
                    ),
                    strength="strong",
                )
            )

        else:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(2026, 9, 22, 10, 32),
                    metric="application_error",
                    value="Unable to acquire database connection",
                    description=(
                        "Application failed to acquire "
                        "a database connection."
                    ),
                    strength="strong",
                )
            )

        return evidence
