# 001 Budget Agent

Part of [AI Agents](../README.md), a series of agent projects.

Learning agentic AI, one agent per project, with the [Strands Agents SDK](https://strandsagents.com).

The first project is a **Budget Agent**: a personal-finance assistant you talk to in the terminal.
It splits an income with the 50/30/20 rule, flags spending that's too high, does exact
arithmetic, draws pie charts, and remembers the conversation.

```text
$ uv run lab budget ask "I make $5,000 a month and spend $800 on dining out. Is this too much?"

Yes, at $800 a month, dining out is high. It's 16% of your income, and that's more than half
of your $1,500 wants budget. A healthy limit for this category is $375 a month...
```

## How it works

### The parts

```mermaid
flowchart LR
    U([You]) -->|"lab budget ask / chat"| CLI["lab command<br/>cli.py"]
    CLI --> CHAT["chat.py<br/>streams the answer"]
    CHAT --> AGENT["Budget Agent<br/>agent.py"]

    subgraph AG["The agent = model + prompt + tools"]
        AGENT --- PROMPT["System prompt<br/>prompts.py"]
        AGENT --- MEM["Short-term memory<br/>memory.py"]
        AGENT -->|tool calls| TOOLS["Tools<br/>calculate_budget_breakdown<br/>analyze_spending_pattern<br/>calculator<br/>create_financial_chart"]
    end

    ENV[(".env<br/>provider, model, key")] --> CFG["config.py<br/>reads + checks settings"]
    CFG --> PF["providers.py<br/>builds the model"]
    PF -.->|model| AGENT
    PF -.-> LLM{{"Claude / Bedrock / Ollama"}}
    TOOLS --> PNG[("outputs/charts/*.png")]
```

- **`.env` decides which model.** `config.py` reads and checks it once at startup, and
  `providers.py` builds the matching model. The agent code never names a provider, so switching
  from Claude to a free local model is a one-line change in `.env`.
- **The agent is a model plus a system prompt plus tools.** Strands runs the loop that connects
  them.
- **Tools are plain Python functions.** Their docstrings and type hints become the description
  the model reads, so the model knows when and how to call them.

### The agent loop

The model never runs code. It asks for a tool by name, Strands runs the Python function, and the
result goes back to the model. This is a real run (`--show-messages`) where the agent chains two
tools on its own:

```mermaid
sequenceDiagram
    actor You
    participant S as Strands (agent loop)
    participant M as Claude
    participant T as Python tools

    You->>S: "I earn $6,000. Split it 50/30/20 and show me a chart."
    S->>M: question + system prompt + tool descriptions
    M-->>S: tool request: calculate_budget_breakdown(monthly_income=6000)
    S->>T: run calculate_budget_breakdown
    T-->>S: needs $3,000, wants $1,800, savings $1,200
    S->>M: tool result (sent as a "user" message)
    M-->>S: tool request: create_financial_chart({Needs: 3000, Wants: 1800, Savings: 1200})
    S->>T: run create_financial_chart
    T-->>S: saved outputs/charts/50-30-20-budget-....png
    S->>M: tool result
    M-->>S: final answer with the numbers and 2-3 next steps
    S-->>You: answer streams to the terminal
```

Strands repeats the middle part as many times as the model asks for tools, then stops when the
model answers. See it for yourself with `--show-messages`.

### Memory

The model remembers nothing between requests. To hold a conversation, the agent sends the whole
chat so far (`agent.messages`) with every new question; `/reset` empties that list. Long chats
would eventually overflow the model's context window, so `memory.py` keeps it in check:

- **`summarizing`** (default): when the context is 70% full, the model summarizes everything
  except the newest 3 messages.
- **`sliding`**: keep only the newest `AGENTLAB_WINDOW_SIZE` messages and drop the rest.

This is short-term memory only: a chat is forgotten when you quit. Saving conversations across
runs is the next project.

## Setup

You need macOS, Linux or Windows, and [uv](https://docs.astral.sh/uv/), which installs Python
3.12 and every dependency for you.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # install uv (once per machine)

git clone git@github.com:imniladrib/ai-agents.git
cd ai-agents/001-budget-agent
uv sync                     # Python 3.12 + exact dependency versions from uv.lock
cp .env.example .env        # then choose a provider and fill it in (below)
uv run lab --version        # agentlab 0.1.0 (strands-agents 1.70.0)
```

`.env` is git-ignored: your API key never leaves your machine. Never put a key anywhere else.

## Choosing a model provider

Set `AGENTLAB_PROVIDER` in `.env` to one of these:

| Provider | What you need | Cost |
|---|---|---|
| `anthropic` | An API key from [platform.claude.com](https://platform.claude.com) in `ANTHROPIC_API_KEY`. A claude.ai subscription doesn't include API access. | Billed per token. The default model, `claude-haiku-5-5`, is the lowest-cost Claude: a question costs about a cent or less. |
| `bedrock` | An AWS account with Bedrock model access, and AWS credentials (`aws configure`). | Billed per token to your AWS account. |
| `ollama` | [Ollama](https://ollama.com) running locally, with a model that supports tool calling (`ollama pull llama3.1`). | Free. Runs on your machine. Small models call tools less reliably. |

Optional: `AGENTLAB_MODEL_ID_BUDGET=claude-sonnet-5-5` gives only the budget agent a different
model. Every setting is listed, with its default, in [`.env.example`](.env.example).

## Using it

```bash
# One question, one answer
uv run lab budget ask "I earn $5,000 a month. How should I split it?"

# ...and see every message in the agent loop afterwards
uv run lab budget ask --show-messages "I spend $800 on dining out on a $5,000 income. Too much?"

# A conversation that remembers earlier turns
uv run lab budget chat
#   /history  show the conversation as the model sees it
#   /reset    forget everything
#   /quit     leave (Ctrl+D works too)

# Show which provider and model are used, and full tracebacks on errors
uv run lab --verbose budget ask "..."
```

Charts are saved to `outputs/charts/`. If something goes wrong, you get one line that says what to
do, for example `Ollama is not running at http://localhost:11434. Start the Ollama app, or run
ollama serve.`

## Development

```bash
uv run pytest                                   # offline tests: free, no network
AGENTLAB_RUN_LIVE=1 uv run pytest               # also run live tests (calls the real model)
uv run ruff check . && uv run ruff format .     # lint and format
```

Offline tests use fake models and fake agents, so they're free and fast. Tests marked
`@pytest.mark.live` call the provider in `.env` and are skipped unless `AGENTLAB_RUN_LIVE=1`.

```text
src/agentlab/
├── cli.py               the `lab` command; each project registers a subcommand
├── common/              shared by every project
│   ├── config.py        settings from .env, checked once (pydantic-settings)
│   ├── providers.py     build_model(role, settings): the swappable model
│   ├── memory.py        short-term memory strategies
│   ├── chat.py          run_ask / run_chat, streaming
│   ├── messages.py      --show-messages and /history output
│   └── errors.py        one-line error messages
└── budget_agent/        001 Budget Agent
    ├── tools.py         budget, spending and calculator tools
    ├── charts.py        pie chart tool
    ├── prompts.py       the system prompt
    ├── agent.py         build_budget_agent(settings)
    └── cli.py           lab budget ask | chat
```

Each project starts from specs in `specs/<project>/`: requirements, then design, then tasks.
`NOTES.md` records what was built, where it departed from the specs, and what was learned.

## Projects

- **001 Budget Agent** (done): one agent, four tools, streaming chat, short-term memory.
  Specs: [`specs/001-budget-agent/`](specs/001-budget-agent/).
- **002 Sessions and long-term memory** (next): save conversations to files with Strands'
  `FileSessionManager`, then remember facts across chats.
