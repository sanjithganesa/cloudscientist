from datetime import datetime, timezone
import math
import re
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

import logging

logger = logging.getLogger(__name__)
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

        # Diagnostic: inspect validated LLM hypothesis relationships.
        for hypothesis in hypotheses:
            logger.info(
                "LLM hypothesis validation: id=%s, "
                "supporting=%s, contradicting=%s, missing=%s",
                hypothesis.hypothesis_id,
                hypothesis.supporting_evidence,
                hypothesis.contradicting_evidence,
                hypothesis.missing_evidence,
            )

        # 4. Assess evidence quality and hypothesis completeness.
        # This must happen after hypotheses have been generated.
        evidence_quality = self.evidence_quality_analyzer.analyze(
            timeline=evidence_timeline,
            reference_time=self._quality_reference_time(
                incident,
                evidence,
            ),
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
            reference_time=self._quality_reference_time(
                incident,
                evidence,
            ),
            hypotheses=hypotheses,
        )

        # 7. Score the validated hypotheses.
        hypotheses = self.scorer.score(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        # Diagnostic: inspect final evidence-based confidence scores.
        for hypothesis in hypotheses:
            logger.info(
                "LLM hypothesis score: id=%s, confidence=%.2f, "
                "supporting=%s, contradicting=%s, missing_count=%d",
                hypothesis.hypothesis_id,
                hypothesis.confidence,
                hypothesis.supporting_evidence,
                hypothesis.contradicting_evidence,
                len(hypothesis.missing_evidence),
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
                "database_active_connections",
                "database_max_connections",
                "acquire database connection",
            ),
        )

        # _find_evidence searches metric, description, and source.
        # Application acquisition failures are often present only
        # in the log value, so include narrowly matched application_error
        # records using that value.
        acquisition_error_phrases = (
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

        for item in evidence:
            if item.metric != "application_error":
                continue

            searchable_error = (
                f"{item.description} {item.value}"
            ).lower()

            if any(
                phrase in searchable_error
                for phrase in acquisition_error_phrases
            ):
                pool_evidence.append(item)

        pool_supporting = []
        pool_contradicting = []

        # Keep the evidence IDs unique even when collectors emit
        # duplicate records or multiple descriptions match the same keyword.
        incident_context = (
            f"{incident.description} "
            f"{' '.join(incident.symptoms)}"
        ).lower()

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
                        "well below the configured maximum",
                        "well below maximum",
                        "well below the maximum",
                        "well below the pool limit",
                        "below configured maximum",
                        "below the configured maximum",
                        "below the pool limit",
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

        # Active/max metrics satisfy the telemetry requirement only when
        # both are present, numeric, finite, non-negative integer counts,
        # and internally consistent. A high-but-below-limit snapshot is
        # not treated as proof or contradiction without a documented
        # threshold or time-series context.
        active_items = self._connection_metric_evidence(
            evidence,
            metric_kind="active",
        )

        maximum_items = self._connection_metric_evidence(
            evidence,
            metric_kind="maximum",
        )

        missing_pool_evidence = []

        active_values = self._valid_connection_counts(
            active_items
        )

        maximum_values = self._valid_connection_counts(
            maximum_items
        )

        has_valid_active_count = (
            bool(active_items)
            and len(active_values) == len(active_items)
        )

        has_valid_maximum_count = (
            bool(maximum_items)
            and len(maximum_values) == len(maximum_items)
        )

        # Treat active count and maximum capacity as one completeness
        # requirement. This preserves a single, meaningful penalty
        # when either side of the pool-capacity measurement is unavailable.
        if (
            not has_valid_active_count
            or not has_valid_maximum_count
        ):
            missing_pool_evidence.append(
                "Connection pool active and maximum connections"
            )

        # Multiple distinct readings in the same evidence batch cannot
        # safely be paired without timestamps/window semantics.
        if (
            active_items
            and maximum_items
            and len(active_values) == len(active_items)
            and len(maximum_values) == len(maximum_items)
        ):
            if (
                len(set(active_values)) != 1
                or len(set(maximum_values)) != 1
            ):
                missing_pool_evidence.append(
                    "Consistent active and maximum connection measurements"
                )

            else:
                active_count = active_values[0]
                maximum_count = maximum_values[0]

                if maximum_count <= 0:
                    missing_pool_evidence.append(
                        "A positive maximum database connection capacity"
                    )

                elif active_count > maximum_count:
                    # This may indicate mismatched metric scope,
                    # stale data, or inconsistent telemetry.
                    # Do not call it exhaustion.
                    missing_pool_evidence.append(
                        "Validation of inconsistent active/max connection measurements"
                    )

                elif active_count == maximum_count:
                    # Exact capacity saturation is directly observable.
                    pool_supporting.extend(
                        item.evidence_id
                        for item in active_items + maximum_items
                    )

        pool_supporting = list(
            dict.fromkeys(pool_supporting)
        )

        pool_contradicting = list(
            dict.fromkeys(pool_contradicting)
        )

        missing_pool_evidence = list(
            dict.fromkeys(missing_pool_evidence)
        )

        hypotheses.append(
            Hypothesis(
                hypothesis_id="H1",
                title="Database connection pool exhaustion",
                explanation=(
                    "The application's database connection pool "
                    "may be exhausted, causing requests to wait "
                    "for available connections. Numeric connection "
                    "counts are interpreted conservatively: exact "
                    "capacity saturation is supporting evidence, while "
                    "a below-capacity snapshot is inconclusive without "
                    "a documented threshold or time-series context."
                ),
                supporting_evidence=pool_supporting,
                contradicting_evidence=pool_contradicting,
                missing_evidence=missing_pool_evidence,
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
                # However, a transient peak outside the incident
                # should not be treated as proof of sustained saturation.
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

        no_deployment_phrases = (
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

        # First identify explicit negative deployment evidence.
        for item in deployment_evidence:
            evidence_text = (
                f"{item.metric} {item.description} {item.value}"
            ).lower()

            if any(
                phrase in evidence_text
                for phrase in no_deployment_phrases
            ):
                deployment_contradicting.append(
                    item.evidence_id
                )

        # A deployment record establishes that an event occurred.
        # It is contextual evidence, not proof of causation.
        deployment_events = [
            item
            for item in evidence
            if item.metric == "deployment"
            and item.evidence_id not in deployment_contradicting
        ]

        # Normalize timestamps to UTC before comparing them.
        incident_start = self._normalize_timestamp(
            incident.started_at
        )

        # A deployment must have a known timestamp and occur
        # before or at incident onset.
        # Unknown timestamps cannot establish chronology.
        deployment_events_before_incident = [
            item
            for item in deployment_events
            if (
                item.timestamp is not None
                and self._normalize_timestamp(item.timestamp)
                <= incident_start
            )
        ]

        deployment_context_phrases = (
            "after deployment",
            "after a deployment",
            "following deployment",
            "following a deployment",
            "shortly after deployment",
            "shortly after a new deployment",
            "following a new deployment",
            "after release",
            "after a release",
            "following release",
            "following a release",
            "after a version change",
            "following a version change",
            "deployment introduced",
            "introduced by deployment",
            "introduced by the deployment",
            "newly released",
            "new application version",
            "new version deployed",
            "deployment version changed",
            "near a release",
            "after the release",
            "following the release",
        )

        deployment_failure_phrases = (
            "configuration error",
            "configuration parsing",
            "configuration validation",
            "invalid application configuration",
            "runtime configuration",
            "application startup failure",
            "startup failure",
            "health check failure",
            "health checks failing",
            "fails its health checks",
        )

        # Application errors can support H3 only when:
        # 1. A deployment occurred before or at incident onset.
        # 2. The application error occurred after that deployment.
        # 3. The error describes a deployment-related failure.
        #
        # A deployment record alone remains contextual evidence.
        for deployment in deployment_events_before_incident:
            deployment_time = self._normalize_timestamp(
                deployment.timestamp
            )

            for item in evidence:
                if item.metric != "application_error":
                    continue

                # An application error without a timestamp cannot
                # establish that it occurred after the deployment.
                if item.timestamp is None:
                    continue

                error_time = self._normalize_timestamp(
                    item.timestamp
                )

                # The application error must not precede the deployment.
                if error_time < deployment_time:
                    continue

                error_text = (
                    f"{item.description} {item.value}"
                ).lower()

                has_deployment_context = any(
                    phrase in error_text
                    for phrase in deployment_context_phrases
                ) or any(
                    phrase in incident_context
                    for phrase in deployment_context_phrases
                )

                describes_deployment_failure = any(
                    phrase in error_text
                    for phrase in deployment_failure_phrases
                )

                if (
                    has_deployment_context
                    and describes_deployment_failure
                ):
                    deployment_supporting.append(
                        item.evidence_id
                    )

        # Avoid duplicate evidence IDs if multiple deployment
        # records satisfy the temporal conditions.
        deployment_supporting = list(
            dict.fromkeys(deployment_supporting)
        )

        hypotheses.append(
            Hypothesis(
                hypothesis_id="H3",
                title="Recent deployment caused application failure",
                explanation=(
                    "A deployment may have introduced a configuration "
                    "or application regression. A deployment record alone "
                    "is not causal evidence; a related application failure "
                    "must also be observed."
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
    def _connection_metric_evidence(
        evidence: List[Evidence],
        metric_kind: str,
    ) -> List[Evidence]:
        """Return evidence records for recognized active/max connection metrics.

        Exact normalized aliases are used deliberately: generic metrics such
        as ``database_connections`` must not be mistaken for active or maximum
        capacity measurements.
        """
        aliases = {
            "active": {
                "database_active_connections",
                "active_database_connections",
                "db_active_connections",
                "active_connections",
                "connection_pool_active_connections",
                "pool_active_connections",
            },
            "maximum": {
                "database_max_connections",
                "max_database_connections",
                "db_max_connections",
                "max_connections",
                "connection_pool_max_connections",
                "pool_max_connections",
            },
        }

        if metric_kind not in aliases:
            raise ValueError(
                "metric_kind must be either 'active' or 'maximum'."
            )

        matches = []

        for item in evidence:
            raw_metric = getattr(item, "metric", None)

            if not isinstance(raw_metric, str):
                continue

            normalized_metric = re.sub(
                r"[^a-z0-9]+",
                "_",
                raw_metric.strip().lower(),
            ).strip("_")

            if normalized_metric in aliases[metric_kind]:
                matches.append(item)

        return matches

    @classmethod
    def _valid_connection_counts(
        cls,
        items: List[Evidence],
    ) -> List[int]:
        """Parse valid connection counts, rejecting booleans and bad values."""
        counts = []

        for item in items:
            value = cls._numeric_value(
                getattr(item, "value", None)
            )

            if value is None or not math.isfinite(value):
                continue

            if value < 0 or not value.is_integer():
                continue

            counts.append(int(value))

        return counts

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
    def _normalize_timestamp(
        timestamp: datetime,
    ) -> datetime:
        """Normalize a timestamp to UTC for reliable comparisons."""
        if timestamp.tzinfo is None:
            return timestamp.replace(tzinfo=timezone.utc)

        return timestamp.astimezone(timezone.utc)

    @staticmethod
    def _quality_reference_time(
        incident: Incident,
        evidence: List[Evidence],
    ) -> datetime:

        timestamps = [incident.started_at]

        if incident.ended_at is not None:
            timestamps.append(incident.ended_at)

        # Ignore evidence with unknown timestamps.
        timestamps.extend(
            item.timestamp
            for item in evidence
            if item.timestamp is not None
        )

        normalized = [
            InvestigatorAgent._normalize_timestamp(timestamp)
            for timestamp in timestamps
        ]

        return max(normalized)

    @staticmethod
    def _numeric_value(value) -> Optional[float]:

        if isinstance(value, bool):
            return None

        if isinstance(value, (int, float)):
            numeric = float(value)
            return numeric if math.isfinite(numeric) else None

        if isinstance(value, str):
            cleaned = (
                value.strip()
                .replace(",", "")
                .replace("%", "")
            )

            if not cleaned:
                return None

            try:
                numeric = float(cleaned)
            except ValueError:
                return None

            return numeric if math.isfinite(numeric) else None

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