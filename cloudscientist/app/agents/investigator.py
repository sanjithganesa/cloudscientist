
from typing import List, Optional

from app.agents.causal_reasoner import CausalReasoner
from app.agents.evidence_correlator import EvidenceCorrelator
from app.agents.evidence_quality_analyzer import EvidenceQualityAnalyzer
from app.agents.evidence_relationship_validator import (
    EvidenceRelationshipValidator,
)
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
        self.evidence_quality_analyzer = EvidenceQualityAnalyzer()
        self.scorer = HypothesisScorer()
        self.relationship_validator = EvidenceRelationshipValidator()
        self.challenger = HypothesisChallenger()
        self.causal_reasoner = CausalReasoner()
        self.root_cause_analyzer = RootCauseAnalyzer()
        self.knowledge_service = KnowledgeService()

    # --------------------------------------------------
    # Deterministic investigation
    # --------------------------------------------------

    def investigate(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> InvestigationResult:

        # 1. Build a chronological timeline for the collected evidence.
        evidence_timeline = self.correlator.correlate(
            incident=incident,
            evidence=evidence,
        )

        # 2. Generate hypotheses using deterministic rules.
        hypotheses = self._generate_hypotheses(
            incident=incident,
            evidence=evidence,
        )

        # 3. Validate evidence references and relationships.
        hypotheses = self.relationship_validator.validate(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 4. Assess evidence quality and hypothesis completeness.
        # This must happen after hypotheses have been generated.
        evidence_quality = self.evidence_quality_analyzer.analyze(
            timeline=evidence_timeline,
            hypotheses=hypotheses,
        )

        # 5. Score the validated hypotheses.
        hypotheses = self.scorer.score(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 6. Challenge hypotheses using the actual evidence.
        challenges = self.challenger.challenge(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 7. Construct the causal graph.
        causal_graph = self.causal_reasoner.reason(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
        )

        # 8. Analyze the root cause.
        root_cause = self.root_cause_analyzer.analyze(
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            evidence=evidence,
        )

        # 9. Build a concise summary.
        summary = self._build_summary(
            incident=incident,
            hypotheses=hypotheses,
            root_cause=root_cause,
        )

        # 10. Return the complete investigation result.
        return InvestigationResult(
            incident=incident,
            evidence=evidence,
            evidence_timeline=evidence_timeline,
            evidence_quality=evidence_quality,
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            root_cause=root_cause,
            retrieved_knowledge=[],
            summary=summary,
            recommended_next_steps=list(
                root_cause.unresolved_questions
            ),
        )

    # --------------------------------------------------
    # LLM-based investigation
    # --------------------------------------------------

    def investigate_with_llm(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> InvestigationResult:

        if self.llm_investigator is None:
            raise RuntimeError(
                "LLMInvestigator has not been configured."
            )

        # 1. Build a chronological timeline for the collected evidence.
        evidence_timeline = self.correlator.correlate(
            incident=incident,
            evidence=evidence,
        )

        # 2. Build a query for semantic knowledge retrieval.
        knowledge_query = "\n".join(
            [
                f"Incident ID: {incident.incident_id}",
                f"Service: {incident.service}",
                f"Description: {incident.description}",
                *[
                    (
                        f"Metric: {item.metric}; "
                        f"Value: {item.value}; "
                        f"Source: {item.source}; "
                        f"Description: {item.description}"
                    )
                    for item in evidence
                ],
            ]
        )

        # 3. Retrieve relevant historical knowledge.
        knowledge = self.knowledge_service.retrieve(
            query=knowledge_query,
            top_k=3,
        )

        # 4. Generate hypotheses using the LLM.
        hypotheses = self.llm_investigator.investigate(
            incident=incident,
            evidence=evidence,
            retrieved_knowledge=knowledge,
        )

        # 5. Validate evidence references and relationships.
        hypotheses = self.relationship_validator.validate(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 6. Assess evidence quality and hypothesis completeness.
        evidence_quality = self.evidence_quality_analyzer.analyze(
            timeline=evidence_timeline,
            hypotheses=hypotheses,
        )

        # 7. Score the validated hypotheses.
        hypotheses = self.scorer.score(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 8. Challenge hypotheses using the actual evidence.
        challenges = self.challenger.challenge(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # 9. Construct the causal graph.
        causal_graph = self.causal_reasoner.reason(
            incident=incident,
            evidence=evidence,
            hypotheses=hypotheses,
        )

        # 10. Analyze the root cause.
        root_cause = self.root_cause_analyzer.analyze(
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            evidence=evidence,
        )

        # 11. Build the summary.
        summary = self._build_summary(
            incident=incident,
            hypotheses=hypotheses,
            root_cause=root_cause,
        )

        # 12. Return the complete investigation result.
        return InvestigationResult(
            incident=incident,
            evidence=evidence,
            evidence_timeline=evidence_timeline,
            evidence_quality=evidence_quality,
            hypotheses=hypotheses,
            challenges=challenges,
            causal_graph=causal_graph,
            root_cause=root_cause,
            retrieved_knowledge=knowledge,
            summary=summary,
            recommended_next_steps=list(
                root_cause.unresolved_questions
            ),
        )

    # --------------------------------------------------
    # Deterministic hypothesis generation
    # --------------------------------------------------

    def _generate_hypotheses(
        self,
        incident: Incident,
        evidence: List[Evidence],
    ) -> List[Hypothesis]:

        hypotheses = []

        # ==================================================
        # H1: Database connection pool exhaustion
        # ==================================================

        pool_evidence = self._find_evidence(
            evidence,
            (
                "connection pool",
                "pool exhaustion",
                "pool usage",
                "database connections",
                "database_connections",
                "database connection",
                "acquire database connection",
            ),
        )

        pool_supporting = []
        pool_contradicting = []

        # Incident-level context can provide causal signals that
        # collectors may not capture as structured evidence.
        incident_context = (
            f"{incident.description} "
            f"{' '.join(incident.symptoms)}"
        ).lower()

        explicit_pool_signals = (
            "connection acquisition timeout",
            "connection acquisition timeouts",
            "connection acquisition failure",
            "connection acquisition failures",
            "unable to acquire database connection",
            "unable to obtain database connection",
            "requests are waiting for database connections",
            "database connections exhausted",
            "connection pool exhausted",
        )

        if any(
            phrase in incident_context
            for phrase in explicit_pool_signals
        ):
            # Incident context supports the hypothesis, but does not
            # become an evidence reference because it is not an
            # Evidence object.
            pass

        for item in pool_evidence:
            value = self._numeric_value(item.value)

            evidence_text = (
                f"{item.metric} {item.description} {item.value}"
            ).lower()

            if value is not None:
                # A raw connection count has no universal threshold.
                # Classify it only when its context is informative.
                supports_pool_exhaustion = any(
                    phrase in evidence_text
                    for phrase in (
                        "increased",
                        "near maximum",
                        "near the maximum",
                        "above the limit",
                        "pool exhausted",
                        "too many connections",
                    )
                )

                contradicts_pool_exhaustion = any(
                    phrase in evidence_text
                    for phrase in (
                        "well below configured maximum",
                        "well below the pool limit",
                        "sufficient connections available",
                    )
                )

                if supports_pool_exhaustion:
                    pool_supporting.append(
                        item.evidence_id
                    )

                elif contradicts_pool_exhaustion:
                    pool_contradicting.append(
                        item.evidence_id
                    )

            elif any(
                phrase in evidence_text
                for phrase in (
                    "unable to acquire database connection",
                    "failed to acquire database connection",
                    "acquire database connection",
                    "database connection acquisition timeout",
                    "all database connections are in use",
                    "too many connections",
                    "connection pool exhausted",
                    "connection acquisition failure",
                    "connection acquisition failures",
                )
            ):
                pool_supporting.append(
                    item.evidence_id
                )

        hypotheses.append(
            Hypothesis(
                hypothesis_id="H1",
                title="Database connection pool exhaustion",
                explanation=(
                    "The application's database connection pool "
                    "may be exhausted, causing requests to wait "
                    "for available connections."
                ),
                supporting_evidence=pool_supporting,
                contradicting_evidence=pool_contradicting,
                missing_evidence=[
                    "Connection pool active and maximum connections",
                ],
                confidence=0.5,
            )
        )

        # ==================================================
        # H2: Database CPU saturation
        # ==================================================

        cpu_evidence = self._find_evidence(
            evidence,
            (
                "database cpu",
                "db cpu",
                "cpu utilization",
                "cpu usage",
            ),
        )

        cpu_supporting = []
        cpu_contradicting = []

        for item in cpu_evidence:
            value = self._numeric_value(item.value)

            evidence_text = (
                f"{item.metric} {item.description} {item.value}"
            ).lower()

            if value is None:
                continue

            if value >= 80:
                # High CPU normally supports saturation.
                #
                # However, if the evidence explicitly says that the
                # CPU spike was brief, happened before the incident,
                # or returned to normal/baseline, it should NOT be
                # treated as proof of sustained saturation.
                transient_cpu = any(
                    phrase in evidence_text
                    for phrase in (
                        "peaked briefly",
                        "brief peak",
                        "briefly",
                        "before the incident",
                        "returned to normal",
                        "returned to baseline",
                    )
                )

                if not transient_cpu:
                    cpu_supporting.append(
                        item.evidence_id
                    )

            elif value < 50:
                # A low snapshot alone does not rule out a CPU spike.
                # Require wording indicating sustained or
                # incident-period observations.
                sustained_low_cpu = any(
                    phrase in evidence_text
                    for phrase in (
                        "remained at",
                        "remained below",
                        "sustained",
                        "throughout the incident",
                        "during the incident window",
                        "over the incident window",
                    )
                )

                if sustained_low_cpu:
                    cpu_contradicting.append(
                        item.evidence_id
                    )

        hypotheses.append(
            Hypothesis(
                hypothesis_id="H2",
                title="Database CPU saturation",
                explanation=(
                    "High database CPU utilization may be slowing "
                    "query execution and increasing application latency."
                ),
                supporting_evidence=cpu_supporting,
                contradicting_evidence=cpu_contradicting,
                missing_evidence=[
                    "Database query latency",
                    "Database CPU utilization over the incident window",
                ],
                confidence=0.5,
            )
        )

        # ==================================================
        # H3: Deployment-related failure
        # ==================================================

        deployment_evidence = self._find_evidence(
            evidence,
            (
                "deployment",
                "release",
                "version change",
                "rollback",
            ),
        )

        deployment_supporting = []
        deployment_contradicting = []

        for item in deployment_evidence:
            evidence_text = (
                f"{item.metric} "
                f"{item.description} "
                f"{item.value}"
            ).lower()

            # --------------------------------------------------
            # First detect explicit evidence that NO deployment
            # or release occurred.
            #
            # This must happen before positive detection because
            # negative evidence can itself contain the word
            # "deployment".
            # --------------------------------------------------

            no_deployment = any(
                phrase in evidence_text
                for phrase in (
                    "no deployment",
                    "no deployment occurred",
                    "no deployment was",
                    "no deployment took place",
                    "no release",
                    "no release occurred",
                    "no release was",
                    "no release took place",
                    "without a deployment",
                    "without deployment",
                    "without a release",
                    "no version change",
                    "no version change occurred",
                )
            )

            if no_deployment:
                deployment_contradicting.append(
                    item.evidence_id
                )

                # Do not classify the same evidence as support.
                continue

            # --------------------------------------------------
            # Detect evidence that an actual deployment/release
            # happened.
            #
            # Includes the existing test case:
            #
            # "Deployment version v42 was released."
            # --------------------------------------------------

            actual_deployment = any(
                phrase in evidence_text
                for phrase in (
                    "deployment occurred",
                    "deployment was made",
                    "deployment was performed",
                    "deployment took place",
                    "deployment version",
                    "deployed version",
                    "deployment ",
                    "release occurred",
                    "release was made",
                    "release was performed",
                    "release took place",
                    "was released",
                    "were released",
                    "version change occurred",
                    "version was changed",
                    "rollback occurred",
                    "rollback was performed",
                    "deployment failed",
                    "release failed",
                    "deployment regression",
                    "release regression",
                )
            )

            if actual_deployment:
                deployment_supporting.append(
                    item.evidence_id
                )

        hypotheses.append(
            Hypothesis(
                hypothesis_id="H3",
                title="Recent deployment caused application failure",
                explanation=(
                    "A recent deployment or release change may have "
                    "introduced a regression affecting the application."
                ),
                supporting_evidence=deployment_supporting,
                contradicting_evidence=deployment_contradicting,
                missing_evidence=[
                    "Deployment timeline compared with incident onset",
                    "Application error rates before and after deployment",
                ],
                confidence=0.5,
            )
        )

        return hypotheses

    # --------------------------------------------------
    # Evidence utilities
    # --------------------------------------------------

    @staticmethod
    def _find_evidence(
        evidence: List[Evidence],
        keywords: tuple,
    ) -> List[Evidence]:

        matches = []

        for item in evidence:
            searchable_text = (
                f"{item.metric} "
                f"{item.description} "
                f"{item.source}"
            ).lower()

            if any(
                keyword in searchable_text
                for keyword in keywords
            ):
                matches.append(item)

        return matches

    @staticmethod
    def _numeric_value(value) -> Optional[float]:

        if isinstance(value, bool):
            return None

        if isinstance(value, (int, float)):
            return float(value)

        if isinstance(value, str):
            cleaned = value.strip().replace("%", "")

            try:
                return float(cleaned)
            except ValueError:
                return None

        return None

    # --------------------------------------------------
    # Investigation summary
    # --------------------------------------------------

    @staticmethod
    def _build_summary(
        incident: Incident,
        hypotheses: List[Hypothesis],
        root_cause,
    ) -> str:

        return (
            f"Investigation of incident {incident.incident_id} "
            f"affecting {incident.service}. "
            f"Evaluated {len(hypotheses)} hypotheses. "
            f"Leading hypothesis: {root_cause.primary_hypothesis}. "
            f"Confidence: {root_cause.confidence:.2f}. "
            f"{root_cause.conclusion}"
        )
