# 001 Budget Agent: Requirements (Your First Agent with Tools)

Version 1.1 · December 13, 2026 · Owner: Niladri · Domain: personal finance (lab Module 7, Task 1)

## Introduction

This project sets up the `agent-lab` repository and builds a single **Budget Agent** with the Strands Agents SDK, used from the terminal. It also builds the **shared basics** (configuration, model provider, message printing, chat loop) that every later project reuses.

The goal is to see the agent loop clearly: the model reads the question, asks for a tool, gets the tool's result, and writes the answer. Every later project adds to this loop.

**Not today:** other agents, saved sessions, structured output, MCP, orchestration, servers, guardrails. Later projects add those.

## Glossary

- **System:** the `agentlab` Python package and its `lab` command-line interface (CLI).
- **Shared basics:** the `agentlab.common` package that later projects import.
- **Budget Agent:** the agent for budgeting, spending analysis, and financial discipline.
- **Provider:** the backend that serves the model: `bedrock`, `anthropic`, or `ollama`.
- **Agent loop:** model call, tool call, tool result, repeated until the model writes a final answer.

---

## Requirement 1: Repository setup

**User story:** As the developer, I want one clean, reproducible repository so that each project's agent lives beside the others and shares the basics.

**Acceptance criteria**

1. THE project SHALL target Python 3.12, manage dependencies with `uv` (with a lock file), and pin exact versions.
2. THE project SHALL be a git repository that ignores `.env`, `.env.*` (except `.env.example`), `outputs/`, `sessions/`, `logs/`, and `.cache/`.
3. THE project SHALL keep secrets only in environment variables or a git-ignored `.env`, with a `.env.example` listing every setting and no real values.
4. THE project SHALL pass `ruff` linting and formatting and `pytest` before each task is marked done.
5. Unit tests SHALL run without network access or model calls. Tests that call a real model SHALL be marked `@pytest.mark.live` and skipped unless `AGENTLAB_RUN_LIVE=1`.
6. EACH project's code SHALL live in its own subpackage (`agentlab.budget_agent`, `agentlab.<next_project>`), with its tests under `tests/budget_agent/` and its sample data under `data/budget_agent/`.
7. THE System SHALL never place trades, move money, or call a brokerage API.

## Requirement 2: Configurable model provider (shared)

**User story:** As the developer, I want to choose the model provider in configuration so that I can learn on a free local model, test on the Anthropic API, or match the lab on Amazon Bedrock without changing code.

**Acceptance criteria**

