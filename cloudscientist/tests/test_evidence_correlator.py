from datetime import datetime, timezone, timedelta

from app.agents.evidence_correlator import EvidenceCorrelator
from app.models.evidence import Evidence
from app.models.incident import Incident


def test_evidence_is_sorted_by_timestamp():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026,
            9,
            22,
            10,
            30,
        ),
        symptoms=[
            "API latency increased",
        ],
        affected_services=[
            "payment-api",
        ],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E2",
            source="CloudWatch",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                32,
            ),
            metric="database_cpu",
            value=42,
            description="Database CPU.",
        ),
        Evidence(
            evidence_id="E4",
            source="Deployment System",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                25,
            ),
            metric="deployment",
            value={
                "version": "v42",
            },
            description="Deployment v42.",
        ),
    ]

    correlator = EvidenceCorrelator()

    timeline = correlator.correlate(
        incident,
        evidence,
    )

    assert len(timeline.items) == 2

    assert timeline.items[0].evidence.evidence_id == "E4"
    assert timeline.items[0].evidence.metric == "deployment"

    assert timeline.items[1].evidence.evidence_id == "E2"
    assert timeline.items[1].evidence.metric == "database_cpu"


def test_evidence_phase_before_incident():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026,
            9,
            22,
            10,
            30,
        ),
        symptoms=[
            "API latency increased",
        ],
        affected_services=[
            "payment-api",
        ],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E4",
            source="Deployment System",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                25,
            ),
            metric="deployment",
            value={
                "version": "v42",
            },
            description="Deployment v42.",
        ),
    ]

    correlator = EvidenceCorrelator()

    timeline = correlator.correlate(
        incident,
        evidence,
    )

    item = timeline.items[0]

    assert item.phase == "before_incident"

    assert item.minutes_from_incident_start == -5


def test_evidence_phase_during_incident():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026,
            9,
            22,
            10,
            30,
        ),
        symptoms=[
            "API latency increased",
        ],
        affected_services=[
            "payment-api",
        ],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(
                2026,
                9,
                22,
                10,
                32,
            ),
            metric="database_connections",
            value=495,
            description="Connections increased.",
        ),
    ]

    correlator = EvidenceCorrelator()

    timeline = correlator.correlate(
        incident,
        evidence,
    )

    item = timeline.items[0]

    assert item.phase == "during_incident"

    assert item.minutes_from_incident_start == 2

def test_evidence_phase_after_incident():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        ended_at=datetime(2026, 9, 22, 10, 45),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 46),
            metric="database_cpu",
            value=90,
            description="Database CPU remains high.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(incident, evidence)

    assert timeline.items[0].phase == "after_incident"
    assert timeline.items[0].minutes_from_incident_start == 16


def test_evidence_exactly_at_incident_start():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 30),
            metric="database_cpu",
            value=80,
            description="CPU measurement at incident start.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(incident, evidence)

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 0


def test_evidence_exactly_at_incident_end():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        ended_at=datetime(2026, 9, 22, 10, 45),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 45),
            metric="database_cpu",
            value=60,
            description="CPU measurement at incident end.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(incident, evidence)

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 15


def test_open_incident_has_no_after_incident_evidence():

    incident = Incident(
        incident_id="INC-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        ended_at=None,
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Test incident.",
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 50),
            metric="database_cpu",
            value=60,
            description="CPU measurement during ongoing incident.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(incident, evidence)

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 20

def test_naive_evidence_timestamp_with_aware_incident():

    incident = Incident(
        incident_id="INC-TZ-001",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026, 9, 22, 10, 30,
            tzinfo=timezone.utc,
        ),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Timezone test.",
    )

    evidence = [
        Evidence(
            evidence_id="E-TZ-1",
            source="CloudWatch",
            timestamp=datetime(2026, 9, 22, 10, 32),
            metric="database_cpu",
            value=90,
            description="Naive timestamp.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(
        incident,
        evidence,
    )

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 2


def test_aware_evidence_timestamp_with_naive_incident():

    incident = Incident(
        incident_id="INC-TZ-002",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 10, 30),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Timezone test.",
    )

    evidence = [
        Evidence(
            evidence_id="E-TZ-2",
            source="CloudWatch",
            timestamp=datetime(
                2026, 9, 22, 12, 32,
                tzinfo=timezone(timedelta(hours=2)),
            ),
            metric="database_cpu",
            value=90,
            description="UTC+2 timestamp.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(
        incident,
        evidence,
    )

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 2


def test_different_timezones_representing_same_instant():

    incident = Incident(
        incident_id="INC-TZ-003",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(
            2026, 9, 22, 10, 30,
            tzinfo=timezone.utc,
        ),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Timezone test.",
    )

    evidence = [
        Evidence(
            evidence_id="E-TZ-3",
            source="CloudWatch",
            timestamp=datetime(
                2026, 9, 22, 12, 30,
                tzinfo=timezone(timedelta(hours=2)),
            ),
            metric="database_cpu",
            value=90,
            description="Same instant in UTC+2.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(
        incident,
        evidence,
    )

    assert timeline.items[0].phase == "during_incident"
    assert timeline.items[0].minutes_from_incident_start == 0


def test_evidence_is_sorted_across_different_timezones():

    incident = Incident(
        incident_id="INC-TZ-004",
        service="payment-api",
        severity="HIGH",
        started_at=datetime(2026, 9, 22, 8, 0),
        symptoms=["API latency increased"],
        affected_services=["payment-api"],
        description="Timezone sorting test.",
    )

    evidence = [
        Evidence(
            evidence_id="E-TZ-3",
            source="CloudWatch",
            timestamp=datetime(
                2026, 9, 22, 11, 0,
                tzinfo=timezone(timedelta(hours=2)),
            ),
            metric="database_cpu",
            value=90,
            description="09:00 UTC.",
        ),
        Evidence(
            evidence_id="E-TZ-2",
            source="CloudWatch",
            timestamp=datetime(
                2026, 9, 22, 8, 40,
                tzinfo=timezone.utc,
            ),
            metric="database_connections",
            value=100,
            description="08:40 UTC.",
        ),
        Evidence(
            evidence_id="E-TZ-1",
            source="CloudWatch",
            timestamp=datetime(
                2026, 9, 22, 10, 35,
                tzinfo=timezone(timedelta(hours=2)),
            ),
            metric="deployment",
            value="v42",
            description="08:35 UTC.",
        ),
    ]

    timeline = EvidenceCorrelator().correlate(
        incident,
        evidence,
    )

    assert [
        item.evidence.evidence_id
        for item in timeline.items
    ] == [
        "E-TZ-1",
        "E-TZ-2",
        "E-TZ-3",
    ]