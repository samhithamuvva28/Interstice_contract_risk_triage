from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ExtractedClause:
    clause_id: str
    clause_text: str
    clause_type: str
    parties_involved: dict[str, list[str]]
    obligation: str
    risk_type: str
    attributes: dict[str, Any] = field(default_factory=dict)
    playbook_view: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GraphEdge:
    source: str
    target: str
    edge_type: str
    detail: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class ContractIssue:
    issue_code: str
    issue: str
    severity: str
    clauses_involved: list[str]
    clause_ids: list[str]
    reason: str
    relationship_type: str
    suggested_fix: str
    confidence: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationResult:
    clauses: list[ExtractedClause]
    graph_nodes: list[dict[str, Any]]
    graph_edges: list[GraphEdge]
    issues: list[ContractIssue]
    relationship_insights: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "clauses": [clause.to_dict() for clause in self.clauses],
            "graph_nodes": self.graph_nodes,
            "graph_edges": [edge.to_dict() for edge in self.graph_edges],
            "issues": [issue.to_dict() for issue in self.issues],
            "relationship_insights": self.relationship_insights,
        }
