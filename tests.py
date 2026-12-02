"""Offline tests. No model key and no network: Wikipedia, arXiv and the model are all fakes.

Run: make test
"""

import asyncio
import datetime
import importlib.util
import json
import os
import py_compile
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

import arxiv
import mcp
from mcp.server.mcpserver import MCPServer
from streamlit.testing.v1 import AppTest

import llm
from servers import wikipedia_api

ROOT = Path(__file__).resolve().parent
REAL_CLIENT = mcp.Client
REAL_ASK, REAL_SEARCH, REAL_PAGE = wikipedia_api._ask, wikipedia_api.search, wikipedia_api.page
sys.modules["wikipedia_api"] = wikipedia_api

PAGES = {
    "Model Context Protocol": "The Model Context Protocol is an open standard.\n\n\n== History ==\nIt began in 2024.",
    "JSON-RPC": "JSON-RPC is a remote procedure call protocol.",
}


def fake_search(topic: str, limit: int = 5) -> list[str]:
    return list(PAGES)[:limit]


def fake_page(title: str) -> dict | None:
    if title not in PAGES:
        return None
    text = PAGES[title]
    return {"title": title, "url": f"https://en.wikipedia.org/wiki/{title}", "summary": text.split("\n==")[0].strip(), "text": text}


def fake_papers(self, search, offset=0):
    yield arxiv.Result(
        entry_id="http://arxiv.org/abs/2501.00001v1",
        title="A study of the Model Context Protocol",
        authors=[arxiv.Result.Author("Ada Lovelace")],
        summary="We look at MCP.",
        published=datetime.datetime(2025, 1, 1),
        links=[arxiv.Result.Link("http://arxiv.org/pdf/2501.00001v1", title="pdf")],
    )


class ScriptedModel:
    """Stands in for llm.chat. Each turn is a list of (tool, args) to call, or the final text."""

    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests = []

    def __call__(self, prompt=None, *, messages=None, tools=None, **settings):
        self.requests.append({"messages": list(messages), "tools": tools})
        turn = self.turns.pop(0) if self.turns else self.turns_after_script()
        if isinstance(turn, str):
            return llm.Reply(turn, [], {"role": "assistant", "content": turn})
        calls = [llm.ToolCall(f"call_{n}", name, args) for n, (name, args) in enumerate(turn)]
        message = {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": json.dumps(c.args)}}
                for c in calls
            ],
        }
        return llm.Reply("", calls, message)

    def turns_after_script(self):
        raise AssertionError("The step asked the model more often than the test expected.")


