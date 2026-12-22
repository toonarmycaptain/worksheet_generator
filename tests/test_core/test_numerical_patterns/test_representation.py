"""
Tests for what a numerical patterns question shows: numbers written plainly or as money, the
rule as an equation, story or graph, the title, axis titles and headings, each question's
prompt, the numbers left out and the bank, the answer key's entry and the self-check tile
question; for a question on a pattern's kind, its table, its statements, the sentences to
complete or circle words in, and their bank; and for a question asking for a rule's number, its
table, text, amounts, answer key's entry and tile. Questions are the ones in ``tests.data``, or
built by hand from its contexts; one test words every story in the bank.
"""

from decimal import Decimal

import pytest

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    ChoiceRule,
    KindForm,
    LabelColumn,
    PatternGraphQuestionData,
    PatternKindQuestionData,
    PatternNumberQuestionData,
    PatternQuestionData,
    PatternShown,
    PatternTableQuestionData,
    Reason,
    RuleGiven,
    Statement,
    TableForm,
    Wording,
)
from core.numerical_patterns.representation import (
    amount_line,
    axis_titles,
    bank_texts,
    choice_data,
    choice_prompt,
    choose_graph_prompt,
    circle_sentence,
    complete_prompt,
    completion_text,
    equation,
    headings,
    kind_bank_texts,
    kind_headings,
    kind_prompt,
    kind_rows,
    kind_solution,
    kind_title,
    missing_numbers,
    money_columns,
    number_choice_texts,
    number_headings,
    number_prompt,
    number_rows,
    number_solution_pieces,
    number_tile_question,
    number_title,
    numerical_patterns_tile_question,
    pair_texts,
    plot_prompt,
    plot_solution,
    point_text,
    reason_text,
    rule_pieces,
    rule_text,
    sentence_with_blanks,
    solution,
    statement_text,
    title,
    value_text,
)
from core.self_check_tiles import TileQuestion
from core.table_contexts import CONTEXTS, TableContext
from core.written_numbers import Pieces, VariableFraction
from tests.data import (
    CHOOSE_GRAPH,
    CHOOSE_TABLE,
    DIVIDED_BY,
    EQUATION_TABLE,
    FLOWERS,
    FRACTION_BAR_TABLE,
    GIFTS,
    GRAPH_GIVEN_TABLE,
    KIND_CIRCLE,
    KIND_COMPLETION,
    KIND_DIAGRAM,
    KIND_EXPLAIN,
    KIND_NAMED_STORY_TABLE,
    KIND_NAMED_TABLE,
    KIND_SENTENCE,
    KIND_STATEMENT,
    KIND_STORY_GRAPH,
    LISTS_TABLE,
    MINUS,
    MONEY_TABLE,
    NOT_LISTS,
    NUMBER_ACROSS,
    NUMBER_CENTS,
    NUMBER_FRACTION_BAR,
    NUMBER_GRAPH,
    NUMBER_LISTS,
    NUMBER_TABLE,
    ONE_BLANK_TABLE,
    ORANGES,
    PARTY,
    PATTERN_SALE,
    PLOT_GRAPH,
    READING,
    SOCKS,
    STORY_GRAPH_TABLE,
    STORY_LISTS_TABLE,
    STORY_TABLE,
    TEN_BY_TEN,
    pairs,
)

