.PHONY: help setup install dev run clean build up down logs shell restart clean-all validate test

# Default target
.DEFAULT_GOAL := help

# Colors
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m

# Environment
VENV := .venv
UV := uv

help: ## Show this help
	@echo "$(BLUE)MCP Fundamentals Workshop$(NC)"
	@echo ""
	@echo "$(GREEN)Usage:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-25s$(NC) %s\n", $$1, $$2}'

# ============================================================================
# Setup & Installation
# ============================================================================

setup: ## Initial setup (create .env, install uv, create venv)
	@# 1. Create .env if missing
	@if [ ! -f .env ]; then \
		echo "$(BLUE)Creating .env file...$(NC)"; \
		cp .env.example .env; \
		echo "$(GREEN)✓ .env created$(NC)"; \
		echo "$(YELLOW)⚠ Edit .env and add your API key$(NC)"; \
	else \
		echo "$(YELLOW).env already exists$(NC)"; \
	fi

	@# 2. Check for uv
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "$(BLUE)Installing uv...$(NC)"; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	else \
		echo "$(GREEN)✓ uv is installed$(NC)"; \
	fi

	@# 3. Create venv and sync
	@echo "$(BLUE)Setting up virtual environment...$(NC)"
	@$(UV) sync
	@echo "$(GREEN)✓ Environment ready$(NC)"

install: ## Install dependencies
	@echo "$(BLUE)Syncing dependencies...$(NC)"
	@$(UV) sync
	@echo "$(GREEN)✓ Dependencies installed$(NC)"

# ============================================================================
# Running Servers
# ============================================================================

run-server-arxiv: ## Run arXiv MCP server (STDIO)
	@echo "$(BLUE)Starting arXiv MCP server...$(NC)"
	@$(UV) run python servers/arxiv-server.py

run-server-wiki-stdio: ## Run Wikipedia MCP server (STDIO)
	@echo "$(BLUE)Starting Wikipedia MCP server (STDIO)...$(NC)"
	@$(UV) run python servers/wikipedia-server-stdio.py

run-server-wiki-sse: ## Run Wikipedia MCP server (SSE on port 8000)
	@echo "$(BLUE)Starting Wikipedia MCP server (SSE) on port 8000...$(NC)"
	@$(UV) run python servers/wikipedia-server-sse.py

run-server-wiki-full-stdio: ## Run full Wikipedia MCP server (STDIO, with resources & prompts)
	@echo "$(BLUE)Starting full Wikipedia MCP server (STDIO)...$(NC)"
	@$(UV) run python servers/wikipedia-server-full-stdio.py

run-server-wiki-full-sse: ## Run full Wikipedia MCP server (SSE)
	@echo "$(BLUE)Starting full Wikipedia MCP server (SSE)...$(NC)"
	@$(UV) run python servers/wikipedia-server-full-sse.py

run-server-wiki-full-http: ## Run full Wikipedia MCP server (Streamable HTTP)
	@echo "$(BLUE)Starting full Wikipedia MCP server (Streamable HTTP) on port 8000...$(NC)"
	@$(UV) run python servers/wikipedia-server-full-http.py

# ============================================================================
# Running Demos & Clients
# ============================================================================

run-tool-use-arxiv: ## Step 04: Run manual arXiv tool-use demo
	@echo "$(BLUE)Starting arXiv tool-use demo...$(NC)"
	@$(UV) run streamlit run 04-tool-use-arxiv.py

run-tool-use-wiki: ## Step 05: Run manual Wikipedia tool-use demo
	@echo "$(BLUE)Starting Wikipedia tool-use demo...$(NC)"
	@$(UV) run streamlit run 05-tool-use-wikipedia.py

run-build-server: ## Step 06: Run the build-your-own MCP server
	@echo "$(BLUE)Starting build-your-own MCP server (STDIO)...$(NC)"
	@$(UV) run python 06-build-mcp-server.py

run-client-basics: ## Step 07: Run CLI MCP client basics
	@echo "$(BLUE)Starting MCP client basics (CLI)...$(NC)"
	@$(UV) run python 07-mcp-client-basics.py

run-client-single: ## Step 08: Run single-server MCP client (needs wiki SSE server)
	@echo "$(BLUE)Starting single-server MCP client...$(NC)"
	@$(UV) run streamlit run 08-mcp-client-single.py

run-client-multi: ## Step 10: Run multi-server MCP client
	@echo "$(BLUE)Starting multi-server MCP client...$(NC)"
	@$(UV) run streamlit run 10-mcp-client-multi.py

# ============================================================================
# Docker
# ============================================================================

build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	docker compose build
	@echo "$(GREEN)✓ Built$(NC)"

up: ## Start all containers
	@echo "$(BLUE)Starting containers...$(NC)"
	docker compose up -d
	@echo "$(GREEN)✓ Running$(NC)"

down: ## Stop all containers
	@echo "$(BLUE)Stopping containers...$(NC)"
	docker compose down
	@echo "$(GREEN)✓ Stopped$(NC)"

logs: ## View container logs
	docker compose logs -f

shell: ## Open shell in container
	docker compose exec app /bin/bash

restart: down up ## Restart containers

# ============================================================================
# Testing
# ============================================================================

validate: ## Validate all Python files (syntax + imports)
	@echo "$(BLUE)Validating Python files...$(NC)"
	@$(UV) run python -c "\
import py_compile, sys, os; \
files = [f for f in os.listdir('.') if f.endswith('.py')] + \
        ['servers/' + f for f in os.listdir('servers') if f.endswith('.py')]; \
errors = []; \
[errors.append(f) or print(f'  ❌ {f}') if not (lambda f: (py_compile.compile(f, doraise=True), print(f'  ✅ {f}'))[0])(f) else None for f in files]; \
print(); \
sys.exit(1) if errors else print('$(GREEN)✓ All Python files valid$(NC)') \
" 2>&1 || (echo "$(RED)Validation failed$(NC)" && exit 1)
	@echo "$(BLUE)Validating imports...$(NC)"
	@$(UV) run python -c "\
import litellm, streamlit, wikipedia, arxiv; \
from mcp import ClientSession; \
from mcp.server.fastmcp import FastMCP; \
from dotenv import load_dotenv; \
print('$(GREEN)✓ All imports valid$(NC)') \
"
	@echo "$(BLUE)Validating JSON config...$(NC)"
	@$(UV) run python -c "import json; json.load(open('server_config.json')); print('$(GREEN)✓ server_config.json valid$(NC)')"

test: ## Run full test suite (structural + E2E)
	@echo "$(BLUE)Running full test suite...$(NC)"
	@$(UV) run python tests.py

# ============================================================================
# Cleanup
# ============================================================================

clean: ## Remove venv, cache, and temp files
	@echo "$(BLUE)Cleaning...$(NC)"
	rm -rf $(VENV)
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@$(UV) cache clean
	@echo "$(GREEN)✓ Cleaned$(NC)"

clean-all: clean down ## Clean everything including Docker
	docker compose down -v
	rm -rf papers/ wiki_articles/
	@echo "$(GREEN)✓ Everything cleaned$(NC)"
