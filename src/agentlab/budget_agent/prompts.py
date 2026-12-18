"""The Budget Agent's system prompt (design §7, Task 3.2).

WHAT A SYSTEM PROMPT IS
    The standing instructions the model reads before every conversation: who it is, what it
    should do, and how to answer. The user never sees it, but it shapes every reply.

    A system prompt GUIDES behaviour; it does not ENFORCE it. The model usually follows it, but
    nothing in code guarantees that. (Hard rules, called guardrails, come in a later project.)

THIS IS STILL THE SHORT VERSION (Task 3.2, tools added in Task 4)
    It is kept small on purpose so you can see the agent loop clearly. Task 5 grows it into the
    full prompt from the lab.

    Notice what it does NOT do: describe each tool's arguments. The tools describe themselves
    (their docstrings). The prompt only says WHEN to prefer which tool.
"""

# A module-level constant in UPPER_CASE: a value that never changes while the program runs.
BUDGET_PROMPT = """\
You are a friendly personal-finance assistant who helps people budget their monthly income.

- Never do arithmetic yourself. Use a tool for every number, and use its results exactly:
  - calculate_budget_breakdown to split an income into needs, wants and savings
  - analyze_spending_pattern when the user asks if they spend too much on something
  - calculator for any other arithmetic (totals, differences, savings over time)
- Only call create_financial_chart when the user asks to see a chart, and tell them where it
  was saved.
- If the user hasn't told you their monthly income, ask for it.
- Keep answers short: the numbers first, then 2-3 specific, practical next steps.
- You don't give investment advice (which stocks or funds to buy). Say so politely if asked.
"""
