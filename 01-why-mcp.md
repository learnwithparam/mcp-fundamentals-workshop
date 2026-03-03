# Why MCP?

## The Scenario

You're building a DevTools AI Assistant — an internal tool that helps your engineering team find research papers, look up technical concepts, and stay current with the field. It works great.

Then product asks: "Can it also search our internal docs?" Sure, you write another integration. "What about Slack messages?" Another one. "JIRA tickets?" Another one. Each integration needs its own:

- Authentication logic
- API client code
- Tool schema definitions (so the LLM knows what's available)
- Response parsing and error handling
- Execution and routing code

You now have 5 integrations, each with ~200 lines of custom glue code. A new teammate wants to build a different AI app — a code review bot. They need the same integrations but have to rewrite everything from scratch because your code is tightly coupled to your assistant.

This is the **M x N problem**.

---

## The M x N Problem

Every AI application (M) needs a custom integration for every data source (N).

```mermaid
graph LR
    subgraph AI_Apps ["AI Applications (M)"]
        App1[DevTools Assistant]
        App2[Code Review Bot]
        App3[Onboarding Agent]
    end

    subgraph Data_Sources ["Data Sources (N)"]
        DS1[arXiv Papers]
        DS2[Wikipedia]
        DS3[Internal Docs]
        DS4[Slack]
        DS5[JIRA]
    end

    App1 --- DS1
    App1 --- DS2
    App1 --- DS3
    App1 --- DS4
    App1 --- DS5
    App2 --- DS1
    App2 --- DS2
    App2 --- DS3
    App2 --- DS4
    App2 --- DS5
    App3 --- DS1
    App3 --- DS2
    App3 --- DS3
    App3 --- DS4
    App3 --- DS5
```

3 apps x 5 sources = **15 custom integrations** to build and maintain. Add one more app? That's 5 more integrations. Add one more source? That's 3 more.

## The MCP Solution

**Model Context Protocol (MCP)** is an open protocol that standardizes how AI applications connect to external tools and data sources. Think of it like USB for AI apps — any device (server) plugs into any computer (client) through the same interface.

```mermaid
graph LR
    subgraph AI_Apps ["AI Applications"]
        App1[DevTools Assistant]
        App2[Code Review Bot]
        App3[Onboarding Agent]
    end

    subgraph MCP_Servers ["MCP Servers"]
        S1[arXiv MCP Server]
        S2[Wikipedia MCP Server]
        S3[Internal Docs MCP Server]
        S4[Slack MCP Server]
        S5[JIRA MCP Server]
    end

    App1 -- MCP --> S1
    App1 -- MCP --> S2
    App1 -- MCP --> S3
    App1 -- MCP --> S4
    App1 -- MCP --> S5
    App2 -- MCP --> S1
    App2 -- MCP --> S2
    App2 -- MCP --> S3
    App2 -- MCP --> S4
    App2 -- MCP --> S5
    App3 -- MCP --> S1
    App3 -- MCP --> S2
    App3 -- MCP --> S3
    App3 -- MCP --> S4
    App3 -- MCP --> S5
```

Same diagram, but now every connection uses the same protocol. The MCP server for Wikipedia works with *any* MCP client — your assistant, the code review bot, or a tool someone hasn't built yet.

---

## Protocols You Already Know

MCP isn't a new idea — it's a proven pattern applied to AI:

| Protocol | Standardizes | Example |
|----------|-------------|---------|
| **REST APIs** | How web apps talk to backends | Any frontend can call any REST API |
| **LSP** | How IDEs talk to language tools | VS Code, Neovim, Emacs all use the same Go language server |
| **MCP** | How AI apps talk to external systems | Claude Desktop, your custom agent, any MCP client can use the same server |

---

## Who Builds MCP Servers?

Anyone! Often the service provider publishes an official MCP server for their platform (e.g., Stripe, GitHub, Slack). The open-source community also builds and shares servers for popular tools. And you can write your own to wrap any internal service or API — which is exactly what we'll do in this workshop.

## MCP vs "Just Calling an API"

When you call an API directly, you write custom schemas, handle auth, and wire up execution yourself. With MCP, the server advertises its capabilities (tools, resources, prompts) through the protocol, and any MCP client discovers and uses them with zero custom integration code.

## MCP vs Tool Use

Tool use is an LLM capability — the model decides *which* function to call and with what arguments. MCP is the protocol that handles *discovery* (what tools exist?) and *execution* (how to call them and return results). Tool use is the brain deciding to use a screwdriver; MCP is the standardized handle that fits any screwdriver into any hand.

---

## What We'll Build in This Workshop

We'll build a DevTools AI Assistant step by step:

1. **Steps 04-05**: Build tool integrations the hard way (manual schemas, manual wiring) for arXiv and Wikipedia
2. **Step 06**: Build an MCP server from scratch — see how little code it takes
3. **Steps 07-08**: Connect to that server with an MCP client — all the manual work disappears
4. **Step 09**: Add Resources and Prompts to make the server even more capable
5. **Step 10**: Connect to multiple servers at once — add a new data source with one config line

By the end, you'll feel the difference between "integrate everything by hand" and "plug in any server instantly."