ADD, SUBTRACT = Operation.ADD, Operation.SUBTRACT
MULTIPLY, DIVIDE = Operation.MULTIPLY, Operation.DIVIDE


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
        # money subtracted: x is the larger quantity, the only one with cents here
        (
            PatternTableQuestionData(
                SUBTRACT,
                Decimal("2.5"),
                pairs(("6.5", "4"), ("7.5", "5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            (True, False),
        ),
        # money divided: the y-values aren't money even when decimal
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("2"),
                pairs(("4.5", "2.25"), ("5", "2.5")),
                given=RuleGiven.STORY,
                context=PATTERN_SALE,
            ),
            (True, False),
        ),
    ],
)
def test_money_columns_are_a_money_storys_columns_with_a_value_that_is_not_whole(
    data: PatternTableQuestionData, expected: tuple[bool, bool]
) -> None:
    """
    A column is money only in a money story, only when one of its values isn't whole, the
    x-column unless the rule multiplies and the y-column unless it divides.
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
        (KIND_NAMED_STORY_TABLE, f"y = x {MINUS} 6"),
        (
            PatternTableQuestionData(DIVIDE, Decimal("4"), pairs(("8", "2"), ("12", "3"))),
            f"y = x {DIVIDED_BY} 4",
        ),
        (FRACTION_BAR_TABLE, "y = x/4"),
        # a fraction bar is only for division
        (
            PatternTableQuestionData(
                MULTIPLY, Decimal("2.5"), pairs(("2", "5"), ("4", "10")), fraction_bar=True
            ),
            "y = 2.5x",
        ),
    ],
)
def test_equation_writes_a_rule_of_each_operation_on_one_line(
    data: PatternQuestionData, expected: str
) -> None:
    """
    The rule as an equation, its number without trailing zeros, even for money; a division with
    a division sign, or with a fraction bar, as x/4.
    """
    assert equation(data) == expected


def test_equation_errors() -> None:
    data = PatternTableQuestionData(
        DIVIDE, Decimal("2.5"), pairs(("5", "2"), ("10", "4")), fraction_bar=True
    )
    with pytest.raises(ValueError) as error:
        equation(data)
    assert str(error.value) == "A fraction bar takes a whole divisor, not 2.5."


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
        # y less than x: the larger quantity is x
        (
            PatternTableQuestionData(
                SUBTRACT,
                Decimal("6"),
                pairs(("8", "2"), ("11", "5")),
                given=RuleGiven.STORY,
                context=GIFTS,
                name="Ben",
            ),
            f"Ben sends 6 free gifts with each order. In the equation y = x {MINUS} 6, x is the "
            "number of items sent and y is the number of items ordered.",
        ),
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("2"),
                pairs(("8", "4"), ("10", "5")),
                given=RuleGiven.STORY_GRAPH,
                context=ORANGES,
                graph=pairs(("2", "1"), ("4", "2")),
                grid=TEN_BY_TEN,
            ),
            "The graph shows the relationship between the number of oranges, x, and the number "
            "of bags, y.",
        ),
        # only the rule's kind, even with a story
        (KIND_NAMED_TABLE, "The pattern in the table is multiplicative."),
        (KIND_NAMED_STORY_TABLE, "The pattern in the table is additive."),
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("3"),
                pairs(("6", "2"), ("9", "3"), ("15", "5")),
                blank_y=(1,),
                form=TableForm.LISTS,
                kind_named=True,
            ),
            "The pattern in the diagram is multiplicative.",
        ),
    ],
)
def test_rule_text_gives_the_rule_as_the_question_gives_it(
    data: PatternQuestionData, expected: str
) -> None:
    """
    The equation alone; a story's rule with its number and name, then the equation naming what
    x and y are; a graph's sentence with the equation; a story's graph's quantities, with no
    number or equation; or where the question names it, the rule's kind alone.
    """
    assert rule_text(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, ("y = 4.8x",)),
        (FRACTION_BAR_TABLE, ("y = ", VariableFraction("x", 4))),
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("9"),
                pairs(("18", "2"), ("27", "3")),
                given=RuleGiven.STORY,
                context=SOCKS,
                fraction_bar=True,
            ),
            (
                "There are 9 socks in each package. In the equation y = ",
                VariableFraction("x", 9),
                ", x is the number of socks and y is the number of packages.",
            ),
        ),
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("2"),
                pairs(("12", "6"), ("14", "7")),
                given=RuleGiven.GRAPH,
                graph=pairs(("2", "1"), ("4", "2")),
                grid=TEN_BY_TEN,
                fraction_bar=True,
            ),
            ("The graph shows points that follow the rule y = ", VariableFraction("x", 2), "."),
        ),
    ],
)
def test_rule_pieces_keep_a_fraction_bars_division_apart_from_the_text_around_it(
    data: PatternQuestionData, expected: Pieces
) -> None:
    """The rule as text, with x over its divisor a piece of its own, to draw stacked."""
    assert rule_pieces(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (EQUATION_TABLE, None),
        (GRAPH_GIVEN_TABLE, None),
        (STORY_TABLE, "Packages of Socks"),
        (STORY_GRAPH_TABLE, "Ana's Reading"),
        (PLOT_GRAPH, "Ben's Orders"),
        (KIND_NAMED_TABLE, None),
        (KIND_NAMED_STORY_TABLE, "Ben's Orders"),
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
        # y less than x: the larger quantity is x
        (KIND_NAMED_STORY_TABLE, ("Items Sent", "Items Ordered")),
        (
            PatternGraphQuestionData(
                DIVIDE,
                Decimal("2"),
                pairs(("2", "1"), ("4", "2")),
                TEN_BY_TEN,
                given=RuleGiven.STORY,
                context=ORANGES,
            ),
            ("Number of Oranges", "Number of Bags"),
        ),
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
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("9"),
                pairs(("18", "2"), ("27", "3")),
                given=RuleGiven.STORY,
                context=SOCKS,
            ),
            ("Number of Socks, x", "Number of Packages, y"),
        ),
        # the kind named: no equation, so a story's quantities have no letters
        (KIND_NAMED_TABLE, ("x", "y")),
        (KIND_NAMED_STORY_TABLE, ("Items Sent", "Items Ordered")),
    ],
)
def test_headings_are_the_lists_or_the_storys_quantities_with_their_letters_or_x_and_y(
    data: PatternTableQuestionData, expected: tuple[str, str]
) -> None:
    """
    List X and List Y for a diagram, whatever gives the rule; else x and y, after any story's
    quantities, which stand alone where the question names the rule's kind.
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
        (
            PatternTableQuestionData(
                SUBTRACT, Decimal("4"), pairs(("5", "1"), ("7", "3")), kind_named=True
            ),
            "Which table shows an additive pattern?",
        ),
        (
            PatternTableQuestionData(
                DIVIDE,
                Decimal("4"),
                pairs(("8", "2"), ("12", "3")),
                form=TableForm.LISTS,
                kind_named=True,
            ),
            "In which diagram do List X and List Y show a multiplicative pattern?",
        ),
    ],
)
def test_choice_prompt_asks_for_the_table_or_diagram_by_its_rule_or_its_kind(
    data: PatternTableQuestionData, expected: str
) -> None:
    """A table or a diagram, following the rule or NOT, or showing a pattern of the named kind."""
    assert choice_prompt(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (CHOOSE_GRAPH, "Which graph shows only points that follow the rule?"),
        (
            PatternGraphQuestionData(
                ADD, Decimal("3"), pairs(("1", "4"), ("2", "5")), TEN_BY_TEN, kind_named=True
            ),
            "Which graph shows an additive pattern?",
        ),
        (
            PatternGraphQuestionData(
                MULTIPLY, Decimal("3"), pairs(("1", "3"), ("2", "6")), TEN_BY_TEN, kind_named=True
            ),
            "Which graph shows a multiplicative pattern?",
        ),
    ],
)
def test_choose_graph_prompt_asks_for_the_graph_by_its_rule_or_its_kind(
    data: PatternGraphQuestionData, expected: str
) -> None:
    """The graph whose points all follow the rule, or that shows a pattern of the named kind."""
    assert choose_graph_prompt(data) == expected


@pytest.mark.parametrize(
    ("data", "index", "shown", "expected_title", "expected_headings", "expected_pairs"),
    [
        # no rules of the choices' own
        (
            CHOOSE_TABLE,
            0,
            pairs(("2", "8"), ("3", "9")),
            None,
            ("x", "y"),
            (("2", "8"), ("3", "9")),
        ),
        # the choices' rules have no stories
        (
            PatternTableQuestionData(
                ADD,
                Decimal("4"),
                pairs(("1", "5"), ("3", "7")),
                kind_named=True,
                choice_rules=(
                    ChoiceRule(MULTIPLY, Decimal("5")),
                    ChoiceRule(ADD, Decimal("4")),
                ),
            ),
            0,
            pairs(("1", "5"), ("3", "15")),
            None,
            ("x", "y"),
            (("1", "5"), ("3", "15")),
        ),
        # a wrong table's story: its own title, headings and money, where the right one has none
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("3"),
                pairs(("2", "6"), ("4", "12")),
                kind_named=True,
                choice_rules=(
                    ChoiceRule(ADD, Decimal("2.5"), PATTERN_SALE),
                    ChoiceRule(MULTIPLY, Decimal("3"), READING, "Ana"),
                ),
            ),
            0,
            pairs(("2", "4.5"), ("4", "6.5")),
            "Book Sale",
            ("Sale Price ($)", "Regular Price ($)"),
            (("2", "4.50"), ("4", "6.50")),
        ),
        # a named story, y less than x
        (
            PatternTableQuestionData(
                MULTIPLY,
                Decimal("9"),
                pairs(("2", "18"), ("3", "27")),
                kind_named=True,
                choice_rules=(
                    ChoiceRule(MULTIPLY, Decimal("9"), SOCKS),
                    ChoiceRule(SUBTRACT, Decimal("6"), GIFTS, "Ben"),
                ),
            ),
            1,
            pairs(("8", "2"), ("11", "5")),
            "Ben's Orders",
            ("Items Sent", "Items Ordered"),
            (("8", "2"), ("11", "5")),
        ),
    ],
)
def test_choice_data_titles_and_heads_each_table_to_choose_with_its_own_story(
    data: PatternTableQuestionData,
    index: int,
    shown: tuple[tuple[Decimal, Decimal], ...],
    expected_title: str | None,
    expected_headings: tuple[str, str],
    expected_pairs: tuple[tuple[str, str], ...],
) -> None:
    """The choice at ``index`` as written from its data: its story's title, headings and pairs."""
    choice = choice_data(data, index, shown)
    assert (title(choice), headings(choice), pair_texts(choice, shown)) == (
        expected_title,
        expected_headings,
        expected_pairs,
    )


