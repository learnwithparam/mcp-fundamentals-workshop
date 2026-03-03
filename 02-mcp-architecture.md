# MCP Architecture

Now that you know *why* MCP exists, let's look at *how* it works. MCP uses a client-server architecture with three key roles and three core capabilities.

---

## The Three Roles

### Host
The application your user interacts with. This is the AI app itself — Claude Desktop, an IDE like Cursor, or the custom DevTools Assistant we're building in this workshop. The host contains one or more MCP clients.

### MCP Client
Lives inside the host. Each client maintains a 1:1 connection with one MCP server. If your host talks to 3 servers, it has 3 clients internally. The client handles the protocol: connecting, discovering capabilities, and routing tool calls.

### MCP Server
A lightweight program that exposes specific capabilities. Each server wraps one data source or service — Wikipedia, arXiv, your internal docs, etc. Servers are where the actual work happens: searching, fetching, transforming data.

```mermaid
graph LR
    subgraph Host ["Host (Your AI App)"]
        C1[MCP Client 1]
        C2[MCP Client 2]
        C3[MCP Client 3]
    end

    S1[arXiv<br/>MCP Server]
    S2[Wikipedia<br/>MCP Server]
    S3[Filesystem<br/>MCP Server]

    C1 -- "MCP Protocol" --> S1
    C2 -- "MCP Protocol" --> S2
    C3 -- "MCP Protocol" --> S3
```

Notice the 1:1 pattern: each client talks to exactly one server. The host orchestrates everything and decides which server to route requests to.

---

## The Three Capabilities

Every MCP server can expose three types of capabilities. Think of them as different ways your server can help the AI:

### 1. Tools (Model-controlled)
Functions the LLM can call to *do things*. The LLM decides when and how to use them based on the user's query.

Examples:
- `search_papers(topic, max_results)` — search arXiv
- `get_article_content(title)` — fetch a Wikipedia article
- `send_message(channel, text)` — post to Slack
- `create_issue(title, body)` — create a JIRA ticket

Tools are the most common capability and what we'll focus on first (steps 04-08).

### 2. Resources (Application-controlled)
Read-only data the server exposes, similar to GET endpoints in REST. The application (not the LLM) decides when to read them. Resources provide context without side effects.

Examples:
- `wiki://topics` — list of all cached Wikipedia topics
- `wiki://python` — articles about Python
- `file:///logs/app.log` — application log file
- `db://users/schema` — database schema

Resources are great for providing background context to the LLM before it makes decisions.

### 3. Prompts (User-controlled)
Pre-defined templates for common AI interactions. The user selects which prompt to use. Think of them as "recipes" the server provides.

Examples:
- "Summarize this Wikipedia topic for a beginner"
- "Compare two research papers"
- "Generate quiz questions from an article"

Prompts give server authors a way to share expert-crafted workflows.

### When to Use What?

| Capability | Controlled by | Side effects? | Use case |
|-----------|--------------|--------------|----------|
| **Tools** | LLM | Yes (search, write, send) | Actions the AI decides to take |
| **Resources** | Application | No (read-only) | Context and background data |
| **Prompts** | User | No (templates) | Pre-built workflows and recipes |

We'll build all three in this workshop. Steps 04-08 focus on Tools. Step 09 covers Resources and Prompts.

---

## How Messages Flow

When a user asks "Find me papers about transformers," here's what happens:

```mermaid
sequenceDiagram
    participant User
    participant Host as Host (AI App)
    participant Client as MCP Client
    participant Server as MCP Server

    Note over Host,Server: 1. Connection (happens once at startup)
    Client->>Server: Initialize connection
    Server->>Client: Here are my capabilities (tools, resources, prompts)

    Note over User,Server: 2. Query processing
    User->>Host: "Find me papers about transformers"
    Host->>Host: LLM decides to call search_papers tool

    Note over Host,Server: 3. Tool execution
    Host->>Client: Call search_papers(topic="transformers")
    Client->>Server: JSON-RPC request
    Server->>Server: Execute search_papers()
    Server->>Client: JSON-RPC response (paper IDs)
    Client->>Host: Tool results

    Note over User,Server: 4. Response
    Host->>Host: LLM formats results into natural language
    Host->>User: "I found 5 papers about transformers..."
```

The key insight: the LLM never talks directly to the MCP server. The host acts as the orchestrator — it gets the tool list from MCP, passes them to the LLM, and routes the LLM's tool calls back through MCP.

---

## Under the Hood: JSON-RPC

MCP uses JSON-RPC 2.0 for all communication. You won't write this by hand (the SDK handles it), but understanding the format helps with debugging:

**Request** (client asks server to call a tool):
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

**Response** (server returns the result):
```json
{
  "jsonrpc": "2.0",
  "id": "req-123",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "[\"2401.12345\", \"2401.67890\"]"
      }
    ]
  }
}
```

---

## Next: Transport Protocols

Now you know *what* gets sent (JSON-RPC messages between hosts, clients, and servers). Next we'll look at *how* those messages travel — the three transport protocols MCP supports.
