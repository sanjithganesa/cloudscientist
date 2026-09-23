from enum import Enum


class IncidentScenario(str, Enum):
    CONNECTION_POOL_EXHAUSTION = "connection_pool_exhaustion"
    DATABASE_CPU_SATURATION = "database_cpu_saturation"
    DEPLOYMENT_FAILURE = "deployment_failure"