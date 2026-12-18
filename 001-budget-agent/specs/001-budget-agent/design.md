# 001 Budget Agent: Design

Version 1.1 · December 13, 2026 · Implements `001-budget-agent/requirements.md` (R1–R8)

## 1. Overview

```mermaid
flowchart LR
    U[You] --> CLI["lab budget ask / chat"]
    CLI --> CHAT[common.chat: run_ask / run_chat]
    CHAT --> BA[Budget Agent]
    BA -->|tool calls| T[calculate_budget_breakdown · analyze_spending_pattern · create_financial_chart · calculator]
    PF[common.providers.build_model] -.model.-> BA
    T --> PNG[(outputs/charts/*.png)]
```

### The agent loop (what to watch for)

For "I earn $5,000 a month. How should I split it?", `--show-messages` should show:

1. **user:** the question.
2. **assistant:** a `toolUse` block: `calculate_budget_breakdown` with `{"monthly_income": 5000}`.
3. **user:** a `toolResult` block with the tool's output. (Strands returns tool results to the model in a user-role message.)
4. **assistant:** the final answer, using $2,500, $1,500, and $1,000.

The model never runs code. It asks for a tool by name, with arguments that match the tool's schema. Strands builds that schema from the function's type hints and docstring, so docstrings matter.

## 2. Technology choices

- **Python 3.12** and **uv**.
- **Strands Agents SDK:** `strands-agents[anthropic,ollama]`. This project does not need `strands-agents-tools`: version 0.9.0 removed its `calculator` (and most of its classic tools), so you write a small, safe calculator yourself (§6).
- **Pydantic v2** (settings), **python-dotenv**, **matplotlib** (`Agg` backend), **pytest**, **ruff**, and **argparse** for the CLI.

**Strands API facts used today**, checked against `strands-agents` 1.69.0 and the docs in December 2026. Claude Code confirms each one against the installed version:

| Need | API |
|---|---|
| Agent and tool decorator | `from strands import Agent, tool` |
| Agent identity | `Agent(name=..., agent_id=..., description=...)` |
| Bedrock model | `from strands.models import BedrockModel` (`model_id`, `region_name`, `temperature`) |
| Anthropic model | `from strands.models.anthropic import AnthropicModel` (`client_args={"api_key": ...}`, `model_id`, `max_tokens`, `params`) |
| Ollama model | `from strands.models.ollama import OllamaModel` (`host`, `model_id`, `temperature`, `max_tokens`) |
| Calculator tool | Your own `@tool` (§6). `from strands_tools import calculator` raises `ImportError` in `strands-agents-tools` 0.9.0 |
| Conversation managers | `from strands.agent.conversation_manager import SummarizingConversationManager, SlidingWindowConversationManager` |
| Streaming | `async for event in agent.stream_async(prompt)`; text is in events with a `"data"` key |
| History | `agent.messages`: a list of `{"role": ..., "content": [blocks]}` |

References: https://strandsagents.com/docs/user-guide/quickstart/ and https://strandsagents.com/docs/user-guide/concepts/agents/conversation-management/

With Ollama, use a model that supports tool calling (for example `llama3.1`). Small local models call tools less reliably than hosted ones, which is worth noticing.

## 3. Repository layout after 001 Budget Agent

