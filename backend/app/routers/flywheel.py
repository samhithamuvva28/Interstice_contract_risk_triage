from __future__ import annotations

from fastapi import APIRouter

from app.schemas.flywheel import (
    ClauseExampleRecord,
    FlywheelDatasetResponse,
    FlywheelEvaluationResponse,
    FlywheelRecordCreate,
)
from app.services.flywheel_service import create_record, evaluate_records, list_records


router = APIRouter(tags=["flywheel"])


@router.get("/flywheel/records", response_model=FlywheelDatasetResponse)
def get_flywheel_records() -> FlywheelDatasetResponse:
    return list_records()


@router.post("/flywheel/records", response_model=ClauseExampleRecord)
def add_flywheel_record(payload: FlywheelRecordCreate) -> ClauseExampleRecord:
    return create_record(payload)


@router.get("/flywheel/evaluate", response_model=FlywheelEvaluationResponse)
def evaluate_flywheel() -> FlywheelEvaluationResponse:
    return evaluate_records()
