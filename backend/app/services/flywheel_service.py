from __future__ import annotations

import json
from pathlib import Path

from app.schemas.flywheel import (
    ClauseExampleRecord,
    FlywheelDatasetResponse,
    FlywheelEvaluationResponse,
    FlywheelEvaluationResult,
    FlywheelRecordCreate,
    FlywheelSummary,
)
from app.services.playbook_service import run_playbook


REVIEW_SET_PATH = Path(__file__).resolve().parent.parent / "data" / "review_set.json"


def list_records() -> FlywheelDatasetResponse:
    records = load_records()
    summary = build_summary(
        total_examples=len(records),
        decision_matches=0,
        risk_matches=0,
    )
    return FlywheelDatasetResponse(summary=summary, records=records)


def create_record(payload: FlywheelRecordCreate) -> ClauseExampleRecord:
    records = load_records()
    record_id = build_record_id(payload.clause_type, records)

    record = ClauseExampleRecord(
        id=record_id,
        clause_type=payload.clause_type,
        clause_text=payload.clause_text,
        expected_decision=payload.expected_decision,
        expected_risk=payload.expected_risk,
        review_notes=payload.review_notes,
        source_type=payload.source_type,
        source_name=payload.source_name,
        source_url=payload.source_url,
        jurisdiction=payload.jurisdiction,
        tags=payload.tags,
        playbook_version=payload.playbook_version,
        status=payload.status,
    )

    records.append(record)
    save_records(records)
    return record


def evaluate_records() -> FlywheelEvaluationResponse:
    records = load_records()
    results: list[FlywheelEvaluationResult] = []
    decision_matches = 0
    risk_matches = 0

    for record in records:
        playbook_result = run_playbook(record.clause_text)
        decision_match = playbook_result.decision == record.expected_decision
        risk_match = playbook_result.risk_level == record.expected_risk
        if decision_match:
            decision_matches += 1
        if risk_match:
            risk_matches += 1

        note_parts = []
        if decision_match and risk_match:
            note_parts.append("Playbook output matches expected label.")
        else:
            if not decision_match:
                note_parts.append(
                    f"Expected decision '{record.expected_decision}' but playbook returned '{playbook_result.decision}'."
                )
            if not risk_match:
                note_parts.append(
                    f"Expected risk '{record.expected_risk}' but playbook returned '{playbook_result.risk_level}'."
                )

        results.append(
            FlywheelEvaluationResult(
                id=record.id,
                clause_type=record.clause_type,
                expected_decision=record.expected_decision,
                actual_decision=playbook_result.decision,
                expected_risk=record.expected_risk,
                actual_risk=playbook_result.risk_level,
                decision_match=decision_match,
                risk_match=risk_match,
                notes=" ".join(note_parts),
            )
        )

    summary = build_summary(
        total_examples=len(records),
        decision_matches=decision_matches,
        risk_matches=risk_matches,
    )
    return FlywheelEvaluationResponse(summary=summary, results=results)


def load_records() -> list[ClauseExampleRecord]:
    if not REVIEW_SET_PATH.exists():
        return []

    raw_records = json.loads(REVIEW_SET_PATH.read_text())
    return [ClauseExampleRecord.model_validate(item) for item in raw_records]


def save_records(records: list[ClauseExampleRecord]) -> None:
    REVIEW_SET_PATH.write_text(
        json.dumps([record.model_dump() for record in records], indent=2)
    )


def build_record_id(clause_type: str, records: list[ClauseExampleRecord]) -> str:
    normalized = clause_type.lower().replace(" ", "_")
    prefix = "".join(character for character in normalized if character.isalnum() or character == "_")
    existing = [record.id for record in records if record.id.startswith(prefix + "_")]
    return f"{prefix}_{len(existing) + 1:03d}"


def build_summary(total_examples: int, decision_matches: int, risk_matches: int) -> FlywheelSummary:
    if total_examples == 0:
        return FlywheelSummary(
            total_examples=0,
            decision_matches=0,
            risk_matches=0,
            decision_accuracy=0.0,
            risk_accuracy=0.0,
        )

    return FlywheelSummary(
        total_examples=total_examples,
        decision_matches=decision_matches,
        risk_matches=risk_matches,
        decision_accuracy=round(decision_matches / total_examples, 2),
        risk_accuracy=round(risk_matches / total_examples, 2),
    )
