"""
Step 08: A chat app for one server over Streamable HTTP.

Step 07 called the tools itself. Now the model picks them. The client asks the server for its
tools, turns each one into the format the model reads (to_model_tool), and runs the loop.
Compare that one small function with the hand-written schemas in steps 04 and 05.

Start the server first:  make run-server-wiki-http
Then run this app:       make run-client-single
"""

import asyncio

import streamlit as st
from mcp import Client

import llm

MAX_TURNS = 6


def to_model_tool(tool) -> dict:
    return {
        "type": "function",
        "function": {"name": tool.name, "description": tool.description or "", "parameters": tool.input_schema},
    }


def result_text(result) -> str:
    return "\n".join(part.text for part in result.content if part.type == "text")


async def list_tools(url: str) -> list:
    async with Client(url) as client:
        return (await client.list_tools()).tools


async def answer(url: str, question: str) -> str:
    async with Client(url) as client:
        tools = [to_model_tool(tool) for tool in (await client.list_tools()).tools]
        messages = [{"role": "user", "content": question}]
        for _ in range(MAX_TURNS):
            reply = llm.chat(messages=messages, tools=tools)
            if not reply.tool_calls:
                return reply.text
            messages.append(reply.message)
            for call in reply.tool_calls:
                result = result_text(await client.call_tool(call.name, call.args))
                with st.expander(f"🛠️ {call.name}"):
                    st.json(call.args)
                    st.markdown(result)
                messages.append(llm.tool_result(call, result))
        return f"Stopped after {MAX_TURNS} rounds of tool calls."


st.title("MCP client: one server over Streamable HTTP")
if "tools" not in st.session_state:
    st.session_state.tools = []
    st.session_state.history = []

with st.sidebar:
    url = st.text_input("MCP server URL", "http://localhost:8000/mcp")
    if st.button("Connect"):
        try:
            st.session_state.tools = asyncio.run(list_tools(url))
        except Exception as error:
            st.error(f"Could not reach {url}. Is the server running? ({error})")
    for tool in st.session_state.tools:
        st.markdown(f"**{tool.name}**: {tool.description}")

if not st.session_state.tools:
    st.info("Start the server, then press Connect in the sidebar.")
else:
    for role, text in st.session_state.history:
        st.chat_message(role).markdown(text)
    if question := st.chat_input("Ask about any topic"):
        st.chat_message("user").markdown(question)
        with st.chat_message("assistant"):
            reply = asyncio.run(answer(url, question))
            st.markdown(reply)
        st.session_state.history += [("user", question), ("assistant", reply)]
