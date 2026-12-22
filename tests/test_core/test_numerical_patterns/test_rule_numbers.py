"""
Tests for generating questions that ask for the number in a story's rule: whole questions with
``random`` scripted; the numbers each mistake reads as the rule's and the three drawn from them;
the rules every question keeps over many real draws, to write, to choose and on a self-check
tiles sheet; how many different numbers there are; and the requests the generator refuses.
"""

from collections import Counter
from decimal import Decimal
from typing import Any

import pytest

from core.basic_operations.data import Operation
from core.numerical_patterns import generator, rule_numbers
from core.numerical_patterns.data import (
    NumberPairs,
    PatternNumberQuestion,
    PatternNumberQuestionData,
    PatternShown,
    QuadrantGrid,
    TableForm,
)
from core.numerical_patterns.rule_numbers import (
    count_possible_rule_numbers,
    generate_rule_number_questions,
)
from core.question import FreeResponse, MultipleChoice, Question
from core.table_contexts import TableContext
from tests.data import GIFTS, PARTY, PATTERN_SALE, READING, SOCKS, pairs
from tests.helpers import (
    choice_returns,
    decimal_places,
    increasing,
    on_grid,
    pattern_limits,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
TABLE, STORY_TABLE, GRAPH, STORY_GRAPH = PatternShown
DOWN, ACROSS, LISTS = TableForm


@pytest.mark.parametrize(
    (
        "operation",
        "shown",
        "form",
        "multiple_choice",
        "decimal_x",
        "largest_number",
        "contexts",
        "randoms",
        "chosen",
        "ranged",
        "expected",
    ),
    [
        pytest.param(
            *(ADD, [STORY_TABLE], LISTS, False, False, 100, (SOCKS, PARTY)),
            [0.9],
            # a whole number; no fraction bar; three pairs; the second wording
            [(ADD, 0), False, 3, PARTY.situations[1]],
            [11],
            Question(
                PatternNumberQuestionData(
                    ADD,
                    Decimal(12),
                    # x from 1, as 0 beside 12 would show the answer
                    pairs(("1", "13"), ("2", "14"), ("3", "15")),
                    PARTY,
                    "There were some cookies at a party before any students arrived. Each "
                    "student brings 1 cookie.",
                    None,
                    LISTS,
                ),
                FreeResponse(),
            ),
            id="y = x + 12 in a mapping diagram, written",
        ),
        pytest.param(
            *(SUBTRACT, [STORY_TABLE], ACROSS, True, False, 100, (SOCKS, GIFTS)),
            # evenly spaced; then every mistake alike, so the heaviest come first
            [0.1, *[0.5] * 7],
            [(SUBTRACT, 0), True, 3, 3, GIFTS.situations[0], "Maria"],
            [11, 1],
            Question(
                PatternNumberQuestionData(
                    SUBTRACT,
                    Decimal(12),
                    pairs(("14", "2"), ("17", "5"), ("20", "8")),
                    GIFTS,
                    "{name} sends the same number of free gifts with each order.",
                    "Maria",
                    ACROSS,
                    # a fraction bar is for dividing only
                    fraction_bar=False,
                ),
                # 5 - 2 = 3 and 8 - 2 = 6; then 14 - 3 = 11
                MultipleChoice((Decimal(11), Decimal(6), Decimal(3), Decimal(12)), frozenset({3})),
            ),
            id="y = x - 12 across the page, lettered",
        ),
        pytest.param(
            *(MULTIPLY, [TABLE, STORY_GRAPH, GRAPH], LISTS, False, False, 100, (SOCKS, READING)),
            [],
            [(MULTIPLY, 0), Decimal(2), False, 3, READING.situations[0], "Jamal"],
            [],
            Question(
                PatternNumberQuestionData(
                    MULTIPLY,
                    Decimal(2),
                    pairs(("2", "4"), ("3", "6"), ("4", "8")),
                    READING,
                    "{name} reads the same number of books every month.",
                    "Jamal",
                    DOWN,
                    QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=9),
                ),
                FreeResponse(),
            ),
            id="y = 2x on a graph, the ways without a story ignored",
        ),
        pytest.param(
            *(DIVIDE, [STORY_TABLE], DOWN, True, True, 100, (READING, SOCKS)),
            [0.9, *[0.5] * 7],
            [(DIVIDE, 0), True, 3, SOCKS.situations[0]],
            [6],
            Question(
                PatternNumberQuestionData(
                    DIVIDE,
                    Decimal(8),
                    # y from 2, as 8 beside 1 would show the answer; whole, though decimal
                    # x-values are asked for, as finding 8 would divide by one
                    pairs(("16", "2"), ("24", "3"), ("32", "4")),
                    SOCKS,
                    "Each package has the same number of socks.",
                    fraction_bar=True,
                ),
                # 4 - 2 = 2; 16 copied; 8 - 1 = 7
                MultipleChoice((Decimal(7), Decimal(16), Decimal(2), Decimal(8)), frozenset({3})),
            ),
            id="y = x / 8 with a fraction bar, lettered",
        ),
        pytest.param(
            *(ADD, [STORY_TABLE], DOWN, False, False, 12, (PARTY,)),
            [0.9],
            # five pairs drawn, but y = x + 8 up to 12 has four from x = 1
            [(ADD, 0), False, 5, PARTY.situations[0]],
            [7],
            Question(
                PatternNumberQuestionData(
                    ADD,
                    Decimal(8),
                    pairs(("1", "9"), ("2", "10"), ("3", "11"), ("4", "12")),
                    PARTY,
                    "There were some cookies at a party before any students arrived. Each "
                    "student brings the same number of cookies.",
                ),
                FreeResponse(),
            ),
            id="as many pairs as small limits leave room for",
        ),
        pytest.param(
            # cookies are whole, so the next story, of money, is taken
            *(ADD, [STORY_TABLE], DOWN, False, True, 100, (PATTERN_SALE, PARTY)),
            [0.9],
            [(ADD, 0), False, 3, PATTERN_SALE.situations[0]],
            [2],
            Question(
                PatternNumberQuestionData(
                    ADD,
                    Decimal(3),
                    pairs(("1.01", "4.01"), ("1.02", "4.02"), ("1.03", "4.03")),
                    PATTERN_SALE,
                    "The sale price of each book is the same amount less than the regular price.",
                ),
                FreeResponse(),
            ),
            id="decimal x-values",
        ),
    ],
)
def test_a_question_of_each_rule_is_made_as_drawn(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    shown: list[PatternShown],
    form: TableForm,
    multiple_choice: bool,
    decimal_x: bool,
    largest_number: int,
    contexts: tuple[TableContext, ...],
    randoms: list[float],
    chosen: list[Any],
    ranged: list[int],
    expected: PatternNumberQuestion,
) -> None:
    """
    One question with a whole rule number is the whole question its draws describe, for each rule
    and each way of showing the pairs.

    - ``generator.CONTEXTS``: ``contexts`` for both decks, taken from the last.
    - ``random.random``: for a table, below 0.5 for evenly spaced; then, lettered, each mistake's
      place in the draw.
    - ``random.choice``: the kind of rule, a graph's number, the fraction bar, how many pairs or
      points, an even table's gap, the story's wording and a name for a story with one.
    - ``random.randrange``: a table's rule number, then an even table's start, by index.
    - ``random.sample``: the first, so x-values from the lowest, and mistakes' numbers in order.
    - ``random.shuffle``: reverses, so the right choice comes last.
    """
    monkeypatch.setattr(generator, "CONTEXTS", {ADD: contexts, MULTIPLY: contexts})
    random_returns(monkeypatch, randoms)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    questions = generate_rule_number_questions(
        1,
        operations=[operation],
        rule_places=[0],
        shown=shown,
        forms=[form],
        multiple_choice=multiple_choice,
        decimal_x=decimal_x,
        largest_number=largest_number,
        fraction_bars=[False, True],
    )
    assert questions == [expected]


