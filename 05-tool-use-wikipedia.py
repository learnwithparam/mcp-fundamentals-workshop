"""
Step 05 — Tool Use WITHOUT MCP: Same Pain, Different API

Deja vu? This is step 04 all over again, but with Wikipedia instead of arXiv.
That's exactly the point — this is the M×N problem happening in real time.

SAME BOILERPLATE, DIFFERENT API:
  [ ] Tool function definitions    — lines ~22-133   (3 functions this time!)
  [ ] JSON schema for each tool    — lines ~136-193  (~57 lines, even more than step 04)
  [ ] Name-to-function mapping     — lines ~196-200  (now 3 entries)
  [ ] Tool execution dispatcher    — lines ~202-219  (identical to step 04!)
  [ ] LLM tool-call loop           — lines ~228-308  (identical to step 04!)

Notice: the dispatcher and LLM loop are COPY-PASTED from step 04. If you
found a bug in execute_tool(), you'd need to fix it in both files. Now
imagine 5 integrations, or 10. This is why MCP exists.

After this step, move to step 06 where you BUILD an MCP server and see
all this boilerplate disappear.

Usage:
    make run-tool-use-wiki
    # or: uv run streamlit run 05-tool-use-wikipedia.py
"""

import streamlit as st
import os
import json
import wikipedia
from typing import List
from dotenv import load_dotenv
import litellm

# constants
WIKI_DIR = "wiki_articles"

# Tool Functions
def search_articles(topic: str, max_results: int = 5) -> List[str]:
    """
    Search for articles on Wikipedia based on a topic and store their information.
    
    Args:
        topic: The topic to search for
        max_results: Maximum number of results to retrieve (default: 5)
        
    Returns:
        List of article titles found in the search
    """
    
    # Use Wikipedia to find articles
    search_results = wikipedia.search(topic, results=max_results)
    
    # Create directory for this topic
    path = os.path.join(WIKI_DIR, topic.lower().replace(" ", "_"))
    os.makedirs(path, exist_ok=True)
    
    file_path = os.path.join(path, "articles_info.json")

    # Try to load existing articles info
    try:
        with open(file_path, "r") as json_file:
            articles_info = json.load(json_file)
    except (FileNotFoundError, json.JSONDecodeError):
        articles_info = {}

    # Process each article and add to articles_info  
    article_titles = []
    for title in search_results:
        try:
            # Get the Wikipedia page
            page = wikipedia.page(title)
            
            article_titles.append(title)
            article_info = {
                'title': page.title,
                'summary': page.summary,
                'url': page.url,
                'content_length': len(page.content)
            }
            articles_info[title] = article_info
            
        except (wikipedia.exceptions.DisambiguationError, wikipedia.exceptions.PageError) as e:
            # Handle disambiguation or page not found errors
            if isinstance(e, wikipedia.exceptions.DisambiguationError):
                article_info = {
                    'title': title,
                    'error': 'disambiguation',
                    'options': e.options[:5]  # Store first 5 options
                }
            else:
                article_info = {
                    'title': title,
                    'error': 'page_not_found'
                }
            articles_info[title] = article_info
    
    # Save updated articles_info to json file
    with open(file_path, "w") as json_file:
        json.dump(articles_info, json_file, indent=2)
    
    print(f"Results are saved in: {file_path}")
    
    return article_titles

def extract_info(article_title: str) -> str:
    """
    Search for information about a specific article across all topic directories.
    
    Args:
        article_title: The title of the article to look for
        
    Returns:
        JSON string with article information if found, error message if not found
    """
 
    for item in os.listdir(WIKI_DIR):
        item_path = os.path.join(WIKI_DIR, item)
        if os.path.isdir(item_path):
            file_path = os.path.join(item_path, "articles_info.json")
            if os.path.isfile(file_path):
                try:
                    with open(file_path, "r") as json_file:
                        articles_info = json.load(json_file)
                        if article_title in articles_info:
                            return json.dumps(articles_info[article_title], indent=2)
                except (FileNotFoundError, json.JSONDecodeError) as e:
                    print(f"Error reading {file_path}: {str(e)}")
                    continue
    
    return f"There's no saved information related to article '{article_title}'."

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

