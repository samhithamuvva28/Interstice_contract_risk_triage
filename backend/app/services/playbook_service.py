from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.data.playbook_catalog import PLAYBOOK_CATALOG


DAY_PATTERN = re.compile(r"(\d+|thirty|fifteen|seven|five|three|ten|sixty|ninety)\s*\(?\d*\)?\s*days?", re.IGNORECASE)
MONTH_PATTERN = re.compile(r"(\d+|twelve)\s*\(?\d*\)?\s*months?", re.IGNORECASE)


@dataclass
class PlaybookResult:
    clause_type: str
    decision: str
    risk_level: str
    status: str
    reason: str
    suggested_fix: str
    issues: list[str] = field(default_factory=list)
    extracted_fields: dict[str, object] = field(default_factory=dict)
    rule_score: float = 0.5
    evidence: list[dict[str, str]] = field(default_factory=list)
    decision_trace: list[dict[str, str]] = field(default_factory=list)


def run_playbook(clause_text: str) -> PlaybookResult:
    clause_type = detect_clause_type(clause_text)
    if clause_type == "unknown":
        return build_unknown_result(clause_text)
    return evaluate_clause(clause_text, clause_type)


def detect_clause_type(clause_text: str) -> str:
    text = clause_text.lower()
    best_match = "unknown"
    best_score = 0

    for clause_type, config in PLAYBOOK_CATALOG.items():
        score = sum(1 for keyword in config["classification_keywords"] if keyword in text)
        if score > best_score:
            best_match = clause_type
            best_score = score

    return best_match if best_score > 0 else "unknown"


def evaluate_clause(clause_text: str, clause_type: str) -> PlaybookResult:
    text = clause_text.lower()
    config = PLAYBOOK_CATALOG[clause_type]

    extracted_fields = extract_fields(text, config["fields_to_extract"])
    acceptable_hits = match_signals(text, config["acceptable_signals"])
    caution_hits = match_signals(text, config["caution_signals"])
    red_flag_hits = match_signals(text, config["red_flag_signals"])
    structural_caution_hits, structural_red_hits = derive_structural_hits(clause_type, extracted_fields["field_statuses"])
    caution_hits.extend(structural_caution_hits)
    red_flag_hits.extend(structural_red_hits)

    detected_days = DAY_PATTERN.findall(clause_text)
    detected_months = MONTH_PATTERN.findall(clause_text)
    extracted_fields["detected_day_mentions"] = [normalize_number_token(token) for token in detected_days]
    extracted_fields["detected_month_mentions"] = [normalize_number_token(token) for token in detected_months]
    extracted_fields["acceptable_signal_hits"] = [hit["label"] for hit in acceptable_hits]
    extracted_fields["caution_signal_hits"] = [hit["label"] for hit in caution_hits]
    extracted_fields["red_flag_hits"] = [hit["label"] for hit in red_flag_hits]
    extracted_fields["field_coverage_ratio"] = round(
        sum(1 for field_status in extracted_fields["field_statuses"] if field_status["present"])
        / max(len(extracted_fields["field_statuses"]), 1),
        2,
    )

    acceptable_weight = sum(hit["weight"] for hit in acceptable_hits)
    caution_weight = sum(hit["weight"] for hit in caution_hits)
    red_weight = sum(hit["weight"] for hit in red_flag_hits)

    issues = [hit["label"] for hit in red_flag_hits + caution_hits]
    evidence = [{"label": "Playbook family", "detail": config["description"]}]
    evidence.extend(
        {"label": hit["label"], "detail": hit["detail"]}
        for hit in acceptable_hits + caution_hits + red_flag_hits
    )

    decision_trace = [
        {"step": "Classify clause", "detail": f"Matched the clause to the {config['display_name']} playbook family."},
        {
            "step": "Extract review fields",
            "detail": (
                f"Detected {sum(1 for field_status in extracted_fields['field_statuses'] if field_status['present'])} "
                f"of {len(extracted_fields['field_statuses'])} expected review fields."
            ),
        },
    ]

    field_gaps = [field_status["label"] for field_status in extracted_fields["field_statuses"] if not field_status["present"]]

    if red_weight >= 1.3:
        decision = "redline"
        risk_level = "high"
        status = "needs_human_review"
        top_issue = red_flag_hits[0]["detail"] if red_flag_hits else "Material risk trigger detected."
        reason = top_issue
        suggested_fix = config["fallback_position"]["redline"]
        rule_score = min(0.97, round(0.8 + (red_weight * 0.07), 2))
        decision_trace.append(
            {
                "step": "Apply playbook",
                "detail": "Red-flag signals outweighed balancing terms, so the clause was escalated for redline review.",
            }
        )
    elif caution_weight >= 0.8 or (acceptable_weight < 1.0 and extracted_fields["field_coverage_ratio"] < 0.5):
        decision = "needs_review"
        risk_level = "medium"
        status = "needs_human_review"
        top_issue = caution_hits[0]["detail"] if caution_hits else "The clause is under-specified for confident approval."
        reason = top_issue
        suggested_fix = config["fallback_position"]["needs_review"]
        rule_score = min(0.82, round(0.56 + (caution_weight * 0.12), 2))
        if field_gaps:
            issues.append(f"Missing structured coverage for: {', '.join(field_gaps[:3])}")
        decision_trace.append(
            {
                "step": "Apply playbook",
                "detail": "Caution signals or missing structure prevented a clean auto-approval.",
            }
        )
    else:
        decision = "approve"
        risk_level = "low"
        status = "validated"
        reason = (
            acceptable_hits[0]["detail"]
            if acceptable_hits
            else f"The clause aligns with the baseline {config['display_name'].lower()} playbook."
        )
        suggested_fix = config["fallback_position"]["approve"]
        rule_score = min(0.94, round(0.76 + (acceptable_weight * 0.08), 2))
        decision_trace.append(
            {
                "step": "Apply playbook",
                "detail": "The clause matched acceptable signals without triggering material red flags.",
            }
        )

    return PlaybookResult(
        clause_type=clause_type,
        decision=decision,
        risk_level=risk_level,
        status=status,
        reason=reason,
        suggested_fix=suggested_fix,
        issues=dedupe_preserve_order(issues),
        extracted_fields=extracted_fields,
        rule_score=rule_score,
        evidence=evidence,
        decision_trace=decision_trace,
    )