@pytest.mark.parametrize(
    ("rule", "number", "forward", "expected"),
    [
        (
            ADD,
            "12",
            pairs(("2", "14"), ("5", "17"), ("9", "21")),
            {
                "copied": ["14", "2", "9"],
                "one pair": ["7"],  # 14 / 2; 17 / 5 and 21 / 9 aren't whole or a half
                "change": ["3", "7", "4"],
                "slip": ["11", "13", "10", "14", "2", "22"],
                "counted back": ["11", "8"],  # 14 - 3, then 3 more
                "mixed rows": ["9", "15", "8", "16"],  # 14 - 5, 17 - 2, 17 - 9, 21 - 5
                "added": ["16", "22", "30"],
            },
        ),
        (
            ADD,
            "2.5",
            pairs(("1", "3.5"), ("4", "6.5"), ("6", "8.5")),
            {
                "copied": ["3.5", "1", "6"],
                "one pair": ["3.5"],
                "change": ["3", "5", "2"],
                "slip": ["1.5", "3.5", "0.5", "4.5", "2.4", "2.6", "-7.5", "12.5"],
                "counted back": ["0.5", "-2.5"],
                "mixed rows": ["-0.5", "5.5", "0.5", "4.5"],
                "added": ["4.5", "10.5", "14.5"],
            },
        ),
        (
            MULTIPLY,
            "8",
            pairs(("2", "16"), ("5", "40"), ("8", "64")),
            {
                "copied": ["16", "2", "8"],
                "one pair": ["14", "35", "56"],
                "change": ["3", "6", "3"],
                "slip": ["7", "9", "6", "10"],
                "larger change": ["24", "48", "24"],
                "change divided": ["4.8", "3"],  # (40 - 16) / 5 and (64 - 40) / 8
                "mixed rows": ["3.2", "20", "5", "12.8"],  # 16 / 5, 40 / 2, 40 / 8, 64 / 5
                "decimal point": [],
            },
        ),
        (
            MULTIPLY,
            "2.05",
            pairs(("2", "4.1"), ("4", "8.2"), ("5", "10.25")),
            {
                "copied": ["4.1", "2", "5"],
                "one pair": ["2.1", "4.2", "5.25"],
                "change": ["2", "3", "1"],
                "slip": ["1.05", "3.05", "0.05", "4.05", "1.95", "2.15"],
                "larger change": ["4.1", "6.15", "2.05"],
                "change divided": ["1.025", "0.41"],
                "mixed rows": ["1.025", "4.1", "1.64", "2.5625"],
                "decimal point": ["20.5", "0.205", "2.5"],
            },
        ),
    ],
)
def test_mistaken_numbers_are_those_each_mistake_reads_from_the_pairs(
    rule: Operation, number: str, forward: NumberPairs, expected: dict[str, list[str]]
) -> None:
    """
    Every mistake's numbers, before any is ruled out, from pairs of the smaller quantity, then the
    larger, under y = x + a and y = ax, with a whole and a decimal a.
    """
    found = rule_numbers._mistaken_numbers(rule, Decimal(number), forward, pattern_limits())
    assert found == {mistake: [Decimal(each) for each in expected[mistake]] for mistake in expected}


