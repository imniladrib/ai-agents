"""The `lab` command. Each project registers its own subcommand here."""

from __future__ import annotations

import argparse
from importlib.metadata import PackageNotFoundError, version

from agentlab import __version__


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
    parser.add_subparsers(dest="command", metavar="<command>")
    # 001 Budget Agent (Task 3) registers: lab budget ask|chat
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    return 0
