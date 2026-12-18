"""Tests for budget_agent/tools.py (Task 3.1, Requirement 3.1–3.4 and 3.7).

The @tool decorator still lets us call the function like normal Python, so these tests need no
model, no network and no money. Each tool gets: a typical case, custom inputs, and bad inputs.
"""

import json
import math

import pytest

from agentlab.budget_agent.tools import (
    analyze_spending_pattern,
    calculate_budget_breakdown,
    calculator,
)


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


# ================================================================================================
# analyze_spending_pattern (Task 4.1, Requirement 3.5-3.7)
# ================================================================================================


def test_lab_example_dining_800_on_5000_is_high():
    # The spec's example: $800 is 16% of income and 53% of the $1,500 wants bucket -> high.
    data = numbers(analyze_spending_pattern(monthly_income=5000, category="dining", amount=800))
    assert data["share_of_income_pct"] == 16.0
    assert data["share_of_bucket_pct"] == 53.3
    assert data["bucket_budget"] == 1500.0
    assert data["status"] == "high"
    assert data["healthy_limit"] == 375.0  # "healthy is $375 or less"
    assert 2 <= len(data["suggestions"]) <= 3


# Boundaries: exactly 25% of the bucket is still "healthy", exactly 50% is still "watch".
@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (0, "healthy"),
        (375, "healthy"),  # exactly 25% of $1,500
        (375.01, "watch"),  # one cent over
        (750, "watch"),  # exactly 50%
        (750.01, "high"),  # one cent over
    ],
)
def test_status_boundaries(amount, expected):
    result = analyze_spending_pattern(monthly_income=5000, category="dining", amount=amount)
    assert numbers(result)["status"] == expected


def test_boundary_holds_for_awkward_income():
    # $3,333 * 30% * 25% = $249.975. Float noise must not push "exactly 25%" into "watch".
    exact_quarter = 3333 * 0.30 * 0.25
    result = analyze_spending_pattern(monthly_income=3333, category="fun", amount=exact_quarter)
    assert numbers(result)["status"] == "healthy"


def test_other_buckets_use_their_own_share():
    # needs bucket = 50% of $4,000 = $2,000; $1,200 rent is 60% of it -> high.
    result = analyze_spending_pattern(
        monthly_income=4000, category="rent", amount=1200, bucket="needs"
    )
    assert numbers(result)["bucket_budget"] == 2000.0
    assert numbers(result)["status"] == "high"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"monthly_income": 0}, "monthly_income must be a positive amount"),
        ({"amount": -5}, "amount must be 0 or more"),
        ({"category": "  "}, "category is empty"),
        ({"bucket": "fun"}, "bucket must be one of needs, wants, savings"),
    ],
)
def test_spending_bad_input_returns_error(kwargs, message):
    args = {"monthly_income": 5000, "category": "dining", "amount": 100, **kwargs}
    result = analyze_spending_pattern(**args)
    assert result.startswith("Error")
    assert message in result


def test_bucket_is_an_enum_for_the_model():
    # Literal["needs", "wants", "savings"] becomes a JSON-schema enum: the model is told the
    # only allowed values, instead of guessing from the description.
    schema = analyze_spending_pattern.tool_spec["inputSchema"]["json"]
    assert schema["properties"]["bucket"]["enum"] == ["needs", "wants", "savings"]


# ================================================================================================
# calculator (Task 4.3, Requirement 5.6)
# ================================================================================================


@pytest.mark.parametrize(
    ("expression", "answer"),
    [
        ("2 + 3 * 4", "14"),  # precedence: * before +
        ("(2 + 3) * 4", "20"),  # parentheses first
        ("2 ** 3 ** 2", "512"),  # ** groups right to left: 2 ** 9
        ("-2 ** 2", "-4"),  # Python rule: ** before the minus sign
        ("7 // 2", "3"),
        ("7 % 2", "1"),
        ("0.1 + 0.2", "0.3"),  # exact with Decimal (float would give 0.30000000000000004)
        ("1500 * 0.2", "300"),
        ("2500.50 - 1800.25", "700.25"),
        ("10 / 4", "2.5"),
        ("10 / 3", "≈ 3.3333333333"),  # rounded, and marked as approximate
        ("2 ** 100", str(2**100)),  # exact, not rounded to 28 digits (bug found in Task 4.3)
        ("1e50", "1" + "0" * 50),  # exactly at the cap is still allowed
    ],
)
def test_calculator_arithmetic(expression, answer):
    assert calculator(expression=expression) == f"{expression} = {answer}"


@pytest.mark.parametrize(
    ("expression", "message"),
    [
        ("1 / 0", "division by zero"),
        ("5 // 0", "division by zero"),
        ("0 / 0", "has no valid result"),
        ("9 ** 9 ** 9", "exponents larger than 100"),  # would otherwise run for ages
        ("2 ** 101", "exponents larger than 100"),
        ("(10 ** 50) * 100", "too large"),  # bug found in Task 4.3: printed 10,000 digits
        # Plain numbers must be checked too (bug found in review): "1e309" is float infinity,
        # and printed "1e309 = Infinity"; an 81-digit number slipped past the 1e50 cap.
        ("1e309", "too large"),
        ("9" * 81, "too large"),
        ("1e309 + 1", "too large"),
        ("2 +", "not a valid arithmetic expression"),
        ("1" * 201, "longer than 200 characters"),
    ],
)
def test_calculator_refuses_bad_maths(expression, message):
    result = calculator(expression=expression)
    assert result.startswith("Error")
    assert message in result


# SECURITY: none of these may run. Each is code, not arithmetic.
@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').getcwd()",  # the spec's example: a function call
        "__import__('os').system('echo hacked')",
        "open('/etc/passwd').read()",
        "x + 1",  # a variable name
        "(1).__class__",  # an attribute
        "'5' * 3",  # a string
        "[1, 2] * 2",  # a list
        "True + 1",  # bool is technically a number in Python; we don't allow it
        "lambda: 1",
    ],
)
def test_calculator_never_runs_code(expression):
    result = calculator(expression=expression)
    assert result.startswith("Error")