FIRST, SECOND, LATER = 0.99, 0.9, 0.1  # draws that put a mistake first, second or after those


@pytest.mark.parametrize(
    ("operation", "number", "table", "randoms", "largest_number", "places", "expected"),
    [
        # y = x + a and y = x - a: copied, one pair, change, slip, counted back, mixed rows, added
        pytest.param(
            *(ADD, "12", pairs(("2", "14"), ("5", "17"), ("9", "21"))),
            [LATER, LATER, FIRST, LATER, SECOND, LATER, LATER],
            *(100, 2, ["3", "7", "11"]),
            id="+ two changes, then one counted back",
        ),
        pytest.param(
            *(SUBTRACT, "12", pairs(("14", "2"), ("17", "5"), ("21", "9"))),
            [LATER, LATER, FIRST, LATER, SECOND, LATER, LATER],
            *(100, 2, ["3", "7", "11"]),
            id="- two changes, then one counted back",
        ),
        pytest.param(
            *(ADD, "12", pairs(("2", "14"), ("5", "17"), ("9", "21"))),
            [LATER, SECOND, LATER, LATER, FIRST, LATER, LATER],
            *(100, 2, ["11", "8", "7"]),
            id="+ two counted back, then one pair",
        ),
        pytest.param(
            *(SUBTRACT, "12", pairs(("14", "2"), ("17", "5"), ("21", "9"))),
            [LATER, LATER, LATER, LATER, LATER, FIRST, SECOND],
            *(100, 2, ["9", "15", "16"]),
            id="- two from mixed rows, then two quantities added",
        ),
        pytest.param(
            *(ADD, "12", pairs(("2", "14"), ("5", "17"), ("9", "21"))),
            [LATER, LATER, LATER, SECOND, LATER, LATER, FIRST],
            *(100, 2, ["16", "22", "11"]),
            id="+ two added, then one slip",
        ),
        pytest.param(
            *(SUBTRACT, "12", pairs(("14", "2"), ("17", "5"), ("21", "9"))),
            [FIRST, LATER, SECOND, LATER, LATER, LATER, LATER],
            *(100, 2, ["14", "3", "7"]),
            id="- one copied, never two, then two changes",
        ),
        pytest.param(
            *(ADD, "12", pairs(("2", "14"), ("5", "17"), ("9", "21"))),
            [LATER, SECOND, LATER, FIRST, LATER, LATER, LATER],
            *(100, 2, ["11", "7", "3"]),
            id="+ one slip, never two, then one pair and a change",
        ),
        pytest.param(
            # 21 + 9 = 30 is 1.25 times 24; 22 + 10 and 24 + 12 pass it
            *(ADD, "12", pairs(("9", "21"), ("10", "22"), ("12", "24"))),
            [SECOND, LATER, LATER, LATER, LATER, LATER, FIRST],
            *(24, 2, ["30", "21", "1"]),
            id="+ none above 1.25 times the largest number",
        ),
        pytest.param(
            *(SUBTRACT, "12", pairs(("13", "1"), ("14", "2"), ("15", "3"))),
            [LATER, LATER, FIRST, LATER, SECOND, LATER, LATER],
            *(100, 2, ["1", "2", "11"]),
            id="- 1 is a choice",
        ),
        # y = ax and y = x / a: copied, one pair, change, slip, larger change, change divided,
        # mixed rows, decimal point, less any whose numbers are all ruled out
        pytest.param(
            *(MULTIPLY, "8", pairs(("2", "16"), ("5", "40"), ("8", "64"))),
            [SECOND, LATER, FIRST, LATER, LATER, LATER, LATER],
            *(100, 2, ["3", "6", "16"]),
            id="x two changes, then one copied",
        ),
        pytest.param(
            *(DIVIDE, "8", pairs(("16", "2"), ("40", "5"), ("64", "8"))),
            [SECOND, LATER, FIRST, LATER, LATER, LATER, LATER],
            *(100, 2, ["3", "6", "16"]),
            id="/ two changes, then one copied",
        ),
        pytest.param(
            *(MULTIPLY, "8", pairs(("2", "16"), ("5", "40"), ("8", "64"))),
            [LATER, SECOND, LATER, LATER, LATER, LATER, FIRST],
            *(100, 2, ["20", "5", "14"]),
            id="x two from mixed rows, then one pair",
        ),
        pytest.param(
            *(DIVIDE, "8", pairs(("16", "2"), ("40", "5"), ("64", "8"))),
            [LATER, LATER, LATER, SECOND, FIRST, LATER, LATER],
            *(100, 2, ["24", "48", "7"]),
            id="/ two of the larger quantity's changes, then one slip",
        ),
        pytest.param(
            # (40 - 16) / 5 = 4.8 counts parts of a sock
            *(MULTIPLY, "8", pairs(("2", "16"), ("5", "40"), ("8", "64"))),
            [LATER, SECOND, LATER, LATER, LATER, FIRST, LATER],
            *(100, 2, ["3", "14", "35"]),
            id="x one change divided, no decimal beside a whole number, then one pair twice",
        ),
        pytest.param(
            *(DIVIDE, "3", pairs(("6", "2"), ("9", "3"), ("12", "4"))),
            # the changes 1, 2 and 1; change divided makes only 1 and 0.75
            [SECOND, LATER, FIRST, LATER, LATER, LATER],
            *(100, 2, ["2", "6", "4"]),
            id="/ never 1",
        ),
        pytest.param(
            *(MULTIPLY, "2.05", pairs(("2", "4.1"), ("4", "8.2"), ("5", "10.25"))),
            [LATER, LATER, FIRST, LATER, LATER, LATER, SECOND, LATER],
            *(100, 2, ["2", "4.1", "1.64"]),
            id="x one whole number beside a decimal",
        ),
        pytest.param(
            *(MULTIPLY, "2.05", pairs(("2", "4.1"), ("4", "8.2"), ("5", "10.25"))),
            [LATER, SECOND, LATER, LATER, LATER, LATER, LATER, FIRST],
            *(100, 2, ["20.5", "2.1", "4.2"]),
            id="x one decimal point slipped, never two, then one pair twice",
        ),
        pytest.param(
            # 14.5 passes 1.25 times 10
            *(SUBTRACT, "2.5", pairs(("3.5", "1"), ("6.5", "4"), ("8.5", "6"))),
            [LATER, LATER, SECOND, LATER, LATER, LATER, FIRST],
            *(10, 2, ["4.5", "10.5", "3"]),
            id="- two decimals added, then a whole change",
        ),
        # where the mistakes drawn leave fewer than three
        pytest.param(
            *(MULTIPLY, "0.5", pairs(("2", "1"), ("4", "2"), ("6", "3"))),
            # in tenths: a change of 2, a slip to 1.5, then 6 copied, a second whole number
            [LATER, FIRST, SECOND, LATER, LATER],
            *(6, 1, ["2", "1.5", "6"]),
            id="x another mistake's number, whole or not",
        ),
        pytest.param(
            # copied, one pair, slip, larger change and mixed rows make only 3 and 4
            *(MULTIPLY, "2", pairs(("2", "4"), ("3", "6"), ("4", "8"))),
            [FIRST, LATER, SECOND, LATER, LATER],
            *(12, 2, ["4", "3", "5"]),
            id="x 1, 2 and 3 more fill in",
        ),
        pytest.param(
            *(DIVIDE, "2", pairs(("4", "2"), ("6", "3"), ("8", "4"))),
            [FIRST, LATER, SECOND, LATER, LATER],
            *(12, 2, ["4", "3", "5"]),
            id="/ 1, 2 and 3 more fill in",
        ),
        pytest.param(
            # every mistake but "added" makes only 2 and 3
            *(ADD, "1", pairs(("1", "2"), ("2", "3"), ("3", "4"))),
            [SECOND, LATER, FIRST, LATER, LATER, LATER],
            *(5, 2, ["2", "3", "5"]),
            id="+ three numbers under the smallest limits",
        ),
    ],
)
def test_wrong_numbers_are_two_from_one_mistake_and_one_from_another_that_the_choices_allow(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: str,
    table: NumberPairs,
    randoms: list[float],
    largest_number: int,
    places: int,
    expected: list[str],
) -> None:
    """
    The three wrong numbers follow the mistakes' order in the draw: two from the first that makes
    two, one from each other, only one ever copied, slipped or with its decimal point slipped.
    None is 1 under y = ax and y = x / a, past 1.25 times the largest number, or a decimal beside
    a whole number; one at most is whole beside a decimal. A table of y = x - a makes the mistakes
    of y = x + a's, and one of y = x / a those of y = ax's.

    - ``random.random``: a draw for each mistake that makes a number, in ``_mistaken_numbers``'
      order.
    - ``random.sample``: a mistake's numbers in the order made.
    """
    random_returns(monkeypatch, randoms)
    sample_first(monkeypatch)
    limits = generator._Limits(largest_number, 25, 12, places, False, False)
    found = rule_numbers._wrong_numbers(operation, Decimal(number), table, limits)
    assert found == tuple(Decimal(each) for each in expected)


