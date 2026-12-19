"""Settings for every agent in the lab (design §4, Requirement 2).

WHAT THIS FILE DOES
    An agent needs to know things like "which AI company do I talk to?", "which model?" and
    "what is the API key?". We do NOT type those into the code. Instead they live in a `.env`
    file (or in your terminal's environment variables), and this file reads them.

WHY
    - Secrets (API keys) stay out of the code, so they never end up on GitHub.
    - You can switch model or provider by changing one line in `.env`, with no code changes.
    - Every setting is checked ONCE at startup. If something is wrong, you get a clear message
      straight away, not a confusing crash halfway through an agent run ("fail fast").

HOW TO USE IT
    from agentlab.common.config import load_settings
    settings = load_settings()           # reads .env, checks everything
    settings.provider                    # -> "anthropic"
    settings.model_id_for("budget")      # -> "claude-haiku-5-5"
"""

# Lets us write type hints like `-> Settings` inside the Settings class itself.
from __future__ import annotations

import os  # access to environment variables (os.environ)
from pathlib import Path  # a nicer way to handle file paths than plain strings
from typing import Literal  # "only these exact values are allowed"

from dotenv import dotenv_values  # reads a .env file into a dict
from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator

# pydantic-settings = Pydantic + "fill the fields from env vars and .env automatically".
from pydantic_settings import BaseSettings, SettingsConfigDict

# ---------------------------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------------------------

# The only three providers we support. `Literal` means Pydantic rejects anything else,
# for example AGENTLAB_PROVIDER=bogus.
Provider = Literal["bedrock", "anthropic", "ollama"]
PROVIDERS: tuple[str, ...] = ("anthropic", "bedrock", "ollama")

# Per-role model override. Each agent has a "role" (today: "budget"). Setting
# AGENTLAB_MODEL_ID_BUDGET=claude-sonnet-5-5 gives ONLY the budget agent a different model.
ROLE_OVERRIDE_PREFIX = "AGENTLAB_MODEL_ID_"

# Shown to the user when the provider is missing or wrong, so they know exactly what to do.
PROVIDER_HELP = """\
Set AGENTLAB_PROVIDER in your .env file to one of:
  anthropic  Claude API, billed per token (separate from a claude.ai subscription).
             Needs: ANTHROPIC_API_KEY (get one at https://platform.claude.com)
             Optional: AGENTLAB_ANTHROPIC_MODEL_ID (default claude-haiku-5-5)
  bedrock    Amazon Bedrock, billed to your AWS account.
             Needs: AWS credentials (for example from `aws configure`)
             Optional: AGENTLAB_BEDROCK_MODEL_ID, AGENTLAB_AWS_REGION (default us-east-1)
  ollama     Free local models. Needs Ollama running (https://ollama.com).
             Optional: AGENTLAB_OLLAMA_HOST, AGENTLAB_OLLAMA_MODEL_ID (default llama3.1)
See .env.example for every setting."""


# ---------------------------------------------------------------------------------------------
# Our own error type
# ---------------------------------------------------------------------------------------------


class ConfigError(Exception):
    """A setting is missing or invalid. The message says what to fix.

    Having our own error type lets the `lab` command catch exactly this problem and print the
    friendly message, instead of a long Python traceback.
    """


# ---------------------------------------------------------------------------------------------
# The Settings class: one field per setting
# ---------------------------------------------------------------------------------------------


