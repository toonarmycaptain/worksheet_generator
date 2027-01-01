"""
Tests for the order of operations worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built by hand with its response, most of
them from exams' released items.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/order_of_operations_worksheet_pdf_expecteds.txt``. The text includes every question,
the expressions and steps under it with their stacked fractions and boxes, the lettered choices
in a row or one under another, the expressions to circle, the answer lines, the answer bank and
pattern, the answer key and the page breaks. To regenerate sections after an intended change,
uncomment the ``write_section`` lines in ``test_pdf_draws_the_expected_text`` and run it (``-k``
selects cases).
"""

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction

import pytest

from core.arithmetic_expressions.data import Calculation, Grouping, Number
from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.order_of_operations.data import (
    ALL_HAVE,
    BothReasons,
    BracketsQuestionData,
    ErrorChoice,
    FindErrorQuestionData,
    FirstChoice,
    FirstOperationQuestionData,
    FirstResultQuestionData,
    GroupName,
    HasValueQuestionData,
    NextStepQuestionData,
    NumberAndGroup,
    Order,
    OrderOfOperationsQuestion,
    Pair,
    PairValue,
    ParenthesesQuestionData,
    StepBlankQuestionData,
    Then,
    Timing,
    ValueCountQuestionData,
    ValueQuestionData,
    WholeGroup,
    Why,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.data import REAL_CASE_SLOTS
from tests.helpers import GOLDENS, pdf_text, read_sections, render_order_of_operations

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
EXPRESSIONS_24 = tuple(
    parse(text) for text in ("(36 - 3) * 4", "2 * (8 + 4)", "96 ÷ (12 - 8)", "(40 + 8) ÷ 2")
)
SHOWN_28 = tuple(
    parse(text) for text in ("35 * 8", "28 + 7 * 8", "35 * 12 - 4", "28 + 56", "28 + 84 - 4")
)
VALUE = ValueQuestionData(parse("[45 - (6 + 3)] * 27"), True, 972)
FRACTION_VALUE = ValueQuestionData(parse("1/4 + (2 * 5)"), True, Fraction(41, 4))
NEXT_STEP = NextStepQuestionData(
    parse("6[2 + (1.7 * 2.3)] + 39"), True, (parse("6[2 + 3.91] + 39"),)
)
TWO_STEPS = NextStepQuestionData(
    parse("28 + 7 * (12 - 4)"), True, (parse("28 + 7 * 8"), parse("28 + 56")), SHOWN_28
)
DOES_NOT = HasValueQuestionData(EXPRESSIONS_24, 24, False, True, EXPRESSIONS_24[0])
FIRST = FirstOperationQuestionData(
    parse("40 ÷ (5 + 3) * 8 + 1"), True, FirstChoice(Pair(5, ADD, 3), Why.IN_PARENTHESES)
)
INDICATE = ParenthesesQuestionData(
    parse("10 ÷ 5 + 4(72 - 6)"), True, Order(Pair(72, SUBTRACT, 6), Then(MULTIPLY, 4, False))
)
STATEMENT = ParenthesesQuestionData(parse("3 * (8 + 2) ÷ 2"), True, Timing(Pair(8, ADD, 2), True))
FIND_ERROR = FindErrorQuestionData(
    parse("60 ÷ 6[(1 * 2) + (4 * 2)]"),
    (parse("60 ÷ 6[2 + 8]"), parse("60 ÷ 12 + 8"), parse("5 + 8"), Number(13)),
    True,
    ErrorChoice(2, WholeGroup(GroupName.BRACKETS, Then(MULTIPLY, 6, False))),
    corrected=(parse("60 ÷ 6(10)"),),
    sign_before_implied=True,
)

# One of each, written: an answer line, two to explain, the expressions to circle, a stacked
# fraction, and a worked simplification's lines. It runs onto a second page.
WRITTEN: list[OrderOfOperationsQuestion] = [
    Question(VALUE, FreeResponse()),
    Question(FRACTION_VALUE, FreeResponse()),
    Question(NEXT_STEP, FreeResponse()),
    Question(TWO_STEPS, FreeResponse()),
    Question(DOES_NOT, FreeResponse()),
    Question(FIRST, FreeResponse()),
    Question(INDICATE, FreeResponse()),
    Question(FIND_ERROR, FreeResponse()),
]

# One of each, as multiple choice: values, mixed numbers and expressions in a row, five to
# select two from, and sentences one under another.
CHOICES: list[OrderOfOperationsQuestion] = [
    Question(VALUE, MultipleChoice((1134, 972, 198, 1206), frozenset({1}))),
    Question(
        FRACTION_VALUE,
        MultipleChoice(
            (Fraction(41, 4), Fraction(45, 4), Fraction(11, 4), Fraction(15, 4)),
            frozenset({0}),
        ),
    ),
    Question(
        NEXT_STEP,
        MultipleChoice(
            (
                parse("6[2 + 3.91] + 39"),
                parse("12 + (1.7 * 2.3) + 39"),
                parse("6[2 + 1.7] * 41.3"),
                parse("6[3.7 * 2.3] + 39"),
            ),
            frozenset({0}),
        ),
    ),
    Question(TWO_STEPS, MultipleChoice(SHOWN_28, frozenset({1, 3}))),
    Question(DOES_NOT, MultipleChoice(EXPRESSIONS_24, frozenset({0}))),
    Question(
        FIRST,
        MultipleChoice(
            (
                FirstChoice(Pair(40, DIVIDE, 5), Why.LEFT_TO_RIGHT),
                FirstChoice(Pair(5, ADD, 3), Why.IN_PARENTHESES),
                FirstChoice(Pair(3, MULTIPLY, 8), Why.BEFORE, ADD),
                FirstChoice(Pair(8, ADD, 1), Why.RIGHT_TO_LEFT),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        INDICATE,
        MultipleChoice(
            (
                Order(Pair(10, DIVIDE, 5), Then(ADD, 4, True)),
                Order(Pair(4, MULTIPLY, 72), Then(SUBTRACT, 6, True)),
                Order(Pair(5, ADD, 4), Pair(72, SUBTRACT, 6)),
                Order(Pair(72, SUBTRACT, 6), Then(MULTIPLY, 4, False)),
            ),
            frozenset({3}),
        ),
    ),
    Question(
        STATEMENT,
        MultipleChoice(
            (
                Timing(Pair(8, ADD, 2), True),
                Timing(Pair(8, ADD, 2), False),
                Timing(Pair(2, DIVIDE, 2), False),
                Timing(Pair(3, MULTIPLY, 8), True),
            ),
            frozenset({0}),
        ),
    ),
    Question(
        FIND_ERROR,
        MultipleChoice(
            (
                ErrorChoice(1, WholeGroup(GroupName.BRACKETS, Then(MULTIPLY, 6, False))),
                FIND_ERROR.answer,
                ErrorChoice(3, Order(Pair(60, DIVIDE, 12), Then(ADD, 8, True))),
                ErrorChoice(4, PairValue(Pair(5, ADD, 8), 12)),
            ),
            frozenset({1}),
        ),
    ),
]

# Ending in a written choice: "None of these", right and wrong, and a question asking which does
# NOT has the value, with the three that have it before its own words
LAST_CHOICES: list[OrderOfOperationsQuestion] = [
    Question(VALUE, MultipleChoice((1134, 198, 1206, "None of these"), frozenset({3}))),
    Question(
        HasValueQuestionData(EXPRESSIONS_24[1:], 24, False, True, EXPRESSIONS_24[0]),
        MultipleChoice((*EXPRESSIONS_24[1:], ALL_HAVE), frozenset({3})),
    ),
    Question(
        FIND_ERROR,
        MultipleChoice(
            (
                ErrorChoice(1, WholeGroup(GroupName.BRACKETS, Then(MULTIPLY, 6, False))),
                FIND_ERROR.answer,
                ErrorChoice(3, Order(Pair(60, DIVIDE, 12), Then(ADD, 8, True))),
                "None of these",
            ),
            frozenset({1}),
        ),
    ),
]

# Twelve tiles forms with different answers, as a tiles sheet asks them
TILES: list[OrderOfOperationsQuestion] = [
    Question(VALUE, FreeResponse()),
    Question(FRACTION_VALUE, FreeResponse()),
    Question(ValueQuestionData(parse("4[4.5 - 2(1.2)]"), True, Decimal("8.4")), FreeResponse()),
    Question(
        StepBlankQuestionData(parse("28 + 7 * (12 - 4)"), True, parse("28 + 56"), (1,), 56),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(parse("28 + 7 * (12 - 4)"), True, parse("28 + 7 * 8"), (1, 1), 8),
        FreeResponse(),
    ),
    Question(ValueCountQuestionData(EXPRESSIONS_24, 24, True, 3), FreeResponse()),
    Question(ValueCountQuestionData(EXPRESSIONS_24, 132, True, 1), FreeResponse()),
    Question(
        FirstResultQuestionData(parse("10 ÷ 5 + 4(72 - 6)"), True, Pair(72, SUBTRACT, 6), 66),
        FreeResponse(),
    ),
    Question(
        FirstResultQuestionData(parse("[36 + (3 * 2)] ÷ 6"), True, Pair(3, MULTIPLY, 2), 6),
        FreeResponse(),
    ),
    Question(ValueQuestionData(parse("3(25 + 19) + 4(3)"), True, 144), FreeResponse()),
    Question(ValueQuestionData(parse("10[3 + (7 + 5) ÷ 3]"), True, 70), FreeResponse()),
    Question(ValueQuestionData(parse("2 * [30 - 20 ÷ (5 * 2)]"), True, 56), FreeResponse()),
]

# A tiles sheet's steps with a box: the first just fits its line; the second and third are wider
# than theirs, so each breaks before the =, the third with a stacked fraction on both lines. The
# tenth has room at the foot of the page for one line but not for its two, so it starts the next.
WIDE_STEPS: list[OrderOfOperationsQuestion] = [
    Question(
        StepBlankQuestionData(
            parse("(63 - 45) + 567 - [(81.57 - 68.57) + 15.3]"),
            True,
            parse("18 + 567 - [(81.57 - 68.57) + 15.3]"),
            (0, 0),
            18,
        ),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(
            parse("(863 - 405) + 567 - [(815.71 - 685.71) + 158.34]"),
            True,
            parse("458 + 567 - [(815.71 - 685.71) + 158.34]"),
            (0, 0),
            458,
        ),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(
            parse("[(300 + 429) - 238] + [(551/2 - 275) * 558]"),
            True,
            parse("[729 - 238] + [(551/2 - 275) * 558]"),
            (0, 0),
            729,
        ),
        FreeResponse(),
    ),
    *TILES[:5],
    TILES[7],
    Question(
        StepBlankQuestionData(
            parse("658 * [413.5 ÷ (913.66 - 911.66) - (668.75 - 471)]"),
            True,
            parse("658 * [413.5 ÷ 2 - (668.75 - 471)]"),
            (1, 0, 1),
            2,
        ),
        FreeResponse(),
    ),
    *TILES[8:10],
]

# A tiles sheet's steps with a box against a bracket, a small gap between them: a bracket after
# it, one before it, one each side, one it multiplies, and one that multiplies it. The last would
# fit its line with one gap, but not with its two, so it breaks before the =.
BOXES_BESIDE_BRACKETS: list[OrderOfOperationsQuestion] = [
    Question(
        StepBlankQuestionData(parse("[32 ÷ (32 - 24)]7"), True, parse("[32 ÷ 8]7"), (0, 1), 8),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(parse("(2 * 3 + 7) * 4"), True, parse("(6 + 7) * 4"), (0, 0), 6),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(parse("7(24 ÷ 6)"), True, parse("7(4)"), (1,), 4),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(parse("[12 ÷ (2 * 3)]7(9)"), True, parse("2(7)(9)"), (0, 0), 2),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(parse("(9 - 4)(2 * 5)"), True, parse("(9 - 4)10"), (1,), 10),
        FreeResponse(),
    ),
    Question(
        StepBlankQuestionData(
            parse("[24.4(565 - 471.8)] - [(50 * 15.11) - 580.5]"),
            True,
            parse("[24.4(93.2)] - [(50 * 15.11) - 580.5]"),
            (0, 1),
            Decimal("93.2"),
        ),
        FreeResponse(),
    ),
]


SIX_AND_THREE = Pair(6, ADD, 3)
THIRDS = Pair(Fraction(2, 3), MULTIPLY, 11)
BRACKETS_WORDS = BracketsQuestionData(
    parse("[45 - (6 + 3)] * 27"),
    True,
    Order(NumberAndGroup(45, SUBTRACT, SIX_AND_THREE), Then(MULTIPLY, 27, True)),
    symbols=False,
)
OUTER_SYMBOLS = BracketsQuestionData(
    parse("8[(2/3 * 11) - 6]"),
    False,
    Order(NumberAndGroup(THIRDS, SUBTRACT, 6), Then(MULTIPLY, 8, False, names_result=True)),
    symbols=True,
)

# What the brackets or outer parentheses show: written on two answer lines, then sentences as
# choices, in words and in symbols with a stacked fraction, and "None of these" as a last choice
BRACKETS: list[OrderOfOperationsQuestion] = [
    Question(BRACKETS_WORDS, FreeResponse()),
    Question(
        BRACKETS_WORDS,
        MultipleChoice(
            (
                Order(NumberAndGroup(SIX_AND_THREE, MULTIPLY, 27), Then(SUBTRACT, 45, False)),
                BRACKETS_WORDS.answer,
                Order(Pair(45, MULTIPLY, 27), Then(SUBTRACT, SIX_AND_THREE, True)),
                Order(SIX_AND_THREE, Then(SUBTRACT, 45, False)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        OUTER_SYMBOLS,
        MultipleChoice(
            (
                Order(NumberAndGroup(8, MULTIPLY, THIRDS), Then(SUBTRACT, 6, True)),
                Order(Pair(8, MULTIPLY, 6), Then(SUBTRACT, THIRDS, False)),
                Order(
                    NumberAndGroup(Fraction(2, 3), MULTIPLY, Pair(11, SUBTRACT, 6)),
                    Then(MULTIPLY, 8, False),
                ),
                OUTER_SYMBOLS.answer,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        BRACKETS_WORDS,
        MultipleChoice(
            (
                Order(NumberAndGroup(SIX_AND_THREE, MULTIPLY, 27), Then(SUBTRACT, 45, False)),
                Order(Pair(45, MULTIPLY, 27), Then(SUBTRACT, SIX_AND_THREE, True)),
                Order(NumberAndGroup(Pair(45, SUBTRACT, 6), ADD, 3), Then(MULTIPLY, 27, True)),
                "None of these",
            ),
            frozenset({3}),
        ),
    ),
]


SPREAD = FindErrorQuestionData(
    parse("(2 + 25 ÷ 5 * 2)39 + 19"),
    (parse("(2 + 5 * 2)39 + 19"), parse("78 + 5 * 2 + 19"), parse("78 + 10 + 19"), Number(107)),
    True,
    ErrorChoice(2, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 39, True))),
    corrected=(parse("78 + 5 * 2 * 39 + 19"), parse("(2 + 10)39 + 19")),
)
OUTER = FindErrorQuestionData(
    parse("5[36 ÷ (2 * 2) + 7]"),
    (parse("5 * 36 ÷ 4 + 7"), parse("180 ÷ 4 + 7"), Number(52)),
    False,
    ErrorChoice(1, WholeGroup(GroupName.OUTER_PARENTHESES, Then(MULTIPLY, 5, False))),
    corrected=(parse("5 * 36 ÷ 4 + 5 * 7"), parse("5[36 ÷ 4 + 7]")),
)
SLIP = FindErrorQuestionData(
    parse("(1/4 + 10) * 2 - 3"),
    (parse("11/4 * 2 - 3"), parse("11/2 - 3"), Number(Fraction(5, 2))),
    True,
    ErrorChoice(1, PairValue(Pair(Fraction(1, 4), ADD, 10), Fraction(41, 4))),
    corrected=(parse("41/4 * 2 - 3"),),
)

# A wrong step with two right versions, both in its key entry, written and lettered; the outer
# parentheses named where a group with a group inside has no brackets; and mixed numbers in the
# reasons
FIND_ERRORS: list[OrderOfOperationsQuestion] = [
    Question(SPREAD, FreeResponse()),
    Question(
        SPREAD,
        MultipleChoice(
            (
                ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 39, True))),
                SPREAD.answer,
                ErrorChoice(2, Order(Pair(2, ADD, 5), Then(MULTIPLY, 2, True))),
                ErrorChoice(3, Order(Pair(5, MULTIPLY, 2), Then(ADD, 78, False))),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        OUTER,
        MultipleChoice(
            (
                ErrorChoice(3, Order(Pair(180, DIVIDE, 4), Then(ADD, 7, True))),
                ErrorChoice(2, Order(Pair(5, MULTIPLY, 36), Then(DIVIDE, 4, True))),
                ErrorChoice(2, Order(Pair(4, ADD, 7), Then(DIVIDE, 36, False))),
                OUTER.answer,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        SLIP,
        MultipleChoice(
            (
                SLIP.answer,
                ErrorChoice(2, PairValue(Pair(Fraction(11, 4), MULTIPLY, 2), Fraction(11, 2))),
                ErrorChoice(2, PairValue(Pair(Fraction(11, 4), MULTIPLY, 2), Fraction(13, 2))),
                ErrorChoice(3, PairValue(Pair(Fraction(11, 2), SUBTRACT, 3), Fraction(5, 2))),
            ),
            frozenset({0}),
        ),
    ),
]


ONE_SENTENCE = FindErrorQuestionData(
    parse("[400 - (14.2 + 5.8)(12.5 - 9.5)] - 0.7 * 10"),
    (
        parse("[400 - 20(12.5 - 9.5)] - 0.7 * 10"),
        parse("[400 - 250 - 9.5] - 0.7 * 10"),
        parse("140.5 - 7"),
        Number(Decimal("133.5")),
    ),
    False,
    ErrorChoice(
        2,
        WholeGroup(
            GroupName.INNER_PARENTHESES,
            Then(MULTIPLY, 20, False),
            later=(Then(SUBTRACT, 400, False),),
        ),
    ),
    corrected=(parse("[400 - 20(3)] - 0.7 * 10"),),
)
DIVIDED_BY_GROUP = FindErrorQuestionData(
    parse("36 ÷ (4 + 5) * 2"),
    (parse("9 + 5 * 2"), parse("9 + 10"), Number(19)),
    True,
    ErrorChoice(
        1,
        WholeGroup(
            GroupName.PARENTHESES, Then(DIVIDE, 36, False), later=(Then(MULTIPLY, 2, True),)
        ),
    ),
    corrected=(parse("36 ÷ 9 * 2"),),
)
TWO_SENTENCES = FindErrorQuestionData(
    parse("28 + 7 * (12 - 4)"),
    (parse("35 * 12 - 4"), parse("420 - 4"), Number(416)),
    True,
    ErrorChoice(
        1,
        BothReasons(
            Order(NumberAndGroup(7, MULTIPLY, Pair(12, SUBTRACT, 4)), Then(ADD, 28, False)),
            WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 7, False)),
        ),
    ),
    corrected=(parse("28 + 7 * 8"),),
)
NAMED_GROUPS = FindErrorQuestionData(
    parse("(25 - 10)(2 + 7)"),
    (Number(12),),
    True,
    ErrorChoice(
        1,
        BothReasons(
            WholeGroup(
                GroupName.PARENTHESES,
                Then(MULTIPLY, Pair(2, ADD, 7), True),
                expression=Calculation(SUBTRACT, Number(25), Number(10), Grouping.PARENTHESES),
            ),
            WholeGroup(
                GroupName.PARENTHESES,
                Then(MULTIPLY, Pair(25, SUBTRACT, 10), False),
                expression=Calculation(ADD, Number(2), Number(7), Grouping.PARENTHESES),
            ),
        ),
    ),
    corrected=(Number(135),),
)

# Steps that make two errors, both in their key entries, in one sentence and in two; the first
# choice of the first is about as long as a choice gets
TWO_ERRORS: list[OrderOfOperationsQuestion] = [
    Question(
        ONE_SENTENCE,
        MultipleChoice(
            (
                ErrorChoice(
                    1,
                    BothReasons(
                        WholeGroup(
                            GroupName.OUTER_PARENTHESES,
                            Then(SUBTRACT, Pair(Decimal("0.7"), MULTIPLY, 10), True),
                        ),
                        WholeGroup(
                            GroupName.INNER_PARENTHESES,
                            Then(MULTIPLY, Pair(Decimal("12.5"), SUBTRACT, Decimal("9.5")), True),
                        ),
                    ),
                ),
                ONE_SENTENCE.answer,
                ErrorChoice(
                    1,
                    Order(
                        Pair(Decimal("5.8"), MULTIPLY, Decimal("12.5")),
                        Then(ADD, Decimal("14.2"), False),
                    ),
                ),
                ErrorChoice(
                    3, Order(Pair(250, SUBTRACT, Decimal("9.5")), Then(SUBTRACT, 400, False))
                ),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        TWO_SENTENCES,
        MultipleChoice(
            (
                ErrorChoice(3, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 7, False))),
                ErrorChoice(2, Order(Pair(35, MULTIPLY, 12), Then(SUBTRACT, 4, True))),
                TWO_SENTENCES.answer,
                ErrorChoice(1, Order(Pair(7, MULTIPLY, 12), Then(SUBTRACT, 4, True))),
            ),
            frozenset({2}),
        ),
    ),
    Question(NAMED_GROUPS, FreeResponse()),
    Question(DIVIDED_BY_GROUP, FreeResponse()),
]


AFTER_FACTORS = FindErrorQuestionData(
    parse("3 * 4 * (3 + 4)41"),
    (parse("3 * 4 * 123 + 4"), parse("12 * 123 + 4"), Number(1480)),
    True,
    ErrorChoice(
        1,
        WholeGroup(
            GroupName.PARENTHESES,
            Then(MULTIPLY, 41, True),
            later=(Then(MULTIPLY, Pair(3, MULTIPLY, 4), False),),
        ),
    ),
    corrected=(parse("3 * 4 * 7(41)"),),
    sign_before_implied=True,
)
NO_SIGN = FindErrorQuestionData(
    parse("(2 + 2.6 + 1.4)55"),
    (parse("110 + 2.6 + 1.4"), parse("112.6 + 1.4"), Number(114)),
    True,
    ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 55, True))),
    corrected=(parse("110 + 2.6 * 55 + 1.4 * 55"), parse("(4.6 + 1.4)55")),
)
MIXED_NUMBER = FindErrorQuestionData(
    parse("9 + [10(29 - 21 - 13/2)]"),
    (parse("9 + [290 - 21 - 13/2]"), parse("9 + [269 - 13/2]"), Number(Fraction(543, 2))),
    True,
    ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 10, False))),
    corrected=(parse("9 + [10(8 - 13/2)]"),),
)
TOO_WIDE = FindErrorQuestionData(
    parse("(1,200 + 3,400 + 5,600 + 7,800 + 9,100 + 2,300 + 8,700) * 12"),
    (parse("14,400 + 3,400 + 5,600 + 7,800 + 9,100 + 2,300 + 8,700"), Number(51_300)),
    True,
    ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 12, True))),
    corrected=(
        parse(
            "14,400 + 3,400 * 12 + 5,600 * 12 + 7,800 * 12 + 9,100 * 12 + 2,300 * 12 + 8,700 * 12"
        ),
        parse("(4,600 + 5,600 + 7,800 + 9,100 + 2,300 + 8,700) * 12"),
    ),
)

