# 002 HR Onboarding Agent: Tasks

About 3–4 hours. Prerequisite: 001 is tagged `001-budget-agent-done`. A task is done when its "Done when" line is true and lint and tests pass.

- [x] **1. Handbook data and search**
  - [x] 1.1 Write 6–8 short fictional handbook files for "Riverbend Analytics" under `data/onboarding_agent/handbook/`, each with 2–4 `##` sections. Include at least one specific fact per file that a test can look for (for example, "New hires accrue 1.5 days of PTO per month").
  - [x] 1.2 Write `data/onboarding_agent/checklists.yaml` with templates for `engineer`, `sales`, and `manager` (6–10 items each).
  - [x] 1.3 Implement `search.py` (design §4) and unit tests: "how much PTO do I get" ranks the PTO section first; a nonsense query returns nothing.
  - Done when: tests pass.
  - _Requirements: 1.1–1.4_

- [ ] **2. Agent with handbook answers**
  - [ ] 2.1 Implement the `search_handbook` tool and `ONBOARDING_PROMPT` (design §6).
  - [ ] 2.2 Implement `build_onboarding_agent` without a session first, and `lab onboarding ask`.
  - Done when: `lab onboarding ask --show-messages "How much PTO do new hires get?"` calls `search_handbook` and cites the PTO file; "What's the company's stock price?" gets "I don't know; please ask HR."
  - _Requirements: 2.1–2.3_

- [ ] **3. State tools**
  - [ ] 3.1 Implement `set_employee_profile`, `get_onboarding_checklist`, and `complete_checklist_item` with `@tool(context=True)` (design §5).
  - [ ] 3.2 Unit tests with a real `Agent`'s state object (or a small fake with `get`/`set`), and no model calls: building the checklist per role, completing an item, and an unknown item ID.
  - [ ] 3.3 Add `/state` to chat through `extra_commands` (design §8).
  - Done when: in `lab onboarding chat`, "I'm Alice, an engineer starting 2027-01-04 in Dallas" sets the profile; "What's on my checklist?" lists the engineer items; "I finished the laptop setup" marks it done; `/state` shows it.
  - _Requirements: 3.1–3.5, 4.4_

- [ ] **4. Sessions**
  - [ ] 4.1 Add `--session <id>` with `SnapshotSessionManager(storage=LocalFileStorage("sessions"))` (design §2).
  - [ ] 4.2 Open the files under `sessions/` and write in `NOTES.md` what Strands saved (messages, state, agent metadata).
  - [ ] 4.3 Live test: set a profile in session `alice`, rebuild the agent with the same session ID, and ask "What's my role?"
  - Done when: after quitting and restarting `lab onboarding chat --session alice`, the agent remembers Alice's profile and progress; `--session bob` knows nothing about Alice.
  - _Requirements: 4.1–4.3, 6.2_

- [ ] **5. Structured onboarding plan**
  - [ ] 5.1 Define the models in `schemas.py` (design §7).
  - [ ] 5.2 Implement `lab onboarding plan --session <id> [--json]` with `structured_output_model=OnboardingPlan`; catch `StructuredOutputException`.
  - [ ] 5.3 Implement `check_citations` and print any bad citations after the plan.
  - [ ] 5.4 Unit tests for the models and `check_citations` (one real and one made-up citation).
  - Done when: `lab onboarding plan --session alice` prints a valid plan whose items link to Alice's checklist, and the citation check reports zero bad citations (or shows which ones the model made up).
  - _Requirements: 5.1–5.6, 6.1_

- [ ] **6. Wrap-up**
  - [ ] 6.1 Write the project README and mark 002 done in the root README.
  - [ ] 6.2 In `NOTES.md`, write one question the keyword search failed on and why.
  - [ ] 6.3 Commit, and tag `002-hr-onboarding-agent-done`.

**002 checkpoint:** you can explain the difference between conversation history, agent state, and a saved session, and show each one on disk or on screen.
