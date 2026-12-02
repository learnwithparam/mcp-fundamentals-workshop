"""
Step 05: Tool use without MCP, again for Wikipedia.

The same pain, a different API.

This is step 04 again, with Wikipedia in place of arXiv. Look for the same four kinds of glue:
TOOLS, FUNCTIONS, execute_tool and answer. The dispatcher and the loop are copied from step 04.
Find a bug in one and you must fix it in both. Now picture ten data sources and three apps.

Run: make run-tool-use-wiki
"""

import json
import os

import streamlit as st

import llm
from servers import wikipedia_api

WIKI_DIR = "wiki_articles"
MAX_TURNS = 6


def search_articles(topic: str, max_results: int = 5) -> list[str]:
    """Search Wikipedia for articles on a topic and save what you find."""
    folder = os.path.join(WIKI_DIR, topic.lower().replace(" ", "_"))
    os.makedirs(folder, exist_ok=True)
    articles_info = {}
    for title in wikipedia_api.search(topic, max_results):
        found = wikipedia_api.page(title)
        if found:
            articles_info[title] = {"title": found["title"], "summary": found["summary"], "url": found["url"]}
    with open(os.path.join(folder, "articles_info.json"), "w") as file:
        json.dump(articles_info, file, indent=2)
    return list(articles_info)


def extract_info(article_title: str) -> str:
    """Look up a saved article in every topic folder."""
    if os.path.isdir(WIKI_DIR):
        for topic in os.listdir(WIKI_DIR):
            file_path = os.path.join(WIKI_DIR, topic, "articles_info.json")
            if os.path.isfile(file_path):
                with open(file_path) as file:
                    articles_info = json.load(file)
                if article_title in articles_info:
                    return json.dumps(articles_info[article_title], indent=2)
    return f"There is no saved information about the article '{article_title}'."


def get_article_content(article_title: str) -> str:
    """Get the first part of a Wikipedia article."""
    found = wikipedia_api.page(article_title)
    if not found:
        return f"No article found with the title '{article_title}'."
    return found["text"][:2000]


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_articles",
            "description": "Search Wikipedia for articles on a topic and save what you find.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "The topic to search for"},
                    "max_results": {
                        "type": "integer",
                        "description": "How many articles to return",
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
            "description": "Look up a saved article by its title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "article_title": {"type": "string", "description": "The title of the article"},
                },
                "required": ["article_title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_article_content",
            "description": "Get the first part of a Wikipedia article.",
            "parameters": {
                "type": "object",
                "properties": {
                    "article_title": {"type": "string", "description": "The title of the article"},
                },
                "required": ["article_title"],
            },
        },
    },
]

FUNCTIONS = {
    "search_articles": search_articles,
    "extract_info": extract_info,
    "get_article_content": get_article_content,
}


def execute_tool(name: str, args: dict) -> str:
    result = FUNCTIONS[name](**args)
    if isinstance(result, list):
        return ", ".join(result)
    return str(result)


def answer(question: str) -> str:
    messages = [{"role": "user", "content": question}]
    for _ in range(MAX_TURNS):
        reply = llm.chat(messages=messages, tools=TOOLS)
        if not reply.tool_calls:
            return reply.text
        messages.append(reply.message)
        for call in reply.tool_calls:
            with st.expander(f"🛠️ {call.name}"):
                st.json(call.args)
                result = execute_tool(call.name, call.args)
                st.markdown(result)
            messages.append(llm.tool_result(call, result))
    return f"Stopped after {MAX_TURNS} rounds of tool calls."


st.title("Tool use without MCP: Wikipedia search")
if "history" not in st.session_state:
    st.session_state.history = []
for role, text in st.session_state.history:
    st.chat_message(role).write(text)

if query := st.chat_input("Ask about any topic"):
    st.chat_message("user").write(query)
    with st.chat_message("assistant"):
        reply = answer(query)
        st.write(reply)
    st.session_state.history += [("user", query), ("assistant", reply)]
