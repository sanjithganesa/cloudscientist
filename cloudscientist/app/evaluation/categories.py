from typing import Optional


ROOT_CAUSE_CATEGORIES = {
    "connection_pool_exhaustion",
    "database_cpu_saturation",
    "deployment_failure",
}


def classify_hypothesis(
    title: str,
    explanation: str,
) -> Optional[str]:
    """
    Map a generated hypothesis to a controlled evaluation category.

    This function is used only for evaluation.
    It is NOT provided to the LLM.
    """

    text = f"{title} {explanation}".lower()

    if any(
        phrase in text
        for phrase in [
            "connection pool exhaustion",
            "connection pool exhausted",
            "connection exhaustion",
            "database connection exhaustion",
            "connection leak",
        ]
    ):
        return "connection_pool_exhaustion"

    if any(
        phrase in text
        for phrase in [
            "database cpu saturation",
            "db cpu saturation",
            "high database cpu",
            "database resource saturation",
            "database cpu",
        ]
    ):
        return "database_cpu_saturation"

    if any(
        phrase in text
        for phrase in [
            "deployment failure",
            "deployment-induced",
            "deployment induced",
            "configuration error",
            "configuration failure",
            "deployment impact",
        ]
    ):
        return "deployment_failure"

    return None
