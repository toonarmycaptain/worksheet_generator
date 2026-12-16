"""
Tests for the numerical patterns worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built by hand with its response.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/numerical_patterns_pdf_expecteds.txt``. The text includes every question, its tables,
graphs and lettered choices, the answer lines, the answer key and the page breaks. To regenerate
sections after an intended change, uncomment the ``write_section`` lines in
``test_pdf_draws_the_expected_text`` and run it (``-k`` selects cases).
"""

from collections.abc import Sequence

import pytest

from core.numerical_patterns.data import PatternQuestion
from core.question import FreeResponse, Question
from tests.data import (
    CHOOSE_GRAPH_QUESTION,
    CHOOSE_TABLE_QUESTION,
    EQUATION_TABLE,
    GRAPH_GIVEN_TABLE,
    MONEY_TABLE,
    NOT_LISTS_QUESTION,
    ONE_BLANK_TABLE,
    PLOT_GRAPH,
    STORY_GRAPH_TABLE,
    STORY_TABLE,
)
from tests.helpers import GOLDENS, pdf_text, read_sections, render_numerical_patterns

WRITTEN: list[PatternQuestion] = [
    Question(EQUATION_TABLE, FreeResponse()),
    Question(STORY_TABLE, FreeResponse()),
    Question(MONEY_TABLE, FreeResponse()),
    Question(GRAPH_GIVEN_TABLE, FreeResponse()),
    Question(STORY_GRAPH_TABLE, FreeResponse()),
    Question(PLOT_GRAPH, FreeResponse()),
]
CHOICES: list[PatternQuestion] = [
    CHOOSE_TABLE_QUESTION,
    NOT_LISTS_QUESTION,
    CHOOSE_GRAPH_QUESTION,
]
TILES: list[PatternQuestion] = [
    Question(MONEY_TABLE, FreeResponse()),
    Question(ONE_BLANK_TABLE, FreeResponse()),
]

EXPECTED = GOLDENS / "numerical_patterns_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key"),
    [
        ("written_answer_key", WRITTEN, None, True),
        ("written", WRITTEN, None, False),
        ("choices_answer_key", CHOICES, None, True),
        ("tiles_answer_key", TILES, (7, 9), True),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[PatternQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
) -> None:
    """
    The decoded PDF matches this case's section of ``numerical_patterns_pdf_expecteds.txt``.

    One comparison covers each problem's rule, story or graph, its table, points or lettered
    choices, its answer lines, the answer bank, the answer key, the page breaks, and the title
    and label.
    """
    actual = pdf_text(
        render_numerical_patterns(questions, slot_of, answer_key, "Numerical Patterns", "Sheet A")
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("questions", "message"),
    [
        # a lettered table
        ([CHOOSE_TABLE_QUESTION], "A self-check tiles sheet takes tables to complete only."),
        # a graph
        (
            [Question(PLOT_GRAPH, FreeResponse())],
            "A self-check tiles sheet takes tables to complete only.",
        ),
    ],
)
def test_render_numerical_patterns_worksheet_errors(
    questions: list[PatternQuestion], message: str
) -> None:
    """A tiles sheet raises ``ValueError`` for a question it has no tile for."""
    with pytest.raises(ValueError) as error:
        render_numerical_patterns(questions, (7,), False, "Patterns", "A")
    assert str(error.value) == message
