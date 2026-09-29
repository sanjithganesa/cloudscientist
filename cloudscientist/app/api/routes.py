
from fastapi import APIRouter

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import AWS_REGION, BEDROCK_MODEL_ID
from app.models.incident import Incident, sanitize_incident
from app.models.investigation import InvestigationResult

router = APIRouter()

evidence_agent = EvidenceAgent()

# ---------------------------------------------------------
# Deterministic investigator
# ---------------------------------------------------------

investigator = InvestigatorAgent()

# ---------------------------------------------------------
# LLM investigator
# ---------------------------------------------------------

llm_client = BedrockLLM(
    model_id=BEDROCK_MODEL_ID,
    region_name=AWS_REGION,
)

llm_investigator = LLMInvestigator(
    llm_client=llm_client,
)

llm_investigator_agent = InvestigatorAgent(
    llm_investigator=llm_investigator,
)


@router.post(
    "/investigate",
    response_model=InvestigationResult,
)
def investigate_incident(incident: Incident):
    """
    Deterministic baseline investigation.
    """

    # Collect simulated evidence using the original incident.
    evidence = evidence_agent.collect(incident)

    # Hide simulator ground truth from the investigator.
    safe_incident = sanitize_incident(incident)

    result = investigator.investigate(
        incident=safe_incident,
        evidence=evidence,
    )

    return result


@router.post(
    "/investigate/llm",
    response_model=InvestigationResult,
)
def investigate_incident_with_llm(incident: Incident):
    """
    LLM-assisted investigation using Amazon Nova 2 Lite.
    """

    # Collect simulated evidence using the original incident.
    evidence = evidence_agent.collect(incident)

    # Hide simulator ground truth from the LLM investigator.
    safe_incident = sanitize_incident(incident)

    result = llm_investigator_agent.investigate_with_llm(
        incident=safe_incident,
        evidence=evidence,
    )

    return result