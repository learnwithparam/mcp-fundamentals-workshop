"""
The full Wikipedia MCP server: tools, resources and a prompt.

The two tools match step 06. The search tool also saves what it finds, so the resources have
something to show. See 09-resources-and-prompts.md.

Run over stdio (a client starts it):   uv run python servers/wikipedia-server-full.py
Run over Streamable HTTP (port 8000):  uv run python servers/wikipedia-server-full.py --http
"""

import json
import os
import sys

from mcp.server.mcpserver import MCPServer

import wikipedia_api

WIKI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiki_articles")

mcp = MCPServer("Wikipedia MCP")


def topic_folder(topic: str) -> str:
    return os.path.join(WIKI_DIR, topic.lower().replace(" ", "_"))


@mcp.tool()
def search_articles(topic: str, max_results: int = 5) -> list[str]:
    """Search Wikipedia, save a short note on each article found, and return the titles."""
    articles = {}
    for title in wikipedia_api.search(topic, max_results):
        found = wikipedia_api.page(title)
        if found:
            articles[found["title"]] = {
                "title": found["title"],
                "url": found["url"],
                "summary": found["summary"][:500],
            }
    os.makedirs(topic_folder(topic), exist_ok=True)
    with open(os.path.join(topic_folder(topic), "articles_info.json"), "w", encoding="utf-8") as file:
        json.dump(articles, file, indent=2, ensure_ascii=False)
    return list(articles)


@mcp.tool()
def get_article_content(article_title: str) -> str:
    """Get the first part of a Wikipedia article."""
    found = wikipedia_api.page(article_title)
    if not found:
        return f"No article found with the title '{article_title}'."
    return found["text"][:2000]


@mcp.resource("wiki://topics")
def get_available_topics() -> str:
    """The topics you have searched so far."""
    topics = sorted(os.listdir(WIKI_DIR)) if os.path.isdir(WIKI_DIR) else []
    if not topics:
        return "No topics yet. Search for articles first."
    lines = [f"- {topic.replace('_', ' ')}" for topic in topics]
    return "# Saved topics\n\n" + "\n".join(lines) + "\n\nRead wiki://<topic> to see the articles."


@mcp.resource("wiki://{topic}")
def get_topic_articles(topic: str) -> str:
    """The saved articles for one topic."""
    file_path = os.path.join(topic_folder(topic), "articles_info.json")
    if not os.path.exists(file_path):
        return f"No articles saved for '{topic}'. Search for it first."
    with open(file_path, encoding="utf-8") as file:
        articles = json.load(file)
    parts = [f"# Articles on {topic}"]
    for article in articles.values():
        parts.append(f"## {article['title']}\n{article['url']}\n\n{article['summary']}")
    return "\n\n".join(parts)


@mcp.prompt()
def generate_wiki_game_prompt(topic: str, difficulty: str = "medium") -> str:
    """A prompt that turns a Wikipedia topic into a small word game."""
    return f"""Make a "Hidden Word Wiki" game about '{topic}'.

1. Call search_articles with topic '{topic}' and max_results 3.
2. Call get_article_content on the most useful article.
3. Pick 5 to 8 key words from the article. Difficulty: {difficulty}.
   Easy means short common words. Hard means long technical words.
4. Write one HTML file with inline CSS and JavaScript and no outside libraries.
   Show each word as blanks, letter buttons, a hint from the article, a score,
   6 lives and a "New word" button. Credit Wikipedia at the bottom."""


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run("streamable-http")
    else:
        mcp.run("stdio")
