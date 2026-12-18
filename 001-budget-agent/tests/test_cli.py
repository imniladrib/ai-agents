import pytest

from agentlab import __version__
from agentlab.cli import main


def test_version_prints_both_versions(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert f"agentlab {__version__}" in out
    assert "strands-agents" in out


def test_no_command_prints_help(capsys):
    assert main([]) == 0
    assert "usage: lab" in capsys.readouterr().out


# --- Task 2's "Done when": a bad provider prints the helpful error, not a traceback -----------


def test_bad_provider_prints_friendly_error(monkeypatch, capsys):
    monkeypatch.setenv("AGENTLAB_PROVIDER", "bogus")
    assert main(["budget", "ask", "hi"]) == 2  # exit code 2 = configuration problem
    err = capsys.readouterr().err
    assert "AGENTLAB_PROVIDER='bogus' is not a provider" in err
    assert "Traceback" not in err


def test_budget_ask_is_listed_in_help(capsys):
    with pytest.raises(SystemExit):
        main(["budget", "--help"])
    assert "ask" in capsys.readouterr().out
