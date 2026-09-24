from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


class LogsCollector:

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        scenario = incident.scenario

        # -----------------------------------------
        # Connection pool exhaustion
        # -----------------------------------------

        if scenario == IncidentScenario.CONNECTION_POOL_EXHAUSTION:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
                    metric="application_error",
                    value="Unable to acquire database connection",
                    description=(
                        "Application failed to acquire "
                        "a database connection."
                    ),
                    strength="strong",
                )
            )

        # -----------------------------------------
        # Database CPU saturation
        # -----------------------------------------

        elif scenario == IncidentScenario.DATABASE_CPU_SATURATION:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(
                        2026,
                        9,
                        23,
                        10,
                        32,
                    ),
                    metric="application_error",
                    value="Database query timeout",
                    description=(
                        "Application requests experienced "
                        "database query timeouts."
                    ),
                    strength="strong",
                )
            )

        # -----------------------------------------
        # Deployment failure
        # -----------------------------------------

        elif scenario == IncidentScenario.DEPLOYMENT_FAILURE:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(
                        2026,
                        9,
                        24,
                        10,
                        32,
                    ),
                    metric="application_error",
                    value="Application configuration error",
                    description=(
                        "Application reported a configuration "
                        "error after deployment."
                    ),
                    strength="strong",
                )
            )

        # -----------------------------------------
        # Backward compatibility
        # -----------------------------------------

        else:

            evidence.append(
                Evidence(
                    evidence_id="E3",
                    source="CloudWatch Logs",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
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