DRAWS = 40  # questions in each case drawn for real
RULES = [
    pytest.param([ADD], [0, 1, 2], False, False, 100, id="add"),
    pytest.param([SUBTRACT], [0, 1, 2], False, False, 100, id="subtract"),
    pytest.param([MULTIPLY], [0, 1, 2], False, False, 100, id="multiply"),
    pytest.param([DIVIDE], [0], False, False, 100, id="divide"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1, 2], False, False, 100, id="every rule"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1], True, False, 100, id="decimal x"),
    pytest.param([MULTIPLY], [1], True, True, 100, id="decimal divisors"),
    pytest.param([ADD, SUBTRACT], [0], False, False, 5, id="to 5"),
    pytest.param([MULTIPLY, DIVIDE], [0, 1], False, False, 12, id="to 12"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1, 2], False, False, 1000, id="to 1,000"),
]


def _drawn(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    decimal_divisors: bool,
    largest_number: int,
    *,
    multiple_choice: bool,
) -> list[PatternNumberQuestion]:
    """Return ``DRAWS`` real questions asking for a rule's number with these settings."""
    return generate_rule_number_questions(
        DRAWS,
        operations=operations,
        rule_places=rule_places,
        decimal_x=decimal_x,
        decimal_divisors=decimal_divisors,
        largest_number=largest_number,
        multiple_choice=multiple_choice,
        fraction_bars=[False, True],
    )


