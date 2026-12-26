from datetime import datetime, timedelta, timezone

from app.agents.evidence_quality_analyzer import (
    EvidenceQualityAnalyzer,
)

from app.models.evidence import Evidence

from app.models.timeline import (
    EvidenceTimeline,
    EvidenceTimelineItem,
)

from app.models.hypothesis import Hypothesis


def create_evidence(strength="strong", timestamp=None):

    return Evidence(
        evidence_id="E1",
        source="CloudWatch",
        timestamp=timestamp or datetime(
            2026, 9, 22, 10, 30
        ),
        metric="database_cpu",
        value=90,
        description="Database CPU measurement.",
        strength=strength,
    )


def create_timeline(
    evidence,
    phase="during_incident",
):

    return EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=evidence,
                phase=phase,
                minutes_from_incident_start=0,
            )
        ]
    )


def test_strong_evidence_has_high_strength():

    evidence = create_evidence("strong")

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 31,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].evidence_strength == "high"


def test_weak_evidence_has_low_strength():

    evidence = create_evidence("weak")

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 31,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].evidence_strength == "low"


def test_recent_evidence_has_high_freshness():

    evidence = create_evidence()

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 32,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].freshness == "high"


def test_old_evidence_has_low_freshness():

    evidence = create_evidence()

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 12, 30,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].freshness == "low"


def test_evidence_during_incident_has_high_temporal_relevance():

    evidence = create_evidence()

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(
            evidence,
            "during_incident",
        ),
        datetime(
            2026, 9, 22, 10, 31,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].temporal_relevance == "high"


def test_evidence_before_incident_has_moderate_temporal_relevance():

    evidence = create_evidence()

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(
            evidence,
            "before_incident",
        ),
        datetime(
            2026, 9, 22, 10, 31,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].temporal_relevance == "moderate"


def test_future_evidence_timestamp_is_unknown():

    evidence = create_evidence()

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 20,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].freshness == "unknown"

    assert len(result.items[0].issues) == 1

    assert (
        "Evidence timestamp is in the future."
        in result.items[0].issues
    )
def test_overall_quality_is_high_for_recent_strong_evidence():

    evidence = create_evidence("strong")

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 31,
            tzinfo=timezone.utc,
        ),
    )

    assert result.overall_assessment == "high"


def test_overall_quality_is_low_for_weak_stale_evidence():

    evidence = create_evidence(
        "weak",
        datetime(2026, 9, 22, 10, 30),
    )

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence, "after_incident"),
        datetime(
            2026, 9, 22, 12, 30,
            tzinfo=timezone.utc,
        ),
    )

    assert result.overall_assessment == "low"


def test_empty_evidence_has_unknown_overall_quality():

    result = EvidenceQualityAnalyzer().analyze(
        EvidenceTimeline(items=[]),
    )

    assert result.overall_assessment == "unknown"

def create_hypothesis(hypothesis_id="H1"):

    return Hypothesis(
        hypothesis_id=hypothesis_id,
        title="Test hypothesis",
        explanation="Testing completeness.",
        supporting_evidence=[],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.5,
    )


