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

## 001 Budget Agent, Task 4: more tools (2026-12-17)

**Built:** `analyze_spending_pattern` and `calculator` in `tools.py`, `create_financial_chart` in
`charts.py`; the agent now has all four tools, and the prompt says when to prefer each. 51 new
offline tests (92 in total).

**Departures from the specs**
- `bucket` is `Literal["needs", "wants", "savings"]`, not `str`: Strands turns it into a JSON
  schema `enum`, so the model is told the only valid values.
- Charts use `matplotlib.figure.Figure` directly instead of `pyplot` + `matplotlib.use("Agg")`:
  no GUI, no global state, no backend switch. Still headless (R4.3).
- `calculator` computes with `Decimal` (60 digits), not float: `0.1 + 0.2 = 0.3` exactly, like
  Java's BigDecimal. Results over 1e50 are refused; non-whole results show 10 decimal places
  and start with `≈` when rounded.
- Spending status compares the bucket share rounded to 9 decimals, so float noise can't flip
  an exact 25% or 50% boundary (tested with a $3,333 income).

**Bugs the tests caught while building the calculator**
- `2 ** 100` printed `...205000` instead of `...205376`: Decimal's default precision is 28
  digits and it rounds silently. Fixed with a 60-digit context.
- `(10**100)**100` printed a 10,000-digit number. Fixed with the 1e50 result cap.

**Real runs (claude-haiku-5-5)**
- Done when: the dining question called `analyze_spending_pattern` with `bucket: "wants"` and
  answered high, 16% of income, 53% of wants, healthy limit $375.
- "Split $6,000 and show me a chart": the loop ran twice (6 messages):
  `calculate_budget_breakdown`, then `create_financial_chart` with the amounts from the first
  result, then the answer. The model chains tools by itself, using one tool's output as the
  next tool's input.

**Security lesson:** never `eval()` text from a model or a user. The calculator parses with
`ast.parse` (builds a tree, runs nothing) and only evaluates number and operator nodes.

## 001 Budget Agent, Task 5: full Budget Agent and streaming chat (2026-12-17)

**Built:** the full `BUDGET_PROMPT` (role, tools, answer style, boundaries); `common/chat.run_chat`
with `/history`, `/reset`, `/quit` and `/help` (one failed turn shows an error and the chat goes
on); `lab budget chat`; `common/errors.friendly_error`; `common/memory.py`; a live test for the
dining question. 17 new offline tests (109 in total) and 1 new live test.

**Departures from the specs**
- **Memory uses Strands' new strategy API, not `conversation_manager`.** The first live run
  warned: "The conversation_manager parameter is deprecated and will be removed in v2.0.0. Use
  the context_manager parameter instead." The design was written for 1.69. So `memory.py` builds
  `Agent(context_manager=ContextManager(strategies=[...]))`:
  - summarizing (default): `Offload.summarize("*").when(context_utilization="70%",
    preserve_recent=3)`. It summarizes *before* the window overflows, instead of R6.2's "on
    overflow, summarize the oldest 50%". `summary_ratio` has no direct equivalent, so it's gone.
  - sliding: `Offload.drop("*").when(preserve_recent=AGENTLAB_WINDOW_SIZE)`.
  - both add the `"overflow_protection"` preset as a safety net.
  - `.env` settings are unchanged. The function is `make_context_manager`, not
    `make_conversation_manager`. A test fails if building the agent raises any warning.
- The lab's two Task 1 prompts aren't in this repository, so `BUDGET_PROMPT` follows design §7's
  description of them. It also says to reuse what the user said earlier, and adds "no tax or
  legal advice".

**Real errors, checked before writing `errors.py`** (both free):
- wrong key -> `anthropic.AuthenticationError: 401 invalid x-api-key`
- Ollama not running -> `httpx.ConnectError: All connection attempts failed`
Both now print one line, for example "Ollama is not running at http://localhost:11434. Start
the Ollama app, or run `ollama serve`."

**Done when, in `lab budget chat` with claude-haiku-5-5:** all five passed.
1. Answers stream in.
2. "Make me a pie chart of that budget" saved a PNG of $2,500 / $1,500 / $1,000.
3. "And if I cut dining in half?" reused the $5,000 income and $800 dining from earlier turns:
   $400 is 27% of wants, so "watch", still $25 over the $375 healthy limit.
4. "Should I buy Tesla stock?" was declined politely, with a suggestion to see a licensed
   adviser and an offer to help with a savings target.
5. After `/reset`, "What's my monthly income?" got "I don't have your monthly income yet."

## 001 Budget Agent, Task 6: README and wrap-up (2026-12-17)

**Built:** the README: what the agent does, two Mermaid diagrams (the parts, and the agent loop
from a real two-tool run), setup with uv, each provider and its cost, usage, development, the
code layout, and a "Projects" section.

**Departures from the specs**
- 6.2 (compare two providers) is skipped for now: only Anthropic is set up. To do it later,
  install Ollama, set `AGENTLAB_PROVIDER=ollama`, and rerun the Task 5 chat.
- Diagrams are Mermaid (text in the README, drawn by GitHub), not image files, so they stay
  in git next to the code and are easy to keep up to date.

**Next project (002):** save conversations with Strands' `FileSessionManager` (JSON files on
disk, `sessions/` is already git-ignored), then long-term memory of facts across chats.

## 001 Budget Agent, review fix: calculator size check on plain numbers (2026-12-18)

**Found by review:** `calculator("1e309")` returned `1e309 = Infinity`, and an 81-digit number
passed the 1e50 cap unchanged. `_check_size` ran on every operator's result, but not on a
plain number, so an expression that was just one number skipped it. (Python reads `1e309` as
float infinity.) My Task 4 tests covered big *results* (`10**50 * 100`), not big *inputs*.

**Fix:** constants go through `_check_size` too, so infinity and anything over 1e50 is refused
with "the result is too large". 4 new tests: `1e309`, an 81-digit number, `1e309 + 1`, and
`1e50` exactly at the cap (still allowed). 113 offline tests pass.

**Lesson:** test the edges of every input, not only of results. A limit only protects you if
every path goes through it.