def _forward(data: PatternNumberQuestionData) -> NumberPairs:
    """Return a question's pairs, the smaller quantity, y under y = x - a and y = x / a, first."""
    if data.operation in (SUBTRACT, DIVIDE):
        return tuple((y, x) for x, y in data.pairs)
    return data.pairs


@pytest.mark.parametrize(
    ("operations", "rule_places", "decimal_x", "decimal_divisors", "largest_number"), RULES
)
def test_every_question_s_pairs_follow_its_rule_and_none_shows_its_number(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    decimal_divisors: bool,
    largest_number: int,
) -> None:
    """
    Each question's pairs follow its rule, x increasing, every number above 0 and at most the
    largest. No larger quantity is the rule's number, as beside 0 under y = x + a or 1 under
    y = ax. The rule's number has a number of places asked for, up to 25 to add or subtract or 12
    to multiply or divide by.
    """
    broken = []
    for each in _drawn(
        *(operations, rule_places, decimal_x, decimal_divisors, largest_number),
        multiple_choice=False,
    ):
        data, number = each.data, each.data.answer
        additive = data.operation in (ADD, SUBTRACT)
        if not (
            data.operation in operations
            and decimal_places(number) in rule_places
            and 0 < number <= (25 if additive else 12)
            and increasing([x for x, _ in data.pairs])
            and all(0 < value <= largest_number for pair in data.pairs for value in pair)
            and all(
                larger == (smaller + number if additive else smaller * number) and larger != number
                for smaller, larger in _forward(data)
            )
        ):
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize(
    ("operations", "rule_places", "decimal_x", "decimal_divisors", "largest_number"), RULES
)
def test_every_question_sets_out_its_pairs_and_tells_its_story_as_its_numbers_allow(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    decimal_divisors: bool,
    largest_number: int,
) -> None:
    """
    A graph has 3 to 6 points on its grid, x whole; a table 3 to 5 pairs, its x-values all
    decimals where asked for, but whole under y = ax and y = x / a unless decimal divisors are
    allowed. The story's quantities can be decimals where the pairs' are, it is told in one of
    its wordings, it has a name exactly when a text shown takes one, and only a rule that divides
    takes a fraction bar.
    """
    broken = []
    for each in _drawn(
        *(operations, rule_places, decimal_x, decimal_divisors, largest_number),
        multiple_choice=False,
    ):
        data, context = each.data, each.data.context
        xs = [x for x, _ in data.pairs]
        if data.grid is not None:
            set_out = 3 <= len(xs) <= 6 and all(on_grid(data.grid, pair) for pair in data.pairs)
            decimals = False
        else:
            set_out = 3 <= len(xs) <= 5
            decimals = decimal_x and (data.operation in (ADD, SUBTRACT) or decimal_divisors)
        texts = [
            *(data.situation, context.question, context.amount, context.title),
            *(context.smaller_noun, context.larger_noun),
        ]
        if not (
            set_out
            and all((x % 1 != 0) is decimals for x in xs)
            and all(
                (context.smaller_decimals or smaller % 1 == 0)
                and (context.larger_decimals or larger % 1 == 0)
                for smaller, larger in _forward(data)
            )
            and data.situation in context.situations
            and (data.name is not None) is any("{name}" in text for text in texts)
            and (data.operation is DIVIDE or not data.fraction_bar)
        ):
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize(
    ("operations", "rule_places", "decimal_x", "decimal_divisors", "largest_number"), RULES
)
def test_four_different_numbers_to_choose_hold_the_answer_once_and_none_ruled_out_at_sight(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    decimal_divisors: bool,
    largest_number: int,
) -> None:
    """
    Each lettered question has four different numbers above 0, the right one the rule's; the
    others are at most 1.25 times the largest number, never 1 under y = ax and y = x / a, and
    have at most two decimal places, or beside a whole number, at most as many as the pairs.
    """
    broken = []
    for each in _drawn(
        *(operations, rule_places, decimal_x, decimal_divisors, largest_number),
        multiple_choice=True,
    ):
        data, response = each.data, each.response
        assert isinstance(response, MultipleChoice)
        (right,) = response.correct_indexes
        most_places = 2
        if data.answer % 1 == 0:
            most_places = max(decimal_places(value) for pair in data.pairs for value in pair)
        if not (
            len(response.options) == len(set(response.options)) == 4
            and response.options[right] == data.answer
            and all(0 < option <= largest_number * Decimal("1.25") for option in response.options)
            and (data.operation in (ADD, SUBTRACT) or 1 not in response.options)
            and all(decimal_places(option) <= most_places for option in response.options)
        ):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize(
    (
        "operations",
        "rule_places",
        "shown",
        "forms",
        "tiles",
        "expected_operations",
        "expected_shown",
        "expected_forms",
    ),
    [
        (
            [ADD, SUBTRACT, MULTIPLY, DIVIDE],
            [0, 1],
            [STORY_TABLE],
            [DOWN, ACROSS, LISTS],
            False,
            {ADD: 3, SUBTRACT: 3, MULTIPLY: 3, DIVIDE: 3},
            {STORY_TABLE: 12},
            {DOWN: 4, ACROSS: 4, LISTS: 4},
        ),
        # ways without a story take no share
        (
            [DIVIDE, ADD],
            [0],
            [TABLE, STORY_GRAPH, GRAPH, STORY_TABLE],
            [DOWN],
            False,
            {DIVIDE: 6, ADD: 6},
            {STORY_GRAPH: 6, STORY_TABLE: 6},
            {DOWN: 6},
        ),
        # graphs take no way to set out a table, made before the tables on a tiles sheet or not
        (
            [ADD],
            [0],
            [STORY_GRAPH, STORY_TABLE],
            [DOWN, ACROSS, LISTS],
            False,
            {ADD: 12},
            {STORY_GRAPH: 6, STORY_TABLE: 6},
            {DOWN: 2, ACROSS: 2, LISTS: 2},
        ),
        (
            [ADD],
            [0],
            [STORY_GRAPH, STORY_TABLE],
            [DOWN, ACROSS, LISTS],
            True,
            {ADD: 12},
            {STORY_GRAPH: 6, STORY_TABLE: 6},
            {DOWN: 2, ACROSS: 2, LISTS: 2},
        ),
        # y = x + a with hundredths has no graph, so y = ax takes its place; no table to set out
        (
            [ADD, MULTIPLY],
            [2],
            [STORY_GRAPH],
            [],
            False,
            {MULTIPLY: 12},
            {STORY_GRAPH: 12},
            {},
        ),
        # y = x / a has no decimal number, so y = x - a takes its share
        (
            [DIVIDE, SUBTRACT],
            [1],
            [STORY_TABLE],
            [LISTS],
            False,
            {SUBTRACT: 12},
            {STORY_TABLE: 12},
            {LISTS: 12},
        ),
    ],
)
def test_twelve_questions_share_the_rules_and_ways_of_showing_a_story_evenly(
    operations: list[Operation],
    rule_places: list[int],
    shown: list[PatternShown],
    forms: list[TableForm],
    tiles: bool,
    expected_operations: dict[Operation, int],
    expected_shown: dict[PatternShown, int],
    expected_forms: dict[TableForm, int],
) -> None:
    """
    Each operation that has a rule and each way of showing a story takes an even share of the
    questions, and each way to set out a table an even share of the tables; an operation no graph
    can show gives way to one that can.
    """
    questions = generate_rule_number_questions(
        12,
        operations=operations,
        rule_places=rule_places,
        shown=shown,
        forms=forms,
        distinct_answers=tiles,
    )
    data = [each.data for each in questions]
    shared = (
        Counter(each.operation for each in data),
        Counter(STORY_TABLE if each.grid is None else STORY_GRAPH for each in data),
        Counter(each.table_form for each in data if each.grid is None),
    )
    assert shared == (expected_operations, expected_shown, expected_forms)


