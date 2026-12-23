from datetime import datetime

from app.agents.evidence_quality_analyzer import (
    EvidenceQualityAnalyzer,
)

from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.timeline import (
    EvidenceTimeline,
    EvidenceTimelineItem,
)


def create_evidence(metric):
    source = (
        "CloudWatch Logs"
        if metric == "application_error"
        else "CloudWatch"
    )

    return Evidence(
        evidence_id="E1",
        source=source,
        timestamp=datetime(2026, 12, 19, 10, 0),
        metric=metric,
        value=100,
        description=f"Observed {metric}",
        strength="strong",
    )


def create_hypothesis(hypothesis_id):
    return Hypothesis(
        hypothesis_id=hypothesis_id,
        title=f"Hypothesis {hypothesis_id}",
        explanation="Test hypothesis",
        supporting_evidence=[],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.5,
    )


def create_timeline(metrics):

    items = []

    for index, metric in enumerate(metrics, start=1):

        evidence = create_evidence(metric)

        evidence.evidence_id = f"E{index}"

        items.append(
            EvidenceTimelineItem(
                evidence=evidence,
                phase="during_incident",
                minutes_from_incident_start=0,
            )
        )

    return EvidenceTimeline(items=items)


def test_h1_completeness():

    analyzer = EvidenceQualityAnalyzer()

    timeline = create_timeline([
        "database_active_connections",
        "database_max_connections",
        "application_error",
    ])

    result = analyzer.analyze(
        timeline=timeline,
        hypotheses=[create_hypothesis("H1")],
    )

    completeness = result.hypothesis_completeness[0]

    assert completeness.hypothesis_id == "H1"
    assert completeness.completeness_ratio == 1.0
    assert completeness.missing_telemetry == []


def test_h1_reports_missing_telemetry():

    analyzer = EvidenceQualityAnalyzer()

    timeline = create_timeline([
        "database_active_connections",
    ])

    result = analyzer.analyze(
        timeline=timeline,
        hypotheses=[create_hypothesis("H1")],
    )

    completeness = result.hypothesis_completeness[0]

    assert completeness.completeness_ratio == 1 / 3

    assert (
        "Maximum database connection capacity"
        in completeness.missing_telemetry
    )


def test_h2_reports_missing_cpu_history_and_latency():

    analyzer = EvidenceQualityAnalyzer()

    timeline = create_timeline([
        "database_cpu",
    ])

    result = analyzer.analyze(
        timeline=timeline,
        hypotheses=[create_hypothesis("H2")],
    )

    completeness = result.hypothesis_completeness[0]

    assert completeness.completeness_ratio == 1 / 3

    assert "Database CPU history" in (
        completeness.missing_telemetry
    )

    assert "Database query latency" in (
        completeness.missing_telemetry
    )


def test_h3_requires_before_and_after_deployment_rates():

    analyzer = EvidenceQualityAnalyzer()

    timeline = create_timeline([
        "deployment",
    ])

    result = analyzer.analyze(
        timeline=timeline,
        hypotheses=[create_hypothesis("H3")],
    )

    completeness = result.hypothesis_completeness[0]

    assert completeness.completeness_ratio == 1 / 3

    assert (
        "Pre-deployment error rate"
        in completeness.missing_telemetry
    )

    assert (
        "Post-deployment error rate"
        in completeness.missing_telemetry
    )


def test_missing_telemetry_does_not_change_confidence():

    analyzer = EvidenceQualityAnalyzer()

    hypothesis = create_hypothesis("H1")

    original_confidence = hypothesis.confidence

    result = analyzer.analyze(
        timeline=create_timeline([]),
        hypotheses=[hypothesis],
    )

    assert hypothesis.confidence == original_confidence

    assert (
        result.hypothesis_completeness[0].completeness_ratio
        == 0.0
    )


def test_unknown_hypothesis_is_not_assessed():

    analyzer = EvidenceQualityAnalyzer()

    result = analyzer.analyze(
        timeline=create_timeline([]),
        hypotheses=[create_hypothesis("H99")],
    )

    assert result.hypothesis_completeness == []