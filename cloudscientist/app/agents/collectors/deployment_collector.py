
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
        profile = incident.evidence_profile or {}

        # -----------------------------------------
        # Evidence profile mode
        # -----------------------------------------
        # Deployment evidence comes only from the
        # explicitly provided evidence profile.
        # Ground truth must never leak into telemetry.

        if incident.evidence_profile is not None:

            deployment = profile.get("deployment")

            if isinstance(deployment, bool):

                if deployment:
                    evidence.append(
                        Evidence(
                            evidence_id="E4",
                            source="Deployment System",
                            timestamp=incident.started_at,
                            metric="deployment",
                            value={"observed": True},
                            description=(
                                "Deployment activity was indicated "
                                "in the evidence profile. Version "
                                "metadata was not supplied."
                            ),
                            strength="weak",
                        )
                    )

            elif isinstance(deployment, dict) and deployment:

                version = deployment.get("version", "unknown")
                service = deployment.get("service", "unknown")

                evidence.append(
                    Evidence(
                        evidence_id="E4",
                        source="Deployment System",
                        timestamp=incident.started_at,
                        metric="deployment",
                        value=deployment,
                        description=(
                            f"Deployment version {version} "
                            f"was reported for {service}."
                        ),
                        strength="weak",
                    )
                )

            return evidence

        # -----------------------------------------
        # Legacy scenario-based mode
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
