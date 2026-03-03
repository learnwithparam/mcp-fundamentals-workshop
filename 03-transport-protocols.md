# Transport Protocols

MCP supports three ways to send messages between clients and servers. Each is suited for different scenarios. Here's how to choose.

---

## Quick Decision Guide

| Question | Answer | Use |
|----------|--------|-----|
| Server on the same machine? | Yes | **STDIO** |
| Server on a remote machine? | Yes, and it's a simple setup | **SSE** |
| Going to production? | Yes | **Streamable HTTP** |

For this workshop, we'll use STDIO for most examples (simplest) and SSE for the Streamlit UI demos.

---

## 1. STDIO (Standard Input/Output)

The client launches the server as a subprocess. They communicate through stdin/stdout — the same way piping works in your terminal.

```
Client  --stdin-->  Server Process
Client  <--stdout-- Server Process
```

**How it works**: The client starts the server with a command (e.g., `uv run python servers/wikipedia-server-stdio.py`), then sends JSON-RPC messages to its stdin and reads responses from its stdout.

**When to use**: Local development, CLI tools, when client and server are on the same machine.

**Advantages**: Zero network config, minimal latency, easy to debug.

**Limitations**: Local only, one client per server process.

**Workshop usage**: Steps 06, 07 (client basics), Step 10 (multi-server).

---

## 2. SSE (Server-Sent Events)

HTTP-based protocol with two endpoints: the client sends messages via POST and receives streaming responses via a persistent GET connection.

```
Client  --POST /message-->  Server (HTTP)
Client  <--GET /sse-------  Server (event stream)
```

**How it works**: The server runs as an HTTP service. The client opens an SSE connection for receiving events, and POSTs messages to a separate endpoint.

**When to use**: Remote servers, web-based applications, when you need HTTP compatibility.

**Advantages**: Works through HTTP proxies, auto-reconnection, browser-compatible.

**Limitations**: Being superseded by Streamable HTTP. Two separate endpoints can be awkward.

**Workshop usage**: Step 08 (single-server Streamlit client).

---

## 3. Streamable HTTP (Recommended for Production)

The modern approach. Uses standard HTTP with optional SSE streaming, session management, and support for horizontal scaling.

```
Client  --POST /mcp-->  Server (HTTP)
Client  <--SSE/JSON---  Server (flexible response)
```

**How it works**: Single endpoint. Server can respond with plain JSON (for simple responses) or upgrade to SSE (for streaming). Supports session IDs for stateful conversations and event replay for reconnection.

**When to use**: Production deployments, distributed systems, when you need scalability.

**Advantages**: Horizontal scaling, connection resumability, load balancer support, flexible response format.

**Limitations**: More complex to set up than STDIO.

**Workshop usage**: Referenced in the full server variants (`servers/wikipedia-server-full-http.py`).

---

## Comparison Table

| Aspect | STDIO | SSE | Streamable HTTP |
|--------|-------|-----|-----------------|
| **Transport** | stdin/stdout | HTTP GET/POST | HTTP (single endpoint) |
| **Setup** | Zero config | HTTP server | HTTP server + sessions |
| **Scalability** | 1:1 process | Limited | Horizontal (multi-node) |
| **Resumability** | No | No | Yes |
| **Best for** | Local dev | Simple remote | Production |
| **Status** | Stable | Being replaced | Recommended |

---

## In Code: Changing Transport Is One Line

One of MCP's design wins is that switching transports doesn't change your server logic. Compare these three server files — the only difference is the last line:

```python
# STDIO — servers/wikipedia-server-stdio.py
mcp.run(transport='stdio')

# SSE — servers/wikipedia-server-sse.py
mcp.run(transport='sse')          # listens on port 8000

# Streamable HTTP — servers/wikipedia-server-full-http.py
mcp.run(transport='streamable-http')  # production-ready
```

Same tools, same resources, same prompts. The protocol handles the rest.

---

## Architecture Diagram

```mermaid
graph TB
    subgraph "MCP Client"
        C[Client Application]
        CS[ClientSession]
        CT1[STDIO Transport]
        CT2[SSE Transport]
        CT3[Streamable HTTP Transport]
    end

    subgraph "Transport Layer"
        STDIO[STDIO Protocol<br/>stdin/stdout]
        SSE[SSE Protocol<br/>HTTP GET/POST]
        SHTTP[Streamable HTTP<br/>HTTP with Sessions]
    end

    subgraph "MCP Server"
        ST1[STDIO Server]
        ST2[SSE Server]
        ST3[Streamable HTTP Server]
        SS[ServerSession]
        S[Server Application<br/>Tools/Resources/Prompts]
    end

    C --> CS
    CS --> CT1
    CS --> CT2
    CS --> CT3

    CT1 <--> STDIO
    CT2 <--> SSE
    CT3 <--> SHTTP

    STDIO <--> ST1
    SSE <--> ST2
    SHTTP <--> ST3

    ST1 --> SS
    ST2 --> SS
    ST3 --> SS
    SS --> S

    classDef recommended fill:#e1f5fe,stroke:#01579b,stroke-width:3px
    class SHTTP,ST3,CT3 recommended
```

---

## Next Steps

Now you understand the what (architecture), the how (transport), and the why (M x N problem). Time to write code!

In steps 04-05, you'll build tool integrations the manual way — defining schemas by hand, mapping functions, handling execution. This is the "pain" that makes MCP's "relief" feel real in steps 06-08.
