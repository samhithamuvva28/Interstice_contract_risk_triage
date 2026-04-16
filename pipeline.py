from __future__ import annotations

from extractor import extract_clause_structure
from graph_builder import build_relationship_graph
from models import ExtractedClause, VerificationResult
from verifier import run_verification_rules


def split_clauses(raw_text: str) -> list[str]:
    normalized = raw_text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    return [chunk.strip() for chunk in normalized.split("\n\n") if chunk.strip()]


def verify_document(raw_text: str) -> dict:
    clauses = split_clauses(raw_text)
    extracted: list[ExtractedClause] = []

    for index, clause_text in enumerate(clauses, start=1):
        payload = extract_clause_structure(clause_text, clause_id=f"clause_{index}")
        extracted.append(
            ExtractedClause(
                clause_id=payload["clause_id"],
                clause_text=payload["clause_text"],
                clause_type=payload["clause_type"],
                parties_involved=payload["parties_involved"],
                obligation=payload["obligation"],
                risk_type=payload["risk_type"],
                attributes=payload["attributes"],
                playbook_view=payload["playbook_view"],
            )
        )

    graph_nodes, graph_edges, relationship_insights = build_relationship_graph(extracted)
    issues = run_verification_rules(extracted)

    result = VerificationResult(
        clauses=extracted,
        graph_nodes=graph_nodes,
        graph_edges=graph_edges,
        issues=issues,
        relationship_insights=relationship_insights,
    )
    return result.to_dict()
