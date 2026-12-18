from typing import List, Literal

from pydantic import BaseModel, Field


class RootCauseAnalysis(BaseModel):

    primary_hypothesis_id: str

    primary_hypothesis: str

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    evidence_sufficiency: Literal[
        "sufficient",
        "insufficient",
    ]

    reasoning: List[str]

    supporting_evidence: List[str]

    contradicting_evidence: List[str]

    unresolved_questions: List[str]

    conclusion: str