from __future__ import annotations

from models import ClauseAnalysis, ValidationResult


REQUIRED_FIELDS = [
    "clause_type",
    "decision",
    "risk_level",
    "reason",
    "suggested_fix",
    "status",
]


def validate_analysis(analysis: ClauseAnalysis) -> ClauseAnalysis:
    missing_fields: list[str] = []
    warnings: list[str] = []

    for field_name in REQUIRED_FIELDS:
        value = getattr(analysis, field_name)
        if not value:
            missing_fields.append(field_name)

    if analysis.clause_type == "unknown":
        warnings.append("Clause type is unsupported by the current playbook.")

    if analysis.confidence == "low":
        warnings.append("Low-confidence result should be reviewed by a human.")

    if analysis.risk_level == "high" and analysis.decision == "approve":
        warnings.append("High-risk clause should not be auto-approved.")

    is_valid = not missing_fields
    analysis.validation = ValidationResult(
        is_valid=is_valid,
        missing_fields=missing_fields,
        warnings=warnings,
    )

    if not is_valid or warnings:
        analysis.status = "needs_human_review"

    return analysis
