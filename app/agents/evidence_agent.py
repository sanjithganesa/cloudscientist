
from typing import List

from app.agents.collectors.deployment_collector import (
    DeploymentCollector,
)
from app.agents.collectors.logs_collector import (
    LogsCollector,
)
from app.agents.collectors.metrics_collector import (
    MetricsCollector,
)
from app.models.evidence import Evidence
from app.models.incident import Incident


class EvidenceAgent:

    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.logs_collector = LogsCollector()
        self.deployment_collector = DeploymentCollector()

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        evidence.extend(
            self.metrics_collector.collect(incident)
        )

        evidence.extend(
            self.logs_collector.collect(incident)
        )

        evidence.extend(
            self.deployment_collector.collect(incident)
        )

        return self._assign_evidence_ids(evidence)

    def collect_observed(
        self,
        incident: Incident,
    ) -> List[Evidence]:
        """
        Collect evidence without using simulator ground truth.

        The scenario is removed and an empty evidence profile
        is supplied when no profile exists. This forces all
        collectors to use their evidence-profile paths rather
        than their legacy scenario-based fallbacks.
        """

        observed_incident = incident.model_copy(
            update={
                "scenario": None,
                "evidence_profile": (
                    incident.evidence_profile or {}
                ),
            }
        )

        return self.collect(observed_incident)

    @staticmethod
    def _assign_evidence_ids(
        evidence: List[Evidence],
    ) -> List[Evidence]:

        for index, item in enumerate(evidence, start=1):
            item.evidence_id = f"E{index}"

        return evidence
