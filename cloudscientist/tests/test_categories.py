from app.evaluation.categories import classify_hypothesis


def test_misconfigured_deployment_is_classified():
    title = "Misconfigured Deployment"
    explanation = (
        "The deployment of version v42 introduced a misconfiguration "
        "that caused the application to fail loading its configuration."
    )

    assert classify_hypothesis(title, explanation) == "deployment_failure"


def test_configuration_error_introduced_by_deployment_is_classified():
    title = "Configuration Error Introduced by Deployment"
    explanation = (
        "The incident was caused by a misconfiguration introduced "
        "in the deployment."
    )

    assert classify_hypothesis(title, explanation) == "deployment_failure"


def test_database_connection_leak_is_classified_as_pool_exhaustion():
    title = "Database Connection Leak"
    explanation = (
        "A connection leak caused database connection acquisition failures."
    )

    assert (
        classify_hypothesis(title, explanation)
        == "connection_pool_exhaustion"
    )
def test_invalid_runtime_configuration_is_deployment_failure():
    assert (
        classify_hypothesis(
            "Deployment introduced invalid runtime configuration",
            "The deployment introduced an invalid runtime configuration.",
        )
        == "deployment_failure"
    )
