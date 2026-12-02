"""
Step 07: Your first MCP client.

No model yet.

The client starts the server from step 06 as a child process and talks to it over stdio.
It asks what the server offers, then calls two tools. Look at what is gone since step 05:
no schemas, no map of names to functions, no dispatcher. The server brings all of that.

Run: uv run python 07-mcp-client-basics.py
Point it at another server: uv run python 07-mcp-client-basics.py servers/wikipedia-server-full.py
"""

import asyncio
import sys

from mcp import Client, StdioServerParameters

server_file = sys.argv[1] if len(sys.argv) > 1 else "06-build-mcp-server.py"
server = StdioServerParameters(command=sys.executable, args=[server_file])


async def main() -> None:
    async with Client(server) as client:
        print(f"Connected to {server_file}\n")

        tools = (await client.list_tools()).tools
        print(f"Tools ({len(tools)}):")
        for tool in tools:
            print(f"  {tool.name}: {tool.description}")

        resources = (await client.list_resources()).resources
        templates = (await client.list_resource_templates()).resource_templates
        prompts = (await client.list_prompts()).prompts
        print(f"Resources ({len(resources) + len(templates)}):")
        for resource in resources:
            print(f"  {resource.uri}")
        for template in templates:
            print(f"  {template.uri_template}")
        print(f"Prompts ({len(prompts)}):")
        for prompt in prompts:
            print(f"  {prompt.name}")

        topic = "Model Context Protocol"
        print(f'\nCalling search_articles with topic "{topic}"')
        found = await client.call_tool("search_articles", {"topic": topic, "max_results": 3})
        if found.is_error:
            print(f"The tool failed: {found.content[0].text}")
            return
        titles = found.structured_content["result"]
        print(f"Titles: {titles}")

        if titles:
            print(f'\nCalling get_article_content with "{titles[0]}"')
            article = await client.call_tool("get_article_content", {"article_title": titles[0]})
            print(article.content[0].text[:500])


if __name__ == "__main__":
    asyncio.run(main())
