"""Run an agent from the terminal (design §8, Requirement 7). Works for ANY Strands agent.

Today: run_ask(), one question and one answer. Task 5 adds run_chat(), a back-and-forth chat.

STREAMING
    Instead of waiting for the whole answer and then printing it, we print each piece of text
    the moment the model produces it (like the typing effect in the Claude app). That is what
    agent.stream_async() gives us: a stream of "events". Events with a "data" key carry the next
    piece of answer text; other events (tool started, tool finished, ...) we skip for now.

ASYNC IN ONE PARAGRAPH (async/await; Java has a similar idea in CompletableFuture)
    stream_async() is an "async generator": it hands out events over time while waiting on the
    network, without blocking the program. You read it with `async for` inside an `async def`
    function, and asyncio.run(...) is the bridge from normal code into async code.
"""

from __future__ import annotations

import asyncio
import sys
from typing import TextIO

from strands import Agent

from agentlab.common.messages import format_messages


def run_ask(
    agent: Agent, question: str, show_messages: bool = False, out: TextIO = sys.stdout
) -> None:
    """Ask the agent one question, stream the answer, and optionally show every message.

    `out` is where to print. It defaults to the terminal; tests pass a StringIO instead.
    """
    asyncio.run(_stream_answer(agent, question, out))
    out.write("\n")

    if show_messages:
        out.write("\n=== The conversation as the model saw it (agent.messages) ===\n\n")
        out.write(format_messages(agent.messages) + "\n")


async def _stream_answer(agent: Agent, question: str, out: TextIO) -> None:
    """Print the answer text as it arrives. No artificial delays (Requirement 7.2)."""
    async for event in agent.stream_async(question):
        if "data" in event:
            out.write(event["data"])
            out.flush()  # show it now, not when Python's output buffer happens to fill
