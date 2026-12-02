# How MCP is built

You know *why* MCP exists. Now see *how* it works. MCP has three roles and three kinds of things a server can offer.

---

## The three roles

### Host
The host is the app your user works in. It could be Claude Code, Claude Desktop, an editor, or the DevTools assistant you build here. A host holds one or more MCP clients.

### Client
A client lives inside the host. Each client keeps one connection to one server. If your host talks to three servers, it holds three clients. The client speaks the protocol. It connects, asks what the server offers, and passes tool calls along.

### Server
A server is a small program that offers some abilities. Each server wraps one data source or service, such as Wikipedia or arXiv. The server does the real work: it searches, fetches and shapes the data.

```mermaid
graph LR
    subgraph Host ["Host (your AI app)"]
        C1[MCP Client 1]
        C2[MCP Client 2]
        C3[MCP Client 3]
    end

    S1[arXiv<br/>MCP Server]
    S2[Wikipedia<br/>MCP Server]
    S3[Filesystem<br/>MCP Server]

    C1 -- "MCP" --> S1
    C2 -- "MCP" --> S2
    C3 -- "MCP" --> S3
```

See the pattern: one client for each server. The host runs the show and decides where each request goes.

---

## The three things a server offers

### 1. Tools (the model picks them)
Tools are functions the model can call to *do* things. The model decides when to use one, based on what the user asked.

Examples:
- `search_papers(topic, max_results)` searches arXiv
- `get_article_content(article_title)` fetches a Wikipedia article
- `send_message(channel, text)` posts to Slack
- `create_issue(title, body)` opens a ticket

Tools are the most common kind. Steps 04 to 08 are about tools.

### 2. Resources (the app picks them)
Resources are data you can read but not change, like a GET call in a web API. The app decides when to read them, not the model. A resource gives context and changes nothing.

Examples:
- `wiki://topics` lists the topics you searched before
- `wiki://python` shows the saved articles about Python
- `file:///logs/app.log` is a log file
- `db://users/schema` is a table layout

Resources are good for giving the model background before it acts.

### 3. Prompts (the user picks them)
Prompts are ready-made templates for common jobs. The user chooses which one to run. Think of them as recipes the server hands out.

Examples:
- "Explain this Wikipedia topic to a beginner"
- "Compare two research papers"
- "Make quiz questions from an article"

Prompts let a server author share a workflow that works well.

### Which one to use

| Kind | Who picks it | Changes anything? | Use it for |
|-----------|--------------|--------------|----------|
| **Tools** | The model | Yes (search, write, send) | Actions the model decides to take |
| **Resources** | The app | No, read only | Context and background data |
| **Prompts** | The user | No, templates | Ready-made workflows |

You build all three. Steps 04 to 08 cover tools. Step 09 covers resources and prompts.

---

## How a request moves

A user asks, "Find me papers about transformers." Here is what happens:

```mermaid
sequenceDiagram
    participant User
    participant Host as Host (AI app)
    participant Client as MCP Client
    participant Server as MCP Server

    Note over Host,Server: 1. Connect (once, at the start)
    Client->>Server: Hello
    Server->>Client: Here are my tools, resources and prompts

    Note over User,Server: 2. The question
    User->>Host: "Find me papers about transformers"
    Host->>Host: The model picks the search_papers tool

    Note over Host,Server: 3. The tool runs
    Host->>Client: Call search_papers(topic="transformers")
    Client->>Server: JSON-RPC request
    Server->>Server: Run search_papers()
    Server->>Client: JSON-RPC reply (paper ids)
    Client->>Host: Tool result

    Note over User,Server: 4. The answer
    Host->>Host: The model writes the answer
    Host->>User: "I found 5 papers about transformers..."
```

The key idea: the model never talks to the server. The host sits in the middle. It gets the tool list from MCP and gives it to the model. Then it sends each tool call from the model back through MCP.

---

## Under the hood: JSON-RPC

MCP sends every message as **JSON-RPC 2.0**, a small standard for calling a function over a wire. You will not write it by hand, because the SDK does that. But knowing the shape helps when you debug.

**Request** (the client asks the server to run a tool):
```json
{
  "jsonrpc": "2.0",
  "id": "req-123",
  "method": "tools/call",
  "params": {
    "name": "search_papers",
    "arguments": {
      "topic": "transformers",
      "max_results": 5
    }
  }
}
```

**Reply** (the server sends the result back):
```json
{
  "jsonrpc": "2.0",
  "id": "req-123",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "2401.12345"
      }
    ]
  }
}
```

---

## Next: transports

Now you know *what* gets sent: JSON-RPC messages between clients and servers. Next you see *how* those messages travel, in [03-transport-protocols.md](03-transport-protocols.md).
