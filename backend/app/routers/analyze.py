from __future__ import annotations

from fastapi import APIRouter

from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse
from app.services.analysis_service import analyze_contract
from app.data.samples import SAMPLE_INPUTS


router = APIRouter(tags=["analysis"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    return analyze_contract(request)


@router.get("/samples", response_model=dict[str, str])
def get_samples() -> dict[str, str]:
    return SAMPLE_INPUTS
