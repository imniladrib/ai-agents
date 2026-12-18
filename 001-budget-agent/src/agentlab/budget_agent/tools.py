"""The Budget Agent's tools (design §6, Requirement 3).

WHAT A "TOOL" IS
    A tool is an ordinary Python function that the AI model is allowed to ask for.
    The model NEVER runs code itself. Instead the loop goes like this:
        1. The model reads your question and decides it needs a calculation.
        2. It replies with a "tool request": the tool's NAME plus ARGUMENTS, for example
           calculate_budget_breakdown(monthly_income=5000).
        3. Strands (the agent framework) runs this Python function with those arguments.
        4. Strands sends the function's return value back to the model as a "tool result".
        5. The model writes its final answer using that result.
    You'll see exactly these steps with `lab budget ask --show-messages ...`.

HOW THE MODEL KNOWS WHAT A TOOL DOES
    The @tool decorator reads this function's:
        - name          -> the tool's name
        - docstring     -> the tool's description (the first paragraph) and each argument's
                           meaning (the "Args:" section)
        - type hints    -> the input schema (float -> "number", str -> "string", ...)
    and sends all of that to the model. So the docstring is not just documentation for humans:
    it is the instruction manual the MODEL reads. Write it clearly.

RULES FOR OUR TOOLS (design §6)
    - Pure functions: same input -> same output, no files, no network. Easy to test.
    - Never raise an exception for bad input. Return an error STRING instead, so the model can
      read it and recover (for example, ask the user for a valid income).
    - Return a short human summary, then the numbers as JSON the model can reuse exactly.
"""

from __future__ import annotations

import ast
import decimal
import json
import math
import operator
from decimal import Decimal
from typing import Literal

from strands import tool

# A tiny tolerance for "do the percentages add up to 100?". Floating-point maths is not exact
# (0.1 + 0.2 == 0.30000000000000004), so we never compare floats with == directly.
PERCENT_TOLERANCE = 0.01

# The three budget buckets and their share of income under the 50/30/20 rule.
Bucket = Literal["needs", "wants", "savings"]
BUCKET_SHARES: dict[str, float] = {"needs": 0.50, "wants": 0.30, "savings": 0.20}

# How big a share of its bucket one category may take before we flag it (Requirement 3.6:
# defined in ONE place, so changing a threshold is a one-line edit).
#   share <= 25% of the bucket -> "healthy"
#   share <= 50% of the bucket -> "watch"
#   share  > 50% of the bucket -> "high"
SPENDING_THRESHOLDS: dict[str, float] = {"healthy": 0.25, "watch": 0.50}


