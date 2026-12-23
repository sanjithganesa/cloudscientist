from pathlib import Path

from app.evaluation.evaluator import (
    CloudScientistEvaluator,
)


def get_dataset_path():
    project_root = Path(__file__).resolve().parent.parent
    return (
        project_root
        / "datasets"
        / "evaluation"
        / "incidents.json"
    )


def test_evaluation_dataset():
    evaluator = CloudScientistEvaluator()
    cases = evaluator.load_cases(str(get_dataset_path()))

    assert len(cases) == 30

    # The expanded dataset should contain all three scenarios.
    assert all(
        "expected_root_cause_category" in case
        for case in cases
    )

    assert {
        case["expected_root_cause_category"]
        for case in cases
    } == {
        "connection_pool_exhaustion",
        "database_cpu_saturation",
        "deployment_failure",
        "insufficient_evidence",
    }


def test_evaluation_returns_results():
    evaluator = CloudScientistEvaluator()
    cases = evaluator.load_cases(str(get_dataset_path()))

    summary = evaluator.evaluate(cases)

    assert summary.total_cases == len(cases)
    assert len(summary.results) == len(cases)

    assert 0.0 <= summary.accuracy <= 1.0
    assert 0.0 <= summary.average_confidence <= 1.0
    assert 0.0 <= summary.correct_average_confidence <= 1.0
    assert 0.0 <= summary.incorrect_average_confidence <= 1.0

    assert set(summary.per_hypothesis_accuracy.keys()) == {
        "H1",
        "H2",
        "H3",
    }



def test_confusion_matrix():
    evaluator = CloudScientistEvaluator()
    cases = evaluator.load_cases(str(get_dataset_path()))

    summary = evaluator.evaluate(cases)
    matrix = summary.confusion_matrix

    labels = {
        "H1",
        "H2",
        "H3",
        "insufficient_evidence",
    }

    # The confusion matrix includes the three root-cause
    # hypotheses plus the explicit abstention state.
    assert set(matrix.keys()) == labels

    for label in labels:
        assert set(matrix[label].keys()) == labels


def test_baseline_accuracy():
    evaluator = CloudScientistEvaluator()
    cases = evaluator.load_cases(str(get_dataset_path()))

    summary = evaluator.evaluate(cases)

    # The evidence-grounded investigator correctly classifies
    # 19 of 30 cases in the current synthetic evaluation dataset.
    assert summary.correct_cases == 19
    assert summary.accuracy == 19 / 30