1. THE System SHALL read the provider from `AGENTLAB_PROVIDER`, with allowed values `bedrock`, `anthropic`, and `ollama`.
2. IF `AGENTLAB_PROVIDER` is missing or not allowed, THEN THE System SHALL stop with a message that lists the allowed values and the settings each one needs.
3. WHEN the provider is `bedrock`, THE System SHALL build a Strands `BedrockModel` from `AGENTLAB_BEDROCK_MODEL_ID` (default `us.amazon.nova-pro-v1:0`, the lab's model) and `AGENTLAB_AWS_REGION` (default `us-east-1`).
4. WHEN the provider is `anthropic`, THE System SHALL build a Strands `AnthropicModel` from `ANTHROPIC_API_KEY` and `AGENTLAB_ANTHROPIC_MODEL_ID`.
5. WHEN the provider is `ollama`, THE System SHALL build a Strands `OllamaModel` from `AGENTLAB_OLLAMA_HOST` (default `http://localhost:11434`) and `AGENTLAB_OLLAMA_MODEL_ID`.
6. THE System SHALL let any agent role override the model ID with `AGENTLAB_MODEL_ID_<ROLE>` (for example `AGENTLAB_MODEL_ID_BUDGET`).
7. THE System SHALL use temperature 0 by default.
8. THE System SHALL NOT make any AWS call unless the provider is `bedrock`.
9. THE System SHALL log the provider and model ID in use, and SHALL NOT log any API key or credential.

## Requirement 3: Budget tools

**User story:** As a user, I want a 50/30/20 budget breakdown and an analysis of one spending category so that I can see where my money should go and whether one category is too high.

Tool names follow the lab's Task 2 architecture table (Task 1 called the first tool `calculate_budget`).

**Acceptance criteria**

1. THE System SHALL provide `calculate_budget_breakdown(monthly_income: float)`, returning needs (50%), wants (30%), and savings (20%).
2. THE tool SHALL accept optional custom percentages that must sum to 100. IF they do not, THEN THE tool SHALL return an error message rather than raise.
3. IF `monthly_income` is not positive, THEN THE tool SHALL return an error message asking for a valid amount.
4. THE tool SHALL return a short summary followed by the numbers in a form the agent can reuse.
5. THE System SHALL provide `analyze_spending_pattern(monthly_income: float, category: str, amount: float, bucket: str = "wants")`, returning the category's share of income, its share of the bucket, a status (`healthy` up to 25% of the bucket, `watch` up to 50%, `high` above 50%), and two or three rule-based suggestions.
6. THE thresholds SHALL be defined in one place.
7. EACH budget tool SHALL be a pure function with unit tests for typical, boundary, and invalid inputs. Example: $800 dining on $5,000 income is 16% of income and 53% of the $1,500 wants bucket, so `high`.

## Requirement 4: Chart tool

**User story:** As a user, I want a pie chart of a budget so that I can see the split at a glance.

**Acceptance criteria**

1. THE System SHALL provide `create_financial_chart(data_dict: dict[str, float], chart_title: str = "Financial Chart")` (the lab's signature), drawing a pie chart with labeled percentages.
2. THE tool SHALL save a PNG under `outputs/charts/`, named from the title and a timestamp, and SHALL return the path.
3. THE tool SHALL render headless.
4. IF the data is empty, negative, or non-numeric, THEN THE tool SHALL return an error message and SHALL NOT write a file.

## Requirement 5: Budget Agent

**User story:** As a user, I want an assistant that answers budgeting questions with exact numbers so that I can trust its arithmetic.

**Acceptance criteria**

1. THE Budget Agent SHALL have four tools: `calculate_budget_breakdown`, `analyze_spending_pattern`, `create_financial_chart`, and `calculator` (a safe arithmetic tool you write; `strands-agents-tools` 0.9.0 removed its `calculator`).
2. THE system prompt SHALL combine the lab's two Task 1 prompts: a personal-finance assistant for budgeting, spending discipline, and trends, with concise, actionable answers of 2–3 specific steps.
3. THE prompt SHALL tell the agent to use a tool for any arithmetic or breakdown.
4. THE prompt SHALL tell the agent that investment advice is outside its role.
5. THE Budget Agent SHALL have the fixed agent ID `budget`.
6. THE `calculator` tool SHALL evaluate only arithmetic (numbers, `+ - * / // % **`, and parentheses) without `eval` or `exec`, and SHALL return an error string for any other input, for division by zero, and for oversized exponents.

## Requirement 6: Conversation history

**User story:** As a user, I want the assistant to remember earlier turns in a chat so that I can ask follow-up questions.

**Acceptance criteria**

1. THE Budget Agent SHALL keep conversation history with a Strands conversation manager chosen in configuration.
2. THE default SHALL be the lab's `SummarizingConversationManager` (`summary_ratio=0.5`, `preserve_recent_messages=3`).
3. WHEN `AGENTLAB_CONVERSATION_MANAGER=sliding`, THE System SHALL use a `SlidingWindowConversationManager` with `AGENTLAB_WINDOW_SIZE` (default 20).
4. WHEN the user types `/reset` in chat, THE System SHALL clear the history.

## Requirement 7: Command-line interface (shared)

**User story:** As a user, I want one `lab` command for every project's agent so that I can ask, chat, and see how each agent reached its answer.

**Acceptance criteria**

1. THE System SHALL provide one console script, `lab`, with a subcommand per project (today: `lab budget ask "<question>"` and `lab budget chat`). Later projects register their own subcommands.
2. THE chat SHALL stream the answer text as it arrives, with no artificial delays.
3. THE System SHALL provide `--show-messages` on `ask`, and `/history` in chat, that print the conversation as the agent sees it: user turns, tool requests (name and arguments), tool results, and answers (the lab's `pretty_print_messages`).
4. IF a provider call fails (network, throttling, or authentication), THEN THE CLI SHALL show a short, actionable message, and SHALL show the stack trace only with `--verbose`.
5. THE System SHALL provide `lab --version`, printing the package version and the installed Strands version.

## Requirement 8: Documentation

**Acceptance criteria**

1. THE README SHALL explain setup with `uv`, how to run with each provider, and what each costs (Ollama is free; the Anthropic API bills per token; Bedrock bills per token on your AWS account).
2. THE README SHALL have a "Projects" section that each later project adds a line to.
