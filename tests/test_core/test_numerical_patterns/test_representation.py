"""
Tests for what a numerical patterns question shows: numbers written plainly or as money, the
rule as an equation, story or graph, the title, axis titles and headings, each question's
prompt, the numbers left out and the bank, the answer key's entry and the self-check tile
question. Questions are the ones in ``tests.data``, or built by hand from its contexts.
"""

from decimal import Decimal

import pytest

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    PatternGraphQuestionData,
    PatternQuestionData,
    PatternTableQuestionData,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.representation import (
    axis_titles,
    bank_texts,
    choice_prompt,
    complete_prompt,
    equation,
    headings,
    missing_numbers,
    money_columns,
    numerical_patterns_tile_question,
    pair_texts,
    plot_prompt,
    plot_solution,
    point_text,
    rule_text,
    solution,
    title,
    value_text,
)
from core.self_check_tiles import TileQuestion
from tests.data import (
    CHOOSE_GRAPH,
    CHOOSE_TABLE,
    EQUATION_TABLE,
    GIFTS,
    GRAPH_GIVEN_TABLE,
    MONEY_TABLE,
    NOT_LISTS,
    ONE_BLANK_TABLE,
    PATTERN_SALE,
    PLOT_GRAPH,
    SOCKS,
    STORY_GRAPH_TABLE,
    STORY_TABLE,
    TEN_BY_TEN,
    pairs,
)

ADD, MULTIPLY = Operation.ADD, Operation.MULTIPLY


@pytest.mark.parametrize(
    ("value", "money", "expected"),
    [
        (Decimal("1368"), False, "1,368"),
        (Decimal("2.50"), False, "2.5"),
        (Decimal("2.5"), True, "2.50"),
        (Decimal("4.00"), True, "4"),
        (Decimal("0.25"), True, "0.25"),
    ],
)
def test_value_text_drops_trailing_zeros_and_writes_cents_only_for_money_that_is_not_whole(
    value: Decimal, money: bool, expected: str
) -> None:
    """A number is written with commas and no trailing zeros; money that isn't whole, with cents."""
    assert value_text(value, money=money) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # no story
        (EQUATION_TABLE, (False, False)),
        # a story that isn't about money, its y-values decimals
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("0.5"),
                pairs(("3", "1.5"), ("4", "2")),
                given=RuleGiven.STORY,
                context=SOCKS,
            ),
            (False, False),
        ),
        # money added to whole x-values: only the y-values have cents
        (MONEY_TABLE, (False, True)),
        # money added to decimal x-values: both columns, as they share a unit
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2.5"),
                pairs(("1.5", "4"), ("2", "4.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            (True, True),
        ),
        # money, every value whole: no cents
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2"),
                pairs(("4", "6"), ("5", "7")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            (False, False),
        ),
        # money multiplied: the x-values aren't money even when decimal
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("1.5"),
                pairs(("1.5", "2.25"), ("3", "4.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            (False, True),
        ),
    ],
)
def test_money_columns_are_a_money_storys_columns_with_a_value_that_is_not_whole(
    data: PatternTableQuestionData, expected: tuple[bool, bool]
) -> None:
    """
    A column is money only in a money story, only when one of its values isn't whole, and the
    x-column only under an addition rule.
    """
    assert money_columns(data) == expected


