from datetime import datetime, timezone
from typing import List, Optional

from app.models.timeline import EvidenceTimeline
from app.models.hypothesis import Hypothesis

from app.models.evidence_quality import (
    EvidenceQualityAssessment,
    EvidenceQualityItem,
    HypothesisCompletenessAssessment,
)


class EvidenceQualityAnalyzer:

    # Required telemetry for each supported hypothesis.
    #
    # Each requirement contains the metric names that can
    # satisfy that particular telemetry requirement.

    TELEMETRY_REQUIREMENTS = {

        "H1": {
            "Active database connections": {
                "database_active_connections",
            },
            "Maximum database connection capacity": {
                "database_max_connections",
            },
            "Application connection-acquisition errors": {
                "application_error",
                "application_symptom",
            },
        },

        "H2": {
            "Database CPU observation": {
                "database_cpu",
            },
            "Database CPU history": {
                "database_cpu_history",
                "database_cpu_timeseries",
            },
            "Database query latency": {
                "database_query_latency",
                "query_latency",
            },
        },

        "H3": {
            "Deployment event": {
                "deployment",
            },
            "Pre-deployment error rate": {
                "pre_deployment_error_rate",
                "error_rate_before_deployment",
            },
            "Post-deployment error rate": {
                "post_deployment_error_rate",
                "error_rate_after_deployment",
            },
        },
    }

    def analyze(
        self,
        timeline: EvidenceTimeline,
        reference_time: Optional[datetime] = None,
        hypotheses: Optional[List[Hypothesis]] = None,
    ) -> EvidenceQualityAssessment:

        if reference_time is None:
            reference_time = datetime.now(timezone.utc)

        # Normalize the reference time.
        if reference_time.tzinfo is None:
            reference_time = reference_time.replace(
                tzinfo=timezone.utc
            )

        assessments = []

        for timeline_item in timeline.items:

            item = timeline_item.evidence
            issues = []

            # 1. Evidence strength assessment.
            evidence_strength = {
                "strong": "high",
                "moderate": "moderate",
                "weak": "low",
            }.get(item.strength, "unknown")

            # 2. Freshness assessment.
            timestamp = item.timestamp

            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(
                    tzinfo=timezone.utc
                )

            age_seconds = (
                reference_time - timestamp
            ).total_seconds()

            if age_seconds < 0:

                freshness = "unknown"

                issues.append(
                    "Evidence timestamp is in the future."
                )

            elif age_seconds <= 300:

                freshness = "high"

            elif age_seconds <= 3600:

                freshness = "moderate"

            else:

                freshness = "low"

            # 3. Temporal relevance assessment.
            temporal_relevance = {
                "during_incident": "high",
                "before_incident": "moderate",
                "after_incident": "low",
            }[timeline_item.phase]

            assessments.append(
                EvidenceQualityItem(
                    evidence_id=item.evidence_id,
                    evidence_strength=evidence_strength,
                    freshness=freshness,
                    temporal_relevance=temporal_relevance,
                    issues=issues,
                )
            )

        # 4. Hypothesis-specific completeness assessment.
        completeness = self._assess_completeness(
            timeline=timeline,
            hypotheses=hypotheses or [],
        )

        missing_information = []

        for item in completeness:

            for missing in item.missing_telemetry:

                missing_information.append(
                    f"{item.hypothesis_id}: {missing}"
                )

        return EvidenceQualityAssessment(
            items=assessments,
            hypothesis_completeness=completeness,
            missing_information=missing_information,
            overall_assessment="unknown",
        )

    def _assess_completeness(
        self,
        timeline: EvidenceTimeline,
        hypotheses: List[Hypothesis],
    ) -> List[HypothesisCompletenessAssessment]:

        observed_metrics = {
            item.evidence.metric.strip().lower()
            for item in timeline.items
        }

        results = []

        for hypothesis in hypotheses:

            hypothesis_id = hypothesis.hypothesis_id

            requirements = self.TELEMETRY_REQUIREMENTS.get(
                hypothesis_id
            )

            # Unknown hypotheses are not assessed using
            # assumptions from another hypothesis.
            if requirements is None:
                continue

            available = []
            missing = []

            for requirement, accepted_metrics in requirements.items():

                normalized_metrics = {
                    metric.lower()
                    for metric in accepted_metrics
                }

                if observed_metrics.intersection(
                    normalized_metrics
                ):

                    available.append(requirement)

                else:

                    missing.append(requirement)

            total_requirements = len(requirements)

            completeness_ratio = (
                len(available) / total_requirements
                if total_requirements
                else 0.0
            )

            results.append(
                HypothesisCompletenessAssessment(
                    hypothesis_id=hypothesis_id,
                    required_telemetry=list(
                        requirements.keys()
                    ),
                    available_telemetry=available,
                    missing_telemetry=missing,
                    completeness_ratio=completeness_ratio,
                )
            )

        return results