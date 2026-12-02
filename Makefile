TEST_DATABASE_URL ?= postgresql+asyncpg://postgres:postgres@localhost:5433/postgres

.PHONY: help
help: ## List the available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

# --- setup --------------------------------------------------------------------------------

.PHONY: init
init: ## Install dependencies
	uv sync
	pnpm --dir ui install

# --- static checks ------------------------------------------------------------------------

.PHONY: format
format: ## Format the Python code
	uv run ruff format .
	uv run ruff check --fix .

.PHONY: lint
lint: ## Check formatting and lint rules
	uv run ruff format --check .
	uv run ruff check .

.PHONY: typecheck
typecheck: ## Check the Python types
	uv run mypy

.PHONY: ui-check
ui-check: ## Check types and lint rules of the user interface
	pnpm --dir ui run check

.PHONY: check
check: lint typecheck ui-check ## Run all static checks

# --- tests --------------------------------------------------------------------------------

.PHONY: test
test: ## Run the tests that need no database
	uv run pytest

.PHONY: test-all
test-all: ## Run all tests, including migrations and storage against PostgreSQL
	docker compose up -d --wait postgres
	TEST_DATABASE_URL=$(TEST_DATABASE_URL) uv run pytest

# --- running ------------------------------------------------------------------------------

.PHONY: up
up: ## Build and start everything; the user interface is at http://localhost:8080
	docker compose up -d --build --wait

.PHONY: down
down: ## Stop everything and keep the data
	docker compose down

.PHONY: reset
reset: ## Stop everything and delete the data
	docker compose down -v

.PHONY: logs
logs: ## Follow the logs of all services
	docker compose logs -f

.PHONY: demo
demo: ## Run the scripted agent, for example: make demo customer=bernd provider=blau
	docker compose run --rm agent python -m customer_agent.scripted $(or $(customer),anna) $(provider)

.PHONY: agent-check
agent-check: ## Check how the language model handles free questions (needs "make up" and an API key)
	uv run python tools/evaluate_agent.py

.PHONY: ui-dev
ui-dev: ## Start the user interface with live reload at http://localhost:5173
	pnpm --dir ui run dev

# --- data ---------------------------------------------------------------------------------

# Migrations are numbered 0001, 0002, ...; each one touches exactly one table.
MIGRATIONS = $(words $(wildcard migrations/versions/*.py))
NEXT_MIGRATION = $(shell printf "%04d" $(shell expr $(MIGRATIONS) + 1))

.PHONY: migration
migration: ## Create the next migration, for example: make migration name="create mandates"
	uv run alembic revision --rev-id $(NEXT_MIGRATION) -m "$(name)"

.PHONY: prices
prices: ## Regenerate the price files from public chart data (needs network)
	uv run python tools/prepare_prices.py
