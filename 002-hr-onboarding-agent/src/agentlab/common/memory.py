"""Short-term memory: what to do when a chat gets too long (design §7, Requirement 6, Task 5.4).

THE PROBLEM
    A model has no memory between requests. To "remember" a chat, the agent sends the WHOLE
    conversation so far (agent.messages) with every new question. That list keeps growing, and
    every model has a limit on how much text it can read at once: its "context window". Long
    chats also cost more, because you pay for every token sent, every turn.

THE FIX: A CONTEXT MANAGER (Strands' strategy API)
    Strands checks the conversation before each model call and runs a list of STRATEGIES. Each
    strategy says WHAT to do with old messages (summarize them, or drop them) and WHEN
    (conditions such as "the context window is 70% full"). Ours, chosen in .env with
    AGENTLAB_CONVERSATION_MANAGER:

    summarizing (default): when the context is 70% full, ask the model to SUMMARIZE everything
        except the newest 3 messages into a short summary. Remembers the gist of everything.
        Cost: one extra model call each time it summarizes.

    sliding: keep only the newest N messages (AGENTLAB_WINDOW_SIZE) and drop older ones.
        Free and predictable, but anything older is forgotten completely.

    Both also get "overflow_protection", a ready-made Strands preset and safety net: if the
    context window is ever completely full anyway, drop the oldest messages instead of failing.

WHY NOT `conversation_manager` (WHAT THE DESIGN SAYS)
    The design was written for Strands 1.69 and uses SummarizingConversationManager /
    SlidingWindowConversationManager with Agent(conversation_manager=...). Strands 1.70
    deprecated that parameter (it will be removed in 2.0) in favour of Agent(context_manager=...)
    with strategies. New code shouldn't start on a deprecated API, so we use the new one.
    Details in NOTES.md, Task 5.
"""

from __future__ import annotations

from typing import assert_never

from strands.context_manager import ContextManager, ContextStrategy, Offload

from agentlab.common.config import Settings

# When the context window is this full, the summarizing strategy kicks in. A string with "%"
# is how Strands expresses a share of the model's context window.
SUMMARIZE_AT = "70%"


def make_context_manager(settings: Settings, preserve_recent: int = 3) -> ContextManager:
    """Build the context manager chosen in settings. Give each agent its OWN (it keeps state).

    Args:
        settings: the checked settings; `conversation_manager` picks summarizing or sliding.
        preserve_recent: summarizing only. How many of the newest messages are never summarized.
    """
    return ContextManager(strategies=context_strategies(settings, preserve_recent))


def context_strategies(settings: Settings, preserve_recent: int = 3) -> list[ContextStrategy | str]:
    """The ordered list of strategies for the chosen kind of memory (separate, so it's testable).

    A strategy is built in two steps that read like a sentence:
        Offload.summarize("*")                          WHAT: summarize all ("*") messages...
            .when(context_utilization="70%",            WHEN: ...once the context is 70% full,
                  preserve_recent=3)                    ...except the newest 3.
    """
    # Same pattern as providers.py: match over a fixed set of values from config.py.
    match settings.conversation_manager:
        case "summarizing":
            main = Offload.summarize("*").when(
                context_utilization=SUMMARIZE_AT, preserve_recent=preserve_recent
            )
        case "sliding":
            # No context_utilization condition: it applies on every turn, like a sliding window.
            main = Offload.drop("*").when(preserve_recent=settings.window_size)
        case _:
            # Every allowed value is handled above; see providers.py for why this line exists.
            assert_never(settings.conversation_manager)

    # A plain string in the list is a preset name: Strands expands it into ready-made strategies.
    return [main, "overflow_protection"]