class Settings(BaseSettings):
    """Every setting, validated. Env var names are AGENTLAB_<FIELD>, except ANTHROPIC_API_KEY.

    How to read a field line, for example `max_tokens: int = Field(default=2048, gt=0)`:
        max_tokens   -> the field name; the env var is AGENTLAB_MAX_TOKENS (prefix + upper case)
        int          -> the type; Pydantic converts the text "2048" from .env into the number 2048
        default=2048 -> used when the env var is not set
        gt=0         -> a rule: must be greater than 0, otherwise it is an error
    A field with no default (like `provider`) is REQUIRED.
    """

    # Tell pydantic-settings where to look:
    #   env_prefix="AGENTLAB_" -> field `provider` is read from env var AGENTLAB_PROVIDER
    #   env_file=".env"        -> also read the .env file in the current folder
    #   extra="ignore"         -> unrelated lines in .env are fine, not an error
    # Priority: a real environment variable beats the same name in .env.
    model_config = SettingsConfigDict(env_prefix="AGENTLAB_", env_file=".env", extra="ignore")

    # Which company serves the model. Required: there is no default on purpose,
    # so you always choose consciously (and know who is billing you).
    provider: Provider

    # --- Amazon Bedrock settings ---
    bedrock_model_id: str = "us.amazon.nova-pro-v1:0"
    aws_region: str = "us-east-1"

    # --- Anthropic (Claude API) settings ---
    # `validation_alias` means: read this from ANTHROPIC_API_KEY, WITHOUT the AGENTLAB_ prefix,
    # because that is the standard name the Anthropic SDK and other tools already use.
    # `SecretStr` wraps the key so that printing or logging it shows '**********', not the key.
    # To get the real value you must call .get_secret_value() on purpose.
    anthropic_api_key: SecretStr | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
    anthropic_model_id: str = "claude-haiku-5-5"  # cheapest current Claude model; fine to learn on

    # --- Ollama (free, local) settings ---
    ollama_host: str = "http://localhost:11434"  # where the Ollama app listens on your Mac
    ollama_model_id: str = "llama3.1"

    # --- How the model generates text ---
    # temperature: 0 = most predictable answers, higher = more varied. Must be between 0 and 1.
    # (Claude ignores this; see providers.py and NOTES.md, Task 1.5.)
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    # max_tokens: the longest answer the model may write (a token is roughly 3/4 of a word).
    max_tokens: int = Field(default=2048, gt=0)

    # --- Short-term memory (used in later tasks) ---
    # When a chat gets long, either summarize old messages or keep only the last N.
    conversation_manager: Literal["summarizing", "sliding"] = "summarizing"
    window_size: int = Field(default=20, gt=0)  # N for "sliding"

    # Allow tests that call a real (paid) model. Off by default so normal test runs are free.
    run_live: bool = False

    # Per-role model overrides, for example {"BUDGET": "claude-sonnet-5-5"}.
    # Not read by pydantic-settings itself (the names vary per role); load_settings() fills it.
    # exclude=True keeps it out of model_dump() output.
    model_id_overrides: dict[str, str] = Field(default_factory=dict, exclude=True)

    # -----------------------------------------------------------------------------------------
    # Validators: small functions Pydantic runs to clean up or check values.
    #   mode="before" -> runs on the RAW text from .env, before type checking
    #   mode="after"  -> runs on the finished object, so it can look at several fields at once
    # -----------------------------------------------------------------------------------------

    @field_validator("provider", mode="before")
    @classmethod
    def _normalize_provider(cls, value: object) -> object:
        # Be forgiving about typing: accept " Anthropic " as well as "anthropic".
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("anthropic_api_key", mode="before")
    @classmethod
    def _blank_key_is_missing(cls, value: object) -> object:
        # .env.example contains `ANTHROPIC_API_KEY=` (empty). If you copy it without filling it
        # in, treat that as "no key", not as a key that is an empty string.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _check_provider_needs(self) -> Settings:
        # Cross-field rule: the key is optional in general, but REQUIRED for anthropic.
        # Checking here means you find out at startup, not on your first agent call.
        if self.provider == "anthropic" and self.anthropic_api_key is None:
            raise ValueError("ANTHROPIC_API_KEY is required when AGENTLAB_PROVIDER=anthropic")
        return self

    # -----------------------------------------------------------------------------------------
    # Helper methods
    # -----------------------------------------------------------------------------------------

    def default_model_id(self) -> str:
        """The model ID for the chosen provider, before any per-role override."""
        # A dict used as a lookup table: pick the entry for the current provider.
        return {
            "anthropic": self.anthropic_model_id,
            "bedrock": self.bedrock_model_id,
            "ollama": self.ollama_model_id,
        }[self.provider]

    def model_id_for(self, role: str) -> str:
        """The model ID an agent role should use: AGENTLAB_MODEL_ID_<ROLE>, else the default.

        Example: model_id_for("budget") returns AGENTLAB_MODEL_ID_BUDGET if it is set,
        otherwise the provider's default model.
        """
        # `.get()` returns None when the role has no override; `or` then falls back.
        return self.model_id_overrides.get(role.upper()) or self.default_model_id()