def extract_fields(text: str, field_definitions: list[dict[str, object]]) -> dict[str, object]:
    field_statuses: list[dict[str, object]] = []
    for field_definition in field_definitions:
        patterns = field_definition["patterns"]
        matched_patterns = [pattern for pattern in patterns if pattern in text]
        field_statuses.append(
            {
                "id": field_definition["id"],
                "label": field_definition["label"],
                "present": bool(matched_patterns),
                "matched_patterns": matched_patterns,
            }
        )
    return {"field_statuses": field_statuses}


def match_signals(text: str, signals: list[dict[str, object]]) -> list[dict[str, object]]:
    hits: list[dict[str, object]] = []
    for signal in signals:
        matched_patterns = [pattern for pattern in signal["patterns"] if pattern in text]
        if matched_patterns:
            hits.append(
                {
                    "label": signal["label"],
                    "detail": signal["detail"],
                    "weight": signal["weight"],
                    "matched_patterns": matched_patterns,
                }
            )
    return hits


def derive_structural_hits(
    clause_type: str,
    field_statuses: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    field_presence = {field_status["id"]: bool(field_status["present"]) for field_status in field_statuses}
    caution_hits: list[dict[str, object]] = []
    red_hits: list[dict[str, object]] = []

    def caution(label: str, detail: str, weight: float) -> None:
        caution_hits.append({"label": label, "detail": detail, "weight": weight, "matched_patterns": ["structural"]})

    def red(label: str, detail: str, weight: float) -> None:
        red_hits.append({"label": label, "detail": detail, "weight": weight, "matched_patterns": ["structural"]})

    if clause_type == "payment":
        if field_presence.get("suspension_right") and not field_presence.get("cure_period"):
            caution("Suspension without cure mechanics", "Suspension leverage appears without a clear notice or cure period.", 0.9)
    elif clause_type == "termination":
        if field_presence.get("termination_trigger") and not field_presence.get("cure_period"):
            caution("Termination without cure timing", "Termination appears to lack a defined cure period.", 0.9)
    elif clause_type == "liability":
        if field_presence.get("liability_cap") and not field_presence.get("carve_outs"):
            caution("Cap without carve-outs", "A liability cap appears, but key carve-outs are not visible.", 0.8)
        if field_presence.get("full_disclaimer"):
            red("Full liability disclaimer", "The clause appears to disclaim liability broadly rather than cap it reasonably.", 1.7)
    elif clause_type == "confidentiality":
        if field_presence.get("scope_definition") and not field_presence.get("exceptions"):
            caution("Missing confidentiality exceptions", "The clause defines confidentiality but omits standard exceptions.", 0.8)
        if field_presence.get("scope_definition") and not field_presence.get("return_or_delete"):
            caution("No cleanup obligation", "The clause lacks return, deletion, or destruction mechanics.", 0.7)
    elif clause_type == "data_privacy_security":
        if field_presence.get("data_scope") and not field_presence.get("incident_notice"):
            caution("No incident notice timing", "The clause addresses data but does not clearly require breach or incident notification.", 0.95)
        if field_presence.get("data_scope") and not field_presence.get("deletion_return"):
            caution("No data return/deletion term", "The clause lacks a clear post-termination deletion or return obligation.", 0.85)
    elif clause_type == "indemnity":
        if field_presence.get("covered_claims") and not field_presence.get("defense_control"):
            caution("Indemnity process gap", "Covered claims are described, but defense-control mechanics are missing.", 0.8)
        if field_presence.get("defense_control") and not field_presence.get("settlement_limits"):
            caution("Settlement consent gap", "Defense control appears without clear settlement-consent limits.", 0.7)

    return caution_hits, red_hits


def build_unknown_result(clause_text: str) -> PlaybookResult:
    return PlaybookResult(
        clause_type="unknown",
        decision="needs_review",
        risk_level="medium",
        status="needs_human_review",
        reason="This clause does not match a supported playbook category.",
        suggested_fix="Route this clause to a reviewer or add a new playbook rule.",
        issues=["Unsupported clause type"],
        extracted_fields={"field_statuses": [], "field_coverage_ratio": 0.0},
        rule_score=0.42,
        evidence=[{"label": "Coverage gap", "detail": "No supported clause family matched the text."}],
        decision_trace=[
            {"step": "Classify clause", "detail": "No clause family matched the current playbook catalog."},
            {"step": "Apply playbook", "detail": "Marked for human review because the playbook does not cover this text yet."},
        ],
    )


def dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def normalize_number_token(token: str) -> str:
    normalized = token.lower()
    word_to_number = {
        "three": "3",
        "five": "5",
        "seven": "7",
        "ten": "10",
        "fifteen": "15",
        "thirty": "30",
        "sixty": "60",
        "ninety": "90",
        "twelve": "12",
    }
    return word_to_number.get(normalized, token)
