from typing import List

from pydantic import BaseModel

from app.models.causal_graph import CausalGraph
from app.models.challenge import HypothesisChallenge
from app.models.evidence import Evidence
from app.models.evidence_quality import EvidenceQualityAssessment
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.models.root_cause import RootCauseAnalysis
from app.models.timeline import EvidenceTimeline
from app.rag.models import RetrievedDocument


class InvestigationResult(BaseModel):

    incident: Incident

    evidence: List[Evidence]

    evidence_timeline: EvidenceTimeline

    evidence_quality: EvidenceQualityAssessment

    hypotheses: List[Hypothesis]

    challenges: List[HypothesisChallenge]

    causal_graph: CausalGraph

    root_cause: RootCauseAnalysis

    retrieved_knowledge: List[RetrievedDocument]

    summary: str

    recommended_next_steps: List[str]