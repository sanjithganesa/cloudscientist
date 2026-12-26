from datetime import datetime, timezone
from typing import List

from app.models.evidence import Evidence
from app.models.incident import Incident
from app.models.timeline import (
    EvidenceTimeline,
    EvidenceTimelineItem,
)


class EvidenceCorrelator:

    @staticmethod
    def _normalize_datetime(
        value: datetime,
    ) -> datetime:
        """
        Normalize a datetime to UTC.

        Naive timestamps are interpreted as UTC.
        """

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)

    def correlate(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> EvidenceTimeline:

        incident_start = self._normalize_datetime(
            incident.started_at
        )

        incident_end = (
            self._normalize_datetime(incident.ended_at)
            if incident.ended_at is not None
            else None
        )

        # Evidence without timestamps cannot be placed
        # chronologically. Keep it in the timeline.
        known_timestamps = [
            item
            for item in evidence
            if item.timestamp is not None
        ]

        unknown_timestamps = [
            item
            for item in evidence
            if item.timestamp is None
        ]

        sorted_evidence = sorted(
            known_timestamps,
            key=lambda item: self._normalize_datetime(
                item.timestamp
            ),
        )

        timeline_items = []

        # Process evidence with known timestamps.
        for item in sorted_evidence:

            evidence_timestamp = self._normalize_datetime(
                item.timestamp
            )

            delta_seconds = (
                evidence_timestamp - incident_start
            ).total_seconds()

            minutes_from_start = delta_seconds / 60

            if evidence_timestamp < incident_start:

                phase = "before_incident"

            elif (
                incident_end is not None
                and evidence_timestamp > incident_end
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

        # Process evidence without timestamps.
        for item in unknown_timestamps:

            timeline_items.append(
                EvidenceTimelineItem(
                    evidence=item,
                    phase="unknown",
                    minutes_from_incident_start=None,
                )
            )

        return EvidenceTimeline(
            items=timeline_items,
        )