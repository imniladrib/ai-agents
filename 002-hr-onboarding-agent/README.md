# 002 HR Onboarding Agent

Part of [AI Agents](../README.md), a series of agent projects. **In progress.**

An assistant for new employees of a fictional company, Riverbend Analytics. It will answer policy
questions from a small handbook and cite its source, track each new hire's checklist, remember them
after a restart, and write a typed onboarding plan. All people and policies are made up.

The specs are in [specs/002-hr-onboarding-agent/](specs/002-hr-onboarding-agent/), and progress is
in [NOTES.md](NOTES.md).

## Setup

```bash
uv sync                 # create .venv and install the pinned packages
uv run lab --version
uv run pytest
```