@pytest.mark.parametrize(
    ("count", "operations", "already", "expected"),
    [
        # 2 to 12
        (11, [DIVIDE], [], range(2, 13)),
        (9, [MULTIPLY, DIVIDE], [2, 3], range(4, 13)),
        # y = x / a runs out, so its share is made up with y = x + a, 1 to 25
        (22, [DIVIDE, ADD], [1, 2, 3], range(4, 26)),
    ],
)
def test_a_tiles_sheet_s_numbers_are_all_different_and_none_used_already(
    count: int, operations: list[Operation], already: list[int], expected: range
) -> None:
    """
    With ``distinct_answers``, as many whole numbers as the rules have left are each the answer
    once, none in ``used``, which gains them all; a question whose operation has none left takes
    another's.
    """
    used = {Decimal(number) for number in already}
    questions = generate_rule_number_questions(
        count,
        operations=operations,
        rule_places=[0],
        shown=[STORY_TABLE],
        distinct_answers=True,
        used=used,
    )
    found = sorted(each.data.answer for each in questions), sorted(used)
    assert found == ([*expected], [*already, *expected])


def test_a_tiles_sheet_s_graphs_take_their_numbers_before_its_tables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Thirteen questions on y = x + a in tenths up to 10, with only 0.1 to 0.8 and 0.5 to 5.5 not
    used yet: six graphs take all six numbers a graph can show, 0.5 to 5.5, and seven tables,
    which could take any, the other seven.

    - ``random.shuffle``: reverses, which would deal the odd question a graph, ticked last, if
      there were a seventh number for it.
    """
    reverse_shuffle(monkeypatch)
    used = {Decimal(tenths) / 10 for tenths in range(9, 60) if tenths % 5 != 0}
    questions = generate_rule_number_questions(
        13,
        operations=[ADD],
        rule_places=[1],
        shown=[STORY_TABLE, STORY_GRAPH],
        distinct_answers=True,
        used=used,
        largest_number=10,
    )
    graphed = sorted(each.data.answer for each in questions if each.data.grid is not None)
    tabled = sorted(each.data.answer for each in questions if each.data.grid is None)
    assert (graphed, tabled) == (
        [Decimal(each) for each in ("0.5", "1.5", "2.5", "3.5", "4.5", "5.5")],
        [Decimal(each) for each in ("0.1", "0.2", "0.3", "0.4", "0.6", "0.7", "0.8")],
    )


def test_a_tiles_graph_never_takes_an_operation_without_a_graph(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Graphs with hundredths, which y = x + a can't show, all multiply, though any operation may
    replace a question's own.

    - ``rule_numbers.OWN_OPERATION_TRIES``: 0, so one always does.
    """
    monkeypatch.setattr(rule_numbers, "OWN_OPERATION_TRIES", 0)
    questions = generate_rule_number_questions(
        8, operations=[ADD, MULTIPLY], rule_places=[2], shown=[STORY_GRAPH], distinct_answers=True
    )
    assert {each.data.operation for each in questions} == {MULTIPLY}


