"""
Tests for the numerical patterns worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built by hand with its response.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/numerical_patterns_pdf_expecteds.txt``. The text includes every question, its tables,
graphs, mapping diagrams, sentences and lettered choices, the answer lines, the answer key
and the page breaks. To regenerate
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
    FRACTION_BAR_TABLE,
    GRAPH_GIVEN_TABLE,
    KIND_CIRCLE,
    KIND_COMPLETION_QUESTION,
    KIND_DIAGRAM,
    KIND_EXPLAIN,
    KIND_NAMED_STORY_TABLE,
    KIND_NAMED_TABLE,
    KIND_SENTENCE,
    KIND_STATEMENT_QUESTION,
    KIND_STORY_GRAPH_QUESTION,
    KIND_WHICH_GRAPH_QUESTION,
    KIND_WHICH_STORY_TABLE_QUESTION,
    KIND_WHICH_TABLE_QUESTION,
    LISTS_TABLE,
    MONEY_TABLE,
    NOT_LISTS_QUESTION,
    NUMBER_ACROSS,
    NUMBER_ACROSS_QUESTION,
    NUMBER_CENTS,
    NUMBER_FRACTION_BAR,
    NUMBER_FRACTION_BAR_QUESTION,
    NUMBER_GRAPH,
    NUMBER_GRAPH_QUESTION,
    NUMBER_LISTS,
    NUMBER_LISTS_LONGER,
    NUMBER_LISTS_QUESTION,
    NUMBER_TABLE,
    NUMBER_TABLE_QUESTION,
    ONE_BLANK_TABLE,
    PLOT_GRAPH,
    STORY_GRAPH_TABLE,
    STORY_LISTS_TABLE,
    STORY_TABLE,
    WIDE_STORY_GRAPH_TABLE,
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
# questions on a pattern's kind, and the tables they bring
WRITTEN_KINDS: list[PatternQuestion] = [
    Question(LISTS_TABLE, FreeResponse()),
    Question(FRACTION_BAR_TABLE, FreeResponse()),
    Question(KIND_SENTENCE, FreeResponse()),
    Question(KIND_CIRCLE, FreeResponse()),
    Question(KIND_EXPLAIN, FreeResponse()),
    Question(KIND_DIAGRAM, FreeResponse()),
    Question(KIND_NAMED_TABLE, FreeResponse()),
    Question(KIND_NAMED_STORY_TABLE, FreeResponse()),
]
CHOICES_KINDS: list[PatternQuestion] = [
    KIND_STATEMENT_QUESTION,
    KIND_STORY_GRAPH_QUESTION,
    KIND_COMPLETION_QUESTION,
    KIND_WHICH_TABLE_QUESTION,
    KIND_WHICH_STORY_TABLE_QUESTION,
    KIND_WHICH_GRAPH_QUESTION,
]
TILES_KINDS: list[PatternQuestion] = [
    Question(FRACTION_BAR_TABLE, FreeResponse()),
    Question(KIND_NAMED_STORY_TABLE, FreeResponse()),
]
# questions asking for a rule's number, with each way of showing the pairs
WRITTEN_NUMBERS: list[PatternQuestion] = [
    Question(NUMBER_TABLE, FreeResponse()),
    Question(NUMBER_ACROSS, FreeResponse()),
    Question(NUMBER_LISTS, FreeResponse()),
    Question(NUMBER_GRAPH, FreeResponse()),
    Question(NUMBER_FRACTION_BAR, FreeResponse()),
]
CHOICES_NUMBERS: list[PatternQuestion] = [
    NUMBER_TABLE_QUESTION,
    NUMBER_ACROSS_QUESTION,
    NUMBER_LISTS_QUESTION,
    NUMBER_GRAPH_QUESTION,
    NUMBER_FRACTION_BAR_QUESTION,
]
TILES_NUMBERS: list[PatternQuestion] = [
    Question(NUMBER_CENTS, FreeResponse()),
    Question(MONEY_TABLE, FreeResponse()),
    Question(NUMBER_ACROSS, FreeResponse()),
    Question(NUMBER_GRAPH, FreeResponse()),
    Question(NUMBER_FRACTION_BAR, FreeResponse()),
]

EXPECTED = GOLDENS / "numerical_patterns_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key"),
    [
        ("written_answer_key", WRITTEN, None, True),
        ("written", WRITTEN, None, False),
        ("choices_answer_key", CHOICES, None, True),
        ("tiles_answer_key", TILES, (7, 9), True),
        ("written_kinds_answer_key", WRITTEN_KINDS, None, True),
        # a mapping diagram under its story's title
        ("story_diagram", [Question(STORY_LISTS_TABLE, FreeResponse())], None, False),
        # a table across the page, below its graph as it doesn't fit beside it
        ("wide_table", [Question(WIDE_STORY_GRAPH_TABLE, FreeResponse())], None, False),
        ("choices_kinds_answer_key", CHOICES_KINDS, None, True),
        ("tiles_kinds_answer_key", TILES_KINDS, (7, 9), True),
        ("written_numbers_answer_key", WRITTEN_NUMBERS, None, True),
        # "List Y" goes to the next line whole, where a break inside it would fit more
        (
            "list_name_at_a_line_end",
            [Question(NUMBER_LISTS_LONGER, FreeResponse())],
            None,
            False,
        ),
        ("choices_numbers_answer_key", CHOICES_NUMBERS, None, True),
        # beside a table to complete, with no lines to write on
        ("tiles_numbers_answer_key", TILES_NUMBERS, (7, 9, 10, 6, 4), True),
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
    choices, its sentence to complete, circle or explain, its answer lines, or line beside a unit,
    the answer bank, the answer key, the page breaks, and the title and label.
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
        (
            [CHOOSE_TABLE_QUESTION],
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only.",
        ),
        # a graph
        (
            [Question(PLOT_GRAPH, FreeResponse())],
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only.",
        ),
        # a question on a pattern's kind
        (
            [KIND_STATEMENT_QUESTION],
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only.",
        ),
        # a kind written in
        (
            [Question(KIND_EXPLAIN, FreeResponse())],
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only.",
        ),
        # a rule's number to choose, beside one to write
        (
            [Question(NUMBER_LISTS, FreeResponse()), NUMBER_TABLE_QUESTION],
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only.",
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
