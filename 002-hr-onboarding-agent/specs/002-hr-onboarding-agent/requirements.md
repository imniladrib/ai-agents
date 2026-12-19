# 002 HR Onboarding Agent: Requirements (Memory, State, and Structured Output)

Version 1.1 · December 19, 2026 · Owner: Niladri · Domain: HR onboarding (lab Modules 2–3) · Prerequisite: 001 · 1.1: project naming; sessions use `SnapshotSessionManager`

## Introduction

002 builds an **Onboarding Assistant** for new employees of a fictional company, Riverbend Analytics. It answers policy questions from a small local handbook, tracks each new hire's onboarding checklist, and produces a typed onboarding plan.

The point of the day is the three kinds of agent memory, plus structured output:

1. **Conversation history:** the messages in the model's context window (001).
2. **Session persistence:** the conversation and state saved to disk, so a chat resumes after a restart.
3. **Agent state:** structured key-value data the agent's tools read and write. It is saved with the session, but it is not sent to the model unless a tool returns it.

**Not today:** long-term memory across sessions (Day 10), real HR systems, or any real employee data. All people and policies are fictional.

## Requirement 1: Handbook search tool

**User story:** As a new hire, I want answers grounded in the company handbook so that I can trust them.

**Acceptance criteria**

1. THE repository SHALL include a fictional handbook of 6–8 short Markdown files under `data/onboarding_agent/handbook/` (for example: paid time off, benefits enrollment, IT setup, security training, expenses, remote work, code of conduct), each with `##` sections.
2. THE System SHALL provide `search_handbook(query: str, top_k: int = 3)`, which returns the best-matching sections, each with its file name, section heading, and text.
3. THE search SHALL be a local keyword ranking (no network and no embeddings today), with unit tests showing that relevant sections rank first.
4. WHEN no section matches, THE tool SHALL say so, so the agent can say it does not know.

## Requirement 2: Onboarding Assistant

**Acceptance criteria**

1. THE agent SHALL answer policy questions only from `search_handbook` results, and SHALL cite the file and section it used.
2. IF the handbook has no answer, THEN THE agent SHALL say it does not know and suggest asking HR, rather than guess.
3. THE agent SHALL have the agent ID `onboarding`.

## Requirement 3: Agent state for the new hire's profile and checklist

**User story:** As a new hire, I want the assistant to track my onboarding tasks so that I know what is left.

**Acceptance criteria**

1. THE System SHALL provide `set_employee_profile(name: str, role: str, start_date: str, location: str)`, which stores the profile in agent state. `role` is one of `engineer`, `sales`, or `manager`.
2. WHEN the profile is set, THE System SHALL create the onboarding checklist for that role from a template in `data/onboarding_agent/checklists.yaml`, and store it in agent state.
3. THE System SHALL provide `get_onboarding_checklist()` and `complete_checklist_item(item_id: str)`, which read and update the checklist in agent state.
4. IF an item ID does not exist, THEN THE tool SHALL return an error that lists valid IDs.
5. THE tools SHALL reach agent state through the Strands tool context (`@tool(context=True)`), not through global variables.

## Requirement 4: Session persistence

**User story:** As a new hire, I want to come back tomorrow and continue where I left off.

**Acceptance criteria**

1. WHEN the user runs `lab onboarding chat --session <id>`, THE System SHALL persist the conversation and the agent state with a Strands `SnapshotSessionManager` (file storage) under `sessions/`.
2. WHEN the same session ID is used after a restart, THE agent SHALL remember the profile, the checklist progress, and the earlier conversation.
3. Different session IDs SHALL be fully separate.
4. THE chat SHALL offer `/state`, which prints the current agent state.

## Requirement 5: Structured onboarding plan

**User story:** As a hiring manager, I want a consistent, typed onboarding plan so that it can be checked and reused.

**Acceptance criteria**

1. THE System SHALL define Pydantic models `PlanItem` (day, title, owner, related_checklist_item, citation), `Citation` (file, section), and `OnboardingPlan` (employee_name, role, start_date, week_1, week_2, first_30_days, open_questions).
2. WHEN the user runs `lab onboarding plan --session <id>`, THE System SHALL call the agent with `structured_output_model=OnboardingPlan` and read `result.structured_output`.
3. THE System SHALL NOT use the deprecated `Agent.structured_output()` method.
4. IF validation fails (`StructuredOutputException`), THEN THE System SHALL show a clear error and the raw text, and SHALL NOT crash.
5. AFTER validation, THE System SHALL check that every citation names a real handbook file and section, and SHALL list any that do not (a basic grounding check).
6. THE `plan` command SHALL print the plan readably, and SHALL offer `--json`.

## Requirement 6: Tests

1. Unit tests SHALL cover the search ranking, the checklist tools (with a fake tool context or agent state), the plan models, and the citation check, with no model calls.
2. A live test SHALL show that a restarted session remembers the profile.
