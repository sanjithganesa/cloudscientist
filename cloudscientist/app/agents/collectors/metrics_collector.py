from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


class MetricsCollector:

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
                    evidence_id="E1",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
                    metric="database_connections",
                    value=495,
                    description=(
                        "Database connections increased "
                        "from 50 to 495."
                    ),
                    strength="strong",
                )
            )

            evidence.append(
                Evidence(
                    evidence_id="E2",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
                    metric="database_cpu",
                    value=42,
                    description=(
                        "Database CPU utilization "
                        "remained at 42%."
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
                    evidence_id="E1",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        23,
                        10,
                        32,
                    ),
                    metric="database_connections",
                    value=180,
                    description=(
                        "Database connections increased "
                        "from 50 to 180."
                    ),
                    strength="moderate",
                )
            )

            evidence.append(
                Evidence(
                    evidence_id="E2",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        23,
                        10,
                        32,
                    ),
                    metric="database_cpu",
                    value=94,
                    description=(
                        "Database CPU utilization "
                        "increased to 94%."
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
                    evidence_id="E1",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        24,
                        10,
                        32,
                    ),
                    metric="database_connections",
                    value=70,
                    description=(
                        "Database connections remained "
                        "near the normal level of 70."
                    ),
                    strength="moderate",
                )
            )

            evidence.append(
                Evidence(
                    evidence_id="E2",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        24,
                        10,
                        32,
                    ),
                    metric="database_cpu",
                    value=45,
                    description=(
                        "Database CPU utilization "
                        "remained at 45%."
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
                    evidence_id="E1",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
                    metric="database_connections",
                    value=495,
                    description=(
                        "Database connections increased "
                        "from 50 to 495."
                    ),
                    strength="strong",
                )
            )

            evidence.append(
                Evidence(
                    evidence_id="E2",
                    source="CloudWatch",
                    timestamp=datetime(
                        2026,
                        9,
                        22,
                        10,
                        32,
                    ),
                    metric="database_cpu",
                    value=42,
                    description=(
                        "Database CPU utilization "
                        "remained at 42%."
                    ),
                    strength="strong",
                )
            )

        return evidence