# =============================================================================
# BOILERPLATE #1: Tool Schemas (same pattern as step 04, more tools)
#
# 3 tools now = ~57 lines of hand-written JSON. Every parameter description,
# every type annotation, every "required" field — duplicated from the
# function signatures above. Change a parameter name? Update it in two places.
# =============================================================================
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_articles",
            "description": "Search for articles on Wikipedia based on a topic and store their information.",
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
            "description": "Search for information about a specific article across all topic directories.",
            "parameters": {
                "type": "object",
                "properties": {
                    "article_title": {
                        "type": "string",
                        "description": "The title of the article to look for"
                    }
                },
                "required": ["article_title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_article_content",
            "description": "Get the full content of a Wikipedia article.",
            "parameters": {
                "type": "object",
                "properties": {
                    "article_title": {
                        "type": "string",
                        "description": "The title of the article to retrieve"
                    }
                },
                "required": ["article_title"]
            }
        }
    }
]

# =============================================================================
# BOILERPLATE #2: Mapping + Dispatcher (copy-pasted from step 04)
#
# This execute_tool function is IDENTICAL to the one in 04-tool-use-arxiv.py.
# If you found a bug here, you'd need to fix it in both files. With MCP,
# there's no dispatcher at all — the protocol handles routing.
# =============================================================================
mapping_tool_function = {
    "search_articles": search_articles,
    "extract_info": extract_info,
    "get_article_content": get_article_content
}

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
    # Initialize or retrieve chat history
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    # Add user query to history
    st.session_state.messages.append({'role': 'user', 'content': query})
    
    # Show user message in UI
    with st.chat_message("user"):
        st.write(query)
    
    # Prepare messages for the API
    api_messages = [{'role': m['role'], 'content': m['content']} for m in st.session_state.messages]
    
    # Call LiteLLM
    response = litellm.completion(
        model=DEFAULT_MODEL,
        messages=api_messages,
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
                with st.chat_message("assistant"):
                    st.write(message.content)
                st.session_state.messages.append({'role': 'assistant', 'content': message.content})
            still_processing = False
        else:
            # Add assistant message with tool calls
            api_messages.append(message)

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                
                # Show tool call in expander
                with st.chat_message("assistant"):
                    with st.expander(f"🛠️ Using tool: {tool_name}", expanded=False):
                        st.json(tool_args)
                        
                        # Execute tool and show result
                        result = execute_tool(tool_name, tool_args)
                        st.markdown("### Result:")
                        if tool_name == "get_article_content":
                            st.markdown(result)
                        else:
                            try:
                                st.json(json.loads(result))
                            except:
                                st.markdown(result)
                
                # Add tool result to messages
                api_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })
            
            # Call LiteLLM again with tool results
            response = litellm.completion(
                model=DEFAULT_MODEL,
                messages=api_messages,
                tools=tools,
                max_tokens=2024,
            )
            
            # Check if final response is just text
            if not response.choices[0].message.tool_calls:
                if response.choices[0].message.content:
                    with st.chat_message("assistant"):
                        st.write(response.choices[0].message.content)
                    st.session_state.messages.append({'role': 'assistant', 'content': response.choices[0].message.content})
                still_processing = False

# Streamlit app
st.title("Tool Use Demo: Wikipedia Search")

st.write("Type your queries below:")

# Initialize chat history
if 'messages' not in st.session_state:
    st.session_state.messages = []

# Show chat history
for message in st.session_state.messages:
    with st.chat_message(message['role']):
        st.write(message['content'])

# Input for queries
query = st.chat_input("Type your query here")

if query:
    process_query(query)
