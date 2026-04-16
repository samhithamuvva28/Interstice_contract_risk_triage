from __future__ import annotations


REQUIRED_FIELDS = [
    "clause_type",
    "decision",
    "risk_level",
    "reason",
    "suggested_fix",
    "status",
]


def validate_result(result: dict[str, object]) -> dict[str, object]:
    missing_fields: list[str] = []
    warnings: list[str] = []

    for field_name in REQUIRED_FIELDS:
        if not result.get(field_name):
            missing_fields.append(field_name)

    hybrid_score = result["hybrid_score"]
    confidence_band = hybrid_score["confidence_band"]

    if result["clause_type"] == "unknown":
        warnings.append("Unsupported clause type should be routed to human review.")
    if confidence_band == "low":
        warnings.append("Low-confidence result should be reviewed by a human.")
    if result["risk_level"] == "high" and result["decision"] == "approve":
        warnings.append("High-risk clauses should not be auto-approved.")

    result["validation"] = {
        "is_valid": not missing_fields,
        "missing_fields": missing_fields,
        "warnings": warnings,
    }

    if missing_fields or warnings:
        result["status"] = "needs_human_review"

    return result