@pytest.mark.parametrize(
    ("data", "index", "shown", "expected_title", "expected_axes"),
    [
        (CHOOSE_GRAPH, 1, pairs(("3", "2"), ("6", "4")), None, (None, None)),
        (
            PatternGraphQuestionData(
                ADD,
                Decimal("3"),
                pairs(("1", "4"), ("2", "5")),
                TEN_BY_TEN,
                kind_named=True,
                choice_rules=(
                    ChoiceRule(ADD, Decimal("3"), GIFTS, "Ben"),
                    ChoiceRule(DIVIDE, Decimal("2"), ORANGES),
                ),
            ),
            1,
            pairs(("2", "1"), ("6", "3")),
            "Oranges",
            ("Number of Oranges", "Number of Bags"),
        ),
    ],
)
def test_choice_data_titles_each_graph_to_choose_and_its_axes_with_its_own_story(
    data: PatternGraphQuestionData,
    index: int,
    shown: tuple[tuple[Decimal, Decimal], ...],
    expected_title: str | None,
    expected_axes: tuple[str | None, str | None],
) -> None:
    """The choice at ``index`` as titled from its data: its story's title and quantities."""
    choice = choice_data(data, index, shown)
    assert (title(choice), axis_titles(choice)) == (expected_title, expected_axes)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            EQUATION_TABLE,
            "Complete the table with numbers from the number bank. Not every number is used.",
        ),
        (STORY_TABLE, "Complete the table."),
        (
            LISTS_TABLE,
            "Complete the diagram with numbers from the number bank. Not every number is used.",
        ),
        (STORY_LISTS_TABLE, "Complete the diagram."),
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
        (FRACTION_BAR_TABLE, "y = x/4\nx = 12, y = 3"),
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
            TileQuestion(prompt="y = 7x", answer="42", solution=("y = 7x\nx = 6, y = 42",)),
        ),
        # money: the tile leaves out the final zero, the solution keeps it
        (
            MONEY_TABLE,
            TileQuestion(
                prompt="The sale price of each book is $2.50 less than the regular price. In the "
                "equation y = x + 2.5, x is the sale price and y is the regular price.",
                answer="7.5",
                solution=("y = x + 2.5\nx = 5, y = 7.50",),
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
                solution=("y = 9x\nx = 3, y = 27",),
            ),
        ),
        # the kind named: the tile doesn't give the rule, the solution does
        (
            KIND_NAMED_STORY_TABLE,
            TileQuestion(
                prompt="The pattern in the table is additive.",
                answer="11",
                solution=(f"y = x {MINUS} 6\nx = 11, y = 5",),
            ),
        ),
        (
            FRACTION_BAR_TABLE,
            TileQuestion(
                prompt="y = x/4",
                answer="3",
                solution=("y = ", VariableFraction("x", 4), "\nx = 12, y = 3"),
            ),
        ),
    ],
)
def test_numerical_patterns_tile_question_asks_for_the_one_number_left_out(
    data: PatternTableQuestionData, expected: TileQuestion
) -> None:
    """
    The prompt is the rule as given, the answer the missing number with no trailing zeros, and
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


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (KIND_STATEMENT, None),
        (KIND_COMPLETION, "Packages of Socks"),
        (
            PatternKindQuestionData(
                MULTIPLY,
                Decimal("2"),
                Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("2")),
                pairs(("1", "2"), ("2", "4")),
                KindForm.EXPLAIN,
                Wording.MORE_THAN,
                shown=PatternShown.STORY_TABLE,
                context=READING,
                name="Ana",
            ),
            "Ana's Reading",
        ),
    ],
)
def test_kind_title_is_the_storys_title_with_its_name_or_none_without_a_story(
    data: PatternKindQuestionData, expected: str | None
) -> None:
    """A story's title, its name filled in; ``None`` without a story."""
    assert kind_title(data) == expected


@pytest.mark.parametrize(
    ("data", "expected_headings", "expected_rows"),
    [
        (KIND_STATEMENT, ("x", "y"), (("2", "8"), ("4", "10"), ("6", "12"), ("8", "14"))),
        (KIND_CIRCLE, ("Input", "Output"), (("24", "6"), ("16", "4"), ("8", "2"))),
        (KIND_DIAGRAM, ("List X", "List Y"), (("9", "2"), ("12", "5"), ("15", "8"))),
        (
            KIND_COMPLETION,
            ("Number of Packages", "Number of Socks"),
            (("2", "8"), ("3", "12"), ("5", "20")),
        ),
        # a money story: only the column with a value that isn't whole has cents
        (
            KIND_SENTENCE,
            ("Day", "Sale Price ($)", "Regular Price ($)"),
            (("Monday", "5", "7.50"), ("Tuesday", "2", "4.50"), ("Wednesday", "10", "12.50")),
        ),
        # y less than x: the larger quantity is x
        (
            PatternKindQuestionData(
                DIVIDE,
                Decimal("4"),
                Statement(DIVIDE, Reason.RULE, DIVIDE, Decimal("4")),
                pairs(("12", "3"), ("20", "5"), ("8", "2")),
                KindForm.EXPLAIN,
                Wording.CREATE,
                shown=PatternShown.STORY_TABLE,
                context=SOCKS,
                label_column=LabelColumn.NAME,
                row_names=("Ana", "Ben", "Cy"),
            ),
            ("Name", "Number of Socks", "Number of Packages"),
            (("Ana", "12", "3"), ("Ben", "20", "5"), ("Cy", "8", "2")),
        ),
    ],
)
def test_kind_headings_and_rows_are_the_table_after_any_column_of_days_or_names(
    data: PatternKindQuestionData,
    expected_headings: tuple[str, ...],
    expected_rows: tuple[tuple[str, ...], ...],
) -> None:
    """
    The headings, x and y, Input and Output, List X and List Y, or a story's quantities without
    letters, and the pairs in the order shown, both after a first column of days or names if the
    table has one.
    """
    assert (kind_headings(data), kind_rows(data)) == (expected_headings, expected_rows)


@pytest.mark.parametrize(
    ("data", "lettered", "expected"),
    [
        (KIND_STATEMENT, False, "Which statement about the pattern in the table is true?"),
        (KIND_STORY_GRAPH, False, "Which statement about the pattern in the graph is true?"),
        (
            KIND_EXPLAIN,
            False,
            "Is the pattern in the graph additive or multiplicative? Explain how you know.",
        ),
        (
            KIND_CIRCLE,
            False,
            "Circle the words, and write a number from the answer bank, to complete the "
            "sentence about the pattern in the table. Not every number is used.",
        ),
        (
            PatternKindQuestionData(
                ADD,
                Decimal("6"),
                Statement(ADD, Reason.RULE, ADD, Decimal("6")),
                pairs(("2", "8"), ("4", "10")),
                KindForm.CIRCLE,
                Wording.SUM_PRODUCT,
            ),
            False,
            "Circle the words, and write the number, to complete the sentence about the pattern "
            "in the table.",
        ),
        (
            KIND_COMPLETION,
            True,
            "Which words complete the sentence about the pattern in the table so that it is true?",
        ),
        (
            KIND_SENTENCE,
            False,
            "Complete the sentence about the pattern in the table with words from the answer "
            "bank. Not every answer is used.",
        ),
        (KIND_DIAGRAM, False, "Complete the sentence about the pattern in the diagram."),
    ],
)
def test_kind_prompt_asks_in_the_questions_form_about_the_table_diagram_or_graph(
    data: PatternKindQuestionData, lettered: bool, expected: str
) -> None:
    """Each form's instruction, naming what shows the pattern and the answer bank if it has one."""
    assert kind_prompt(data, lettered=lettered) == expected


