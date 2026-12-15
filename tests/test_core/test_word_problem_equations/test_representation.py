"""
Tests for what an equations for multi-step problems question shows: its story with the numbers
and names in, its question, the equation with boxes for its signs, its options' wording, the
answer key's entry and the tile answer.
"""

from decimal import Decimal

import pytest

from core.arithmetic_expressions.data import Expression, NumberValue, Variable
from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.question import BLANK
from core.self_check_tiles import TileQuestion
from core.word_problem_equations.data import (
    Equation,
    EquationQuestionData,
    OperationBoxesQuestionData,
    ResultExpressionQuestionData,
    StoryTable,
    StoryValueQuestionData,
    ValueQuestionData,
    WordedStory,
    WriteAndSolveQuestionData,
)
from core.word_problem_equations.representation import (
    TileQuestionData,
    WordProblemEquationsQuestionData,
    boxes_text,
    equation_variable,
    filled_text,
    name_count,
    number_text,
    option_text,
    question,
    solution,
    tile_answer,
    word_problem_equations_tile_question,
    worded_story,
)
from core.word_problem_equations.stories import Story
from tests.data import DIVIDED_BY, MINUS, TIMES

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation


def equation(left: str, right: str) -> Equation:
    """Return the equation ``left`` = ``right``, each side read by ``parse``."""
    return Equation(parse(left), parse(right))


