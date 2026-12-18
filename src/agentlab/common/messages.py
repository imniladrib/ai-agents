"""Print an agent's conversation the way the MODEL sees it (design §8, Requirement 7.3).

WHY THIS MATTERS
    `agent.messages` is the agent's whole memory of the conversation: a list of messages, each
    with a role ("user" or "assistant") and a list of content blocks. Printing it is the best
    way to SEE the agent loop:

        1. user       text        -> your question
        2. assistant  toolUse     -> the model asks for a tool, with arguments
        3. user       toolResult  -> Strands sends the tool's output back
        4. assistant  text        -> the final answer

    Surprise worth noticing: the tool result comes back in a "user" message. The model only knows
    two speakers, and from its point of view everything that isn't itself comes from the user's
    side of the conversation.

THE SHAPE OF ONE MESSAGE (plain Python dicts and lists)
    {"role": "assistant",
     "content": [
         {"text": "Let me calculate that."},
         {"toolUse": {"toolUseId": "tooluse_abc", "name": "calculate_budget_breakdown",
                      "input": {"monthly_income": 5000}}},
     ]}
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

# Show at most this many lines of a tool result, so long outputs don't flood the screen.
MAX_RESULT_LINES = 4


def format_messages(messages: Iterable[dict[str, Any]]) -> str:
    """Return the whole conversation as readable text, one numbered section per message."""
    sections = []
    # enumerate(..., start=1) gives (1, first), (2, second), ... so we can number the messages.
    for number, message in enumerate(messages, start=1):
        role = message.get("role", "?")
        lines = [f"--- {number}. {role} " + "-" * 40]
        for block in message.get("content", []):
            lines.extend(_format_block(block))
        sections.append("\n".join(lines))
    return "\n\n".join(sections)


def _format_block(block: dict[str, Any]) -> list[str]:
    """Format one content block. Each kind of block has a different key."""
    # Modern Python: `match` with MAPPING PATTERNS. `case {"text": text}` means "if this dict
    # has a key 'text', put its value in the variable `text`". It checks the shape of the data
    # and unpacks it in one step, much neater than a chain of `if "text" in block:` lookups.
    match block:
        case {"text": text}:
            return [f"[text] {text.strip()}"]

        case {"toolUse": {"name": name, "input": tool_input}}:
            # The model's request to run a tool: which one, with which arguments.
            return [f"[tool request] {name}({json.dumps(tool_input)})"]

        case {"toolResult": result}:
            # The tool's output, sent back to the model. status is "success" or "error".
            status = result.get("status", "?")
            text = "\n".join(_result_text(part) for part in result.get("content", []))
            shown = text.strip().splitlines()[:MAX_RESULT_LINES]
            return [f"[tool result: {status}]", *(f"    {line}" for line in shown)]

        case _:
            # Anything else (for example the model's private reasoning, or images): show its
            # kind, so nothing is silently hidden.
            kinds = ", ".join(block)
            return [f"[{kinds}]"]


def _result_text(part: dict[str, Any]) -> str:
    """A tool result holds a list of parts; each is text or JSON."""
    if "text" in part:
        return part["text"]
    if "json" in part:
        return json.dumps(part["json"])
    return str(part)
