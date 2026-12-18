"""LIVE test for the full Budget Agent (Task 5.5). Skipped unless AGENTLAB_RUN_LIVE=1.

Run it with:  AGENTLAB_RUN_LIVE=1 uv run pytest -v tests/budget_agent/test_agent_live.py
Costs about a cent with Claude Haiku.
"""

import pytest

from agentlab.budget_agent.agent import build_budget_agent
from agentlab.common.config import load_settings


def tool_calls(agent) -> list[str]:
    """Names of every tool the agent asked for, in order, from agent.messages."""
    return [
        block["toolUse"]["name"]
        for message in agent.messages
        for block in message["content"]
        if "toolUse" in block
    ]


@pytest.mark.live
def test_dining_question_uses_the_spending_tool():
    agent = build_budget_agent(load_settings())
    result = agent("I make $5,000 a month and spend $800 on dining out. Is this too much?")

    # We check BEHAVIOUR (which tool it chose, key numbers), not exact wording: a model's
    # phrasing changes from run to run, so exact-text checks would fail randomly ("flaky").
    assert "analyze_spending_pattern" in tool_calls(agent)
    answer = str(result).lower()
    assert "375" in answer or "high" in answer
