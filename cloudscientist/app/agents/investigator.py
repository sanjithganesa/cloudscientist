from typing import List, Optional

from app.agents.causal_reasoner import CausalReasoner
from app.agents.evidence_correlator import EvidenceCorrelator
from app.agents.hypothesis_challenger import HypothesisChallenger
from app.agents.hypothesis_scorer import HypothesisScorer
from app.agents.root_cause_analyzer import RootCauseAnalyzer
from app.agents.llm_investigator import LLMInvestigator

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident
from app.models.investigation import InvestigationResult

from app.rag.service import KnowledgeService


class InvestigatorAgent:

    def __init__(
        self,
        llm_investigator: Optional[LLMInvestigator] = None,
    ):
        self.llm_investigator = llm_investigator

        self.correlator = EvidenceCorrelator()
        self.scorer = HypothesisScorer()
        self.challenger = HypothesisChallenger()
        self.causal_reasoner = CausalReasoner()
        self.root_cause_analyzer = RootCauseAnalyzer()
        self.knowledge_service = KnowledgeService()

    # =========================================================
    # LLM-BASED INVESTIGATION
    # =========================================================

    def investigate_with_llm(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> InvestigationResult:

        if self.llm_investigator is None:
            raise ValueError(
                "LLMInvestigator is not configured."
            )

        # -----------------------------------------------------
        # Retrieve relevant knowledge
        # -----------------------------------------------------

        knowledge_query = (
            f"{incident.service} "
            f"{incident.description} "
            f"{' '.join(incident.symptoms)}"
        )

        retrieved_knowledge = self.knowledge_service.retrieve(
            query=knowledge_query,
            top_k=3,
        )

        # -----------------------------------------------------
        # Generate hypotheses with LLM
        # -----------------------------------------------------

        hypotheses = self.llm_investigator.investigate(
            incident=incident,
            evidence=evidence,
            retrieved_knowledge=retrieved_knowledge,
        )

        # -----------------------------------------------------
        # Score hypotheses
        # -----------------------------------------------------

        hypotheses = self.scorer.score(
            hypotheses
        )

        # -----------------------------------------------------
        # Challenge hypotheses
        # -----------------------------------------------------

        challenges = self.challenger.challenge(
            hypotheses
        )

        # -----------------------------------------------------
        # Build causal graph
        # -----------------------------------------------------

        causal_graph = self.causal_reasoner.reason(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
        )

        # -----------------------------------------------------
        # Analyze root cause
        # -----------------------------------------------------

        root_cause = self.root_cause_analyzer.analyze(
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
        )

        # -----------------------------------------------------
        # Generate summary
        # -----------------------------------------------------

        summary = (
            "LLM-assisted investigation completed using "
            "Amazon Nova 2 Lite, retrieved knowledge, "
            "evidence scoring, hypothesis challenging, "
            "and causal reasoning."
        )

        # -----------------------------------------------------
        # Generate next steps
        # -----------------------------------------------------

        recommended_next_steps = list(
            dict.fromkeys(
                root_cause.unresolved_questions
            )
        )

        # -----------------------------------------------------
        # Return investigation result
        # -----------------------------------------------------

        return InvestigationResult(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            root_cause=root_cause,
            retrieved_knowledge=retrieved_knowledge,
            summary=summary,
            recommended_next_steps=recommended_next_steps,
        )

    # =========================================================
    # DETERMINISTIC INVESTIGATION
    # =========================================================

    def investigate(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> InvestigationResult:

        # -----------------------------------------------------
        # Build evidence timeline
        # -----------------------------------------------------

        timeline = self.correlator.correlate(
            incident,
            evidence,
        )

        # -----------------------------------------------------
        # Retrieve relevant knowledge
        # -----------------------------------------------------

        knowledge_query = (
            f"{incident.service} "
            f"{incident.description} "
            f"{' '.join(incident.symptoms)}"
        )

        retrieved_knowledge = self.knowledge_service.retrieve(
            query=knowledge_query,
            top_k=3,
        )

        hypotheses = []

        # =====================================================
        # H1: Database connection pool exhaustion
        # =====================================================

        db_connection_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric == "database_connections"
        ]

        connection_error_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric == "application_error"
        ]

        if (
            db_connection_evidence
            and connection_error_evidence
        ):

            connection_value = (
                db_connection_evidence[0]
                .evidence
                .value
            )

            error_description = (
                connection_error_evidence[0]
                .evidence
                .description
            )

            supporting = []
            contradicting = []

            # -------------------------------------------------
            # Connection count
            # -------------------------------------------------

            if (
                isinstance(connection_value, (int, float))
                and connection_value >= 400
            ):
                supporting.append(
                    f"Database connections increased to "
                    f"{connection_value}."
                )
            else:
                contradicting.append(
                    f"Database connections were only "
                    f"{connection_value}."
                )

            # -------------------------------------------------
            # Application connection failure
            # -------------------------------------------------

            if "connection" in error_description.lower():
                supporting.append(
                    "Application failed to acquire a "
                    "database connection."
                )
            else:
                contradicting.append(
                    "Application logs do not indicate a "
                    "database connection acquisition failure."
                )

            # -------------------------------------------------
            # Temporal evidence
            # -------------------------------------------------

            temporal_evidence = [
                item
                for item in timeline.items
                if (
                    item.phase == "during_incident"
                    and item.evidence.metric
                    in [
                        "database_connections",
                        "application_error",
                    ]
                )
            ]

            if temporal_evidence:
                supporting.append(
                    "Connection-related evidence occurred "
                    "during the incident."
                )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H1",
                    title="Database connection pool exhaustion",
                    explanation=(
                        "The database connection pool may have "
                        "reached its capacity, preventing the "
                        "application from acquiring connections."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=contradicting,
                    missing_evidence=[
                        "Configured database connection pool size",
                    ],
                    confidence=0.0,
                )
            )

        # =====================================================
        # H2: Database CPU saturation
        # =====================================================

        db_cpu_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric == "database_cpu"
        ]

        if db_cpu_evidence:

            cpu_value = (
                db_cpu_evidence[0]
                .evidence
                .value
            )

            supporting = []
            contradicting = []

            if isinstance(cpu_value, (int, float)):

                if cpu_value >= 80:
                    supporting.append(
                        f"Database CPU utilization was "
                        f"{cpu_value}%."
                    )
                else:
                    contradicting.append(
                        f"Database CPU utilization was only "
                        f"{cpu_value}%."
                    )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H2",
                    title="Database CPU saturation",
                    explanation=(
                        "High database CPU utilization could "
                        "reduce database responsiveness and "
                        "contribute to API failures."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=contradicting,
                    missing_evidence=[
                        "Database CPU utilization over a longer "
                        "time window",
                    ],
                    confidence=0.0,
                )
            )

        # =====================================================
        # H3: Deployment-related failure
        # =====================================================

        deployment_evidence = [
            item
            for item in timeline.items
            if item.evidence.metric == "deployment"
        ]

        if deployment_evidence:

            deployment = deployment_evidence[0]

            supporting = []
            contradicting = []

            if deployment.phase == "before_incident":

                supporting.append(
                    (
                        f"Deployment occurred "
                        f"{abs(deployment.minutes_from_incident_start):.0f} "
                        f"minutes before the incident."
                    )
                )

            else:

                contradicting.append(
                    "Deployment did not occur before the incident."
                )

            # -------------------------------------------------
            # Deployment/application configuration
            # -------------------------------------------------

            deployment_errors = [
                item
                for item in timeline.items
                if (
                    item.evidence.metric == "application_error"
                    and "configuration"
                    in item.evidence.description.lower()
                )
            ]

            if deployment_errors:

                supporting.append(
                    "Application logs reported a configuration "
                    "error associated with the deployment."
                )

            hypotheses.append(
                Hypothesis(
                    hypothesis_id="H3",
                    title="Recent deployment caused application failure",
                    explanation=(
                        "A recent deployment may have introduced "
                        "a configuration or application change "
                        "that caused the service to fail."
                    ),
                    supporting_evidence=supporting,
                    contradicting_evidence=contradicting,
                    missing_evidence=[
                        "Application changes introduced in deployment v42",
                        "Comparison with previous deployment v41",
                    ],
                    confidence=0.0,
                )
            )

        # =====================================================
        # Score hypotheses
        # =====================================================

        hypotheses = self.scorer.score(
            hypotheses
        )

        # =====================================================
        # Challenge hypotheses
        # =====================================================

        challenges = self.challenger.challenge(
            hypotheses
        )

        # =====================================================
        # Build causal graph
        # =====================================================

        causal_graph = self.causal_reasoner.reason(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
        )

        # =====================================================
        # Analyze root cause
        # =====================================================

        root_cause = self.root_cause_analyzer.analyze(
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
        )

        # =====================================================
        # Build investigation result
        # =====================================================

        return InvestigationResult(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            root_cause=root_cause,
            retrieved_knowledge=retrieved_knowledge,
            summary=self._generate_summary(
                hypotheses
            ),
            recommended_next_steps=(
                self._generate_next_steps(
                    hypotheses
                )
            ),
        )

    # =========================================================
    # GENERATE INVESTIGATION SUMMARY
    # =========================================================

    def _generate_summary(
        self,
        hypotheses: List[Hypothesis],
    ) -> str:

        if not hypotheses:
            return (
                "No plausible root-cause "
                "hypotheses were identified."
            )

        highest_confidence = max(
            hypotheses,
            key=lambda hypothesis: hypothesis.confidence,
        )

        return (
            f"The strongest current hypothesis is "
            f"'{highest_confidence.title}' "
            f"with confidence "
            f"{highest_confidence.confidence:.2f}."
        )

    # =========================================================
    # GENERATE RECOMMENDED NEXT STEPS
    # =========================================================

    def _generate_next_steps(
        self,
        hypotheses: List[Hypothesis],
    ) -> List[str]:

        steps = []

        for hypothesis in hypotheses:

            for missing in hypothesis.missing_evidence:
                steps.append(missing)

        return list(dict.fromkeys(steps))