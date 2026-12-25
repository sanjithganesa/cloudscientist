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

    SOURCE_CLASSIFICATIONS = {
        "cloudwatch": "telemetry",
        "cloudwatch logs": "telemetry",
        "deployment system": "deployment",
        "incident report": "narrative",
    }

    REQUIRED_SOURCES = {
        "H1": {
            "Application connection-acquisition errors": {
                "cloudwatch logs",
            },
        },
    }

    QUALITY_SCORES = {
        "high": 2,
        "moderate": 1,
        "low": 0,
    }

    def analyze(
        self,
        timeline: EvidenceTimeline,
        reference_time: Optional[datetime] = None,
        hypotheses: Optional[List[Hypothesis]] = None,
    ) -> EvidenceQualityAssessment:

        if reference_time is None:
            reference_time = datetime.now(timezone.utc)

        reference_time = self._normalize_datetime(reference_time)

        conflicts = self._detect_conflicts(timeline)

        assessments = []

        for timeline_item in timeline.items:

            item = timeline_item.evidence
            issues = []

            conflict_message = conflicts.get(item.evidence_id)

            if conflict_message:
                issues.append(conflict_message)

            # 1. Evidence strength.
            evidence_strength = {
                "strong": "high",
                "moderate": "moderate",
                "weak": "low",
            }.get(item.strength, "unknown")

            # 2. Evidence freshness.
            if item.timestamp is None:

                freshness = "unknown"

                issues.append(
                    "Evidence timestamp is unknown; freshness "
                    "cannot be assessed."
                )

            else:

                timestamp = self._normalize_datetime(
                    item.timestamp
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

            # 3. Temporal relevance.
            temporal_relevance = {
                "during_incident": "high",
                "before_incident": "moderate",
                "after_incident": "low",
                "unknown": "unknown",
            }[timeline_item.phase]

            assessments.append(
                EvidenceQualityItem(
                    evidence_id=item.evidence_id,
                    source_type=self._classify_source(item.source),
                    evidence_strength=evidence_strength,
                    freshness=freshness,
                    temporal_relevance=temporal_relevance,
                    issues=issues,
                )
            )

        # 4. Hypothesis completeness.
        completeness = self._assess_completeness(
            timeline=timeline,
            hypotheses=hypotheses or [],
        )

        missing_information = [
            f"{item.hypothesis_id}: {missing}"
            for item in completeness
            for missing in item.missing_telemetry
        ]

        # 5. Aggregate evidence quality.
        overall_assessment = self._calculate_overall_quality(
            assessments
        )

        return EvidenceQualityAssessment(
            items=assessments,
            hypothesis_completeness=completeness,
            missing_information=missing_information,
            overall_assessment=overall_assessment,
        )

    def _detect_conflicts(
        self,
        timeline: EvidenceTimeline,
    ) -> dict:
        """
        Detect different numeric observations for the same
        metric at the same instant.

        Different timestamps are treated as separate observations.
        Equivalent timezone-aware timestamps are normalized to UTC.

        Evidence without timestamps is excluded because its
        chronological relationship cannot be established.

        Conflicts are flagged for investigation. No evidence is
        automatically discarded or considered incorrect.
        """

        observations = {}

        for timeline_item in timeline.items:

            evidence = timeline_item.evidence

            # Boolean values must not be treated as numeric values.
            if (
                isinstance(evidence.value, bool)
                or not isinstance(evidence.value, (int, float))
            ):
                continue

            # Unknown timestamps cannot be used to establish
            # that two observations occurred at the same instant.
            if evidence.timestamp is None:
                continue

            metric = evidence.metric.strip().lower()

            timestamp = self._normalize_datetime(
                evidence.timestamp
            )

            key = (metric, timestamp)

            observations.setdefault(key, []).append(evidence)

        conflicts = {}

        for (metric, timestamp), items in observations.items():

            # A single observation cannot establish a conflict.
            if len(items) < 2:
                continue

            values = {
                float(item.value)
                for item in items
            }

            # Identical numeric observations are not conflicts.
            if len(values) <= 1:
                continue

            # Build diagnostic details only for actual conflicts.
            details = [
                (
                    f"{item.evidence_id} "
                    f"(source={item.source}, value={item.value})"
                )
                for item in items
            ]

            conflict_message = (
                f"Conflicting observations for metric "
                f"'{metric}' at {timestamp.isoformat()}: "
                f"{'; '.join(details)}."
            )

            # Associate the same conflict with every involved item.
            for item in items:
                conflicts[item.evidence_id] = conflict_message

        return conflicts

    @staticmethod
    def _normalize_datetime(value: datetime) -> datetime:

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)

    @classmethod
    def _classify_source(cls, source: str) -> str:

        normalized_source = source.strip().lower()

        return cls.SOURCE_CLASSIFICATIONS.get(
            normalized_source,
            "unknown",
        )

    def _calculate_overall_quality(
        self,
        assessments: List[EvidenceQualityItem],
    ) -> str:

        scores = []

        for item in assessments:

            dimensions = [
                item.evidence_strength,
                item.freshness,
                item.temporal_relevance,
            ]

            for dimension in dimensions:

                score = self.QUALITY_SCORES.get(dimension)

                # Unknown values are excluded rather than
                # automatically treated as low quality.
                if score is not None:
                    scores.append(score)

        if not scores:
            return "unknown"

        average_score = sum(scores) / len(scores)

        if average_score >= 1.5:
            return "high"

        if average_score >= 0.75:
            return "moderate"

        return "low"

    def _assess_completeness(
        self,
        timeline: EvidenceTimeline,
        hypotheses: List[Hypothesis],
    ) -> List[HypothesisCompletenessAssessment]:

        results = []

        for hypothesis in hypotheses:

            hypothesis_id = hypothesis.hypothesis_id

            requirements = self.TELEMETRY_REQUIREMENTS.get(
                hypothesis_id
            )

            if requirements is None:
                continue

            available = []
            missing = []

            for requirement, accepted_metrics in requirements.items():

                normalized_metrics = {
                    metric.strip().lower()
                    for metric in accepted_metrics
                }

                matching_items = [
                    item.evidence
                    for item in timeline.items
                    if item.evidence.metric.strip().lower()
                    in normalized_metrics
                ]

                required_sources = self.REQUIRED_SOURCES.get(
                    hypothesis_id,
                    {},
                ).get(requirement)

                if required_sources is not None:

                    matching_items = [
                        item
                        for item in matching_items
                        if item.source.strip().lower()
                        in required_sources
                    ]

                if matching_items:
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
                    required_telemetry=list(requirements.keys()),
                    available_telemetry=available,
                    missing_telemetry=missing,
                    completeness_ratio=completeness_ratio,
                )
            )

        return results