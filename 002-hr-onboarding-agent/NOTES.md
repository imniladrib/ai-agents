# Notes

What I built, where I departed from the specs, and what surprised me. One section per step.

## 002 HR Onboarding Agent, step 1: project setup (2026-12-19)

**Built:** a separate uv project with the same layout, pins and lint rules as 001, the `lab`
command with no agent commands yet, and an empty `onboarding_agent` package.

**Copied from 001:** `src/agentlab/common/`, its tests, `cli.py` and `conftest.py`. Each project is
self-contained, so nothing is imported across project folders. The cost is that a fix in one copy
has to be made in the other by hand.

Changed in the copies:
- `common/errors.py`: the "model not found" message looked up the `budget` role; now `onboarding`.
- `cli.py`: removed the budget commands.
- `pyproject.toml`: removed matplotlib, which only 001's charts need.

**Departures from the specs**
- Names follow the repo standard: `day02` became `onboarding_agent`, and the folder is
  `002-hr-onboarding-agent`.
- Sessions will use `SnapshotSessionManager`, not `FileSessionManager`. In strands-agents 1.70.0 the
  second is deprecated and raises `ValueError` together with `context_manager=`. Checked offline:
  after rebuilding the agent, session `alice` got its state back and session `bob` was empty.

## 002 HR Onboarding Agent, Task 1: handbook data and search (2026-12-19)

**Built:** seven handbook pages (24 `##` sections), checklist templates for three roles (8 items
each), and `search.py`: `load_handbook()` cuts the pages into sections, `search()` ranks them by
shared words, with heading words counting double. 17 unit tests, no model calls.

**What I learned**
- This is RAG without embeddings: find the text first, then answer from it. Cutting pages into
  sections is called chunking, and each section keeps its file and heading for the citation.
- Keyword search compares words, not meanings. "vacation" finds nothing, because the handbook says
  "PTO". "How many vacation days do I get?" finds the PTO section only because "days" matches.
- Finding text isn't finding the answer. "What's the company's stock price?" returns sections that
  contain "company", so the Task 2 prompt has to tell the agent to say it doesn't know.
- A docstring is only documentation, unless the function has `@tool`: then the model reads it.

## 002 HR Onboarding Agent, Task 2: agent with handbook answers (2026-12-31)

**Built:** the `search_handbook` tool, `ONBOARDING_PROMPT`, `build_onboarding_agent()` and
`lab onboarding ask`. 12 new unit tests, no model calls.

**Checked with real questions**
- "How much PTO do new hires get?": searched, answered 1.5 days per month, cited
  `paid-time-off.md › PTO accrual`.
- "What's the company's stock price?": said it doesn't know and suggested asking HR.
- "How many vacation days do I get?": searched for "vacation PTO accrual" and found the right
  section. The model made up for the keyword search, which finds nothing for "vacation" alone.

**What I learned**
- One question takes at least two model calls: one to choose the search, one to write the answer.
- The same question gives different wording, and even a different number of searches, on each run.
  Check facts and citations, not exact sentences.
- A framework can add tools you didn't write: Strands' context manager adds `retrieve_context`, so
  the model can look up messages that were shortened.
- A prompt guides, it doesn't enforce. In the stock price answer the model added that HR can point
  to share information, which the handbook doesn't say.

**Still open**
- We haven't seen the agent reject a section that matched but doesn't answer the question. The model
  left out the word "company", so the stock price search found nothing at all.

**Departures from the specs**
- The prompt doesn't mention the profile or checklist yet. Those rules come with the tools in Task 3.
