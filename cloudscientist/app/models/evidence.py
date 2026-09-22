from datetime import datetime
from typing import Any

from pydantic import BaseModel

#to trace back to the evidence where the incident has occured

class Evidence(BaseModel):
    source: str
    timestamp: datetime
    metric: str
    value: Any
    description: str