WORKING = ValueQuestionData(parse("(35 + 2) - 38 ÷ [10 ÷ (35 ÷ 7)]"), True, 18)
EQUATIONS = HasValueQuestionData(
    (
        parse("34[(6 * 2) ÷ 6]"),
        parse("[10(7 - 4)] ÷ 2"),
        parse("6 * [(8 + 41) - 21]"),
        parse("[7 * (2 + 11)] + 43"),
    ),
    68,
    True,
    True,
    parse("34[(6 * 2) ÷ 6]"),
)
ONE_LINE = StepBlankQuestionData(
    parse("[(45.25 + 12.75) ÷ 29] * (17.5 - 9.5) + 26"),
    True,
    parse("[58 ÷ 29] * (17.5 - 9.5) + 26"),
    (0, 0, 0),
    58,
)
WIDER_WITH_ANSWER = StepBlankQuestionData(
    parse("[(45.25 + 12.75) ÷ 29] * (17.5 - 9.5) + 126"),
    True,
    parse("[58 ÷ 29] * (17.5 - 9.5) + 126"),
    (0, 0, 0),
    58,
)

# Expressions a line would otherwise end inside: the corrected step's at a sign, and between a
# group and the number beside it; and a choice's at a sign, and in a mixed number. The fourth
# question's first version is wider than the line, so it breaks. Then working, which breaks only
# before an =; equations, each on one line; an equation that fits beside its answer; and one that
# fits a line only without it, which breaks before its =, not after the answer.
UNBROKEN: list[OrderOfOperationsQuestion] = [
    Question(AFTER_FACTORS, FreeResponse()),
    Question(NO_SIGN, FreeResponse()),
    Question(
        MIXED_NUMBER,
        MultipleChoice(
            (
                ErrorChoice(
                    2,
                    BothReasons(
                        WholeGroup(GroupName.BRACKETS, Then(ADD, 9, False)),
                        Order(Pair(2, MULTIPLY, 31), Then(ADD, 42, False)),
                    ),
                ),
                MIXED_NUMBER.answer,
                ErrorChoice(
                    1, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, Fraction(15, 2), False))
                ),
                ErrorChoice(3, PairValue(Pair(269, SUBTRACT, Fraction(13, 2)), Fraction(525, 2))),
            ),
            frozenset({1}),
        ),
    ),
    Question(TOO_WIDE, FreeResponse()),
    Question(WORKING, FreeResponse()),
    Question(EQUATIONS, FreeResponse()),
    Question(ONE_LINE, FreeResponse()),
    Question(WIDER_WITH_ANSWER, FreeResponse()),
]


