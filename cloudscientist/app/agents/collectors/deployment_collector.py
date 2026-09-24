from datetime import datetime
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.scenario import IncidentScenario


class DeploymentCollector:

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        scenario = incident.scenario

        # -----------------------------------------
        # Deployment failure scenario
        # -----------------------------------------

        if scenario == IncidentScenario.DEPLOYMENT_FAILURE:

            evidence.append(
                Evidence(
                    evidence_id="E4",
                    source="Deployment System",
                    timestamp=datetime(
                        2026,
                        9,
                        24,
                        10,
                        25,
                    ),
                    metric="deployment",
                    value={
                        "version": "v42",
                        "service": incident.service,
                    },
                    description=(
                        f"Deployment version v42 was released "
                        f"for {incident.service}."
                    ),
                    strength="weak",
                )
            )

        # -----------------------------------------
        # Existing/default simulated incident
        # -----------------------------------------

        else:

            evidence.append(
                Evidence(
                    evidence_id="E4",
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
                        f"Deployment version v42 was released "
                        f"for {incident.service}."
                    ),
                    strength="weak",
                )
            )

        return evidence