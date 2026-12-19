# 002 HR Onboarding Agent: Design

Version 1.2 · December 19, 2026 · Implements `002-hr-onboarding-agent/requirements.md` · 1.1: short-term memory uses `context_manager` (Strands 1.70.0) · 1.2: project naming; `SnapshotSessionManager` replaces `FileSessionManager` (§2)

## 1. Overview

```mermaid
flowchart LR
    U[New hire] --> CLI["lab onboarding chat / plan --session alice"]
    CLI --> A[Onboarding Agent]
    A --> S[search_handbook]
    A --> P[set_employee_profile]
    A --> C[get_onboarding_checklist · complete_checklist_item]
    S --> H[(data/onboarding_agent/handbook/*.md)]
    P & C <--> ST[(agent.state)]
    A <--> SM[SnapshotSessionManager]
    SM <--> D[(sessions/session/alice/)]
```

### Three kinds of memory

| Kind | What it holds | Who sees it | Survives restart? |
|---|---|---|---|
| Conversation history (`agent.messages`) | User, assistant, and tool messages | The model, every turn | Only with a session manager |
| Agent state (`agent.state`) | Profile and checklist, as JSON | Tools; the model only when a tool returns it | Only with a session manager |
| Session (`SnapshotSessionManager`) | Both of the above, on disk | You (open the files and look) | Yes |

Long-term memory (facts across sessions and users) is Day 10.

## 2. Strands APIs used today

Written for `strands-agents` 1.69.0; the session row was rechecked against 1.70.0:

| Need | API |
|---|---|
| Session persistence | `from strands.session import SnapshotSessionManager`; `from strands.storage.local_file_storage import LocalFileStorage`; `SnapshotSessionManager(session_id=..., storage=LocalFileStorage("sessions"))`; `Agent(session_manager=...)`. It rejects session IDs that contain path separators |
| Agent state | `agent.state.get(key)`, `agent.state.set(key, value)`, `agent.state.delete(key)`; values must be JSON-serializable |
| Tool context | `@tool(context=True)` and a `tool_context: ToolContext` parameter; `tool_context.agent.state` |
| Structured output | `result = agent(prompt, structured_output_model=OnboardingPlan)`; `result.structured_output`; failure raises `StructuredOutputException` (`strands.types.exceptions`) |

**Why not `FileSessionManager`?** In 1.70.0 it is deprecated, and `Agent` raises `ValueError` when it is combined with `context_manager=`, which §6 does.

References: https://strandsagents.com/docs/user-guide/concepts/agents/session-management/, https://strandsagents.com/docs/user-guide/concepts/agents/state/, https://strandsagents.com/docs/user-guide/concepts/agents/structured-output/

## 3. Files

```
src/agentlab/onboarding_agent/
├── search.py        # load_handbook(), search(query, top_k) (pure functions)
├── tools.py         # search_handbook, set_employee_profile, get_onboarding_checklist, complete_checklist_item
├── schemas.py       # Citation, PlanItem, OnboardingPlan
├── grounding.py     # check_citations(plan, handbook) -> list of bad citations
├── prompts.py       # ONBOARDING_PROMPT
├── agent.py         # build_onboarding_agent(settings, session_id)
└── cli.py           # lab onboarding chat|ask|plan [--session ID] [--json]
data/onboarding_agent/
├── handbook/        # 6–8 fictional policy files
└── checklists.yaml  # per-role checklist templates (id, title, owner, due_day)
tests/onboarding_agent/
```

## 4. Handbook search (`search.py`)

- Split each file into sections at `##` headings. Each section is `(file, heading, text)`.
- Score with a simple term-frequency ranking (lowercase, strip punctuation, drop a short stop-word list, and give heading matches double weight). Return the top `k` with a score above zero.
- **Learning note:** this is retrieval-augmented generation without embeddings. It shows the idea (find the text, then answer from it) and its limits (synonyms miss). Notice which questions it fails on.

## 5. State tools (`tools.py`)

```python
@tool(context=True)
def complete_checklist_item(item_id: str, tool_context: ToolContext) -> str:
    """Mark one onboarding checklist item as done. Use the item IDs from get_onboarding_checklist."""
    checklist = tool_context.agent.state.get("checklist") or []
    ...  # update the item, then:
    tool_context.agent.state.set("checklist", checklist)
```

- `set_employee_profile` validates `role` and `start_date` (ISO date), stores `profile`, and builds `checklist` from `checklists.yaml` if none exists yet.
- The checklist is a list of `{"id", "title", "owner", "due_day", "done"}`.
- Tools never print; they return short text plus JSON.

## 6. Agent (`agent.py`)

```python
def build_onboarding_agent(settings: Settings, session_id: str | None) -> Agent:
    return Agent(
        name="onboarding", agent_id="onboarding",
        model=build_model("onboarding", settings),
        system_prompt=ONBOARDING_PROMPT,
        tools=[search_handbook, set_employee_profile, get_onboarding_checklist, complete_checklist_item],
        # Strands 1.70.0 deprecated conversation_manager=; use make_context_manager from common/memory.py (copied from 001)
        context_manager=make_context_manager(settings, preserve_recent=3),
        session_manager=SnapshotSessionManager(session_id=session_id, storage=LocalFileStorage("sessions")) if session_id else None,
        callback_handler=None,
    )
```

`ONBOARDING_PROMPT`: a friendly onboarding guide; answer policy questions only from `search_handbook`, citing file and section; say "I don't know; please ask HR" when the handbook is silent; ask for the profile before building a checklist; never ask for sensitive personal data (government IDs, bank details).

## 7. Structured plan (`schemas.py`, `grounding.py`)

```python
class Citation(BaseModel):
    file: str
    section: str

class PlanItem(BaseModel):
    day: int = Field(ge=1, le=30)
    title: str
    owner: Literal["new_hire", "manager", "it", "hr"]
    related_checklist_item: str | None = None
    citation: Citation | None = None

class OnboardingPlan(BaseModel):
    employee_name: str
    role: Literal["engineer", "sales", "manager"]
    start_date: date
    week_1: list[PlanItem]
    week_2: list[PlanItem]
    first_30_days: list[PlanItem]
    open_questions: list[str] = []
```

`lab onboarding plan` sends "Create the onboarding plan for this employee using the profile, checklist, and handbook" with `structured_output_model=OnboardingPlan`. The model can still call tools first. `check_citations` then compares each citation with the loaded handbook and prints any that do not exist.

**Learning note:** a schema guarantees shape, not truth. The citation check is a small example of verifying content after the schema passes.

## 8. Chat additions

`common.chat.run_chat` gets an optional `extra_commands` mapping, so 002 adds `/state` (pretty-print `agent.state`) without changing the shared code's default behavior.

## 9. Concepts this day exercises

| Concept | Where |
|---|---|
| Context window vs. persisted session vs. agent state | Section 1 table |
| Tools that read and write state through the tool context | `complete_checklist_item` |
| Grounded answers with citations | `search_handbook` and the prompt |
| Typed output with a schema, plus a content check | `OnboardingPlan` and `check_citations` |
