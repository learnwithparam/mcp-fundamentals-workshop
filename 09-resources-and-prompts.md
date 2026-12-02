# Beyond tools: resources and prompts

So far you used **tools**, the most common thing a server offers. A server can offer two more: **resources** and **prompts**. With all three, a server covers most of what an AI app needs from the outside world.

---

## Why not make everything a tool?

Tools are great for actions: search, fetch, create. But not every need is an action.

- Sometimes the app needs **background** before the model starts. For example: which topics did we search before? You do not want the model to call a tool for that. The app should read it.
- Sometimes you want to hand users a **ready-made workflow**. For example: "explain this topic to a beginner." That is a recipe, not a tool.

Resources and prompts fill those two gaps.

---

## Resources: data you can read

A resource is data the server lets you read, like a GET call in a web API. The app decides when to read it, not the model.

### Resource or tool?

| Case | Use |
|----------|-----|
| Fetch data based on what the user typed | **Tool** (the model picks the search) |
| Give background before the model starts | **Resource** (the app reads it) |
| Data that rarely changes | **Resource** |
| An action that changes something | **Tool** |
| Read only, with no inputs | **Resource** |

### How resources work

Each resource has an address, called a URI, such as `wiki://topics` or `wiki://python`. When you read the address, you get its content. A resource can be **fixed**, with one address. It can also be a **template**, where part of the address is a blank you fill in.

### The resources in the full Wikipedia server

Open `servers/wikipedia-server-full.py` and find these two:

```python
@mcp.resource("wiki://topics")
def get_available_topics() -> str:
    """The topics you have searched so far."""
    ...

@mcp.resource("wiki://{topic}")
def get_topic_articles(topic: str) -> str:
    """The saved articles for one topic."""
    ...
```

`wiki://topics` is fixed. `wiki://{topic}` is a template, and `{topic}` is the blank. Both read files that the `search_articles` tool saved. Neither one calls Wikipedia.

### How a client reads resources

```python
resources = await client.list_resources()                # the fixed ones: wiki://topics
templates = await client.list_resource_templates()        # the templates: wiki://{topic}

topics = await client.read_resource("wiki://topics")      # a list of saved topics
python = await client.read_resource("wiki://python")      # the saved articles on python
```

### When resources shine

Your assistant starts up. Before the user types a word, the app reads `wiki://topics`. Now it knows what is saved. Then the user asks what we know about Python. The app already has the context, so it can answer from the resource and skip a search.

---

## Prompts: ready-made workflows

A prompt is a template the server author writes for a common job. The user picks it. Not the model, and not the app.

### When to use prompts

- Your server knows a field well, and some jobs come up again and again.
- You want to show users a good way to use your tools.
- You want to share a recipe that calls several tools in a row.

### The prompt in the full Wikipedia server

```python
@mcp.prompt()
def generate_wiki_game_prompt(topic: str, difficulty: str = "medium") -> str:
    """A prompt that turns a Wikipedia topic into a small word game."""
    return f"""Make a "Hidden Word Wiki" game about '{topic}'.

1. Call search_articles with topic '{topic}' and max_results 3.
2. Call get_article_content on the most useful article.
3. Pick 5 to 8 key words from the article. Difficulty: {difficulty}.
..."""
```

This prompt does more than ask a question. It lays out a plan that uses the server's own tools. The author knows the best way to combine them, and the prompt packs that know-how.

### How a client uses prompts

```python
prompts = await client.list_prompts()       # generate_wiki_game_prompt

prompt = await client.get_prompt(
    "generate_wiki_game_prompt",
    {"topic": "Python", "difficulty": "hard"},
)
# prompt.messages holds the text, ready to send to the model
```

In Claude Code, a server's prompts show up as slash commands. Step 11 shows this.

---

## A full server, piece by piece

The full server stacks the three kinds on one `MCPServer`.

### 1. Start with tools (you know these)

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Wikipedia MCP")

@mcp.tool()
def search_articles(topic: str, max_results: int = 5) -> list[str]:
    """Search Wikipedia, save a short note on each article found, and return the titles."""
    ...

@mcp.tool()
def get_article_content(article_title: str) -> str:
    """Get the first part of a Wikipedia article."""
    ...
```

### 2. Add resources (background)

```python
@mcp.resource("wiki://topics")
def get_available_topics() -> str:
    ...

@mcp.resource("wiki://{topic}")
def get_topic_articles(topic: str) -> str:
    ...
```

### 3. Add a prompt (a workflow)

```python
@mcp.prompt()
def generate_wiki_game_prompt(topic: str, difficulty: str = "medium") -> str:
    ...
```

### 4. Run it

```python
if "--http" in sys.argv:
    mcp.run("streamable-http")
else:
    mcp.run("stdio")
```

That is the whole of `servers/wikipedia-server-full.py`. One file serves both transports.

---

## Try it

1. Point the client from step 07 at the full server. It starts the server for you over stdio.

   ```bash
   uv run python 07-mcp-client-basics.py servers/wikipedia-server-full.py
   ```

   Expect: `Tools (2)`, then `Resources (2)` with `wiki://topics` and `wiki://{topic}`, then `Prompts (1)` with `generate_wiki_game_prompt`. Then it searches and prints part of an article.

2. Add your own to `06-build-mcp-server.py`:
   - a resource that lists the last five titles you searched
   - a prompt that compares two articles

   Run step 07 again and see your new resource and prompt in the list.

---

## Summary

| Kind | Decorator | Who picks it | Use it for |
|-----------|-----------|----------------|---------|
| **Tools** | `@mcp.tool()` | The model | Actions: search, fetch, create |
| **Resources** | `@mcp.resource("uri")` | The app | Read-only context |
| **Prompts** | `@mcp.prompt()` | The user | Ready-made workflows |

All three live on the same server. Any client finds all three on its own. And all three work over either transport.

---

## Next: many servers

In step 10 you connect to several servers at once. A new data source is one entry in a config file. The client finds the tools of every server by itself.
