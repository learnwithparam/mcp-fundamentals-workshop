"""
Step 04: Tool use without MCP, the hard way.

You connect a model to arXiv by hand. Count the glue code as you read:
  1. The tool functions        (search_papers, extract_info)
  2. A JSON schema per tool    (TOOLS, written by hand)
  3. A name-to-function map    (FUNCTIONS)
  4. A dispatcher              (execute_tool)
  5. The tool-call loop        (answer)

Only part 1 is about arXiv. Parts 2 to 5 are the cost of wiring a model to your code.
Step 05 writes them all again for Wikipedia.

Run: make run-tool-use-arxiv
"""

import json
import os

import arxiv
import streamlit as st

import llm

PAPER_DIR = "papers"
MAX_TURNS = 6


def search_papers(topic: str, max_results: int = 5) -> list[str]:
    """Search arXiv for papers on a topic and save what you find."""
    search = arxiv.Search(query=topic, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance)
    papers = arxiv.Client().results(search)

    folder = os.path.join(PAPER_DIR, topic.lower().replace(" ", "_"))
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, "papers_info.json")
    try:
        with open(file_path) as file:
            papers_info = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        papers_info = {}

    paper_ids = []
    for paper in papers:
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


def extract_info(paper_id: str) -> str:
    """Look up a saved paper in every topic folder."""
    if os.path.isdir(PAPER_DIR):
        for topic in os.listdir(PAPER_DIR):
            file_path = os.path.join(PAPER_DIR, topic, "papers_info.json")
            if os.path.isfile(file_path):
                with open(file_path) as file:
                    papers_info = json.load(file)
                if paper_id in papers_info:
                    return json.dumps(papers_info[paper_id], indent=2)
    return f"There is no saved information about paper {paper_id}."


# Glue 1: a schema for each tool, written by hand. Rename a parameter above and you must fix it here too.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_papers",
            "description": "Search arXiv for papers on a topic and save what you find.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "The topic to search for"},
                    "max_results": {
                        "type": "integer",
                        "description": "How many papers to return",
                        "default": 5,
                    },
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_info",
            "description": "Look up a saved paper by its arXiv id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "paper_id": {"type": "string", "description": "The arXiv id of the paper"},
                },
                "required": ["paper_id"],
            },
        },
    },
]

# Glue 2: a map from each tool name to its function. Forget one and the call fails at run time.
FUNCTIONS = {
    "search_papers": search_papers,
    "extract_info": extract_info,
}


# Glue 3: run a tool and turn its result into text for the model.
def execute_tool(name: str, args: dict) -> str:
    result = FUNCTIONS[name](**args)
    if isinstance(result, list):
        return ", ".join(result)
    return str(result)


# Glue 4: the loop. Ask the model, run the tools it asks for, send back the results, repeat.
def answer(question: str) -> str:
    messages = [{"role": "user", "content": question}]
    for _ in range(MAX_TURNS):
        reply = llm.chat(messages=messages, tools=TOOLS)
        if not reply.tool_calls:
            return reply.text
        messages.append(reply.message)
        for call in reply.tool_calls:
            st.warning(f"Calling tool {call.name} with {call.args}", icon="🛠️")
            messages.append(llm.tool_result(call, execute_tool(call.name, call.args)))
    return f"Stopped after {MAX_TURNS} rounds of tool calls."


st.title("Tool use without MCP: arXiv search")
query = st.text_input("Ask about research papers", "Find two papers about the Model Context Protocol")
if st.button("Submit") and query:
    st.write(answer(query))
