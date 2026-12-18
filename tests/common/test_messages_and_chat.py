"""Tests for common/messages.py and common/chat.py (Task 3.3). Offline: uses a fake agent."""

import io

from agentlab.common.chat import run_ask, run_chat
from agentlab.common.messages import format_messages

# A recorded agent loop, in the exact shape Strands stores in agent.messages.
LOOP = [
    {"role": "user", "content": [{"text": "I earn $5,000 a month. How should I split it?"}]},
    {
        "role": "assistant",
        "content": [
            {
                "toolUse": {
                    "toolUseId": "tooluse_1",
                    "name": "calculate_budget_breakdown",
                    "input": {"monthly_income": 5000},
                }
            }
        ],
    },
    {
        "role": "user",
        "content": [
            {
                "toolResult": {
                    "toolUseId": "tooluse_1",
                    "status": "success",
                    "content": [{"text": "Budget for $5,000.00 per month: needs $2,500.00"}],
                }
            }
        ],
    },
    {"role": "assistant", "content": [{"text": "Needs $2,500, wants $1,500, savings $1,000."}]},
]


def test_format_messages_shows_each_step_of_the_loop():
    text = format_messages(LOOP)
    assert "--- 1. user" in text
    assert "[tool request] calculate_budget_breakdown" in text
    assert '{"monthly_income": 5000}' in text
    assert "--- 3. user" in text  # the tool result comes back in a USER message
    assert "[tool result: success]" in text
    assert "--- 4. assistant" in text
    assert "savings $1,000" in text


def test_unknown_block_kinds_are_named_not_hidden():
    text = format_messages([{"role": "assistant", "content": [{"reasoningContent": {}}]}])
    assert "[reasoningContent]" in text


def test_long_tool_results_are_shortened():
    long_result = "\n".join(f"line {i}" for i in range(20))
    message = {
        "role": "user",
        "content": [{"toolResult": {"status": "success", "content": [{"text": long_result}]}}],
    }
    text = format_messages([message])
    assert "line 3" in text
    assert "line 4" not in text  # only the first 4 lines (0-3) are shown


class FakeAgent:
    """Behaves like a Strands Agent for run_ask: streams text events, then has messages."""

    name = "fake"

    def __init__(self):
        self.messages = []

    async def stream_async(self, question):
        # An "async generator": `yield` inside `async def`. It hands out events one by one.
        self.messages = LOOP
        yield {"init_event_loop": True}  # a non-text event: must be skipped
        yield {"data": "Needs $2,500, "}
        yield {"data": "wants $1,500."}


def test_run_ask_streams_text_only():
    out = io.StringIO()  # an in-memory "file", so we can read what was printed
    run_ask(FakeAgent(), "hi", out=out)
    assert out.getvalue() == "Needs $2,500, wants $1,500.\n"


def test_run_ask_can_show_messages():
    out = io.StringIO()
    run_ask(FakeAgent(), "hi", show_messages=True, out=out)
    assert "[tool request] calculate_budget_breakdown" in out.getvalue()


# --- run_chat (Task 5.2) -------------------------------------------------------------------------


class MemoryAgent:
    """A fake agent that 'remembers': it answers with how many questions it has seen so far."""

    name = "memory"

    def __init__(self, fail_on: str | None = None):
        self.messages = []
        self.fail_on = fail_on

    async def stream_async(self, question):
        if question == self.fail_on:
            raise ConnectionError("network down")
        self.messages.append({"role": "user", "content": [{"text": question}]})
        yield {"data": f"answer #{len(self.messages)}"}


def chat(agent, *lines):
    """Run a chat with scripted input lines; return everything it printed."""
    script = iter(lines)

    def read_line(prompt):
        # next() raises StopIteration when the script runs out; turn that into Ctrl+D (EOF).
        try:
            return next(script)
        except StopIteration:
            raise EOFError from None

    out = io.StringIO()
    run_chat(agent, read_line=read_line, out=out, describe_error=lambda exc: f"oops: {exc}")
    return out.getvalue()


def test_chat_remembers_turns_and_streams_answers():
    printed = chat(MemoryAgent(), "hello", "again", "/quit")
    assert "answer #1" in printed
    assert "answer #2" in printed  # the same agent object, so it remembered turn 1
    assert printed.rstrip().endswith("Bye.")


def test_reset_forgets_everything():
    agent = MemoryAgent()
    printed = chat(agent, "one", "two", "/reset", "three")
    assert "Conversation cleared" in printed
    assert "answer #1" in printed.split("Conversation cleared")[1]  # counting starts over


def test_history_shows_the_conversation():
    printed = chat(MemoryAgent(), "/history", "hello", "/history")
    assert "(no messages yet)" in printed
    assert "[text] hello" in printed


def test_an_error_in_one_turn_does_not_end_the_chat():
    printed = chat(MemoryAgent(fail_on="boom"), "boom", "fine")
    assert "Error: oops: network down" in printed
    assert "answer #1" in printed  # the next turn still works


def test_empty_lines_and_ctrl_d_are_handled():
    printed = chat(MemoryAgent(), "", "   ")  # then the script runs out -> EOF
    assert "answer" not in printed
    assert "Bye." in printed
