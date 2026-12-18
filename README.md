# agentlab

Learning agentic AI, one agent per project, with the Strands Agents SDK.

## Setup

```bash
uv sync                      # install Python 3.12 deps from uv.lock
cp .env.example .env         # then fill in your provider settings
uv run lab --version
uv run ruff check . && uv run ruff format --check . && uv run pytest
```

## Projects

- 001 Budget Agent (in progress). Specs: `specs/001-budget-agent/`.