@pytest.mark.parametrize(
    ("wording", "context", "adding", "subtracting", "multiplying", "dividing"),
    [
        (
            Wording.MORE_THAN,
            None,
            "The pattern is additive because the y-values are 6 more than the corresponding "
            "x-values.",
            "The pattern is additive because the y-values are 6 less than the corresponding "
            "x-values.",
            "The pattern is multiplicative because the y-values are 4 times the corresponding "
            "x-values.",
            "The pattern is multiplicative because the y-values are the corresponding x-values "
            "divided by 4.",
        ),
        (
            Wording.MORE_THAN,
            FLOWERS,
            "The pattern is additive because the number of yellow flowers is 6 more than the "
            "number of red flowers.",
            "The pattern is additive because the number of red flowers is 6 less than the number "
            "of yellow flowers.",
            "The pattern is multiplicative because the number of yellow flowers is 4 times the "
            "number of red flowers.",
            "The pattern is multiplicative because the number of red flowers is the number of "
            "yellow flowers divided by 4.",
        ),
        (
            Wording.CREATE,
            None,
            "The relationship shown is an additive pattern because each x-value is increased by "
            "6 in order to create the corresponding y-value.",
            "The relationship shown is an additive pattern because each x-value is decreased by "
            "6 in order to create the corresponding y-value.",
            "The relationship shown is a multiplicative pattern because each x-value is "
            "multiplied by 4 in order to create the corresponding y-value.",
            "The relationship shown is a multiplicative pattern because each x-value is divided "
            "by 4 in order to create the corresponding y-value.",
        ),
        (
            Wording.CREATE,
            FLOWERS,
            "The relationship shown is an additive pattern because the number of red flowers is "
            "increased by 6 in order to get the number of yellow flowers.",
            "The relationship shown is an additive pattern because the number of yellow flowers "
            "is decreased by 6 in order to get the number of red flowers.",
            "The relationship shown is a multiplicative pattern because the number of red "
            "flowers is multiplied by 4 in order to get the number of yellow flowers.",
            "The relationship shown is a multiplicative pattern because the number of yellow "
            "flowers is divided by 4 in order to get the number of red flowers.",
        ),
        (
            Wording.SUM_PRODUCT,
            None,
            "The pattern is additive because the y-value is the sum of 6 and the x-value.",
            "The pattern is additive because the y-value is the difference of the x-value and 6.",
            "The pattern is multiplicative because the y-value is the product of 4 and the "
            "x-value.",
            "The pattern is multiplicative because the y-value is the quotient of the x-value "
            "and 4.",
        ),
        (
            Wording.SUM_PRODUCT,
            FLOWERS,
            "The pattern is additive because the number of yellow flowers is the sum of 6 and "
            "the number of red flowers.",
            "The pattern is additive because the number of red flowers is the difference of the "
            "number of yellow flowers and 6.",
            "The pattern is multiplicative because the number of yellow flowers is the product "
            "of 4 and the number of red flowers.",
            "The pattern is multiplicative because the number of red flowers is the quotient of "
            "the number of yellow flowers and 4.",
        ),
        (
            Wording.DETERMINED,
            None,
            "The pattern is additive because each y-value is determined by adding 6 to the "
            "corresponding x-value.",
            "The pattern is additive because each y-value is determined by subtracting 6 from "
            "the corresponding x-value.",
            "The pattern is multiplicative because each y-value is determined by multiplying "
            "the corresponding x-value by 4.",
            "The pattern is multiplicative because each y-value is determined by dividing the "
            "corresponding x-value by 4.",
        ),
        (
            Wording.DETERMINED,
            FLOWERS,
            "The pattern is additive because the number of yellow flowers is determined by "
            "adding 6 to the number of red flowers.",
            "The pattern is additive because the number of red flowers is determined by "
            "subtracting 6 from the number of yellow flowers.",
            "The pattern is multiplicative because the number of yellow flowers is determined by "
            "multiplying the number of red flowers by 4.",
            "The pattern is multiplicative because the number of red flowers is determined by "
            "dividing the number of yellow flowers by 4.",
        ),
        (
            Wording.PATTERN_TO,
            None,
            "The relationship is additive because the pattern is to add 6 to each x-value in "
            "order to get the corresponding y-value.",
            "The relationship is additive because the pattern is to subtract 6 from each x-value "
            "in order to get the corresponding y-value.",
            "The relationship is multiplicative because the pattern is to multiply each x-value "
            "by 4 in order to get the corresponding y-value.",
            "The relationship is multiplicative because the pattern is to divide each x-value by "
            "4 in order to get the corresponding y-value.",
        ),
        (
            Wording.PATTERN_TO,
            FLOWERS,
            "The relationship is additive because the pattern is to add 6 to the number of red "
            "flowers in order to get the number of yellow flowers.",
            "The relationship is additive because the pattern is to subtract 6 from the number "
            "of yellow flowers in order to get the number of red flowers.",
            "The relationship is multiplicative because the pattern is to multiply the number of "
            "red flowers by 4 in order to get the number of yellow flowers.",
            "The relationship is multiplicative because the pattern is to divide the number of "
            "yellow flowers by 4 in order to get the number of red flowers.",
        ),
    ],
)
def test_statement_text_gives_a_rule_of_each_operation_in_each_wording(
    wording: Wording,
    context: TableContext | None,
    adding: str,
    subtracting: str,
    multiplying: str,
    dividing: str,
) -> None:
    """
    The true statements of y = x + 6, y = x - 6, y = 4x and y = x / 4, about values or a story's
    quantities, the larger as x under subtracting and dividing. No statement shows the pairs,
    left empty here.
    """
    questions = [
        PatternKindQuestionData(
            operation,
            number,
            Statement(operation, Reason.RULE, operation, number),
            (),
            KindForm.STATEMENT,
            wording,
            context=context,
        )
        for operation, number in (
            (ADD, Decimal("6")),
            (SUBTRACT, Decimal("6")),
            (MULTIPLY, Decimal("4")),
            (DIVIDE, Decimal("4")),
        )
    ]
    assert [statement_text(data, data.answer) for data in questions] == [
        adding,
        subtracting,
        multiplying,
        dividing,
    ]


