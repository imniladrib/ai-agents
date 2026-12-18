"""Tests for common/config.py: Requirement 2.1, 2.2, 2.6, 2.7 and the secret handling.

HOW PYTEST WORKS (quick guide)
    - pytest finds every function whose name starts with `test_` and runs it.
    - `assert <something true>` is the check. If it is false, the test fails and pytest shows why.
    - `with pytest.raises(ConfigError):` means "the code inside MUST raise this error"; the test
      fails if it does not.
    - Arguments like `monkeypatch` and `tmp_path` are "fixtures": helpers pytest passes in.
        monkeypatch -> temporarily set or delete env vars; undone automatically after each test
        tmp_path    -> a fresh empty folder for this test only (for writing a fake .env file)

Run just these tests with:  uv run pytest -v tests/common/test_config.py
None of these tests call a real model, so they are free and work offline.
"""

import os

import pytest

from agentlab.common.config import ConfigError, Settings, load_settings


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Start every test with no lab settings, so the developer's own .env or shell can't leak in.

    autouse=True means pytest runs this before EVERY test in this file automatically.
    """
    for name in list(os.environ):
        if name.startswith("AGENTLAB_") or name == "ANTHROPIC_API_KEY":
            monkeypatch.delenv(name)


def load(monkeypatch, **env: str) -> Settings:
    """Helper: set the given env vars, then load settings (ignoring any .env file).

    Example: load(monkeypatch, AGENTLAB_PROVIDER="ollama")
    """
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return load_settings(env_file=None)


# --- Requirement 2.1 and 2.2: choosing a provider, failing fast with help ---------------------
# These prove that a wrong or missing setting stops the program at once with a message that
# says what to fix, instead of failing later in a confusing way.


def test_missing_provider_explains_every_option(monkeypatch):
    with pytest.raises(ConfigError) as info:
        load(monkeypatch)
    message = str(info.value)
    assert "AGENTLAB_PROVIDER is not set" in message
    for provider in ("anthropic", "bedrock", "ollama"):
        assert provider in message
    assert "ANTHROPIC_API_KEY" in message  # says what each provider needs


def test_unknown_provider_names_the_bad_value(monkeypatch):
    with pytest.raises(ConfigError) as info:
        load(monkeypatch, AGENTLAB_PROVIDER="bogus")
    assert "'bogus' is not a provider" in str(info.value)
    assert "Traceback" not in str(info.value)


def test_provider_is_case_and_space_insensitive(monkeypatch):
    assert load(monkeypatch, AGENTLAB_PROVIDER=" Ollama ").provider == "ollama"


def test_anthropic_without_key_fails_fast(monkeypatch):
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY is not set"):
        load(monkeypatch, AGENTLAB_PROVIDER="anthropic")


def test_blank_anthropic_key_counts_as_missing(monkeypatch):
    # .env.example ships with `ANTHROPIC_API_KEY=`; copying it unchanged must not look like a key.
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        load(monkeypatch, AGENTLAB_PROVIDER="anthropic", ANTHROPIC_API_KEY="  ")


def test_other_providers_do_not_need_an_anthropic_key(monkeypatch):
    assert load(monkeypatch, AGENTLAB_PROVIDER="bedrock").anthropic_api_key is None


def test_bad_number_names_the_env_var(monkeypatch):
    with pytest.raises(ConfigError, match="AGENTLAB_MAX_TOKENS"):
        load(monkeypatch, AGENTLAB_PROVIDER="ollama", AGENTLAB_MAX_TOKENS="lots")


# --- Defaults (design §4) and Requirement 2.7 ---------------------------------------------------
# These prove that, with only AGENTLAB_PROVIDER set, every other setting gets its documented
# default value.


def test_defaults(monkeypatch):
    s = load(monkeypatch, AGENTLAB_PROVIDER="bedrock")
    assert s.temperature == 0.0
    assert s.max_tokens == 2048
    assert s.bedrock_model_id == "us.amazon.nova-pro-v1:0"
    assert s.aws_region == "us-east-1"
    assert s.anthropic_model_id == "claude-haiku-5-5"
    assert s.ollama_host == "http://localhost:11434"
    assert s.conversation_manager == "summarizing"


# `parametrize` runs the SAME test once per row below: 3 providers -> 3 separate test runs.
@pytest.mark.parametrize(
    ("provider", "expected"),
    [
        ("anthropic", "claude-haiku-5-5"),
        ("bedrock", "us.amazon.nova-pro-v1:0"),
        ("ollama", "llama3.1"),
    ],
)
def test_default_model_follows_provider(monkeypatch, provider, expected):
    s = load(monkeypatch, AGENTLAB_PROVIDER=provider, ANTHROPIC_API_KEY="sk-test")
    assert s.model_id_for("budget") == expected


# --- Requirement 2.6: per-role model override ---------------------------------------------------
# These prove that AGENTLAB_MODEL_ID_<ROLE> changes the model for that one agent role only,
# and that it can come from the shell or from .env (the shell wins).


def test_role_override_wins_for_that_role_only(monkeypatch):
    s = load(
        monkeypatch,
        AGENTLAB_PROVIDER="anthropic",
        ANTHROPIC_API_KEY="sk-test",
        AGENTLAB_MODEL_ID_BUDGET="claude-sonnet-5-5",
    )
    assert s.model_id_for("budget") == "claude-sonnet-5-5"
    assert s.model_id_for("BUDGET") == "claude-sonnet-5-5"
    assert s.model_id_for("advisor") == "claude-haiku-5-5"


def test_role_override_read_from_env_file(monkeypatch, tmp_path):
    # Write a throwaway .env file in a temporary folder, then load from it.
    env_file = tmp_path / ".env"
    env_file.write_text("AGENTLAB_PROVIDER=ollama\nAGENTLAB_MODEL_ID_BUDGET=qwen3\n")
    s = load_settings(env_file=env_file)
    assert s.provider == "ollama"
    assert s.model_id_for("budget") == "qwen3"


def test_environment_beats_env_file(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("AGENTLAB_PROVIDER=ollama\nAGENTLAB_MODEL_ID_BUDGET=from-file\n")
    monkeypatch.setenv("AGENTLAB_MODEL_ID_BUDGET", "from-shell")
    assert load_settings(env_file=env_file).model_id_for("budget") == "from-shell"


# --- Secrets never show up in text ---------------------------------------------------------------
# This proves the API key is hidden when settings are printed, logged or turned into JSON,
# but can still be read on purpose with .get_secret_value() (which providers.py will do).


def test_api_key_is_hidden_everywhere(monkeypatch):
    s = load(monkeypatch, AGENTLAB_PROVIDER="anthropic", ANTHROPIC_API_KEY="sk-ant-secret-123")
    assert "sk-ant-secret-123" not in repr(s)
    assert "sk-ant-secret-123" not in str(s)
    assert "sk-ant-secret-123" not in s.model_dump_json()
    assert s.anthropic_api_key.get_secret_value() == "sk-ant-secret-123"
