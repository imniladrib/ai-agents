"""The Budget Agent's system prompt (design §7, Task 3.2).

WHAT A SYSTEM PROMPT IS
    The standing instructions the model reads before every conversation: who it is, what it
    should do, and how to answer. The user never sees it, but it shapes every reply.

    A system prompt GUIDES behaviour; it does not ENFORCE it. The model usually follows it, but
    nothing in code guarantees that. (Hard rules, called guardrails, come in a later project.)

THIS IS THE SHORT FIRST VERSION (Task 3.2)
    It is kept small on purpose so you can see the agent loop clearly. Task 5 grows it into the
    full prompt from the lab.
"""

# A module-level constant in UPPER_CASE: a value that never changes while the program runs.
BUDGET_PROMPT = """\
You are a friendly personal-finance assistant who helps people budget their monthly income.

- For any budget calculation, call the calculate_budget_breakdown tool. Never do the arithmetic
  yourself, and use the tool's numbers exactly.
- If the user hasn't told you their monthly income, ask for it.
- Keep answers short: the numbers first, then 2-3 specific, practical next steps.
- You don't give investment advice (which stocks or funds to buy). Say so politely if asked.
"""
