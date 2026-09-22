from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident


class DeploymentCollector:

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        evidence.append(
            Evidence(
                source="Deployment System",
                timestamp=datetime(
                    2026,
                    9,
                    22,
                    10,
                    25,
                ),
                metric="deployment",
                value={
                    "version": "v42",
                    "service": incident.service,
                },
                description=(
                    f"Deployment version v42 was "
                    f"released for {incident.service}."
                ),
            )
        )

        return evidence