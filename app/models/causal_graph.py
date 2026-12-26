from typing import List, Literal

from pydantic import BaseModel


class CausalNode(BaseModel):
    node_id: str
    node_type: Literal[
        "event",
        "condition",
        "symptom",
        "hypothesis",
    ]
    label: str
    description: str


class CausalEdge(BaseModel):
    source: str
    target: str
    relationship: str
    evidence: List[str]


class CausalGraph(BaseModel):
    nodes: List[CausalNode]
    edges: List[CausalEdge]