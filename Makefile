PY ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PYBIN := $(VENV)/bin/python

.PHONY: help venv install bootstrap api worker dev frontend frontend-install test lint reindex clean

help:
	@echo "targets:"
	@echo "  venv             create virtualenv"
	@echo "  install          install python deps"
	@echo "  frontend-install install npm deps"
	@echo "  bootstrap        create db, seed user + built-in skills"
	@echo "  api              run FastAPI (uvicorn) only"
	@echo "  worker           run background worker only"
	@echo "  frontend         run vite dev server"
	@echo "  dev              run api + worker + frontend (see run_dev.sh)"
	@echo "  test             run pytest"
	@echo "  reindex          rebuild RAG from data/ingested"

venv:
	$(PY) -m venv $(VENV)

install: venv
	$(PIP) install -r requirements.txt

frontend-install:
	cd frontend && npm install

bootstrap:
	$(PYBIN) scripts/bootstrap_db.py

api:
	$(PYBIN) -m uvicorn app.api.app:app --host 127.0.0.1 --port 8000 --reload

worker:
	$(PYBIN) -m app.worker.worker_main

frontend:
	cd frontend && npm run dev

dev:
	./run_dev.sh

test:
	$(PYBIN) -m pytest -q

reindex:
	$(PYBIN) scripts/reindex_rag.py

clean:
	rm -rf .pytest_cache .ruff_cache $(VENV) data/app.db data/rag