```
agent-lab/
├── CLAUDE.md
├── README.md
├── NOTES.md                    # per task: what was built, deviations, surprises
├── pyproject.toml              # uv-managed, exact pins; console script "lab"
├── uv.lock
├── .env.example
├── .gitignore
├── specs/                      # these specs
├── reference/lab/              # the lab's notebooks, for comparison only
├── src/agentlab/
│   ├── __init__.py
│   ├── cli.py                  # "lab" entry point; each project registers a subcommand
│   ├── common/                 # shared basics, reused by every project
│   │   ├── config.py           # Settings (Pydantic), loaded from env/.env
│   │   ├── providers.py        # build_model(role, settings)
│   │   ├── memory.py           # make_conversation_manager(settings, ratio, keep)
│   │   ├── messages.py         # format_messages(agent.messages)
│   │   ├── chat.py             # run_ask(agent, q), run_chat(agent): streaming, /history, /reset, /quit
│   │   └── errors.py           # friendly_error(exc) -> one-line message
│   └── budget_agent/
│       ├── tools.py            # calculate_budget_breakdown, analyze_spending_pattern, calculator
│       ├── charts.py           # create_financial_chart
│       ├── prompts.py          # BUDGET_PROMPT
│       ├── agent.py            # build_budget_agent(settings)
│       └── cli.py              # register(subparsers): "lab budget ask|chat"
├── data/budget_agent/          # (none needed today)
└── tests/
    ├── common/                 # config, providers, messages, errors
    └── budget_agent/           # tools, charts
```

Each later project (002-..., 003-...) adds `src/agentlab/<project_name>/`, `tests/<project_name>/`, and `data/<project_name>/`, and registers its subcommand in `agentlab/cli.py`.

## 4. Configuration (`common/config.py`)

`Settings` is a Pydantic model loaded from environment variables and `.env`, validated once at startup. Later projects add their own settings to the same class.

| Setting | Default | Notes |
|---|---|---|
| `AGENTLAB_PROVIDER` | none (required) | `bedrock`, `anthropic`, or `ollama` |
| `AGENTLAB_BEDROCK_MODEL_ID` | `us.amazon.nova-pro-v1:0` | US cross-Region inference profile, the lab's model |
| `AGENTLAB_AWS_REGION` | `us-east-1` | |
| `ANTHROPIC_API_KEY` | none | Only for `anthropic`; stored as `SecretStr` |
| `AGENTLAB_ANTHROPIC_MODEL_ID` | `claude-haiku-5-5` | Low cost; move up only if quality needs it |
| `AGENTLAB_OLLAMA_HOST` | `http://localhost:11434` | |
| `AGENTLAB_OLLAMA_MODEL_ID` | `llama3.1` | Must support tool calling |
| `AGENTLAB_MODEL_ID_<ROLE>` | none | Per-role override, for example `AGENTLAB_MODEL_ID_BUDGET` |
| `AGENTLAB_TEMPERATURE` | `0.0` | |
| `AGENTLAB_MAX_TOKENS` | `2048` | |
| `AGENTLAB_CONVERSATION_MANAGER` | `summarizing` | or `sliding` |
| `AGENTLAB_WINDOW_SIZE` | `20` | For `sliding` |
| `AGENTLAB_RUN_LIVE` | `0` | Enables `@pytest.mark.live` tests |

## 5. Provider factory (`common/providers.py`)

```python
def build_model(role: str, settings: Settings):
    model_id = settings.model_id_for(role)  # AGENTLAB_MODEL_ID_<ROLE> or the provider default
    match settings.provider:
        case "bedrock":
            from strands.models import BedrockModel

            return BedrockModel(
                model_id=model_id, region_name=settings.aws_region, temperature=settings.temperature
            )
        case "anthropic":
            from strands.models.anthropic import AnthropicModel

            return AnthropicModel(
                client_args={"api_key": settings.anthropic_api_key.get_secret_value()},
                model_id=model_id,
                max_tokens=settings.max_tokens,
                params={"temperature": settings.temperature},
            )  # confirm param name
        case "ollama":
            from strands.models.ollama import OllamaModel

            return OllamaModel(
                host=settings.ollama_host,
                model_id=model_id,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )
```

Imports are lazy, so a missing extra only matters when that provider is chosen. **Learning note:** the model is a dependency you can swap; the same agent behaves differently on different models.

## 6. Tools (`budget_agent/tools.py`, `charts.py`)

