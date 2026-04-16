# Contract Risk Triage

Contract Risk Triage is a local demo app for reviewing contract clauses and surfacing structured risk signals. The current product lives in `backend/` and `frontend/`, with a FastAPI API powering a React interface for clause verification, explainability, and flywheel dataset review.

## What this repo includes

- `frontend/`: React + Vite UI for clause intake, verification results, relationship graphs, and citations
- `backend/`: FastAPI service with verification, analysis, and flywheel endpoints
- `backend/app/data/review_set.json`: a local dataset of reviewed clause examples
- `docs/source_collection_plan.md`: notes for collecting and labeling source clauses
- root-level Python files plus `streamlit_app.py`: an older Streamlit-style prototype kept for reference, not the primary app

## Current product scope

The current app focuses on a small, review-friendly workflow:

- ingest a set of clauses pasted into the UI
- extract structured clause signals
- detect cross-clause risks
- attach citations and explainability data
- evaluate playbook performance against a local labeled dataset

This is a prototype repo, not yet a production contract review system. Several services still use rules, placeholders, and fallback heuristics by design.

## Tech stack

- Frontend: React, TypeScript, Vite
- Backend: FastAPI, Pydantic, Uvicorn
- Model integration: Hugging Face routed chat completions (Current code uses QWEN, but can be replaced with any model)

## Repo structure

```text
contract_risk_triage/
├── backend/
│   ├── app/
│   │   ├── data/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   ├── .env.example
│   └── requirements.txt
├── docs/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── Makefile
└── README.md
```

## Quick start

### 1. Start the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Backend runs on `http://localhost:8000`.

### 2. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`.

### Optional Makefile commands

From the repo root:

```bash
make install-backend
make run-backend
make install-frontend
make run-frontend
make build-frontend
```

## Environment configuration

Copy `backend/.env.example` to `backend/.env` and set:

- `HF_TOKEN`: your Hugging Face token
- `HF_MODEL`: optional override for the model route
- `HF_TIMEOUT_SECONDS`: request timeout for model calls

If `HF_TOKEN` is missing or model calls fail, the backend falls back to deterministic local scoring so the demo still works.

## API endpoints

- `GET /health`
- `GET /api/samples`
- `POST /api/analyze`
- `POST /api/verify`
- `GET /api/flywheel/records`
- `POST /api/flywheel/records`
- `GET /api/flywheel/evaluate`

## Flywheel dataset

The local flywheel dataset lives at `backend/app/data/review_set.json`.

Each record stores a clause, expected labels, review notes, metadata, and playbook versioning so you can compare current rule outputs against a reviewed baseline.

Example record:

```json
{
  "id": "payment_001",
  "clause_type": "payment",
  "clause_text": "Payment is due within thirty (30) days of receipt of an undisputed invoice.",
  "expected_decision": "approve",
  "expected_risk": "low",
  "review_notes": "Commercially standard net-30 payment language with disputed invoice protection.",
  "source_type": "manual_review",
  "jurisdiction": "general_us",
  "tags": ["net_30", "balanced"],
  "playbook_version": "v1",
  "status": "candidate"
}
```

## What to customize first

If you want to turn this into a stronger portfolio project or research demo, start here:

1. Replace sample inputs in `backend/app/data/samples.py`
2. Expand playbook logic in `backend/app/services/playbook_service.py`
3. Improve grounding content in `backend/app/data/knowledge_base.py`
4. Replace placeholder model behavior in `backend/app/services/hf_client.py`
5. Add tests for core verification and scoring flows

## Notes for GitHub

Before pushing:

- initialize Git if this folder is not already a repo
- review generated local folders like `.venv/` and `frontend/node_modules/`
- confirm `backend/.env` is not committed
- add a license if you want the repository to be reusable by others

The new `.gitignore` is set up to keep common local artifacts out of version control.

## Verification status

The frontend production build succeeds locally with `npm run build`.

The backend source compiles successfully, but it requires its Python dependencies from `backend/requirements.txt` to be installed before running the API.
