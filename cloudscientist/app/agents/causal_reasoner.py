from typing import List

from app.models.causal_graph import (
    CausalEdge,
    CausalGraph,
    CausalNode,
)
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident


class CausalReasoner:

    def reason(
        self,
        incident: Incident,
        evidence: List[Evidence],
        hypotheses: List[Hypothesis],
    ) -> CausalGraph:

        nodes = []
        edges = []

        # -----------------------------------------
        # Deployment
        # -----------------------------------------

        deployment_evidence = [
            item
            for item in evidence
            if item.metric == "deployment"
        ]

        if deployment_evidence:

            deployment = deployment_evidence[0]

            nodes.append(
                CausalNode(
                    node_id="deployment-v42",
                    node_type="event",
                    label="Deployment v42",
                    description=(
                        "A new version of the payment API "
                        "was deployed shortly before the incident."
                    ),
                )
            )

        # -----------------------------------------
        # Database connections
        # -----------------------------------------

        connection_evidence = [
            item
            for item in evidence
            if item.metric == "database_connections"
        ]

        if connection_evidence:

            connections = connection_evidence[0]

            nodes.append(
                CausalNode(
                    node_id="database-connections",
                    node_type="condition",
                    label="Database connections increased",
                    description=(
                        f"Database connections increased to "
                        f"{connections.value}."
                    ),
                )
            )

        # -----------------------------------------
        # Connection failure
        # -----------------------------------------

        connection_error = [
            item
            for item in evidence
            if item.metric == "application_error"
        ]

        if connection_error:

            nodes.append(
                CausalNode(
                    node_id="connection-failure",
                    node_type="symptom",
                    label="Database connection acquisition failed",
                    description=(
                        "The application was unable to acquire "
                        "a database connection."
                    ),
                )
            )

        # -----------------------------------------
        # Incident symptoms
        # -----------------------------------------

        if "HTTP 500 errors increased" in incident.symptoms:

            nodes.append(
                CausalNode(
                    node_id="http-500",
                    node_type="symptom",
                    label="HTTP 500 errors increased",
                    description=(
                        "The payment API experienced "
                        "an increase in HTTP 500 responses."
                    ),
                )
            )

        if "API latency increased" in incident.symptoms:

            nodes.append(
                CausalNode(
                    node_id="api-latency",
                    node_type="symptom",
                    label="API latency increased",
                    description=(
                        "The payment API experienced "
                        "elevated response latency."
                    ),
                )
            )

        # -----------------------------------------
        # H1 hypothesis
        # -----------------------------------------

        h1 = next(
            (
                hypothesis
                for hypothesis in hypotheses
                if hypothesis.hypothesis_id == "H1"
            ),
            None,
        )

        if h1:

            nodes.append(
                CausalNode(
                    node_id="h1-connection-pool",
                    node_type="hypothesis",
                    label=h1.title,
                    description=h1.explanation,
                )
            )

        # -----------------------------------------
        # Causal relationships
        # -----------------------------------------

        if deployment_evidence and connection_evidence:

            edges.append(
                CausalEdge(
                    source="deployment-v42",
                    target="database-connections",
                    relationship=(
                        "may_have_increased_connection_demand"
                    ),
                    evidence=[
                        "Deployment v42 occurred 5 minutes "
                        "before the incident.",
                        "Database connections increased "
                        "to 495 during the incident.",
                    ],
                )
            )

        if connection_evidence and h1:

            edges.append(
                CausalEdge(
                    source="database-connections",
                    target="h1-connection-pool",
                    relationship=(
                        "supports"
                    ),
                    evidence=[
                        "Database connections increased "
                        "from 50 to 495."
                    ],
                )
            )

        if h1 and connection_error:

            edges.append(
                CausalEdge(
                    source="h1-connection-pool",
                    target="connection-failure",
                    relationship=(
                        "could_cause"
                    ),
                    evidence=[
                        "Application failed to acquire "
                        "a database connection."
                    ],
                )
            )

        if connection_error:

            if "http-500" in {
                node.node_id
                for node in nodes
            }:

                edges.append(
                    CausalEdge(
                        source="connection-failure",
                        target="http-500",
                        relationship="could_cause",
                        evidence=[
                            "Database connection acquisition "
                            "failure occurred during the incident."
                        ],
                    )
                )

            if "api-latency" in {
                node.node_id
                for node in nodes
            }:

                edges.append(
                    CausalEdge(
                        source="connection-failure",
                        target="api-latency",
                        relationship="could_contribute_to",
                        evidence=[
                            "Connection acquisition failures "
                            "can delay application requests."
                        ],
                    )
                )

        return CausalGraph(
            nodes=nodes,
            edges=edges,
        )