from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident


class MetricsCollector:

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        evidence.append(
            Evidence(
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
            )
        )

        evidence.append(
            Evidence(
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
            )
        )

        return evidence