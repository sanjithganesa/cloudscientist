
from fastapi.testclient import TestClient

from app.api.main import app


client = TestClient(app)


def test_investigate_endpoint():

    payload = {
        "incident_id": "INC-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": [
            "API latency increased",
            "HTTP 500 errors increased",
            "database connections increased",
        ],
        "affected_services": [
            "payment-api",
            "orders-api",
            "postgres-db",
        ],
        "description": (
            "Payment API experiencing elevated latency and errors."
        ),
        "evidence_profile": {
            "database_connections": 495,
            "database_cpu": 42,
            "application_error": (
                "Unable to acquire database connection"
            ),
            "deployment": {
                "version": "v42",
                "service": "payment-api",
            },
        },
    }

    response = client.post(
        "/api/v1/investigate",
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()

    # --------------------------------------------------
    # Incident
    # --------------------------------------------------

    assert data["incident"]["incident_id"] == "INC-001"
    assert data["incident"]["service"] == "payment-api"
    assert data["incident"]["severity"] == "HIGH"

    # Raw profile and ground truth must not be exposed.
    assert data["incident"]["scenario"] is None
    assert data["incident"]["evidence_profile"] is None

    # --------------------------------------------------
    # Evidence
    # --------------------------------------------------

    assert len(data["evidence"]) == 4

    # E1 - Database connections

    assert data["evidence"][0]["source"] == "CloudWatch"
    assert data["evidence"][0]["metric"] == "database_connections"
    assert data["evidence"][0]["value"] == 495
    assert data["evidence"][0]["evidence_id"] == "E1"
    assert data["evidence"][0]["strength"] == "strong"

    # E2 - Database CPU

    assert data["evidence"][1]["source"] == "CloudWatch"
    assert data["evidence"][1]["metric"] == "database_cpu"
    assert data["evidence"][1]["value"] == 42
    assert data["evidence"][1]["evidence_id"] == "E2"
    assert data["evidence"][1]["strength"] == "strong"

    # E3 - Application error

    assert data["evidence"][2]["source"] == "CloudWatch Logs"
    assert data["evidence"][2]["metric"] == "application_error"
    assert data["evidence"][2]["evidence_id"] == "E3"
    assert data["evidence"][2]["strength"] == "strong"

    # E4 - Deployment

    assert data["evidence"][3]["source"] == "Deployment System"
    assert data["evidence"][3]["metric"] == "deployment"
    assert data["evidence"][3]["evidence_id"] == "E4"
    assert data["evidence"][3]["strength"] == "weak"

    assert data["evidence"][3]["value"]["version"] == "v42"
    assert data["evidence"][3]["value"]["service"] == "payment-api"

    # --------------------------------------------------
    # Hypotheses
    # --------------------------------------------------

    assert len(data["hypotheses"]) == 3

    # H1 - Connection pool exhaustion

    h1 = data["hypotheses"][0]

    assert h1["hypothesis_id"] == "H1"
    assert h1["title"] == "Database connection pool exhaustion"

    # E1 raw connection count is inconclusive without a configured maximum.
    # E3 explicit connection-acquisition failure supports H1.
    # Missing pool active/max connections = -0.05.
    # Final confidence = 0.35 - 0.05 = 0.30.

    assert h1["confidence"] == 0.30

    assert h1["supporting_evidence"] == ["E3"]
    assert h1["contradicting_evidence"] == []

    assert h1["missing_evidence"] == [
        "Connection pool active and maximum connections",
    ]

    # H2 - Database CPU saturation

    h2 = data["hypotheses"][1]

    assert h2["hypothesis_id"] == "H2"
    assert h2["title"] == "Database CPU saturation"

    # A single 42% CPU snapshot is inconclusive.
    # It does not establish sustained low CPU during the incident.
    # Two missing evidence items produce a -0.10 penalty.
    # Final confidence is clamped to 0.0.

    assert h2["confidence"] == 0.0
    assert h2["supporting_evidence"] == []
    assert h2["contradicting_evidence"] == []

    assert h2["missing_evidence"] == [
        "Database query latency",
        "Database CPU utilization over the incident window",
    ]

    # H3 - Deployment-related failure

    h3 = data["hypotheses"][2]

    assert h3["hypothesis_id"] == "H3"

    assert (
        h3["title"]
        == "Recent deployment caused application failure"
    )

    # Deployment evidence alone does not establish causation.

    assert h3["confidence"] == 0.0
    assert h3["supporting_evidence"] == []
    assert h3["contradicting_evidence"] == []

    # --------------------------------------------------
    # Challenges
    # --------------------------------------------------

    assert len(data["challenges"]) == 3

    challenge_ids = {
        challenge["hypothesis_id"]
        for challenge in data["challenges"]
    }

    assert challenge_ids == {
        "H1",
        "H2",
        "H3",
    }

    for challenge in data["challenges"]:

        assert challenge["challenge"] != ""

        assert len(
            challenge["weaknesses"]
        ) > 0

        assert len(
            challenge["alternative_explanations"]
        ) > 0

        assert isinstance(
            challenge["required_evidence"],
            list,
        )

    # --------------------------------------------------
    # Causal Graph
    # --------------------------------------------------

    assert "causal_graph" in data

    causal_graph = data["causal_graph"]

    # Nodes

    assert len(causal_graph["nodes"]) >= 6

    node_ids = {
        node["node_id"]
        for node in causal_graph["nodes"]
    }

    assert "deployment-v42" in node_ids
    assert "database-connections" in node_ids
    assert "connection-failure" in node_ids
    assert "http-500" in node_ids
    assert "api-latency" in node_ids
    assert "hypothesis-H1" in node_ids

    # Edges

    assert len(causal_graph["edges"]) >= 4

    edge_pairs = {
        (
            edge["source"],
            edge["target"],
        )
        for edge in causal_graph["edges"]
    }

    assert (
        "deployment-v42",
        "database-connections",
    ) in edge_pairs

    assert (
        "connection-failure",
        "hypothesis-H1",
    ) in edge_pairs

    assert (
        "hypothesis-H1",
        "connection-failure",
    ) in edge_pairs

    assert (
        "connection-failure",
        "http-500",
    ) in edge_pairs

    # --------------------------------------------------
    # Causal evidence IDs
    # --------------------------------------------------

    deployment_edge = next(
        edge
        for edge in causal_graph["edges"]
        if (
            edge["source"] == "deployment-v42"
            and edge["target"] == "database-connections"
        )
    )

    assert deployment_edge["evidence"] == [
        "E4",
        "E1",
    ]

    connection_edge = next(
        edge
        for edge in causal_graph["edges"]
        if (
            edge["source"] == "connection-failure"
            and edge["target"] == "hypothesis-H1"
        )
    )

    assert connection_edge["evidence"] == [
        "E3",
    ]

    failure_edge = next(
        edge
        for edge in causal_graph["edges"]
        if (
            edge["source"] == "hypothesis-H1"
            and edge["target"] == "connection-failure"
        )
    )

    assert failure_edge["evidence"] == [
        "E3",
    ]

    # --------------------------------------------------
    # Evidence-reference integrity
    # --------------------------------------------------

    valid_evidence_ids = {
        item["evidence_id"]
        for item in data["evidence"]
    }

    # Every hypothesis evidence reference must exist.

    for hypothesis in data["hypotheses"]:

        for evidence_id in hypothesis["supporting_evidence"]:
            assert evidence_id in valid_evidence_ids

        for evidence_id in hypothesis["contradicting_evidence"]:
            assert evidence_id in valid_evidence_ids

    # Every causal edge evidence reference must exist.

    for edge in causal_graph["edges"]:

        for evidence_id in edge["evidence"]:
            assert evidence_id in valid_evidence_ids

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    assert data["summary"] != ""

    assert (
        "Database connection pool exhaustion"
        in data["summary"]
    )

    # --------------------------------------------------
    # Recommended next steps
    # --------------------------------------------------

    assert len(data["recommended_next_steps"]) > 0


def test_investigator_receives_sanitized_incident(monkeypatch):

    from app.api import routes
    from app.models.incident import IncidentScenario

    captured = {}

    original_investigate = routes.investigator.investigate

    def inspect_incident(incident, evidence):

        captured["scenario"] = incident.scenario
        captured["evidence_profile"] = incident.evidence_profile

        return original_investigate(
            incident=incident,
            evidence=evidence,
        )

    monkeypatch.setattr(
        routes.investigator,
        "investigate",
        inspect_incident,
    )

    payload = {
        "incident_id": "INC-SANITIZE-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": [
            "API latency increased",
        ],
        "affected_services": [
            "payment-api",
        ],
        "description": "Payment API experiencing elevated latency.",
        "scenario": IncidentScenario.CONNECTION_POOL_EXHAUSTION.value,
        "evidence_profile": {
            "database_connections": 495,
        },
    }

    response = client.post(
        "/api/v1/investigate",
        json=payload,
    )

    assert response.status_code == 200

    assert captured["scenario"] is None
    assert captured["evidence_profile"] is None

    assert response.json()["incident"]["scenario"] is None
    assert response.json()["incident"]["evidence_profile"] is None


def test_llm_investigator_receives_sanitized_incident(monkeypatch):

    from app.api import routes
    from app.models.incident import IncidentScenario

    captured = {}

    def fake_investigate_with_llm(incident, evidence):

        captured["scenario"] = incident.scenario
        captured["evidence_profile"] = incident.evidence_profile

        # Return a valid InvestigationResult without calling Bedrock.
        return routes.investigator.investigate(
            incident=incident,
            evidence=evidence,
        )

    monkeypatch.setattr(
        routes.llm_investigator_agent,
        "investigate_with_llm",
        fake_investigate_with_llm,
    )

    payload = {
        "incident_id": "INC-LLM-SANITIZE-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": [
            "API latency increased",
        ],
        "affected_services": [
            "payment-api",
        ],
        "description": "Payment API experiencing elevated latency.",
        "scenario": IncidentScenario.CONNECTION_POOL_EXHAUSTION.value,
        "evidence_profile": {
            "database_connections": 495,
            "database_cpu": 42,
            "application_error": (
                "Unable to acquire database connection"
            ),
            "deployment": {
                "version": "v42",
                "service": "payment-api",
            },
        },
    }

    response = client.post(
        "/api/v1/investigate/llm",
        json=payload,
    )

    assert response.status_code == 200

    assert captured["scenario"] is None
    assert captured["evidence_profile"] is None

    assert response.json()["incident"]["scenario"] is None
    assert response.json()["incident"]["evidence_profile"] is None

def _failure_test_payload():
    return {
        "incident_id": "INC-FAIL-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": ["API latency increased"],
        "affected_services": ["payment-api"],
        "description": "Testing API failure handling.",
        "evidence_profile": {},
    }


def test_deterministic_failure_returns_safe_500(monkeypatch):
    from app.api import routes

    def failing_investigation(incident, evidence):
        raise RuntimeError("Sensitive internal database details")

    monkeypatch.setattr(
        routes.investigator,
        "investigate",
        failing_investigation,
    )

    response = client.post(
        "/api/v1/investigate",
        json=_failure_test_payload(),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Investigation failed due to an internal server error."
    )
    assert "Sensitive internal database details" not in response.text


def test_bedrock_client_error_returns_503(monkeypatch):
    from botocore.exceptions import ClientError
    from app.api import routes

    def failing_llm_investigation(incident, evidence):
        raise ClientError(
            {
                "Error": {
                    "Code": "ThrottlingException",
                    "Message": "Sensitive AWS service details",
                }
            },
            "Converse",
        )

    monkeypatch.setattr(
        routes.llm_investigator_agent,
        "investigate_with_llm",
        failing_llm_investigation,
    )

    response = client.post(
        "/api/v1/investigate/llm",
        json=_failure_test_payload(),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The LLM investigation service is currently unavailable."
    )
    assert "Sensitive AWS service details" not in response.text


def test_bedrock_connection_error_returns_503(monkeypatch):
    from botocore.exceptions import BotoCoreError
    from app.api import routes

    def failing_llm_investigation(incident, evidence):
        raise BotoCoreError(
            error_msg="Sensitive connection information"
        )

    monkeypatch.setattr(
        routes.llm_investigator_agent,
        "investigate_with_llm",
        failing_llm_investigation,
    )

    response = client.post(
        "/api/v1/investigate/llm",
        json=_failure_test_payload(),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The LLM investigation service is currently unavailable."
    )
    assert "Sensitive connection information" not in response.text


def test_unexpected_llm_failure_returns_safe_500(monkeypatch):
    from app.api import routes

    def failing_llm_investigation(incident, evidence):
        raise RuntimeError("Sensitive internal implementation details")

    monkeypatch.setattr(
        routes.llm_investigator_agent,
        "investigate_with_llm",
        failing_llm_investigation,
    )

    response = client.post(
        "/api/v1/investigate/llm",
        json=_failure_test_payload(),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "LLM investigation failed due to an internal server error."
    )
    assert "Sensitive internal implementation details" not in response.text

def test_llm_api_runs_real_investigation_pipeline(monkeypatch):
    import json

    from app.api import routes

    class FakeLLM:
        def __init__(self):
            self.calls = []

        def generate(self, prompt, max_tokens=1000, output_schema=None):
            self.calls.append({
                "prompt": prompt,
                "max_tokens": max_tokens,
            })

            response = {
                "hypotheses": [
                    {
                        "hypothesis_id": "H1",
                        "title": "Database connection pool exhaustion",
                        "root_cause_category": "connection_pool_exhaustion",
                        "explanation": (
                            "The application reported a database "
                            "connection acquisition failure."
                        ),
                        "supporting_evidence": ["E1"],
                        "contradicting_evidence": [],
                        "missing_evidence": [
                            "Configured database connection pool limit"
                        ],
                    },
                    {
                        "hypothesis_id": "H2",
                        "title": "Database CPU saturation",
                        "root_cause_category": "database_cpu_saturation",
                        "explanation": (
                            "Database CPU saturation remains "
                            "a competing hypothesis."
                        ),
                        "supporting_evidence": [],
                        "contradicting_evidence": [],
                        "missing_evidence": [
                            "Database CPU utilization over the incident window"
                        ],
                    },
                    {
                        "hypothesis_id": "H3",
                        "title": "Deployment-related application failure",
                        "root_cause_category": "deployment_failure",
                        "explanation": (
                            "A deployment-related regression remains "
                            "a competing hypothesis."
                        ),
                        "supporting_evidence": [],
                        "contradicting_evidence": [],
                        "missing_evidence": [
                            "Deployment changes linked to application errors"
                        ],
                    },
                ]
            }

            return {
                "text": json.dumps(response),
                "input_tokens": 100,
                "output_tokens": 200,
                "total_tokens": 300,
                "latency_ms": 50,
            }

    fake_llm = FakeLLM()

    # Replace only the underlying LLM client.
    # Keep the actual LLMInvestigator and InvestigatorAgent.
    monkeypatch.setattr(
        routes.llm_investigator,
        "llm",
        fake_llm,
    )

    # Keep the test independent of external knowledge services.
    monkeypatch.setattr(
        routes.llm_investigator_agent.knowledge_service,
        "retrieve",
        lambda query, top_k: [],
    )

    payload = {
        "incident_id": "INC-LLM-INTEGRATION-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-09-22T10:30:00",
        "symptoms": [
            "API latency increased",
            "Database connection failures",
        ],
        "affected_services": [
            "payment-api",
            "postgres-db",
        ],
        "description": (
            "Payment API experiencing database connection failures."
        ),
        "scenario": "connection_pool_exhaustion",
        "evidence_profile": {
            "application_error": (
                "Unable to acquire database connection"
            ),
        },
    }

    response = client.post(
        "/api/v1/investigate/llm",
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()

    # The fake LLM must have been called exactly once.
    assert len(fake_llm.calls) == 1
    assert fake_llm.calls[0]["max_tokens"] == 1200

    # Verify the incident was sanitized.
    assert data["incident"]["scenario"] is None
    assert data["incident"]["evidence_profile"] is None

    # Verify evidence was collected and assigned an ID.
    evidence_ids = {
        item["evidence_id"]
        for item in data["evidence"]
    }

    assert "E1" in evidence_ids

    # Verify all three LLM hypotheses passed validation.
    hypotheses = {
        item["hypothesis_id"]: item
        for item in data["hypotheses"]
    }

    assert set(hypotheses) == {"H1", "H2", "H3"}

    assert hypotheses["H1"]["supporting_evidence"] == ["E1"]

    # Verify downstream investigation components ran.
    assert len(data["challenges"]) == 3
    assert "causal_graph" in data
    assert "root_cause" in data
    assert "evidence_quality" in data
    assert data["summary"]

    # Verify evidence references remain valid.
    for hypothesis in data["hypotheses"]:
        for evidence_id in hypothesis["supporting_evidence"]:
            assert evidence_id in evidence_ids

        for evidence_id in hypothesis["contradicting_evidence"]:
            assert evidence_id in evidence_ids
def _customer_payload():
    return {
        "incident_id": "CUSTOMER-001",
        "service": "payment-api",
        "severity": "HIGH",
        "started_at": "2026-12-25T10:30:00Z",
        "symptoms": ["API latency increased"],
        "affected_services": ["payment-api", "postgres-db"],
        "description": "Payment API experiencing elevated latency.",
        "evidence": [
            {
                "evidence_id": "CUSTOMER-E1",
                "source": "CloudWatch",
                "timestamp": "2026-12-25T10:31:00Z",
                "metric": "database_cpu",
                "value": 96,
                "description": "Database CPU utilization reached 96%.",
                "strength": "strong",
            }
        ],
    }


def test_customer_deterministic_investigation_uses_supplied_evidence(
    monkeypatch,
):
    from app.api import routes

    captured = {}

    original_investigate = routes.investigator.investigate

    def inspect_customer_input(incident, evidence):
        captured["incident"] = incident
        captured["evidence"] = evidence

        return original_investigate(incident, evidence)

    monkeypatch.setattr(
        routes.investigator,
        "investigate",
        inspect_customer_input,
    )

    response = client.post(
        "/api/v1/customer/investigate",
        json=_customer_payload(),
    )

    assert response.status_code == 200

    assert captured["incident"].scenario is None
    assert captured["incident"].evidence_profile is None

    assert len(captured["evidence"]) == 1
    assert captured["evidence"][0].evidence_id == "CUSTOMER-E1"

    response_data = response.json()

    assert response_data["incident"]["scenario"] is None
    assert response_data["incident"]["evidence_profile"] is None
    assert len(response_data["evidence"]) == 1
    assert response_data["evidence"][0]["evidence_id"] == "CUSTOMER-E1"


def test_customer_llm_returns_503_when_bedrock_is_not_configured(
    monkeypatch,
):
    from app.api import routes

    monkeypatch.setattr(
        routes,
        "llm_investigator_agent",
        None,
    )

    response = client.post(
        "/api/v1/customer/investigate/llm",
        json=_customer_payload(),
    )

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]
