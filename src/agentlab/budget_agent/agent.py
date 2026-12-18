"""Builds the Budget Agent (design §7, Task 3.2).

AN AGENT = MODEL + INSTRUCTIONS + TOOLS (+ a loop that connects them)
    - model:          the "brain", from build_model() in common/providers.py (Task 2)
    - system_prompt:  its standing instructions, from prompts.py
    - tools:          the Python functions it may ask for, from tools.py

    Strands' Agent class runs the loop for you: send the question to the model -> if the model
    asks for a tool, run it and send back the result -> repeat until the model gives a final
    answer. You don't write that loop yourself; you configure the parts.

WHY A FUNCTION THAT BUILDS THE AGENT
    Every caller (the CLI today, a multi-agent system in a later project, tests) gets an
    identically configured agent from one place. Change the agent here, and everyone gets it.
"""

from __future__ import annotations

from strands import Agent

from agentlab.budget_agent.prompts import BUDGET_PROMPT
from agentlab.budget_agent.tools import calculate_budget_breakdown
from agentlab.common.config import Settings
from agentlab.common.providers import build_model

# The agent's role name. It picks the model (AGENTLAB_MODEL_ID_BUDGET overrides the default)
# and names the agent in logs.
ROLE = "budget"


def build_budget_agent(settings: Settings) -> Agent:
    """Create a Budget Agent that uses the model chosen in settings."""
    return Agent(
        # Identity: used in logs now, and by other agents in a later multi-agent project.
        name=ROLE,
        agent_id=ROLE,
        description="Budgeting: splits a monthly income into needs, wants and savings.",
        # The brain. Which company and model is decided in .env, not here (Task 2).
        model=build_model(ROLE, settings),
        system_prompt=BUDGET_PROMPT,
        # Task 3 gives the agent ONE tool, so the loop is easy to follow.
        # Task 4 adds analyze_spending_pattern, create_financial_chart and calculator.
        tools=[calculate_budget_breakdown],
        # By default Strands prints the answer to the screen as it streams. We turn that off
        # because common/chat.py prints the text itself, in one consistent way for all agents.
        callback_handler=None,
    )
