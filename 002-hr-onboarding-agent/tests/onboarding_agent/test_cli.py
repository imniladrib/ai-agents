"""Tests for `lab onboarding ask`. Free and offline: the functions that do the work are faked.

We test only this command's own job: read the arguments, and pass them on correctly.
"""

import pytest

from agentlab.cli import EXIT_CONFIG, main
from agentlab.common.config import ConfigError


@pytest.fixture
def asked(monkeypatch):
    """Replace the real work with fakes, and return a list that records each question asked."""
    calls = []

    def fake_run_ask(agent, question, show_messages=False):
        calls.append((agent, question, show_messages))

    # monkeypatch swaps a function for a fake during one test, then puts the original back.
    # Similar to Mockito. A lambda is a tiny unnamed function, as in Java.
    monkeypatch.setattr("agentlab.common.config.load_settings", lambda: "settings")
    monkeypatch.setattr(
        "agentlab.onboarding_agent.agent.build_onboarding_agent",
        lambda settings: f"agent built with {settings}",
    )
    monkeypatch.setattr("agentlab.common.chat.run_ask", fake_run_ask)
    return calls


def test_ask_passes_the_question_to_the_agent(asked):
    assert main(["onboarding", "ask", "How much PTO?"]) == 0
    assert asked == [("agent built with settings", "How much PTO?", False)]


def test_ask_joins_words_and_reads_the_flag(asked):
    # What argparse receives when you type the question without quotes.
    main(["onboarding", "ask", "--show-messages", "How", "much", "PTO?"])
    assert asked == [("agent built with settings", "How much PTO?", True)]


def test_ask_without_a_question_is_an_error(asked):
    # argparse prints a usage message and exits with a non-zero code.
    with pytest.raises(SystemExit) as exc:
        main(["onboarding", "ask"])
    assert exc.value.code != 0
    assert asked == []  # nothing was sent


def test_a_bad_env_file_gives_a_clear_message(asked, monkeypatch, capsys):
    def broken_settings():
        raise ConfigError("AGENTLAB_PROVIDER is not set.")

    monkeypatch.setattr("agentlab.common.config.load_settings", broken_settings)
    assert main(["onboarding", "ask", "hi"]) == EXIT_CONFIG
    assert "AGENTLAB_PROVIDER is not set." in capsys.readouterr().err  # printed, no traceback
