.PHONY: mapa deploy nuvem retomar sessoes help sync test lint format check web demo chat eval eval-report eval-conversa eval-variacao catalogo-fontes economia fronteira clean

help: ## Lists all available Makefile commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-10s\033[0m %s\n", $$1, $$2}'

sync: ## Installs runtime and dev dependencies using uv
	uv sync

test: ## Runs the offline test suite (recorded NASA responses, scripted LLMs)
	uv run pytest

lint: ## Checks code with ruff
	uv run ruff check .

format: ## Formats code with ruff
	uv run ruff format .

check: lint test ## Lint + tests

web: ## Opens the ADK Dev UI with the field_shift workflow
	uv run adk web $(if $(FIELD_SHIFT_SESSION_URI),--session_service_uri=$(FIELD_SHIFT_SESSION_URI)) src

demo: ## Runs the demo field (Lucas do Rio Verde, MT) end to end with Gemini
	@uv run python -m field_shift.cli

chat: ## Talks to the agent in the terminal (multi-turn, stored like adk web sessions)
	@uv run python -m field_shift.cli --chat

mapa: ## Opens a local page with the satellite map and the conversation with the agent
	@uv run python -m field_shift.map.server

deploy: ## Deploys the map and the conversation to Cloud Run (private; keys from .env to Secret Manager)
	@./deploy/cloud-run.sh

nuvem: ## Opens the Cloud Run service through an authenticated tunnel on http://127.0.0.1:8765
	@echo "Abra http://127.0.0.1:8765 (Ctrl-C fecha o túnel)"
	@gcloud run services proxy $${FIELD_SHIFT_SERVICE:-field-shift} --region $${FIELD_SHIFT_REGION:-southamerica-east1} --port 8765

retomar: ## Picks up the most recent conversation (terminal or adk web)
	@uv run python -m field_shift.cli --chat --resume

sessoes: ## Lists stored conversations
	@uv run python -m field_shift.cli --sessions

eval: eval-report eval-conversa ## Runs every adk eval set in evals/ with Gemini

eval-report: ## One-message cases: extracted profile + report quality (LLM judge)
	uv run --group eval adk eval src/field_shift evals/field_shift.evalset.json --config_file_path evals/eval_config.json --print_detailed_results

eval-conversa: ## Multi-turn cases: what the intake asks and the profile it settles on
	uv run --group eval adk eval src/field_shift evals/conversa.evalset.json --config_file_path evals/conversa_config.json --print_detailed_results

RUNS ?= 3
START := $(shell date +%s)

eval-variacao: ## Runs both eval sets RUNS times (default 3) and summarizes pass rates per case and rubric
	-uv run --group eval adk eval src/field_shift evals/field_shift.evalset.json --config_file_path evals/eval_config.json --num_runs $(RUNS)
	-uv run --group eval adk eval src/field_shift evals/conversa.evalset.json --config_file_path evals/conversa_config.json --num_runs $(RUNS)
	@uv run python -m field_shift.eval_runs --since $(START) src/field_shift/.adk/eval_history

catalogo-fontes: ## Rewrites docs/catalogo-fontes.md (which catalog values have a published source)
	uv run python -m field_shift.domain.catalog_sources

economia: ## Rebuilds domain/economics.yaml and municipal_prices.yaml from CONAB and IBGE
	uv run --group dados python -m field_shift.data.economics_build

fronteira: ## Rebuilds Brazil's border and states' outlines (domain/brazil_*.json) from IBGE
	uv run python -m field_shift.data.brazil_build

clean: ## Cleans caches
	rm -rf .ruff_cache .pytest_cache
	find . -type d -name '__pycache__' -not -path './.venv*' -exec rm -rf {} +