@tool
def calculate_budget_breakdown(
    monthly_income: float,
    needs_pct: float = 50,
    wants_pct: float = 30,
    savings_pct: float = 20,
) -> str:
    """Split a monthly income into needs, wants and savings (the 50/30/20 rule by default).

    Use this whenever the user asks how to divide or budget their income. Always use this tool
    for the arithmetic instead of calculating in your head.

    Args:
        monthly_income: Take-home income per month, in dollars. Must be greater than 0.
        needs_pct: Percent of income for needs (rent, groceries, bills). Default 50.
        wants_pct: Percent of income for wants (dining out, entertainment). Default 30.
        savings_pct: Percent of income for savings and debt payments. Default 20.
            The three percentages must add up to 100.
    """
    # --- 1. Check the inputs. Return an error message (not raise) so the model can recover. ---
    # math.isfinite() rejects special float values like infinity and NaN ("not a number").
    if not math.isfinite(monthly_income) or monthly_income <= 0:
        return (
            f"Error: monthly_income must be a positive amount in dollars, got {monthly_income}. "
            "Ask the user for their monthly take-home income."
        )

    percentages = {"needs": needs_pct, "wants": wants_pct, "savings": savings_pct}
    for name, pct in percentages.items():
        if not math.isfinite(pct) or pct < 0:
            return f"Error: {name}_pct must be 0 or more, got {pct}."

    total = needs_pct + wants_pct + savings_pct
    if abs(total - 100) > PERCENT_TOLERANCE:
        return (
            f"Error: needs_pct + wants_pct + savings_pct must add up to 100, but they add up "
            f"to {total:g} ({needs_pct:g} + {wants_pct:g} + {savings_pct:g})."
        )

    # --- 2. Do the maths. round(x, 2) keeps whole cents. ---
    # This is a "dict comprehension": it builds {"needs": 2500.0, "wants": ..., ...} in one line.
    amounts = {name: round(monthly_income * pct / 100, 2) for name, pct in percentages.items()}

    # --- 3. Build the reply: a short summary for people, then exact numbers for the model. ---
    # f-string formatting: {x:,.2f} -> thousands separator and 2 decimals, e.g. 2,500.00
    #                      {x:g}    -> drop needless zeros, e.g. 50.0 -> 50
    summary = (
        f"Budget for ${monthly_income:,.2f} per month: "
        f"needs ${amounts['needs']:,.2f} ({needs_pct:g}%), "
        f"wants ${amounts['wants']:,.2f} ({wants_pct:g}%), "
        f"savings ${amounts['savings']:,.2f} ({savings_pct:g}%)."
    )
    data = {
        "monthly_income": monthly_income,
        "percentages": percentages,
        "amounts": amounts,
    }
    return f"{summary}\n{json.dumps(data)}"


@tool
def analyze_spending_pattern(
    monthly_income: float,
    category: str,
    amount: float,
    bucket: Bucket = "wants",
) -> str:
    """Check whether the monthly spending in ONE category is healthy, worth watching, or too high.

    Use this when the user asks if they spend too much on something (for example dining out,
    shopping or rent). It compares the amount with the category's 50/30/20 budget bucket.

    Args:
        monthly_income: Take-home income per month, in dollars. Must be greater than 0.
        category: What the money is spent on, for example "dining out".
        amount: How much is spent on this category per month, in dollars. 0 or more.
        bucket: Which 50/30/20 bucket the category belongs to: "needs" (rent, groceries,
            bills), "wants" (dining out, entertainment, shopping) or "savings". Default "wants".
    """
    # --- 1. Check the inputs (return an error message, never raise). ---
    if not math.isfinite(monthly_income) or monthly_income <= 0:
        return (
            f"Error: monthly_income must be a positive amount in dollars, got {monthly_income}. "
            "Ask the user for their monthly take-home income."
        )
    if not math.isfinite(amount) or amount < 0:
        return f"Error: amount must be 0 or more dollars, got {amount}."
    if not category.strip():
        return "Error: category is empty. Ask the user what the money is spent on."
    if bucket not in BUCKET_SHARES:
        return f"Error: bucket must be one of {', '.join(BUCKET_SHARES)}, got {bucket!r}."

    # --- 2. Work out the shares. ---
    bucket_budget = monthly_income * BUCKET_SHARES[bucket]  # e.g. wants: $5,000 * 30% = $1,500
    share_of_income = amount / monthly_income  # e.g. $800 / $5,000 = 16%
    # Rounded to 9 decimals so float noise can't flip a boundary: with some incomes, "exactly
    # 25%" would otherwise compute as 0.25000000000000006 and wrongly become "watch".
    share_of_bucket = round(amount / bucket_budget, 9)  # e.g. $800 / $1,500 = 53%

    # --- 3. Pick the status from the thresholds. Boundaries count as the better status:
    #        exactly 25% is "healthy", exactly 50% is "watch". ---
    if share_of_bucket <= SPENDING_THRESHOLDS["healthy"]:
        status = "healthy"
    elif share_of_bucket <= SPENDING_THRESHOLDS["watch"]:
        status = "watch"
    else:
        status = "high"

    # The most this category could take and still be "healthy". Useful advice for the user.
    healthy_limit = round(bucket_budget * SPENDING_THRESHOLDS["healthy"], 2)
    cut_needed = round(max(amount - healthy_limit, 0), 2)

    # --- 4. Rule-based suggestions (2-3 of them; Requirement 3.5). ---
    if status == "healthy":
        suggestions = [
            f"{category} is within a healthy share of your {bucket} budget. Keep it there.",
            f"Review it once a month so it stays at or below ${healthy_limit:,.2f}.",
        ]
    elif status == "watch":
        suggestions = [
            f"{category} takes a large share of your {bucket} budget. Set a monthly cap.",
            f"Trimming ${cut_needed:,.2f} would bring it back to a healthy ${healthy_limit:,.2f}.",
            "Track it weekly so it doesn't creep up.",
        ]
    else:
        suggestions = [
            f"{category} is more than half of your {bucket} budget. Cut back first here.",
            f"Aim for ${healthy_limit:,.2f} or less: that's ${cut_needed:,.2f} less per month.",
            "Move the money you save into your savings bucket automatically on payday.",
        ]

    # --- 5. Reply: summary for people, then exact numbers for the model. ---
    summary = (
        f"{category}: ${amount:,.2f} per month is {share_of_income:.1%} of income and "
        f"{share_of_bucket:.1%} of the ${bucket_budget:,.2f} {bucket} budget. Status: {status}."
    )
    data = {
        "category": category,
        "amount": amount,
        "bucket": bucket,
        "bucket_budget": round(bucket_budget, 2),
        "share_of_income_pct": round(share_of_income * 100, 1),
        "share_of_bucket_pct": round(share_of_bucket * 100, 1),
        "status": status,
        "healthy_limit": healthy_limit,
        "suggestions": suggestions,
    }
    return f"{summary}\n{json.dumps(data)}"


