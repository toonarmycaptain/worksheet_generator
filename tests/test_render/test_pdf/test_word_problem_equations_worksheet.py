"""
Tests for the multi-step equations worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built by hand with its response.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/word_problem_equations_pdf_expecteds.txt``. The text includes every question, its
story and table, the equation or choices under it, the answer lines, the answer bank and
pattern, the answer key and the page breaks. To regenerate sections after an intended change,
uncomment the ``write_section`` lines in ``test_pdf_draws_the_expected_text`` and run it (``-k``
selects cases).
"""

from collections.abc import Sequence
from decimal import Decimal

import pytest

from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.question import FreeResponse, MultipleChoice, Question
from core.word_problem_equations.data import (
    OperationBoxesQuestionData,
    ResultExpressionQuestionData,
    StoryTable,
    StoryValueQuestionData,
    WordedStory,
    WordProblemEquationsQuestion,
    WriteAndSolveQuestionData,
)
from tests.data import (
    EQUATION_CHOICE,
    EQUATION_DATA,
    STORY_VALUE_DATA,
    VALUE_CHOICE,
    VALUE_DATA,
    equation,
)
from tests.helpers import GOLDENS, pdf_text, read_sections, render_word_problem_equations

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation

STICKERS = WordedStory(
    "Ben had 95 stickers and gave 15 of them to Cleo. Ben put the rest into 4 equal piles.",
    None,
    "s",
    "the number of stickers in each pile",
    "there are 20 stickers in each pile",
    False,
)
MILES = WordedStory(
    "Eli ran 40 miles over three days. The table shows the miles Eli ran on two of the days.",
    StoryTable(("Day", "Miles"), (("Monday", "12"), ("Tuesday", "m"), ("Wednesday", "15"))),
    "m",
    "the number of miles Eli ran on Tuesday",
    None,
    False,
)
LIGHTBULBS = WordedStory(
    "A store had 3 cases of lightbulbs with 8 lightbulbs in each case. The store sold 2 "
    "lightbulbs in the morning and 7 in the afternoon.",
    None,
    "c",
    "the number of lightbulbs still in the cases",
    "there are 15 lightbulbs still in the cases",
    False,
)
SNACKS = WordedStory(
    "Fay bought 5 boxes of snacks for $16.95 each and a drink for $7.50.",
    None,
    "t",
    "the total Fay spent, in dollars",
    "Fay spent $92.25",
    True,
)
FENCE = WordedStory(
    "Gus had 500 feet of fence. Gus used 2 pieces of 130 feet each, then split the rest into "
    "2 equal sections.",
    None,
    "h",
    "the length of each section, in feet",
    None,
    False,
)

BOXES = OperationBoxesQuestionData(
    STICKERS, equation("s", "(95 - 15) ÷ 4"), True, (SUBTRACT, DIVIDE)
)
WRITE_AND_SOLVE = WriteAndSolveQuestionData(MILES, equation("m", "40 - 12 - 15"), True, 13)
RESULT = ResultExpressionQuestionData(LIGHTBULBS, True, parse("3 * 8 - (2 + 7)"))
MONEY_VALUE = StoryValueQuestionData(
    SNACKS, equation("t", "5 * 16.95 + 7.50"), True, Decimal("92.25")
)
MONEY_RESULT = ResultExpressionQuestionData(SNACKS, True, parse("5 * 16.95 + 7.50"))
NESTED = StoryValueQuestionData(FENCE, equation("h", "[500 - (2 * 130)] ÷ 2"), True, 120)
NESTED_IN_PARENTHESES = StoryValueQuestionData(
    FENCE, equation("h", "[500 - (2 * 130)] ÷ 2"), False, 120
)

