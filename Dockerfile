FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/

WORKDIR /workspace
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev

COPY . .
ENV PATH="/workspace/.venv/bin:$PATH" PYTHONUNBUFFERED=1

EXPOSE 8501
CMD ["sh", "-c", "python 06-build-mcp-server.py --http & streamlit run 08-mcp-client-single.py --server.address=0.0.0.0"]
