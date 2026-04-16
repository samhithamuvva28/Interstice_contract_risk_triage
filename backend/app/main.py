from __future__ import annotations

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.analyze import router as analyze_router
from app.routers.flywheel import router as flywheel_router
from app.routers.verify import router as verify_router

load_dotenv()


app = FastAPI(
    title="Contract Risk Triage API",
    version="0.1.0",
    description="API for clause analysis, playbook validation, and explainable contract risk decisions.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze_router, prefix="/api")
app.include_router(flywheel_router, prefix="/api")
app.include_router(verify_router, prefix="/api")


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
