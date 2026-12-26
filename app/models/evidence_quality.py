from typing import List, Literal

from pydantic import BaseModel, Field


QualityLevel = Literal[
    "high",
    "moderate",
    "low",
    "unknown",
]

SourceType = Literal[
    "telemetry",
    "deployment",
    "narrative",
    "unknown",
]


class EvidenceQualityItem(BaseModel):
    evidence_id: str

    evidence_strength: QualityLevel = "unknown"
    freshness: QualityLevel = "unknown"
    temporal_relevance: QualityLevel = "unknown"

    issues: List[str] = Field(default_factory=list)

    source_type: SourceType = "unknown"


class HypothesisCompletenessAssessment(BaseModel):
    hypothesis_id: str

    required_telemetry: List[str] = Field(
        default_factory=list
    )

    available_telemetry: List[str] = Field(
        default_factory=list
    )

    missing_telemetry: List[str] = Field(
        default_factory=list
    )

    completeness_ratio: float = Field(
        ge=0.0,
        le=1.0,
    )


class EvidenceQualityAssessment(BaseModel):
    items: List[EvidenceQualityItem] = Field(
        default_factory=list
    )

    hypothesis_completeness: List[
        HypothesisCompletenessAssessment
    ] = Field(default_factory=list)

    missing_information: List[str] = Field(
        default_factory=list
    )

    overall_assessment: QualityLevel = "unknown"