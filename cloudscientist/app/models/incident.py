from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

# To writ e a code that standardises the data that is being retrived from the logs
class Incident(BaseModel):
    incident_id: str
    service: str
    severity: str

    started_at: datetime
    ended_at: Optional[datetime] = None

    symptoms: List[str]

    affected_services: List[str]

    description: str