@pytest.mark.parametrize(
    ("data", "statement", "expected"),
    [
        (
            KIND_STATEMENT,
            Statement(MULTIPLY, Reason.RULE, ADD, Decimal("6")),
            "The pattern is multiplicative because the y-values are 6 more than the "
            "corresponding x-values.",
        ),
        (
            KIND_DIAGRAM,
            Statement(DIVIDE, Reason.GREATER),
            "The relationship shown is a multiplicative pattern because each y-value is less "
            "than the corresponding x-value.",
        ),
        # an additive money story: a number added has a dollar sign, one multiplied by hasn't
        (
            KIND_SENTENCE,
            Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("2.5")),
            "The pattern is multiplicative because the regular price is 2.5 times the sale price.",
        ),
        # a rule in its longer wording, in a table across the page and in a diagram
        (
            KIND_COMPLETION,
            Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("4"), longer=True),
            "The relationship shown is a multiplicative pattern because the number of packages "
            "is multiplied by 4 in order to get the number of socks in every column of the "
            "table.",
        ),
        (
            KIND_DIAGRAM,
            Statement(SUBTRACT, Reason.RULE, SUBTRACT, Decimal("7"), longer=True),
            "The relationship shown is an additive pattern because each x-value is decreased by "
            "7 in order to create the corresponding y-value in every pair of the diagram.",
        ),
    ],
)
def test_statement_text_takes_its_kind_and_reason_from_the_statement_true_or_not(
    data: PatternKindQuestionData, statement: Statement, expected: str
) -> None:
    """The statement's own kind and reason, whatever the pattern's, in the question's wording."""
    assert statement_text(data, statement) == expected


@pytest.mark.parametrize(
    ("data", "longer", "step", "factor", "greater", "less", "x_step", "x_multiple"),
    [
        (
            KIND_STATEMENT,
            False,
            Decimal("2"),
            Decimal("2"),
            "each y-value is greater than the corresponding x-value",
            "each x-value is less than the corresponding y-value",
            "each x-value increases by 2",
            "each x-value is a multiple of 2",
        ),
        (
            KIND_STATEMENT,
            True,
            Decimal("2"),
            Decimal("2"),
            "each y-value is greater than the corresponding x-value in every row of the table",
            "each x-value is less than the corresponding y-value in every row of the table",
            "each x-value in the table increases by 2 from one row to the next",
            "each x-value in the table can be divided by 2 with no remainder",
        ),
        # y less than x, and x decreasing down the table
        (
            KIND_CIRCLE,
            False,
            Decimal("-8"),
            Decimal("8"),
            "each output value is less than the corresponding input value",
            "each input value is greater than the corresponding output value",
            "each input value decreases by 8",
            "each input value is a multiple of 8",
        ),
        (
            KIND_DIAGRAM,
            True,
            Decimal("3"),
            Decimal("3"),
            "each y-value is less than the corresponding x-value in every pair of the diagram",
            "each x-value is greater than the corresponding y-value in every pair of the diagram",
            "each x-value in the diagram increases by 3 from one pair to the next",
            "each x-value in the diagram can be divided by 3 with no remainder",
        ),
        # a story's table across the page: its pairs are columns
        (
            PatternKindQuestionData(
                MULTIPLY,
                Decimal("4"),
                Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("4")),
                pairs(("2", "8"), ("4", "16"), ("6", "24")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.STORY_TABLE,
                table_form=TableForm.ACROSS,
                context=SOCKS,
            ),
            False,
            Decimal("2"),
            Decimal("2"),
            "the number of socks is always greater than the number of packages",
            "the number of packages is always less than the number of socks",
            "the number of packages increases by 2 each time",
            "the number of packages is always a multiple of 2",
        ),
        (
            PatternKindQuestionData(
                MULTIPLY,
                Decimal("4"),
                Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("4")),
                pairs(("2", "8"), ("4", "16"), ("6", "24")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.STORY_TABLE,
                table_form=TableForm.ACROSS,
                context=SOCKS,
            ),
            True,
            Decimal("2"),
            Decimal("2"),
            "the number of socks is greater than the number of packages in every column of the "
            "table",
            "the number of packages is less than the number of socks in every column of the table",
            "the number of packages in the table increases by 2 from one column to the next",
            "the number of packages in the table can always be divided by 2 with no remainder",
        ),
        # a story's graph, y less than x
        (
            PatternKindQuestionData(
                DIVIDE,
                Decimal("2"),
                Statement(DIVIDE, Reason.RULE, DIVIDE, Decimal("2")),
                pairs(("2", "1"), ("4", "2"), ("6", "3")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.STORY_GRAPH,
                context=ORANGES,
                grid=TEN_BY_TEN,
            ),
            False,
            Decimal("2"),
            Decimal("2"),
            "the number of bags is always less than the number of oranges",
            "the number of oranges is always greater than the number of bags",
            "the number of oranges increases by 2 each time",
            "the number of oranges is always a multiple of 2",
        ),
        (
            PatternKindQuestionData(
                DIVIDE,
                Decimal("2"),
                Statement(DIVIDE, Reason.RULE, DIVIDE, Decimal("2")),
                pairs(("2", "1"), ("4", "2"), ("6", "3")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.STORY_GRAPH,
                context=ORANGES,
                grid=TEN_BY_TEN,
            ),
            True,
            Decimal("2"),
            Decimal("2"),
            "the number of bags is less than the number of oranges at every point on the graph",
            "the number of oranges is greater than the number of bags at every point on the graph",
            "the number of oranges on the graph increases by 2 from one point to the next",
            "the number of oranges on the graph can always be divided by 2 with no remainder",
        ),
        # a graph without a story
        (
            PatternKindQuestionData(
                ADD,
                Decimal("3"),
                Statement(ADD, Reason.RULE, ADD, Decimal("3")),
                pairs(("2", "5"), ("4", "7"), ("6", "9")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.GRAPH,
                grid=TEN_BY_TEN,
            ),
            True,
            Decimal("2"),
            Decimal("2"),
            "each y-coordinate is greater than the corresponding x-coordinate at every point on "
            "the graph",
            "each x-coordinate is less than the corresponding y-coordinate at every point on the "
            "graph",
            "each x-coordinate on the graph increases by 2 from one point to the next",
            "each x-coordinate on the graph can be divided by 2 with no remainder",
        ),
        # an additive money story: a step is an amount of money, a factor isn't
        (
            PatternKindQuestionData(
                ADD,
                Decimal("2.5"),
                Statement(ADD, Reason.RULE, ADD, Decimal("2.5")),
                pairs(("10", "12.5"), ("20", "22.5"), ("30", "32.5")),
                KindForm.STATEMENT,
                Wording.CREATE,
                shown=PatternShown.STORY_TABLE,
                context=PATTERN_SALE,
            ),
            False,
            Decimal("10"),
            Decimal("10"),
            "the regular price is always greater than the sale price",
            "the sale price is always less than the regular price",
            "the sale price increases by $10 each time",
            "the sale price is always a multiple of 10",
        ),
    ],
)
def test_reason_text_gives_each_fact_about_the_pairs_shorter_or_saying_where_it_holds(
    data: PatternKindQuestionData,
    longer: bool,
    step: Decimal,
    factor: Decimal,
    greater: str,
    less: str,
    x_step: str,
    x_multiple: str,
) -> None:
    """
    The four facts, y compared with x, x with y, x's step and x's factor, the comparisons turned
    round where y is less than x. The longer wording says where each holds: in every row of a
    table down the page, column of one across it, pair of a diagram or point on a graph.
    """
    statements = [
        Statement(ADD, Reason.GREATER, longer=longer),
        Statement(ADD, Reason.LESS, longer=longer),
        Statement(ADD, Reason.X_STEP, number=step, longer=longer),
        Statement(ADD, Reason.X_MULTIPLE, number=factor, longer=longer),
    ]
    assert [reason_text(data, statement) for statement in statements] == [
        greater,
        less,
        x_step,
        x_multiple,
    ]


@pytest.mark.parametrize(
    ("statement", "message"),
    [
        (
            Statement(ADD, Reason.RULE, None, Decimal("6")),
            "A rule as a reason needs its operation and number.",
        ),
        (Statement(ADD, Reason.RULE, ADD), "A rule as a reason needs its operation and number."),
        (Statement(ADD, Reason.X_STEP), "A step or a multiple as a reason needs its number."),
        (Statement(ADD, Reason.X_MULTIPLE), "A step or a multiple as a reason needs its number."),
    ],
)
def test_reason_text_errors(statement: Statement, message: str) -> None:
    with pytest.raises(ValueError) as error:
        reason_text(KIND_STATEMENT, statement)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            KIND_STATEMENT,
            "The pattern is ______ because the y-values are ______ the corresponding x-values.",
        ),
        (
            KIND_SENTENCE,
            "The pattern is ______ because the regular price is ______ the sale price.",
        ),
        (
            KIND_DIAGRAM,
            "The relationship shown is ______ pattern because each x-value is ______ in order to "
            "create the corresponding y-value.",
        ),
        (
            KIND_COMPLETION,
            "The relationship shown is ______ pattern because the number of packages is ______ "
            "in order to get the number of socks.",
        ),
    ],
)
def test_sentence_with_blanks_leaves_out_the_kind_with_any_article_and_the_rules_words(
    data: PatternKindQuestionData, expected: str
) -> None:
    """The wording's sentence, ``blank`` for its kind and for its rule's words."""
    assert sentence_with_blanks(data, blank="______") == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (KIND_EXPLAIN, "<Wording.DETERMINED: 'determined'>"),
        (KIND_STORY_GRAPH, "<Wording.PATTERN_TO: 'pattern_to'>"),
    ],
)
def test_sentence_with_blanks_errors(data: PatternKindQuestionData, message: str) -> None:
    with pytest.raises(KeyError) as error:
        sentence_with_blanks(data)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operation", "wording", "context", "expected"),
    [
        (
            ADD,
            Wording.MORE_THAN,
            None,
            "The pattern is (additive / multiplicative) because the y-values are ______ (more "
            "than / times) the corresponding x-values.",
        ),
        (
            MULTIPLY,
            Wording.MORE_THAN,
            SOCKS,
            "The pattern is (additive / multiplicative) because the number of socks is ______ "
            "(more than / times) the number of packages.",
        ),
        (
            MULTIPLY,
            Wording.CREATE,
            None,
            "The relationship shown is (an additive / a multiplicative) pattern because each "
            "x-value is (increased / multiplied) by ______ in order to create the corresponding "
            "y-value.",
        ),
        (
            DIVIDE,
            Wording.CREATE,
            SOCKS,
            "The relationship shown is (an additive / a multiplicative) pattern because the "
            "number of socks is (decreased / divided) by ______ in order to get the number of "
            "packages.",
        ),
        (
            ADD,
            Wording.SUM_PRODUCT,
            None,
            "The pattern is (additive / multiplicative) because the y-value is the (sum / "
            "product) of ______ and the x-value.",
        ),
        (
            MULTIPLY,
            Wording.SUM_PRODUCT,
            SOCKS,
            "The pattern is (additive / multiplicative) because the number of socks is the (sum "
            "/ product) of ______ and the number of packages.",
        ),
        # the order of a difference or a quotient matters: x first
        (
            SUBTRACT,
            Wording.SUM_PRODUCT,
            None,
            "The pattern is (additive / multiplicative) because the y-value is the (difference / "
            "quotient) of the x-value and ______.",
        ),
        (
            DIVIDE,
            Wording.SUM_PRODUCT,
            SOCKS,
            "The pattern is (additive / multiplicative) because the number of packages is the "
            "(difference / quotient) of the number of socks and ______.",
        ),
    ],
)
def test_circle_sentence_offers_both_kinds_and_the_operations_of_the_patterns_direction(
    operation: Operation, wording: Wording, context: TableContext | None, expected: str
) -> None:
    """
    Both kinds to circle, additive first, and the words of adding and multiplying, or where y is
    less than x, of subtracting and dividing, with a blank for the number. The sentence shows
    neither the rule's number nor the pairs, left empty here.
    """
    data = PatternKindQuestionData(
        operation,
        Decimal("4"),
        Statement(operation, Reason.RULE, operation, Decimal("4")),
        (),
        KindForm.CIRCLE,
        wording,
        context=context,
    )
    assert circle_sentence(data) == expected


