"""Tests for search.py: cutting the handbook into sections, and ranking them.

PYTEST IN 30 SECONDS (compared with JUnit):
    - A test is any function whose name starts with `test_`. There is no @Test and no class.
    - `assert x == y` replaces assertEquals(y, x).
    - @pytest.fixture is like @BeforeEach: a test that has a parameter with the fixture's name
      receives what the fixture returns.
    - @pytest.mark.parametrize runs one test many times with different data, like
      @ParameterizedTest.
    - `tmp_path` is a fixture that comes with pytest: a new, empty folder for each test.

Run only this file:  uv run pytest tests/onboarding_agent/test_search.py -v

No test here calls a model, so they are fast and free.
"""

import pytest

from agentlab.onboarding_agent.search import Section, load_handbook, search


@pytest.fixture
def handbook() -> list[Section]:
    """The real handbook, loaded from data/."""
    return load_handbook()


# --- Loading: are the pages cut correctly? ------------------------------------------------------


def test_page_is_cut_at_its_headings(tmp_path):
    # A tiny page of our own, so this test doesn't depend on the real handbook.
    page = "# Pets\n\n## Dogs\n\nDogs are welcome.\n\n## Cats\n\nCats stay home.\n"
    (tmp_path / "pets.md").write_text(page, encoding="utf-8")

    # The page title "# Pets" is skipped, and the blank lines around each text are gone.
    assert load_handbook(tmp_path) == [
        Section(file="pets.md", heading="Dogs", text="Dogs are welcome."),
        Section(file="pets.md", heading="Cats", text="Cats stay home."),
    ]


def test_empty_folder_is_an_error(tmp_path):
    # pytest.raises is like assertThrows: the test passes only if this error happens.
    with pytest.raises(FileNotFoundError, match="No handbook pages"):
        load_handbook(tmp_path)


def test_every_real_section_has_a_heading_and_text(handbook):
    # Guards the data: somebody could add a heading and forget the paragraph below it.
    assert all(section.heading and section.text for section in handbook)


# --- Finding: does the right section come first? ------------------------------------------------


# One question per handbook page: the question, the page, the heading, and a fact in its text.
@pytest.mark.parametrize(
    ("question", "file", "heading", "fact"),
    [
        ("how much PTO do I get", "paid-time-off.md", "PTO accrual", "1.5 days"),
        ("When do I enroll?", "benefits-enrollment.md", "Enrollment deadline", "30 days"),
        ("Where do I pick up my laptop?", "it-setup.md", "Laptop pickup", "first day"),
        ("What is phishing?", "security-training.md", "Phishing", "Report Phishing"),
        ("What is the meal limit?", "expenses.md", "Travel and meals", "$60"),
        ("Is there a home office stipend?", "remote-work.md", "Home office stipend", "$500"),
        ("Can I accept gifts?", "code-of-conduct.md", "Gifts", "$50"),
    ],
)
def test_best_section_comes_first(handbook, question, file, heading, fact):
    best = search(question, handbook)[0]
    assert (best.file, best.heading) == (file, heading)
    assert fact in best.text


def test_nonsense_finds_nothing(handbook):
    assert search("purple elephants", handbook) == []


def test_question_with_only_common_words_finds_nothing(handbook):
    # Every word is a stop word, so nothing is left to search for.
    assert search("What should I do?", handbook) == []


def test_synonyms_are_not_found(handbook):
    # A KNOWN LIMIT, not a goal: the handbook says "PTO", and we compare words, not meanings.
    # If we add embeddings one day, this test should fail, and we then change it on purpose.
    assert search("vacation", handbook) == []


# --- The scoring rules, with small made-up sections ---------------------------------------------


def test_a_heading_match_beats_a_text_match():
    in_text = Section("a.md", "Office", "Parking is free.")
    in_heading = Section("a.md", "Parking", "Use the garage.")
    # in_text goes in first, so only the double heading points can put in_heading on top.
    assert search("parking", [in_text, in_heading]) == [in_heading, in_text]


def test_upper_case_and_punctuation_are_ignored(handbook):
    assert search("PTO?!", handbook) == search("pto", handbook)


def test_top_k_limits_the_results(handbook):
    # "days" appears in many sections, so there is something to cut off.
    assert len(search("days", handbook)) == 3  # the default
    assert len(search("days", handbook, top_k=1)) == 1


def test_top_k_below_one_is_an_error(handbook):
    with pytest.raises(ValueError, match="top_k"):
        search("pto", handbook, top_k=0)
