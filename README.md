# AI Agents

Learning agentic AI by building one agent per project, in order. Each project lives in its own
numbered folder, is self-contained (its own code, tests, specs, notes and README), and adds one
new idea to the last.

| # | Project | What it teaches | Status |
|---|---|---|---|
| 001 | [Budget Agent](001-budget-agent/) | The agent loop: model + prompt + tools, tool calling, streaming chat, short-term memory, swappable model providers | Done |
| 002 | [HR Onboarding Agent](002-hr-onboarding-agent/) | Saved sessions, agent state, structured output, answers that cite their source | In progress |

## How each project is built

1. **Specs first:** `specs/` holds the requirements, then the design, then a task list.
2. **One task at a time:** each task ends with a "Done when" check and its own commit.
3. **Notes:** `NOTES.md` records what was built, where it departed from the specs, and what was
   learned.

## Running a project

Each project is a separate [uv](https://docs.astral.sh/uv/) project. For example:

```bash
git clone git@github.com:imniladrib/ai-agents.git
cd ai-agents/001-budget-agent
uv sync
cp .env.example .env    # then add your settings; .env is never committed
uv run lab --help
```

See each project's README for details.

## Layout

```text
ai-agents/
├── README.md              this index
├── .gitignore             shared rules (.env, .venv, outputs/, ...)
├── 001-budget-agent/
└── 002-hr-onboarding-agent/
```

New projects get the next number: `NNN-<what-it-is>`.
