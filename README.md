# MCP Fundamentals Workshop

## Objective
By the end, you can build an MCP server in Python and use it from three hosts: your own chat app, a chat app for many servers, and Claude Code. You also feel why MCP exists, because you first wire two tools by hand.

The **Model Context Protocol (MCP)** is an open set of rules for how an AI app talks to outside tools and data. You build a small DevTools assistant that finds papers on arXiv and looks up terms on Wikipedia.

## Who it is for
- Backend engineers who have called a REST API and a model API, and are new to MCP.
- People with about two hours who want to run every step, not only read about it.
- Teams who want to plug their own service into Claude Code or another AI app.

Not for you if:
- You already ship MCP servers. This workshop starts from zero.
- You want sign-in, rate limits or a cloud deploy. The servers here run on your laptop.

## Before you start
- [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.11 for you.
- An Anthropic API key, for steps 04, 05, 08 and 10. Steps 06, 07 and 09 need no key.
- [Node.js](https://nodejs.org/) 20 or newer, for the MCP Inspector in step 06 and the files server in step 10.
- [Claude Code](https://code.claude.com/docs), signed in, for step 11.
- A network that reaches `en.wikipedia.org` and `export.arxiv.org`.
- Docker, only if you want to run step 08 in a container.

## Run it
1. Get the code and install the packages.

```bash
git clone https://github.com/learnwithparam/mcp-fundamentals-workshop.git
cd mcp-fundamentals-workshop
make setup
```

Expect: `Made .env. Paste your ANTHROPIC_API_KEY into it.`, then `Ready.`

2. Open `.env` and paste your key after `ANTHROPIC_API_KEY=`. Then run the tests. They use a fake model, so they cost nothing.

```bash
make test
```

Expect: `11 of 11 passed`

3. Read the three short pages on the idea: [01](01-why-mcp.md), [02](02-mcp-architecture.md) and [03](03-transport-protocols.md). Then wire arXiv to a model by hand.

```bash
make run-tool-use-arxiv
```

Expect: a page opens at `http://localhost:8501`. Press Submit. You see a yellow box that starts `Calling tool search_papers`, then an answer that names papers.

4. Do it again for Wikipedia, and count the glue you copied.

```bash
make run-tool-use-wiki
```

Expect: ask "What is the Model Context Protocol?". You see a box for each tool the model called, then an answer.

5. Read `06-build-mcp-server.py`. Then ask the MCP Inspector what your server offers.

```bash
make run-inspect-server
```

Expect: JSON with two tools, `search_articles` and `get_article_content`. Each has an `inputSchema` that the server built from the type hints. You wrote that schema by hand in step 05.

6. Connect a client to your server, with no model.

```bash
make run-client-basics
```

Expect: `Tools (2):`, then `Titles:` with three Wikipedia titles, then the start of an article.

7. Serve step 06 over Streamable HTTP, and chat with it. Use two terminals.

```bash
make run-server-wiki-http
```

Expect: `Uvicorn running on http://127.0.0.1:8000`

```bash
make run-client-single
```

Expect: press Connect in the sidebar and see the two tools. Ask a question. Each tool call shows in its own box. Stop the server with Ctrl+C when you are done.

8. Read [09](09-resources-and-prompts.md). Then point the step 07 client at the full server.

```bash
uv run python 07-mcp-client-basics.py servers/wikipedia-server-full.py
```

Expect: `Resources (2):` with `wiki://topics` and `wiki://{topic}`, then `Prompts (1):` with `generate_wiki_game_prompt`.

9. Run many servers at once. Start the full server over HTTP in one terminal, and the app in the other.

```bash
make run-server-wiki-full-http
```

Expect: `Uvicorn running on http://127.0.0.1:8000`

```bash
make run-client-multi
```

Expect: press Connect. The sidebar lists tools on `wikipedia`, `arxiv` and `filesystem`. Ask "Find one arXiv paper and one Wikipedia article on MCP." Each box names the server that ran the tool. The files server can read and write in this folder, so ask it only for what you want done.

10. Follow [11](11-connect-claude-code.md) to plug the same server into Claude Code. Start with:

```bash
claude mcp list
```

Expect: `wikipedia: uv run python servers/wikipedia-server-full.py - ⏸ Pending approval (run `claude` to approve)`

11. Optional: run step 08 and its server in Docker.

```bash
make up
```

Expect: the step 08 app at `http://localhost:8501`. Press Connect, using the address that is already filled in. Stop it with `make down`.

## The picture
![Before MCP, each app writes schemas, a name map, a dispatcher and a loop for every source. With MCP, any host reaches any server over stdio or HTTP.](docs/images/before-and-after-mcp.svg)

On the left is steps 04 and 05. Your app holds all the glue, once for each source. On the right is steps 06 to 11. Each host holds MCP clients. Each server brings its own tools, so a new source is one entry in a config.

The diagram below is what runs in step 10. The app reads `server_config.json`. It starts two servers as child processes over stdio. It reaches the Wikipedia server over Streamable HTTP. Only the app talks to the model, through `llm.py`.

```mermaid
flowchart LR
  User([You]) --> App[Step 10 chat app]
  Config[server_config.json] --> App
  App -- "llm.chat with all tools" --> Model[Claude]
  App -- "Streamable HTTP" --> Wiki[Wikipedia server]
  App -- "stdio" --> Arxiv[arXiv server]
  App -- "stdio" --> Files[Files server from npx]
  Wiki --> WikiAPI[(Wikipedia API)]
  Arxiv --> ArxivAPI[(arXiv API)]
  Files --> Folder[(This folder)]
```

A real run of step 08: the chat app calls a tool on the server.

![A real run of step 08: the chat app calls a tool on the server](docs/images/streamlit-client.png)

## Lessons
| Step | Title | File | Run |
| --- | --- | --- | --- |
| 01 | Why MCP? | [01-why-mcp.md](01-why-mcp.md) | Read |
| 02 | How MCP is built | [02-mcp-architecture.md](02-mcp-architecture.md) | Read |
| 03 | Transports | [03-transport-protocols.md](03-transport-protocols.md) | Read |
| 04 | Tool use without MCP, the hard way | [04-tool-use-arxiv.py](04-tool-use-arxiv.py) | `make run-tool-use-arxiv` |
| 05 | Tool use without MCP, again for Wikipedia | [05-tool-use-wikipedia.py](05-tool-use-wikipedia.py) | `make run-tool-use-wiki` |
| 06 | Build your first MCP server | [06-build-mcp-server.py](06-build-mcp-server.py) | `make run-inspect-server` |
| 07 | Your first MCP client | [07-mcp-client-basics.py](07-mcp-client-basics.py) | `make run-client-basics` |
| 08 | A chat app for one server over Streamable HTTP | [08-mcp-client-single.py](08-mcp-client-single.py) | `make run-client-single` |
| 09 | Beyond tools: resources and prompts | [09-resources-and-prompts.md](09-resources-and-prompts.md) | Read, then run step 07 on the full server |
| 10 | One chat app, many MCP servers | [10-mcp-client-multi.py](10-mcp-client-multi.py) | `make run-client-multi` |
| 11 | Connect your server to Claude Code | [11-connect-claude-code.md](11-connect-claude-code.md) | `claude` |

The servers live in `servers/`. `servers/wikipedia-server-full.py` has tools, resources and a prompt. `servers/arxiv-server.py` has the two tools from step 04. `servers/wikipedia_api.py` calls the Wikipedia API over HTTP, and every Wikipedia tool uses it.

## Switch provider
Every model call goes through `llm.py`. It uses Claude Haiku 5.5 (`anthropic/claude-haiku-5-5`) unless you say otherwise. To use another provider, add two lines to `.env`: the model and that provider's key.

```bash
LITELLM_MODEL=openai/<model id>
OPENAI_API_KEY=
```

`env.example` lists more choices, such as Gemini and OpenRouter. Pick a model that can call tools, since steps 04, 05, 08 and 10 all need it. The MCP servers do not change at all. They never see the model.

## Where to go next
- Take the free course that goes with this repo: [MCP Fundamentals](https://www.learnwithparam.com/classic/mcp-fundamentals).
- Read the [MCP spec](https://modelcontextprotocol.io/specification) and the [Python SDK docs](https://py.sdk.modelcontextprotocol.io/).
- Wrap one service from your own job in a server, add it to `server_config.json`, and use it from step 10 and from Claude Code.
