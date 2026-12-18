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

from agentlab.budget_agent.charts import create_financial_chart
from agentlab.budget_agent.prompts import BUDGET_PROMPT
from agentlab.budget_agent.tools import (
    analyze_spending_pattern,
    calculate_budget_breakdown,
    calculator,
)
from agentlab.common.config import Settings
from agentlab.common.memory import make_context_manager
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
        description="Budgeting, spending analysis, savings maths, and budget charts.",
        # The brain. Which company and model is decided in .env, not here (Task 2).
        model=build_model(ROLE, settings),
        system_prompt=BUDGET_PROMPT,
        # The model sees all four tools (name + docstring + schema) on every request, and
        # CHOOSES which to call, if any, from the question. Good docstrings = good choices.
        tools=[
            calculate_budget_breakdown,  # split an income 50/30/20
            analyze_spending_pattern,  # is one category too high?
            create_financial_chart,  # draw a pie chart (the only tool that writes a file)
            calculator,  # any other arithmetic, safely
        ],
        # Short-term memory: how the chat history is kept short enough for the model (memory.py).
        # Always keep the newest 3 messages word for word (the lab's setting).
        context_manager=make_context_manager(settings, preserve_recent=3),
        # By default Strands prints the answer to the screen as it streams. We turn that off
        # because common/chat.py prints the text itself, in one consistent way for all agents.
        callback_handler=None,
    )
