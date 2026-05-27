# teacherflow — developer Makefile
#
# Conventions:
#   - All commands assume repo root (where this file lives).
#   - Python via the active venv. Run `python -m venv .venv && source .venv/bin/activate`
#     once, then `pip install -e ".[dev]"` to bootstrap.
#   - `make help` lists targets.
#
# Don't add cleverness here. Each target is one short command or a tiny shell
# block. If a target grows past ~5 lines, move it to scripts/ and call from here.

PYTHON ?= python3
PIP    ?= $(PYTHON) -m pip
PYTEST ?= $(PYTHON) -m pytest

# `make eval-prompt PROMPT=analyzer FIXTURE=m01`
PROMPT  ?= analyzer
FIXTURE ?= m01

# Default LLM backend for local runs. CI overrides to `gigachat`.
export LLM_BACKEND ?= fake

.DEFAULT_GOAL := help


## ------------------------------------------------------------------ ##
##  Dev loop                                                           ##
## ------------------------------------------------------------------ ##

.PHONY: dev
dev: ## Bring up the full stack via docker compose (Day 6+ once compose lands)
	@if [ -f infra/docker-compose.yml ]; then \
		docker compose -f infra/docker-compose.yml up --build; \
	else \
		echo "infra/docker-compose.yml not wired yet — Day 1 PR #6 work."; \
		exit 1; \
	fi

.PHONY: logs
logs: ## Tail logs of all compose services
	@docker compose -f infra/docker-compose.yml logs -f --tail=100

.PHONY: seed
seed: ## Run Alembic migrations + seed policies
	@if [ -f apps/api/seed/policies.py ]; then \
		alembic upgrade head && \
		$(PYTHON) -m apps.api.seed.policies; \
	else \
		echo "seed not wired yet — Day 1 PR #5 work."; \
		exit 1; \
	fi

.PHONY: katex-assets install
katex-assets: ## Sync KaTeX CSS/fonts into apps/api/exports/static/katex (PDF)
	@bash scripts/sync-katex-assets.sh

install: ## Install Python dev dependencies into the active venv
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"


## ------------------------------------------------------------------ ##
##  Tests                                                              ##
## ------------------------------------------------------------------ ##

.PHONY: test
test: ## Full pytest run (unit + integration; goldset gate excluded — use `make goldset`)
	$(PYTEST) -q

.PHONY: test-fast
test-fast: ## Pre-commit safety net: only `@pytest.mark.fast` tests; must finish <5 sec
	$(PYTEST) -q -m fast

.PHONY: goldset
# Sber OAuth TLS on macOS needs the Russian trusted root (see infra/certs/).
GIGACHAT_CA_DEFAULT := $(abspath $(CURDIR)/infra/certs/russian_trusted_root_ca.crt)

goldset: ## Methodology gate (LIVE): gigachat + TF_ALLOW_LIVE_LLM=1, pass-rate ≥80%
	@if [ -f tests/goldset.py ] && [ -f tests/antipattern.py ]; then \
		_ca_bundle="$${GIGACHAT_CA_BUNDLE:-$(GIGACHAT_CA_DEFAULT)}"; \
		[ -f "$$_ca_bundle" ] || _ca_bundle="$(GIGACHAT_CA_DEFAULT)"; \
		TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 \
		GIGACHAT_CA_BUNDLE="$$_ca_bundle" \
		$(PYTEST) -q tests/goldset.py tests/antipattern.py; \
	else \
		echo "goldset gate not wired yet — Day 1 PR #5 / Day 3 work."; \
		exit 1; \
	fi

.PHONY: goldset-strict
goldset-strict: ## Full catalog sweep (LIVE): strict tier — same 26-subject gate as goldset
	@if [ -f tests/goldset.py ] && [ -f tests/antipattern.py ]; then \
		_ca_bundle="$${GIGACHAT_CA_BUNDLE:-$(GIGACHAT_CA_DEFAULT)}"; \
		[ -f "$$_ca_bundle" ] || _ca_bundle="$(GIGACHAT_CA_DEFAULT)"; \
		TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 GOLDSET_TIER=strict \
		GIGACHAT_CA_BUNDLE="$$_ca_bundle" \
		$(PYTEST) -q tests/goldset.py tests/antipattern.py; \
	else \
		echo "goldset gate not wired yet — Day 1 PR #5 / Day 3 work."; \
		exit 1; \
	fi

