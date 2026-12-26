from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import AWS_REGION, BEDROCK_MODEL_ID
from app.models.incident import Incident


def main():

    incident = Incident(
        incident_id="LLM-001",
        service="payment-api",
        severity="HIGH",
        started_at="2026-09-22T10:30:00",
        symptoms=[
            "API latency increased",
            "HTTP 500 errors increased",
            "Database connections increased",
        ],
        affected_services=[
            "payment-api",
            "orders-api",
            "postgres-db",
        ],
        description=(
            "Payment API experiencing elevated latency "
            "and errors."
        ),
    )

    # ---------------------------------------------------------
    # Evidence
    # ---------------------------------------------------------

    evidence_agent = EvidenceAgent()

    evidence = evidence_agent.collect(
        incident
    )

    # ---------------------------------------------------------
    # Bedrock
    # ---------------------------------------------------------

    llm = BedrockLLM(
        model_id=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
    )

    llm_investigator = LLMInvestigator(
        llm_client=llm
    )

    # ---------------------------------------------------------
    # Complete investigation
    # ---------------------------------------------------------

    investigator = InvestigatorAgent(
        llm_investigator=llm_investigator
    )

    result = investigator.investigate_with_llm(
        incident=incident,
        evidence=evidence,
    )

    # ---------------------------------------------------------
    # Print results
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print("CLOUDSCIENTIST LLM INVESTIGATION")
    print("=" * 70)

    print("\nHYPOTHESES")

    for hypothesis in result.hypotheses:

        print(
            f"\n{hypothesis.hypothesis_id}: "
            f"{hypothesis.title}"
        )

        print(
            f"Confidence: "
            f"{hypothesis.confidence:.2f}"
        )

        print(
            f"Explanation: "
            f"{hypothesis.explanation}"
        )

        print("\nSupporting:")
        for item in hypothesis.supporting_evidence:
            print(f"  + {item}")

        print("\nContradicting:")
        for item in hypothesis.contradicting_evidence:
            print(f"  - {item}")

        print("\nMissing:")
        for item in hypothesis.missing_evidence:
            print(f"  ? {item}")

    print("\n" + "=" * 70)
    print("ROOT CAUSE")
    print("=" * 70)

    print(
        f"\nHypothesis: "
        f"{result.root_cause.primary_hypothesis}"
    )

    print(
        f"Confidence: "
        f"{result.root_cause.confidence:.2f}"
    )

    print(
        f"\nConclusion:\n"
        f"{result.root_cause.conclusion}"
    )

    print("\nReasoning:")

    for item in result.root_cause.reasoning:
        print(f"  - {item}")

    print("\nUnresolved questions:")

    for item in result.root_cause.unresolved_questions:
        print(f"  ? {item}")


if __name__ == "__main__":
    main()