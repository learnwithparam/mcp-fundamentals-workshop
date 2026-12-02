# Why MCP?

## The story

You build a DevTools assistant for your team. It finds research papers on arXiv. It looks up terms on Wikipedia. It works well.

Then the asks start. "Can it search our docs too?" You write one more link to one more system. "What about Slack?" One more. "And our tickets?" One more. Each link needs its own:

- sign-in code
- code that calls the API
- a tool schema, so the model knows the tool exists
- code that reads replies and handles errors
- code that runs the tool and routes the call

Now you have five links, and each one is about 200 lines of glue. A teammate builds a code review bot. It needs the same five links. Your code is tied to your assistant, so they write it all again.

This is the **M x N problem**.

---

## The M x N problem

Every AI app (M) needs its own link to every data source (N).

```mermaid
graph LR
    subgraph AI_Apps ["AI apps (M)"]
        App1[DevTools Assistant]
        App2[Code Review Bot]
        App3[Onboarding Agent]
    end

    subgraph Data_Sources ["Data sources (N)"]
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

Three apps and five sources make **15 links** to build and keep alive. Add one app and you write five more. Add one source and you write three more.

## What MCP changes

The **Model Context Protocol (MCP)** is an open set of rules. It says how an AI app talks to outside tools and data. Think of USB. Any device plugs into any computer, because both follow the same rules.

With MCP, each source gets one **server**. Each app gets one **client**. Any client can talk to any server.

```mermaid
graph LR
    subgraph AI_Apps ["AI apps"]
        App1[DevTools Assistant]
        App2[Code Review Bot]
        App3[Onboarding Agent]
    end

    MCP((MCP))

    subgraph MCP_Servers ["MCP servers"]
        S1[arXiv server]
        S2[Wikipedia server]
        S3[Docs server]
        S4[Slack server]
        S5[JIRA server]
    end

    App1 --> MCP
    App2 --> MCP
    App3 --> MCP
    MCP --> S1
    MCP --> S2
    MCP --> S3
    MCP --> S4
    MCP --> S5
```

Now you build 3 clients and 5 servers, so 8 pieces in place of 15. The Wikipedia server works with your assistant, with the review bot, and with apps nobody has built yet.

---

## Rules you already know

MCP is not a new idea. It is an old pattern used for AI.

| Protocol | What it makes the same | Example |
|----------|-------------|---------|
| **REST** | How web apps talk to back ends | Any front end can call any REST API |
| **LSP** | How editors talk to language tools | VS Code and Neovim use the same Go language server |
| **MCP** | How AI apps talk to outside systems | Claude Code, Claude Desktop and your own agent use the same server |

---

## Who builds MCP servers?

Anyone can. Often the company behind a service ships an official server, as GitHub and Stripe do. People also share servers for popular tools. And you can write your own for any service inside your company. That is what you do here.

## MCP or a plain API call?

With a plain API call, you write the schema, the sign-in and the wiring yourself. With MCP, the server tells the client what it offers. The client finds the tools and uses them. You write no glue for each new source.

## MCP or tool use?

**Tool use** is something the model can do: it picks a function and its inputs. MCP is the set of rules around it. It covers how the app finds tools and how it calls them.

Tool use is the hand that reaches for a screwdriver. MCP is the handle that fits every screwdriver.

---

## What you build

You build the DevTools assistant one step at a time:

1. **Steps 04 and 05**: wire tools by hand for arXiv and Wikipedia, and feel the glue pile up.
2. **Step 06**: build an MCP server and see how little code it takes.
3. **Steps 07 and 08**: connect to that server with a client, first with no model, then with one.
4. **Step 09**: add resources and prompts to the server.
5. **Step 10**: connect to many servers at once. A new source is one entry in a config file.
6. **Step 11**: plug the same server into Claude Code.

By the end, you will feel the gap between "wire it all by hand" and "plug in any server."