WRITTEN: list[WordProblemEquationsQuestion] = [
    Question(EQUATION_DATA, FreeResponse()),
    Question(BOXES, FreeResponse()),
    Question(VALUE_DATA, FreeResponse()),
    Question(STORY_VALUE_DATA, FreeResponse()),
    Question(WRITE_AND_SOLVE, FreeResponse()),
    Question(RESULT, FreeResponse()),
]
CHOICES: list[WordProblemEquationsQuestion] = [
    EQUATION_CHOICE,
    Question(
        BOXES,
        MultipleChoice(
            ((ADD, DIVIDE), (SUBTRACT, MULTIPLY), (SUBTRACT, DIVIDE), (ADD, MULTIPLY)),
            frozenset({2}),
        ),
    ),
    VALUE_CHOICE,
    Question(STORY_VALUE_DATA, MultipleChoice((19, 12, 57, 11), frozenset({0}))),
    Question(WRITE_AND_SOLVE, MultipleChoice((37, 43, 13, 3), frozenset({2}))),
    Question(
        RESULT,
        MultipleChoice(
            (
                parse("3 * 8 - 2 + 7"),
                parse("(3 + 8) - (2 + 7)"),
                parse("3 * (8 - 2) + 7"),
                parse("3 * 8 - (2 + 7)"),
            ),
            frozenset({3}),
        ),
    ),
]
MONEY: list[WordProblemEquationsQuestion] = [
    Question(MONEY_VALUE, FreeResponse()),
    Question(
        MONEY_VALUE,
        MultipleChoice(
            (Decimal("92.25"), Decimal("77.25"), Decimal("84.75"), Decimal("120.25")),
            frozenset({0}),
        ),
    ),
    Question(
        MONEY_RESULT,
        MultipleChoice(
            (
                parse("5 + 16.95 + 7.50"),
                parse("5 * 16.95 + 7.50"),
                parse("5 * (16.95 + 7.50)"),
                parse("5 * 16.95 - 7.50"),
            ),
            frozenset({1}),
        ),
    ),
]
GROUPS: list[WordProblemEquationsQuestion] = [
    Question(NESTED, FreeResponse()),
    Question(NESTED_IN_PARENTHESES, FreeResponse()),
]
TILES: list[WordProblemEquationsQuestion] = [
    Question(VALUE_DATA, FreeResponse()),
    Question(STORY_VALUE_DATA, FreeResponse()),
    Question(WRITE_AND_SOLVE, FreeResponse()),
    Question(MONEY_VALUE, FreeResponse()),
]


EXPECTED = GOLDENS / "word_problem_equations_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key"),
    [
        ("written_answer_key", WRITTEN, None, True),
        ("written", WRITTEN, None, False),
        ("choices_answer_key", CHOICES, None, True),
        ("money_answer_key", MONEY, None, True),
        ("groups_answer_key", GROUPS, None, True),
        ("tiles_answer_key", TILES, (7, 9, 10, 6), True),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[WordProblemEquationsQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``word_problem_equations_pdf_expecteds.txt``.

    One comparison covers each problem's story, table, equation or lettered choices, its answer
    lines, the answer bank and pattern, how a nested group is written, the answer key, the page
    breaks, and the title and label.
    """
    actual = pdf_text(
        render_word_problem_equations(
            questions, slot_of, answer_key, "Equations for Multi-Step Problems", "Sheet A"
        )
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("questions", "message"),
    [
        # a tiles form, lettered
        ([VALUE_CHOICE], "A self-check tiles sheet asks only written tiles forms."),
        # a type with no tiles form
        (
            [Question(EQUATION_DATA, FreeResponse())],
            "A self-check tiles sheet asks only written tiles forms.",
        ),
    ],
)
def test_render_word_problem_equations_worksheet_errors(
    questions: list[WordProblemEquationsQuestion], message: str
) -> None:
    """A tiles sheet raises ``ValueError`` for a question it has no tile for."""
    with pytest.raises(ValueError) as error:
        render_word_problem_equations(questions, (7,), False, "Equations", "A")
    assert str(error.value) == message