@pytest.mark.parametrize(
    (
        "operations",
        "rule_places",
        "shown",
        "any_hundredths",
        "largest_number",
        "largest_addend",
        "most",
        "expected",
    ),
    [
        # 1 to 25, and 2 to 12
        ([ADD], [0], [STORY_TABLE], False, 100, 25, 500, 25),
        ([DIVIDE], [0], [STORY_TABLE], False, 100, 25, 500, 11),
        # counted once, whichever operations take it
        ([MULTIPLY, DIVIDE], [0], [STORY_TABLE], False, 100, 25, 500, 11),
        ([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0], [STORY_TABLE], False, 100, 25, 500, 25),
        ([ADD, DIVIDE], [0], [STORY_TABLE], False, 100, 25, 12, 12),
        # 0.1 to 24.9 less the whole numbers
        ([ADD], [1], [STORY_TABLE], False, 100, 25, 500, 225),
        ([ADD], [0, 1], [STORY_TABLE], False, 100, 25, 500, 250),
        # 0.05 to 0.95, or 0.01 to 0.99 less the tenths
        ([ADD], [2], [STORY_TABLE], False, 100, 1, 500, 10),
        ([ADD], [2], [STORY_TABLE], True, 100, 1, 500, 90),
        # ways without a story add none
        ([DIVIDE], [0], [TABLE, GRAPH, STORY_TABLE], False, 100, 25, 500, 11),
        # y = x + a up to 10: tables take 0.1 to 5.9 less the whole numbers, 54; graphs 0.5 to
        # 5.5, 6, so 6 of 13 questions when a table comes first, or of 12 when a graph does
        ([ADD], [1], [STORY_TABLE], False, 10, 25, 500, 54),
        ([ADD], [1], [STORY_GRAPH], False, 10, 25, 500, 6),
        ([ADD], [1], [STORY_TABLE, STORY_GRAPH], False, 10, 25, 500, 13),
        ([ADD], [1], [STORY_GRAPH, STORY_TABLE], False, 10, 25, 500, 12),
        ([ADD], [1], [STORY_TABLE, STORY_GRAPH], False, 10, 25, 8, 8),
    ],
)
def test_count_possible_rule_numbers_counts_the_different_numbers_the_rules_can_take(
    operations: list[Operation],
    rule_places: list[int],
    shown: list[PatternShown],
    any_hundredths: bool,
    largest_number: int,
    largest_addend: int,
    most: int,
    expected: int,
) -> None:
    """
    The count is the different numbers within the limits, up to ``most``; graphs, fewer numbers
    having one, also limit it by their share of the questions.
    """
    count = count_possible_rule_numbers(
        most,
        operations=operations,
        rule_places=rule_places,
        shown=shown,
        any_hundredths=any_hundredths,
        largest_number=largest_number,
        largest_addend=largest_addend,
    )
    assert count == expected


