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
    """Map a hypothesis to a controlled evaluation category."""

    text = f"{title} {explanation}".lower()

    if any(
        phrase in text
        for phrase in [
            "connection pool exhaustion",
            "connection pool exhausted",
            "connection pool exhaust",
            "connection exhaustion",
            "database connection exhaustion",
            "connection leak",
            "connection pool leak",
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
            "deployment caused",
            "caused by deployment",
            "recent deployment",
            "deployment impact",
            "configuration error",
            "configuration failure",
            "application failure after deployment",
            "release caused",
            "release-induced",
        ]
    ):
        return "deployment_failure"

    return None