# ================================================================================================
# calculator: safe arithmetic (design §6, Requirement 5.6)
# ================================================================================================
#
# NEVER use eval() or exec() on text from a model or a user: eval("__import__('os').getcwd()")
# would run real code on your machine. Instead:
#   1. ast.parse() turns the text into a syntax tree WITHOUT running anything.
#        "2 + 3 * 4"  ->  BinOp(left=2, op=Add, right=BinOp(left=3, op=Mult, right=4))
#   2. _evaluate() walks that tree and only understands numbers and arithmetic operators.
#      Anything else (names, calls, attributes, strings, lists, ...) is rejected.
#
# Numbers are Decimal, not float, so money maths is exact (like Java's BigDecimal):
#   float:   0.1 + 0.2 = 0.30000000000000004
#   Decimal: 0.1 + 0.2 = 0.3

MAX_EXPRESSION_LENGTH = 200  # stops someone pasting a huge expression
MAX_EXPONENT = 100  # stops 9 ** 9 ** 9, which would run for a very long time
MAX_RESULT = Decimal("1e50")  # no budget needs bigger numbers; keeps answers short and exact
DECIMAL_PLACES = Decimal("1e-10")  # show non-whole results to 10 decimal places

# Decimal's default precision is 28 significant digits, and it ROUNDS silently beyond that:
# 2 ** 100 would come out as ...205000 instead of ...205376. 60 digits is more than enough for
# every number up to MAX_RESULT, so whole-number results are always exact.
_CONTEXT = decimal.Context(prec=60)

# Map each allowed AST operator to the Python function that performs it.
# `operator.add(a, b)` is the same as `a + b`, as a function we can look up.
_BINARY_OPERATORS = {
    ast.Add: operator.add,  # +
    ast.Sub: operator.sub,  # -
    ast.Mult: operator.mul,  # *
    ast.Div: operator.truediv,  # /
    ast.FloorDiv: operator.floordiv,  # //
    ast.Mod: operator.mod,  # %
    ast.Pow: operator.pow,  # **
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}  # +x, -x


class _CalculatorError(Exception):
    """Raised inside the calculator; turned into an "Error: ..." string for the model."""


