"""Builds the Onboarding Agent (design §6, Task 2.2).

AN AGENT = MODEL + INSTRUCTIONS + TOOLS (+ a loop that connects them)
    - model:          the "brain", from build_model() in common/providers.py
    - system_prompt:  its standing instructions, from prompts.py
    - tools:          the Python functions it may ask for, from tools.py

    This file contains no logic of its own. It only plugs together parts that already exist, like
    a Spring @Configuration class with one @Bean method.

WHAT HAPPENS WHEN SOMEONE ASKS A QUESTION (Strands runs this loop for us)
    1. Strands sends the model the system prompt, the tool descriptions and the question.
    2. The model replies "please call search_handbook with query='PTO accrual'".
    3. Strands runs our Python function and sends its text back to the model.
    4. The model either asks for another tool call (back to step 3) or writes the final answer.

NOT YET: the profile and checklist tools (Task 3), and saved sessions (Task 4). Until Task 4 the
agent forgets everything when the program ends.
"""

from __future__ import annotations

from strands import Agent

from agentlab.common.config import Settings
from agentlab.common.memory import make_context_manager
from agentlab.common.providers import build_model
from agentlab.onboarding_agent.prompts import ONBOARDING_PROMPT
from agentlab.onboarding_agent.tools import search_handbook

# The agent's role name, used as its ID (Requirement 2.3). It also picks the model: setting
# AGENTLAB_MODEL_ID_ONBOARDING in .env gives only this agent a different model.
ROLE = "onboarding"


def build_onboarding_agent(settings: Settings) -> Agent:
    """Create an Onboarding Agent that uses the model chosen in settings.

    Building the agent sends nothing to the model, so it is free. The first paid request happens
    when someone calls the agent with a question: agent("How much PTO do I get?").
    """
    return Agent(
        # Identity: `name` is for people and logs, `agent_id` is for code. Task 4 saves each
        # session under the agent_id, so it must stay the same between runs.
        name=ROLE,
        agent_id=ROLE,
        description="Answers new hires' policy questions from the employee handbook.",
        # The brain. Which company and model is decided in .env, not here.
        model=build_model(ROLE, settings),
        system_prompt=ONBOARDING_PROMPT,
        # We pass the function itself, without (): Strands calls it later, when the model asks.
        # In Java you would write a method reference, such as Tools::searchHandbook.
        tools=[search_handbook],
        # Short-term memory: when a chat gets too long, older messages are summarized (or dropped,
        # see .env), and the newest 3 always stay word for word. It also adds a tool of its own,
        # retrieve_context, so the model can look up the original of a message it shortened.
        context_manager=make_context_manager(settings, preserve_recent=3),
        # By default Strands prints the answer while it streams. None turns that off, because our
        # own code does the printing (common/chat.py).
        callback_handler=None,
    )
