"""
Tests for what an order of operations question shows: its question, the lines under it, its
options' wording, the answer key's entry and the tile answer. Most questions are exams'.
"""

from decimal import Decimal
from fractions import Fraction

import pytest

from core.arithmetic_expressions.data import Calculation, Grouping, Number
from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.order_of_operations.data import (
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
from core.order_of_operations.representation import (
    Option,
    OrderOfOperationsQuestionData,
    TileQuestionData,
    circled,
    option_pieces,
    order_of_operations_tile_question,
    question,
    shown_lines,
    solution,
    tile_answer,
)
from core.question import BLANK
from core.self_check_tiles import TileQuestion
from core.written_numbers import inline
from tests.data import MINUS, TIMES

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
SHOWN_28 = tuple(
    parse(text) for text in ("35 * 8", "28 + 7 * 8", "35 * 12 - 4", "28 + 56", "28 + 84 - 4")
)
EXPRESSIONS_24 = tuple(
    parse(text) for text in ("(36 - 3) * 4", "2 * (8 + 4)", "96 ÷ (12 - 8)", "(40 + 8) ÷ 2")
)
EXPRESSIONS_24_TEXT = [
    f"(36 {MINUS} 3) {TIMES} 4",
    f"2 {TIMES} (8 + 4)",
    f"96 ÷ (12 {MINUS} 8)",
    "(40 + 8) ÷ 2",
]
EXPRESSIONS_24_VALUES = "; ".join(
    f"{text} = {each}" for text, each in zip(EXPRESSIONS_24_TEXT, (132, 24, 24, 24), strict=True)
)
ERROR_STEPS = (parse("60 ÷ 6[2 + 8]"), parse("60 ÷ 12 + 8"), parse("5 + 8"), Number(13))

VALUE = ValueQuestionData(parse("[45 - (6 + 3)] * 27"), True, 972)
NEXT_STEP = NextStepQuestionData(parse("28 + 7 * (12 - 4)"), True, (parse("28 + 7 * 8"),))
TWO_STEPS = NextStepQuestionData(
    parse("28 + 7 * (12 - 4)"), True, (parse("28 + 7 * 8"), parse("28 + 56")), SHOWN_28
)
STEP_BLANK = StepBlankQuestionData(parse("28 + 7 * (12 - 4)"), True, parse("28 + 56"), (1,), 56)
DOES_NOT = HasValueQuestionData(EXPRESSIONS_24, 24, False, True, EXPRESSIONS_24[0])
VALUE_COUNT = ValueCountQuestionData(EXPRESSIONS_24, 24, True, 3)
FIRST = FirstOperationQuestionData(
    parse("40 ÷ (5 + 3) * 8 + 1"), True, FirstChoice(Pair(5, ADD, 3), Why.IN_PARENTHESES)
)
FIRST_RESULT = FirstResultQuestionData(parse("10 ÷ 5 + 4(72 - 6)"), True, Pair(72, SUBTRACT, 6), 66)
INDICATE = ParenthesesQuestionData(
    parse("10 ÷ 5 + 4(72 - 6)"), True, Order(Pair(72, SUBTRACT, 6), Then(MULTIPLY, 4, False))
)
STATEMENT = ParenthesesQuestionData(parse("3 * (8 + 2) ÷ 2"), True, Timing(Pair(8, ADD, 2), True))
BRACKETS_ANSWER = Order(NumberAndGroup(45, SUBTRACT, Pair(6, ADD, 3)), Then(MULTIPLY, 27, True))
IN_WORDS = BracketsQuestionData(parse("[45 - (6 + 3)] * 27"), True, BRACKETS_ANSWER)
IN_SYMBOLS = BracketsQuestionData(parse("[45 - (6 + 3)] * 27"), True, BRACKETS_ANSWER, symbols=True)
# the group with a group inside in parentheses too
OUTER_IN_WORDS = BracketsQuestionData(parse("[45 - (6 + 3)] * 27"), False, BRACKETS_ANSWER)
OUTER_IN_SYMBOLS = BracketsQuestionData(
    parse("[45 - (6 + 3)] * 27"), False, BRACKETS_ANSWER, symbols=True
)
FIND_ERROR = FindErrorQuestionData(
    parse("60 ÷ 6[(1 * 2) + (4 * 2)]"),
    ERROR_STEPS,
    True,
    ErrorChoice(2, WholeGroup(GroupName.BRACKETS, Then(MULTIPLY, 6, False))),
    corrected=(parse("60 ÷ 6(10)"),),
    sign_before_implied=True,
)


@pytest.mark.parametrize(
    ("data", "expected_written", "expected_choices"),
    [
        (VALUE, "What is the value of this expression?", "What is the value of this expression?"),
        (
            NEXT_STEP,
            "Write the expression after the next step.",
            "Which expression is equivalent to the expression shown?",
        ),
        (
            TWO_STEPS,
            "Circle the two expressions that are equivalent to the expression shown.",
            "Which expressions are equivalent to the expression shown? Select TWO correct answers.",
        ),
        (STEP_BLANK, "What number goes in the box?", "What number goes in the box?"),
        (
            DOES_NOT,
            "Circle the expression that does NOT have a value of 24.",
            "Which expression does NOT have a value of 24?",
        ),
        (
            HasValueQuestionData(EXPRESSIONS_24, Fraction(41, 4), True, True, EXPRESSIONS_24[1]),
            "Circle the expression that has a value of 10 1/4.",
            "Which expression has a value of 10 1/4?",
        ),
        (
            VALUE_COUNT,
            "How many of these expressions have a value of 24?",
            "How many of these expressions have a value of 24?",
        ),
        (
            FIRST,
            "Which operation should be performed first when simplifying this expression? "
            "Explain why.",
            "Which operation should be performed first when simplifying this expression?",
        ),
        (
            FIRST_RESULT,
            "What number does the first operation give?",
            "What number does the first operation give?",
        ),
        (
            INDICATE,
            "What do the parentheses tell you to do in this expression?",
            "What do these parentheses indicate in the expression?",
        ),
        (
            STATEMENT,
            "What do the parentheses tell you to do in this expression?",
            "Which statement is true about the parentheses in this expression?",
        ),
        (
            IN_WORDS,
            "What do the brackets tell you to do in this expression?",
            "What do the brackets indicate in the expression?",
        ),
        (
            OUTER_IN_WORDS,
            "What do the outer parentheses tell you to do in this expression?",
            "What do the outer parentheses indicate in the expression?",
        ),
        (
            FIND_ERROR,
            "An expression is incorrectly simplified as shown. In which step does the error "
            "first appear? Explain the error.",
            "An expression is incorrectly simplified as shown. In which step does the error "
            "first appear?",
        ),
    ],
)
def test_question(
    data: OrderOfOperationsQuestionData, expected_written: str, expected_choices: str
) -> None:
    """The question, as exams word it where they ask it, written and with lettered choices."""
    assert (question(data, choices=False), question(data, choices=True)) == (
        expected_written,
        expected_choices,
    )


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (VALUE, [f"[45 {MINUS} (6 + 3)] {TIMES} 27"]),
        # a group with a group inside, all in parentheses
        (
            ValueQuestionData(parse("[45 - (6 + 3)] * 27"), False, 972),
            [f"(45 {MINUS} (6 + 3)) {TIMES} 27"],
        ),
        (IN_WORDS, [f"[45 {MINUS} (6 + 3)] {TIMES} 27"]),
        (OUTER_IN_WORDS, [f"(45 {MINUS} (6 + 3)) {TIMES} 27"]),
        (STEP_BLANK, [f"28 + 7 {TIMES} (12 {MINUS} 4) = 28 + {BLANK}"]),
        (
            FIND_ERROR,
            [
                f"Given: 60 ÷ 6[(1 {TIMES} 2) + (4 {TIMES} 2)]",
                "Step 1: 60 ÷ 6[2 + 8]",
                "Step 2: 60 ÷ 12 + 8",
                "Step 3: 5 + 8",
                "Step 4: 13",
            ],
        ),
        # the expressions to choose from aren't shown above them
        (DOES_NOT, []),
    ],
)
def test_shown_lines(data: OrderOfOperationsQuestionData, expected: list[str]) -> None:
    """The lines drawn under the question, written inline."""
    assert [inline(line) for line in shown_lines(data)] == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        # five to circle two of, when written; lettered, they're the options
        (
            TWO_STEPS,
            False,
            [
                f"35 {TIMES} 8",
                f"28 + 7 {TIMES} 8",
                f"35 {TIMES} 12 {MINUS} 4",
                "28 + 56",
                f"28 + 84 {MINUS} 4",
            ],
        ),
        (TWO_STEPS, True, []),
        (
            DOES_NOT,
            False,
            EXPRESSIONS_24_TEXT,
        ),
        # four to count, always
        (
            VALUE_COUNT,
            False,
            EXPRESSIONS_24_TEXT,
        ),
        (VALUE, False, []),
    ],
)
def test_circled(data: OrderOfOperationsQuestionData, choices: bool, expected: list[str]) -> None:
    """The expressions drawn without letters, to circle or count."""
    assert [inline(each) for each in circled(data, choices)] == expected


