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

        nodes: List[CausalNode] = []
        edges: List[CausalEdge] = []

        # --------------------------------------------------
        # Evidence lookup
        # --------------------------------------------------

        evidence_by_metric = {}

        for item in evidence:
            evidence_by_metric.setdefault(
                item.metric,
                []
            ).append(item)

        deployment_evidence = evidence_by_metric.get(
            "deployment",
            []
        )

        connection_evidence = evidence_by_metric.get(
            "database_connections",
            []
        )

        connection_error = evidence_by_metric.get(
            "application_error",
            []
        )

        # --------------------------------------------------
        # Deployment
        # --------------------------------------------------

        if deployment_evidence:

            deployment = deployment_evidence[0]

            version = "unknown"

            if isinstance(deployment.value, dict):
                version = deployment.value.get(
                    "version",
                    "unknown",
                )
            elif deployment.value:
                version = str(deployment.value)

            nodes.append(
                CausalNode(
                    node_id=f"deployment-{version}",
                    node_type="event",
                    label=f"Deployment {version}",
                    description=deployment.description,
                )
            )

        # --------------------------------------------------
        # Database connections
        # --------------------------------------------------

        if connection_evidence:

            connections = connection_evidence[0]

            nodes.append(
                CausalNode(
                    node_id="database-connections",
                    node_type="condition",
                    label="Database connections increased",
                    description=connections.description,
                )
            )

        # --------------------------------------------------
        # Connection failure
        # --------------------------------------------------

        if connection_error:

            error = connection_error[0]

            nodes.append(
                CausalNode(
                    node_id="connection-failure",
                    node_type="symptom",
                    label="Database connection acquisition failed",
                    description=error.description,
                )
            )

        # --------------------------------------------------
        # Incident symptoms
        # --------------------------------------------------

        if "HTTP 500 errors increased" in incident.symptoms:

            nodes.append(
                CausalNode(
                    node_id="http-500",
                    node_type="symptom",
                    label="HTTP 500 errors increased",
                    description=(
                        "The service experienced "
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
                        "The service experienced "
                        "elevated response latency."
                    ),
                )
            )

        # --------------------------------------------------
        # Hypotheses
        #
        # Do NOT hardcode H1.
        # Any LLM-generated hypothesis can appear here.
        # --------------------------------------------------

        hypothesis_nodes = {}

        for hypothesis in hypotheses:

            node_id = f"hypothesis-{hypothesis.hypothesis_id}"

            hypothesis_nodes[
                hypothesis.hypothesis_id
            ] = node_id

            nodes.append(
                CausalNode(
                    node_id=node_id,
                    node_type="hypothesis",
                    label=hypothesis.title,
                    description=hypothesis.explanation,
                )
            )

        # --------------------------------------------------
        # Deployment -> Database connections
        # --------------------------------------------------

        if deployment_evidence and connection_evidence:

            deployment = deployment_evidence[0]
            connections = connection_evidence[0]

            deployment_node = next(
                (
                    node
                    for node in nodes
                    if node.node_id.startswith(
                        "deployment-"
                    )
                ),
                None,
            )

            if deployment_node:

                edges.append(
                    CausalEdge(
                        source=deployment_node.node_id,
                        target="database-connections",
                        relationship=(
                            "may_have_increased_connection_demand"
                        ),
                        evidence=[
                            deployment.evidence_id,
                            connections.evidence_id,
                        ],
                    )
                )

        # --------------------------------------------------
        # Database connections -> hypotheses
        #
        # Only connect evidence that the hypothesis
        # actually references.
        # --------------------------------------------------

        if connection_evidence:

            connections = connection_evidence[0]

            for hypothesis in hypotheses:

                if (
                    connections.evidence_id
                    in hypothesis.supporting_evidence
                ):

                    edges.append(
                        CausalEdge(
                            source="database-connections",
                            target=(
                                hypothesis_nodes[
                                    hypothesis.hypothesis_id
                                ]
                            ),
                            relationship="supports",
                            evidence=[
                                connections.evidence_id
                            ],
                        )
                    )

        # --------------------------------------------------
        # Hypothesis -> Connection failure
        # --------------------------------------------------

        if connection_error:

            error = connection_error[0]

            for hypothesis in hypotheses:

                if (
                    error.evidence_id
                    in hypothesis.supporting_evidence
                ):

                    edges.append(
                        CausalEdge(
                            source=(
                                hypothesis_nodes[
                                    hypothesis.hypothesis_id
                                ]
                            ),
                            target="connection-failure",
                            relationship="could_cause",
                            evidence=[
                                error.evidence_id
                            ],
                        )
                    )

        # --------------------------------------------------
        # Connection failure -> HTTP 500
        # --------------------------------------------------

        if connection_error:

            error = connection_error[0]

            node_ids = {
                node.node_id
                for node in nodes
            }

            if "http-500" in node_ids:

                edges.append(
                    CausalEdge(
                        source="connection-failure",
                        target="http-500",
                        relationship="could_cause",
                        evidence=[
                            error.evidence_id
                        ],
                    )
                )

        # --------------------------------------------------
        # Connection failure -> API latency
        # --------------------------------------------------

        if connection_error:

            error = connection_error[0]

            node_ids = {
                node.node_id
                for node in nodes
            }

            if "api-latency" in node_ids:

                edges.append(
                    CausalEdge(
                        source="connection-failure",
                        target="api-latency",
                        relationship="could_contribute_to",
                        evidence=[
                            error.evidence_id
                        ],
                    )
                )

        return CausalGraph(
            nodes=nodes,
            edges=edges,
        )