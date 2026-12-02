"""
Step 10: One chat app, many MCP servers.

The app reads server_config.json. An entry with "command" starts a local server over stdio.
An entry with "url" connects to a running server over Streamable HTTP. The app collects the
tools of every server into one list and remembers which server owns each tool.

Add a data source by adding an entry to the file. No new schemas, no new code.

Start the HTTP server first:  make run-server-wiki-full-http
Then run this app:            make run-client-multi
"""

import asyncio
import json
from contextlib import AsyncExitStack

import streamlit as st
from mcp import Client, StdioServerParameters

import llm

CONFIG_FILE = "server_config.json"
MAX_TURNS = 6


def to_model_tool(tool) -> dict:
    return {
        "type": "function",
        "function": {"name": tool.name, "description": tool.description or "", "parameters": tool.input_schema},
    }


def result_text(result) -> str:
    return "\n".join(part.text for part in result.content if part.type == "text")


def load_config() -> dict:
    with open(CONFIG_FILE) as file:
        return json.load(file)["mcpServers"]


def server_of(entry: dict):
    if "url" in entry:
        return entry["url"]
    return StdioServerParameters(command=entry["command"], args=entry.get("args", []), env=entry.get("env"))


async def connect_all(stack: AsyncExitStack) -> tuple[dict, dict]:
    """Connect to every server. Return the client and the server name for each tool."""
    owners, names = {}, {}
    for name, entry in load_config().items():
        client = await stack.enter_async_context(Client(server_of(entry)))
        for tool in (await client.list_tools()).tools:
            owners[tool.name] = (client, tool)
            names[tool.name] = name
    return owners, names


async def list_tools() -> list[tuple[str, str]]:
    async with AsyncExitStack() as stack:
        _, names = await connect_all(stack)
        return sorted(names.items(), key=lambda pair: pair[1])


async def answer(question: str) -> str:
    async with AsyncExitStack() as stack:
        owners, names = await connect_all(stack)
        tools = [to_model_tool(tool) for _, tool in owners.values()]
        messages = [{"role": "user", "content": question}]
        for _ in range(MAX_TURNS):
            reply = llm.chat(messages=messages, tools=tools)
            if not reply.tool_calls:
                return reply.text
            messages.append(reply.message)
            for call in reply.tool_calls:
                client, _ = owners[call.name]
                result = result_text(await client.call_tool(call.name, call.args))
                with st.expander(f"🛠️ {call.name} on {names[call.name]}"):
                    st.json(call.args)
                    st.markdown(result)
                messages.append(llm.tool_result(call, result))
        return f"Stopped after {MAX_TURNS} rounds of tool calls."


st.title("MCP client: many servers")
if "tools" not in st.session_state:
    st.session_state.tools = []
    st.session_state.history = []

with st.sidebar:
    with st.expander("server_config.json"):
        with open(CONFIG_FILE) as file:
            edited = st.text_area("Servers", file.read(), height=300)
        if st.button("Save"):
            json.loads(edited)
            with open(CONFIG_FILE, "w") as file:
                file.write(edited)
            st.session_state.tools = []
    if st.button("Connect"):
        try:
            st.session_state.tools = asyncio.run(list_tools())
        except Exception as error:
            st.error(f"Could not connect to every server. Is the HTTP server running? ({error})")
    for tool_name, server_name in st.session_state.tools:
        st.markdown(f"**{tool_name}** on {server_name}")

if not st.session_state.tools:
    st.info("Start the HTTP server, then press Connect in the sidebar.")
else:
    for role, text in st.session_state.history:
        st.chat_message(role).markdown(text)
    if question := st.chat_input("Ask about papers, articles or files"):
        st.chat_message("user").markdown(question)
        with st.chat_message("assistant"):
            reply = asyncio.run(answer(question))
            st.markdown(reply)
        st.session_state.history += [("user", question), ("assistant", reply)]
