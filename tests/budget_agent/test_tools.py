"""Tests for budget_agent/tools.py (Task 3.1, Requirement 3.1–3.4 and 3.7).

The @tool decorator still lets us call the function like normal Python, so these tests need no
model, no network and no money. Each tool gets: a typical case, custom inputs, and bad inputs.
"""

import json
import math

import pytest

from agentlab.budget_agent.tools import calculate_budget_breakdown


def numbers(result: str) -> dict:
    """Pull the JSON part (the 2nd line) out of a tool's reply."""
    return json.loads(result.splitlines()[1])


# --- Typical use --------------------------------------------------------------------------------


def test_default_is_50_30_20():
    # The example from the spec: $5,000 -> $2,500 / $1,500 / $1,000.
    result = calculate_budget_breakdown(monthly_income=5000)
    assert "needs $2,500.00 (50%)" in result
    assert "wants $1,500.00 (30%)" in result
    assert "savings $1,000.00 (20%)" in result
    assert numbers(result)["amounts"] == {"needs": 2500.0, "wants": 1500.0, "savings": 1000.0}


def test_custom_percentages():
    result = calculate_budget_breakdown(
        monthly_income=4000, needs_pct=60, wants_pct=20, savings_pct=20
    )
    assert numbers(result)["amounts"] == {"needs": 2400.0, "wants": 800.0, "savings": 800.0}


def test_rounds_to_whole_cents():
    # 1234.567 * 0.5 = 617.2835 -> 617.28
    assert (
        numbers(calculate_budget_breakdown(monthly_income=1234.567))["amounts"]["needs"] == 617.28
    )


def test_percentages_with_decimals_that_sum_to_100():
    # 33.33 + 33.33 + 33.34 = 100 (within the tolerance), so this is allowed.
    result = calculate_budget_breakdown(
        monthly_income=3000, needs_pct=33.33, wants_pct=33.33, savings_pct=33.34
    )
    assert not result.startswith("Error")


# --- Bad input: the tool must RETURN an error message, never raise ------------------------------


# parametrize runs this one test once per value in the list.
@pytest.mark.parametrize("income", [0, -100, math.inf, math.nan])
def test_invalid_income(income):
    result = calculate_budget_breakdown(monthly_income=income)
    assert result.startswith("Error: monthly_income must be a positive amount")


def test_percentages_that_do_not_sum_to_100():
    result = calculate_budget_breakdown(
        monthly_income=5000, needs_pct=50, wants_pct=30, savings_pct=30
    )
    assert result.startswith("Error")
    assert "add up to 110" in result


def test_negative_percentage():
    result = calculate_budget_breakdown(
        monthly_income=5000, needs_pct=110, wants_pct=-10, savings_pct=0
    )
    assert result.startswith("Error: wants_pct must be 0 or more")


# --- What the MODEL sees ------------------------------------------------------------------------


def test_tool_spec_the_model_receives():
    # tool_spec is what Strands sends to the model: name, description and input schema,
    # built from the function name, docstring and type hints.
    spec = calculate_budget_breakdown.tool_spec
    schema = spec["inputSchema"]["json"]
    assert spec["name"] == "calculate_budget_breakdown"
    assert "50/30/20" in spec["description"]
    assert schema["required"] == ["monthly_income"]
    assert schema["properties"]["monthly_income"]["type"] == "number"
    assert "Must be greater than 0" in schema["properties"]["monthly_income"]["description"]