@pytest.mark.parametrize(
    ("operation", "wording", "message"),
    [
        (ADD, Wording.DETERMINED, "<Wording.DETERMINED: 'determined'>"),
        (MULTIPLY, Wording.PATTERN_TO, "<Wording.PATTERN_TO: 'pattern_to'>"),
        # "4 ______" has no word for dividing
        (SUBTRACT, Wording.MORE_THAN, "<Operation.DIVIDE: 'divide'>"),
    ],
)
def test_circle_sentence_errors(operation: Operation, wording: Wording, message: str) -> None:
    data = PatternKindQuestionData(
        operation,
        Decimal("4"),
        Statement(operation, Reason.RULE, operation, Decimal("4")),
        (),
        KindForm.CIRCLE,
        wording,
    )
    with pytest.raises(KeyError) as error:
        circle_sentence(data)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("data", "statement", "expected"),
    [
        (
            KIND_COMPLETION,
            Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("4")),
            "a multiplicative; multiplied by 4",
        ),
        # a kind that isn't its rule's
        (
            KIND_COMPLETION,
            Statement(ADD, Reason.RULE, MULTIPLY, Decimal("4")),
            "an additive; multiplied by 4",
        ),
        (
            KIND_DIAGRAM,
            Statement(SUBTRACT, Reason.RULE, SUBTRACT, Decimal("7")),
            "an additive; decreased by 7",
        ),
        (
            KIND_DIAGRAM,
            Statement(DIVIDE, Reason.RULE, DIVIDE, Decimal("3")),
            "a multiplicative; divided by 3",
        ),
        (
            KIND_SENTENCE,
            Statement(ADD, Reason.RULE, ADD, Decimal("2.5")),
            "additive; $2.50 more than",
        ),
        (
            KIND_SENTENCE,
            Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("1.5")),
            "multiplicative; 1.5 times",
        ),
    ],
)
def test_completion_text_is_the_kind_then_the_rules_words_as_the_sentence_takes_them(
    data: PatternKindQuestionData, statement: Statement, expected: str
) -> None:
    """The words for the sentence's two blanks, the kind with an article where the lead has one."""
    assert completion_text(data, statement) == expected


