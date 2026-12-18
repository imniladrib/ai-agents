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

import json
import math

from strands import tool

# A tiny tolerance for "do the percentages add up to 100?". Floating-point maths is not exact
# (0.1 + 0.2 == 0.30000000000000004), so we never compare floats with == directly.
PERCENT_TOLERANCE = 0.01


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
