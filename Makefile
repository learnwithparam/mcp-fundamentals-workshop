.PHONY: help setup install test check verify \
	run-tool-use-arxiv run-tool-use-wiki run-inspect-server run-client-basics \
	run-server-wiki-http run-client-single run-server-wiki-full-http run-client-multi \
	build up down logs clean

.DEFAULT_GOAL := help
INSPECTOR := @modelcontextprotocol/inspector@2.15.0

help: ## Show every target
	@echo "MCP Fundamentals Workshop"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-26s %s\n", $$1, $$2}'

setup: ## Make .env from env.example and install the packages
	@command -v uv >/dev/null 2>&1 || { echo "uv is missing. Install it: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
	@[ -f .env ] || { cp env.example .env; echo "Made .env. Paste your ANTHROPIC_API_KEY into it."; }
	@uv sync
	@echo "Ready."

install: ## Install the packages
	@uv sync

test: ## Offline tests: fake model, fake Wikipedia and arXiv
	@uv run python tests.py

check: ## Offline gate: plain English, one model file, a README that matches
	@uv run python scripts/check.py

verify: ## The paid proof: run every step on a real model
	@uv run python scripts/verify.py

run-tool-use-arxiv: ## Step 04: tool use by hand, arXiv
	@uv run streamlit run 04-tool-use-arxiv.py

run-tool-use-wiki: ## Step 05: tool use by hand, Wikipedia
	@uv run streamlit run 05-tool-use-wikipedia.py

run-inspect-server: ## Step 06: list the tools of your server with the MCP Inspector
	@npx -y $(INSPECTOR) --cli uv run python 06-build-mcp-server.py --method tools/list

run-client-basics: ## Step 07: a client with no model, over stdio
	@uv run python 07-mcp-client-basics.py

run-server-wiki-http: ## Step 08: serve step 06 over Streamable HTTP on port 8000
	@uv run python 06-build-mcp-server.py --http

run-client-single: ## Step 08: chat app for one server (start run-server-wiki-http first)
	@uv run streamlit run 08-mcp-client-single.py

run-server-wiki-full-http: ## Steps 10 and 11: serve the full Wikipedia server on port 8000
	@uv run python servers/wikipedia-server-full.py --http

run-client-multi: ## Step 10: chat app for many servers (start run-server-wiki-full-http first)
	@uv run streamlit run 10-mcp-client-multi.py

build: ## Build the Docker image
	docker compose build

up: ## Run step 08 and its server in Docker on port 8501
	docker compose up -d

down: ## Stop the container
	docker compose down

logs: ## Follow the container logs
	docker compose logs -f

clean: ## Remove saved papers, articles and caches
	rm -rf papers wiki_articles servers/papers servers/wiki_articles
	find . -name __pycache__ -not -path "./.venv/*" -prune -exec rm -rf {} +