@pytest.mark.parametrize(
    "statement",
    [
        Statement(ADD, Reason.GREATER),
        Statement(ADD, Reason.X_STEP, number=Decimal("2")),
        Statement(ADD, Reason.RULE, ADD),
    ],
)
def test_completion_text_errors(statement: Statement) -> None:
    with pytest.raises(ValueError) as error:
        completion_text(KIND_COMPLETION, statement)
    assert str(error.value) == "A sentence is completed with a rule."


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (KIND_DIAGRAM, ()),
        # to circle words: the numbers alone
        (KIND_CIRCLE, ("2", "4", "6", "18")),
        # to complete: the kinds, then the rules' words
        (
            KIND_SENTENCE,
            (
                "additive",
                "multiplicative",
                "$2.50 more than",
                "$3.50 more than",
                "1.5 times",
                "2.5 times",
            ),
        ),
        (
            PatternKindQuestionData(
                DIVIDE,
                Decimal("4"),
                Statement(DIVIDE, Reason.RULE, DIVIDE, Decimal("4")),
                pairs(("8", "2"), ("12", "3")),
                KindForm.SENTENCE,
                Wording.CREATE,
                bank=(
                    (SUBTRACT, Decimal("6")),
                    (SUBTRACT, Decimal("9")),
                    (DIVIDE, Decimal("3")),
                    (DIVIDE, Decimal("4")),
                ),
            ),
            (
                "an additive",
                "a multiplicative",
                "decreased by 6",
                "decreased by 9",
                "divided by 3",
                "divided by 4",
            ),
        ),
    ],
)
def test_kind_bank_texts_are_the_kinds_and_rules_words_or_the_numbers_beside_words_to_circle(
    data: PatternKindQuestionData, expected: tuple[str, ...]
) -> None:
    """The bank in its order, as the sentence's blanks take it; empty without a bank."""
    assert kind_bank_texts(data) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            KIND_SENTENCE,
            "The pattern is additive because the regular price is $2.50 more than the sale price.",
        ),
        (
            KIND_CIRCLE,
            "The pattern is multiplicative because the output value is the quotient of the input "
            "value and 4.",
        ),
        (
            KIND_EXPLAIN,
            "The pattern is additive because each y-coordinate is determined by subtracting 3 "
            "from the corresponding x-coordinate.",
        ),
        # the true statement in its longer wording among the choices
        (
            KIND_STORY_GRAPH,
            "The relationship is multiplicative because the pattern is to divide the number of "
            "oranges by 2 in order to get the number of bags at every point on the graph.",
        ),
        # a noun with the story's name in it
        (
            PatternKindQuestionData(
                MULTIPLY,
                Decimal("2"),
                Statement(MULTIPLY, Reason.RULE, MULTIPLY, Decimal("2")),
                pairs(("1", "2"), ("2", "4")),
                KindForm.EXPLAIN,
                Wording.MORE_THAN,
                shown=PatternShown.STORY_TABLE,
                context=READING,
                name="Ana",
            ),
            "The pattern is multiplicative because the number of books Ana reads is 2 times the "
            "number of months.",
        ),
    ],
)
def test_kind_solution_is_the_true_statement_in_the_questions_wording(
    data: PatternKindQuestionData, expected: str
) -> None:
    """The answer key's entry for every form: the pattern's kind, with its rule as the reason."""
    assert kind_solution(data) == expected


@pytest.mark.parametrize(
    ("data", "expected_title", "expected_headings", "expected_rows"),
    [
        (
            NUMBER_TABLE,
            "Packages of Socks",
            ("Number of Packages", "Number of Socks"),
            (("3", "24"), ("5", "40"), ("9", "72")),
        ),
        # y less than x: the larger quantity first; every number in a money column has cents
        (
            NUMBER_ACROSS,
            "Book Sale",
            ("Regular Price ($)", "Sale Price ($)"),
            (("13.50", "4.50"), ("15.00", "6.00"), ("20.50", "11.50")),
        ),
        (
            NUMBER_LISTS,
            "Class Party",
            ("List X", "List Y"),
            (("2", "14"), ("5", "17"), ("9", "21")),
        ),
        # a name in the title; a graph's axes are titled as a table is headed
        (
            NUMBER_GRAPH,
            "Ana's Reading",
            ("Number of Months", "Books Read"),
            (("2", "4"), ("3", "6"), ("5", "10")),
        ),
        # money, but no number in either column has cents
        (
            PatternNumberQuestionData(
                ADD,
                Decimal("9"),
                pairs(("4", "13"), ("6", "15"), ("1200", "1209")),
                PATTERN_SALE,
                "The sale price of each book is the same amount less than the regular price.",
            ),
            "Book Sale",
            ("Sale Price ($)", "Regular Price ($)"),
            (("4", "13"), ("6", "15"), ("1,200", "1,209")),
        ),
        # only the column holding cents is written with them
        (
            PatternNumberQuestionData(
                ADD,
                Decimal("2.5"),
                pairs(("4", "6.5"), ("6", "8.5"), ("7", "9.5")),
                PATTERN_SALE,
                "The sale price of each book is the same amount less than the regular price.",
            ),
            "Book Sale",
            ("Sale Price ($)", "Regular Price ($)"),
            (("4", "6.50"), ("6", "8.50"), ("7", "9.50")),
        ),
    ],
)
def test_number_title_headings_and_rows_are_the_storys_or_list_x_and_list_y(
    data: PatternNumberQuestionData,
    expected_title: str,
    expected_headings: tuple[str, str],
    expected_rows: tuple[tuple[str, str], ...],
) -> None:
    """
    A question asking for a rule's number titles its pairs with its story's title and heads them
    with its quantities, x's first, or a mapping diagram's with List X and List Y; its pairs are
    in the order shown, amounts of money with cents throughout a column holding any.
    """
    found = number_title(data), number_headings(data), number_rows(data)
    assert found == (expected_title, expected_headings, expected_rows)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            NUMBER_TABLE,
            "Each package has the same number of socks. The table shows the relationship between "
            "the number of packages and the number of socks. How many socks are in each package?",
        ),
        # x is the larger quantity
        (
            NUMBER_ACROSS,
            "The sale price of each book is the same amount less than the regular price. The "
            "table shows the relationship between the regular price and the sale price. How much "
            "less than the regular price is each sale price?",
        ),
        (
            NUMBER_LISTS,
            "There were some cookies at a party before any students arrived. Each student brings "
            "1 cookie. List X shows the number of students who have arrived, and List Y shows the "
            "number of cookies at the party. How many cookies were there before any students "
            "arrived?",
        ),
        (
            NUMBER_GRAPH,
            "Ana reads the same number of books every month. The graph shows the relationship "
            "between the number of months and the number of books Ana reads. How many books does "
            "Ana read every month?",
        ),
        (
            PatternNumberQuestionData(
                SUBTRACT,
                Decimal("12"),
                pairs(("14", "2"), ("17", "5"), ("21", "9")),
                PARTY,
                PARTY.situations[0],
                table_form=TableForm.LISTS,
            ),
            "There were some cookies at a party before any students arrived. Each student brings "
            "the same number of cookies. List X shows the number of cookies at the party, and "
            "List Y shows the number of students who have arrived. How many cookies were there "
            "before any students arrived?",
        ),
    ],
)
def test_number_prompt_tells_the_story_says_what_is_shown_and_asks_its_question(
    data: PatternNumberQuestionData, expected: str
) -> None:
    """
    The situation in the wording drawn, what the table or graph relates or each list of a mapping
    diagram shows, x's quantity first, and the story's question, any name filled in.
    """
    assert number_prompt(data) == expected


