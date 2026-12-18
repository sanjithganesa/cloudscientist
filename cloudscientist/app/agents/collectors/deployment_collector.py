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
        #
        # When an explicit evidence profile exists,
        # deployment evidence must come ONLY from
        # that profile.
        #
        # Do not use incident.scenario here because
        # scenario represents ground truth, not
        # observed telemetry.
        #

        if incident.evidence_profile is not None:

            deployment = profile.get("deployment")

            if deployment is not None:

                # Support either a simple boolean or
                # deployment metadata.
                if isinstance(deployment, bool):

                    if deployment:
                        evidence.append(
                            Evidence(
                                evidence_id="E4",
                                source="Deployment System",
                                timestamp=incident.started_at,
                                metric="deployment",
                                value={
                                    "version": "v42",
                                    "service": incident.service,
                                },
                                description=(
                                    f"Deployment activity was observed "
                                    f"for {incident.service}."
                                ),
                                strength="weak",
                            )
                        )

                elif isinstance(deployment, dict):

                    version = deployment.get(
                        "version",
                        "unknown",
                    )

                    service = deployment.get(
                        "service",
                        incident.service,
                    )

                    evidence.append(
                        Evidence(
                            evidence_id="E4",
                            source="Deployment System",
                            timestamp=incident.started_at,
                            metric="deployment",
                            value=deployment,
                            description=(
                                f"Deployment version {version} "
                                f"was released for {service}."
                            ),
                            strength="weak",
                        )
                    )

            return evidence

        # -----------------------------------------
        # Legacy scenario-based mode
        # -----------------------------------------
        #
        # Preserved for backward compatibility with
        # the existing simulator/tests.
        #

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