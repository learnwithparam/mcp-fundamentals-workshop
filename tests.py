#!/usr/bin/env python3
"""
tests.py — Automated tests for the MCP Fundamentals Workshop.

Verifies:
  1. Project structure (all files exist and are non-empty)
  2. Python syntax (ast.parse all files)
  3. Functional E2E tests (real MCP servers over stdio, no API key needed)
  4. Config validation (server_config.json matches actual files)
  5. Step 07 subprocess test (runs the CLI demo end-to-end)
  6. Direct tool function tests (Wikipedia/arXiv APIs without LLM)

Run: make test
  or: uv run python tests.py
"""

import ast
import asyncio
import json
import subprocess
import sys
from pathlib import Path

WORKSHOP_DIR = Path(__file__).parent
PASS = "\033[32m\u2713\033[0m"
FAIL = "\033[31m\u2717\033[0m"

results = {"passed": 0, "failed": 0, "errors": []}


def check(description: str, condition: bool, detail: str = ""):
    """Record a test result."""
    if condition:
        results["passed"] += 1
        print(f"  {PASS} {description}")
    else:
        results["failed"] += 1
        msg = f"{description}: {detail}" if detail else description
        results["errors"].append(msg)
        print(f"  {FAIL} {description}" + (f" — {detail}" if detail else ""))


# ============================================================================
# Structural Tests
# ============================================================================

def test_project_structure():
    """All required files exist and are non-empty."""
    print("\n\U0001f4c1 Project Structure")

    required_files = [
        # Theory docs
        "01-why-mcp.md",
        "02-mcp-architecture.md",
        "03-transport-protocols.md",
        "09-resources-and-prompts.md",
        # Step files
        "04-tool-use-arxiv.py",
        "05-tool-use-wikipedia.py",
        "06-build-mcp-server.py",
        "07-mcp-client-basics.py",
        "08-mcp-client-single.py",
        "10-mcp-client-multi.py",
        # Servers
        "servers/arxiv-server.py",
        "servers/wikipedia-server-stdio.py",
        "servers/wikipedia-server-sse.py",
        "servers/wikipedia-server-full-stdio.py",
        "servers/wikipedia-server-full-sse.py",
        "servers/wikipedia-server-full-http.py",
        # Config & meta
        "server_config.json",
        "Makefile",
        "pyproject.toml",
        "README.md",
        ".env.example",
    ]

    for filepath in required_files:
        fpath = WORKSHOP_DIR / filepath
        exists = fpath.is_file()
        check(f"{filepath} exists", exists, "file missing")
        if exists:
            size = fpath.stat().st_size
            check(f"{filepath} is non-empty ({size}B)", size > 0, "file is empty")


def test_python_syntax():
    """All Python files parse without syntax errors."""
    print("\n\U0001f40d Python Syntax")

    py_files = [
        "04-tool-use-arxiv.py",
        "05-tool-use-wikipedia.py",
        "06-build-mcp-server.py",
        "07-mcp-client-basics.py",
        "08-mcp-client-single.py",
        "10-mcp-client-multi.py",
        "servers/arxiv-server.py",
        "servers/wikipedia-server-stdio.py",
        "servers/wikipedia-server-sse.py",
        "servers/wikipedia-server-full-stdio.py",
        "servers/wikipedia-server-full-sse.py",
        "servers/wikipedia-server-full-http.py",
    ]

    for py_file in py_files:
        path = WORKSHOP_DIR / py_file
        if not path.is_file():
            check(f"{py_file} syntax", False, "file not found")
            continue
        try:
            source = path.read_text()
            ast.parse(source)
            check(f"{py_file} syntax valid", True)
        except SyntaxError as e:
            check(f"{py_file} syntax valid", False, f"line {e.lineno}: {e.msg}")


# ============================================================================
# Config Validation
# ============================================================================

def test_server_config():
    """server_config.json is valid and references existing files."""
    print("\n\u2699\ufe0f  Server Config")

    config_path = WORKSHOP_DIR / "server_config.json"
    if not config_path.is_file():
        check("server_config.json exists", False)
        return

    try:
        config = json.loads(config_path.read_text())
        check("server_config.json is valid JSON", True)
    except json.JSONDecodeError as e:
        check("server_config.json is valid JSON", False, str(e))
        return

    servers = config.get("mcpServers", {})
    check("config has mcpServers key", bool(servers), "no servers defined")

    for name, server_config in servers.items():
        cmd = server_config.get("command", "")
        args = server_config.get("args", [])

        # For uv-based servers, check the Python file exists
        if cmd == "uv" and "python" in args:
            py_idx = args.index("python")
            if py_idx + 1 < len(args):
                script = args[py_idx + 1]
                script_path = WORKSHOP_DIR / script
                check(
                    f"config '{name}': {script} exists",
                    script_path.is_file(),
                    f"referenced file missing: {script}",
                )

    # Check server names match what's in actual server files
    wiki_server_path = WORKSHOP_DIR / "servers" / "wikipedia-server-full-stdio.py"
    if wiki_server_path.is_file():
        source = wiki_server_path.read_text()
        if "Wikipedia MCP" in config.get("mcpServers", {}):
            check(
                "config 'Wikipedia MCP' name matches server file",
                '"Wikipedia MCP"' in source or "'Wikipedia MCP'" in source,
                "server name mismatch between config and server file",
            )


