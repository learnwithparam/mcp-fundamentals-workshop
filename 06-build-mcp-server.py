"""
Step 06 — Build Your First MCP Server

This is the pivotal step in the workshop. In steps 04-05, you saw the pain of
manual tool integration. Now you'll build an MCP server from scratch and see
how little code it actually takes.

We'll build a Wikipedia MCP server step by step:
  1. Create an empty FastMCP server
  2. Add your first tool (@mcp.tool)
  3. Add a second tool
  4. Test it with MCP Inspector or step 07's client

By the end, you'll understand what @mcp.tool() actually does and why it
eliminates all the boilerplate from steps 04-05.

Usage:
    uv run python 06-build-mcp-server.py

To test with MCP Inspector:
    npx @modelcontextprotocol/inspector uv run python 06-build-mcp-server.py
"""

# =============================================================================
# STEP 1: Create an empty MCP server
# =============================================================================
#
# FastMCP is the high-level Python SDK for building MCP servers.
# One import, one line — you have a server.

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("DevTools Assistant")

# That's it! This server can already run. It just doesn't do anything yet.
# If you ran it now, an MCP client could connect and would see: 0 tools,
# 0 resources, 0 prompts.


# =============================================================================
# STEP 2: Add your first tool
# =============================================================================
#
# Remember step 05? To add a Wikipedia search tool, you needed:
#   - The function itself (~30 lines)
#   - A JSON schema definition (~20 lines)
#   - A name-to-function mapping dictionary
#   - An execute_tool() dispatcher
#
# With MCP, you just add @mcp.tool() above your function.
# The decorator does everything else:
#   - Generates the JSON schema from your type hints and docstring
#   - Registers the function for discovery (list_tools)
#   - Handles execution when a client calls it (call_tool)

import wikipedia
from typing import List


@mcp.tool()
def search_articles(topic: str, max_results: int = 5) -> List[str]:
    """
    Search for articles on Wikipedia based on a topic.

    Args:
        topic: The topic to search for
        max_results: Maximum number of results to retrieve (default: 5)

    Returns:
        List of article titles found in the search
    """
    search_results = wikipedia.search(topic, results=max_results)

    article_titles = []
    for title in search_results:
        article_titles.append(title)

    return article_titles


# That's one tool done. Compare this with 05-tool-use-wikipedia.py:
#
#   Step 05 (manual):
#     - search_articles function: ~35 lines
#     - Tool schema (JSON):       ~20 lines
#     - mapping_tool_function:     1 entry
#     - execute_tool():            ~15 lines (shared)
#     Total boilerplate:           ~70 lines of glue code
#
#   Step 06 (MCP):
#     - search_articles function: ~15 lines
#     - @mcp.tool() decorator:    1 line
#     Total boilerplate:           0 lines of glue code
#
# The decorator reads your type hints (topic: str, max_results: int = 5)
# and your docstring to auto-generate the exact same JSON schema that you
# wrote by hand in step 05. Try running `list_tools` on this server —
# you'll see the schema matches.


# =============================================================================
# STEP 3: Add a second tool
# =============================================================================
#
# Adding another tool is just... writing another function with the decorator.
# No schema to update, no mapping dictionary to extend, no dispatcher to modify.

@mcp.tool()
def get_article_content(article_title: str) -> str:
    """
    Get the full content of a Wikipedia article.

    Args:
        article_title: The title of the article to retrieve

    Returns:
        String with article content if found, error message if not found
    """
    try:
        page = wikipedia.page(article_title)
        return page.content[:2000] + "..." if len(page.content) > 2000 else page.content
    except wikipedia.exceptions.DisambiguationError as e:
        return f"Disambiguation error: '{article_title}' may refer to multiple articles. Options: {', '.join(e.options[:5])}"
    except wikipedia.exceptions.PageError:
        return f"Page error: No article found with title '{article_title}'"
    except Exception as e:
        return f"Error retrieving article: {str(e)}"


# Now we have 2 tools. An MCP client connecting to this server will
# automatically discover both. The LLM sees their names, descriptions,
# and parameter schemas — all generated from the code above.
#
# Want to add a third tool? Just write another function with @mcp.tool().
# Want to remove a tool? Delete the function. That's it.


# =============================================================================
# STEP 4: Run the server
# =============================================================================
#
# This starts the MCP server using STDIO transport (simplest for local dev).
# The server listens on stdin and writes to stdout using JSON-RPC.
#
# You can test this server in three ways:
#
#   1. MCP Inspector (visual tool explorer):
#      npx @modelcontextprotocol/inspector uv run python 06-build-mcp-server.py
#
#   2. Step 07's client (programmatic, CLI):
#      uv run python 07-mcp-client-basics.py
#      (update the server path in that file to point here)
#
#   3. Step 08's Streamlit client (full UI):
#      Change the server URL/command to point to this file

if __name__ == "__main__":
    mcp.run(transport='stdio')


# =============================================================================
# WHAT'S NEXT?
# =============================================================================
#
# You've built a working MCP server with 2 tools in about 40 lines of actual
# code (not counting comments). Compare that with the ~200+ lines in step 05
# that did the same thing but with manual wiring.
#
# Key takeaways:
#   - @mcp.tool() generates schemas from your type hints + docstring
#   - No manual JSON schema, no mapping dict, no dispatcher
#   - Adding/removing tools = adding/removing functions
#   - Transport is just a config choice (stdio, sse, streamable-http)
#
# Next steps:
#   - Step 07: Connect to this server with an MCP client (CLI)
#   - Step 08: Full Streamlit UI client
#   - Step 09: Add Resources and Prompts (see 09-resources-and-prompts.md)
#   - Step 10: Multi-server architecture
#
# To see a "full" server with Resources + Prompts added on top of these
# same tools, check: servers/wikipedia-server-full-stdio.py
