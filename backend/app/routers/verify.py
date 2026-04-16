from __future__ import annotations

from fastapi import APIRouter

from app.schemas.verify import VerifyRequest, VerifyResponse
from app.services.verification_service import verify_contract


router = APIRouter(tags=["verification"])


@router.post("/verify", response_model=VerifyResponse)
def verify(request: VerifyRequest) -> VerifyResponse:
    return verify_contract(request)
