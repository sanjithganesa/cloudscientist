
import logging

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, HTTPException

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import (
    AWS_REGION,
    BEDROCK_ENABLED,
    BEDROCK_MODEL_ID,
)
from app.models.incident import Incident, sanitize_incident
from app.models.investigation import InvestigationResult

from app.models.customer import CustomerInvestigationRequest

logger = logging.getLogger(__name__)

router = APIRouter()

# Shared deterministic investigation components.
evidence_agent = EvidenceAgent()
investigator = InvestigatorAgent()

# Bedrock is optional. Each customer configures their own
# AWS account, region, credentials, and model ID.
llm_investigator_agent = None

if BEDROCK_ENABLED:
    try:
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

    except (ClientError, BotoCoreError, ValueError):
        logger.exception(
            "Could not initialize the customer Bedrock configuration."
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
    """LLM-assisted investigation using customer-configured Amazon Bedrock."""

    if llm_investigator_agent is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "LLM investigation is not configured or could not "
                "connect to the configured Bedrock client. "
                "Configure AWS_REGION, BEDROCK_MODEL_ID, and "
                "your own AWS credentials or IAM role."
            ),
        )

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

def prepare_customer_investigation(
    request: CustomerInvestigationRequest,
):
    """
    Prepare a customer-supplied incident and evidence.

    Customer requests cannot supply simulator scenarios or
    synthetic evidence profiles.
    """

    incident = Incident(
        incident_id=request.incident_id,
        service=request.service,
        severity=request.severity,
        started_at=request.started_at,
        ended_at=request.ended_at,
        symptoms=request.symptoms,
        affected_services=request.affected_services,
        description=request.description,
        scenario=None,
        evidence_profile=None,
    )

    safe_incident = sanitize_incident(incident).model_copy(
        update={
            "scenario": None,
            "evidence_profile": None,
        }
    )

    return safe_incident, request.evidence


@router.post(
    "/customer/investigate",
    response_model=InvestigationResult,
)
def customer_investigate(
    request: CustomerInvestigationRequest,
):
    """Customer-facing deterministic investigation."""

    try:
        safe_incident, evidence = prepare_customer_investigation(
            request
        )

        return investigator.investigate(
            incident=safe_incident,
            evidence=evidence,
        )

    except Exception as exc:
        logger.exception("Customer investigation failed")

        raise HTTPException(
            status_code=500,
            detail="Investigation failed due to an internal server error.",
        ) from exc


@router.post(
    "/customer/investigate/llm",
    response_model=InvestigationResult,
)
def customer_investigate_with_llm(
    request: CustomerInvestigationRequest,
):
    """Customer-facing Amazon Bedrock investigation."""

    # Do not attempt an LLM investigation without customer
    # Bedrock configuration.
    if llm_investigator_agent is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "LLM investigation is not configured. "
                "Configure AWS_REGION, BEDROCK_MODEL_ID, "
                "and your own AWS credentials or IAM role."
            ),
        )

    try:
        safe_incident, evidence = prepare_customer_investigation(
            request
        )

        return llm_investigator_agent.investigate_with_llm(
            incident=safe_incident,
            evidence=evidence,
        )

    except (ClientError, BotoCoreError) as exc:
        logger.exception(
            "Customer Amazon Bedrock investigation failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The LLM investigation service is currently unavailable."
            ),
        ) from exc

    except Exception as exc:
        logger.exception("Customer LLM investigation failed")

        raise HTTPException(
            status_code=500,
            detail=(
                "LLM investigation failed due to an internal server error."
            ),
        ) from exc