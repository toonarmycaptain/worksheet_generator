"""
Tests for the odd and even worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built by hand with its response, the
exams' formats among them.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/odd_even_worksheet_pdf_expecteds.txt``. The text includes every question and its
lettered choices, in a row or one under another, the pictures in their layouts, the base-ten
blocks and their key, the rows of numbers with their words, the answer lines and boxes, the
answer key and the page breaks. To regenerate sections after an intended change, uncomment the
``write_section`` lines in ``test_pdf_draws_the_expected_text`` and run it (``-k`` selects cases).
"""

from collections.abc import Sequence

import pytest

from core.drawn_objects import DrawnObject
from core.odd_even.contexts import NUMBERED_STORIES, PAIR_STORIES
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    OddEvenQuestion,
    PairsAnswer,
    Parity,
    ParityAnswer,
    RowQuestionData,
    Statement,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
    Wording,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.helpers import GOLDENS, pdf_text, read_sections, render_odd_even

EVEN, ODD = Parity
PARITY, DIVISIBLE, DIVIDED = Wording
JERSEYS = NUMBERED_STORIES[-1]  # six jerseys, with numbers on them
HOUSES = NUMBERED_STORIES[-2]
CLASS = PAIR_STORIES[-1]  # "{name}'s class has {n} students. They pair up for a game."
SOCKS = PAIR_STORIES[-2]  # "{name} has {n} socks and puts them together in pairs."

# One of each, written: loose objects in one row and in several, objects in two rows, a number of
# counters to draw, base-ten blocks of tens and ones and of hundreds, four pictures to circle
# two of, loose and in two rows, a row of ten numbers and one that needs two rows, a statement
# to explain, six numbers to circle three of, six jerseys and a line for their numbers, a number
# with a box, and a story to explain. It runs onto four pages.
WRITTEN: list[OddEvenQuestion] = [
    Question(CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)), FreeResponse()),
    Question(CountPictureQuestionData(DrawnObject.BALL, 30, False, (30, EVEN)), FreeResponse()),
    Question(CountPictureQuestionData(DrawnObject.CAR, 13, True, (13, ODD)), FreeResponse()),
    Question(CountPictureQuestionData(DrawnObject.STAR, 40, True, (40, EVEN)), FreeResponse()),
    Question(DrawQuestionData(DrawnObject.COUNTER, 15, ODD), FreeResponse()),
    Question(BlocksQuestionData(37, (37, ODD)), FreeResponse()),
    Question(BlocksQuestionData(128, (128, EVEN)), FreeResponse()),
    Question(
        WhichPictureQuestionData(DrawnObject.STAR, (9, 7, 18, 4), False, EVEN, (2, 3)),
        FreeResponse(),
    ),
    Question(
        WhichPictureQuestionData(DrawnObject.HOUSE, (25, 11, 6, 4), True, ODD, (0, 1)),
        FreeResponse(),
    ),
    Question(
        RowQuestionData(
            (305, 18, 7, 640, 91, 52, 8, 777, 400, 3),
            (ODD, EVEN, ODD, EVEN, ODD, EVEN, EVEN, ODD, EVEN, ODD),
        ),
        FreeResponse(),
    ),
    Question(
        RowQuestionData(
            (123_456, 7, 99_999, 40, 1_000_000, 8, 250_001, 62, 500_000, 9),
            (EVEN, ODD, ODD, EVEN, EVEN, EVEN, ODD, EVEN, EVEN, ODD),
        ),
        FreeResponse(),
    ),
    Question(StatementQuestionData(4137, ODD), FreeResponse()),
    Question(WhichNumberQuestionData((19, 45, 23, 81, 70, 64), EVEN, (70, 64)), FreeResponse()),
    Question(
        WhichListQuestionData(JERSEYS, "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)),
        FreeResponse(),
    ),
    Question(MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)), FreeResponse()),
    Question(StoryQuestionData(CLASS, "Ben", 23, False, False), FreeResponse()),
]

STATEMENT_125 = StatementQuestionData(125, ODD)
STORY_23 = StoryQuestionData(CLASS, "Ben", 23, False, False)

