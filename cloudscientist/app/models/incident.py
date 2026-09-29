from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.models.scenario import IncidentScenario


class Incident(BaseModel):
    incident_id: str
    service: str
    severity: str

    started_at: datetime
    ended_at: Optional[datetime] = None

    symptoms: List[str]

    affected_services: List[str]

    description: str

    scenario: Optional[IncidentScenario] = None

def sanitize_incident(incident: Incident) -> Incident:
    """Remove simulator ground truth before investigation."""
    return incident.model_copy(update={"scenario": None})