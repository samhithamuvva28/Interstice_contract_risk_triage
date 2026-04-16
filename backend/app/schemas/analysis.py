from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    document_text: str = Field(..., min_length=1)
    show_explainability: bool = True


class DecisionTraceStep(BaseModel):
    step: str
    detail: str


class EvidenceItem(BaseModel):
    label: str
    detail: str


class KnowledgeReference(BaseModel):
    title: str
    excerpt: str
    category: str
    topic: str | None = None
    rule_summary: str | None = None
    why_it_matters: str | None = None
    preferred_position: str | None = None
    red_flags: list[str] = Field(default_factory=list)
    review_triggers: list[str] = Field(default_factory=list)
    fallback_language: str | None = None
    related_clause_types: list[str] = Field(default_factory=list)
    relationship_principles: list[str] = Field(default_factory=list)
    verification_checks: list[str] = Field(default_factory=list)
    issue_codes: list[str] = Field(default_factory=list)
    source_type: str | None = None
    source_url: str | None = None
    jurisdiction: str | None = None


class ValidationPayload(BaseModel):
    is_valid: bool
    missing_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class HybridScore(BaseModel):
    rule_score: float
    knowledge_score: float
    coverage_score: float
    model_score: float
    blended_score: float
    confidence_band: str
    score_breakdown: dict[str, float] = Field(default_factory=dict)


class ClauseResult(BaseModel):
    clause_id: int
    clause_text: str
    clause_type: str
    decision: str
    risk_level: str
    status: str
    reason: str
    suggested_fix: str
    issues: list[str] = Field(default_factory=list)
    extracted_fields: dict[str, object] = Field(default_factory=dict)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    knowledge_references: list[KnowledgeReference] = Field(default_factory=list)
    decision_trace: list[DecisionTraceStep] = Field(default_factory=list)
    validation: ValidationPayload
    hybrid_score: HybridScore


class SummaryCounts(BaseModel):
    total_clauses: int
    validated: int
    needs_human_review: int
    high_risk: int


class AnalyzeResponse(BaseModel):
    summary: SummaryCounts
    clauses: list[ClauseResult]
