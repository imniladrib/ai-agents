"""Tests for build_onboarding_agent(). Free and offline: building an agent calls no model.

These tests prove that the parts are plugged together correctly. They can't prove that the model
gives good answers; for that we have to ask it real questions.
"""

import pytest

from agentlab.common.config import Settings
from agentlab.onboarding_agent.agent import build_onboarding_agent
from agentlab.onboarding_agent.prompts import ONBOARDING_PROMPT


# A fixture is a setup function: pytest runs it and passes its return value to every test that has
# a parameter with the same name. Similar to @BeforeEach in JUnit.
@pytest.fixture
def agent():
    # A made-up key is enough, because nothing is sent to Anthropic.
    settings = Settings.model_validate({"provider": "anthropic", "ANTHROPIC_API_KEY": "fake-key"})
    return build_onboarding_agent(settings)


def test_agent_id_is_onboarding(agent):
    assert agent.agent_id == "onboarding"  # Requirement 2.3


def test_agent_uses_our_prompt(agent):
    assert agent.system_prompt == ONBOARDING_PROMPT


def test_agent_has_exactly_the_expected_tools(agent):
    # We add search_handbook. Strands' context manager adds retrieve_context by itself, so the
    # model can look up old messages that were shortened. Comparing the exact set (order doesn't
    # matter) means this fails if a tool is missing or added by accident. Task 3 extends it.
    assert set(agent.tool_names) == {"search_handbook", "retrieve_context"}


def test_a_new_agent_has_no_conversation_yet(agent):
    assert agent.messages == []