@pytest.mark.parametrize(
    ("data", "shown", "expected"),
    [
        (
            EQUATION_TABLE,
            None,
            (("1", "4.8"), ("2", "9.6"), ("3", "14.4"), ("5", "24")),
        ),
        (MONEY_TABLE, None, (("4", "6.50"), ("5", "7.50"), ("8", "10.50"))),
        # a table to choose: written as the complete table's columns are, 6 with cents too
        (MONEY_TABLE, pairs(("4", "6"), ("5", "7.5")), (("4", "6.00"), ("5", "7.50"))),
        (
            PatternTableQuestionData(MULTIPLY, Decimal("12"), pairs(("100", "1200"))),
            None,
            (("100", "1,200"),),
        ),
    ],
)
def test_pair_texts_write_each_column_as_the_complete_tables_column_is_written(
    data: PatternTableQuestionData,
    shown: tuple[tuple[Decimal, Decimal], ...] | None,
    expected: tuple[tuple[str, str], ...],
) -> None:
    """The complete table's pairs, or the pairs given, written out column by column."""
    assert pair_texts(data, shown) == expected


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ((Decimal("2"), Decimal("6.50")), "(2, 6.5)"),
        ((Decimal("0"), Decimal("3")), "(0, 3)"),
    ],
)
def test_point_text_is_an_ordered_pair_without_trailing_zeros(
    point: tuple[Decimal, Decimal], expected: str
) -> None:
    """A point is written as an ordered pair, its coordinates without trailing zeros."""
    assert point_text(point) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, "y = 4.8x"),
        (CHOOSE_GRAPH, "y = 1.5x"),
        (MONEY_TABLE, "y = x + 2.5"),
        (PLOT_GRAPH, "y = x + 6"),
        (PatternTableQuestionData(ADD, Decimal("2.05"), pairs(("1", "3.05"))), "y = x + 2.05"),
    ],
)
def test_equation_is_y_equals_a_x_or_y_equals_x_plus_a(
    data: PatternQuestionData, expected: str
) -> None:
    """The rule as an equation, its number without trailing zeros, even for money."""
    assert equation(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, "y = 4.8x"),
        # a story given without one: the equation alone
        (
            PatternTableQuestionData(
                MULTIPLY, Decimal("3"), pairs(("1", "3"), ("2", "6")), given=RuleGiven.STORY
            ),
            "y = 3x",
        ),
        (
            STORY_TABLE,
            "There are 9 socks in each package. In the equation y = 9x, x is the number of "
            "packages and y is the number of socks.",
        ),
        (
            MONEY_TABLE,
            "The sale price of each book is $2.50 less than the regular price. In the equation "
            "y = x + 2.5, x is the sale price and y is the regular price.",
        ),
        # whole money: no cents
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2"),
                pairs(("4", "6"), ("5", "7")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            "The sale price of each book is $2 less than the regular price. In the equation "
            "y = x + 2, x is the sale price and y is the regular price.",
        ),
        (
            PLOT_GRAPH,
            "Ben sends 6 free gifts with each order. In the equation y = x + 6, x is the number "
            "of items ordered and y is the number of items sent.",
        ),
        # the singular beside 1
        (
            PatternGraphQuestionData(
                ADD,
                Decimal("1"),
                pairs(("1", "2"), ("2", "3")),
                TEN_BY_TEN,
                given=RuleGiven.STORY,
                context=GIFTS,
                name="Ben",
            ),
            "Ben sends 1 free gift with each order. In the equation y = x + 1, x is the number "
            "of items ordered and y is the number of items sent.",
        ),
        (GRAPH_GIVEN_TABLE, "The graph shows points that follow the rule y = x + 3."),
        (
            STORY_GRAPH_TABLE,
            "The graph shows the relationship between the number of months, x, and the number "
            "of books Ana reads, y.",
        ),
    ],
)
def test_rule_text_gives_the_rule_as_the_question_gives_it(
    data: PatternQuestionData, expected: str
) -> None:
    """
    The equation alone; a story's rule with its number and name, then the equation naming what
    x and y are; a graph's sentence with the equation; or a story's graph's quantities, with no
    number or equation.
    """
    assert rule_text(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, None),
        (GRAPH_GIVEN_TABLE, None),
        (STORY_TABLE, "Packages of Socks"),
        (STORY_GRAPH_TABLE, "Ana's Reading"),
        (PLOT_GRAPH, "Ben's Orders"),
    ],
)
def test_title_is_the_storys_title_with_its_name_or_none_without_a_story(
    data: PatternQuestionData, expected: str | None
) -> None:
    """A story's title, its name filled in; ``None`` without a story."""
    assert title(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, (None, None)),
        (GRAPH_GIVEN_TABLE, (None, None)),
        (MONEY_TABLE, ("Sale Price ($)", "Regular Price ($)")),
        (STORY_GRAPH_TABLE, ("Number of Months", "Books Read")),
        (PLOT_GRAPH, ("Items Ordered", "Items Sent")),
    ],
)
def test_axis_titles_are_the_storys_quantities_or_none_without_a_story(
    data: PatternQuestionData, expected: tuple[str | None, str | None]
) -> None:
    """What each axis counts, from a story; ``None`` for each without one."""
    assert axis_titles(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, ("x", "y")),
        (GRAPH_GIVEN_TABLE, ("x", "y")),
        (STORY_TABLE, ("Number of Packages, x", "Number of Socks, y")),
        (STORY_GRAPH_TABLE, ("Number of Months, x", "Books Read, y")),
        (NOT_LISTS, ("List X", "List Y")),
        # a story's diagram keeps the lists' headings
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("9"),
                pairs(("2", "18"), ("3", "27")),
                given=RuleGiven.STORY,
                context=SOCKS,
                form=TableForm.LISTS,
            ),
            ("List X", "List Y"),
        ),
    ],
)
def test_headings_are_the_lists_or_the_storys_quantities_with_their_letters_or_x_and_y(
    data: PatternTableQuestionData, expected: tuple[str, str]
) -> None:
    """
    List X and List Y for a diagram, whatever gives the rule; else x and y, after any story's
    quantities.
    """
    assert headings(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (CHOOSE_TABLE, "Which table follows the rule?"),
        (
            PatternTableQuestionData(
                MULTIPLY, Decimal("6"), pairs(("2", "12"), ("3", "18")), does_not=True
            ),
            "Which table does NOT follow the rule?",
        ),
        (
            PatternTableQuestionData(
                ADD, Decimal("0.5"), pairs(("1", "1.5"), ("2", "2.5")), form=TableForm.LISTS
            ),
            "In which diagram do List X and List Y follow the rule?",
        ),
        (NOT_LISTS, "In which diagram do List X and List Y NOT follow the rule?"),
    ],
)
def test_choice_prompt_asks_for_the_table_or_diagram_that_does_or_does_not_follow_the_rule(
    data: PatternTableQuestionData, expected: str
) -> None:
    """A table or a diagram, following the rule or NOT."""
    assert choice_prompt(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            EQUATION_TABLE,
            "Complete the table with numbers from the number bank. Not every number is used.",
        ),
        (STORY_TABLE, "Complete the table."),
    ],
)
def test_complete_prompt_names_the_number_bank_only_when_there_is_one(
    data: PatternTableQuestionData, expected: str
) -> None:
    """With a bank, the prompt says to use it and that not every number is used."""
    assert complete_prompt(data) == expected


