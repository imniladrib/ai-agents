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
