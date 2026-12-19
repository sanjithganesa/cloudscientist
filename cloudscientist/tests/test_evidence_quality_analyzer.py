from datetime import datetime, timezone

from app.agents.evidence_quality_analyzer import (
    EvidenceQualityAnalyzer,
)

from app.models.evidence import Evidence

from app.models.timeline import (
    EvidenceTimeline,
    EvidenceTimelineItem,
)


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