@tool
def calculator(expression: str) -> str:
    """Calculate an arithmetic expression exactly, for example "1500 * 0.2" or "(2500 - 1800) / 3".

    Use this for ANY arithmetic the other tools don't already do: totals, differences, savings
    over several months, percentages. Never do arithmetic in your head.

    Args:
        expression: Numbers with + - * / // % ** and parentheses only. No variables, no
            functions, no units or $ signs. Maximum 200 characters.
    """
    if len(expression) > MAX_EXPRESSION_LENGTH:
        return f"Error: expression is longer than {MAX_EXPRESSION_LENGTH} characters."
    try:
        # mode="eval" parses ONE expression (not statements like `import os`). Despite its name,
        # this does NOT evaluate anything: it only builds the tree.
        tree = ast.parse(expression.strip(), mode="eval")
        # localcontext() applies our 60-digit precision only inside this `with` block.
        with decimal.localcontext(_CONTEXT):
            result = _evaluate(tree.body)
    except SyntaxError:
        return f"Error: {expression!r} is not a valid arithmetic expression."
    except ZeroDivisionError:  # also catches decimal's DivisionByZero (a subclass)
        return "Error: division by zero."
    except decimal.Overflow:
        return "Error: the result is too large."
    except decimal.InvalidOperation:  # for example 0 / 0, or a negative number ** 0.5
        return f"Error: {expression!r} has no valid result."
    except _CalculatorError as exc:
        return f"Error: {exc}"
    return f"{expression.strip()} = {_format_decimal(result)}"


def _evaluate(node: ast.expr) -> Decimal:
    """Compute one node of the syntax tree. Calls itself for the parts (recursion)."""
    match node:
        # A plain number. bool is excluded because True/False are technically ints in Python.
        case ast.Constant(value=int() | float() as value) if not isinstance(value, bool):
            # Decimal(str(0.1)) is exactly 0.1; Decimal(0.1) would copy float's tiny error.
            # The size check applies to plain numbers too, not only to results: Python reads
            # "1e309" as float infinity, and an 81-digit number is far over the cap. Both would
            # otherwise skip the check when the expression is just that one number.
            return _check_size(Decimal(str(value)))

        # left <op> right, for example 2 + 3. Both sides are computed first, recursively.
        case ast.BinOp(left=left, op=op, right=right) if type(op) in _BINARY_OPERATORS:
            a, b = _evaluate(left), _evaluate(right)
            if isinstance(op, ast.Pow) and abs(b) > MAX_EXPONENT:
                raise _CalculatorError(f"exponents larger than {MAX_EXPONENT} are not allowed.")
            return _check_size(_BINARY_OPERATORS[type(op)](a, b))

        # -x or +x
        case ast.UnaryOp(op=op, operand=operand) if type(op) in _UNARY_OPERATORS:
            return _check_size(_UNARY_OPERATORS[type(op)](_evaluate(operand)))

        # Anything else: a name (x), a call (f()), an attribute (a.b), a string, a list...
        case _:
            raise _CalculatorError(
                f"only numbers, + - * / // % ** and parentheses are allowed, "
                f"not {type(node).__name__}."
            )


def _check_size(value: Decimal) -> Decimal:
    """Stop as soon as any step of the calculation gets unreasonably large."""
    if abs(value) > MAX_RESULT:
        raise _CalculatorError("the result is too large (over 1e50).")
    return value


def _format_decimal(value: Decimal) -> str:
    """Show a result plainly: 2500 -> "2500", 0.30 -> "0.3", 10/3 -> "≈ 3.3333333333".

    Never scientific notation like "2.5E+3". If rounding to 10 decimal places changed the value,
    the answer starts with "≈", so an approximate result never looks exact.
    """
    if value == value.to_integral_value():
        return f"{value.to_integral_value():f}"
    rounded = value.quantize(DECIMAL_PLACES)  # round to 10 decimal places
    text = f"{rounded.normalize():f}"  # normalize() drops trailing zeros: 0.30 -> 0.3
    return text if rounded == value else f"≈ {text}"
