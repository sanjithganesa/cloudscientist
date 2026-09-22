from fastapi import APIRouter

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.models.incident import Incident
from app.models.investigation import InvestigationResult


router = APIRouter()

evidence_agent = EvidenceAgent()
investigator = InvestigatorAgent()


@router.post(
    "/investigate",
    response_model=InvestigationResult,
)
def investigate_incident(
    incident: Incident,
):

    #collect evidence

    evidence = evidence_agent.collect(incident)

    #investigate it

    result = investigator.investigate(
        incident=incident,
        evidence=evidence,
    )

    return result