@pytest.mark.parametrize(
    ("data", "prompt", "entry"),
    [
        (
            PLOT_GRAPH,
            "Plot 3 points on the grid that follow the rule.",
            "y = x + 6: any 3 points that follow it, such as (1, 7), (2, 8), (3, 9)",
        ),
        (
            PatternGraphQuestionData(
                MULTIPLY, Decimal("0.5"), pairs(("1", "0.5"), ("3", "1.5")), TEN_BY_TEN
            ),
            "Plot 2 points on the grid that follow the rule.",
            "y = 0.5x: any 2 points that follow it, such as (1, 0.5), (3, 1.5)",
        ),
    ],
)
def test_plot_prompt_and_solution_count_the_answer_keys_points(
    data: PatternGraphQuestionData, prompt: str, entry: str
) -> None:
    """The prompt asks for as many points as the answer key gives as examples after the rule."""
    assert (plot_prompt(data), plot_solution(data)) == (prompt, entry)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (CHOOSE_TABLE, ()),
        (EQUATION_TABLE, (Decimal("9.6"), Decimal("24"))),
        # the y of the first pair, then the x of the third
        (STORY_TABLE, (Decimal("18"), Decimal("4"))),
        (STORY_GRAPH_TABLE, (Decimal("7"), Decimal("20"))),
        (GRAPH_GIVEN_TABLE, (Decimal("3"), Decimal("8"), Decimal("9"))),
    ],
)
def test_missing_numbers_are_the_numbers_left_out_in_the_order_of_the_tables_pairs(
    data: PatternTableQuestionData, expected: tuple[Decimal, ...]
) -> None:
    """The numbers left out, pair by pair, whichever of x and y each pair leaves out."""
    assert missing_numbers(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (STORY_TABLE, ()),
        (EQUATION_TABLE, ("7.2", "9.6", "24", "28.8", "48")),
        # y-values left out, all with cents: the bank has cents too
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2.5"),
                pairs(("4", "6.5"), ("5", "7.5"), ("8", "10.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
                blank_y=(1,),
                bank=(Decimal("7"), Decimal("7.5"), Decimal("8.5")),
            ),
            ("7.00", "7.50", "8.50"),
        ),
        # x-values left out, money as they share the y-values' unit
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2.5"),
                pairs(("1.5", "4"), ("2", "4.5"), ("3", "5.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
                blank_x=(1,),
                bank=(Decimal("1"), Decimal("2"), Decimal("2.5")),
            ),
            ("1.00", "2.00", "2.50"),
        ),
        # a whole x-value and a y-value with cents left out: written plainly
        (
            PatternTableQuestionData(
                ADD,
                Decimal("2.5"),
                pairs(("4", "6.5"), ("5", "7.5"), ("8", "10.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
                blank_x=(1,),
                blank_y=(2,),
                bank=(Decimal("5"), Decimal("6"), Decimal("10.5"), Decimal("11")),
            ),
            ("5", "6", "10.5", "11"),
        ),
    ],
)
def test_bank_texts_have_cents_only_when_every_number_left_out_is_in_a_money_column(
    data: PatternTableQuestionData, expected: tuple[str, ...]
) -> None:
    """The bank in its order, as money when every column with a number left out is money."""
    assert bank_texts(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (CHOOSE_TABLE, "y = 6x"),
        (EQUATION_TABLE, "y = 4.8x\nx = 2, y = 9.6; x = 5, y = 24"),
        (STORY_TABLE, "y = 9x\nx = 2, y = 18; x = 4, y = 36"),
        (MONEY_TABLE, "y = x + 2.5\nx = 5, y = 7.50"),
        (GRAPH_GIVEN_TABLE, "y = x + 3\nx = 0, y = 3; x = 5, y = 8; x = 6, y = 9"),
    ],
)
def test_solution_is_the_equation_then_each_pair_with_a_number_left_out_completed(
    data: PatternTableQuestionData, expected: str
) -> None:
    """
    The equation, then on a new line each pair with a number left out, as the table writes it;
    the equation alone when nothing is left out.
    """
    assert solution(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            ONE_BLANK_TABLE,
            TileQuestion(prompt="y = 7x", answer="42", solution="y = 7x\nx = 6, y = 42"),
        ),
        (
            MONEY_TABLE,
            TileQuestion(
                prompt="The sale price of each book is $2.50 less than the regular price. In the "
                "equation y = x + 2.5, x is the sale price and y is the regular price.",
                answer="7.50",
                solution="y = x + 2.5\nx = 5, y = 7.50",
            ),
        ),
        # an x-value left out
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("9"),
                pairs(("2", "18"), ("3", "27"), ("4", "36")),
                given=RuleGiven.STORY,
                context=SOCKS,
                blank_x=(1,),
            ),
            TileQuestion(
                prompt="There are 9 socks in each package. In the equation y = 9x, x is the "
                "number of packages and y is the number of socks.",
                answer="3",
                solution="y = 9x\nx = 3, y = 27",
            ),
        ),
    ],
)
def test_numerical_patterns_tile_question_asks_for_the_one_number_left_out(
    data: PatternTableQuestionData, expected: TileQuestion
) -> None:
    """
    The prompt is the rule as given, the answer the missing number as the table writes it, and
    the solution the answer key's entry.
    """
    assert numerical_patterns_tile_question(data) == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (CHOOSE_TABLE, "A tile question needs one number left out, not 0."),
        (EQUATION_TABLE, "A tile question needs one number left out, not 2."),
    ],
)
def test_numerical_patterns_tile_question_errors(
    data: PatternTableQuestionData, message: str
) -> None:
    with pytest.raises(ValueError) as error:
        numerical_patterns_tile_question(data)
    assert str(error.value) == message
