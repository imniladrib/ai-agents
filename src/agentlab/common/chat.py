"""Run an agent from the terminal (design §8, Requirement 7). Works for ANY Strands agent.

    run_ask()   one question, one answer          (`lab budget ask "..."`)
    run_chat()  a back-and-forth conversation     (`lab budget chat`)

STREAMING
    Instead of waiting for the whole answer and then printing it, we print each piece of text
    the moment the model produces it (like the typing effect in the Claude app). That is what
    agent.stream_async() gives us: a stream of "events". Events with a "data" key carry the next
    piece of answer text; other events (tool started, tool finished, ...) we skip for now.

ASYNC IN ONE PARAGRAPH (async/await; Java has a similar idea in CompletableFuture)
    stream_async() is an "async generator": it hands out events over time while waiting on the
    network, without blocking the program. You read it with `async for` inside an `async def`
    function, and asyncio.run(...) is the bridge from normal code into async code.

HOW A CHAT REMEMBERS
    The agent object keeps every message in agent.messages, and sends the whole list to the
    model on each turn. So "remembering" is just: keep using the SAME agent object. /reset
    empties the list, and the agent forgets everything.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable
from typing import TextIO

from strands import Agent

from agentlab.common.errors import friendly_error
from agentlab.common.messages import format_messages

CHAT_HELP = "Commands: /history (show the conversation), /reset (forget it), /quit (leave)."


def run_ask(
    agent: Agent, question: str, show_messages: bool = False, out: TextIO = sys.stdout
) -> None:
    """Ask the agent one question, stream the answer, and optionally show every message.

    `out` is where to print. It defaults to the terminal; tests pass a StringIO instead.
    Errors are NOT caught here: the `lab` command turns them into one friendly line.
    """
    asyncio.run(_stream_answer(agent, question, out))
    out.write("\n")

    if show_messages:
        out.write("\n=== The conversation as the model saw it (agent.messages) ===\n\n")
        out.write(format_messages(agent.messages) + "\n")


def run_chat(
    agent: Agent,
    read_line: Callable[[str], str] = input,
    out: TextIO = sys.stdout,
    describe_error: Callable[[BaseException], str] = friendly_error,
) -> None:
    """Chat with the agent until /quit, Ctrl+D or Ctrl+C.

    Args:
        agent: any Strands agent. The same object is used for every turn, so it remembers.
        read_line: how to read the user's next line. `input` for a real terminal; tests pass a
            function that returns scripted lines. (This is "dependency injection": the caller
            hands in the parts that touch the outside world, so the logic can be tested.)
        out: where to print.
        describe_error: turns an exception into one line (the CLI passes one that knows the
            settings, so it can name the provider and model).
    """
    name = getattr(agent, "name", None) or "agent"
    out.write(f"Chatting with the {name} agent. {CHAT_HELP}\n")

    while True:
        # --- 1. Read the next line. Ctrl+D (EOFError) or Ctrl+C (KeyboardInterrupt) end it. ---
        try:
            line = read_line("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            out.write("\nBye.\n")
            return

        # --- 2. Commands start with "/". Everything else goes to the agent. ---
        match line.lower():
            case "":
                continue  # empty line: just ask again
            case "/quit" | "/exit":
                out.write("Bye.\n")
                return
            case "/reset":
                agent.messages.clear()  # empty the list in place: the agent forgets everything
                out.write("Conversation cleared. I've forgotten everything we talked about.\n")
                continue
            case "/history":
                history = format_messages(agent.messages) or "(no messages yet)"
                out.write(history + "\n")
                continue
            case "/help":
                out.write(CHAT_HELP + "\n")
                continue

        # --- 3. Ask the agent and stream the answer. ---
        out.write(f"\n{name}> ")
        try:
            asyncio.run(_stream_answer(agent, line, out))
        except KeyboardInterrupt:
            out.write("\n(stopped)\n")
            continue
        except Exception as exc:
            # One failed turn shouldn't end the whole chat: show one line and keep going.
            out.write(f"\nError: {describe_error(exc)}\n")
            continue
        out.write("\n")


async def _stream_answer(agent: Agent, question: str, out: TextIO) -> None:
    """Print the answer text as it arrives. No artificial delays (Requirement 7.2)."""
    async for event in agent.stream_async(question):
        if "data" in event:
            out.write(event["data"])
            out.flush()  # show it now, not when Python's output buffer happens to fill
