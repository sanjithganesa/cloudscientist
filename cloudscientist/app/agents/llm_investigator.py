import json
from typing import Any, Dict, List

from app.core.llm import LLMClient
from app.evaluation.categories import ROOT_CAUSE_CATEGORIES
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.rag.models import RetrievedDocument


class LLMInvestigator:

    # Documentation / prompt contract.
    # Nova 2 Lite does not currently enforce this schema through
    # Bedrock outputConfig, so the response is validated locally.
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
                        "root_cause_category": {
                            "type": "string",
                            "enum": sorted(ROOT_CAUSE_CATEGORIES),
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
                        "root_cause_category",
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

        categories_text = "\n".join(
            f"- {category}"
            for category in sorted(ROOT_CAUSE_CATEGORIES)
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

13. Every hypothesis MUST have exactly one
    root_cause_category.

14. root_cause_category MUST be exactly one of the following
    canonical categories:

{categories_text}

15. The title is a human-readable description of the hypothesis.
    The title may use natural language, but root_cause_category
    MUST use one of the canonical category values above.

16. Do not create new root-cause categories.

17. If a hypothesis is about resource-intensive database queries,
    high database CPU, database CPU saturation, or database
    compute saturation, use:

    database_cpu_saturation

18. If a hypothesis is about database connection pool exhaustion,
    connection leaks, unavailable database connections, or
    connection acquisition failures caused by exhausted
    connections, use:

    connection_pool_exhaustion

19. If a hypothesis is about a deployment, release, configuration
    change, failed rollout, or application regression introduced
    by a deployment, use:

    deployment_failure


EVIDENCE CLASSIFICATION RULES

20. Supporting evidence means an OBSERVED evidence item that
    directly supports the mechanism described by the hypothesis.

21. Contradicting evidence means an OBSERVED evidence item that
    directly conflicts with the mechanism described by the
    hypothesis.

22. Missing evidence means information that would be useful to
    confirm, reject, or distinguish the hypothesis but was NOT
    observed.

23. An evidence item does NOT need to appear in every hypothesis.

24. An evidence item is allowed to appear in NEITHER
    supporting_evidence NOR contradicting_evidence.

25. Do NOT force every observed evidence item into a hypothesis.

26. Lack of supporting evidence is NOT contradiction.

27. An unrelated evidence item is NOT contradiction.

28. A neutral evidence item is NOT contradiction.

29. A normal metric is NOT contradiction unless the hypothesis
    specifically requires that metric to be abnormal.

30. Evidence supporting another hypothesis is NOT contradiction.

31. An absent expected signal is NOT contradiction.

32. Only classify an evidence item as contradictory when the
    OBSERVED value, event, or log directly conflicts with the
    proposed mechanism.

33. If an evidence item does not directly support or directly
    contradict the hypothesis, leave that evidence ID out of
    BOTH lists.

34. If useful information was not observed, describe it in
    missing_evidence.

35. Different failure mechanisms can occur independently.

EVIDENCE STRENGTH AND CAUSAL PRIORITY

36. When multiple hypotheses are plausible, prioritize direct causal
    evidence over secondary or downstream symptoms.

37. For database incidents, very high database CPU utilization
    (for example, >= 90%) is strong direct evidence for:
    database_cpu_saturation.

38. A database query timeout supports database_cpu_saturation when
    high database CPU is also observed.

39. Elevated database connection counts alone do NOT establish:
    connection_pool_exhaustion.

40. connection_pool_exhaustion requires stronger connection-specific
    evidence, such as connection acquisition failures, explicit
    connection pool exhaustion messages, or connection counts
    approaching a demonstrated configured pool limit.

41. Do NOT infer connection_pool_exhaustion merely because the
    database connection count increased.

42. When evidence conflicts in strength, prefer the hypothesis
    supported by the more direct causal evidence and treat weaker
    signals as secondary or ambiguous unless additional evidence
    establishes the mechanism.


IMPORTANT EXAMPLE 1

Observed evidence:

E1 = database connections = 495
E2 = database CPU = 42
E3 = application error = unable to acquire DB connection

Hypothesis:

Database connection pool exhaustion

Correct classification:

supporting_evidence = ["E1", "E3"]
contradicting_evidence = []
missing_evidence = [
    "database connection pool configuration limits"
]

E2 MUST NOT be classified as contradictory.

Database CPU of 42% does not directly conflict with
database connection pool exhaustion.

E2 should be completely omitted from both lists.


IMPORTANT EXAMPLE 2

Observed evidence:

E1 = database connections = 180
E2 = database CPU = 94
E3 = application error = database query timeout

Hypothesis:

Database CPU saturation

Correct classification:

supporting_evidence = ["E2", "E3"]
contradicting_evidence = []

E1 should only be included if the observed value directly
supports the proposed CPU saturation mechanism.

Otherwise leave E1 out of both lists.


IMPORTANT EXAMPLE 3

Observed evidence:

E3 = application configuration error
E4 = deployment version v42 immediately before incident

Hypothesis:

Application configuration error caused by deployment

Correct classification:

supporting_evidence = ["E3", "E4"]
contradicting_evidence = []

However, deployment timing alone does NOT prove causation.

Missing evidence should identify information such as:

- configuration differences between versions
- deployment change details
- evidence linking the configuration change to the error


IMPORTANT EXAMPLE 4

Observed evidence:

E1 = database connections = 495
E2 = database CPU = 42
E3 = unable to acquire DB connection
E4 = deployment v42

Hypothesis:

Database CPU saturation

Correct classification:

supporting_evidence = []
contradicting_evidence = []

if there is no direct observed evidence showing that
the CPU level is insufficient for the hypothesis.

Do NOT use E1 or E3 as contradictions merely because
they support a different explanation.


EVIDENCE REFERENCE RULES

36. Every supporting_evidence entry MUST be an evidence ID.

37. Every contradicting_evidence entry MUST be an evidence ID.

38. Use ONLY evidence IDs provided in OBSERVED EVIDENCE.

39. Do NOT copy evidence descriptions into these fields.

40. Do NOT invent evidence IDs.

41. missing_evidence contains descriptions of evidence that
    is required but was not observed.

42. Do NOT use evidence IDs for missing_evidence.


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


RETURN EXACTLY THIS JSON STRUCTURE

{{
  "hypotheses": [
    {{
      "hypothesis_id": "H1",
      "title": "short hypothesis title",
      "root_cause_category": "one canonical category",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [],
      "contradicting_evidence": [],
      "missing_evidence": []
    }},
    {{
      "hypothesis_id": "H2",
      "title": "short hypothesis title",
      "root_cause_category": "one canonical category",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [],
      "contradicting_evidence": [],
      "missing_evidence": []
    }},
    {{
      "hypothesis_id": "H3",
      "title": "short hypothesis title",
      "root_cause_category": "one canonical category",
      "explanation": "evidence-based explanation",
      "supporting_evidence": [],
      "contradicting_evidence": [],
      "missing_evidence": []
    }}
  ]
}}


FINAL INTERNAL VERIFICATION

Before returning JSON, verify all of the following:

- Exactly 3 hypotheses exist.
- Every hypothesis has exactly one root_cause_category.
- Every root_cause_category is one of the canonical categories.
- No new category names were invented.
- Every supporting evidence ID exists.
- Every contradicting evidence ID exists.
- No evidence ID appears in both supporting and contradicting
  evidence for the same hypothesis.
- Neutral evidence is not marked contradictory.
- Merely non-supporting evidence is not marked contradictory.
- Evidence supporting another hypothesis is not automatically
  contradictory.
- Evidence can legitimately appear in neither list.
- Missing evidence contains descriptions, not evidence IDs.
- No confidence field is included.
- No hidden ground-truth information was used.
- Only observed evidence was used as factual evidence.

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
        # Valid evidence IDs
        # ---------------------------------------------------------

        valid_evidence_ids = {
            item.evidence_id
            for item in evidence
        }

        hypotheses: List[Hypothesis] = []

        # ---------------------------------------------------------
        # Validate every generated hypothesis
        # ---------------------------------------------------------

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
                "root_cause_category",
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

            # -----------------------------------------------------
            # Validate field types
            # -----------------------------------------------------

            if not isinstance(
                item["hypothesis_id"],
                str,
            ):
                raise ValueError(
                    f"Hypothesis {index} hypothesis_id "
                    "must be a string."
                )

            if not isinstance(
                item["title"],
                str,
            ):
                raise ValueError(
                    f"Hypothesis {index} title "
                    "must be a string."
                )

            if not isinstance(
                item["root_cause_category"],
                str,
            ):
                raise ValueError(
                    f"Hypothesis {index} root_cause_category "
                    "must be a string."
                )

            root_cause_category = item["root_cause_category"]

            if root_cause_category not in ROOT_CAUSE_CATEGORIES:
                raise ValueError(
                    f"Hypothesis {index} contains invalid "
                    f"root_cause_category: {root_cause_category}. "
                    f"Expected one of: "
                    f"{sorted(ROOT_CAUSE_CATEGORIES)}"
                )

            if not isinstance(
                item["explanation"],
                str,
            ):
                raise ValueError(
                    f"Hypothesis {index} explanation "
                    "must be a string."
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
            # Convert evidence references to strings
            # -----------------------------------------------------

            supporting_evidence = [
                str(value)
                for value in item["supporting_evidence"]
            ]

            contradicting_evidence = [
                str(value)
                for value in item["contradicting_evidence"]
            ]

            missing_evidence = [
                str(value)
                for value in item["missing_evidence"]
            ]

            # -----------------------------------------------------
            # Validate evidence IDs
            # -----------------------------------------------------

            for evidence_id in supporting_evidence:

                if evidence_id not in valid_evidence_ids:
                    raise ValueError(
                        f"Hypothesis {index} contains unknown "
                        f"supporting evidence ID: {evidence_id}"
                    )

            for evidence_id in contradicting_evidence:

                if evidence_id not in valid_evidence_ids:
                    raise ValueError(
                        f"Hypothesis {index} contains unknown "
                        f"contradicting evidence ID: {evidence_id}"
                    )

            # -----------------------------------------------------
            # IMPORTANT:
            # An evidence item cannot simultaneously support
            # and contradict the same hypothesis.
            # -----------------------------------------------------

            supporting_set = set(supporting_evidence)
            contradicting_set = set(contradicting_evidence)

            overlap = supporting_set & contradicting_set

            if overlap:
                raise ValueError(
                    f"Hypothesis {index} contains evidence IDs "
                    f"in BOTH supporting and contradicting evidence: "
                    f"{sorted(overlap)}"
                )

            # -----------------------------------------------------
            # Duplicate evidence IDs are also invalid.
            # -----------------------------------------------------

            if len(supporting_evidence) != len(
                set(supporting_evidence)
            ):
                raise ValueError(
                    f"Hypothesis {index} contains duplicate "
                    "supporting evidence IDs."
                )

            if len(contradicting_evidence) != len(
                set(contradicting_evidence)
            ):
                raise ValueError(
                    f"Hypothesis {index} contains duplicate "
                    "contradicting evidence IDs."
                )

            # -----------------------------------------------------
            # Build validated Hypothesis.
            #
            # Confidence is deliberately calculated later by
            # HypothesisScorer.
            # -----------------------------------------------------

            hypotheses.append(
                Hypothesis(
                    hypothesis_id=str(
                        item["hypothesis_id"]
                    ),
                    title=str(
                        item["title"]
                    ),
                    root_cause_category=root_cause_category,
                    explanation=str(
                        item["explanation"]
                    ),
                    supporting_evidence=supporting_evidence,
                    contradicting_evidence=contradicting_evidence,
                    missing_evidence=missing_evidence,
                    confidence=0.0,
                )
            )

        return hypotheses