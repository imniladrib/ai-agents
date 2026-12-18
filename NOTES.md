# Notes

What I built, where I departed from the specs, and what surprised me. One section per task.

## 001 Budget Agent, Task 1: repository setup (2026-12-17)

**Built:** uv project `agentlab` (Python 3.12.16), git repo, package layout from design §3,
`.gitignore`, `.env.example`, the `lab` console script with `--version`, ruff and pytest config,
and a `live` pytest marker skipped unless `AGENTLAB_RUN_LIVE=1`.

**Installed versions (exact pins in `pyproject.toml`, full tree in `uv.lock`):**
strands-agents 1.70.0, anthropic 2.22.0, ollama 0.6.5, pydantic 2.14.4, pydantic-settings 2.16.4,
python-dotenv 1.2.4, matplotlib 3.11.2, pytest 9.2.0, ruff 0.17.8.

**Departures from the specs**
- Specs moved into `specs/001-budget-agent/` (design §3 puts them under `specs/`).
- Added `pydantic-settings`: the standard way to load a Pydantic `Settings` class from env vars and
  `.env` (design §4). `python-dotenv` stays, as the specs list it.
- Task 1.6: `reference/lab/task1-budget-agent-notebook.md` and `specs/lab-lessons.md` do not exist
  in this repo yet. Skipped until they are copied in.

### Task 1.5: design §2 checked against strands-agents 1.70.0 (specs were written for 1.69.0)

| Design §2 says | Installed 1.70.0 | Status |
|---|---|---|
| `from strands import Agent, tool` | Imports | OK |
| `Agent(name=, agent_id=, description=)` | All three are keyword-only args | OK |
| `BedrockModel(model_id, region_name, temperature)` | `region_name` is an init arg; `model_id`, `temperature` in config | OK |
| `AnthropicModel(client_args={"api_key"}, model_id, max_tokens, params)` | Same | OK, but see temperature below |
| `OllamaModel(host, model_id, temperature, max_tokens)` | `host` is positional; the rest in config | OK |
| `SummarizingConversationManager(summary_ratio, preserve_recent_messages)` | Same (defaults 0.3, 10) | OK |
| `SlidingWindowConversationManager(window_size)` | Same (default 40) | OK |
| `agent.stream_async(prompt)` | Exists | OK |
| `strands_tools.calculator` unavailable | `strands_tools` not installed at all | OK, we write our own |

**Important: temperature with Claude (affects Task 2.3).** Design §5 passes
`params={"temperature": 0}` to `AnthropicModel`. That request fails: anthropic 2.x sends API version
`2026-10-21` by default, which rejects `temperature`, `top_p` and `top_k`
(see `strands/models/anthropic.py`, `_SAMPLING_PARAMS`), and current Claude models reject
non-default sampling values anyway. Plan: send `temperature` only to `bedrock` and `ollama`;
for `anthropic`, leave it out. R2.7 ("temperature 0 by default") then applies to the
providers that accept it.

**New `Agent` options seen but not used today:** `session_manager`, `memory_manager`, `hooks`,
`plugins`, `structured_output_model`, `retry_strategy`. Later projects (sessions, structured output,
guardrails) will meet these.

## 001 Budget Agent, Task 2: configuration and provider factory (2026-12-17)

**Built:** `common/config.py` (`Settings`, `load_settings()`, `ConfigError`, `model_id_for(role)`)
and `common/providers.py` (`build_model(role, settings)`), with 21 offline unit tests and one live
test (`tests/common/test_providers_live.py`, runs only with `AGENTLAB_RUN_LIVE=1`).

**Departures from the specs**
- `anthropic` gets no `temperature` (Task 1.5 finding). R2.7 applies to `bedrock` and `ollama`.
- `BedrockModel` also gets `max_tokens`, like the other two (it accepts it in 1.70.0).
- Extra fail-fast check: `AGENTLAB_PROVIDER=anthropic` without `ANTHROPIC_API_KEY` stops at startup.
  A blank `ANTHROPIC_API_KEY=` (as copied from `.env.example`) counts as missing.

**What I learned**
- The model is a swappable dependency: agent code asks `build_model("budget", settings)` and never
  names a provider. Changing `AGENTLAB_PROVIDER` in `.env` switches every agent.
- `SecretStr` keeps the API key out of logs; `.get_secret_value()` is the one deliberate unwrap.
- Unit tests patch the model classes with fakes, so they are free and offline. One live test
  proves the real key and model work: `POST /v1/messages` returned 200 with Claude Haiku 5.5.

## 001 Budget Agent, Task 3: hello agent, one agent, one tool (2026-12-17)

**Built:** `budget_agent/tools.py` (`calculate_budget_breakdown`), `prompts.py` (short first
`BUDGET_PROMPT`), `agent.py` (`build_budget_agent`), `budget_agent/cli.py` (`lab budget ask`,
`--show-messages`), `common/messages.py` (`format_messages`), `common/chat.py` (`run_ask`,
streaming with `stream_async`), and `lab --verbose`. 18 new offline tests.

**Departures from the specs**
- No conversation manager yet: one question per run doesn't need memory management. Task 5 adds
  `common/memory.py` with the chat command.
- `common/errors.py` (tailored provider error hints) is left for Task 5. For now the CLI prints
  one line, `Error: <type>: <message>`, and the full traceback with `--verbose`.
- Task 2's "Done when" (`AGENTLAB_PROVIDER=bogus uv run lab budget ask hi`) needed this command,
  so it was checked here: it prints the provider help and exits with code 2.

**First real run** (`claude-haiku-5-5`): 4 messages, exactly the loop in design §1. Answer used
$2,500 / $1,500 / $1,000 from the tool.

### What each message in the loop was (my own words)

Written with Claude at my request; reread and adjust in my own words.

1. **user:** my question, plus (sent behind the scenes) the system prompt and the tool's
   description that Strands built from the docstring and type hints.
2. **assistant:** Claude doesn't answer yet. It replies with only a tool request: the name
   `calculate_budget_breakdown` and the arguments `{"monthly_income": 5000}`. The model never
   runs code; it asks.
3. **user:** Strands ran my Python function and sent its output back as a `toolResult`. It is a
   "user" message because the model only knows two sides: itself, and everything else.
4. **assistant:** the final answer, built from the tool's exact numbers ($2,500 / $1,500 /
   $1,000) plus the 2-3 next steps the prompt asks for. On my own run it started with a
   `reasoningContent` block: Claude thinking privately before writing, which is not shown.

**The loop in one line:** question -> tool request -> tool result -> answer. Strands repeats the
middle two steps as often as the model asks for tools, then stops when the model just answers.
