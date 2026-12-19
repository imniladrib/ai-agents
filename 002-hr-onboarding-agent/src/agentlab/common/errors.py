"""Turn provider errors into one short line that says what to do (design §8, Req. 7.4, Task 5.3).

WHY
    When a call to the model fails, the raw exception is long and written for library
    developers ("httpx.ConnectError: All connection attempts failed", 40 lines of traceback).
    The user needs to know WHAT went wrong and WHAT TO DO, in one line. The full traceback is
    still available with `lab --verbose ...` for debugging.

HOW
    Exceptions are often wrapped: a library catches one error and raises another "from" it.
    Python keeps the chain in `exc.__cause__` (explicit `raise X from Y`) and `exc.__context__`
    (an error raised while handling another). We walk the whole chain and match each error
    against known cases, most specific first.

    These cases come from real failures seen while building this (NOTES.md, Task 5): a wrong
    Anthropic key raises anthropic.AuthenticationError (401), and Ollama not running raises
    httpx.ConnectError.
"""

from __future__ import annotations

from collections.abc import Iterator

import anthropic
import httpx
from strands.types.exceptions import (
    ContextWindowOverflowException,
    MaxTokensReachedException,
    ModelThrottledException,
)

from agentlab.common.config import Settings


def friendly_error(exc: BaseException, settings: Settings | None = None) -> str:
    """Return one actionable line for an error raised while running an agent."""
    for err in _chain(exc):
        message = _match(err, settings)
        if message:
            return message
    # Not a case we know: still one line, with the type, which is what you'd search for.
    return f"Unexpected error: {type(exc).__name__}: {exc}"


def _chain(exc: BaseException) -> Iterator[BaseException]:
    """Yield the error, then the error it was raised from, and so on (at most 10 deep)."""
    # A generator function: `yield` hands out one value at a time to the `for` loop above.
    seen = 0
    current: BaseException | None = exc
    while current is not None and seen < 10:
        yield current
        current = current.__cause__ or current.__context__
        seen += 1


def _match(err: BaseException, settings: Settings | None) -> str | None:
    """One known error -> one line. None means "not this one, keep looking down the chain"."""
    provider = settings.provider if settings else "the provider"

    # `match` with CLASS PATTERNS: `case anthropic.AuthenticationError():` means "if err is an
    # instance of this class". Order matters: the first matching case wins, so subclasses
    # (more specific) come before their parent classes.
    match err:
        # --- Anthropic API ---
        case anthropic.AuthenticationError():
            return (
                "The Anthropic API rejected your API key (401). Check ANTHROPIC_API_KEY in .env, "
                "or create a new key at https://platform.claude.com."
            )
        case anthropic.PermissionDeniedError():
            return "Your Anthropic API key isn't allowed to use this model (403)."
        case anthropic.NotFoundError():
            model = settings.model_id_for("onboarding") if settings else "the model"
            return f"Model {model!r} was not found (404). Check the model ID in .env."
        case anthropic.RateLimitError() | ModelThrottledException():
            return f"{provider} is rate-limiting requests. Wait a minute and try again."
        case anthropic.BadRequestError() if "credit balance" in str(err).lower():
            return "Your Anthropic credit balance is too low. Add funds at platform.claude.com."
        case anthropic.APIConnectionError():
            return "Couldn't reach the Anthropic API. Check your internet connection."

        # --- Ollama (local) ---
        case httpx.ConnectError() if provider == "ollama":
            host = settings.ollama_host if settings else "http://localhost:11434"
            return f"Ollama is not running at {host}. Start the Ollama app, or run `ollama serve`."

        # --- Any provider ---
        case ContextWindowOverflowException():
            return "The conversation is too long for the model. Type /reset to start over."
        case MaxTokensReachedException():
            return (
                "The answer hit AGENTLAB_MAX_TOKENS. Raise it in .env, or ask a narrower question."
            )
        case httpx.ConnectError() | httpx.TimeoutException():
            return f"Couldn't connect to {provider}. Check your internet connection."

    # --- Amazon Bedrock: matched by name, so the AWS library is never imported unless used. ---
    name = type(err).__name__
    if name in {"NoCredentialsError", "PartialCredentialsError"}:
        return "No AWS credentials found for Bedrock. Run `aws configure` or set AWS_PROFILE."
    if name == "ClientError" and "AccessDenied" in str(err):
        return "AWS denied access to Bedrock. Enable model access in the Bedrock console."
    return None