@pytest.mark.parametrize(
    ("data", "options", "expected_line", "expected_texts"),
    [
        (NUMBER_TABLE, ["8", "16"], "______ socks", ("8 socks", "16 socks")),
        # 1 of a thing; a decimal or thousands of them
        (
            NUMBER_LISTS,
            ["1", "12", "1.5", "1200"],
            "______ cookies",
            ("1 cookie", "12 cookies", "1.5 cookies", "1,200 cookies"),
        ),
        # every amount has cents if any does
        (NUMBER_ACROSS, ["9", "4.5"], "$______", ("$9.00", "$4.50")),
        (NUMBER_ACROSS, ["9", "7", "1"], "$______", ("$9", "$7", "$1")),
        (NUMBER_CENTS, ["3.3", "0.25", "13"], "$______", ("$3.30", "$0.25", "$13.00")),
        (
            PatternNumberQuestionData(
                MULTIPLY,
                Decimal("4"),
                pairs(("2", "8"), ("3", "12"), ("5", "20")),
                FLOWERS,
                "Each vase has more yellow flowers than red flowers.",
            ),
            ["4", "6"],
            "______ times as many",
            ("4 times as many", "6 times as many"),
        ),
    ],
)
def test_amounts_to_write_or_to_choose_have_the_storys_unit(
    data: PatternNumberQuestionData,
    options: list[str],
    expected_line: str,
    expected_texts: tuple[str, ...],
) -> None:
    """
    The line to write the rule's number on stands beside its unit, or after a dollar sign, and so
    does each number to choose, its unit agreeing with it.
    """
    texts = number_choice_texts(data, [Decimal(option) for option in options])
    assert (amount_line(data), texts) == (expected_line, expected_texts)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            NUMBER_TABLE,
            TileQuestion(
                prompt="Each package has the same number of socks. The table shows the "
                "relationship between the number of packages and the number of socks. How many "
                "socks are in each package?",
                answer="8",
                solution=("8 socks; y = 8x",),
            ),
        ),
        (
            NUMBER_FRACTION_BAR,
            TileQuestion(
                prompt="Each package has the same number of socks. The table shows the "
                "relationship between the number of socks and the number of packages. How many "
                "socks are in each package?",
                answer="8",
                solution=("8 socks; y = ", VariableFraction("x", 8)),
            ),
        ),
        (
            NUMBER_LISTS,
            TileQuestion(
                prompt="There were some cookies at a party before any students arrived. Each "
                "student brings 1 cookie. List X shows the number of students who have arrived, "
                "and List Y shows the number of cookies at the party. How many cookies were "
                "there before any students arrived?",
                answer="12",
                solution=("12 cookies; y = x + 12",),
            ),
        ),
        # money: the tile leaves out the final zero, or the cents of a whole number, that the
        # answer key keeps
        (
            NUMBER_CENTS,
            TileQuestion(
                prompt="The sale price of each book is the same amount less than the regular "
                "price. The table shows the relationship between the sale price and the regular "
                "price. How much less than the regular price is each sale price?",
                answer="3.3",
                solution=("$3.30; y = x + 3.3",),
            ),
        ),
        (
            NUMBER_ACROSS,
            TileQuestion(
                prompt="The sale price of each book is the same amount less than the regular "
                "price. The table shows the relationship between the regular price and the sale "
                "price. How much less than the regular price is each sale price?",
                answer="9",
                solution=(f"$9.00; y = x {MINUS} 9",),
            ),
        ),
        # whole dollars throughout: no cents in the answer key either
        (
            PatternNumberQuestionData(
                ADD,
                Decimal("9"),
                pairs(("4", "13"), ("6", "15"), ("7", "16")),
                PATTERN_SALE,
                "The sale price of each book is the same amount less than the regular price.",
            ),
            TileQuestion(
                prompt="The sale price of each book is the same amount less than the regular "
                "price. The table shows the relationship between the sale price and the regular "
                "price. How much less than the regular price is each sale price?",
                answer="9",
                solution=("$9; y = x + 9",),
            ),
        ),
        # one cookie; no fraction bar
        (
            PatternNumberQuestionData(
                SUBTRACT,
                Decimal("1"),
                pairs(("3", "2"), ("5", "4"), ("6", "5")),
                PARTY,
                "There were some cookies at a party before any students arrived. Each student "
                "brings 1 cookie.",
            ),
            TileQuestion(
                prompt="There were some cookies at a party before any students arrived. Each "
                "student brings 1 cookie. The table shows the relationship between the number of "
                "cookies at the party and the number of students who have arrived. How many "
                "cookies were there before any students arrived?",
                answer="1",
                solution=(f"1 cookie; y = x {MINUS} 1",),
            ),
        ),
        (
            PatternNumberQuestionData(
                DIVIDE,
                Decimal("8"),
                pairs(("24", "3"), ("40", "5"), ("72", "9")),
                SOCKS,
                "Each package has the same number of socks.",
            ),
            TileQuestion(
                prompt="Each package has the same number of socks. The table shows the "
                "relationship between the number of socks and the number of packages. How many "
                "socks are in each package?",
                answer="8",
                solution=(f"8 socks; y = x {DIVIDED_BY} 8",),
            ),
        ),
    ],
)
def test_number_tile_question_and_solution_give_the_number_alone_then_with_its_unit_and_rule(
    data: PatternNumberQuestionData, expected: TileQuestion
) -> None:
    """
    The tile question's prompt is the question's; its answer the rule's number with no unit and
    no trailing zeros; and its solution, the answer key's entry with or without tiles, the amount
    and the rule's equation.
    """
    assert (number_tile_question(data), number_solution_pieces(data)) == (
        expected,
        expected.solution,
    )


@pytest.mark.parametrize("operation", [ADD, SUBTRACT, MULTIPLY, DIVIDE])
def test_every_story_in_the_bank_asks_for_its_number_with_every_slot_filled_and_never_states_it(
    operation: Operation,
) -> None:
    """
    Each story of the operation, in each of its wordings, set out down, across, as a mapping
    diagram and on a graph, has a title, headings, text, amounts and solution with no brace left
    in them; no wording nor its question has a slot for the number asked for.
    """
    broken = []
    for context in CONTEXTS[ADD if operation in (ADD, SUBTRACT) else MULTIPLY]:
        for situation in context.situations:
            for form, grid in [*((form, None) for form in TableForm), (TableForm.DOWN, TEN_BY_TEN)]:
                data = PatternNumberQuestionData(
                    *(operation, Decimal(2), pairs(("4", "2")), context, situation, "Ana"),
                    table_form=form,
                    grid=grid,
                )
                tile = number_tile_question(data)
                texts = [
                    *(number_title(data), *number_headings(data), tile.prompt, amount_line(data)),
                    *number_choice_texts(data, [Decimal(1), Decimal(2)]),
                    *(str(piece) for piece in tile.solution),
                ]
                if any("{" in text or "}" in text for text in texts):
                    broken.append(texts)
            if any(slot in situation + context.question for slot in ("{n}", "{n:")):
                broken.append([situation, context.question])
    assert broken == []
