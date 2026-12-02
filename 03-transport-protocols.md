# Transports

A **transport** is the road the messages take between a client and a server. MCP has two today. This page shows how to choose.

---

## Quick guide

| Question | Answer | Use |
|----------|--------|-----|
| Does the server run on the same computer as the client? | Yes | **stdio** |
| Does the server run somewhere else, or serve many clients? | Yes | **Streamable HTTP** |

In this workshop, steps 06, 07 and 10 use stdio. Steps 08 and 10 use Streamable HTTP. Step 11 shows both inside Claude Code.

---

## 1. stdio (standard input and output)

The client starts the server as a child process. They talk through the server's input and output streams. It works like a pipe in your terminal.

```
Client  --stdin-->  Server process
Client  <--stdout-- Server process
```

**How it works**: the client runs a command, for example `uv run python 06-build-mcp-server.py`. It writes JSON-RPC messages to the server's input and reads replies from its output.

**When to use it**: local tools, command line apps, and any time the client and server share one computer.

**Good parts**: no network setup, fast, and easy to debug.

**Limits**: local only. Each client starts its own copy of the server.

**One rule**: a stdio server must never print to its output stream. Those bytes belong to the protocol. A stray `print()` breaks the connection.

---

## 2. Streamable HTTP

The server runs as a web service with one address, such as `http://localhost:8000/mcp`. The client sends each message as an HTTP POST to that address.

```
Client  --POST /mcp-->  Server (HTTP)
Client  <--JSON or stream--  Server
```

**How it works**: the server can answer with plain JSON. For a long job, it can keep the reply open and stream events. It can also give the client a session id, so later requests join the same session.

**When to use it**: a server on another machine, a server many people share, or one you run in the cloud.

**Good parts**: works with normal web tools, such as load balancers and sign-in. One address does it all.

**Limits**: you run and secure a web service. That is more work than stdio.

### What happened to SSE?

Older guides use a transport called **SSE** (server-sent events). It needed two addresses: one stream to get events and one more to post messages.

Streamable HTTP took its place in the 2025 version of the spec. The SDK still has SSE for old servers. Do not use it for new ones.

---

## Side by side

| | stdio | Streamable HTTP |
|--------|-------|-----------------|
| **Road** | stdin and stdout | HTTP, one address |
| **Setup** | None | A web server |
| **Who connects** | One client, which starts the server | Many clients, over the network |
| **Best for** | Local tools | Shared and remote servers |

---

## In code: the transport is one line

Switching the transport does not change your tools. Look at the end of `06-build-mcp-server.py`:

```python
if "--http" in sys.argv:
    mcp.run("streamable-http")   # serves http://localhost:8000/mcp
else:
    mcp.run("stdio")             # a client starts it and talks over stdin and stdout
```

On the client side it is one line too. The `Client` class takes a command or an address:

```python
Client(StdioServerParameters(command="python", args=["06-build-mcp-server.py"]))  # stdio
Client("http://localhost:8000/mcp")                                            # Streamable HTTP
```

Same tools, same resources, same prompts. Only the road changes.

---

## The picture

```mermaid
graph LR
    subgraph Client side
        C[Client]
    end
    subgraph Local ["Same computer"]
        P[Server process]
    end
    subgraph Remote ["Any computer"]
        H[Server at /mcp]
    end
    C -- "stdin and stdout" --> P
    C -- "HTTP POST" --> H
```

---

## Next steps

You now know the why (the M x N problem), the what (roles and the three kinds) and the how (transports). Time to write code.

In steps 04 and 05 you wire tools by hand: schemas, a map of names, and a loop. That pain makes the relief in steps 06 to 08 feel real.
