"""
The arXiv MCP server.

The same two tools as step 04, but @mcp.tool() does the schemas, the discovery and the calls.

Run over stdio (a client starts it): uv run python servers/arxiv-server.py
"""

import json
import os

import arxiv
from mcp.server.mcpserver import MCPServer

PAPER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "papers")

mcp = MCPServer("arXiv")


@mcp.tool()
def search_papers(topic: str, max_results: int = 5) -> list[str]:
    """Search arXiv for papers on a topic, save what you find, and return the paper ids."""
    search = arxiv.Search(query=topic, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance)
    folder = os.path.join(PAPER_DIR, topic.lower().replace(" ", "_"))
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, "papers_info.json")
    try:
        with open(file_path) as file:
            papers_info = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        papers_info = {}

    paper_ids = []
    for paper in arxiv.Client().results(search):
        paper_ids.append(paper.get_short_id())
        papers_info[paper.get_short_id()] = {
            "title": paper.title,
            "authors": [author.name for author in paper.authors],
            "summary": paper.summary,
            "pdf_url": paper.pdf_url,
            "published": str(paper.published.date()),
        }
    with open(file_path, "w") as file:
        json.dump(papers_info, file, indent=2)
    return paper_ids


@mcp.tool()
def extract_info(paper_id: str) -> str:
    """Look up a saved paper by its arXiv id."""
    if os.path.isdir(PAPER_DIR):
        for topic in os.listdir(PAPER_DIR):
            file_path = os.path.join(PAPER_DIR, topic, "papers_info.json")
            if os.path.isfile(file_path):
                with open(file_path) as file:
                    papers_info = json.load(file)
                if paper_id in papers_info:
                    return json.dumps(papers_info[paper_id], indent=2)
    return f"There is no saved information about paper {paper_id}."


if __name__ == "__main__":
    mcp.run("stdio")