All tools are `@tool` functions. The docstring is the tool's description to the model and the type hints are its input schema. Each returns a short summary plus a compact JSON block, and returns an error string instead of raising.

- `calculate_budget_breakdown(monthly_income: float, needs_pct: float = 50, wants_pct: float = 30, savings_pct: float = 20) -> str`.
- `analyze_spending_pattern(monthly_income: float, category: str, amount: float, bucket: str = "wants") -> str`. Thresholds live in `SPENDING_THRESHOLDS = {"healthy": 0.25, "watch": 0.50}` (share of the bucket; above `watch` is `high`). Example: $800 dining on $5,000 income is 16% of income and 53% of the $1,500 wants bucket, so `high`; `healthy` is $375 or less.
- `create_financial_chart(data_dict: dict[str, float], chart_title: str = "Financial Chart") -> str`: `matplotlib.use("Agg")`, save to `outputs/charts/{slug}-{yyyymmdd-hhmmss}.png`, close the figure, return the path.
- `calculator(expression: str) -> str`: exact arithmetic on numbers with `+ - * / // % **` and parentheses. Parse with `ast.parse(expression, mode="eval")` and accept only `Expression`, `BinOp`, `UnaryOp`, and numeric `Constant` nodes; reject everything else (names, calls, attributes, strings) with an error string. Never use `eval` or `exec`. Cap the input length (200 characters) and exponents (for example, 100) so one call cannot hang the process. **Why write it:** `strands-agents-tools` 0.9.0 removed its `calculator`, and its suggested replacement is the vended `shell` tool, which this repository never gives an agent (see CLAUDE.md).

## 7. Budget Agent (`budget_agent/agent.py`)

```python
def build_budget_agent(settings: Settings) -> Agent:
    return Agent(
        name="budget",
        agent_id="budget",
        description="Budgeting, spending analysis, savings targets, and budget charts.",
        model=build_model("budget", settings),
        system_prompt=BUDGET_PROMPT,
        tools=[
            calculate_budget_breakdown,
            analyze_spending_pattern,
            create_financial_chart,
            calculator,
        ],
        conversation_manager=make_conversation_manager(
            settings, summary_ratio=0.5, preserve_recent=3
        ),
        callback_handler=None,  # common.chat streams the text itself
    )
```

`make_conversation_manager` returns `SummarizingConversationManager(summary_ratio=..., preserve_recent_messages=...)`, or `SlidingWindowConversationManager(window_size=...)` when configured. Summarizing makes an extra model call when it compacts history; sliding does not.

`BUDGET_PROMPT` combines the lab's notebook prompt and its exported `budget_agent.py` prompt: a personal-finance assistant for budgeting, spending discipline, and trends; concise, actionable answers with 2–3 specific steps; always use tools for arithmetic; investment advice is outside its role. A later project reuses this agent as a specialist, so keep it importable.

## 8. Shared chat helpers (`common/chat.py`, `messages.py`, `errors.py`)

- `run_ask(agent, question, show_messages=False)` and `run_chat(agent)` work for any Strands agent, so later projects reuse them.
- Streaming uses `stream_async` and prints events with `"data"`. No sleeps (lab lesson #10).
- Chat commands: `/history`, `/reset` (clears `agent.messages`), `/quit`.
- `format_messages` prints each message's role, then each block: text, `toolUse` (name and arguments), or `toolResult` (status and the first lines).
- `friendly_error` maps provider exceptions to one line (for example "Ollama is not running at http://localhost:11434"). `--verbose` shows the stack trace.

## 9. Concepts this project exercises

| Concept | Where |
|---|---|
| The agent loop | `--show-messages` |
| Tool specs from docstrings and type hints | `@tool` functions |
| Prompts shape behavior but do not enforce it | `BUDGET_PROMPT` (a later project adds enforcement) |
| Short-term memory and context windows | Summarizing vs. sliding managers |
| Streaming | `stream_async` |
| The model as a swappable dependency | Provider factory |
