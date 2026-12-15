.PHONY: help sync test lint format check web demo eval clean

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
	uv run adk web src

demo: ## Runs the demo field (Lucas do Rio Verde, MT) end to end with Gemini
	@uv run python -m field_shift.cli

eval: ## Runs the adk eval cases in evals/ with Gemini (agent + LLM judge)
	uv run --group eval adk eval src/field_shift evals/field_shift.evalset.json --config_file_path evals/eval_config.json --print_detailed_results

clean: ## Cleans caches
	rm -rf .ruff_cache .pytest_cache
	find . -type d -name '__pycache__' -not -path './.venv*' -exec rm -rf {} +
