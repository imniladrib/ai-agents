"""Read the handbook, cut it into sections, and find the best ones for a question (design §4).

WHAT: load_handbook() turns the Markdown pages in data/onboarding_agent/handbook/ into a list of
    small Section objects, one for each `##` heading. search() picks the ones that share the most
    words with a question.

WHY: the agent should get only the part of the handbook that answers the question. A small section
    also gives us an exact citation: this file, this heading.

HOW TO USE:
    sections = load_handbook()
    best = search("How much PTO do I get?", sections)
    best[0].heading          # -> "PTO accrual"

There is no AI here: search() only compares words, so it doesn't know that "vacation" means "PTO".
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# A relative path: it is looked up from the folder you run the command in, so run `uv run ...`
# from 002-hr-onboarding-agent/.
HANDBOOK_DIR = Path("data/onboarding_agent/handbook")

# A word in the heading counts this many times, because a heading says what the section is about.
HEADING_WEIGHT = 2

# "Stop words" appear in almost every question and say nothing about its topic, so we ignore them.
# The single letters are leftovers: "what's" is split into "what" and "s", "don't" into "don", "t".
# A frozenset is a read-only set, like Java's Set.of(...).
STOP_WORDS = frozenset(
    """
    a an and any are as at be by can could did do does don for from get had has have how i if in is
    it its many me much my of on or our s should t that the their there they this to was we what
    when where which who why will with would you your
    """.split()  # noqa: SIM905 (tells ruff this is on purpose: easier to read than 60 quoted words)
)


# @dataclass writes the constructor, equals and toString for us, like a Java `record`.
# frozen=True makes it read-only: nobody can change a section after it is loaded.
@dataclass(frozen=True)
class Section:
    """One `##` section of one handbook page."""

    file: str  # "paid-time-off.md"
    heading: str  # "PTO accrual"
    text: str  # the paragraph(s) under the heading


def load_handbook(handbook_dir: Path = HANDBOOK_DIR) -> list[Section]:
    """Read every .md page in the folder and return all of its sections.

    Tests can pass their own folder; normal code uses the default.
    """
    # glob("*.md") finds the Markdown files. sorted() gives the same order on every computer.
    pages = sorted(handbook_dir.glob("*.md"))
    if not pages:
        # Fail now with a clear message. Otherwise the agent would start with an empty handbook
        # and answer "I don't know" to everything, which is much harder to track down.
        raise FileNotFoundError(f"No handbook pages (*.md) found in {handbook_dir.resolve()}")

    sections: list[Section] = []
    for page in pages:
        sections.extend(_split_page(page.name, page.read_text(encoding="utf-8")))
    return sections


def _split_page(file: str, markdown: str) -> list[Section]:
    """Cut one page at its `##` headings. The leading _ means "private to this module"."""
    # Splitting at "\n## " (a new line that starts with ##) turns a page into:
    #     ["# Paid Time Off\n",  "PTO accrual\n\nNew hires accrue...",  "Requesting time off\n..."]
    #      ^ the page title       ^ first section                        ^ second section
    # The "\n" added in front also catches a page whose very first line is a ## heading.
    # [1:] skips piece 0: everything before the first ## heading, which is the page title.
    chunks = ("\n" + markdown).split("\n## ")[1:]

    sections = []
    for chunk in chunks:
        # partition("\n") cuts at the FIRST line break: heading before it, text after it.
        # The middle value is the line break itself. Naming it _ means "I don't need this one".
        heading, _, text = chunk.partition("\n")
        # strip() removes the blank lines and spaces around the text.
        sections.append(Section(file=file, heading=heading.strip(), text=text.strip()))
    return sections


def search(query: str, sections: list[Section], top_k: int = 3) -> list[Section]:
    """Return the sections that match the query best, best first, at most top_k of them.

    Returns an empty list when no section shares a word with the query.
    """
    if top_k < 1:
        raise ValueError(f"top_k must be at least 1, got {top_k}")

    # set() removes repeats, so "PTO PTO PTO" counts the same as "PTO".
    query_words = set(_words(query))

    # Step 1: give every section a score. This builds a list of (score, section) pairs.
    scored = [(_score(section, query_words), section) for section in sections]

    # Step 2: drop the sections with score 0, which share no word with the question.
    matches = [(score, section) for score, section in scored if score > 0]

    # Step 3: highest score first. The lambda says "sort by the score", like Java's
    # Comparator.comparing(pair -> pair.score()). Equal scores keep their handbook order.
    matches.sort(key=lambda pair: pair[0], reverse=True)

    # Step 4: keep the first top_k, and return only the sections, without their scores.
    return [section for _, section in matches[:top_k]]


def _score(section: Section, query_words: set[str]) -> int:
    """Count how often the query's words appear in a section. Heading words count double."""
    # Counter is a dict of word -> how many times it appears, like a Map<String, Integer>.
    # Asking it for a word that isn't there gives 0, not an error.
    in_heading = Counter(_words(section.heading))
    in_text = Counter(_words(section.text))
    return sum(HEADING_WEIGHT * in_heading[word] + in_text[word] for word in query_words)


def _words(text: str) -> list[str]:
    """Turn text into plain lowercase words: "How much PTO?" -> ["pto"]."""
    # The pattern [a-z0-9]+ means "a run of letters or digits", so punctuation disappears.
    return [word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOP_WORDS]