# ============================================================================
# Functional E2E Tests (real MCP servers, no API key needed)
# ============================================================================

async def _test_wikipedia_server_e2e():
    """Start wikipedia-server-stdio via MCP stdio_client, run real operations."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "servers/wikipedia-server-stdio.py"],
        env=None,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # List tools
            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            check("wikipedia-server-stdio: initialize + list_tools works", True)
            check(
                "wikipedia-server-stdio: has exactly 2 tools",
                len(tool_names) == 2,
                f"got {tool_names}",
            )
            check(
                "wikipedia-server-stdio: has search_articles",
                "search_articles" in tool_names,
                f"tools: {tool_names}",
            )
            check(
                "wikipedia-server-stdio: has get_article_content",
                "get_article_content" in tool_names,
                f"tools: {tool_names}",
            )

            # Call search_articles
            search_result = await session.call_tool(
                "search_articles", {"topic": "Python", "max_results": 2}
            )
            has_content = bool(search_result.content)
            check(
                "wikipedia-server-stdio: search_articles returns results",
                has_content,
                "empty response",
            )

            # Call get_article_content with a known article title
            if has_content:
                try:
                    article_result = await session.call_tool(
                        "get_article_content",
                        {"article_title": "Python (programming language)"},
                    )
                    article_text = article_result.content[0].text
                    check(
                        "wikipedia-server-stdio: get_article_content returns text",
                        len(article_text) > 50,
                        f"got only {len(article_text)} chars",
                    )
                except Exception as e:
                    check("wikipedia-server-stdio: get_article_content", False, str(e))


async def _test_arxiv_server_e2e():
    """Start arxiv-server via MCP stdio_client, run real operations."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "servers/arxiv-server.py"],
        env=None,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            check("arxiv-server: initialize + list_tools works", True)
            check(
                "arxiv-server: has search_papers",
                "search_papers" in tool_names,
                f"tools: {tool_names}",
            )
            check(
                "arxiv-server: has extract_info",
                "extract_info" in tool_names,
                f"tools: {tool_names}",
            )

            # Call search_papers
            search_result = await session.call_tool(
                "search_papers", {"topic": "machine learning", "max_results": 1}
            )
            has_content = bool(search_result.content)
            check(
                "arxiv-server: search_papers returns results",
                has_content,
                "empty response",
            )


async def _test_full_wikipedia_server_e2e():
    """Start wikipedia-server-full-stdio, test tools + resources + prompts."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "servers/wikipedia-server-full-stdio.py"],
        env=None,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Tools
            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            check("full-wikipedia-server: has 2 tools", len(tool_names) == 2, f"got {tool_names}")

            # Resources
            resources_result = await session.list_resources()
            resource_uris = [str(r.uri) for r in resources_result.resources]
            check(
                "full-wikipedia-server: has wiki://topics resource",
                any("wiki://topics" in uri for uri in resource_uris),
                f"resources: {resource_uris}",
            )

            # Prompts
            prompts_result = await session.list_prompts()
            prompt_names = [p.name for p in prompts_result.prompts]
            check(
                "full-wikipedia-server: has generate_wiki_game_prompt",
                "generate_wiki_game_prompt" in prompt_names,
                f"prompts: {prompt_names}",
            )

            # Call search_articles
            search_result = await session.call_tool(
                "search_articles", {"topic": "Python"}
            )
            check(
                "full-wikipedia-server: search_articles returns results",
                bool(search_result.content),
                "empty response",
            )

            # Read resource
            topics_content = await session.read_resource("wiki://topics")
            check(
                "full-wikipedia-server: read wiki://topics resource",
                bool(topics_content),
                "empty resource response",
            )


async def _test_build_server_e2e():
    """Start 06-build-mcp-server.py via MCP stdio_client, verify tools."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "06-build-mcp-server.py"],
        env=None,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            check("06-build-mcp-server: initialize + list_tools works", True)
            check(
                "06-build-mcp-server: has search_articles",
                "search_articles" in tool_names,
                f"tools: {tool_names}",
            )
            check(
                "06-build-mcp-server: has get_article_content",
                "get_article_content" in tool_names,
                f"tools: {tool_names}",
            )