BASEBALLS = WordedStory(
    "Ava ordered 6 boxes of baseballs with 12 baseballs in each box. Ava used 15 of the "
    "baseballs during a game.",
    None,
    "b",
    "the number of baseballs not used",
    "57 baseballs were not used",
    False,
)
STICKERS = WordedStory(
    "Ben had 95 stickers and gave 15 of them to Cleo. Ben put the rest into 4 equal piles.",
    None,
    "s",
    "the number of stickers in each pile",
    "there are 20 stickers in each pile",
    False,
)
TICKETS = WordedStory(
    "Dev bought 3 tickets that each cost the same amount and paid $10 for parking. Dev spent "
    "$47 in all.",
    None,
    "p",
    "the price of each ticket, in dollars",
    None,
    True,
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

EQUATION = EquationQuestionData(BASEBALLS, True, equation("b", "6 * 12 - 15"))
BOXES = OperationBoxesQuestionData(
    STICKERS, equation("s", "(95 - 15) ÷ 4"), True, (SUBTRACT, DIVIDE)
)
VALUE = ValueQuestionData(equation("n", "1368 ÷ 18 + 1"), True, 77)
VALUE_ON_THE_RIGHT = ValueQuestionData(equation("47", "3 * p + 10"), True, 12)
STORY_VALUE = StoryValueQuestionData(TICKETS, equation("3 * p + 10", "47"), True, 19)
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
NO_VARIABLE = ValueQuestionData(equation("5", "2 + 3"), True, 5)


@pytest.mark.parametrize(
    ("story", "count"),
    [
        (Story("A store sold {a} lamps.", "x = a", "c", "the lamps", (), "x"), 0),
        (Story("{n1} had {a} stickers.", "x = a", "s", "the stickers", (), "x"), 1),
        (
            Story("{n1} gave {a} stickers to {n2}.", "x = a", "s", "the stickers", (), "x"),
            2,
        ),
        (
            # the third name only in what the unknown means
            Story("{n1} gave {a} cards to {n2}.", "x = a", "c", "the cards {n3} has", (), "x"),
            3,
        ),
        (
            # the second name only in the result
            Story(
                "{n1} had {a} cards.",
                "x = a",
                "c",
                "the cards",
                (),
                "x",
                result="{n2} has {r} cards",
            ),
            2,
        ),
    ],
)
def test_name_count_is_the_highest_name_slot_in_the_text_unknown_or_result(
    story: Story, count: int
) -> None:
    assert name_count(story) == count


@pytest.mark.parametrize(
    ("story", "numbers", "names", "expected"),
    [
        (
            # two names, a number past a thousand, the unknown's value in the result
            Story(
                "{n1} had {a} stickers and gave {b} of them to {n2}. {n1} put the rest into {c} "
                "equal piles.",
                "x = (a - b) ÷ c",
                "s",
                "the number of stickers in each pile {n1} made",
                (),
                "x",
                result="there are {r} stickers in each of {n1}'s piles",
            ),
            {"a": 1368, "b": 15, "c": 9, "x": 150},
            ["Ben", "Cleo"],
            WordedStory(
                "Ben had 1,368 stickers and gave 15 of them to Cleo. Ben put the rest into 9 "
                "equal piles.",
                None,
                "s",
                "the number of stickers in each pile Ben made",
                "there are 150 stickers in each of Ben's piles",
                False,
            ),
        ),
        (
            # a table, the variable in its row, and no result
            Story(
                "{n1} ran {total} miles over three days. The table shows the miles {n1} ran on "
                "two of the days.",
                "total = a + x + b",
                "m",
                "the number of miles {n1} ran on Tuesday",
                (),
                "x",
                table=StoryTable(
                    ("Day", "Miles"), (("Monday", "a"), ("Tuesday", "x"), ("Wednesday", "b"))
                ),
            ),
            {"total": 40, "a": 12, "b": 15, "x": 13},
            ["Eli"],
            MILES,
        ),
        (
            # money: amounts with cents in two places, whole dollars without, the result money
            Story(
                "{n1} bought {a} boxes of snacks for ${b} each, a drink for ${c} and a hat for "
                "${d}.",
                "x = a * b + c + d",
                "t",
                "the total {n1} spent, in dollars",
                (),
                "x",
                result="{n1} spent ${r}",
                money=frozenset({"b", "c", "d", "x"}),
            ),
            {"a": 5, "b": Decimal("16.95"), "c": Decimal("7.50"), "d": 12, "x": Decimal("104.25")},
            ["Fay"],
            WordedStory(
                "Fay bought 5 boxes of snacks for $16.95 each, a drink for $7.50 and a hat for "
                "$12.",
                None,
                "t",
                "the total Fay spent, in dollars",
                "Fay spent $104.25",
                True,
            ),
        ),
    ],
)
def test_worded_story_puts_in_the_numbers_names_variable_and_result(
    story: Story, numbers: dict[str, NumberValue], names: list[str], expected: WordedStory
) -> None:
    assert worded_story(story, numbers, names) == expected


@pytest.mark.parametrize(
    ("number", "money", "text"),
    [
        (77, False, "77"),
        (1368, False, "1,368"),
        (9999999, False, "9,999,999"),
        (55, True, "55"),
        (Decimal("16.95"), True, "16.95"),
        (Decimal("7.50"), True, "7.50"),
        (Decimal("55"), True, "55.00"),
    ],
)
def test_number_text_writes_commas_and_money_with_cents_in_two_places(
    number: NumberValue, money: bool, text: str
) -> None:
    assert number_text(number, money=money) == text


@pytest.mark.parametrize(
    ("data", "brackets", "text"),
    [
        (BOXES.equation, True, f"s = (95 {BLANK} 15) {BLANK} 4"),
        (NESTED.equation, True, f"h = [500 {BLANK} (2 {BLANK} 130)] {BLANK} 2"),
        (NESTED.equation, False, f"h = (500 {BLANK} (2 {BLANK} 130)) {BLANK} 2"),
        # a comma in a number is no sign
        (VALUE.equation, True, f"n = 1,368 {BLANK} 18 {BLANK} 1"),
    ],
)
def test_boxes_text_writes_the_equation_with_a_box_for_each_sign(
    data: Equation, brackets: bool, text: str
) -> None:
    assert boxes_text(data, brackets=brackets) == text


@pytest.mark.parametrize(
    ("data", "signs", "brackets", "text"),
    [
        (BOXES.equation, (SUBTRACT, DIVIDE), True, f"s = (95 {MINUS} 15) {DIVIDED_BY} 4"),
        (
            # the signs in the order given, not the equation's
            NESTED.equation,
            (ADD, MULTIPLY, SUBTRACT),
            False,
            f"h = (500 + (2 {TIMES} 130)) {MINUS} 2",
        ),
    ],
)
def test_filled_text_puts_the_signs_in_the_boxes_in_order(
    data: Equation, signs: tuple[Operation, ...], brackets: bool, text: str
) -> None:
    assert filled_text(data, signs, brackets=brackets) == text


@pytest.mark.parametrize(
    ("data", "choices", "text"),
    [
        (
            EQUATION,
            True,
            "Which equation can be used to find b, the number of baseballs not used?",
        ),
        (
            EQUATION,
            False,
            "Write an equation that can be used to find b, the number of baseballs not used.",
        ),
        (BOXES, True, "Which signs complete the equation, in order?"),
        (BOXES, False, "Write a sign in each box to complete the equation."),
        (VALUE, True, "What is the value of n?"),
        (VALUE, False, "What is the value of n?"),
        (VALUE_ON_THE_RIGHT, False, "What is the value of p?"),
        (
            STORY_VALUE,
            True,
            "The equation can be used to find p, the price of each ticket, in dollars. What is "
            "the value of p?",
        ),
        (
            STORY_VALUE,
            False,
            "The equation can be used to find p, the price of each ticket, in dollars. What is "
            "the value of p?",
        ),
        (
            WRITE_AND_SOLVE,
            True,
            "Write an equation that can be used to find m, the number of miles Eli ran on "
            "Tuesday. What is the value of m?",
        ),
        (
            WRITE_AND_SOLVE,
            False,
            "Write an equation that can be used to find m, the number of miles Eli ran on "
            "Tuesday. Then find the value of m.",
        ),
        (
            RESULT,
            True,
            "Which expression can be used to show that there are 15 lightbulbs still in the cases?",
        ),
        (
            RESULT,
            False,
            "Write an expression that can be used to show that there are 15 lightbulbs still in "
            "the cases.",
        ),
    ],
)
def test_question_words_each_type_for_choices_or_a_written_answer(
    data: WordProblemEquationsQuestionData, choices: bool, text: str
) -> None:
    assert question(data, choices) == text


def test_question_errors() -> None:
    with pytest.raises(ValueError) as error:
        question(NO_VARIABLE, False)
    assert str(error.value) == "The equation has no variable."


@pytest.mark.parametrize(
    ("data", "text"),
    [
        (EQUATION, f"b = 6 {TIMES} 12 {MINUS} 15"),
        (BOXES, f"{MINUS}, {DIVIDED_BY}: s = (95 {MINUS} 15) {DIVIDED_BY} 4"),
        (VALUE, f"n = 77: 77 = 1,368 {DIVIDED_BY} 18 + 1"),
        (VALUE_ON_THE_RIGHT, f"p = 12: 47 = 3 {TIMES} 12 + 10"),
        (STORY_VALUE, f"p = 19: 3 {TIMES} 19 + 10 = 47"),
        (WRITE_AND_SOLVE, f"m = 40 {MINUS} 12 {MINUS} 15; m = 13"),
        (RESULT, f"3 {TIMES} 8 {MINUS} (2 + 7) = 15"),
        (MONEY_VALUE, f"t = 92.25: 92.25 = 5 {TIMES} 16.95 + 7.50"),
        (MONEY_RESULT, f"5 {TIMES} 16.95 + 7.50 = 92.25"),
        (NESTED, f"h = 120: 120 = [500 {MINUS} (2 {TIMES} 130)] {DIVIDED_BY} 2"),
        (NESTED_IN_PARENTHESES, f"h = 120: 120 = (500 {MINUS} (2 {TIMES} 130)) {DIVIDED_BY} 2"),
    ],
)
def test_solution_gives_the_answer_with_its_working(
    data: WordProblemEquationsQuestionData, text: str
) -> None:
    assert solution(data) == text


@pytest.mark.parametrize(
    ("option", "brackets", "text"),
    [
        (equation("b", "6 * (12 - 15)"), True, f"b = 6 {TIMES} (12 {MINUS} 15)"),
        (
            equation("h", "[500 - (2 * 130)] ÷ 2"),
            False,
            f"h = (500 {MINUS} (2 {TIMES} 130)) {DIVIDED_BY} 2",
        ),
        (
            parse("[500 - (2 * 130)] ÷ 2"),
            True,
            f"[500 {MINUS} (2 {TIMES} 130)] {DIVIDED_BY} 2",
        ),
        (parse("5 * 16.95 + 7.50"), True, f"5 {TIMES} 16.95 + 7.50"),
        (parse("15"), True, "15"),
        (parse("b"), True, "b"),
        ((SUBTRACT, DIVIDE), True, f"{MINUS}, {DIVIDED_BY}"),
        ((ADD, MULTIPLY, SUBTRACT), True, f"+, {TIMES}, {MINUS}"),
        (1368, True, "1,368"),
        (Decimal("92.25"), True, "92.25"),
        (Decimal("55"), True, "55.00"),
    ],
)
def test_option_text_writes_each_kind_of_choice(
    option: Equation | Expression | tuple[Operation, ...] | NumberValue,
    brackets: bool,
    text: str,
) -> None:
    assert option_text(option, brackets=brackets) == text


@pytest.mark.parametrize(
    ("data", "answer"),
    [
        (VALUE, "77"),
        (STORY_VALUE, "19"),
        (WRITE_AND_SOLVE, "13"),
        (MONEY_VALUE, "92.25"),
        (StoryValueQuestionData(SNACKS, equation("t", "5 * 3.20"), True, Decimal("16")), "16.00"),
    ],
)
def test_tile_answer_is_the_value_as_the_bank_shows_it(data: TileQuestionData, answer: str) -> None:
    assert tile_answer(data) == answer


def test_tile_question_has_the_written_question_tile_answer_and_key_entry() -> None:
    assert word_problem_equations_tile_question(WRITE_AND_SOLVE) == TileQuestion(
        prompt="Write an equation that can be used to find m, the number of miles Eli ran on "
        "Tuesday. Then find the value of m.",
        answer="13",
        solution=f"m = 40 {MINUS} 12 {MINUS} 15; m = 13",
    )


@pytest.mark.parametrize(
    ("data", "variable"),
    [
        (equation("b", "6 * 12 - 15"), Variable("b")),
        (equation("3 * p + 10", "47"), Variable("p")),
        (equation("47", "3 * p + 10"), Variable("p")),
        (equation("5", "2 + 3"), None),
    ],
)
def test_equation_variable_finds_the_variable_on_either_side(
    data: Equation, variable: Variable | None
) -> None:
    assert equation_variable(data) == variable