@pytest.mark.parametrize(
    ("shown", "largest_number", "message"),
    [
        (
            [TABLE, GRAPH],
            100,
            "Finding the rule's number needs a story: tick Table from a story or Graph of a story.",
        ),
        (
            [STORY_TABLE],
            4,
            "No rule fits these limits: raise the largest number, or allow more kinds of rule.",
        ),
    ],
)
def test_count_possible_rule_numbers_errors(
    shown: list[PatternShown], largest_number: int, message: str
) -> None:
    """The count refuses as the generator does: here, with no story and with no rule fitting."""
    with pytest.raises(ValueError) as error:
        count_possible_rule_numbers(12, shown=shown, largest_number=largest_number)
    assert str(error.value) == message


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "rule_places",
        "shown",
        "forms",
        "fraction_bars",
        "multiple_choice",
        "distinct_answers",
        "largest_number",
        "places",
        "message",
    ),
    [
        (
            *(3, [], [0], [STORY_TABLE], [DOWN], [False], False, False, 100, 2),
            "At least one operation is needed.",
        ),
        (
            *(3, [ADD], [], [STORY_TABLE], [DOWN], [False], False, False, 100, 2),
            "At least one kind of rule number is needed.",
        ),
        (
            *(3, [ADD], [0], [], [DOWN], [False], False, False, 100, 2),
            "At least one way to show the pattern is needed.",
        ),
        (
            *(3, [ADD], [0], [STORY_TABLE], [DOWN], [], False, False, 100, 2),
            "At least one way to write division is needed.",
        ),
        (
            *(3, [ADD], [0], [TABLE, GRAPH], [DOWN], [False], False, False, 100, 2),
            "Finding the rule's number needs a story: tick Table from a story or Graph of a story.",
        ),
        (
            *(3, [ADD], [0], [STORY_GRAPH, STORY_TABLE], [], [False], False, False, 100, 2),
            "At least one way to set out a table is needed.",
        ),
        (
            *(3, [ADD], [0, 2], [STORY_TABLE], [DOWN], [False], False, False, 100, 1),
            "A rule's number has 0 to 1 decimal places.",
        ),
        (
            *(3, [ADD], [0], [STORY_TABLE], [DOWN], [False], True, True, 100, 2),
            "Different answers are for numbers to write, not to choose.",
        ),
        (
            *(3, [ADD], [0], [STORY_TABLE], [DOWN], [False], False, False, 4, 2),
            "No rule fits these limits: raise the largest number, or allow more kinds of rule.",
        ),
        (
            *(3, [DIVIDE], [1], [STORY_TABLE], [DOWN], [False], False, False, 100, 2),
            "Divide rules use whole numbers: tick Whole numbers, or another rule.",
        ),
        (
            *(3, [ADD], [2], [STORY_TABLE, STORY_GRAPH], [DOWN], [False], False, False, 100, 2),
            "No rule's points land on whole or half units within these limits, to show it as a"
            " graph: tick Whole numbers or Tenths, or raise the largest number.",
        ),
        # refused before any question is drawn
        (
            *(0, [ADD], [0], [TABLE], [DOWN], [False], False, False, 100, 2),
            "Finding the rule's number needs a story: tick Table from a story or Graph of a story.",
        ),
        # y = x / 2 to y = x / 12: eleven numbers
        (
            *(12, [DIVIDE], [0], [STORY_TABLE], [DOWN], [False], False, True, 100, 2),
            "Cannot make 12 questions with different answers within these limits.",
        ),
    ],
)
def test_generate_rule_number_questions_errors(
    count: int,
    operations: list[Operation],
    rule_places: list[int],
    shown: list[PatternShown],
    forms: list[TableForm],
    fraction_bars: list[bool],
    multiple_choice: bool,
    distinct_answers: bool,
    largest_number: int,
    places: int,
    message: str,
) -> None:
    """Each request the generator refuses raises ``ValueError`` with the whole message."""
    with pytest.raises(ValueError) as error:
        generate_rule_number_questions(
            count,
            operations=operations,
            rule_places=rule_places,
            shown=shown,
            forms=forms,
            fraction_bars=fraction_bars,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
            largest_number=largest_number,
            places=places,
        )
    assert str(error.value) == message
