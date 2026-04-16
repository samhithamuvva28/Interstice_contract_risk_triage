from __future__ import annotations

from models import ExtractedClause, GraphEdge


def build_relationship_graph(clauses: list[ExtractedClause]) -> tuple[list[dict], list[GraphEdge], list[str]]:
    nodes: list[dict] = []
    edges: list[GraphEdge] = []
    insights: list[str] = []

    for clause in clauses:
        nodes.append(
            {
                "id": clause.clause_id,
                "type": "Clause",
                "clause_type": clause.clause_type,
                "label": f"{clause.clause_id}: {clause.clause_type}",
                "attributes": clause.attributes,
            }
        )

    by_type = {clause.clause_type: clause for clause in clauses}

    indemnity = by_type.get("indemnity")
    liability = by_type.get("liability")
    termination = by_type.get("termination")
    confidentiality = by_type.get("confidentiality")

    if indemnity and liability:
        edges.append(
            GraphEdge(
                source=indemnity.clause_id,
                target=liability.clause_id,
                edge_type="depends_on_limit",
                detail="Indemnity exposure should be checked against liability limits.",
            )
        )
        insights.append("Indemnity should be verified against the liability cap.")

    if termination and termination.attributes.get("one_sided"):
        edges.append(
            GraphEdge(
                source=termination.clause_id,
                target="risk:termination_imbalance",
                edge_type="creates",
                detail="One-sided termination may favor one party disproportionately.",
            )
        )
        insights.append("Termination clause appears to favor one side.")

    if confidentiality:
        edges.append(
            GraphEdge(
                source=confidentiality.clause_id,
                target="risk:confidentiality_scope",
                edge_type="creates",
                detail="Confidentiality language may create long-tail protection obligations.",
            )
        )
        insights.append("Confidentiality duration and exceptions should be checked for overreach.")

    if confidentiality and liability:
        edges.append(
            GraphEdge(
                source=confidentiality.clause_id,
                target=liability.clause_id,
                edge_type="interacts_with",
                detail="Confidentiality breach exposure may expand if liability limits are weak.",
            )
        )
        insights.append("Confidentiality and liability clauses interact on breach exposure.")

    return nodes, edges, insights
