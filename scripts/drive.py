"""Run a Streamlit step with no browser. Click, type, then print what the page shows.

  python scripts/drive.py 04-tool-use-arxiv.py --click Submit
  python scripts/drive.py 08-mcp-client-single.py --server 06-build-mcp-server.py --click Connect --chat "What is MCP?"

--server starts that file with --http before the page runs, and stops it at the end.
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def wait_for_port(port: int = 8000, seconds: int = 30) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.3)
    raise SystemExit(f"Nothing answered on port {port} after {seconds} seconds.")


def page_text(app: AppTest) -> list[str]:
    lines = [f"[tool] {box.label}" for box in app.expander]
    for kind in ("title", "markdown", "warning", "info", "error", "json"):
        lines += [f"[{kind}] {element.value}" for element in getattr(app, kind)]
    return lines


def drive(page: str, steps: list[tuple[str, str]]) -> int:
    app = AppTest.from_file(str(ROOT / page), default_timeout=300)
    app.run()
    for action, value in steps:
        if action == "--click":
            next(button for button in app.button if button.label == value).click().run()
        elif action == "--chat":
            app.chat_input[0].set_value(value).run()
        elif action == "--text":
            app.text_input[0].input(value).run()
        else:
            raise SystemExit(f"Unknown action {action}")
        if app.exception or app.error:
            break
    print("\n".join(page_text(app)))
    for problem in list(app.exception) + list(app.error):
        print(f"FAILED: {problem.value}", file=sys.stderr)
    return 1 if len(app.exception) or len(app.error) else 0


def main(arguments: list[str]) -> int:
    page, rest = arguments[0], arguments[1:]
    pairs = list(zip(rest[::2], rest[1::2]))
    server_files = [value for action, value in pairs if action == "--server"]
    steps = [(action, value) for action, value in pairs if action != "--server"]
    servers = [subprocess.Popen([sys.executable, file, "--http"], cwd=ROOT) for file in server_files]
    try:
        if servers:
            wait_for_port()
        return drive(page, steps)
    finally:
        for server in servers:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