def test_h1_completeness_is_one_when_all_telemetry_exists():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_active_connections",
            value=490,
            description="Active connections.",
        ),
        Evidence(
            evidence_id="E2",
            source="Database",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_max_connections",
            value=500,
            description="Maximum connections.",
        ),
        Evidence(
            evidence_id="E3",
            source="CloudWatch Logs",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="application_error",
            value=100,
            description="Connection acquisition errors.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(
        timeline,
        hypotheses=[create_hypothesis("H1")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 1.0
    assert len(assessment.missing_telemetry) == 0


def test_h1_completeness_is_partial_when_telemetry_is_missing():

    evidence = create_evidence()

    evidence.metric = "database_active_connections"

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        hypotheses=[create_hypothesis("H1")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 1 / 3
    assert len(assessment.available_telemetry) == 1
    assert len(assessment.missing_telemetry) == 2


def test_h1_completeness_is_zero_without_required_telemetry():

    evidence = create_evidence()

    evidence.metric = "unrelated_metric"

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        hypotheses=[create_hypothesis("H1")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 0.0
    assert len(assessment.available_telemetry) == 0
    assert len(assessment.missing_telemetry) == 3


def test_unsupported_hypothesis_is_skipped():

    result = EvidenceQualityAnalyzer().analyze(
        EvidenceTimeline(items=[]),
        hypotheses=[create_hypothesis("H99")],
    )

    assert result.hypothesis_completeness == []
    assert result.missing_information == []


def test_timezone_aware_evidence_has_correct_freshness():

    evidence = create_evidence(
        timestamp=datetime(
            2026, 9, 22, 12, 30,
            tzinfo=timezone(timedelta(hours=2)),
        )
    )

    result = EvidenceQualityAnalyzer().analyze(
        create_timeline(evidence),
        datetime(
            2026, 9, 22, 10, 32,
            tzinfo=timezone.utc,
        ),
    )

    assert result.items[0].freshness == "high"

def test_incident_report_symptom_does_not_satisfy_h1_log_requirement():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_active_connections",
            value=490,
            description="Active database connections.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_max_connections",
            value=500,
            description="Maximum database connection capacity.",
        ),
        Evidence(
            evidence_id="E3",
            source="Incident Report",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="application_symptom",
            value="unable to acquire database connection",
            description="Connection failure described in incident report.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(
        timeline,
        hypotheses=[create_hypothesis("H1")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 2 / 3

    assert (
        "Application connection-acquisition errors"
        in assessment.missing_telemetry
    )

def test_h2_completeness_is_one_when_all_telemetry_exists():

    metrics = [
        "database_cpu",
        "database_cpu_history",
        "database_query_latency",
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=Evidence(
                    evidence_id=f"E{i}",
                    source="CloudWatch",
                    timestamp=datetime(2026, 9, 22, 10, 30),
                    metric=metric,
                    value=80,
                    description=f"Observed {metric}.",
                ),
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for i, metric in enumerate(metrics)
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(
        timeline,
        hypotheses=[create_hypothesis("H2")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 1.0
    assert assessment.missing_telemetry == []


def test_h3_completeness_is_one_when_all_telemetry_exists():

    metrics = [
        "deployment",
        "pre_deployment_error_rate",
        "post_deployment_error_rate",
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=Evidence(
                    evidence_id=f"E{i}",
                    source="Deployment System",
                    timestamp=datetime(2026, 9, 22, 10, 30),
                    metric=metric,
                    value="observed",
                    description=f"Observed {metric}.",
                ),
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for i, metric in enumerate(metrics)
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(
        timeline,
        hypotheses=[create_hypothesis("H3")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 1.0
    assert assessment.missing_telemetry == []


def test_incident_report_application_error_does_not_satisfy_h1_log_requirement():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_active_connections",
            value=490,
            description="Active database connections.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_max_connections",
            value=500,
            description="Maximum database connection capacity.",
        ),
        Evidence(
            evidence_id="E3",
            source="Incident Report",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="application_error",
            value="connection acquisition failed",
            description="Error described in incident report.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(
        timeline,
        hypotheses=[create_hypothesis("H1")],
    )

    assessment = result.hypothesis_completeness[0]

    assert assessment.completeness_ratio == 2 / 3
    assert (
        "Application connection-acquisition errors"
        in assessment.missing_telemetry
    )

def test_evidence_sources_are_classified_by_provenance():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=85,
            description="Database CPU observation.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch Logs",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="application_error",
            value=10,
            description="Application errors.",
        ),
        Evidence(
            evidence_id="E3",
            source="Deployment System",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="deployment",
            value={"observed": True},
            description="Deployment event.",
        ),
        Evidence(
            evidence_id="E4",
            source="Incident Report",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="application_symptom",
            value="connection failure",
            description="Reported application symptom.",
        ),
        Evidence(
            evidence_id="E5",
            source="Unknown Provider",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="custom_metric",
            value=1,
            description="Unknown source.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    classifications = {
        item.evidence_id: item.source_type
        for item in result.items
    }

    assert classifications == {
        "E1": "telemetry",
        "E2": "telemetry",
        "E3": "deployment",
        "E4": "narrative",
        "E5": "unknown",
    }

def test_conflicting_numeric_evidence_is_flagged():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=92,
            description="Database CPU is 92%.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=35,
            description="Database CPU is 35%.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    issues = {
        item.evidence_id: item.issues
        for item in result.items
    }

    assert any(
        "Conflicting observations" in issue
        for issue in issues["E1"]
    )

    assert any(
        "Conflicting observations" in issue
        for issue in issues["E2"]
    )

def test_different_values_at_different_times_are_not_conflicts():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=35,
            description="Database CPU is 35%.",
        ),
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 35),
            metric="database_cpu",
            value=92,
            description="Database CPU is 92%.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    for item in result.items:
        assert not any(
            "Conflicting observations" in issue
            for issue in item.issues
        )

def test_conflicting_observations_from_different_sources_are_flagged():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=92,
            description="Database CPU is 92%.",
        ),
        Evidence(
            evidence_id="E2",
            source="Independent Monitoring",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=35,
            description="Database CPU is 35%.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    for item in result.items:
        assert any(
            "Conflicting observations" in issue
            for issue in item.issues
        )


def test_identical_numeric_observations_are_not_conflicts():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=85,
            description="Database CPU is 85%.",
        ),
        Evidence(
            evidence_id="E2",
            source="Independent Monitoring",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=85,
            description="Database CPU is 85%.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    for item in result.items:
        assert not any(
            "Conflicting observations" in issue
            for issue in item.issues
        )

def test_conflict_message_includes_values_and_sources():

    evidence_items = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=92,
            description="Database CPU is 92%.",
        ),
        Evidence(
            evidence_id="E2",
            source="Independent Monitoring",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=35,
            description="Database CPU is 35%.",
        ),
    ]

    timeline = EvidenceTimeline(
        items=[
            EvidenceTimelineItem(
                evidence=item,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
            for item in evidence_items
        ]
    )

    result = EvidenceQualityAnalyzer().analyze(timeline)

    for item in result.items:
        conflict_messages = [
            issue
            for issue in item.issues
            if "Conflicting observations" in issue
        ]

        assert len(conflict_messages) == 1

        message = conflict_messages[0]

        assert "92" in message
        assert "35" in message
        assert "CloudWatch" in message
        assert "Independent Monitoring" in message
        assert "E1" in message
        assert "E2" in message
