"""The model factory (design §5, Requirement 2.3–2.9).

WHAT THIS FILE DOES
    It turns your settings (from config.py) into a ready-to-use model object: the "brain" an
    agent talks to. One function does it all:

        model = build_model("budget", settings)

    You get back a Strands model object (AnthropicModel, BedrockModel or OllamaModel). Strands
    gives all three the same interface, so the agent code never needs to know which one it got.

WHY A "FACTORY"
    A factory is a function whose job is to build the right kind of object for you.
    The agent (Task 3) will just say "give me a model for the budget role". Which company serves
    it, which model ID, which settings: all decided HERE, from .env. Change AGENTLAB_PROVIDER in
    .env and every agent switches provider with no code changes. That is the main lesson of
    Task 2: the model is a part you can swap.

WHAT THIS FILE DOES NOT DO
    It does not send any message to a model. Building the object only stores settings; the
    first real request happens later, when an agent runs.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, assert_never

from agentlab.common.config import Settings

# TYPE_CHECKING is False when the program runs, True only for code editors and type checkers.
# So this import costs nothing at runtime but still lets the editor understand `-> Model`.
if TYPE_CHECKING:
    from strands.models import Model

# A logger named after this module ("agentlab.common.providers"). Log lines say which
# provider and model are in use, which is very useful when an agent behaves unexpectedly.
logger = logging.getLogger(__name__)


def build_model(role: str, settings: Settings) -> Model:
    """Build the model object for one agent role.

    Args:
        role: the agent's role name, for example "budget". It picks the model ID:
            AGENTLAB_MODEL_ID_BUDGET if set, otherwise the provider's default.
        settings: the checked settings from load_settings().

    Returns:
        A Strands model object, ready to hand to an Agent.
    """
    # Which exact model to use for this role (see Settings.model_id_for in config.py).
    model_id = settings.model_id_for(role)

    # Log WHAT we use, never the API key. Only plain, non-secret values go into this line.
    logger.info("Model for role %r: provider=%s, model_id=%s", role, settings.provider, model_id)

    # `match` picks ONE branch based on the provider name: Python's modern version of a switch
    # (added in Python 3.10). Like Java 21's switch, there is no fall-through and no `break`:
    # only the first matching `case` runs, and `return` then leaves the function.
    # Why match and not if/elif: the provider is one of a FIXED set of values (the Literal in
    # config.py), and `match` + `assert_never` (bottom of the function) lets a type checker
    # prove every one of them is handled. See the note at `case _`.
    #
    # Each branch imports its model class INSIDE the branch ("lazy import"). Why:
    #   - Python only loads the library for the provider you actually chose.
    #   - If you use Anthropic, the AWS code is never even loaded, so a missing or broken AWS
    #     setup can't affect you, and no AWS call can happen (Requirement 2.8).
    match settings.provider:
        case "anthropic":
            from strands.models.anthropic import AnthropicModel

            return AnthropicModel(
                # client_args go to the Anthropic SDK client. get_secret_value() unwraps the
                # SecretStr from config.py: the ONE place the real key is read, on purpose.
                client_args={"api_key": settings.anthropic_api_key.get_secret_value()},
                model_id=model_id,
                max_tokens=settings.max_tokens,
                # NO temperature here, on purpose. Current Claude models reject a temperature
                # setting, and the installed Anthropic SDK refuses it too, so sending one would
                # make every request fail. Found in Task 1.5; details in NOTES.md.
            )

        case "bedrock":
            from strands.models.bedrock import BedrockModel

            return BedrockModel(
                # AWS credentials are NOT passed here: boto3 (the AWS library) finds them
                # itself, from `aws configure`, environment variables or an AWS profile.
                model_id=model_id,
                region_name=settings.aws_region,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )

        case "ollama":
            from strands.models.ollama import OllamaModel

            return OllamaModel(
                # The address of the Ollama app running on your machine. No key needed: it's
                # local and free.
                settings.ollama_host,
                model_id=model_id,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )

        case _:
            # `case _` means "anything else". With the three cases above it should be
            # impossible to get here, and assert_never() says exactly that:
            #   - A type checker (for example mypy or pyright) knows `settings.provider` can only be
            #     "anthropic", "bedrock" or "ollama". If someone adds a 4th provider to
            #     config.py but forgets a `case` for it, the checker reports THIS line as an
            #     error, before the code ever runs. (Java gives the same safety for a switch
            #     over an enum or sealed type.)
            #   - If it is somehow reached at runtime anyway, it raises an AssertionError.
            assert_never(settings.provider)
