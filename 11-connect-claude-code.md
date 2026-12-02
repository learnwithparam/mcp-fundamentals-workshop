# Connect your server to Claude Code

In step 10 you wrote a host: a chat app that holds many clients. Claude Code is a host too. In this step you plug the full Wikipedia server into it, with no new code. Claude Code reads a config of the same shape as `server_config.json`.

There are two ways in. A file in the project, `.mcp.json`, shares a server with everyone who clones the repo. The command `claude mcp add` adds a server for you alone.

You need [Claude Code](https://code.claude.com/docs) installed and signed in.

---

## Way 1: the project file `.mcp.json`

This repo already has one at the root:

```json
{
  "mcpServers": {
    "wikipedia": {
      "command": "uv",
      "args": ["run", "python", "servers/wikipedia-server-full.py"]
    }
  }
}
```

It has the same shape as the `"arxiv"` entry in `server_config.json`. Claude Code starts the server over stdio, the way step 07 did.

1. From the repo folder, ask Claude Code what it sees.

   ```bash
   claude mcp list
   ```

   Expect: `wikipedia: uv run python servers/wikipedia-server-full.py - ⏸ Pending approval (run `claude` to approve)`

   A server in a project file can run any command. So Claude Code asks you first.

2. Start Claude Code in the same folder.

   ```bash
   claude
   ```

   Expect: a question about the new MCP server found in `.mcp.json`. Choose to use it.

3. Inside Claude Code, type `/mcp`.

   Expect: `wikipedia` in the list, marked as connected. Pick it to see its two tools.

4. Ask a question that needs the server.

   ```text
   Search Wikipedia for the Model Context Protocol and tell me in two lines what it is.
   ```

   Expect: Claude Code asks to use `mcp__wikipedia__search_articles`. Say yes. Then it may ask for `mcp__wikipedia__get_article_content`. Then it answers.

The tool names follow a pattern: `mcp__<server>__<tool>`. That is how Claude Code keeps tools of many servers apart. Your step 10 app did the same job with its map of tool owners.

---

## Way 2: `claude mcp add`

Now add a server that runs over Streamable HTTP. Open a second terminal and start the full server.

```bash
make run-server-wiki-full-http
```

Expect: a line that says Uvicorn is running on `http://127.0.0.1:8000`.

Back in the first terminal, add it and check it.

```bash
claude mcp add --transport http wikipedia-http http://localhost:8000/mcp
claude mcp list
```

Expect: `Added HTTP MCP server wikipedia-http with URL: http://localhost:8000/mcp to local config`. Then `claude mcp list` shows a line for `wikipedia-http` that ends in `Connected`.

A stdio server is the same command with `--` and the command to run:

```bash
claude mcp add arxiv -- uv run python servers/arxiv-server.py
```

Expect: `Added stdio MCP server arxiv with command: uv run python servers/arxiv-server.py to local config`

Start `claude` again and ask: "Find one arXiv paper about the Model Context Protocol." It calls `mcp__arxiv__search_papers`.

---

## Prompts and resources in Claude Code

The full server also has a prompt and two resources. Claude Code shows both.

- **The prompt** becomes a slash command. Type `/mcp__wikipedia__generate_wiki_game_prompt` and give a topic. Claude Code runs the game recipe from step 09.
- **A resource** can be pulled in with `@`. After a search, type `@` and pick `wikipedia:wiki://topics`. Claude Code adds the list of saved topics to your message.

---

## Where each config lives

| Scope | Where it is saved | Who gets it |
|-------|-------------------|-------------|
| `local` (the default) | Your Claude Code settings, for this folder only | Only you |
| `project` | `.mcp.json` in the repo | Everyone who clones it |
| `user` | Your Claude Code settings, for all folders | Only you, in every project |

Pick a scope with `-s`, for example `claude mcp add -s project ...`. That writes the entry into `.mcp.json` for you.

---

## Clean up

```bash
claude mcp remove wikipedia-http
claude mcp remove arxiv
```

Expect: `Removed MCP server "wikipedia-http" from local config`, and the same for `arxiv`.

---

## What you saw

You wrote no new code. The server from step 09 worked in your own app in step 10 and in Claude Code here. That is the M x N problem from step 01, solved: build a server once, and every MCP host can use it.
