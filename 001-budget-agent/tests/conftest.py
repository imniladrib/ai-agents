"""Shared test setup. Tests marked @pytest.mark.live call a real model; skipped by default."""

import os

import pytest


def pytest_collection_modifyitems(config, items):
    if os.environ.get("AGENTLAB_RUN_LIVE") == "1":
        return
    skip_live = pytest.mark.skip(
        reason="live test: set AGENTLAB_RUN_LIVE=1 to run (calls a real model)"
    )
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)