@pytest.mark.parametrize(
    ("data", "option", "expected"),
    [
        (VALUE, 1134, "1,134"),
        (VALUE, Decimal("8.4"), "8.4"),
        (VALUE, Fraction(41, 4), "10 1/4"),
        (NEXT_STEP, parse("28 + 84 - 4"), f"28 + 84 {MINUS} 4"),
        # an exam item's four choices
        (
            FIRST,
            FirstChoice(Pair(5, ADD, 3), Why.IN_PARENTHESES),
            "5 + 3, because the operation in the parentheses should be performed first",
        ),
        (
            FIRST,
            FirstChoice(Pair(40, DIVIDE, 5), Why.LEFT_TO_RIGHT),
            "40 ÷ 5, because it is the first operation when reading left to right",
        ),
        (
            FIRST,
            FirstChoice(Pair(3, MULTIPLY, 8), Why.BEFORE, ADD),
            f"3 {TIMES} 8, because multiplication should be performed before addition",
        ),
        (
            FIRST,
            FirstChoice(Pair(8, ADD, 1), Why.RIGHT_TO_LEFT),
            "8 + 1, because it is the first operation when reading right to left",
        ),
        (
            FIRST,
            FirstChoice(Pair(3, MULTIPLY, 4), Why.MULTIPLYING_FIRST),
            f"3 {TIMES} 4, because multiplication and division should be performed before "
            "addition and subtraction",
        ),
        (
            FIRST,
            FirstChoice(Pair(6, SUBTRACT, 3), Why.IN_BRACKETS),
            f"6 {MINUS} 3, because the operation in the brackets should be performed first",
        ),
        # an exam item's four choices, "together" left out of the last
        (
            INDICATE,
            Order(Pair(72, SUBTRACT, 6), Then(MULTIPLY, 4, False)),
            "Subtract 6 from 72 before multiplying by 4",
        ),
        (
            INDICATE,
            Order(Pair(10, DIVIDE, 5), Then(ADD, 4, True)),
            "Divide 10 by 5 before adding 4",
        ),
        (
            INDICATE,
            Order(Pair(4, MULTIPLY, 72), Then(SUBTRACT, 6, True)),
            "Multiply 4 by 72 before subtracting 6",
        ),
        (
            INDICATE,
            Order(Pair(5, ADD, 4), Pair(72, SUBTRACT, 6)),
            "Add 5 and 4 before subtracting 6 from 72",
        ),
        # the first result on the right of a subtraction or division
        (
            INDICATE,
            Order(Pair(8, ADD, 2), Then(SUBTRACT, 72, False)),
            "Add 8 and 2 before subtracting the sum from 72",
        ),
        (
            INDICATE,
            Order(Pair(5, ADD, 3), Then(DIVIDE, 40, False)),
            "Add 5 and 3 before dividing 40 by the sum",
        ),
        (
            INDICATE,
            Order(Pair(8, ADD, 2), Then(DIVIDE, 2, True)),
            "Add 8 and 2 before dividing by 2",
        ),
        # the first result named where it could go unsaid, on either side of each operation
        (
            INDICATE,
            Order(Pair(10, DIVIDE, 5), Then(ADD, 4, True, names_result=True)),
            "Divide 10 by 5 before adding 4 to the quotient",
        ),
        (
            INDICATE,
            Order(Pair(4, MULTIPLY, 72), Then(SUBTRACT, 6, True, names_result=True)),
            "Multiply 4 by 72 before subtracting 6 from the product",
        ),
        (
            INDICATE,
            Order(Pair(5, ADD, 4), Then(MULTIPLY, 72, True, names_result=True)),
            "Add 5 and 4 before multiplying the sum by 72",
        ),
        (
            INDICATE,
            Order(Pair(8, ADD, 2), Then(DIVIDE, 2, True, names_result=True)),
            "Add 8 and 2 before dividing the sum by 2",
        ),
        (
            INDICATE,
            Order(Pair(72, SUBTRACT, 6), Then(ADD, 4, False, names_result=True)),
            "Subtract 6 from 72 before adding 4 to the difference",
        ),
        (
            INDICATE,
            Order(Pair(72, SUBTRACT, 6), Then(MULTIPLY, 4, False, names_result=True)),
            "Subtract 6 from 72 before multiplying 4 by the difference",
        ),
        # what the brackets indicate in words: the group inside on the right of each operation,
        # its result "the result", since "the sum" could be either sum
        (
            IN_WORDS,
            BRACKETS_ANSWER,
            "Subtract the sum of 6 and 3 from 45 before multiplying by 27",
        ),
        (
            IN_WORDS,
            Order(
                NumberAndGroup(45, SUBTRACT, Pair(6, ADD, 3)),
                Then(MULTIPLY, 27, True, names_result=True),
            ),
            "Subtract the sum of 6 and 3 from 45 before multiplying the result by 27",
        ),
        (
            IN_WORDS,
            Order(NumberAndGroup(4, ADD, Pair(5, MULTIPLY, 2)), Then(DIVIDE, 7, True)),
            "Add 4 to the product of 5 and 2 before dividing by 7",
        ),
        (
            IN_WORDS,
            Order(
                NumberAndGroup(5, MULTIPLY, Pair(20, SUBTRACT, 6)),
                Then(ADD, 2, True, names_result=True),
            ),
            "Multiply 5 by the difference of 20 and 6 before adding 2 to the result",
        ),
        (
            IN_WORDS,
            Order(NumberAndGroup(60, DIVIDE, Pair(12, DIVIDE, 3)), Then(SUBTRACT, 4, True)),
            "Divide 60 by the quotient of 12 and 3 before subtracting 4",
        ),
        # and on the left
        (
            IN_WORDS,
            Order(NumberAndGroup(Pair(20, SUBTRACT, 6), ADD, 2), Then(MULTIPLY, 5, False)),
            "Add 2 to the difference of 20 and 6 before multiplying by 5",
        ),
        (
            IN_WORDS,
            Order(NumberAndGroup(Pair(2, MULTIPLY, 5), SUBTRACT, 4), Then(DIVIDE, 60, False)),
            "Subtract 4 from the product of 2 and 5 before dividing 60 by the result",
        ),
        (
            IN_WORDS,
            Order(NumberAndGroup(Pair(6, ADD, 3), MULTIPLY, 27), Then(SUBTRACT, 45, False)),
            "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
        ),
        (
            IN_WORDS,
            Order(
                NumberAndGroup(Pair(12, DIVIDE, 3), DIVIDE, 2),
                Then(MULTIPLY, 5, False, names_result=True),
            ),
            "Divide the quotient of 12 and 3 by 2 before multiplying 5 by the result",
        ),
        # the group inside second
        (
            IN_WORDS,
            Order(Pair(45, MULTIPLY, 27), Then(SUBTRACT, Pair(6, ADD, 3), True)),
            "Multiply 45 by 27 before subtracting the sum of 6 and 3",
        ),
        (
            IN_WORDS,
            Order(Pair(45, MULTIPLY, 27), Then(SUBTRACT, Pair(6, ADD, 3), True, names_result=True)),
            "Multiply 45 by 27 before subtracting the sum of 6 and 3 from the product",
        ),
        (
            IN_WORDS,
            Order(Pair(5, ADD, 4), Then(DIVIDE, Pair(20, MULTIPLY, 9), False)),
            "Add 5 and 4 before dividing the product of 20 and 9 by the sum",
        ),
        (
            IN_WORDS,
            Order(Pair(27, ADD, 8), NumberAndGroup(45, SUBTRACT, Pair(6, ADD, 3))),
            "Add 27 and 8 before subtracting the sum of 6 and 3 from 45",
        ),
        # two results with the same name, so the first is "the result"
        (
            IN_WORDS,
            Order(
                Pair(45, MULTIPLY, 27),
                Then(SUBTRACT, Pair(6, MULTIPLY, 3), True, names_result=True),
            ),
            "Multiply 45 by 27 before subtracting the product of 6 and 3 from the result",
        ),
        (
            IN_WORDS,
            Order(Pair(45, MULTIPLY, 27), Then(SUBTRACT, Pair(6, MULTIPLY, 3), True)),
            "Multiply 45 by 27 before subtracting the product of 6 and 3",
        ),
        (
            IN_WORDS,
            Order(Pair(5, ADD, 4), Then(DIVIDE, Pair(20, ADD, 7), False)),
            "Add 5 and 4 before dividing the sum of 20 and 7 by the result",
        ),
        # in symbols, the group inside on the right and left, and each operation
        (
            IN_SYMBOLS,
            BRACKETS_ANSWER,
            f"The brackets indicate that 45 {MINUS} (6 + 3) should be solved before multiplying "
            "by 27.",
        ),
        (
            IN_SYMBOLS,
            Order(
                NumberAndGroup(45, SUBTRACT, Pair(6, ADD, 3)),
                Then(MULTIPLY, 27, True, names_result=True),
            ),
            f"The brackets indicate that 45 {MINUS} (6 + 3) should be solved before multiplying "
            "the result by 27.",
        ),
        (
            IN_SYMBOLS,
            Order(NumberAndGroup(Pair(6, ADD, 3), MULTIPLY, 27), Then(SUBTRACT, 45, False)),
            f"The brackets indicate that (6 + 3) {TIMES} 27 should be solved before subtracting "
            "the result from 45.",
        ),
        (
            IN_SYMBOLS,
            Order(NumberAndGroup(60, DIVIDE, Pair(12, DIVIDE, 3)), Then(SUBTRACT, 4, True)),
            "The brackets indicate that 60 ÷ (12 ÷ 3) should be solved before subtracting 4.",
        ),
        (
            IN_SYMBOLS,
            Order(
                NumberAndGroup(Pair(Decimal("7.5"), SUBTRACT, Fraction(1, 4)), ADD, 2),
                Then(DIVIDE, 60, False),
            ),
            f"The brackets indicate that (7.5 {MINUS} 1/4) + 2 should be solved before dividing "
            "60 by the result.",
        ),
        (
            IN_SYMBOLS,
            Order(Pair(6, ADD, 3), Then(SUBTRACT, 45, False)),
            "The brackets indicate that 6 + 3 should be solved before subtracting the sum from 45.",
        ),
        (
            IN_SYMBOLS,
            Order(
                Pair(45, MULTIPLY, 27),
                Then(SUBTRACT, Pair(6, MULTIPLY, 3), True, names_result=True),
            ),
            f"The brackets indicate that 45 {TIMES} 27 should be solved before subtracting the "
            "product of 6 and 3 from the result.",
        ),
        (
            IN_SYMBOLS,
            Order(Pair(27, ADD, 8), NumberAndGroup(45, SUBTRACT, Pair(6, ADD, 3))),
            f"The brackets indicate that 27 + 8 should be solved before 45 {MINUS} (6 + 3).",
        ),
        (
            OUTER_IN_SYMBOLS,
            BRACKETS_ANSWER,
            f"The outer parentheses indicate that 45 {MINUS} (6 + 3) should be solved before "
            "multiplying by 27.",
        ),
        (IN_WORDS, "None of these", "None of these"),
        (
            STATEMENT,
            Timing(Pair(8, ADD, 2), True),
            "The parentheses indicate that 8 + 2 should be solved first.",
        ),
        (
            STATEMENT,
            Timing(Pair(2, DIVIDE, 2), False),
            "The parentheses indicate that 2 ÷ 2 should be solved last.",
        ),
        # what the whole of a group is multiplied by, on either side
        (
            FIND_ERROR,
            ErrorChoice(2, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 39, True))),
            "Step 2, because the whole expression in the parentheses needs to be multiplied by 39",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.BRACKETS, Then(MULTIPLY, Decimal("2.5"), False))),
            "Step 1, because the whole expression in the brackets needs to be multiplied by 2.5",
        ),
        # divided by a number, and a number divided by it, where a group inside a group is in
        # parentheses too
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.OUTER_PARENTHESES, Then(DIVIDE, 4, True))),
            "Step 1, because the whole expression in the outer parentheses needs to be divided by "
            "4",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.INNER_PARENTHESES, Then(DIVIDE, 36, False))),
            "Step 1, because 36 needs to be divided by the whole expression in the inner "
            "parentheses",
        ),
        # subtracted from two numbers, in words, and a number subtracted from it
        (
            FIND_ERROR,
            ErrorChoice(
                1, WholeGroup(GroupName.PARENTHESES, Then(SUBTRACT, Pair(14, ADD, 3), False))
            ),
            "Step 1, because the whole expression in the parentheses needs to be subtracted from "
            "the sum of 14 and 3",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(SUBTRACT, 3, True))),
            "Step 1, because 3 needs to be subtracted from the whole expression in the parentheses",
        ),
        # added, on either side
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(ADD, 5, False))),
            "Step 1, because the whole expression in the parentheses needs to be added to 5",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, WholeGroup(GroupName.PARENTHESES, Then(ADD, 5, True))),
            "Step 1, because the whole expression in the parentheses needs to be added to 5",
        ),
        # what's done next with the result: another thing, the same thing, and three things
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(MULTIPLY, 2, False),
                    later=(Then(SUBTRACT, 900, False),),
                ),
            ),
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2 "
            "and subtracted from 900",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(MULTIPLY, 14, True),
                    later=(Then(MULTIPLY, 8, True),),
                ),
            ),
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 14 "
            "and by 8",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.BRACKETS,
                    Then(MULTIPLY, 7, False),
                    later=(Then(DIVIDE, 2, True), Then(SUBTRACT, 38, False)),
                ),
            ),
            "Step 1, because the whole expression in the brackets needs to be multiplied by 7, "
            "divided by 2, and subtracted from 38",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(MULTIPLY, 19, True),
                    later=(Then(MULTIPLY, 3, True), Then(MULTIPLY, 8, True)),
                ),
            ),
            "Step 1, because the whole expression in the parentheses needs to be multiplied by "
            "19, by 3, and by 8",
        ),
        # a number divided by the group, or by the result, then multiplied, and so on
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(DIVIDE, 36, False),
                    later=(Then(MULTIPLY, 2, True),),
                ),
            ),
            "Step 1, because 36 needs to be divided by the whole expression in the parentheses "
            "and then multiplied by 2",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(DIVIDE, 36, False),
                    later=(Then(DIVIDE, 2, True),),
                ),
            ),
            "Step 1, because 36 needs to be divided by the whole expression in the parentheses "
            "and then divided by 2",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(DIVIDE, 36, False),
                    later=(Then(MULTIPLY, 2, True), Then(SUBTRACT, 50, False)),
                ),
            ),
            "Step 1, because 36 needs to be divided by the whole expression in the parentheses, "
            "then multiplied by 2, and then subtracted from 50",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(MULTIPLY, 2, False),
                    later=(Then(DIVIDE, 48, False),),
                ),
            ),
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2, "
            "and 48 needs to be divided by the result",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.PARENTHESES,
                    Then(MULTIPLY, 2, False),
                    later=(Then(DIVIDE, 48, False), Then(MULTIPLY, 3, True)),
                ),
            ),
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2, "
            "and 48 needs to be divided by the result and then multiplied by 3",
        ),
        # a number subtracted from the result
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                WholeGroup(
                    GroupName.INNER_PARENTHESES,
                    Then(MULTIPLY, Decimal("12.5"), False),
                    later=(Then(SUBTRACT, 25, True),),
                ),
            ),
            "Step 1, because the whole expression in the inner parentheses needs to be multiplied "
            "by 12.5, and 25 needs to be subtracted from the result",
        ),
        # two reasons: an order and a group, then two groups, one inside the other
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                BothReasons(
                    Order(NumberAndGroup(7, MULTIPLY, Pair(12, SUBTRACT, 4)), Then(ADD, 28, False)),
                    WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 7, False)),
                ),
            ),
            f"Step 1, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28, and "
            "the whole expression in the parentheses needs to be multiplied by 7",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                BothReasons(
                    WholeGroup(GroupName.BRACKETS, Then(SUBTRACT, 100, False)),
                    WholeGroup(GroupName.PARENTHESES, Then(SUBTRACT, 4, False)),
                ),
            ),
            "Step 1, because the whole expression in the brackets needs to be subtracted from 100, "
            "and the whole expression in the parentheses needs to be subtracted from 4",
        ),
        # two groups in the same symbols, each named by what's in it, without its symbols
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                BothReasons(
                    WholeGroup(
                        GroupName.PARENTHESES,
                        Then(MULTIPLY, Pair(2, ADD, 7), True),
                        expression=Calculation(
                            SUBTRACT, Number(25), Number(10), Grouping.PARENTHESES
                        ),
                    ),
                    WholeGroup(
                        GroupName.PARENTHESES,
                        Then(MULTIPLY, Pair(25, SUBTRACT, 10), False),
                        expression=Calculation(ADD, Number(2), Number(7), Grouping.PARENTHESES),
                    ),
                ),
            ),
            f"Step 1, because the whole expression 25 {MINUS} 10 needs to be multiplied by the sum "
            "of 2 and 7, and the whole expression 2 + 7 needs to be multiplied by the difference "
            "of 25 and 10",
        ),
        # an operation before another, on either side of it
        (
            FIND_ERROR,
            ErrorChoice(1, Order(Pair(4, MULTIPLY, 6), Then(ADD, 3, False))),
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3",
        ),
        (
            FIND_ERROR,
            ErrorChoice(3, Order(Pair(60, DIVIDE, 12), Then(SUBTRACT, 1, True))),
            "Step 3, because 60 ÷ 12 should be simplified before subtracting 1",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, Order(Pair(5, MULTIPLY, 2), Then(SUBTRACT, 14, False))),
            f"Step 1, because 5 {TIMES} 2 should be simplified before subtracting the product "
            "from 14",
        ),
        # on a group, in the symbols the line writes
        (
            FIND_ERROR,
            ErrorChoice(
                2,
                Order(
                    NumberAndGroup(3, MULTIPLY, Pair(45, SUBTRACT, 9), Grouping.BRACKETS),
                    Then(ADD, 28, False),
                ),
            ),
            f"Step 2, because 3 {TIMES} [45 {MINUS} 9] should be simplified before adding 28",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                1,
                Order(NumberAndGroup(7, MULTIPLY, Pair(12, SUBTRACT, 4)), Then(ADD, 28, False)),
            ),
            f"Step 1, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28",
        ),
        # a multiplication without its sign: two numbers, and a group on either side
        (
            FIND_ERROR,
            ErrorChoice(3, Order(Pair(4, MULTIPLY, 2, implied=True), Then(DIVIDE, 60, False))),
            "Step 3, because 4(2) should be simplified before dividing 60 by the product",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                2,
                Order(
                    NumberAndGroup(3, MULTIPLY, Pair(49, SUBTRACT, 41), implied=True),
                    Then(SUBTRACT, 27, False),
                ),
            ),
            f"Step 2, because 3(49 {MINUS} 41) should be simplified before subtracting the result "
            "from 27",
        ),
        (
            FIND_ERROR,
            ErrorChoice(
                2,
                Order(
                    NumberAndGroup(Pair(2, ADD, 10), MULTIPLY, 39, implied=True),
                    Then(ADD, 19, True),
                ),
            ),
            "Step 2, because (2 + 10)39 should be simplified before adding 19",
        ),
        (
            FIND_ERROR,
            ErrorChoice(4, PairValue(Pair(8, MULTIPLY, 2, implied=True), 17)),
            "Step 4, because 8(2) = 17",
        ),
        # what two numbers come to
        (
            FIND_ERROR,
            ErrorChoice(3, PairValue(Pair(5, ADD, Decimal("1.2")), Decimal("6.2"))),
            "Step 3, because 5 + 1.2 = 6.2",
        ),
        (
            FIND_ERROR,
            ErrorChoice(1, PairValue(Pair(Fraction(1, 4), ADD, 10), Fraction(41, 4))),
            "Step 1, because 1/4 + 10 = 10 1/4",
        ),
        # a written last choice, as it is
        (FIND_ERROR, "None of these", "None of these"),
        (STATEMENT, "None of them have this value", "None of them have this value"),
    ],
)
def test_option(data: OrderOfOperationsQuestionData, option: Option, expected: str) -> None:
    """A lettered choice as written."""
    assert inline(option_pieces(data, option)) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            VALUE,
            f"972: [45 {MINUS} (6 + 3)] {TIMES} 27 = [45 {MINUS} 9] {TIMES} 27 = 36 {TIMES} 27 "
            "= 972",
        ),
        (
            NextStepQuestionData(
                parse("[27 - (1.1 * 3)] * (5 + 1.2)"),
                True,
                (parse("[27 - 3.3] * (5 + 1.2)"), parse("[27 - 3.3] * 6.2")),
            ),
            f"[27 {MINUS} 3.3] {TIMES} (5 + 1.2), or [27 {MINUS} 3.3] {TIMES} 6.2",
        ),
        (TWO_STEPS, f"28 + 7 {TIMES} 8 and 28 + 56"),
        (STEP_BLANK, f"56: 28 + 7 {TIMES} (12 {MINUS} 4) = 28 + 56"),
        (
            DOES_NOT,
            f"(36 {MINUS} 3) {TIMES} 4. {EXPRESSIONS_24_VALUES}",
        ),
        (
            VALUE_COUNT,
            f"3: {EXPRESSIONS_24_VALUES}",
        ),
        (FIRST, "5 + 3, because the operation in the parentheses should be performed first"),
        (FIRST_RESULT, f"66: 72 {MINUS} 6 = 66"),
        (INDICATE, "Subtract 6 from 72 before multiplying by 4"),
        (STATEMENT, "The parentheses indicate that 8 + 2 should be solved first."),
        (IN_WORDS, "Subtract the sum of 6 and 3 from 45 before multiplying by 27"),
        (OUTER_IN_WORDS, "Subtract the sum of 6 and 3 from 45 before multiplying by 27"),
        (
            IN_SYMBOLS,
            f"The brackets indicate that 45 {MINUS} (6 + 3) should be solved before multiplying "
            "by 27.",
        ),
        # the right step written as the question writes it
        (
            FIND_ERROR,
            "Step 2, because the whole expression in the brackets needs to be multiplied by 6. "
            "Step 2 should be 60 ÷ 6(10).",
        ),
        # an error in the last step: the value
        (
            FindErrorQuestionData(
                parse("(9 - 6) + 4 * 6"),
                (parse("3 + 4 * 6"), Number(42)),
                True,
                ErrorChoice(2, Order(Pair(4, MULTIPLY, 6), Then(ADD, 3, False))),
                corrected=(Number(27),),
            ),
            f"Step 2, because 4 {TIMES} 6 should be simplified before adding 3. Step 2 should be "
            "27.",
        ),
        # two right lines: each term multiplied, or the group worked
        (
            FindErrorQuestionData(
                parse("(2 + 25 ÷ 5 * 2)39 + 19"),
                (parse("(2 + 5 * 2)39 + 19"), parse("78 + 5 * 2 + 19"), Number(107)),
                True,
                ErrorChoice(2, WholeGroup(GroupName.PARENTHESES, Then(MULTIPLY, 39, True))),
                corrected=(parse("78 + 5 * 2 * 39 + 19"), parse("(2 + 10)39 + 19")),
            ),
            "Step 2, because the whole expression in the parentheses needs to be multiplied by "
            f"39. Step 2 should be 78 + 5 {TIMES} 2 {TIMES} 39 + 19, or (2 + 10)39 + 19.",
        ),
    ],
)
def test_solution(data: OrderOfOperationsQuestionData, expected: str) -> None:
    """The answer key's entry: the answer, with the working that shows it where it helps."""
    assert solution(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (VALUE, "972"),
        (ValueQuestionData(parse("1/4 + (2 * 5)"), True, Fraction(41, 4)), "10 1/4"),
        (STEP_BLANK, "56"),
        (VALUE_COUNT, "3"),
        (ValueCountQuestionData(EXPRESSIONS_24, 25, True, 0), "0"),
        (FIRST_RESULT, "66"),
    ],
)
def test_tile_answer(data: OrderOfOperationsQuestionData, expected: str) -> None:
    """The answer as the self-check tiles bank shows it."""
    assert tile_answer(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            VALUE_COUNT,
            TileQuestion(
                prompt="How many of these expressions have a value of 24?",
                answer="3",
                solution=f"3: {EXPRESSIONS_24_VALUES}",
            ),
        ),
        (
            FIRST_RESULT,
            TileQuestion(
                prompt="What number does the first operation give?",
                answer="66",
                solution=f"66: 72 {MINUS} 6 = 66",
            ),
        ),
    ],
)
def test_tile_question(data: TileQuestionData, expected: TileQuestion) -> None:
    """A tiles form as the tiles sheet asks it: its question, its answer and the key's entry."""
    assert order_of_operations_tile_question(data) == expected


def test_a_question_without_a_tiles_form_has_no_tile_answer() -> None:
    """Only a tiles form's answer goes in the bank."""
    with pytest.raises(ValueError, match=r"Only a tiles form's answer is in the bank\."):
        tile_answer(FIRST)
