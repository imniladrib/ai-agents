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
