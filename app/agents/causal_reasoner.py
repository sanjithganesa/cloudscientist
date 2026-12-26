from typing import List

from app.models.causal_graph import CausalEdge, CausalGraph, CausalNode
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis
from app.models.incident import Incident


class CausalReasoner:
    """Build an evidence-linked causal graph for cloud incidents.

    The graph represents observed conditions and hypotheses separately.
    Relationships describe possible or evidential associations, not proof
    that one event caused another.
    """

    def reason(
        self,
        incident: Incident,
        evidence: List[Evidence],
        hypotheses: List[Hypothesis],
    ) -> CausalGraph:
        nodes: List[CausalNode] = []
        edges: List[CausalEdge] = []

        evidence_by_id = {item.evidence_id: item for item in evidence}
        evidence_by_metric = {}

        for item in evidence:
            evidence_by_metric.setdefault(item.metric, []).append(item)

        node_ids = set()

        def add_node(
            node_id: str,
            node_type: str,
            label: str,
            description: str,
        ) -> None:
            if node_id not in node_ids:
                nodes.append(
                    CausalNode(
                        node_id=node_id,
                        node_type=node_type,
                        label=label,
                        description=description,
                    )
                )
                node_ids.add(node_id)

        def add_edge(
            source: str,
            target: str,
            relationship: str,
            evidence_ids: List[str],
        ) -> None:
            # Only create edges between existing nodes with valid evidence.
            if source not in node_ids or target not in node_ids:
                return

            valid_ids = list(
                dict.fromkeys(
                    evidence_id
                    for evidence_id in evidence_ids
                    if evidence_id in evidence_by_id
                )
            )
            if not valid_ids:
                return

            edge = CausalEdge(
                source=source,
                target=target,
                relationship=relationship,
                evidence=valid_ids,
            )

            if not any(
                existing.source == edge.source
                and existing.target == edge.target
                and existing.relationship == edge.relationship
                and existing.evidence == edge.evidence
                for existing in edges
            ):
                edges.append(edge)

        # --------------------------------------------------
        # Deployment events
        # --------------------------------------------------
        deployment_items = evidence_by_metric.get("deployment", [])

        for deployment in deployment_items:
            value = deployment.value
            version = (
                value.get("version", "unknown")
                if isinstance(value, dict)
                else str(value or "unknown")
            )
            deployment_node_id = f"deployment-{version}"

            add_node(
                deployment_node_id,
                "event",
                f"Deployment {version}",
                deployment.description,
            )

        # --------------------------------------------------
        # Database connections
        # --------------------------------------------------
        connection_items = evidence_by_metric.get(
            "database_connections", []
        )

        if connection_items:
            descriptions = " ".join(
                item.description for item in connection_items
            )
            add_node(
                "database-connections",
                "condition",
                "Database connection activity",
                descriptions,
            )

        # --------------------------------------------------
        # Database CPU
        # --------------------------------------------------
        cpu_items = evidence_by_metric.get("database_cpu", [])

        if cpu_items:
            descriptions = " ".join(item.description for item in cpu_items)
            add_node(
                "database-cpu",
                "condition",
                "Database CPU utilization",
                descriptions,
            )

        # --------------------------------------------------
        # Application errors
        # --------------------------------------------------
        error_items = evidence_by_metric.get("application_error", [])

        if error_items:
            descriptions = " ".join(
                item.description for item in error_items
            )
            add_node(
                "connection-failure",
                "symptom",
                "Application or database connection errors",
                descriptions,
            )

        # --------------------------------------------------
        # Incident symptoms
        # Match case-insensitively while retaining stable node IDs.
        # --------------------------------------------------
        symptoms = [str(item).casefold() for item in incident.symptoms]

        if any(
            "http 500" in symptom or "http 5xx" in symptom
            for symptom in symptoms
        ):
            add_node(
                "http-500",
                "symptom",
                "HTTP 500 errors increased",
                "The incident reports an increase in HTTP 500 responses.",
            )

        if any("latency" in symptom for symptom in symptoms):
            add_node(
                "api-latency",
                "symptom",
                "API latency increased",
                "The incident reports elevated response latency.",
            )

        # --------------------------------------------------
        # Hypotheses
        # --------------------------------------------------
        hypothesis_nodes = {}

        for hypothesis in hypotheses:
            node_id = f"hypothesis-{hypothesis.hypothesis_id}"
            hypothesis_nodes[hypothesis.hypothesis_id] = node_id

            add_node(
                node_id,
                "hypothesis",
                hypothesis.title,
                hypothesis.explanation,
            )

        # --------------------------------------------------
        # Deployment and observed conditions
        # These are associations to investigate, not causal proof.
        # --------------------------------------------------
        for deployment in deployment_items:
            version = (
                deployment.value.get("version", "unknown")
                if isinstance(deployment.value, dict)
                else str(deployment.value or "unknown")
            )
            deployment_node_id = f"deployment-{version}"

            for connections in connection_items:
                add_edge(
                    deployment_node_id,
                    "database-connections",
                    "temporally_associated_with",
                    [deployment.evidence_id, connections.evidence_id],
                )

            for error in error_items:
                add_edge(
                    deployment_node_id,
                    "connection-failure",
                    "may_be_related_to",
                    [deployment.evidence_id, error.evidence_id],
                )

        # --------------------------------------------------
        # Evidence supporting hypotheses
        # Only evidence IDs explicitly referenced by the hypothesis
        # are used to create support relationships.
        # --------------------------------------------------
        for hypothesis in hypotheses:
            hypothesis_node_id = hypothesis_nodes[hypothesis.hypothesis_id]
            supporting_ids = set(hypothesis.supporting_evidence)
            contradicting_ids = set(hypothesis.contradicting_evidence)

            for item in evidence:
                if item.evidence_id not in supporting_ids:
                    continue

                if item.metric == "database_connections":
                    source_node = "database-connections"
                elif item.metric == "database_cpu":
                    source_node = "database-cpu"
                elif item.metric == "application_error":
                    source_node = "connection-failure"
                elif item.metric == "deployment":
                    value = item.value
                    version = (
                        value.get("version", "unknown")
                        if isinstance(value, dict)
                        else str(value or "unknown")
                    )
                    source_node = f"deployment-{version}"
                else:
                    continue

                add_edge(
                    source_node,
                    hypothesis_node_id,
                    "supports",
                    [item.evidence_id],
                )

            # Preserve contradictory evidence as an explicit edge.
            for evidence_id in sorted(contradicting_ids):
                item = evidence_by_id.get(evidence_id)
                if item is None:
                    continue

                if item.metric == "database_connections":
                    source_node = "database-connections"
                elif item.metric == "database_cpu":
                    source_node = "database-cpu"
                elif item.metric == "application_error":
                    source_node = "connection-failure"
                elif item.metric == "deployment":
                    value = item.value
                    version = (
                        value.get("version", "unknown")
                        if isinstance(value, dict)
                        else str(value or "unknown")
                    )
                    source_node = f"deployment-{version}"
                else:
                    continue

                add_edge(
                    source_node,
                    hypothesis_node_id,
                    "contradicts",
                    [evidence_id],
                )
                # --------------------------------------------------
        # Hypotheses that identify application errors
        # as supporting evidence
        # --------------------------------------------------
        for hypothesis in hypotheses:
            if "connection-failure" not in node_ids:
                continue

            for evidence_id in hypothesis.supporting_evidence:
                item = evidence_by_id.get(evidence_id)

                if item is None:
                    continue

                if item.metric != "application_error":
                    continue

                add_edge(
                    f"hypothesis-{hypothesis.hypothesis_id}",
                    "connection-failure",
                    "could_cause",
                    [item.evidence_id],
                )
        # --------------------------------------------------
        # Application errors and incident symptoms
        # --------------------------------------------------
        for error in error_items:
            if "http-500" in node_ids:
                add_edge(
                    "connection-failure",
                    "http-500",
                    "could_contribute_to",
                    [error.evidence_id],
                )

            if "api-latency" in node_ids:
                add_edge(
                    "connection-failure",
                    "api-latency",
                    "could_contribute_to",
                    [error.evidence_id],
                )

        # --------------------------------------------------
        # CPU saturation and incident symptoms
        # A threshold is used only to flag potentially high CPU.
        # It does not establish causation.
        # --------------------------------------------------
        for cpu in cpu_items:
            try:
                cpu_value = float(cpu.value)
            except (TypeError, ValueError):
                continue

            if cpu_value >= 80:
                if "api-latency" in node_ids:
                    add_edge(
                        "database-cpu",
                        "api-latency",
                        "could_contribute_to",
                        [cpu.evidence_id],
                    )

                if "http-500" in node_ids:
                    add_edge(
                        "database-cpu",
                        "http-500",
                        "could_contribute_to",
                        [cpu.evidence_id],
                    )

        return CausalGraph(nodes=nodes, edges=edges)
