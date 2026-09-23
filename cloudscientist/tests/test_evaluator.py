from pathlib import Path

from app.evaluation.evaluator import (
    CloudScientistEvaluator,
)


def get_dataset_path():

    project_root = (
        Path(__file__).resolve().parent.parent
    )

    return (
        project_root
        / "datasets"
        / "evaluation"
        / "incidents.json"
    )


def test_evaluation_dataset():

    evaluator = CloudScientistEvaluator()

    cases = evaluator.load_cases(
        str(get_dataset_path())
    )

    assert len(cases) == 3

    assert cases[0]["expected_root_cause"] == "H1"
    assert cases[1]["expected_root_cause"] == "H2"
    assert cases[2]["expected_root_cause"] == "H3"


def test_evaluation_returns_results():

    evaluator = CloudScientistEvaluator()

    cases = evaluator.load_cases(
        str(get_dataset_path())
    )

    summary = evaluator.evaluate(cases)

    assert summary.total_cases == 3

    assert len(summary.results) == 3

    assert 0.0 <= summary.accuracy <= 1.0

    assert (
        0.0
        <= summary.average_confidence
        <= 1.0
    )

    assert (
        0.0
        <= summary.correct_average_confidence
        <= 1.0
    )

    assert (
        0.0
        <= summary.incorrect_average_confidence
        <= 1.0
    )

    assert set(
        summary.per_hypothesis_accuracy.keys()
    ) == {
        "H1",
        "H2",
        "H3",
    }


def test_confusion_matrix():

    evaluator = CloudScientistEvaluator()

    cases = evaluator.load_cases(
        str(get_dataset_path())
    )

    summary = evaluator.evaluate(cases)

    matrix = summary.confusion_matrix

    assert set(matrix.keys()) == {
        "H1",
        "H2",
        "H3",
    }

    for expected in ["H1", "H2", "H3"]:

        assert set(
            matrix[expected].keys()
        ) == {
            "H1",
            "H2",
            "H3",
        }


def test_baseline_accuracy():

    evaluator = CloudScientistEvaluator()

    cases = evaluator.load_cases(
        str(get_dataset_path())
    )

    summary = evaluator.evaluate(cases)

    # Our controlled baseline should solve
    # all three known scenarios.

    assert summary.accuracy == 1.0