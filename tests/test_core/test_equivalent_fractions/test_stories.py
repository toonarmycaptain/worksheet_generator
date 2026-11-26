"""Tests for the equivalent fractions stories' banks: every story reads as sentences, in every
form, and the banks are as large as asked."""

import re

from core.equivalent_fractions.data import (
    Claim,
    ExplainKind,
    ExplainQuestionData,
    Reason,
    Statement,
)
from core.equivalent_fractions.pictures import AREA_REPRESENTATIONS
from core.equivalent_fractions.representation import choice_pieces, question, solution, work
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES
from core.written_numbers import UnreducedFraction, inline

HALF, TWO_FOURTHS, THREE_FOURTHS = (
    UnreducedFraction(1, 2),
    UnreducedFraction(2, 4),
    UnreducedFraction(3, 4),
)
# A sentence starts with a capital, or a bracket of words to circle, and ends with a full stop
# or a question mark, a quote's closing mark after it; sentences are one space apart
SENTENCE = r'[A-Z(][^.?]*[a-z0-9)][.?]"?'
SENTENCES = re.compile(rf"{SENTENCE}(?: {SENTENCE})*")
REASONS = (Reason.SAME_AMOUNT, Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS)
STATEMENTS = tuple(
    Statement(equivalent, reason) for equivalent in (True, False) for reason in Reason
)


def _texts(index: int, distance: bool) -> list[str]:
    """Return every text a story makes: as a story and as each claim, written and as multiple
    choice, its sentence to circle, its key and every statement."""
    bank = DISTANCE_STORIES if distance else WHOLE_STORIES
    unit = bank[index].units[0] if distance else None
    data = [
        ExplainQuestionData(
            ExplainKind.STORY if claim is None else ExplainKind.CLAIM,
            pair,
            (),
            index,
            ("Ana", "Ben"),
            unit,
            claim,
            REASONS,
            Statement(pair[0].value == pair[1].value, Reason.SAME_AMOUNT),
        )
        for pair, claims in (
            ((HALF, TWO_FOURTHS), (None, Claim.SAME, Claim.MORE_TOP)),
            ((THREE_FOURTHS, UnreducedFraction(3, 8)), (None, Claim.SAME_TOP, Claim.DIFFERENT)),
        )
        for claim in claims
    ]
    texts = []
    for each in data:
        texts += [inline(question(each, choices)) for choices in (False, True)]
        texts += [inline(line) for line in work(each, choices=False)]
        texts.append(inline(solution(each)).split(". ", 1)[1])
        texts += [inline(choice_pieces(each, statement) or ()) for statement in STATEMENTS]
    return texts


def test_every_story_reads_as_sentences() -> None:
    """
    Each story, of wholes or distances, asked plainly and as each claim, written and as multiple
    choice, its sentence to circle, its key and every statement, makes sentences with single
    spaces: an empty "same size" or unit leaves no gap.
    """
    wrong = [
        text
        for distance, bank in ((False, WHOLE_STORIES), (True, DISTANCE_STORIES))
        for index in range(len(bank))
        for text in _texts(index, distance)
        if "  " in text or not SENTENCES.fullmatch(text)
    ]
    assert wrong == []


def test_the_banks() -> None:
    """At least 16 stories, 8 of wholes, each drawn as an area model, and 8 of distances, each
    with a unit."""
    broken = [
        f"{story.sentence} isn't drawn as an area model"
        for story in WHOLE_STORIES
        if story.representation not in AREA_REPRESENTATIONS
    ]
    broken += [f"{story.sentence} has no unit" for story in DISTANCE_STORIES if not story.units]
    assert (broken, len(WHOLE_STORIES) >= 8, len(DISTANCE_STORIES) >= 8) == ([], True, True)
