from pathlib import Path

from app.evaluation.evaluator import (
    CloudScientistEvaluator,
)


def main():

    project_root = Path(__file__).resolve().parent.parent

    dataset_path = (
        project_root
        / "datasets"
        / "evaluation"
        / "incidents.json"
    )

    evaluator = CloudScientistEvaluator()

    cases = evaluator.load_cases(
        str(dataset_path)
    )

    summary = evaluator.evaluate(cases)

    print()
    print("=" * 60)
    print("CloudScientist Evaluation")
    print("=" * 60)

    print(
        f"Total cases:          {summary.total_cases}"
    )

    print(
        f"Correct cases:        {summary.correct_cases}"
    )

    print(
        f"Accuracy:             {summary.accuracy:.2%}"
    )

    print(
        f"Average confidence:   "
        f"{summary.average_confidence:.2%}"
    )

    print(
        f"Correct confidence:   "
        f"{summary.correct_average_confidence:.2%}"
    )

    print(
        f"Incorrect confidence: "
        f"{summary.incorrect_average_confidence:.2%}"
    )

    print()
    print("-" * 60)
    print("Per-Hypothesis Accuracy")
    print("-" * 60)

    for hypothesis, accuracy in (
        summary.per_hypothesis_accuracy.items()
    ):
        print(
            f"{hypothesis}: {accuracy:.2%}"
        )

    print()
    print("-" * 60)
    print("Confusion Matrix")
    print("-" * 60)

    labels = ["H1", "H2", "H3"]

    print(
        f"{'Expected':<12}"
        f"{'H1':<8}"
        f"{'H2':<8}"
        f"{'H3':<8}"
    )

    for expected in labels:

        row = summary.confusion_matrix[expected]

        print(
            f"{expected:<12}"
            f"{row.get('H1', 0):<8}"
            f"{row.get('H2', 0):<8}"
            f"{row.get('H3', 0):<8}"
        )

    print()
    print("-" * 60)
    print("Individual Results")
    print("-" * 60)

    for result in summary.results:

        status = (
            "PASS"
            if result.correct
            else "FAIL"
        )

        print(
            f"{status} | "
            f"{result.incident_id} | "
            f"expected={result.expected_root_cause} | "
            f"predicted={result.predicted_root_cause} | "
            f"confidence={result.confidence:.2f}"
        )

    print("=" * 60)
    print()


if __name__ == "__main__":
    main()