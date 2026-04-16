from __future__ import annotations

from pydantic import BaseModel, Field


class VerifyRequest(BaseModel):
    document_text: str = Field(..., min_length=1)
    use_llm_extraction: bool = True
    jurisdiction: str = "california"


class ExtractedParties(BaseModel):
    obligated: list[str] = Field(default_factory=list)
    benefited: list[str] = Field(default_factory=list)


class ExtractedClausePayload(BaseModel):
    clause_id: str
    clause_text: str
    clause_type: str
    parties_involved: ExtractedParties
    obligation: str
    risk_type: str
    attributes: dict[str, object] = Field(default_factory=dict)
    playbook_view: dict[str, str] = Field(default_factory=dict)


class GraphNodePayload(BaseModel):
    id: str
    type: str
    clause_type: str | None = None
    label: str
    attributes: dict[str, object] = Field(default_factory=dict)


class GraphEdgePayload(BaseModel):
    source: str
    target: str
    edge_type: str
    detail: str


class CitationPayload(BaseModel):
    title: str
    source_type: str
    source_url: str
    excerpt: str = ""
    jurisdiction: str = "general_us"


class VerificationIssuePayload(BaseModel):
    issue_code: str
    issue: str
    severity: str
    clauses_involved: list[str] = Field(default_factory=list)
    clause_ids: list[str] = Field(default_factory=list)
    reason: str
    relationship_type: str
    suggested_fix: str
    confidence: str
    citations: list[CitationPayload] = Field(default_factory=list)
    validation_layers: list[str] = Field(default_factory=list)


class VerifyResponse(BaseModel):
    clauses: list[ExtractedClausePayload] = Field(default_factory=list)
    graph_nodes: list[GraphNodePayload] = Field(default_factory=list)
    graph_edges: list[GraphEdgePayload] = Field(default_factory=list)
    relationship_insights: list[str] = Field(default_factory=list)
    issues: list[VerificationIssuePayload] = Field(default_factory=list)
