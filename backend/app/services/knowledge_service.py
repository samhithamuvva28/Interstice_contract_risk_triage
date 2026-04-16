from __future__ import annotations

from app.data.knowledge_base import KNOWLEDGE_BASE


def get_knowledge_references(clause_type: str) -> list[dict[str, str]]:
    entries = KNOWLEDGE_BASE.get(clause_type, KNOWLEDGE_BASE["unknown"])
    hydrated_entries: list[dict[str, str]] = []

    for entry in entries:
        hydrated_entries.append(
            {
                "title": entry["title"],
                "excerpt": entry["rule_summary"],
                "category": entry["category"],
                "topic": entry.get("topic"),
                "rule_summary": entry.get("rule_summary"),
                "why_it_matters": entry.get("why_it_matters"),
                "preferred_position": entry.get("preferred_position"),
                "red_flags": entry.get("red_flags", []),
                "review_triggers": entry.get("review_triggers", []),
                "fallback_language": entry.get("fallback_language"),
                "related_clause_types": entry.get("related_clause_types", []),
                "relationship_principles": entry.get("relationship_principles", []),
                "verification_checks": entry.get("verification_checks", []),
                "issue_codes": entry.get("issue_codes", []),
                "source_type": entry.get("source_type"),
                "source_url": entry.get("source_url"),
                "jurisdiction": entry.get("jurisdiction"),
            }
        )

    return hydrated_entries


def get_relationship_knowledge(clause_types: list[str]) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    seen_titles: set[str] = set()

    for clause_type in clause_types:
        for entry in get_knowledge_references(clause_type):
            title = entry["title"]
            if title in seen_titles:
                continue
            related_types = set(entry.get("related_clause_types", []))
            if not related_types or related_types.intersection(clause_types):
                collected.append(entry)
                seen_titles.add(title)

    return collected
