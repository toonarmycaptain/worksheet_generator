"""Tests for the sums stories' bank: every story reads as sentences, its days listed or counted
and its number spelled at a sentence's start, and the bank is as large as asked."""

import re

import pytest

from core.unit_fractions.data import Equation, SumForm, SumQuestionData, UnitSum
from core.unit_fractions.representation import question, solution
from core.unit_fractions.stories import SUM_STORIES
from core.written_numbers import UnreducedFraction, inline

# A sentence starts with a capital and ends with a full stop or a question mark; sentences are
# one space apart
SENTENCE = r"[A-Z][^.?]*[a-z0-9][.?]"
SENTENCES = re.compile(rf"{SENTENCE}(?: {SENTENCE})*")
# Up to 5 days are listed, 6 counted; a whole is told too
FRACTIONS = (UnreducedFraction(2, 4), UnreducedFraction(5, 6), UnreducedFraction(6, 8))


def _data(index: int, fraction: UnreducedFraction, tiles: bool) -> SumQuestionData:
    """Return the story at ``index`` told of ``fraction``, its answer the equation, or on a tiles
    sheet the fraction."""
    terms = UnitSum(UnreducedFraction(1, fraction.denominator), fraction.numerator)
    answer = fraction if tiles else Equation(terms, fraction)
    return SumQuestionData(SumForm.STORY, fraction, None, index, "Ana", answer)


@pytest.mark.parametrize("index", range(len(SUM_STORIES)))
def test_every_story_reads_as_sentences(index: int) -> None:
    """Each story, written, as multiple choice and on a tiles sheet, of each number of times."""
    texts = [
        inline(question(_data(index, fraction, tiles), choices, tiles))
        for fraction in FRACTIONS
        for choices, tiles in ((False, False), (True, False), (False, True))
    ]

    assert [text for text in texts if not SENTENCES.fullmatch(text)] == []


@pytest.mark.parametrize(
    ("index", "fraction", "expected"),
    [
        # days listed up to 5
        (
            0,
            UnreducedFraction(3, 4),
            "Ana gives a horse 1/4 of a bale of hay each day on Monday, Tuesday, and Wednesday.",
        ),
        # else counted
        (0, UnreducedFraction(6, 8), "Ana gives a horse 1/8 of a bale of hay each day for 6 days."),
        # a story without days counts its times
        (1, UnreducedFraction(3, 4), "Ana reads 1/4 of a book each night for 3 nights."),
        # a sentence starting with the number spells it
        (
            8,
            UnreducedFraction(3, 4),
            "Three friends share a pizza. Each friend eats 1/4 of the pizza.",
        ),
    ],
)
def test_story_telling(index: int, fraction: UnreducedFraction, expected: str) -> None:
    """How a story says the number of times."""
    assert inline(question(_data(index, fraction, False), False)).startswith(expected)


def test_story_key() -> None:
    """The key is the equation of the unit fractions."""
    assert inline(solution(_data(0, UnreducedFraction(3, 4), False))) == "1/4 + 1/4 + 1/4 = 3/4"


def test_bank_size() -> None:
    """18 stories, each with a unit fraction, its times either counted by the story or told by
    the question."""
    assert len(SUM_STORIES) == 18
    assert [
        story.setup
        for story in SUM_STORIES
        if "{unit}" not in story.setup or (story.times is None) == ("{count}" not in story.setup)
    ] == []