# One of each, lettered: pictures with letters, statements one under another, four numbers in a
# row, jerseys with their lists, digits, and a story's two kinds of choices; and the types with no
# lettered form, in their written form.
CHOICES: list[OddEvenQuestion] = [
    Question(CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)), FreeResponse()),
    Question(
        WhichPictureQuestionData(DrawnObject.STAR, (20, 12, 8, 5), False, ODD, (3,)),
        MultipleChoice((20, 12, 8, 5), frozenset({3})),
    ),
    Question(
        WhichPictureQuestionData(DrawnObject.HOUSE, (25, 11, 3, 6), True, EVEN, (3,)),
        MultipleChoice((25, 11, 3, 6), frozenset({3})),
    ),
    Question(
        STATEMENT_125,
        MultipleChoice(
            (
                Statement(EVEN, None, 2, False, DIVISIBLE),
                Statement(EVEN, None, 5, True, DIVISIBLE),
                Statement(ODD, 2, 2, False, DIVISIBLE),
                Statement(ODD, 0, 2, False, PARITY),
            ),
            frozenset({3}),
        ),
    ),
    Question(
        STATEMENT_125,
        MultipleChoice(
            (
                Statement(ODD, None, 2, True, DIVIDED),
                Statement(ODD, 1, 2, False, PARITY),
                Statement(EVEN, 1, 2, True, PARITY),
                Statement(EVEN, None, 3, False, DIVIDED),
            ),
            frozenset({0}),
        ),
    ),
    Question(
        WhichNumberQuestionData((514, 168, 350, 205), ODD, (205,)),
        MultipleChoice((514, 168, 350, 205), frozenset({3})),
    ),
    Question(
        WhichNumberQuestionData((1_514, 1_168, 3_501, 2_050), ODD, (3_501,)),
        MultipleChoice((1_514, 1_168, 3_501, 2_050), frozenset({2})),
    ),
    Question(
        WhichListQuestionData(JERSEYS, "Ana", (78, 52, 10, 33, 25, 21), ODD, (21, 25, 33)),
        MultipleChoice(((10, 52, 78), (21, 33), (21, 25, 33, 52), (21, 25, 33)), frozenset({3})),
    ),
    Question(
        WhichListQuestionData(HOUSES, "Cy", (1033, 5, 1206, 2840, 77, 4), EVEN, (4, 1206, 2840)),
        MultipleChoice(
            ((4, 1206, 2840), (5, 77, 1033), (4, 1033, 5), (4, 5, 2840, 1206)), frozenset({0})
        ),
    ),
    Question(
        MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)),
        MultipleChoice((0, 4, 6, 7), frozenset({3})),
    ),
    Question(
        MissingDigitQuestionData(100, EVEN, (0, 2, 4, 6, 8)),
        MultipleChoice((1, 4, 5, 9), frozenset({1})),
    ),
    Question(
        STORY_23,
        MultipleChoice(
            (
                ParityAnswer(False, ODD),
                ParityAnswer(False, EVEN),
                ParityAnswer(True, EVEN),
                ParityAnswer(True, ODD),
            ),
            frozenset({0}),
        ),
    ),
    Question(
        StoryQuestionData(SOCKS, "Dot", 24, True, False),
        MultipleChoice(
            (
                PairsAnswer(False, 10, 0),
                PairsAnswer(False, 12, 0),
                PairsAnswer(False, 13, 0),
                PairsAnswer(True, 11, 1),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        StoryQuestionData(CLASS, "Eve", 23, True, True),
        MultipleChoice(
            (
                PairsAnswer(True, 10, 3),
                PairsAnswer(True, 11, 1),
                PairsAnswer(False, 11, 0),
                PairsAnswer(True, 12, 1),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        RowQuestionData(
            (23, 1000, 8, 777, 40, 5, 12, 91, 600, 3),
            (ODD, EVEN, EVEN, ODD, EVEN, ODD, EVEN, ODD, EVEN, ODD),
        ),
        FreeResponse(),
    ),
]

# Blocks alone: the key heads the first page, and with black and white they are grey.
BLOCKS = [
    Question(BlocksQuestionData(37, (37, ODD)), FreeResponse()),
    Question(BlocksQuestionData(205, (205, ODD)), FreeResponse()),
    Question(BlocksQuestionData(990, (990, EVEN)), FreeResponse()),
]

EXPECTED = GOLDENS / "odd_even_worksheet_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "questions", "answer_key", "black_and_white", "title", "label"),
    [
        ("written", WRITTEN, False, False, "Odd and Even Numbers", "Sheet A"),
        ("written_answer_key", WRITTEN, True, False, "Odd and Even Numbers", "Sheet A"),
        ("choices_answer_key", CHOICES, True, False, "Odd and Even Numbers", "Sheet A"),
        ("blocks_colour_answer_key", BLOCKS, True, False, "Odd and Even Numbers", "Sheet A"),
        ("blocks_black_and_white", BLOCKS, True, True, "Odd and Even Numbers", "Sheet A"),
        ("other_title_and_label", WRITTEN[:2], False, False, "Pairs", "Day 2"),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[OddEvenQuestion],
    answer_key: bool,
    black_and_white: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of ``odd_even_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, its pictures and their layouts, its lettered
    choices and their layout, its rows of numbers and words, its boxes and answer lines, the
    blocks' key and their colours, the answer key, the page breaks, and the title and label.
    """
    actual = pdf_text(
        render_odd_even(questions, answer_key, title, label, black_and_white=black_and_white)
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)
