from __future__ import annotations

from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse, ClauseResult, SummaryCounts
from app.services.hf_client import get_model_assessment
from app.services.knowledge_service import get_knowledge_references
from app.services.playbook_service import run_playbook
from app.services.scoring_service import build_hybrid_score
from app.services.validation_service import validate_result


def analyze_contract(request: AnalyzeRequest) -> AnalyzeResponse:
    clauses = split_clauses(request.document_text)
    results: list[ClauseResult] = []

    for index, clause_text in enumerate(clauses, start=1):
        playbook_result = run_playbook(clause_text)
        knowledge_references = get_knowledge_references(playbook_result.clause_type)
        model_assessment = get_model_assessment(
            clause_text,
            playbook_result.clause_type,
            playbook_result.decision,
            playbook_result.risk_level,
        )
        hybrid_score = build_hybrid_score(playbook_result, knowledge_references, model_assessment)
        evidence = list(playbook_result.evidence)
        evidence.append({"label": "Model view", "detail": model_assessment["rationale_summary"]})
        evidence.append(
            {
                "label": "Knowledge alignment",
                "detail": (
                    f"Knowledge score {hybrid_score['knowledge_score']:.2f} and "
                    f"coverage score {hybrid_score['coverage_score']:.2f} contributed to the final confidence."
                ),
            }
        )

        decision_trace = list(playbook_result.decision_trace)
        decision_trace.append(
            {
                "step": "LLM cross-check",
                "detail": (
                    f"Model suggested '{model_assessment['decision_adjustment']}' with "
                    f"{model_assessment['confidence_band']} confidence."
                ),
            }
        )
        decision_trace.append(
            {
                "step": "Blend scores",
                "detail": (
                    f"Combined playbook, knowledge, coverage, and model signals into a "
                    f"{hybrid_score['confidence_band']} confidence result."
                ),
            }
        )

        extracted_fields = dict(playbook_result.extracted_fields)
        extracted_fields["model_concerns"] = model_assessment["concerns"]

        result_payload = {
            "clause_id": index,
            "clause_text": clause_text,
            "clause_type": playbook_result.clause_type,
            "decision": playbook_result.decision,
            "risk_level": playbook_result.risk_level,
            "status": playbook_result.status,
            "reason": playbook_result.reason,
            "suggested_fix": playbook_result.suggested_fix,
            "issues": playbook_result.issues,
            "extracted_fields": extracted_fields,
            "evidence": evidence,
            "knowledge_references": knowledge_references,
            "decision_trace": decision_trace if request.show_explainability else [],
            "hybrid_score": hybrid_score,
            "validation": {"is_valid": True, "missing_fields": [], "warnings": []},
        }

        validated = validate_result(result_payload)
        results.append(ClauseResult.model_validate(validated))

    summary = SummaryCounts(
        total_clauses=len(results),
        validated=sum(1 for result in results if result.status == "validated"),
        needs_human_review=sum(1 for result in results if result.status == "needs_human_review"),
        high_risk=sum(1 for result in results if result.risk_level == "high"),
    )

    return AnalyzeResponse(summary=summary, clauses=results)


def split_clauses(document_text: str) -> list[str]:
    normalized = document_text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    return [chunk.strip() for chunk in normalized.split("\n\n") if chunk.strip()]
