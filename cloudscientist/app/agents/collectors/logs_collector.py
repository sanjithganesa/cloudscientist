from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident


class LogsCollector:

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        evidence.append(
            Evidence(
                source="CloudWatch Logs",
                timestamp=datetime(
                    2026,
                    9,
                    22,
                    10,
                    32,
                ),
                metric="application_error",
                value=(
                    "Unable to acquire "
                    "database connection"
                ),
                description=(
                    "Application failed to acquire "
                    "a database connection."
                ),
            )
        )

        return evidence