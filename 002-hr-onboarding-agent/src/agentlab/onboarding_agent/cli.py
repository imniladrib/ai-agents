"""The `lab onboarding ...` commands (Task 2.2).

    lab onboarding ask "How much PTO do new hires get?"
    lab onboarding ask --show-messages "..."     # also print every message in the agent loop

WHAT THIS FILE DOES
    It turns words typed in the terminal into a function call, like a Spring @RestController
    turns an HTTP request into a method call. The real work happens in agent.py (build the agent)
    and common/chat.py (run it and print the answer).

COMING LATER: `chat` (Task 3), `--session` (Task 4) and `plan` (Task 5).
"""

from __future__ import annotations

# argparse is Python's built-in library for reading command-line arguments.
import argparse


def register(subparsers: argparse._SubParsersAction) -> None:
    """Add `onboarding` and its sub-commands to the main `lab` command.

    agentlab/cli.py calls this once at startup. "Subparser" is argparse's word for a command
    inside a command: `lab` contains `onboarding`, and `onboarding` contains `ask`.
    """
    onboarding = subparsers.add_parser("onboarding", help="the 002 HR Onboarding Agent")
    commands = onboarding.add_subparsers(dest="onboarding_command", metavar="<onboarding command>")
    commands.required = True  # `lab onboarding` alone shows an error that names what is missing

    ask = commands.add_parser("ask", help="ask one question and get one answer")
    # nargs="+" means "one or more words", collected in a list. So both `ask hi there` and
    # `ask "hi there"` work, and `ask` with no question is an error.
    ask.add_argument("question", nargs="+", help="your question")
    ask.add_argument(
        "--show-messages",
        action="store_true",  # a flag: present -> True, absent -> False
        help="after the answer, print every message in the agent loop",
    )
    # Remember which function runs this command. The main CLI then calls args.handler(args).
    ask.set_defaults(handler=_ask)


def _ask(args: argparse.Namespace) -> int:
    """Run `lab onboarding ask`. Returns the exit code: 0 means success."""
    # Imports inside the function keep `lab --help` fast: the agent framework is loaded only when
    # you really ask a question.
    from agentlab.common.chat import run_ask
    from agentlab.common.config import load_settings
    from agentlab.onboarding_agent.agent import build_onboarding_agent

    # 1. Read and check .env. A problem raises ConfigError, which the main CLI prints nicely.
    settings = load_settings()
    # 2. Build the agent. Still free: nothing has been sent yet.
    agent = build_onboarding_agent(settings)
    # 3. Ask. This is where the model is called, and where it costs money.
    #    " ".join turns the list of words back into one sentence.
    run_ask(agent, " ".join(args.question), show_messages=args.show_messages)
    return 0
