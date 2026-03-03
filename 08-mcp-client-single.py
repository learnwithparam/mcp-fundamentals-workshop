"""
Step 08 — Full MCP Client with Chat UI (Single Server, SSE)

This is the full-featured version of step 07. Same MCP pattern, but now with:
  - Streamlit chat interface
  - LLM integration via LiteLLM (the LLM decides which tools to call)
  - SSE transport (connects to a running HTTP server)

The key insight: look at get_available_tools(). It connects to the server,
calls list_tools(), and converts the MCP tool format into the OpenAI format
that LiteLLM expects. That's ALL the glue code you need. Compare with the
~108 lines of boilerplate in step 04.

Prerequisites:
  1. Start the Wikipedia SSE server: make run-server-wiki-sse
  2. Then run this client: make run-client-single

Usage:
    make run-client-single
    # or: uv run streamlit run 08-mcp-client-single.py
"""

import streamlit as st
from dotenv import load_dotenv
import litellm
import os
from mcp import ClientSession
from mcp.client.sse import sse_client
from typing import List
import asyncio
import json
import time

load_dotenv()
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gemini/gemini-2.5-flash")

class StreamlitMCPChatBot:
    def __init__(self):
        pass
        
    # Get available tools
    async def get_available_tools(self, server_url: str):
        """Get list of available tools from server"""
        async with sse_client(server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                response = await session.list_tools()
                
                return [{
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                } for tool in response.tools]

    # Execute Tool
    async def execute_tool(self, server_url: str, tool_name: str, tool_args: dict):
        """Execute a single tool call"""
        async with sse_client(server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                return await session.call_tool(tool_name, arguments=tool_args)

    async def process_query_with_tools(self, server_url: str, query: str, available_tools: List[dict]):
        """Process a query using available tools"""
        messages = [{'role': 'user', 'content': query}]
        
        response = litellm.completion(
            model=DEFAULT_MODEL,
            messages=messages,
            tools=available_tools,
            max_tokens=2024,
        )
        
        full_response = ""
        
        while True:
            choice = response.choices[0]
            message = choice.message
            
            if not message.tool_calls:
                # No tool calls — collect text and break
                if message.content:
                    full_response += message.content
                break
            else:
                # Process tool calls
                if message.content:
                    full_response += message.content
                
                messages.append(message)
                
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)
                    
                    # Show tool usage in UI
                    with st.expander(f"🛠️ Using tool: {tool_name}", expanded=True):
                        st.markdown(f"**Tool ID:** `{tool_call.id}`")
                        st.markdown("**Arguments:**")
                        st.json(tool_args)
                        
                        progress_placeholder = st.empty()
                        progress_placeholder.info(f"🔄 Executing {tool_name}...")
                        
                        start_time = time.time()
                        result = await self.execute_tool(server_url, tool_name, tool_args)
                        elapsed = time.time() - start_time
                        
                        progress_placeholder.success(f"✅ {tool_name} completed in {elapsed:.1f}s")
                        
                        st.markdown("### Result:")
                        try:
                            json_content = json.loads(result.content)
                            st.json(json_content)
                        except (json.JSONDecodeError, TypeError):
                            st.markdown(str(result.content))
                    
                    # Add tool result to messages
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result.content),
                    })
                
                # Get next response
                response = litellm.completion(
                    model=DEFAULT_MODEL,
                    messages=messages,
                    tools=available_tools,
                    max_tokens=2024,
                )
        
        return full_response

def main():
    st.set_page_config(
        page_title="MCP Client",
        page_icon="🤖",
        layout="wide"
    )
    
    st.title("🤖 MCP Client (SSE)")
    
    # Initialize session state
    if 'available_tools' not in st.session_state:
        st.session_state.available_tools = []
        st.session_state.connected = False
        st.session_state.messages = []
        st.session_state.server_url = "http://localhost:8000/sse"
    
    # Sidebar for connection and tools
    with st.sidebar:
        st.header("🔧 MCP Configuration")
        
        server_url = st.text_input("MCP server URL", st.session_state.server_url)
        st.session_state.server_url = server_url
        
        if not st.session_state.connected:
            if st.button("🔌 Connect to MCP server"):
                with st.spinner("Connecting to MCP server..."):
                    try:
                        chatbot = StreamlitMCPChatBot()
                        tools = asyncio.run(chatbot.get_available_tools(server_url))
                        
                        st.session_state.available_tools = tools
                        st.session_state.connected = True
                        st.session_state.chatbot = chatbot
                        st.success("✅ Connected successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Connection error: {str(e)}")
        else:
            st.success("✅ Connected to MCP server")
            
            if st.button("🔌 Disconnect"):
                st.session_state.available_tools = []
                st.session_state.connected = False
                st.session_state.messages = []
                st.session_state.chatbot = None
                st.success("🔌 Disconnected successfully!")
                st.rerun()
            
            st.subheader("📋 Available Tools:")
            for tool in st.session_state.available_tools:
                func = tool.get('function', tool)
                with st.expander(f"🛠️ {func['name']}"):
                    st.write(f"**Description:** {func['description']}")
                    params = func.get('parameters', {})
                    if 'properties' in params:
                        st.write("**Parameters:**")
                        for param, details in params['properties'].items():
                            st.write(f"- `{param}`: {details.get('description', 'No description')}")    
    # Main chat interface
    if not st.session_state.connected:
        st.info("👈 Please connect to the MCP server using the button in the sidebar to get started.")
    else:
        # Display chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Type your message here..."):
            # Add user message to chat history
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Generate assistant response
            with st.chat_message("assistant"):
                try:
                    response = asyncio.run(
                        st.session_state.chatbot.process_query_with_tools(
                            st.session_state.server_url,
                            prompt,
                            st.session_state.available_tools
                        )
                    )
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_msg = f"❌ Error processing query: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})

if __name__ == "__main__":
    main()