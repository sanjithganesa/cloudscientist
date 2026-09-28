import json

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import AWS_REGION, BEDROCK_MODEL_ID
from app.models.incident import Incident


def load_incidents():
    with open(
        "datasets/evaluation/incidents.json",
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def main():

    incidents = load_incidents()

    evidence_agent = EvidenceAgent()

    deterministic_agent = InvestigatorAgent()

    llm_client = BedrockLLM(
        model_id=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
    )

    llm_investigator = LLMInvestigator(
        llm_client=llm_client,
    )

    llm_agent = InvestigatorAgent(
        llm_investigator=llm_investigator,
    )

    for case in incidents:

        incident = Incident(**case)

        evidence = evidence_agent.collect(
            incident
        )

        deterministic_result = (
            deterministic_agent.investigate(
                incident=incident,
                evidence=evidence,
            )
        )

        llm_result = (
            llm_agent.investigate_with_llm(
                incident=incident,
                evidence=evidence,
            )
        )

        print("\n" + "=" * 70)
        print(f"Incident: {incident.incident_id}")
        print(f"Expected: {case['expected_root_cause']}")

        print("\nDETERMINISTIC")
        print(
            "Root cause:",
            deterministic_result.root_cause.primary_hypothesis_id,
        )
        print(
            "Confidence:",
            deterministic_result.root_cause.confidence,
        )

        print("\nLLM")
        print(
            "Root cause:",
            llm_result.root_cause.primary_hypothesis_id,
        )
        print(
            "Hypothesis:",
            llm_result.root_cause.primary_hypothesis,
        )
        print(
            "Confidence:",
            llm_result.root_cause.confidence,
        )

        print("\nLLM HYPOTHESES")
        for hypothesis in llm_result.hypotheses:
            print(f"\n{hypothesis.hypothesis_id}: {hypothesis.title}")
            print(f"  Supporting: {hypothesis.supporting_evidence}")
            print(f"  Contradicting: {hypothesis.contradicting_evidence}")
            print(f"  Missing: {hypothesis.missing_evidence}")
            print(f"  Confidence: {hypothesis.confidence}")

if __name__ == "__main__":
    main()
