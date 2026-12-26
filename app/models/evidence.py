from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel


class Evidence(BaseModel):
    evidence_id: str
    source: str
    timestamp: Optional[datetime] = None
    metric: str
    value: Any
    description: str
    strength: Literal["weak", "moderate", "strong"] = "moderate"