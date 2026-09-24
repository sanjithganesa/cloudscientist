import json
from typing import Any, Dict, List

from app.core.llm import LLMClient
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.rag.models import RetrievedDocument


class LLMInvestigator:

    # Used as a documentation/prompt contract.
    # Nova 2 Lite does not currently enforce this schema
    # through Bedrock outputConfig.
    HYPOTHESIS_SCHEMA: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "hypotheses": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "hypothesis_id": {
                            "type": "string"
                        },
                        "title": {
                            "type": "string"
                        },
                        "explanation": {
                            "type": "string"
                        },
                        "supporting_evidence": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            }
                        },
                        "contradicting_evidence": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            }
                        },
                        "missing_evidence": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            }
                        },
                    },
                    "required": [
                        "hypothesis_id",
                        "title",
                        "explanation",
                        "supporting_evidence",
                        "contradicting_evidence",
                        "missing_evidence",
                    ],
                    "additionalProperties": False,
                },
            }
        },
        "required": [
            "hypotheses"
        ],
        "additionalProperties": False,
    }

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def build_prompt(
        self,
        incident: Incident,
        evidence: List[Evidence],
        retrieved_knowledge: List[RetrievedDocument],
    ) -> str:

        evidence_text = "\n".join(
            f"- ID: {item.evidence_id} | "
            f"Source: {item.source} | "
            f"Metric: {item.metric} | "
            f"Value: {item.value} | "
            f"Description: {item.description} | "
            f"Strength: {item.strength}"
            for item in evidence
        )

        if not evidence_text:
            evidence_text = "No evidence was collected."

        knowledge_text = "\n".join(
            (
                f"- [{item.document.document_id}] "
                f"{item.document.title}\n"
                f"  {item.document.content}"
            )
            for item in retrieved_knowledge
        )

        if not knowledge_text:
            knowledge_text = "No relevant knowledge was retrieved."

        symptoms_text = "\n".join(
            f"- {symptom}"
            for symptom in incident.symptoms
        )

        if not symptoms_text:
            symptoms_text = "- No symptoms provided."

        affected_services_text = "\n".join(
            f"- {service}"
            for service in incident.affected_services
        )

        if not affected_services_text:
            affected_services_text = (
                "- No affected services provided."
            )

        return f"""
You are an evidence-driven cloud incident investigator.

Your task is to investigate the incident using ONLY the
information provided below.

IMPORTANT RULES:

1. Do not assume a root cause.
2. Do not use hidden ground-truth labels.
3. Generate exactly 3 competing hypotheses.
4. Base every hypothesis on the provided evidence.
5. Clearly distinguish:
   - supporting evidence
   - contradicting evidence
   - missing evidence
6. Retrieved knowledge is contextual information, not proof.
7. Do not invent metrics, logs, deployments, timestamps,
   configuration values, or other facts.
8. If evidence is insufficient, put the required information
   in missing_evidence.
9. Do not assign confidence scores.
10. Return ONLY valid JSON.
11. Do NOT wrap the JSON in markdown code fences.
12. Do NOT include explanations before or after the JSON.

EVIDENCE REFERENCE RULES:

13. Every supporting_evidence entry MUST be an evidence ID.
14. Every contradicting_evidence entry MUST be an evidence ID.
15. Use ONLY evidence IDs provided in the OBSERVED EVIDENCE section.
16. Do NOT copy evidence descriptions into these fields.
17. Do NOT invent evidence IDs.
18. Example:
    "supporting_evidence": ["E1", "E3"]
19. missing_evidence contains descriptions of evidence that
    is required but was not observed. Do NOT use evidence IDs
    for missing_evidence.

INCIDENT

Incident ID: {incident.incident_id}
Service: {incident.service}
Severity: {incident.severity}
Started at: {incident.started_at}

Symptoms:
{symptoms_text}

Affected services:
{affected_services_text}

Description:
{incident.description}

OBSERVED EVIDENCE

{evidence_text}

RETRIEVED KNOWLEDGE

{knowledge_text}

RETURN EXACTLY THIS JSON STRUCTURE:

{{
  "hypotheses": [
    {{
      "hypothesis_id": "H1",
      "title": "short hypothesis title",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [
        "E1",
        "E3"
      ],
      "contradicting_evidence": [
        "E2"
      ],
      "missing_evidence": [
        "evidence required to confirm or reject"
      ]
    }},
    {{
      "hypothesis_id": "H2",
      "title": "short hypothesis title",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [],
      "contradicting_evidence": [],
      "missing_evidence": []
    }},
    {{
      "hypothesis_id": "H3",
      "title": "short hypothesis title",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [],
      "contradicting_evidence": [],
      "missing_evidence": []
    }}
  ]
}}

Now return ONLY the JSON object.
"""

    def investigate(
        self,
        incident: Incident,
        evidence: List[Evidence],
        retrieved_knowledge: List[RetrievedDocument],
    ) -> List[Hypothesis]:

        prompt = self.build_prompt(
            incident=incident,
            evidence=evidence,
            retrieved_knowledge=retrieved_knowledge,
        )

        # Nova 2 Lite does not currently use Bedrock
        # outputConfig structured outputs here.
        # JSON structure is enforced through the prompt
        # and validated locally below.

        response_data = self.llm.generate(
            prompt=prompt,
            max_tokens=1200,
        )

        if not isinstance(response_data, dict):
            raise ValueError(
                "LLM response must be a dictionary."
            )

        response = response_data.get("text")

        if not isinstance(response, str):
            raise ValueError(
                "LLM response does not contain valid text."
            )

        response = response.strip()

        # Handle accidental markdown fences.
        if response.startswith("```json"):
            response = response[len("```json"):].strip()

        elif response.startswith("```"):
            response = response[len("```"):].strip()

        if response.endswith("```"):
            response = response[:-3].strip()

        try:
            data = json.loads(response)

        except json.JSONDecodeError as exc:
            raise ValueError(
                "LLM returned invalid JSON.\n\n"
                f"Raw response:\n{response}"
            ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "LLM JSON response must be an object."
            )

        hypotheses_data = data.get("hypotheses")

        if not isinstance(hypotheses_data, list):
            raise ValueError(
                "LLM response must contain a "
                "'hypotheses' list."
            )

        if len(hypotheses_data) != 3:
            raise ValueError(
                f"Expected exactly 3 hypotheses, "
                f"received {len(hypotheses_data)}."
            )

        # ---------------------------------------------------------
        # Validate evidence IDs returned by the LLM.
        # ---------------------------------------------------------

        valid_evidence_ids = {
            item.evidence_id
            for item in evidence
        }

        hypotheses: List[Hypothesis] = []

        for index, item in enumerate(
            hypotheses_data,
            start=1,
        ):

            if not isinstance(item, dict):
                raise ValueError(
                    f"Hypothesis {index} must be a JSON object."
                )

            required_fields = [
                "hypothesis_id",
                "title",
                "explanation",
                "supporting_evidence",
                "contradicting_evidence",
                "missing_evidence",
            ]

            missing_fields = [
                field
                for field in required_fields
                if field not in item
            ]

            if missing_fields:
                raise ValueError(
                    f"Hypothesis {index} is missing fields: "
                    f"{missing_fields}"
                )

            if not isinstance(
                item["supporting_evidence"],
                list,
            ):
                raise ValueError(
                    f"Hypothesis {index} supporting_evidence "
                    "must be a list."
                )

            if not isinstance(
                item["contradicting_evidence"],
                list,
            ):
                raise ValueError(
                    f"Hypothesis {index} contradicting_evidence "
                    "must be a list."
                )

            if not isinstance(
                item["missing_evidence"],
                list,
            ):
                raise ValueError(
                    f"Hypothesis {index} missing_evidence "
                    "must be a list."
                )

            # -----------------------------------------------------
            # Validate supporting evidence IDs.
            # -----------------------------------------------------

            for evidence_id in item["supporting_evidence"]:

                evidence_id = str(evidence_id)

                if evidence_id not in valid_evidence_ids:
                    raise ValueError(
                        f"Hypothesis {index} contains unknown "
                        f"supporting evidence ID: {evidence_id}"
                    )

            # -----------------------------------------------------
            # Validate contradicting evidence IDs.
            # -----------------------------------------------------

            for evidence_id in item["contradicting_evidence"]:

                evidence_id = str(evidence_id)

                if evidence_id not in valid_evidence_ids:
                    raise ValueError(
                        f"Hypothesis {index} contains unknown "
                        f"contradicting evidence ID: {evidence_id}"
                    )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id=str(
                        item["hypothesis_id"]
                    ),
                    title=str(
                        item["title"]
                    ),
                    explanation=str(
                        item["explanation"]
                    ),
                    supporting_evidence=[
                        str(value)
                        for value in item[
                            "supporting_evidence"
                        ]
                    ],
                    contradicting_evidence=[
                        str(value)
                        for value in item[
                            "contradicting_evidence"
                        ]
                    ],
                    missing_evidence=[
                        str(value)
                        for value in item[
                            "missing_evidence"
                        ]
                    ],
                    # Confidence is deliberately calculated
                    # later by HypothesisScorer.
                    confidence=0.0,
                )
            )

        return hypotheses