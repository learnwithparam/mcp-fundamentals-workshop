"""
Step 07 — Your First MCP Client: The "Aha" Moment

This is where the relief kicks in. Compare with steps 04-05:
  - Step 04: ~40 lines of JSON schemas, hand-written
  - Step 05: ~57 lines of JSON schemas, hand-written AGAIN
  - Step 07: ZERO lines of schemas — the server provides them

This is a simple CLI demo (no Streamlit, no LLM). It connects to the
Wikipedia MCP server from step 06, discovers tools automatically, and
calls them — all through the protocol.

What disappeared:
  - No tool schema definitions (the server generates them)
  - No name-to-function mapping (the server routes calls)
  - No execute_tool() dispatcher (the protocol handles it)
  - No response normalization (the protocol formats results)

Usage:
    uv run python 07-mcp-client-basics.py
"""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# =============================================================================
# Connect to an MCP server via STDIO
#
# Compare this with step 05: there you imported wikipedia, wrote functions,
# defined schemas, built a mapping dict, and wrote a dispatcher.
# Here you just point at the server and connect.
# =============================================================================
server_params = StdioServerParameters(
    command="uv",  # Executable
    args=["run", "python", "servers/wikipedia-server-stdio.py"],  # Server command
    env=None,  # Optional environment variables
)


async def run():
    # Launch the server as a subprocess
    # read: stream the client reads messages from the server
    # write: stream the client writes messages to the server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the connection (1:1 connection with the server)
            await session.initialize()
            print("Connected to MCP server!\n")

            # List available tools — the server tells us what it can do
            tools_result = await session.list_tools()
            print(f"Available tools ({len(tools_result.tools)}):")
            for tool in tools_result.tools:
                print(f"  - {tool.name}: {tool.description}")
            print()

            # Call the search_articles tool
            topic = "Python programming"
            print(f'Searching Wikipedia for "{topic}"...')
            search_result = await session.call_tool("search_articles", arguments={
                "topic": topic,
                "max_results": 3,
            })
            print(f"Search results: {search_result.content}\n")

            # Call get_article_content with the first result
            if search_result.content:
                content_text = search_result.content[0].text
                # The server returns a JSON-serialized list of titles
                try:
                    titles = json.loads(content_text)
                except (json.JSONDecodeError, TypeError):
                    # Fallback: try ast.literal_eval for Python repr format
                    import ast
                    try:
                        titles = ast.literal_eval(content_text)
                    except (ValueError, SyntaxError):
                        titles = []

                if titles:
                    first_title = titles[0]
                    print(f'Fetching article: "{first_title}"...')
                    article_result = await session.call_tool(
                        "get_article_content",
                        arguments={"article_title": first_title},
                    )
                    # Show first 500 chars of the article
                    article_text = article_result.content[0].text
                    preview = article_text[:500] + "..." if len(article_text) > 500 else article_text
                    print(f"Article preview:\n{preview}")
                else:
                    print("Could not parse search results to fetch an article.")

            print("\nDone! MCP client basics complete.")


if __name__ == "__main__":
    asyncio.run(run())