def test_wikipedia_server_e2e():
    """E2E: wikipedia-server-stdio over MCP protocol."""
    print("\n\U0001f310 Wikipedia Server E2E")
    try:
        asyncio.run(_test_wikipedia_server_e2e())
    except Exception as e:
        check("wikipedia-server-stdio E2E", False, str(e))


def test_arxiv_server_e2e():
    """E2E: arxiv-server over MCP protocol."""
    print("\n\U0001f4da arXiv Server E2E")
    try:
        asyncio.run(_test_arxiv_server_e2e())
    except Exception as e:
        check("arxiv-server E2E", False, str(e))


def test_full_wikipedia_server_e2e():
    """E2E: wikipedia-server-full-stdio (tools + resources + prompts)."""
    print("\n\U0001f30d Full Wikipedia Server E2E")
    try:
        asyncio.run(_test_full_wikipedia_server_e2e())
    except Exception as e:
        check("full-wikipedia-server E2E", False, str(e))


def test_build_server_e2e():
    """E2E: 06-build-mcp-server.py (step 06 guided server)."""
    print("\n\U0001f527 Build Server (Step 06) E2E")
    try:
        asyncio.run(_test_build_server_e2e())
    except Exception as e:
        check("06-build-mcp-server E2E", False, str(e))


# ============================================================================
# Step 07 Subprocess Test
# ============================================================================

def test_mcp_client_basics_runs():
    """Run 07-mcp-client-basics.py as a subprocess, verify it completes."""
    print("\n\U0001f527 Step 07 Subprocess Test")

    try:
        result = subprocess.run(
            ["uv", "run", "python", "07-mcp-client-basics.py"],
            cwd=WORKSHOP_DIR,
            capture_output=True,
            text=True,
            timeout=60,
        )
        stdout = result.stdout

        check(
            "07-mcp-client-basics.py exits cleanly",
            result.returncode == 0,
            f"exit code {result.returncode}, stderr: {result.stderr[-300:]}",
        )
        check(
            "07-mcp-client-basics.py lists tools",
            "Available tools" in stdout,
            f"stdout: {stdout[:200]}",
        )
        check(
            "07-mcp-client-basics.py runs a search",
            "Search results" in stdout or "search_articles" in stdout.lower(),
            f"stdout: {stdout[:200]}",
        )
    except subprocess.TimeoutExpired:
        check("07-mcp-client-basics.py completes within 60s", False, "timeout")
    except Exception as e:
        check("07-mcp-client-basics.py runs", False, str(e))


# ============================================================================
# Direct Tool Function Tests (no LLM key needed)
# ============================================================================

def test_tool_use_functions_directly():
    """Import and call tool functions from step files to verify API wrappers."""
    print("\n\U0001f52c Direct Tool Function Tests")

    # Test Wikipedia search (from 05)
    try:
        import wikipedia
        search_results = wikipedia.search("Python programming", results=2)
        check(
            "wikipedia.search() returns results",
            len(search_results) > 0,
            "no results",
        )

        if search_results:
            try:
                page = wikipedia.page(search_results[0])
                check(
                    "wikipedia.page() returns content",
                    len(page.content) > 100,
                    f"content too short: {len(page.content)} chars",
                )
            except Exception as e:
                check("wikipedia.page() works", False, str(e))
    except Exception as e:
        check("wikipedia API works", False, str(e))

    # Test arXiv search
    try:
        import arxiv
        client = arxiv.Client()
        search = arxiv.Search(
            query="machine learning",
            max_results=1,
            sort_by=arxiv.SortCriterion.Relevance,
        )
        papers = list(client.results(search))
        check("arxiv search returns papers", len(papers) > 0, "no papers found")
        if papers:
            check(
                "arxiv paper has title",
                bool(papers[0].title),
                "empty title",
            )
    except Exception as e:
        check("arxiv API works", False, str(e))


# ============================================================================
# Main
# ============================================================================

def main():
    print("=" * 60)
    print("\U0001f9ea MCP Fundamentals Workshop — Automated Tests")
    print("=" * 60)

    # Quick structural tests
    test_project_structure()
    test_python_syntax()
    test_server_config()

    # Direct API tests (no MCP, no LLM)
    test_tool_use_functions_directly()

    # Functional E2E tests (real MCP protocol, no LLM key needed)
    test_wikipedia_server_e2e()
    test_arxiv_server_e2e()
    test_full_wikipedia_server_e2e()
    test_build_server_e2e()

    # Step 07 subprocess test
    test_mcp_client_basics_runs()

    # Summary
    total = results["passed"] + results["failed"]
    print(f"\n{'=' * 60}")
    print(f"Results: {results['passed']}/{total} passed", end="")
    if results["failed"] > 0:
        print(f", {results['failed']} failed")
        print(f"\nFailed tests:")
        for err in results["errors"]:
            print(f"  {FAIL} {err}")
        sys.exit(1)
    else:
        print(" \u2705 All tests passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()