# ---------------------------------------------------------------------------------------------
# Private helpers (the leading underscore means "only used inside this file")
# ---------------------------------------------------------------------------------------------


def _role_overrides(env_file: Path | None) -> dict[str, str]:
    """Collect AGENTLAB_MODEL_ID_<ROLE> from .env, then the environment (which wins).

    Example: AGENTLAB_MODEL_ID_BUDGET=claude-sonnet-5-5  ->  {"BUDGET": "claude-sonnet-5-5"}
    """
    values: dict[str, str | None] = {}
    # 1. Values from the .env file, if there is one.
    if env_file is not None and env_file.is_file():
        values.update(dotenv_values(env_file))
    # 2. Real environment variables, added second so they overwrite .env (same rule as above).
    values.update(os.environ)
    # 3. Keep only names that start with AGENTLAB_MODEL_ID_ and have a non-empty value.
    #    This is a "dict comprehension": {key: value for ... in ... if ...}.
    return {
        name.removeprefix(ROLE_OVERRIDE_PREFIX).upper(): value.strip()
        for name, value in values.items()
        if name.upper().startswith(ROLE_OVERRIDE_PREFIX) and value and value.strip()
    }


def _friendly(exc: ValidationError) -> str:
    """Turn Pydantic's errors into one short message per problem, using env var names.

    Pydantic's own error text talks about Python field names ("provider: Input should be ...").
    The user edits .env, so we translate to the names they actually type (AGENTLAB_PROVIDER).
    """
    lines: list[str] = []
    provider_problem = False
    # A ValidationError can contain several problems; handle each one.
    for err in exc.errors():
        # err["loc"] says which field failed, for example ("provider",). Empty for cross-field
        # errors such as our _check_provider_needs rule.
        field = str(err["loc"][0]) if err["loc"] else ""
        if field == "provider":
            provider_problem = True
            given = err.get("input")
            if err["type"] == "missing":
                lines.append("AGENTLAB_PROVIDER is not set.")
            else:
                # !r prints the value with quotes, so 'bogus' and '' are easy to see.
                lines.append(f"AGENTLAB_PROVIDER={given!r} is not a provider this lab supports.")
        elif field == "ANTHROPIC_API_KEY" or "ANTHROPIC_API_KEY" in err["msg"]:
            lines.append(
                "ANTHROPIC_API_KEY is not set, and AGENTLAB_PROVIDER=anthropic needs it. "
                "Get a key at https://platform.claude.com and put it in .env."
            )
        else:
            # Any other bad value, for example AGENTLAB_MAX_TOKENS=lots.
            name = f"AGENTLAB_{field.upper()}" if field else "a setting"
            lines.append(f"{name}: {err['msg']} (got {err.get('input')!r}).")
    message = "Configuration problem:\n  " + "\n  ".join(lines)
    # If the provider itself is the problem, also show the full menu of choices.
    if provider_problem:
        message += "\n\n" + PROVIDER_HELP
    return message


# ---------------------------------------------------------------------------------------------
# The one function the rest of the code calls
# ---------------------------------------------------------------------------------------------


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Load and check every setting once. Raises ConfigError with a fix-it message.

    `env_file=None` reads only real environment variables (tests use this, so your own .env
    file can never change a test result).
    """
    path = Path(env_file) if env_file is not None else None
    try:
        # Creating Settings() is where pydantic-settings reads .env + env vars and runs every
        # type check and validator above. `_env_file` overrides the default ".env" location.
        settings = Settings(_env_file=path)  # type: ignore[call-arg]
    except ValidationError as exc:
        # `from None` hides Pydantic's long traceback; our message already says what to fix.
        raise ConfigError(_friendly(exc)) from None
    settings.model_id_overrides = _role_overrides(path)
    return settings
