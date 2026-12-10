# Smart Logistics Control Tower

## Setup

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked
```

## Run

```bash
uv run streamlit run laptop-support/app.py
```

To run the MCP server entry point:

```bash
uv run python laptop-support/mcp_server.py
```
