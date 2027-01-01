"""The `lab` command for 002. Copied from 001, without the budget commands.

    lab --version
    lab onboarding ask "..."            (one question, one answer)
    lab --verbose onboarding ask "..."  (also show log lines and full error tracebacks)

Coming with the tasks: `lab onboarding chat` (Task 3) and `plan` (Task 5).

It is listed under [project.scripts] in pyproject.toml, which is how `uv run lab` finds main().
"""

from __future__ import annotations

import argparse
import logging
import sys
from importlib.metadata import PackageNotFoundError, version

from agentlab import __version__
from agentlab.common.config import ConfigError, load_settings
from agentlab.onboarding_agent import cli as onboarding_cli

# Exit codes: the number a program hands back to the shell. 0 means success. Scripts and CI
# can check it, for example `lab onboarding ask hi || echo "it failed"`.
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CONFIG = 2


def _strands_version() -> str:
    try:
        return version("strands-agents")
    except PackageNotFoundError:
        return "not installed"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lab", description="Agent lab: one agent per project.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"agentlab {__version__} (strands-agents {_strands_version()})",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="show log lines (provider, model, HTTP calls) and full error tracebacks",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="<command>")
    # Plug in the `onboarding` commands. Their details live in onboarding_agent/cli.py.
    onboarding_cli.register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return EXIT_OK

    # Log lines (like "provider=anthropic, model_id=claude-haiku-5-5") only with --verbose.
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    # Run the command, and turn errors into short messages instead of long tracebacks.
    try:
        return args.handler(args)
    except ConfigError as exc:
        # A problem in .env: config.py already wrote a message that says what to fix.
        print(exc, file=sys.stderr)
        return EXIT_CONFIG
    except KeyboardInterrupt:
        # Ctrl+C: stop quietly.
        print("\nStopped.", file=sys.stderr)
        return EXIT_ERROR
    except Exception as exc:
        # Anything else, for example the network is down or the API key was rejected.
        if args.verbose:
            raise  # show the full traceback for debugging
        from agentlab.common.errors import friendly_error

        print(f"Error: {friendly_error(exc, _settings_or_none())}", file=sys.stderr)
        print("Run again with --verbose for details.", file=sys.stderr)
        return EXIT_ERROR


def _settings_or_none():
    """The settings, if they load; used only to make an error message more specific."""
    try:
        return load_settings()
    except ConfigError:
        return None


if __name__ == "__main__":
    sys.exit(main())
