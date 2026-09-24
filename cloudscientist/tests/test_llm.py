import json

from app.core.mock_llm import MockLLM


def test_mock_llm_returns_valid_json():

    llm = MockLLM()

    response = llm.generate(
        "Analyze this cloud incident."
    )

    data = json.loads(response["text"])

    assert "hypotheses" in data
    assert isinstance(data["hypotheses"], list)
    assert len(data["hypotheses"]) == 3


def test_mock_llm_returns_usage_metadata():

    llm = MockLLM()

    response = llm.generate(
        "Analyze this cloud incident."
    )

    assert response["input_tokens"] == 0
    assert response["output_tokens"] == 0
    assert response["total_tokens"] == 0
    assert response["latency_ms"] == 0