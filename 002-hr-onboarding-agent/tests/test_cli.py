"""Tests for the `lab` command itself. The onboarding commands get their own tests in Task 2."""

import pytest

from agentlab import __version__
from agentlab.cli import main


def test_version_prints_both_versions(capsys):
    # argparse handles --version by printing and then exiting, so we expect SystemExit.
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert f"agentlab {__version__}" in out
    assert "strands-agents" in out


def test_no_command_prints_help(capsys):
    assert main([]) == 0
    assert "usage: lab" in capsys.readouterr().out
