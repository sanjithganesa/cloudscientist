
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
        profile = incident.evidence_profile or {}

        # -----------------------------------------
        # Profile-based simulated telemetry
        # -----------------------------------------

        if incident.evidence_profile is not None:

            database_connections = profile.get(
                "database_connections"
            )

            database_cpu = profile.get(
                "database_cpu"
            )

            database_active_connections = profile.get(
                "database_active_connections"
            )

            database_max_connections = profile.get(
                "database_max_connections"
            )

            # Database connections
            if database_connections is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E1",
                        source="CloudWatch",
                        timestamp=profile.get('database_connections_timestamp'),
                        metric="database_connections",
                        value=database_connections,
                        description=(
                            "Database connections "
                            f"reported at {database_connections}."
                        ),
                        strength="strong",
                    )
                )

            # Database CPU
            if database_cpu is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E2",
                        source="CloudWatch",
                        timestamp=profile.get('database_cpu_timestamp'),
                        metric="database_cpu",
                        value=database_cpu,
                        description=(
                            "Database CPU utilization "
                            f"was {database_cpu}%."
                        ),
                        strength="strong",
                    )
                )

            # Active database connections
            if database_active_connections is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E3",
                        source="CloudWatch",
                        timestamp=profile.get('database_active_connections_timestamp'),
                        metric="database_active_connections",
                        value=database_active_connections,
                        description=(
                            "Active database connections "
                            f"reported at {database_active_connections}."
                        ),
                        strength="strong",
                    )
                )

            # Maximum database connections
            if database_max_connections is not None:

                evidence.append(
                    Evidence(
                        evidence_id="E4",
                        source="CloudWatch",
                        timestamp=profile.get('database_max_connections_timestamp'),
                        metric="database_max_connections",
                        value=database_max_connections,
                        description=(
                            "Maximum database connection capacity "
                            f"reported at {database_max_connections}."
                        ),
                        strength="strong",
                    )
                )

            return evidence

        # -----------------------------------------
        # Connection pool exhaustion
        # -----------------------------------------

        if scenario == IncidentScenario.CONNECTION_POOL_EXHAUSTION:

            evidence.append(
                Evidence(
                    evidence_id="E1",
                    source="CloudWatch",
                    timestamp=datetime(2026, 9, 22, 10, 32),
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
                    timestamp=datetime(2026, 9, 22, 10, 32),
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
                    timestamp=datetime(2026, 9, 23, 10, 32),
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
                    timestamp=datetime(2026, 9, 23, 10, 32),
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
                    timestamp=datetime(2026, 9, 24, 10, 32),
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
                    timestamp=datetime(2026, 9, 24, 10, 32),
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
                    timestamp=datetime(2026, 9, 22, 10, 32),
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
                    timestamp=datetime(2026, 9, 22, 10, 32),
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
