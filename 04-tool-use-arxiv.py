"""
Step 04 — Tool Use WITHOUT MCP: The Pain of Manual Integration

This is intentionally painful. We're building an arXiv paper search tool
the traditional way — manually defining schemas, mapping functions, and
wiring execution. Pay attention to all the boilerplate. In step 06, you'll
see how MCP eliminates every bit of it.

BOILERPLATE SCORECARD (count as you read):
  [ ] Tool function definitions    — lines 23-106    (~84 lines)
  [ ] JSON schema for each tool    — lines 109-149   (~40 lines)
  [ ] Name-to-function mapping     — lines 153-156   (~4 lines)
  [ ] Tool execution dispatcher    — lines 158-175   (~18 lines)
  [ ] LLM tool-call loop           — lines 186-231   (~46 lines)
  ─────────────────────────────────────────────────────────────
  Total glue code: ~108 lines that have NOTHING to do with arXiv.
  They're just the cost of connecting an LLM to your functions.

After this step, try step 05 (Wikipedia) — you'll write the same
boilerplate again for a different API. That's the M×N problem in action.

Usage:
    make run-tool-use-arxiv
    # or: uv run streamlit run 04-tool-use-arxiv.py
"""

import streamlit as st
import os
import json
import arxiv
from typing import List
from dotenv import load_dotenv
import litellm


# constants
PAPER_DIR = "papers"

# Tool Functions
def search_papers(topic: str, max_results: int = 5) -> List[str]:
    """
    Search for papers on arXiv based on a topic and store their information.
    
    Args:
        topic: The topic to search for
        max_results: Maximum number of results to retrieve (default: 5)
        
    Returns:
        List of paper IDs found in the search
    """
    
    # Use arxiv to find the papers 
    client = arxiv.Client()

    # Search for the most relevant articles matching the queried topic
    search = arxiv.Search(
        query = topic,
        max_results = max_results,
        sort_by = arxiv.SortCriterion.Relevance
    )

    papers = client.results(search)
    
    # Create directory for this topic
    path = os.path.join(PAPER_DIR, topic.lower().replace(" ", "_"))
    os.makedirs(path, exist_ok=True)
    
    file_path = os.path.join(path, "papers_info.json")

    # Try to load existing papers info
    try:
        with open(file_path, "r") as json_file:
            papers_info = json.load(json_file)
    except (FileNotFoundError, json.JSONDecodeError):
        papers_info = {}

    # Process each paper and add to papers_info  
    paper_ids = []
    for paper in papers:
        paper_ids.append(paper.get_short_id())
        paper_info = {
            'title': paper.title,
            'authors': [author.name for author in paper.authors],
            'summary': paper.summary,
            'pdf_url': paper.pdf_url,
            'published': str(paper.published.date())
        }
        papers_info[paper.get_short_id()] = paper_info
    
    # Save updated papers_info to json file
    with open(file_path, "w") as json_file:
        json.dump(papers_info, json_file, indent=2)
    
    print(f"Results are saved in: {file_path}")
    
    return paper_ids

def extract_info(paper_id: str) -> str:
    """
    Search for information about a specific paper across all topic directories.
    
    Args:
        paper_id: The ID of the paper to look for
        
    Returns:
        JSON string with paper information if found, error message if not found
    """
 
    for item in os.listdir(PAPER_DIR):
        item_path = os.path.join(PAPER_DIR, item)
        if os.path.isdir(item_path):
            file_path = os.path.join(item_path, "papers_info.json")
            if os.path.isfile(file_path):
                try:
                    with open(file_path, "r") as json_file:
                        papers_info = json.load(json_file)
                        if paper_id in papers_info:
                            return json.dumps(papers_info[paper_id], indent=2)
                except (FileNotFoundError, json.JSONDecodeError) as e:
                    print(f"Error reading {file_path}: {str(e)}")
                    continue
    
    return f"There's no saved information related to paper {paper_id}."

# =============================================================================
# BOILERPLATE #1: Tool Schemas (JSON, written by hand)
#
# You have to manually describe every function's parameters as JSON schema.
# If you rename a parameter, add a new one, or change a type — you must
# update this schema too. It's ~40 lines that duplicate information already
# in your function signatures and docstrings above.
#
# In step 06, @mcp.tool() generates this automatically from type hints.
# =============================================================================
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_papers",
            "description": "Search for papers on arXiv based on a topic and store their information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "The topic to search for"
                    }, 
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to retrieve",
                        "default": 5
                    }
                },
                "required": ["topic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "extract_info",
            "description": "Search for information about a specific paper across all topic directories.",
            "parameters": {
                "type": "object",
                "properties": {
                    "paper_id": {
                        "type": "string",
                        "description": "The ID of the paper to look for"
                    }
                },
                "required": ["paper_id"]
            }
        }
    }
]

# =============================================================================
# BOILERPLATE #2: Name-to-Function Mapping
#
# Every tool needs an entry here. Forget one? Runtime error.
# Typo in the name? Runtime error. This is what MCP auto-generates.
# =============================================================================
mapping_tool_function = {
    "search_papers": search_papers,
    "extract_info": extract_info
}

# =============================================================================
# BOILERPLATE #3: Tool Execution Dispatcher
#
# Routes tool calls to functions and normalizes return types.
# Every app that uses tools needs this exact same pattern.
# =============================================================================
def execute_tool(tool_name, tool_args):

    result = mapping_tool_function[tool_name](**tool_args)

    if result is None:
        result = "The operation completed but didn't return any results."
        
    elif isinstance(result, list):
        result = ', '.join(result)
        
    elif isinstance(result, dict):
        # Convert dictionaries to formatted JSON strings
        result = json.dumps(result, indent=2)
    
    else:
        # For any other type, convert using str()
        result = str(result)
    return result



# Load environment variables
load_dotenv()

# Get model from environment
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gemini/gemini-2.5-flash")

# Define the chat function
def process_query(query):
    messages = [{'role': 'user', 'content': query}]
    response = litellm.completion(
        model=DEFAULT_MODEL,
        messages=messages,
        tools=tools,
        max_tokens=2024,
    )
    still_processing = True
    while still_processing:
        choice = response.choices[0]
        message = choice.message

        # If there are no tool calls, we're done
        if not message.tool_calls:
            if message.content:
                st.write(message.content)
            still_processing = False
        else:
            # Add assistant message with tool calls
            messages.append(message)

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                st.warning(f"Calling tool {tool_name} with args {tool_args}", icon="🛠️")

                result = execute_tool(tool_name, tool_args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

            response = litellm.completion(
                model=DEFAULT_MODEL,
                messages=messages,
                tools=tools,
                max_tokens=2024,
            )

            # Check if final response is just text
            if not response.choices[0].message.tool_calls:
                if response.choices[0].message.content:
                    st.write(response.choices[0].message.content)
                still_processing = False

# Streamlit app
st.title("Tool Use Demo: arXiv Paper Search")

st.write("Type your queries below:")

query = st.text_input("Query")

if st.button("Submit"):
    if query:
        process_query(query)
    else:
        st.write("Please enter a query.")
