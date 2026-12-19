"""A LIVE test: really calls the model chosen in your .env. Skipped unless AGENTLAB_RUN_LIVE=1.

Why have one: the unit tests (test_providers.py) use fake model classes, so they can't tell you
whether your real key, model ID and network actually work. This test sends ONE tiny message.
With Claude Haiku that costs a small fraction of a cent.

Run it with:   AGENTLAB_RUN_LIVE=1 uv run pytest -v tests/common/test_providers_live.py
"""

import pytest
from strands import Agent

from agentlab.common.config import load_settings
from agentlab.common.providers import build_model


@pytest.mark.live  # conftest.py skips tests with this mark unless AGENTLAB_RUN_LIVE=1
def test_model_answers_a_tiny_prompt():
    settings = load_settings()  # reads your real .env
    model = build_model("budget", settings)

    # The smallest possible agent: a model and nothing else (no tools yet; that's Task 3).
    # callback_handler=None stops Strands printing the answer to the screen as it streams.
    agent = Agent(model=model, callback_handler=None)
    result = agent("Reply with exactly the word: pong")

    # str(result) is the model's final text answer.
    assert "pong" in str(result).lower()
