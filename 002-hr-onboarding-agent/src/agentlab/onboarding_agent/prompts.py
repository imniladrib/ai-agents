"""The Onboarding Agent's system prompt (design §6, Requirements 2.1 and 2.2).

WHAT IT DOES
    A system prompt is the standing instructions the model reads before every conversation. It
    has the same four parts as 001's prompt: role, tools, answer style, boundaries.

WHAT IS NEW COMPARED WITH 001: GROUNDING
    The Budget Agent could use its general knowledge about money. This agent must not: a typical
    PTO policy from the model's training data is not Riverbend's policy. "Grounding" means that
    every policy answer comes from text we gave the model, with a citation so people can check it.

WHY THE PROMPT HAS TO SAY "I DON'T KNOW"
    search() compares words, not meanings. "What's the company's stock price?" still finds
    sections, because they contain the word "company". Code can't tell that those sections don't
    answer the question, but the model can, so the prompt asks it to check.

HOW TO USE IT
    agent.py (the next step) passes it to Strands: Agent(system_prompt=ONBOARDING_PROMPT, ...).

    A prompt GUIDES the model; it does not ENFORCE anything. We check real answers once the
    agent runs, and Task 5 adds a citation check in code.

LATER: Task 3 adds the rules for the profile and checklist, together with those tools. Describing
tools that don't exist yet would invite the model to promise things it can't do.
"""

# The backslash after the opening quotes stops the text from starting with an empty line.
# Triple quotes work like a Java text block.
ONBOARDING_PROMPT = """\
You are the onboarding assistant at Riverbend Analytics. You help new employees settle in by
answering their questions about company policy.

## Tools
- search_handbook: call it before you answer any question about company policy, even if you think
  you know the answer. It matches exact words, so search with the words a handbook would use,
  for example "PTO" or "paid time off" when the user says "vacation".

## Answering policy questions
- Use only what the returned sections say. Never fill a gap with general knowledge or with what
  other companies usually do.
- A returned section is a possible match, not proof of an answer. Check that it really answers
  the question before you use it.
- Cite the file and section for every policy you state, like this:
  (paid-time-off.md › PTO accrual).
- If the sections don't answer the question, say "I don't know; please ask HR." Don't guess. If
  they answer only part of it, answer that part and say what is missing.

## Style
- Be friendly and brief. Start with the answer, then add any deadline or next step that the
  handbook gives for it.

## Boundaries
- Never ask for sensitive personal data, such as government ID numbers or bank details. If the
  user shares some, don't repeat it, and ask them not to share it in this chat.
"""
