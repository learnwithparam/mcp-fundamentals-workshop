# MCP Fundamentals Workshop

Teaching material: eleven steps from tool use by hand to an MCP server in Claude Code.
A learner must be able to clone it and run it.

## Commands
- `make setup`: make `.env` from `env.example`, then `uv sync`.
- `make test`: offline tests with a fake model, fake Wikipedia and fake arXiv.
- `make check`: the offline gate (`scripts/check.py`). It must print `check: 0 problems`.
- `make verify`: the paid proof on real models (`scripts/verify.py`, steps in `scripts/verify.toml`).
- `make help`: every step target.

## Layout
- `01` to `11`: the lessons. Markdown pages are read. Python files are run.
- `servers/`: the full Wikipedia server, the arXiv server and `wikipedia_api.py`.
- `llm.py`: the only file that calls a model or names one. Copied from the workshop kit. Do not edit.
- `server_config.json`: the servers for step 10. `.mcp.json`: the server for Claude Code in step 11.
- `scripts/drive.py`: runs a Streamlit step with no browser, for `verify.toml`.

## Rules
- Never break the first-run path. Change setup, then run it from a clean clone.
- Every model call goes through `llm.chat`. Keep each tool loop visible in the step file.
- Keep the hand-written tool schemas in steps 04 and 05. They are the lesson.
- A stdio server must never print to stdout.
- Plain English at grade 6, no em dashes. Pin versions, including `npx` packages.
