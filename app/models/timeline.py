from typing import List, Literal, Optional

from pydantic import BaseModel

from app.models.evidence import Evidence


class EvidenceTimelineItem(BaseModel):
    evidence: Evidence

    phase: Literal[
        "before_incident",
        "during_incident",
        "after_incident",
        "unknown",
    ]

    minutes_from_incident_start: Optional[float] = None


class EvidenceTimeline(BaseModel):
    items: List[EvidenceTimelineItem]