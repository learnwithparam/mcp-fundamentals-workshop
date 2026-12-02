"""
Step 06: Build your first MCP server.

In step 05 one Wikipedia tool needed a function, a hand-written schema, a map entry and a dispatcher.
Here it needs a function and one line: @mcp.tool(). The server builds the schema from the type hints
and the docstring, lists the tool for any client, and runs it when a client calls it.

Steps 07 and 08 connect to this exact file.

Run over stdio (a client starts it):   uv run python 06-build-mcp-server.py
Run over Streamable HTTP (port 8000):  uv run python 06-build-mcp-server.py --http
Look inside with the MCP Inspector:    make run-inspect-server
"""

import sys

from mcp.server.mcpserver import MCPServer

from servers import wikipedia_api

mcp = MCPServer("DevTools Assistant")


@mcp.tool()
def search_articles(topic: str, max_results: int = 5) -> list[str]:
    """Search Wikipedia and return the titles of the best matching articles."""
    return wikipedia_api.search(topic, max_results)


@mcp.tool()
def get_article_content(article_title: str) -> str:
    """Get the first part of a Wikipedia article."""
    found = wikipedia_api.page(article_title)
    if not found:
        return f"No article found with the title '{article_title}'."
    return found["text"][:2000]


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run("streamable-http")
    else:
        mcp.run("stdio")
