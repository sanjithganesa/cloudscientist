from typing import List, Literal

from pydantic import BaseModel

from app.models.evidence import Evidence


class EvidenceTimelineItem(BaseModel):
    evidence: Evidence

    phase: Literal[
        "before_incident",
        "during_incident",
        "after_incident",
    ]

    minutes_from_incident_start: float


class EvidenceTimeline(BaseModel):
    items: List[EvidenceTimelineItem]

#represents when the evidence was taken and the time from the
#incidence 
#eg:
# Deployment v42
#     phase = before_incident
#     minutes_from_incident_start = -5