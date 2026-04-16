PYTHON ?= python3
BACKEND_DIR := backend
FRONTEND_DIR := frontend

.PHONY: install-backend run-backend install-frontend run-frontend build-frontend

install-backend:
	cd $(BACKEND_DIR) && $(PYTHON) -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

run-backend:
	cd $(BACKEND_DIR) && . .venv/bin/activate && uvicorn app.main:app --reload

install-frontend:
	cd $(FRONTEND_DIR) && npm install

run-frontend:
	cd $(FRONTEND_DIR) && npm run dev

build-frontend:
	cd $(FRONTEND_DIR) && npm run build
