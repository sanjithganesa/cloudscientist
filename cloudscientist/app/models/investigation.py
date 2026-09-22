from typing import List

from pydantic import BaseModel

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident


class InvestigationResult(BaseModel):
    incident: Incident

    evidence: List[Evidence]

    hypotheses: List[Hypothesis]

    summary: str

    recommended_next_steps: List[str]