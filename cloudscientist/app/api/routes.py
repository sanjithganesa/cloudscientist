
import logging

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, HTTPException

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import AWS_REGION, BEDROCK_MODEL_ID
from app.models.incident import Incident, sanitize_incident
from app.models.investigation import InvestigationResult


logger = logging.getLogger(__name__)

router = APIRouter()

evidence_agent = EvidenceAgent()
investigator = InvestigatorAgent()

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


def prepare_investigation(incident: Incident):
    """
    Collect profile-based evidence while keeping simulator
    ground truth and the raw evidence profile away from
    the investigator.
    """

    evidence = evidence_agent.collect_observed(incident)

    safe_incident = sanitize_incident(incident).model_copy(
        update={
            "evidence_profile": None,
        }
    )

    return safe_incident, evidence


@router.post(
    "/investigate",
    response_model=InvestigationResult,
)
def investigate_incident(incident: Incident):
    """Deterministic baseline investigation."""

    try:
        safe_incident, evidence = prepare_investigation(incident)

        result = investigator.investigate(
            incident=safe_incident,
            evidence=evidence,
        )

        return result

    except Exception as exc:
        logger.exception("Deterministic investigation failed")

        raise HTTPException(
            status_code=500,
            detail="Investigation failed due to an internal server error.",
        ) from exc


@router.post(
    "/investigate/llm",
    response_model=InvestigationResult,
)
def investigate_incident_with_llm(incident: Incident):
    """LLM-assisted investigation using Amazon Nova 2 Lite."""

    try:
        safe_incident, evidence = prepare_investigation(incident)

        result = llm_investigator_agent.investigate_with_llm(
            incident=safe_incident,
            evidence=evidence,
        )

        return result

    except (ClientError, BotoCoreError) as exc:
        logger.exception("Amazon Bedrock service failure")

        raise HTTPException(
            status_code=503,
            detail="The LLM investigation service is currently unavailable.",
        ) from exc

    except Exception as exc:
        logger.exception("LLM investigation failed")

        raise HTTPException(
            status_code=500,
            detail="LLM investigation failed due to an internal server error.",
        ) from exc