def load(path: str):
    spec = importlib.util.spec_from_file_location(Path(path).stem.replace("-", "_"), ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tool_results(model: ScriptedModel) -> list[str]:
    return [m["content"] for m in model.requests[-1]["messages"] if m.get("role") == "tool"]


def run_page(page: str, *steps) -> AppTest:
    app = AppTest.from_file(str(ROOT / page), default_timeout=60)
    app.run()
    for action, value in steps:
        if action == "click":
            next(b for b in app.button if b.label == value).click().run()
        else:
            app.chat_input[0].set_value(value).run()
    assert not app.exception, [e.value for e in app.exception]
    assert not app.error, [e.value for e in app.error]
    return app


def test_wikipedia_api_reads_the_api_reply():
    replies = {
        "search": {"query": {"search": [{"title": "Model Context Protocol"}]}},
        "extracts|info": {
            "query": {
                "pages": [
                    {
                        "title": "Model Context Protocol",
                        "fullurl": "https://en.wikipedia.org/wiki/Model_Context_Protocol",
                        "extract": PAGES["Model Context Protocol"],
                    }
                ]
            }
        },
    }
    wikipedia_api._ask = lambda **params: replies[params.get("list") or params.get("prop")]
    try:
        assert REAL_SEARCH("mcp") == ["Model Context Protocol"]
        found = REAL_PAGE("Model Context Protocol")
        assert found["summary"] == "The Model Context Protocol is an open standard."
        assert found["url"].endswith("Model_Context_Protocol")
        wikipedia_api._ask = lambda **params: {"query": {"pages": [{"title": "Nope", "missing": True}]}}
        assert REAL_PAGE("Nope") is None
    finally:
        wikipedia_api._ask = REAL_ASK


def test_step06_builds_the_schema_from_type_hints():
    server = load("06-build-mcp-server.py")

    async def check():
        async with REAL_CLIENT(server.mcp) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
            schema = tools["search_articles"].input_schema
            assert schema["required"] == ["topic"]
            assert schema["properties"]["max_results"]["default"] == 5
            found = await client.call_tool("search_articles", {"topic": "mcp", "max_results": 1})
            assert found.structured_content == {"result": ["Model Context Protocol"]}
            article = await client.call_tool("get_article_content", {"article_title": "Nope"})
            assert "No article found" in article.content[0].text

    asyncio.run(check())


def test_full_server_has_resources_and_a_prompt():
    server = load("servers/wikipedia-server-full.py")
    server.WIKI_DIR = tempfile.mkdtemp()

    async def check():
        async with REAL_CLIENT(server.mcp) as client:
            empty = await client.read_resource("wiki://topics")
            assert "No topics yet" in empty.contents[0].text
            await client.call_tool("search_articles", {"topic": "protocols", "max_results": 2})
            topics = await client.read_resource("wiki://topics")
            assert "- protocols" in topics.contents[0].text
            articles = await client.read_resource("wiki://protocols")
            assert "## JSON-RPC" in articles.contents[0].text
            prompt = await client.get_prompt("generate_wiki_game_prompt", {"topic": "MCP"})
            assert "search_articles" in prompt.messages[0].content.text

    asyncio.run(check())


def test_arxiv_server_saves_and_finds_a_paper():
    server = load("servers/arxiv-server.py")
    server.PAPER_DIR = tempfile.mkdtemp()

    async def check():
        async with REAL_CLIENT(server.mcp) as client:
            found = await client.call_tool("search_papers", {"topic": "mcp", "max_results": 1})
            assert found.structured_content == {"result": ["2501.00001v1"]}
            info = await client.call_tool("extract_info", {"paper_id": "2501.00001v1"})
            assert "Ada Lovelace" in info.content[0].text

    asyncio.run(check())


def test_step04_runs_the_tool_loop():
    llm.chat = model = ScriptedModel([("search_papers", {"topic": "mcp", "max_results": 1})], "Found one paper.")
    app = run_page("04-tool-use-arxiv.py", ("click", "Submit"))
    assert "Calling tool search_papers" in app.warning[0].value
    assert tool_results(model) == ["2501.00001v1"]
    assert app.markdown[-1].value == "Found one paper."


def test_step05_runs_the_tool_loop():
    llm.chat = model = ScriptedModel(
        [("search_articles", {"topic": "mcp", "max_results": 1}), ("get_article_content", {"article_title": "JSON-RPC"})],
        "MCP is an open standard.",
    )
    app = run_page("05-tool-use-wikipedia.py", ("chat", "What is MCP?"))
    assert [box.label for box in app.expander] == ["🛠️ search_articles", "🛠️ get_article_content"]
    assert tool_results(model) == ["Model Context Protocol", PAGES["JSON-RPC"]]
    assert app.markdown[-1].value == "MCP is an open standard."


def test_step05_stops_a_loop_that_never_ends():
    llm.chat = ScriptedModel(*[[("get_article_content", {"article_title": "JSON-RPC"})]] * 6)
    app = run_page("05-tool-use-wikipedia.py", ("chat", "Loop forever"))
    assert app.markdown[-1].value == "Stopped after 6 rounds of tool calls."


def test_step08_gets_its_tools_from_the_server():
    server = load("06-build-mcp-server.py")
    mcp.Client = lambda target, **options: REAL_CLIENT(server.mcp)
    llm.chat = model = ScriptedModel([("search_articles", {"topic": "mcp", "max_results": 2})], "Two articles.")
    app = run_page("08-mcp-client-single.py", ("click", "Connect"), ("chat", "Find articles on MCP"))
    assert {tool["function"]["name"] for tool in model.requests[0]["tools"]} == {"search_articles", "get_article_content"}
    assert tool_results(model) == ["Model Context Protocol\nJSON-RPC"]
    assert app.chat_message[-1].markdown[-1].value == "Two articles."


def test_step10_routes_each_tool_to_its_server():
    wikipedia = load("servers/wikipedia-server-full.py")
    wikipedia.WIKI_DIR = tempfile.mkdtemp()
    papers = load("servers/arxiv-server.py")
    papers.PAPER_DIR = tempfile.mkdtemp()
    files = MCPServer("files")

    @files.tool()
    def list_directory(path: str) -> str:
        return "README.md"

    def pick(target):
        if isinstance(target, str):
            return wikipedia.mcp
        return papers.mcp if "servers/arxiv-server.py" in target.args else files

    mcp.Client = lambda target, **options: REAL_CLIENT(pick(target))
    llm.chat = model = ScriptedModel(
        [("search_papers", {"topic": "mcp", "max_results": 1}), ("search_articles", {"topic": "mcp", "max_results": 1})],
        "One paper and one article.",
    )
    app = run_page("10-mcp-client-multi.py", ("click", "Connect"), ("chat", "Papers and articles on MCP"))
    labels = [box.label for box in app.expander]
    assert labels[:2] == ["🛠️ search_papers on arxiv", "🛠️ search_articles on wikipedia"], labels
    assert len(model.requests[0]["tools"]) == 5
    assert tool_results(model) == ["2501.00001v1", "Model Context Protocol"]
    assert app.chat_message[-1].markdown[-1].value == "One paper and one article."


def test_every_python_file_compiles():
    for path in ROOT.rglob("*.py"):
        if ".venv" not in path.parts:
            py_compile.compile(str(path), doraise=True)


def test_configs_point_at_real_files():
    for name in ("server_config.json", ".mcp.json"):
        for entry in json.loads((ROOT / name).read_text())["mcpServers"].values():
            if "url" in entry:
                assert entry["url"].endswith("/mcp")
                continue
            local = [a for a in entry["args"] if a.endswith(".py")]
            assert all((ROOT / a).exists() for a in local), entry
            packages = [a for a in entry["args"] if a.startswith("@")]
            assert all("@" in p[1:] for p in packages), f"pin the version of {packages}"


def main() -> int:
    wikipedia_api.search, wikipedia_api.page = fake_search, fake_page
    arxiv.Client.results = fake_papers
    real_chat, failed = llm.chat, 0
    tests = [(name, test) for name, test in globals().items() if name.startswith("test_")]
    for name, test in tests:
        folder = tempfile.mkdtemp()
        shutil.copy(ROOT / "server_config.json", folder)
        os.chdir(folder)
        try:
            test()
            print(f"ok    {name}")
        except Exception:
            failed += 1
            print(f"FAIL  {name}\n{traceback.format_exc()}")
        finally:
            os.chdir(ROOT)
            shutil.rmtree(folder, ignore_errors=True)
            llm.chat, mcp.Client = real_chat, REAL_CLIENT
    print(f"{len(tests) - failed} of {len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
