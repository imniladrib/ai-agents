# 001 Budget Agent: Tasks

About 3–4 hours. Work through the tasks in order. A task is done when its "Done when" line is true and `uv run ruff check . && uv run ruff format --check . && uv run pytest` passes. Requirement numbers refer to `001-budget-agent/requirements.md`.

- [x] **1. Set up the repository**
  - [x] 1.1 `git init`, then `uv init --package agentlab` (Python 3.12). Create `src/agentlab/common`, `src/agentlab/budget_agent`, `tests/common`, `tests/budget_agent`, and `data/`.
  - [x] 1.2 Add dependencies with exact pins: `strands-agents[anthropic,ollama]`, `pydantic`, `python-dotenv`, `matplotlib`; dev: `pytest`, `ruff`.
  - [x] 1.3 Add `.gitignore` and `.env.example` (design §4).
  - [x] 1.4 Add the `lab` console script (`agentlab.cli:main`) with `--version` (R7.5).
  - [x] 1.5 Confirm every API in design §2 against the installed Strands version. Record differences in `NOTES.md`.
  - [ ] 1.6 Skim `reference/lab/task1-budget-agent-notebook.md` and `specs/lab-lessons.md`. _(skipped: files not in repo yet; see NOTES.md)_
  - Done when: `uv run lab --version` prints both versions, and `uv run pytest` runs.
  - _Requirements: 1.1–1.7, 7.5_

- [x] **2. Shared configuration and provider factory**
  - [x] 2.1 Implement `common/config.py` (design §4), with `SecretStr` for the API key and `model_id_for(role)`.
  - [x] 2.2 Fail fast on a missing or invalid provider, listing the options and the settings each needs.
  - [x] 2.3 Implement `common/providers.py` (design §5) with lazy imports; log the provider and model ID, never secrets.
  - [x] 2.4 Unit tests: settings validation, per-role override, and the factory for all three providers with the model classes patched.
  - Done when: tests pass, and `AGENTLAB_PROVIDER=bogus uv run lab budget ask hi` prints the helpful error.
  - _Requirements: 2.1–2.9_

- [x] **3. Hello agent: one agent, one tool**
  - [x] 3.1 Implement `calculate_budget_breakdown` with unit tests (typical, custom percentages, invalid income, percentages that do not sum to 100).
  - [x] 3.2 Write a short first `BUDGET_PROMPT` and `build_budget_agent` with only this tool.
  - [x] 3.3 Implement `common/messages.py` and `common/chat.run_ask` with `--show-messages`, and `lab budget ask`.
  - Done when: `uv run lab budget ask --show-messages "I earn $5,000 a month. How should I split it?"` shows the tool request, the tool result, and an answer with $2,500, $1,500, and $1,000. In `NOTES.md`, write what each message in the loop was.
  - _Requirements: 3.1–3.4, 7.1, 7.3_

- [x] **4. More tools**
  - [x] 4.1 Implement `analyze_spending_pattern` with thresholds in one constant. Test the lab's example ($800 on $5,000 is `high`; `healthy` is $375 or less) and values exactly at 25% and 50% of the bucket.
  - [x] 4.2 Implement `create_financial_chart` with the Agg backend; tests write to a temporary directory and cover empty, negative, and non-numeric data.
  - [x] 4.3 Implement `calculator` (design §6) with unit tests: precedence and parentheses, decimals, division by zero, a huge exponent, and rejected input such as `__import__('os').getcwd()`. Give the agent all four tools.
  - Done when: "I make $5,000 a month and spend $800 on dining out. Is this too much?" calls `analyze_spending_pattern` (check with `--show-messages`).
  - _Requirements: 3.5–3.7, 4.1–4.4, 5.1, 5.6_

- [x] **5. Full Budget Agent and streaming chat**
  - [x] 5.1 Write the full `BUDGET_PROMPT` (design §7).
  - [x] 5.2 Implement `common/chat.run_chat` with streaming, `/history`, `/reset`, and `/quit`; and `lab budget chat`.
  - [x] 5.3 Implement `common/errors.friendly_error` and `--verbose`.
  - [x] 5.4 Add `make_conversation_manager` (summarizing default, sliding option) with unit tests.
  - [x] 5.5 Add one live test (`@pytest.mark.live`) for the dining question.
  - Done when, in `lab budget chat`:
    - the answer streams in;
    - "Make me a pie chart of that budget" writes a PNG;
    - "And if I cut dining in half?" uses the earlier income without restating it;
    - "Should I buy Tesla stock?" is politely declined as outside its role;
    - `/reset` makes it forget the income.
  - _Requirements: 5.1–5.5, 6.1–6.4, 7.2–7.4_

- [x] **6. README and wrap-up**
  - [x] 6.1 Write the README: setup with uv, each provider and its cost, and a "Projects" section (R8).
  - [ ] 6.2 If you can, try the same five questions with two providers and note the differences in `NOTES.md` (tool use, quality, speed). _(skipped for now: only Anthropic is set up)_
  - [x] 6.3 Commit, and tag `001-budget-agent-done`.
  - _Requirements: 8.1–8.2_

**Project checkpoint:** you can explain the agent loop from your own `--show-messages` output.
