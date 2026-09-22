from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.timeline import (
    EvidenceTimeline,
    EvidenceTimelineItem,
)


class EvidenceCorrelator:

    def correlate(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> EvidenceTimeline:

        sorted_evidence = sorted(
            evidence,
            key=lambda item: item.timestamp,
        )

        timeline_items = []

        for item in sorted_evidence:

            delta_seconds = (
                item.timestamp
                - incident.started_at
            ).total_seconds()

            minutes_from_start = (
                delta_seconds / 60
            )

            if item.timestamp < incident.started_at:

                phase = "before_incident"

            elif (
                incident.ended_at is not None
                and item.timestamp > incident.ended_at
            ):

                phase = "after_incident"

            else:

                phase = "during_incident"

            timeline_items.append(
                EvidenceTimelineItem(
                    evidence=item,
                    phase=phase,
                    minutes_from_incident_start=minutes_from_start,
                )
            )

        return EvidenceTimeline(
            items=timeline_items,
        )