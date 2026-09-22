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

        self.deployment_collector = (
            DeploymentCollector()
        )

    def collect(
        self,
        incident: Incident,
    ) -> List[Evidence]:

        evidence = []

        #metrics collection

        evidence.extend(
            self.metrics_collector.collect(
                incident
            )
        )

        #collect evidence

        evidence.extend(
            self.logs_collector.collect(
                incident
            )
        )

        #deployment events

        evidence.extend(
            self.deployment_collector.collect(
                incident
            )
        )

        return evidence