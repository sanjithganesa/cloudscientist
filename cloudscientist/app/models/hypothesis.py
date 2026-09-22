from typing import List

from pydantic import BaseModel, Field


class Hypothesis(BaseModel):
    hypothesis_id: str

    title: str

    explanation: str

    # need to have two contradicting evidences to make sure that every possiblity is ruled out
    supporting_evidence: List[str]

    contradicting_evidence: List[str]

    #to reduce hallucination we use the missing evidence;
    #To know all or none
    missing_evidence: List[str]

    confidence: float = Field(ge=0.0, le=1.0)