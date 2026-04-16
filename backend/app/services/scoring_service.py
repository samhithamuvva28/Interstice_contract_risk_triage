from __future__ import annotations

from typing import Any


def build_hybrid_score(
    playbook_result: Any,
    knowledge_references: list[dict[str, Any]],
    model_assessment: dict[str, Any],
) -> dict[str, Any]:
    rule_score = round(float(playbook_result.rule_score), 2)
    coverage_score = derive_coverage_score(playbook_result.extracted_fields)
    knowledge_score = derive_knowledge_score(
        playbook_result.decision,
        playbook_result.risk_level,
        playbook_result.extracted_fields,
        knowledge_references,
    )
    model_score = round(float(model_assessment["model_score"]), 2)

    blended_score = round(
        (rule_score * 0.42)
        + (knowledge_score * 0.23)
        + (coverage_score * 0.15)
        + (model_score * 0.20),
        2,
    )

    confidence_band = derive_confidence_band(
        blended_score=blended_score,
        rule_score=rule_score,
        knowledge_score=knowledge_score,
        coverage_score=coverage_score,
        model_score=model_score,
        model_confidence=str(model_assessment.get("confidence_band", "medium")),
    )

    return {
        "rule_score": rule_score,
        "knowledge_score": knowledge_score,
        "coverage_score": coverage_score,
        "model_score": model_score,
        "blended_score": blended_score,
        "confidence_band": confidence_band,
        "score_breakdown": {
            "rule_score": rule_score,
            "knowledge_score": knowledge_score,
            "coverage_score": coverage_score,
            "model_score": model_score,
        },
    }


def derive_coverage_score(extracted_fields: dict[str, Any]) -> float:
    field_coverage_ratio = float(extracted_fields.get("field_coverage_ratio", 0.0))
    acceptable_hits = len(extracted_fields.get("acceptable_signal_hits", []))
    caution_hits = len(extracted_fields.get("caution_signal_hits", []))
    red_flag_hits = len(extracted_fields.get("red_flag_hits", []))

    score = 0.45 + (field_coverage_ratio * 0.35) + min(acceptable_hits * 0.06, 0.12)
    score -= min(caution_hits * 0.05, 0.15)
    score -= min(red_flag_hits * 0.1, 0.2)
    return round(max(0.0, min(1.0, score)), 2)


def derive_knowledge_score(
    decision: str,
    risk_level: str,
    extracted_fields: dict[str, Any],
    knowledge_references: list[dict[str, Any]],
) -> float:
    if not knowledge_references:
        return 0.5

    red_flag_hits = {item.lower() for item in extracted_fields.get("red_flag_hits", [])}
    caution_hits = {item.lower() for item in extracted_fields.get("caution_signal_hits", [])}
    acceptable_hits = {item.lower() for item in extracted_fields.get("acceptable_signal_hits", [])}

    matched_review_triggers = 0
    matched_red_flags = 0
    supportive_entries = 0

    for entry in knowledge_references:
        for red_flag in entry.get("red_flags", []):
            normalized = red_flag.lower()
            if any(token in normalized for token in red_flag_hits):
                matched_red_flags += 1

        for trigger in entry.get("review_triggers", []):
            normalized = trigger.lower()
            if any(token in normalized for token in caution_hits | red_flag_hits):
                matched_review_triggers += 1

        preferred_position = str(entry.get("preferred_position", "")).lower()
        if decision == "approve" and preferred_position:
            if any(token in preferred_position for token in acceptable_hits) or risk_level == "low":
                supportive_entries += 1
        elif decision in {"needs_review", "redline"} and (
            entry.get("red_flags") or entry.get("review_triggers")
        ):
            supportive_entries += 1

    base_score = 0.55
    if decision == "approve":
        base_score += min(supportive_entries * 0.08, 0.2)
        base_score += min(len(acceptable_hits) * 0.04, 0.12)
    elif decision == "needs_review":
        base_score += min(matched_review_triggers * 0.08, 0.2)
        base_score += min(len(caution_hits) * 0.05, 0.12)
    else:
        base_score += min(matched_red_flags * 0.1, 0.22)
        base_score += min(len(red_flag_hits) * 0.06, 0.12)

    return round(max(0.0, min(1.0, base_score)), 2)


def derive_confidence_band(
    blended_score: float,
    rule_score: float,
    knowledge_score: float,
    coverage_score: float,
    model_score: float,
    model_confidence: str,
) -> str:
    component_spread = max(rule_score, knowledge_score, coverage_score, model_score) - min(
        rule_score,
        knowledge_score,
        coverage_score,
        model_score,
    )

    if blended_score >= 0.82 and component_spread <= 0.22 and model_confidence in {"medium", "high"}:
        return "high"
    if blended_score >= 0.62 and component_spread <= 0.35:
        return "medium"
    return "low"
