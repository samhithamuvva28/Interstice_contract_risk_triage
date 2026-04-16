from __future__ import annotations

from pydantic import BaseModel, Field


class ClauseExampleRecord(BaseModel):
    id: str = Field(..., min_length=3)
    clause_type: str
    clause_text: str = Field(..., min_length=1)
    expected_decision: str
    expected_risk: str
    review_notes: str = ""
    source_type: str = "manual_review"
    source_name: str = ""
    source_url: str = ""
    jurisdiction: str = "general_us"
    tags: list[str] = Field(default_factory=list)
    playbook_version: str = "v1"
    status: str = "candidate"


class FlywheelRecordCreate(BaseModel):
    clause_type: str
    clause_text: str = Field(..., min_length=1)
    expected_decision: str
    expected_risk: str
    review_notes: str = ""
    source_type: str = "manual_review"
    source_name: str = ""
    source_url: str = ""
    jurisdiction: str = "general_us"
    tags: list[str] = Field(default_factory=list)
    playbook_version: str = "v1"
    status: str = "candidate"


class FlywheelEvaluationResult(BaseModel):
    id: str
    clause_type: str
    expected_decision: str
    actual_decision: str
    expected_risk: str
    actual_risk: str
    decision_match: bool
    risk_match: bool
    notes: str


class FlywheelSummary(BaseModel):
    total_examples: int
    decision_matches: int
    risk_matches: int
    decision_accuracy: float
    risk_accuracy: float


class FlywheelDatasetResponse(BaseModel):
    summary: FlywheelSummary
    records: list[ClauseExampleRecord]


class FlywheelEvaluationResponse(BaseModel):
    summary: FlywheelSummary
    results: list[FlywheelEvaluationResult]