.PHONY: goldset-smoke
goldset-smoke: ## Goldset SMOKE on FAKE: replays cassettes only (NOT a quality gate)
	@if [ ! -f tests/goldset.py ] || [ ! -f tests/antipattern.py ]; then \
		echo "goldset gate not wired yet — Day 1 PR #5 / Day 3 work."; \
		exit 1; \
	fi
	@GOLDSET_TIER=smoke LLM_BACKEND=fake $(PYTEST) -v tests/goldset.py tests/antipattern.py | tee /tmp/teacherflow-goldset-smoke.log; rc=$${PIPESTATUS[0]}; \
		summary=$$(grep -E '^=+ .+ in [0-9.]+s =+$$' /tmp/teacherflow-goldset-smoke.log | tail -n 1); \
		echo ""; \
		echo "── Goldset smoke summary (LLM_BACKEND=fake) ─────────────────────"; \
		echo "  pytest: $$summary"; \
		echo ""; \
		echo "  This is a SMOKE test of the methodology wiring on whatever"; \
		echo "  cassettes are checked in (tier=smoke: one per method_family)."; \
		echo "  It is NOT the quality"; \
		echo "  gate. Skipped tests = no cassette, NOT a pass."; \
		echo ""; \
		echo "  Authoritative gate (pass-rate ≥80%, reject-rate ≥80%):"; \
		echo "    make goldset        # requires LLM_BACKEND=gigachat + key"; \
		echo "─────────────────────────────────────────────────────────────────"; \
		exit $$rc

.PHONY: goldset-fake
goldset-fake: ## DEPRECATED — alias of goldset-smoke (kept for muscle memory)
	@echo "[deprecated] 'make goldset-fake' has been renamed to 'make goldset-smoke'."
	@echo "[deprecated] The new name makes it clear this is a wiring smoke, not a quality gate."
	@$(MAKE) -s goldset-smoke

.PHONY: eval-prompt
eval-prompt: ## Inner-loop: one prompt × one fixture. Vars: PROMPT=analyzer FIXTURE=m01
	$(PYTHON) scripts/eval_prompt.py --prompt $(PROMPT) --fixture $(FIXTURE)

.PHONY: benchmark-pipeline
benchmark-pipeline: ## Wall-clock + LLM metrics on goldset YAMLs (LLM_BACKEND=fake default)
	@LLM_BACKEND=$${LLM_BACKEND:-fake} $(PYTHON) scripts/benchmark_pipeline.py $(ARGS)


## ------------------------------------------------------------------ ##
##  Ops / sanity                                                       ##
## ------------------------------------------------------------------ ##

.PHONY: smoke-classes
smoke-classes: ## Integration smoke: classes + assign + share (fake LLM, no network)
	RATE_LIMIT_ENABLED=false LLM_BACKEND=fake $(PYTEST) -q \
		tests/integration/test_share.py \
		tests/integration/test_classes.py \
		tests/integration/test_assignments.py \
		tests/unit/test_assign_algorithm.py \
		tests/unit/test_assignment_export_payload.py \
		tests/unit/test_roster_import.py \
		tests/unit/test_share_routes.py \
		-m "not slow"

.PHONY: smoke
smoke: ## Hit /healthz + /readyz on the running stack. Vars: API_URL=http://localhost:8000
	$(PYTHON) scripts/smoke.py

.PHONY: smoke-e2e
smoke-e2e: ## Smoke + MVP flow: signup -> task -> generate -> export PDF
	$(PYTHON) scripts/smoke.py --e2e

.PHONY: smoke-deploy
smoke-deploy: ## Smoke against production API. Vars: API_URL=https://api.teacherflow.ru WEB_URL=...
	API_URL=$${API_URL:-https://api.teacherflow.ru} \
	WEB_URL=$${WEB_URL:-https://teacherflow.ru} \
	$(PYTHON) scripts/smoke.py --web-url "$${WEB_URL:-https://teacherflow.ru}"

.PHONY: rollout-check
rollout-check: ## Subject flags from /config/public + fast rollout tests (no live goldset)
	$(PYTHON) scripts/rollout_check.py

.PHONY: prod-up
prod-up: ## Production stack (pet-server / jwilder proxy). Requires .env + external proxy network
	docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build

.PHONY: prod-down
prod-down: ## Stop production compose stack
	docker compose -f infra/docker-compose.prod.yml --env-file .env down

.PHONY: lint
lint: ## Ruff check (lint + format check) over apps/ scripts/ tests/
	@if $(PYTHON) -c "import ruff" 2>/dev/null; then \
		$(PYTHON) -m ruff check apps scripts tests; \
	else \
		echo "ruff not installed; run \`make install\` first."; \
		exit 1; \
	fi

.PHONY: clean
clean: ## Remove caches, build artefacts (does not touch .env or data)
	rm -rf .pytest_cache .mypy_cache .ruff_cache build dist *.egg-info
	find . -type d -name __pycache__ -not -path "./.venv/*" -exec rm -rf {} +


## ------------------------------------------------------------------ ##
##  Help center PDF                                                    ##
## ------------------------------------------------------------------ ##

.PHONY: help-pdf
help-pdf: ## Build apps/web/public/help/teacherflow-help.pdf (WeasyPrint)
	$(PYTHON) scripts/build_help_pdf.py

## ------------------------------------------------------------------ ##
##  Help                                                               ##
## ------------------------------------------------------------------ ##

.PHONY: help
help: ## Show this help (parses double-hash annotations)
	@awk 'BEGIN {FS = ":.*?## "} \
	      /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' \
	     $(MAKEFILE_LIST) | sort
