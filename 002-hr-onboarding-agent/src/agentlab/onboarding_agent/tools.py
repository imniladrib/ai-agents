"""The Onboarding Agent's tools (design §5, Requirement 1).

WHAT A "TOOL" IS (the same idea as in 001)
    A tool is a Python function that the model may ask for. The model never runs code: it sends a
    request with the tool's name and arguments, Strands runs the function, and the return value
    goes back to the model as the "tool result".

HOW THE MODEL LEARNS ABOUT A TOOL
    @tool reads the function's name, docstring and type hints, and sends them to the model. So
    the docstring of a @tool function is a small prompt: it tells the model WHEN to call the tool
    and what each argument means. The plain search() function in search.py has no @tool, so the
    model never sees it.

TODAY: only search_handbook. The profile and checklist tools are added in Task 3.
"""

from __future__ import annotations

from functools import cache

from strands import tool

from agentlab.onboarding_agent.search import Section, load_handbook, search

# The model picks top_k itself, so we keep it within sensible limits.
MIN_RESULTS = 1
MAX_RESULTS = 5


# @cache remembers the return value: the handbook is read from disk on the first call only, and
# every later call gets the same list back. Like a lazily created Spring singleton bean.
@cache
def _handbook() -> list[Section]:
    return load_handbook()


@tool
def search_handbook(query: str, top_k: int = 3) -> str:
    """Search the Riverbend Analytics employee handbook for company policy.

    Use this for every question about company policy, for example time off, benefits, IT setup,
    security training, expenses, remote work, or conduct. Answer only from the sections it
    returns, and cite the file and section you used.

    Args:
        query: A few keywords from the user's question, for example "PTO accrual".
        top_k: How many sections to return, from 1 to 5.
    """
    # min/max keep top_k in range: 0 becomes 1, and 50 becomes 5. A friendly fix instead of an
    # error, because the model, not a person, chose the number.
    top_k = max(MIN_RESULTS, min(top_k, MAX_RESULTS))
    sections = search(query, _handbook(), top_k)

    if not sections:
        # Tell the model plainly that nothing matched, so it says "I don't know" (Requirement 1.4).
        return (
            f"No handbook section matches {query!r}. The handbook does not cover this: say you "
            "don't know, and suggest asking HR."
        )

    # One block per section: a citation line, then the text. Text is the easiest thing for a
    # model to read, and the [file › heading] line is exactly what it should cite.
    blocks = [f"[{s.file} › {s.heading}]\n{s.text}" for s in sections]
    return f"Found {len(sections)} handbook section(s) for {query!r}:\n\n" + "\n\n".join(blocks)
