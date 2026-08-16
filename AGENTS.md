# MCP Fundamentals Workshop

Welcome to the **MCP Fundamentals Workshop** by [learnwithparam.com](https://learnwithparam.com)!

**This is teaching material, not a product.** The bar is that a learner can clone it and run it.
Optimise for a working first command and a clear error when something is missing, not for architecture.

## Running it

```bash
make help
make setup
make install
make test
make up
```

All targets: `help`, `setup`, `install`, `run-server-arxiv`, `run-server-wiki-stdio`, `run-server-wiki-sse`, `run-server-wiki-full-stdio`, `run-server-wiki-full-sse`, `run-server-wiki-full-http`, `run-tool-use-arxiv`, `run-tool-use-wiki`, `run-build-server`, `run-client-basics`, `run-client-single` ....

Python project (`pyproject.toml`). Use the repo's own virtualenv; never install into the system
interpreter.

## Rules

- **Never break the first-run path.** A learner hitting an error in step one abandons the workshop.
  If you change setup, run it from a clean clone before calling it done.
- **Explanations belong in the README and in notebook prose**, not in long code comments. The code is
  the lesson; it should read as the clearest version of the idea.
- **No em dashes** in prose, per the house rules in
  `/Users/param/.claude/skills/lwp-shared/house-rules.md`.
- **Pin what you can.** A workshop that worked last term and breaks this term because an upstream
  package moved is the most common failure here.
