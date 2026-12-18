from typing import List

from pydantic import BaseModel, Field


class Hypothesis(BaseModel):
    hypothesis_id: str

    title: str

    root_cause_category: str | None = None

    explanation: str

    supporting_evidence: List[str]

    contradicting_evidence: List[str]

    missing_evidence: List[str]

    confidence: float = Field(ge=0.0, le=1.0)