# Expressions with stacked fractions, too wide for a row, so one under another, unwrapped
LONG_FRACTION_CHOICES: list[OrderOfOperationsQuestion] = [
    Question(
        NextStepQuestionData(parse("6[2 + (2/3 * 11)] + 39"), True, (parse("6[2 + 22/3] + 39"),)),
        MultipleChoice(
            (
                parse("6[2 + 22/3] + 39"),
                parse("12 + (2/3 * 11) + 39"),
                parse("6[2 + 2/3] * 50"),
                parse("6[8/3 * 11] + 39"),
            ),
            frozenset({0}),
        ),
    ),
]


EXPECTED = GOLDENS / "order_of_operations_worksheet_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key", "title", "label"),
    [
        ("written", WRITTEN, None, False, "Order of Operations", "Sheet A"),
        ("written_answer_key", WRITTEN, None, True, "Order of Operations", "Sheet A"),
        ("choices_answer_key", CHOICES, None, True, "Order of Operations", "Sheet A"),
        ("last_choices_answer_key", LAST_CHOICES, None, True, "Order of Operations", "Sheet A"),
        ("brackets_answer_key", BRACKETS, None, True, "Order of Operations", "Sheet A"),
        ("find_error_answer_key", FIND_ERRORS, None, True, "Order of Operations", "Sheet A"),
        ("two_errors_answer_key", TWO_ERRORS, None, True, "Order of Operations", "Sheet A"),
        ("unbroken_answer_key", UNBROKEN, None, True, "Order of Operations", "Sheet A"),
        (
            "long_fraction_choices",
            LONG_FRACTION_CHOICES,
            None,
            False,
            "Order of Operations",
            "Sheet A",
        ),
        ("tiles_answer_key", TILES, REAL_CASE_SLOTS, True, "Order of Operations", "Sheet A"),
        ("wide_steps", WIDE_STEPS, REAL_CASE_SLOTS, False, "Order of Operations", "Sheet A"),
        (
            "boxes_beside_brackets",
            BOXES_BESIDE_BRACKETS,
            REAL_CASE_SLOTS[:6],
            False,
            "Order of Operations",
            "Sheet A",
        ),
        ("other_title_and_label", WRITTEN[:2], None, False, "Simplify", "Day 2"),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[OrderOfOperationsQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``order_of_operations_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, the expressions and steps under it, its
    lettered choices and their layout, the expressions to circle, its answer lines, the answer
    bank and pattern, the answer key, the page breaks, and the title and label.
    """
    actual = pdf_text(render_order_of_operations(questions, slot_of, answer_key, title, label))

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


def test_a_tiles_sheet_asks_only_tiles_forms() -> None:
    """A tiles sheet refuses a question with no tiles form, or a lettered one."""
    refused = r"A self-check tiles sheet asks only written tiles forms\."
    with pytest.raises(ValueError, match=refused):
        render_order_of_operations(CHOICES[:1], REAL_CASE_SLOTS[:1], False, "Order", "A")
