"""Tests for common/providers.py: Requirement 2.3–2.9 (Task 2.4).

THE TRICK USED HERE: "patching" (replacing a real class with a fake one)
    We want to check that build_model() picks the right class with the right settings, but we
    do NOT want to create real clients or contact Anthropic, AWS or Ollama in a unit test.
    So each test replaces the real model class (for example AnthropicModel) with FakeModel,
    which only records the arguments it was given. Then we assert on those arguments.

    monkeypatch.setattr(module, "AnthropicModel", FakeModel) does the swap, and pytest undoes
    it automatically after the test. This works because providers.py imports the class at the
    moment build_model() runs (lazy import), so it picks up our fake.

These tests are free and work offline.
"""

import logging

import pytest
import strands.models.anthropic
import strands.models.bedrock
import strands.models.ollama

from agentlab.common.config import Settings
from agentlab.common.providers import build_model

SECRET = "sk-ant-test-not-a-real-key-123"


class FakeModel:
    """Stands in for a real Strands model class. Remembers how it was created."""

    def __init__(self, *args, **kwargs):
        self.args = args  # positional arguments, e.g. the Ollama host
        self.kwargs = kwargs  # keyword arguments, e.g. model_id=...


@pytest.fixture
def fakes(monkeypatch):
    """Replace all three real model classes with fakes, and return them by provider name."""
    classes = {}
    for provider, module, class_name in [
        ("anthropic", strands.models.anthropic, "AnthropicModel"),
        ("bedrock", strands.models.bedrock, "BedrockModel"),
        ("ollama", strands.models.ollama, "OllamaModel"),
    ]:
        # A separate subclass per provider, so a test can check WHICH class was built.
        fake = type(f"Fake{class_name}", (FakeModel,), {})
        monkeypatch.setattr(module, class_name, fake)
        classes[provider] = fake
    return classes


def make_settings(provider: str, **overrides) -> Settings:
    """Build Settings directly (no .env, no environment) for a test."""
    values = {"provider": provider, "anthropic_api_key": SECRET, **overrides}
    # model_validate() creates Settings from a plain dict. ANTHROPIC_API_KEY is the field's
    # alias (see config.py), so we pass it under that name.
    values["ANTHROPIC_API_KEY"] = values.pop("anthropic_api_key")
    return Settings.model_validate(values)


# --- Each provider builds the right class with the right settings (R2.3, R2.4, R2.5) -----------


def test_anthropic(fakes):
    model = build_model("budget", make_settings("anthropic"))
    assert isinstance(model, fakes["anthropic"])
    assert model.kwargs["model_id"] == "claude-haiku-5-5"
    assert model.kwargs["max_tokens"] == 2048
    assert model.kwargs["client_args"] == {"api_key": SECRET}  # real key handed to the SDK


def test_anthropic_gets_no_temperature(fakes):
    # Task 1.5 finding: Claude rejects a temperature setting, so we must never send one,
    # not as an argument and not inside `params`.
    model = build_model("budget", make_settings("anthropic", temperature=0.0))
    assert "temperature" not in model.kwargs
    assert "temperature" not in model.kwargs.get("params", {})


def test_bedrock(fakes):
    model = build_model("budget", make_settings("bedrock", aws_region="eu-west-1"))
    assert isinstance(model, fakes["bedrock"])
    assert model.kwargs["model_id"] == "us.amazon.nova-pro-v1:0"
    assert model.kwargs["region_name"] == "eu-west-1"
    assert model.kwargs["temperature"] == 0.0  # R2.7: temperature 0 by default


def test_ollama(fakes):
    model = build_model("budget", make_settings("ollama", ollama_host="http://box:11434"))
    assert isinstance(model, fakes["ollama"])
    assert model.args == ("http://box:11434",)  # host is the first positional argument
    assert model.kwargs["model_id"] == "llama3.1"
    assert model.kwargs["temperature"] == 0.0


# --- Per-role override flows through to the model (R2.6) -----------------------------------------


def test_role_override_reaches_the_model(fakes):
    settings = make_settings("anthropic")
    settings.model_id_overrides = {"BUDGET": "claude-sonnet-5-5"}
    assert build_model("budget", settings).kwargs["model_id"] == "claude-sonnet-5-5"
    assert build_model("advisor", settings).kwargs["model_id"] == "claude-haiku-5-5"


# --- Logging: says what is used, never the key (R2.9) --------------------------------------------


def test_logs_provider_and_model_but_never_the_key(fakes, caplog):
    # caplog is a pytest fixture that captures log lines so the test can read them.
    with caplog.at_level(logging.INFO, logger="agentlab.common.providers"):
        build_model("budget", make_settings("anthropic"))
    assert "provider=anthropic" in caplog.text
    assert "model_id=claude-haiku-5-5" in caplog.text
    assert SECRET not in caplog.text
