import re
from typing import Optional


ROOT_CAUSE_CATEGORIES = {
    "connection_pool_exhaustion",
    "database_cpu_saturation",
    "deployment_failure",
}


CONNECTION_POOL_PATTERNS = [
    r"\bconnection pool exhaustion\b",
    r"\bconnection pool exhausted\b",
    r"\bconnection pool exhaust\w*\b",
    r"\bconnection exhaustion\b",
    r"\bdatabase connection exhaustion\b",
    r"\bconnection leak\b",
    r"\bconnection pool leak\b",
    r"\bpool of connections exhausted\b",
    r"\bno available database connections\b",
    r"\ball database connections? (?:are )?in use\b",
    r"\bconnection acquisition timeouts?\b",
    r"\bconnection pool starvation\b",
]

DATABASE_CONTEXT_PATTERNS = [
    r"\bdatabase\b",
    r"\bdb\b",
    r"\bsql\b",
    r"\bquery\b",
    r"\bqueries\b",
    r"\bquery workload\b",
    r"\breporting workload\b",
]

DATABASE_CPU_PATTERNS = [
    r"\bdatabase cpu saturation\b",
    r"\bdb cpu saturation\b",
    r"\bhigh database cpu\b",
    r"\bhigh db cpu\b",
    r"\bdatabase resource saturation\b",
    r"\bdatabase cpu\b",
    r"\bdb cpu\b",
    r"\bcpu saturation\b",
    r"\bcpu utilization\b",
    r"\bcpu usage\b",
    r"\bexcessive cpu\b",
    r"\belevated cpu\b",
    r"\bhigh cpu\b",
    r"\bcpu consumption\b",
    r"\bcpu pressure\b",
    r"\bcompute saturation\b",
]

QUERY_WORKLOAD_PATTERNS = [
    r"\binefficient queries?\b",
    r"\bproblematic queries?\b",
    r"\bexpensive queries?\b",
    r"\bheavy queries?\b",
    r"\bslow queries?\b",
    r"\bquery workload\b",
    r"\breporting workload\b",
    r"\bheavy reporting\b",
    r"\bincreased database workload\b",
    r"\bincreased db workload\b",
    r"\bworkload increase\b",
]

DEPLOYMENT_PATTERNS = [
    r"\bdeployment failure\b",
    r"\bdeployment[- ]induced\b",
    r"\bdeployment caused\b",
    r"\bcaused by deployment\b",
    r"\brecent deployment\b",
    r"\bdeployment impact\b",
    r"\bconfiguration error\b",
    r"\bconfiguration failure\b",
    r"\bmisconfigured deployment\b",
    r"\bapplication failure after deployment\b",
    r"\brelease caused\b",
    r"\brelease[- ]induced\b",
    r"\bdeployment regression\b",
    r"\bfailed rollout\b",
    r"\brollback\b",
    r"\bversion change\b",
    r"\bapplication configuration change\b",
    r"\binvalid runtime configuration\b",
]


def _matches_any(text: str, patterns: list[str]) -> bool:
    """Return whether any regular-expression pattern matches the text."""
    return any(re.search(pattern, text) for pattern in patterns)


def classify_hypothesis(
    title: str,
    explanation: str,
) -> Optional[str]:
    """Map a hypothesis to a controlled evaluation category.

    Specific database-connection and database-CPU signals take precedence
    over deployment mentions. Deployment language alone is not sufficient:
    the explanation must contain a recognized deployment-related signal.
    """

    text = f"{title or ''} {explanation or ''}".lower()

    # A specific connection-pool failure is the strongest signal.
    if _matches_any(text, CONNECTION_POOL_PATTERNS):
        return "connection_pool_exhaustion"

    # Recognize explicit database CPU signals, including paraphrases.
    if _matches_any(text, DATABASE_CPU_PATTERNS):
        return "database_cpu_saturation"

    # A query/workload explanation needs both workload language and
    # a database context plus a CPU-related signal.
    has_database_context = _matches_any(text, DATABASE_CONTEXT_PATTERNS)
    has_query_workload = _matches_any(text, QUERY_WORKLOAD_PATTERNS)
    has_cpu_signal = _matches_any(
        text,
        [
            r"\bcpu\b",
            r"\bcompute saturation\b",
            r"\bprocessor utilization\b",
        ],
    )

    if has_database_context and has_query_workload and has_cpu_signal:
        return "database_cpu_saturation"

    # Deployment classification comes after the more specific signals.
    if _matches_any(text, DEPLOYMENT_PATTERNS):
        return "deployment_failure"

    return None
