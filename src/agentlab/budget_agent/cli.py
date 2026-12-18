"""The `lab budget ...` commands (Requirement 7.1).

    lab budget ask "I earn $5,000 a month. How should I split it?"
    lab budget ask --show-messages "..."      # also print every message in the agent loop
    lab budget chat                           # a conversation that remembers earlier turns

Each project adds its own subcommand like this, through one register() function, so the main
`lab` command (agentlab/cli.py) never needs to know any project's details.
"""

from __future__ import annotations

import argparse


def register(subparsers: argparse._SubParsersAction) -> None:
    """Add `budget` and its sub-commands to the main `lab` command."""
    budget = subparsers.add_parser("budget", help="the 001 Budget Agent")
    budget_commands = budget.add_subparsers(dest="budget_command", metavar="<budget command>")
    budget_commands.required = True  # `lab budget` alone shows an error listing the choices

    ask = budget_commands.add_parser("ask", help="ask one question and get one answer")
    # nargs="+" means "one or more words", so both `ask hi there` and `ask "hi there"` work.
    ask.add_argument("question", nargs="+", help="your question")
    ask.add_argument(
        "--show-messages",
        action="store_true",  # a flag: present -> True, absent -> False
        help="after the answer, print every message in the agent loop",
    )
    # set_defaults(handler=...) attaches the function that runs for this command.
    ask.set_defaults(handler=_ask)

    chat = budget_commands.add_parser("chat", help="chat; type /help inside for commands")
    chat.set_defaults(handler=_chat)


def _ask(args: argparse.Namespace) -> int:
    # Imports inside the function: `lab --version` and `lab --help` stay fast, because the
    # agent framework is only loaded when you actually ask a question.
    from agentlab.budget_agent.agent import build_budget_agent
    from agentlab.common.chat import run_ask
    from agentlab.common.config import load_settings

    settings = load_settings()  # raises ConfigError on a bad .env; the main CLI prints it
    agent = build_budget_agent(settings)
    run_ask(agent, " ".join(args.question), show_messages=args.show_messages)
    return 0


def _chat(args: argparse.Namespace) -> int:
    from agentlab.budget_agent.agent import build_budget_agent
    from agentlab.common.chat import run_chat
    from agentlab.common.config import load_settings
    from agentlab.common.errors import friendly_error

    settings = load_settings()
    agent = build_budget_agent(settings)
    # A lambda is a tiny unnamed function. This one fills in `settings`, so error messages can
    # name the provider and model ("Ollama is not running at http://localhost:11434").
    run_chat(agent, describe_error=lambda exc: friendly_error(exc, settings))
    return 0
