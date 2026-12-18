"""Tests for common/memory.py (Task 5.4) and common/errors.py (Task 5.3). Offline."""

import warnings

import anthropic
import httpx
import pytest
from strands import Agent
from strands.context_manager import ContextManager
from strands.types.exceptions import ContextWindowOverflowException, ModelThrottledException

from agentlab.common.config import Settings
from agentlab.common.errors import friendly_error
from agentlab.common.memory import context_strategies, make_context_manager


def settings(**values) -> Settings:
    return Settings.model_validate({"provider": "ollama", **values})


# --- memory.py ----------------------------------------------------------------------------------


def test_summarizing_is_the_default():
    main, safety_net = context_strategies(settings(), preserve_recent=3)
    assert main.name == "offload:summarize"
    assert safety_net == "overflow_protection"  # a Strands preset name


def test_sliding_drops_old_messages():
    main, safety_net = context_strategies(settings(conversation_manager="sliding", window_size=8))
    assert main.name == "offload:drop"
    assert safety_net == "overflow_protection"


def test_agent_accepts_it_without_deprecation_warnings():
    # The reason memory.py uses the new strategy API: the old conversation_manager parameter
    # raises a DeprecationWarning in Strands 1.70. Turn every warning into an error to prove
    # the new way raises none.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        agent = Agent(context_manager=make_context_manager(settings()), callback_handler=None)
    assert isinstance(make_context_manager(settings()), ContextManager)
    assert agent is not None


# --- errors.py: real-looking exceptions -> one actionable line ----------------------------------


def http_error(cls, status: int, message: str = "error"):
    """Build an Anthropic SDK error the way the SDK does: with a fake HTTP response."""
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls(message, response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (http_error(anthropic.AuthenticationError, 401), "rejected your API key"),
        (http_error(anthropic.RateLimitError, 429), "rate-limiting"),
        (
            http_error(anthropic.BadRequestError, 400, "Your credit balance is too low"),
            "credit balance is too low",
        ),
        (ModelThrottledException("slow down"), "rate-limiting"),
        (ContextWindowOverflowException("too long"), "/reset"),
    ],
)
def test_known_errors(exc, expected):
    assert expected in friendly_error(exc, settings(provider="anthropic", ANTHROPIC_API_KEY="k"))


def test_ollama_not_running_names_the_host():
    exc = httpx.ConnectError("All connection attempts failed")
    message = friendly_error(exc, settings(ollama_host="http://localhost:11434"))
    assert message == (
        "Ollama is not running at http://localhost:11434. "
        "Start the Ollama app, or run `ollama serve`."
    )


def test_finds_the_cause_inside_a_wrapped_error():
    # Libraries often wrap errors: RuntimeError raised "from" the real ConnectError.
    try:
        try:
            raise httpx.ConnectError("refused")
        except httpx.ConnectError as inner:
            raise RuntimeError("model call failed") from inner
    except RuntimeError as outer:
        assert "Ollama is not running" in friendly_error(outer, settings())


def test_bedrock_errors_are_matched_by_name():
    NoCredentialsError = type("NoCredentialsError", (Exception,), {})  # stands in for botocore
    assert "aws configure" in friendly_error(NoCredentialsError(), settings(provider="bedrock"))


def test_unknown_error_is_still_one_line():
    assert friendly_error(ValueError("odd")) == "Unexpected error: ValueError: odd"
