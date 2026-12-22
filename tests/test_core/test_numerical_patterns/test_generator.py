"""
Tests for generating numerical patterns questions: the rules every table and graph keeps over
many real draws, to complete, to choose and on a self-check tiles sheet; the rule numbers,
x-values, grids, wrong tables and bank numbers the drawing works from, with ``random``
scripted; and the requests the generators refuse.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations

import pytest

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns import generator
from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    Blanks,
    NumberPairs,
    PatternGraphQuestion,
    PatternKindQuestionData,
    PatternNumberQuestionData,
    PatternShown,
    PatternTableQuestion,
    PatternTableQuestionData,
    QuadrantGrid,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.generator import (
    count_possible_answers,
    generate_pattern_graph_questions,
    generate_pattern_table_questions,
)
from core.numerical_patterns.representation import missing_numbers
from core.numerical_patterns.sheet import generate_numerical_patterns_questions
from core.question import NONE_OF_THESE, FreeResponse, MultipleChoice
from core.table_contexts import CONTEXTS, TableContext
from tests.data import SOCKS, pairs
from tests.helpers import (
    LAST,
    choice_returns,
    decimal_places,
    increasing,
    numbers_from_mistakes,
    on_grid,
    pattern_limits,
    randint_returns,
    random_always_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
    sample_returns,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
EQUATION, STORY, GRAPH, STORY_GRAPH = RuleGiven
DOWN, ACROSS, LISTS = TableForm
DRAWS = 40  # questions in each case drawn for real


@dataclass(frozen=True)
class Sheet:
    """A sheet's settings for its rules and numbers, as the generators take them."""

    operations: tuple[Operation, ...]
    rule_places: tuple[int, ...]
    largest_number: int = 100
    decimal_x: bool = False
    any_hundredths: bool = False
    places: int = 2
    decimal_divisors: bool = False


TABLE_SHEETS = [
    Sheet((ADD, MULTIPLY), (0, 1, 2)),
    Sheet((ADD, MULTIPLY), (0, 1), largest_number=12),
    Sheet((MULTIPLY,), (1, 2), decimal_x=True),
    Sheet((ADD, MULTIPLY), (2,), any_hundredths=True),
    Sheet((ADD, MULTIPLY), (0, 1), decimal_x=True, places=1),
    Sheet((MULTIPLY,), (1,), decimal_divisors=True),
    Sheet((ADD, MULTIPLY), (0, 1, 2), largest_number=1000, decimal_x=True),
    Sheet((SUBTRACT,), (0, 1, 2)),
    Sheet((DIVIDE,), (0,)),
    Sheet((SUBTRACT, DIVIDE), (0, 1), decimal_x=True),
    Sheet((SUBTRACT, DIVIDE), (0, 1, 2), largest_number=1000),
]
GRAPH_SHEETS = [
    Sheet((ADD, MULTIPLY), (0, 1, 2)),
    Sheet((ADD, MULTIPLY), (0, 1), largest_number=12),
    Sheet((MULTIPLY,), (2,)),
    Sheet((ADD, MULTIPLY), (0, 1, 2), largest_number=1000),
    Sheet((SUBTRACT,), (0, 1, 2)),
    Sheet((DIVIDE,), (0,)),
    Sheet((SUBTRACT, DIVIDE), (0, 1), largest_number=30),
    Sheet((SUBTRACT, DIVIDE), (0, 1, 2), largest_number=1000),
]
DEFAULT_SHEET = TABLE_SHEETS[0]


def _tables(
    sheet: Sheet,
    count: int = DRAWS,
    *,
    given: tuple[RuleGiven, ...] = tuple(RuleGiven),
    blanks: tuple[Blanks, ...] = tuple(Blanks),
    forms: tuple[TableForm, ...] = tuple(TableForm),
    multiple_choice: bool = False,
    number_bank: bool = True,
    distinct_answers: bool = False,
) -> list[PatternTableQuestion]:
    """Return ``count`` real tables drawn with ``sheet``'s settings."""
    return generate_pattern_table_questions(
        count,
        operations=sheet.operations,
        rule_places=sheet.rule_places,
        given=given,
        blanks=blanks,
        forms=forms,
        multiple_choice=multiple_choice,
        number_bank=number_bank,
        decimal_x=sheet.decimal_x,
        any_hundredths=sheet.any_hundredths,
        distinct_answers=distinct_answers,
        largest_number=sheet.largest_number,
        places=sheet.places,
        decimal_divisors=sheet.decimal_divisors,
    )


def _graphs(
    sheet: Sheet,
    count: int = DRAWS,
    *,
    given: tuple[RuleGiven, ...] = (EQUATION, STORY),
    multiple_choice: bool = False,
) -> list[PatternGraphQuestion]:
    """Return ``count`` real graph questions drawn with ``sheet``'s settings."""
    return generate_pattern_graph_questions(
        count,
        operations=sheet.operations,
        rule_places=sheet.rule_places,
        given=given,
        multiple_choice=multiple_choice,
        largest_number=sheet.largest_number,
        places=sheet.places,
    )


def _rule_y(operation: Operation, number: Decimal, x: Decimal) -> Decimal:
    """Return the y the rule, x ``operation`` ``number``, makes from ``x``."""
    return {
        ADD: x + number,
        SUBTRACT: x - number,
        MULTIPLY: x * number,
        DIVIDE: x / number,
    }[operation]


def _smaller(operation: Operation, table: NumberPairs) -> list[Decimal]:
    """Return a table's smaller quantity in each pair: x, or y under y = x - a and y = x / a."""
    return [y if operation in (SUBTRACT, DIVIDE) else x for x, y in table]


def _suits(
    context: TableContext, operation: Operation, xs: Sequence[Decimal], ys: Sequence[Decimal]
) -> bool:
    """
    Return whether ``context`` is one of the operation's or its inverse's, relating the same two
    quantities, that can be decimals where ``xs`` and ``ys`` are, x the larger quantity under
    y = x - a and y = x / a.
    """
    x_decimals, y_decimals = context.smaller_decimals, context.larger_decimals
    if operation in (SUBTRACT, DIVIDE):
        x_decimals, y_decimals = y_decimals, x_decimals
    return (
        context in CONTEXTS[ADD if operation in (ADD, SUBTRACT) else MULTIPLY]
        and (x_decimals or all(x % 1 == 0 for x in xs))
        and (y_decimals or all(y % 1 == 0 for y in ys))
    )


def _follows(operation: Operation, number: Decimal, table: object) -> bool:
    """Return whether ``table`` is number pairs that all follow the rule."""
    return isinstance(table, tuple) and all(y == _rule_y(operation, number, x) for x, y in table)


def _tables_shown(question: PatternTableQuestion) -> list[NumberPairs]:
    """Return every table a question shows: its own, or each table to choose."""
    if isinstance(question.response, MultipleChoice):
        return [option for option in question.response.options if isinstance(option, tuple)]
    return [question.data.answer]


def _correct(question: PatternTableQuestion | PatternGraphQuestion) -> object:
    """Return a lettered question's one right choice."""
    assert isinstance(question.response, MultipleChoice)
    (index,) = question.response.correct_indexes
    return question.response.options[index]


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_every_table_follows_its_rule_x_increasing_within_the_largest_number(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    Each table's answer has 3 to 5 pairs that follow its rule, x increasing, its smaller quantity
    from 0 under y = x + a and y = x - a and from 1 under y = ax and y = x / a, every x and y at
    most the largest number.
    """
    broken = []
    for each in _tables(sheet, multiple_choice=multiple_choice):
        data = each.data
        xs = [x for x, _ in data.answer]
        if not (
            len(data.answer) in (3, 4, 5)
            and _follows(data.operation, data.number, data.answer)
            and increasing(xs)
            and _smaller(data.operation, data.answer)[0]
            >= (0 if data.operation in (ADD, SUBTRACT) else 1)
            and all(value <= sheet.largest_number for pair in data.answer for value in pair)
        ):
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_every_rule_number_is_of_a_ticked_kind_within_its_cap(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    Each rule is of a ticked operation, its number of a ticked count of decimal places, a
    hundredths number ending in 5 unless any hundredths are asked for; y = x + a and
    y = x - a have a at most the largest addend, 25, and 4 below the largest number; y = ax and
    y = x / a have a at most the largest factor, 12, a sixth of the largest number, and if whole
    at least 2.
    """
    broken = []
    for each in _tables(sheet, multiple_choice=multiple_choice):
        operation, number = each.data.operation, each.data.number
        places = decimal_places(number)
        capped = (
            number <= 25 and number <= sheet.largest_number - 4
            if operation in (ADD, SUBTRACT)
            else number <= 12 and 6 * number <= sheet.largest_number and number != 1
        )
        if not (
            operation in sheet.operations
            and places in sheet.rule_places
            and number > 0
            and capped
            and (places < 2 or sheet.any_hundredths or number * 100 % 10 == 5)
        ):
            broken.append((operation, number))
    assert broken == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_x_values_are_decimals_exactly_with_decimal_x(multiple_choice: bool, sheet: Sheet) -> None:
    """Every x of every table shown is a decimal with ``decimal_x`` and whole without."""
    found = {
        x % 1 != 0
        for each in _tables(sheet, given=(EQUATION, STORY), multiple_choice=multiple_choice)
        if not each.data.does_not
        for x, _ in each.data.answer
    }
    assert found == {sheet.decimal_x}


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_no_number_shown_has_more_decimal_places_than_allowed_or_passes_its_ceiling(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    Every number of every table shown, its bank and its graph has at most the places allowed
    and lies from 0 to a quarter past the largest number; a bank's numbers from mistakes are
    above 0, unless there are fewer than three (a number left out, such as x = 0, may be 0).
    """
    ceiling = sheet.largest_number * Decimal("1.25")
    broken = []
    for each in _tables(sheet, multiple_choice=multiple_choice):
        numbers = [
            *(value for table in _tables_shown(each) for pair in table for value in pair),
            *(value for pair in each.data.graph for value in pair),
        ]
        left_out = missing_numbers(each.data)
        wrong_above_0 = [value for value in each.data.bank if value > 0 and value not in left_out]
        if not (
            all(
                0 <= value <= ceiling and decimal_places(value) <= sheet.places for value in numbers
            )
            and all(
                (value > 0 or value in left_out or len(wrong_above_0) < 3)
                and value <= ceiling
                and decimal_places(value) <= sheet.places
                for value in each.data.bank
            )
        ):
            broken.append(each)
    assert broken == []


def _keeps_blanks(data: PatternTableQuestionData, blanks: Blanks, sheet: Sheet) -> bool:
    """
    Return whether ``data`` leaves out the cells ``blanks`` asks for: every y; or 2 to all but
    one of the pairs, each losing its y, its x, or with x and y some of each; a decimal y = ax
    without decimal divisors losing only y-values.
    """
    rows = len(data.answer)
    if blanks is Blanks.EVERY_Y:
        return data.blank_x == () and data.blank_y == tuple(range(rows))
    decimal_multiply = data.operation is MULTIPLY and data.number % 1 != 0
    if decimal_multiply and not sheet.decimal_divisors:
        blanks = Blanks.Y
    left_out = [*data.blank_x, *data.blank_y]
    shape = {
        Blanks.Y: not data.blank_x,
        Blanks.X: not data.blank_y,
        Blanks.X_AND_Y: bool(data.blank_x and data.blank_y),
    }[blanks]
    return (
        shape
        and 2 <= len(set(left_out)) == len(left_out) <= rows - 1
        and list(data.blank_x) == sorted(data.blank_x)
        and list(data.blank_y) == sorted(data.blank_y)
    )


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("blanks", list(Blanks))
def test_tables_to_complete_leave_out_the_cells_their_kind_of_blank_asks_for(
    blanks: Blanks, sheet: Sheet
) -> None:
    """
    Each table leaves out the cells ``blanks`` asks for, as ``_keeps_blanks`` describes, no pair
    losing both, the indexes ascending.
    """
    questions = _tables(sheet, blanks=(blanks,))
    assert [each.data for each in questions if not _keeps_blanks(each.data, blanks, sheet)] == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
def test_a_bank_holds_each_number_left_out_and_three_or_four_from_mistakes_or_all_there_are(
    sheet: Sheet,
) -> None:
    """
    Each bank is in ascending order, without repeats, and holds every number left out and 3 or 4
    others that mistakes make, all above 0. Where mistakes make fewer than 3 above 0, as for a
    few of the smallest numbers under y = x + 1, it holds them all, and 0 if they make it.
    """
    broken = []
    for each in _tables(sheet, given=(EQUATION,)):
        bank, missing = each.data.bank, set(missing_numbers(each.data))
        wrong = set(bank) - missing
        mistaken = numbers_from_mistakes(each.data, sheet.largest_number, sheet.places)
        if len(mistaken - {0}) < 3:
            fine = wrong == mistaken
        else:
            fine = len(wrong) in (3, 4) and wrong <= mistaken - {0}
        if not (fine and increasing(bank) and missing <= set(bank)):
            broken.append(each.data)
    assert broken == []


def test_without_a_bank_no_numbers_are_listed() -> None:
    """With ``number_bank`` off, no table has a bank."""
    assert {each.data.bank for each in _tables(DEFAULT_SHEET, number_bank=False)} == {()}


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_only_tables_given_as_a_graph_show_one_its_points_on_its_grid(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    A table given as a graph shows 2 to 5 points of its rule, x whole and increasing, each on
    its grid, its rule's number a multiple of 0.5 under y = x + a and y = x - a, else of 0.25; a
    table given otherwise shows no graph and no grid.
    """
    broken = []
    for each in _tables(sheet, multiple_choice=multiple_choice):
        data = each.data
        if data.given not in GRAPH_GIVENS:
            if data.graph != () or data.grid is not None:
                broken.append(data)
            continue
        xs = [x for x, _ in data.graph]
        unit = Decimal("0.5") if data.operation in (ADD, SUBTRACT) else Decimal("0.25")
        if not (
            2 <= len(data.graph) <= 5
            and _follows(data.operation, data.number, data.graph)
            and increasing(xs)
            and all(x % 1 == 0 for x in xs)
            and data.grid is not None
            and all(on_grid(data.grid, point) for point in data.graph)
            and data.number % unit == 0
        ):
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_stories_take_a_context_of_their_operation_that_suits_their_decimals(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    A table given as a story or a story's graph takes a context of its operation, a name only
    where its context has a ``{name}`` slot, and a context whose smaller quantity can be a
    decimal where an x is, and whose larger can where a y is; a table given otherwise has no
    context and no name.
    """
    broken = []
    for each in _tables(sheet, multiple_choice=multiple_choice):
        data, context = each.data, each.data.context
        if data.given not in (STORY, STORY_GRAPH):
            if context is not None or data.name is not None:
                broken.append(data)
            continue
        assert context is not None
        texts = (context.title, context.rule, context.smaller_noun, context.larger_noun)
        named = any("{name}" in text for text in texts)
        ys = [y for table in _tables_shown(each) for _, y in table]
        if not (
            _suits(context, data.operation, [x for x, _ in data.answer], ys)
            and (data.name in NAMES if named else data.name is None)
        ):
            broken.append(data)
    assert broken == []


def test_a_story_sheet_uses_every_context_before_any_repeats() -> None:
    """
    With whole numbers, any context fits, so twice as many stories as y = ax contexts use each
    context twice.
    """
    count = len(CONTEXTS[MULTIPLY])
    questions = _tables(Sheet((MULTIPLY,), (0,)), 2 * count, given=(STORY,))
    contexts = Counter(each.data.context for each in questions)
    assert sorted(contexts.values()) == [2] * count


@pytest.mark.parametrize("multiple_choice", [False, True])
def test_ways_of_giving_the_rule_and_forms_are_shared_evenly(multiple_choice: bool) -> None:
    """
    Twelve tables, to complete or to choose, give their rule each of the four ways three times,
    and are set out in each form, down, across and as lists, four times.
    """
    questions = _tables(DEFAULT_SHEET, 12, multiple_choice=multiple_choice)
    shared = (
        Counter(each.data.given for each in questions),
        Counter(each.data.form for each in questions),
    )
    assert shared == (
        {EQUATION: 3, STORY: 3, GRAPH: 3, STORY_GRAPH: 3},
        {DOWN: 4, ACROSS: 4, LISTS: 4},
    )


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
def test_a_table_to_choose_has_four_different_choices_one_right(sheet: Sheet) -> None:
    """
    Each table to choose has four different choices and one right one. "None of these" comes
    only last; when it is right, no table shown follows the rule. Asking which does NOT follow,
    the right choice doesn't follow the rule, and the three others, the answer among them, do.
    Else the right choice is the answer, and no other table shown follows the rule.
    """
    broken = []
    for each in _tables(sheet, multiple_choice=True):
        data, response = each.data, each.response
        assert isinstance(response, MultipleChoice)
        options = response.options
        right = _correct(each)
        others = [option for option in options if option != right]
        follow = [_follows(data.operation, data.number, option) for option in others]
        if right == NONE_OF_THESE:
            fine = not any(follow)
        elif data.does_not:
            fine = not _follows(data.operation, data.number, right) and all(follow)
            fine = fine and data.answer in others
        else:
            fine = right == data.answer and not any(follow)
        if not (
            fine and len(options) == len(set(options)) == 4 and NONE_OF_THESE not in options[:3]
        ):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
def test_tables_to_choose_keep_the_right_table_s_x_values_or_swap_another_choice(
    monkeypatch: pytest.MonkeyPatch, sheet: Sheet
) -> None:
    """
    Every table shown beside the right one has its x-values, or is another table shown, or the
    right one (left out when "None of these" answers), with x and y exchanged.

    - ``generator.NOT_SHARE``: 0, so no question asks which table does NOT follow.
    """
    monkeypatch.setattr(generator, "NOT_SHARE", 0)
    broken = []
    for each in _tables(sheet, multiple_choice=True):
        tables = _tables_shown(each)
        xs = [x for x, _ in each.data.answer]
        for table in tables:
            swapped = tuple((y, x) for x, y in table)
            mirrored = swapped in tables or swapped == each.data.answer
            if [x for x, _ in table] != xs and not mirrored:
                broken.append(table)
    assert broken == []


# Not the largest number 12 sheet: 12 different x-values rarely fit under it, and a real sheet
# then draws a plan without NOT, which NOT_SHARE 1 forbids.
@pytest.mark.parametrize("sheet", [TABLE_SHEETS[0], *TABLE_SHEETS[2:]])
def test_tables_asking_which_does_not_follow_have_three_pairs_and_x_values_of_their_own(
    monkeypatch: pytest.MonkeyPatch, sheet: Sheet
) -> None:
    """
    Asking which table does NOT follow the rule, each of the four tables has three pairs, no
    x-value in two tables, and the one that doesn't follow has no y-value of another table.

    - ``generator.NOT_SHARE``: 1, so every question asks it.
    """
    monkeypatch.setattr(generator, "NOT_SHARE", 1)
    broken = []
    for each in _tables(sheet, multiple_choice=True):
        tables = _tables_shown(each)
        wrong = _correct(each)
        assert isinstance(wrong, tuple)
        right_ys = {y for table in tables if table != wrong for _, y in table}
        if not (
            each.data.does_not
            and [len(table) for table in tables] == [3, 3, 3, 3]
            and len({x for table in tables for x, _ in table}) == 12
            and right_ys.isdisjoint(y for _, y in wrong)
        ):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize(("none_right_share", "none_is_right"), [(1, True), (0, False)])
def test_none_of_these_comes_last_answering_when_no_table_follows(
    monkeypatch: pytest.MonkeyPatch, none_right_share: float, none_is_right: bool
) -> None:
    """
    With "None of these" last on every question, it is the right choice exactly when it is
    asked to be: then the three tables shown are wrong, else the right table is among them.

    - ``generator.NOT_SHARE``: 0; ``generator.NONE_SHARE``: 1, so every question ends in it.
    - ``generator.NONE_RIGHT_SHARE``: as the case says.
    """
    monkeypatch.setattr(generator, "NOT_SHARE", 0)
    monkeypatch.setattr(generator, "NONE_SHARE", 1)
    monkeypatch.setattr(generator, "NONE_RIGHT_SHARE", none_right_share)
    shapes = set()
    for each in _tables(DEFAULT_SHEET, multiple_choice=True):
        assert isinstance(each.response, MultipleChoice)
        last = each.response.options[3]
        shapes.add(
            (last, _correct(each) == NONE_OF_THESE, each.data.answer in each.response.options)
        )
    assert shapes == {(NONE_OF_THESE, none_is_right, not none_is_right)}


def _slip_of(table: NumberPairs, other: NumberPairs) -> bool:
    """Return whether ``other`` is ``table`` with one or two y-values changed."""
    if [x for x, _ in table] != [x for x, _ in other]:
        return False
    return 1 <= sum(a != b for (_, a), (_, b) in zip(table, other, strict=True)) <= 2


def _swap_of(table: NumberPairs, other: NumberPairs) -> bool:
    """Return whether ``other`` is ``table`` with x and y exchanged."""
    return other == tuple((y, x) for x, y in table)


@pytest.mark.parametrize(
    ("slips", "mirrors", "alike", "holds_right"),
    [
        (("right",), ("none",), _slip_of, True),
        (("copy",), ("none",), _slip_of, False),
        (("none",), ("right",), _swap_of, True),
        (("none",), ("copy",), _swap_of, False),
    ],
)
def test_a_plan_s_slips_or_mirror_image_add_a_table_alike_to_the_right_one_or_a_wrong_one(
    monkeypatch: pytest.MonkeyPatch,
    slips: tuple[str, ...],
    mirrors: tuple[str, ...],
    alike: object,
    holds_right: bool,
) -> None:
    """
    A plan's slips or mirror image put two alike tables among the choices, one the other with
    one or two y-values slipped, or with x and y exchanged: the right table and its copy for
    ``"right"``, two wrong tables for ``"copy"``.

    - ``generator.NOT_SHARE``, ``generator.NONE_SHARE``, ``generator.SHARED_FIRST_SHARE``: 0, so
      every question has four tables and none share a first pair, which a mirror image needs.
    - ``generator.SLIPS``, ``generator.MIRRORS``: as the case says.
    """
    for name, value in (("NOT_SHARE", 0), ("NONE_SHARE", 0), ("SHARED_FIRST_SHARE", 0)):
        monkeypatch.setattr(generator, name, value)
    monkeypatch.setattr(generator, "SLIPS", slips)
    monkeypatch.setattr(generator, "MIRRORS", mirrors)
    assert callable(alike)
    broken = []
    for each in _tables(DEFAULT_SHEET, multiple_choice=True):
        tables = _tables_shown(each)
        answer = each.data.answer
        found = [
            (first, second)
            for first, second in combinations(tables, 2)
            if alike(first, second) or alike(second, first)
        ]
        if not any((answer in pair) is holds_right for pair in found):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize("shared_first_share", [1, 0])
def test_wrong_tables_differ_from_the_right_one_in_every_y_past_a_shared_first_pair(
    monkeypatch: pytest.MonkeyPatch, shared_first_share: float
) -> None:
    """
    Without slips, every wrong table's y-values differ from the right table's in the same pair,
    but for the first pair, which every table shares when the plan says so.

    - ``generator.NOT_SHARE``, ``generator.NONE_SHARE``: 0; ``generator.SLIPS``: none only.
    - ``generator.SHARED_FIRST_SHARE``: 1, every plan sharing the first pair, or 0, none.
    """
    for name, value in (("NOT_SHARE", 0), ("NONE_SHARE", 0)):
        monkeypatch.setattr(generator, name, value)
    monkeypatch.setattr(generator, "SLIPS", ("none",))
    monkeypatch.setattr(generator, "SHARED_FIRST_SHARE", shared_first_share)
    shared = int(shared_first_share)
    broken = []
    for each in _tables(DEFAULT_SHEET, multiple_choice=True):
        answer = each.data.answer
        for table in _tables_shown(each):
            if table == answer or [x for x, _ in table] != [x for x, _ in answer]:
                continue  # the right table, or one swapped, whose x-values differ
            same = [a == b for (_, a), (_, b) in zip(table, answer, strict=True)]
            if same != [bool(shared)] + [False] * (len(same) - 1):
                broken.append(table)
    assert broken == []


@pytest.mark.parametrize("sheet", TABLE_SHEETS)
def test_a_tiles_sheet_leaves_out_one_number_in_each_table_no_two_the_same(sheet: Sheet) -> None:
    """
    With ``distinct_answers``, twelve tables each leave out one number, none has a bank, and no
    two leave out the same number.
    """
    questions = _tables(sheet, 12, distinct_answers=True)
    missing = [missing_numbers(each.data) for each in questions]
    shapes = {
        (len(numbers), each.data.bank) for numbers, each in zip(missing, questions, strict=True)
    }
    assert (shapes, len({numbers[0] for numbers in missing})) == ({(1, ())}, 12)


@pytest.mark.parametrize(
    ("used", "last_pairs", "last_blank_x", "last_blank_y"),
    [
        # 5, only ever a y, is left when the first table has taken 1, the last x
        ([0, 2, 3, 4], pairs(("1", "2"), ("2", "3"), ("4", "5")), (), (2,)),
        # 4 is left as an x, so the second table leaves out an x as dealt
        ([0, 2, 3], pairs(("1", "2"), ("2", "3"), ("4", "5")), (2,), ()),
    ],
)
def test_a_tiles_sheet_s_table_finding_no_new_number_is_made_from_one_still_left(
    monkeypatch: pytest.MonkeyPatch,
    used: list[int],
    last_pairs: NumberPairs,
    last_blank_x: tuple[int, ...],
    last_blank_y: tuple[int, ...],
) -> None:
    """
    Two tables of y = x + 1 up to 5, the first dealt a missing y and the second a missing x. The
    first leaves out 1; the second draws x = 0, used already, so a pair holding a number still
    left takes the place of its first pair: an x if there is one, else a y.

    - ``generator.DISTINCT_TRIES``: 1, so the second table is drawn once before that.
    - ``random.shuffle``: reverses, so the last table is dealt first, the missing x, ticked last.
    - ``random.choice``: for each table drawn, its kind of rule, then for the last the number
      left, then the fraction bar, for the last its rule's number, how many pairs and the column.
    - ``random.randrange``: the rule's number, the row left out, then the pair to replace, by index.
    - ``random.random``: not evenly spaced.
    - ``random.sample``: the lowest x-values.
    """
    monkeypatch.setattr(generator, "DISTINCT_TRIES", 1)
    reverse_shuffle(monkeypatch)
    drawn = [LAST, LAST, 3, LAST]
    choice_returns(monkeypatch, [*drawn, *drawn, LAST, LAST, LAST, LAST, 3, LAST])
    randrange_returns(monkeypatch, [0, 0, 0, 0, 0, 0])
    random_always_returns(monkeypatch, 0.9)
    sample_first(monkeypatch)
    questions = generate_pattern_table_questions(
        2,
        operations=[ADD],
        rule_places=[0],
        given=[EQUATION],
        blanks=[Blanks.Y, Blanks.X],
        forms=[DOWN],
        distinct_answers=True,
        used={Decimal(number) for number in used},
        largest_number=5,
    )
    first = pairs(("0", "1"), ("1", "2"), ("2", "3"))
    assert [each.data for each in questions] == [
        PatternTableQuestionData(ADD, Decimal(1), first, blank_y=(0,)),
        PatternTableQuestionData(
            ADD, Decimal(1), last_pairs, blank_x=last_blank_x, blank_y=last_blank_y
        ),
    ]


@pytest.mark.parametrize(
    ("operations", "given", "blanks", "largest_number", "kind_named", "expected"),
    [
        # y = x / 2: y 1 to 6, x 2 to 12 even
        ([DIVIDE], [EQUATION], [Blanks.X, Blanks.Y], 12, False, [*range(1, 7), 8, 10, 12]),
        ([DIVIDE], [EQUATION, STORY], [Blanks.X, Blanks.Y], 12, True, [*range(1, 7), 8, 10, 12]),
        ([MULTIPLY], [EQUATION], [Blanks.X, Blanks.X_AND_Y], 12, False, [*range(1, 7), 8, 10, 12]),
        ([ADD], [EQUATION], [Blanks.X, Blanks.Y], 5, False, range(6)),
        ([SUBTRACT], [EQUATION], [Blanks.Y], 5, True, range(5)),
        # a graph takes any of the 10, and those not given as one any left
        ([ADD], [GRAPH], [Blanks.Y], 10, False, range(1, 11)),
        ([ADD], [EQUATION, STORY_GRAPH], [Blanks.Y], 10, False, range(1, 11)),
        (
            [ADD, SUBTRACT, MULTIPLY, DIVIDE],
            [EQUATION],
            [Blanks.X, Blanks.Y, Blanks.X_AND_Y],
            12,
            False,
            range(13),
        ),
    ],
)
def test_a_tiles_sheet_of_as_many_tables_as_numbers_leaves_out_every_one(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    given: list[RuleGiven],
    blanks: list[Blanks],
    largest_number: int,
    kind_named: bool,
    expected: Sequence[int],
) -> None:
    """
    As many tables as ``count_possible_answers`` counts, their rules' numbers whole, leave out
    every number a table can, once each, and each table follows its rule.

    - ``generator.DISTINCT_TRIES``: 1, so tables soon run short of new numbers.
    """
    monkeypatch.setattr(generator, "DISTINCT_TRIES", 1)
    count = count_possible_answers(
        100,
        operations=operations,
        rule_places=[0],
        given=given,
        blanks=blanks,
        largest_number=largest_number,
    )
    questions = generate_pattern_table_questions(
        count,
        operations=operations,
        rule_places=[0],
        given=given,
        blanks=blanks,
        distinct_answers=True,
        kind_named=kind_named,
        largest_number=largest_number,
    )
    missing = sorted(value for each in questions for value in missing_numbers(each.data))
    follow = [
        _follows(each.data.operation, each.data.number, each.data.answer)
        and increasing([x for x, _ in each.data.answer])
        for each in questions
    ]
    assert (missing, follow) == ([*expected], [True] * len(expected))


def test_a_tiles_sheet_gives_no_more_rules_as_graphs_than_graphs_have_numbers_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Eleven tables, as many as ``count_possible_answers`` counts, of y = x + a in tenths up to 5,
    each missing a y: graphs, whose rules hold only 0.5 and 1.5, have five numbers for it, so
    five rules are given as graphs and six as equations.

    - ``random.shuffle``: reverses, which would give the odd table's rule as a graph, ticked
      last, if there were a sixth number.
    """
    reverse_shuffle(monkeypatch)
    questions = generate_pattern_table_questions(
        11,
        operations=[ADD],
        rule_places=[1],
        given=[EQUATION, GRAPH],
        blanks=[Blanks.Y],
        distinct_answers=True,
        largest_number=5,
        largest_addend=2,
    )
    assert Counter(each.data.given for each in questions) == {EQUATION: 6, GRAPH: 5}


@pytest.mark.parametrize("sheet", GRAPH_SHEETS)
@pytest.mark.parametrize(("multiple_choice", "point_counts"), [(False, {3}), (True, {2, 3})])
def test_every_graph_s_points_follow_its_rule_on_its_grid(
    multiple_choice: bool, point_counts: set[int], sheet: Sheet
) -> None:
    """
    Each graph question's answer has 3 points to plot, or 2 or 3 on a graph to choose, that
    follow its rule, x whole and increasing, its smaller quantity from 0 under y = x + a and
    y = x - a and from 2 under y = ax and y = x / a, every coordinate at most the largest number
    and on its grid, which has 9 to 12 gridlines each way.
    """
    broken = []
    counts = set()
    for each in _graphs(sheet, multiple_choice=multiple_choice):
        data = each.data
        xs = [x for x, _ in data.answer]
        counts.add(len(data.answer))
        grid = data.grid
        if not (
            _follows(data.operation, data.number, data.answer)
            and increasing(xs)
            and all(x % 1 == 0 for x in xs)
            and _smaller(data.operation, data.answer)[0]
            >= (0 if data.operation in (ADD, SUBTRACT) else 2)
            and all(value <= sheet.largest_number for pair in data.answer for value in pair)
            and all(on_grid(grid, point) for point in data.answer)
            and 9 <= grid.x_lines <= 12
            and 9 <= grid.y_lines <= 12
        ):
            broken.append(data)
    assert (broken, counts <= point_counts) == ([], True)


@pytest.mark.parametrize("sheet", GRAPH_SHEETS)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_every_graphed_rule_is_of_a_ticked_kind_on_whole_or_half_units(
    multiple_choice: bool, sheet: Sheet
) -> None:
    """
    Each graph question's rule is of a ticked operation and count of decimal places, its number
    a multiple of 0.5 under y = x + a and y = x - a, else of 0.25.
    """
    broken = []
    for each in _graphs(sheet, multiple_choice=multiple_choice):
        operation, number = each.data.operation, each.data.number
        unit = Decimal("0.5") if operation in (ADD, SUBTRACT) else Decimal("0.25")
        if not (
            operation in sheet.operations
            and decimal_places(number) in sheet.rule_places
            and number % unit == 0
        ):
            broken.append((operation, number))
    assert broken == []


@pytest.mark.parametrize("sheet", GRAPH_SHEETS)
def test_a_graph_to_choose_has_four_different_graphs_on_its_grid_one_right(sheet: Sheet) -> None:
    """
    Each graph to choose has four different graphs, every point on the question's grid; the one
    right graph is the answer, and no other follows the rule.
    """
    broken = []
    for each in _graphs(sheet, multiple_choice=True):
        data, response = each.data, each.response
        assert isinstance(response, MultipleChoice)
        others = [option for option in response.options if option != data.answer]
        if not (
            _correct(each) == data.answer
            and len(set(response.options)) == 4
            and len(others) == 3
            and not any(_follows(data.operation, data.number, option) for option in others)
            and all(on_grid(data.grid, point) for option in response.options for point in option)
        ):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize("multiple_choice", [False, True])
def test_graph_questions_give_their_rule_as_an_equation_or_a_story_never_a_graph(
    multiple_choice: bool,
) -> None:
    """
    Asked for every way of giving the rule, twelve graph questions give it as an equation six
    times and as a story six times, each story with a context of its operation whose larger
    quantity can be a decimal where a y is; points to plot are written, graphs to choose
    lettered.
    """
    questions = _graphs(DEFAULT_SHEET, 12, given=tuple(RuleGiven), multiple_choice=multiple_choice)
    broken = []
    for each in questions:
        data, context = each.data, each.data.context
        if data.given is STORY:
            assert context is not None
            graphs = each.response.options if isinstance(each.response, MultipleChoice) else []
            ys = [y for graph in [data.answer, *graphs] for _, y in graph]
            if not _suits(context, data.operation, [x for x, _ in data.answer], ys):
                broken.append(data)
        elif context is not None or data.name is not None:
            broken.append(data)
    kinds = {type(each.response) for each in questions}
    expected_kind = MultipleChoice if multiple_choice else FreeResponse
    assert (Counter(each.data.given for each in questions), broken, kinds) == (
        {EQUATION: 6, STORY: 6},
        [],
        {expected_kind},
    )


@pytest.mark.parametrize(
    ("question_types", "count", "expected"),
    [
        ([QuestionType.TABLE, QuestionType.GRAPH], 12, {"table": 6, "graph": 6}),
        ([QuestionType.TABLE, QuestionType.GRAPH], 3, {"table": 2, "graph": 1}),
        ([QuestionType.GRAPH, QuestionType.TABLE], 3, {"table": 1, "graph": 2}),
        ([QuestionType.TABLE, QuestionType.TABLE], 4, {"table": 4}),
        ([QuestionType.GRAPH], 3, {"graph": 3}),
        ([QuestionType.KIND], 3, {"kind": 3}),
        (
            [QuestionType.TABLE, QuestionType.GRAPH, QuestionType.KIND],
            13,
            {"table": 5, "graph": 4, "kind": 4},
        ),
        ([QuestionType.RULE_NUMBER], 3, {"rule number": 3}),
        (
            [
                QuestionType.TABLE,
                QuestionType.RULE_NUMBER,
                QuestionType.GRAPH,
                QuestionType.KIND,
            ],
            14,
            {"table": 4, "rule number": 4, "graph": 3, "kind": 3},
        ),
        ([QuestionType.TABLE, QuestionType.GRAPH], 0, {}),
    ],
)
def test_a_sheet_shares_its_questions_among_its_types_in_shuffled_order(
    monkeypatch: pytest.MonkeyPatch,
    question_types: list[QuestionType],
    count: int,
    expected: dict[str, int],
) -> None:
    """
    A sheet's questions are shared as evenly as can be among its types, the first types taking
    any left over, a type ticked twice counted once.

    - ``random.shuffle`` reverses the list.
    """
    reverse_shuffle(monkeypatch)
    questions = generate_numerical_patterns_questions(count, question_types)
    kinds = Counter(
        "rule number"
        if isinstance(each.data, PatternNumberQuestionData)
        else "kind"
        if isinstance(each.data, PatternKindQuestionData) or each.data.kind_named
        else "table"
        if isinstance(each.data, PatternTableQuestionData)
        else "graph"
        for each in questions
    )
    assert kinds == expected


def test_a_sheet_s_settings_reach_every_type_of_question() -> None:
    """
    A lettered sheet of tables, graphs, questions on a pattern's kind and questions on a rule's
    number, y = x + a with tenths up to 50, makes every question lettered, every rule y = x + a
    with a tenths number, every number of its pairs at most 50.
    """
    questions = generate_numerical_patterns_questions(
        12,
        operations=[ADD],
        rule_places=[1],
        multiple_choice=True,
        largest_number=50,
    )
    shapes = set()
    for each in questions:
        data = each.data
        if isinstance(data, PatternNumberQuestionData):
            number, table = data.answer, data.pairs
        elif isinstance(data, PatternKindQuestionData):
            number, table = data.number, data.pairs
        else:
            number, table = data.number, data.answer
        shapes.add(
            (
                type(each.response),
                data.operation,
                decimal_places(number),
                max(value for pair in table for value in pair) <= 50,
            )
        )
    assert shapes == {(MultipleChoice, ADD, 1, True)}


def test_tables_and_questions_on_a_kind_share_the_numbers_a_tiles_sheet_leaves_out() -> None:
    """
    A tiles sheet of twelve tables, half naming their rule's kind, leaves out one number in each,
    no two the same.
    """
    questions = generate_numerical_patterns_questions(
        12, [QuestionType.TABLE, QuestionType.KIND], distinct_answers=True
    )
    tables = [each.data for each in questions if isinstance(each.data, PatternTableQuestionData)]
    missing = [value for data in tables for value in missing_numbers(data)]
    named = Counter(data.kind_named for data in tables)
    assert (named, len(missing), len(set(missing))) == ({True: 6, False: 6}, 12, 12)


@pytest.mark.parametrize(
    ("question_types", "count"),
    [
        ([QuestionType.TABLE, QuestionType.RULE_NUMBER], 6),
        ([QuestionType.RULE_NUMBER, QuestionType.TABLE], 6),
        ([QuestionType.TABLE, QuestionType.KIND, QuestionType.RULE_NUMBER], 9),
    ],
)
def test_tables_on_a_tiles_sheet_leave_out_none_of_its_rules_numbers(
    question_types: list[QuestionType], count: int
) -> None:
    """
    A tiles sheet on y = x / a up to 24 asks for all three numbers a can be, 2, 3 and 4, once
    each, and its tables each leave out a y-value, 1 to 12, that is none of them, nor another's.
    """
    questions = generate_numerical_patterns_questions(
        count,
        question_types,
        operations=[DIVIDE],
        rule_places=[0],
        blanks=[Blanks.Y],
        distinct_answers=True,
        largest_number=24,
    )
    numbers = [
        each.data.answer for each in questions if isinstance(each.data, PatternNumberQuestionData)
    ]
    missing = [
        value
        for each in questions
        if isinstance(each.data, PatternTableQuestionData)
        for value in missing_numbers(each.data)
    ]
    assert (sorted(numbers), len({*numbers, *missing})) == ([2, 3, 4], count)


@pytest.mark.parametrize(
    (
        "operations",
        "rule_places",
        "given",
        "blanks",
        "largest_number",
        "decimal_x",
        "most",
        "expected",
    ),
    [
        # y = x + 1: x 0 to 4, y 1 to 5
        ([ADD], [0], [EQUATION], [Blanks.Y], 5, False, 100, 5),
        ([ADD], [0], [EQUATION], [Blanks.X], 5, False, 100, 5),
        ([ADD], [0], [EQUATION], [Blanks.X_AND_Y], 5, False, 100, 6),
        ([ADD], [0], [EQUATION], [Blanks.EVERY_Y, Blanks.Y], 5, False, 100, 5),
        ([ADD], [0], [EQUATION], [Blanks.Y], 5, False, 3, 3),
        # y = x + 1 with decimal x: x from 0.1 to 3.9, none whole
        ([ADD], [0], [EQUATION], [Blanks.X], 5, True, 100, 36),
        # y = 2x: x 1 to 6, y 2 to 12 even
        ([MULTIPLY], [0], [EQUATION], [Blanks.Y], 12, False, 100, 6),
        ([MULTIPLY], [0], [EQUATION], [Blanks.X_AND_Y], 12, False, 100, 9),
        # y = ax, a 0.1 to 0.9, x 1 to 6: only y is left out beside a decimal a, so x blanks
        # count the 30 different products of a and x
        ([MULTIPLY], [1], [EQUATION], [Blanks.X], 6, False, 100, 30),
        # y = x + a, a 1 to 6, takes y from 1 to 10 alone when given as a graph: hundredths
        # aren't graphed
        ([ADD], [0, 2], [GRAPH], [Blanks.Y], 10, False, 200, 10),
        ([ADD], [0, 2], [EQUATION, GRAPH], [Blanks.Y], 10, False, 200, 21),
        ([ADD], [0, 2], [EQUATION], [Blanks.Y], 10, False, 200, 110),
    ],
)
def test_count_possible_answers_counts_numbers_a_table_can_leave_out(
    operations: list[Operation],
    rule_places: list[int],
    given: list[RuleGiven],
    blanks: list[Blanks],
    largest_number: int,
    decimal_x: bool,
    most: int,
    expected: int,
) -> None:
    """
    The count is the different numbers the rules' tables can leave out in the columns ticked,
    up to ``most``; questions given as a graph count only graphed rules' numbers, every other
    question, as given is shared, taking another rule.
    """
    count = count_possible_answers(
        most,
        operations=operations,
        rule_places=rule_places,
        given=given,
        blanks=blanks,
        decimal_x=decimal_x,
        largest_number=largest_number,
        places=1 if decimal_x else 2,
    )
    assert count == expected


def test_count_possible_answers_errors() -> None:
    """The count refuses as the table generator does: here, with no rule fitting."""
    with pytest.raises(ValueError) as error:
        count_possible_answers(10, operations=[MULTIPLY], rule_places=[0], largest_number=11)
    assert str(error.value) == (
        "No rule fits these limits: raise the largest number, or allow more kinds of rule."
    )


@pytest.mark.parametrize(
    ("operation", "rule_place", "largest_number", "any_hundredths", "count"),
    [
        (ADD, 0, 100, False, 25),
        (ADD, 0, 12, False, 8),
        (ADD, 0, 4, False, 0),
        (ADD, 1, 100, False, 225),
        (ADD, 2, 100, False, 250),
        (ADD, 2, 100, True, 2250),
        (MULTIPLY, 0, 100, False, 11),
        (MULTIPLY, 0, 30, False, 4),
        (MULTIPLY, 0, 11, False, 0),
        (MULTIPLY, 1, 12, False, 18),
        # x from 2 to 6 can't stay at most 5, whatever a is
        (MULTIPLY, 1, 5, False, 0),
        (MULTIPLY, 2, 5, True, 0),
        (MULTIPLY, 2, 100, False, 120),
    ],
)
def test_rule_count_counts_rules_leaving_room_for_five_pairs(
    operation: Operation, rule_place: int, largest_number: int, any_hundredths: bool, count: int
) -> None:
    """
    Rule numbers run from the lowest whole rule, or a place's smallest unit, to the largest
    addend and 4 below the largest number, or the largest factor and a sixth of it; tenths skip
    whole numbers and hundredths end in 5 unless any hundredths are asked for.
    """
    assert (
        generator._rule_count(operation, rule_place, pattern_limits(largest_number, any_hundredths))
        == count
    )


@pytest.mark.parametrize(
    ("operation", "rule_place", "any_hundredths", "index", "number"),
    [
        (ADD, 0, False, 0, Decimal(1)),
        (ADD, 0, False, 24, Decimal(25)),
        (MULTIPLY, 0, False, 0, Decimal(2)),
        (MULTIPLY, 1, False, 8, Decimal("0.9")),
        (MULTIPLY, 1, False, 9, Decimal("1.1")),
        (ADD, 1, False, 224, Decimal("24.9")),
        (ADD, 2, False, 0, Decimal("0.05")),
        (ADD, 2, False, 249, Decimal("24.95")),
        (ADD, 2, True, 0, Decimal("0.01")),
        (ADD, 2, True, 9, Decimal("0.11")),
        (ADD, 2, True, 2249, Decimal("24.99")),
    ],
)
def test_nth_rule_counts_through_whole_tenths_or_hundredths_skipping_whole_numbers(
    operation: Operation, rule_place: int, any_hundredths: bool, index: int, number: Decimal
) -> None:
    """The rule number at an index: whole from the lowest rule, tenths and hundredths skipping
    numbers with a last digit 0, hundredths ending in 5 unless any are asked for."""
    found = generator._nth_rule(operation, rule_place, pattern_limits(100, any_hundredths), index)
    assert found == number


@pytest.mark.parametrize(
    ("operation", "number", "need", "expected"),
    [
        (
            MULTIPLY,
            Decimal("1.5"),
            2,
            pairs(
                ("2", "3"),
                ("3", "4.5"),
                ("4", "6"),
                ("5", "7.5"),
                ("6", "9"),
                ("7", "10.5"),
                ("8", "12"),
            ),
        ),
        # quarters land on half units at even x only
        (
            MULTIPLY,
            Decimal("0.75"),
            3,
            pairs(("2", "1.5"), ("4", "3"), ("6", "4.5"), ("8", "6"), ("10", "7.5"), ("12", "9")),
        ),
        (
            ADD,
            Decimal("4.5"),
            3,
            pairs(
                ("0", "4.5"),
                ("1", "5.5"),
                ("2", "6.5"),
                ("3", "7.5"),
                ("4", "8.5"),
                ("5", "9.5"),
                ("6", "10.5"),
                ("7", "11.5"),
            ),
        ),
        # the y-axis counts in fives to reach the third point, 40
        (
            MULTIPLY,
            Decimal(10),
            3,
            pairs(("2", "20"), ("3", "30"), ("4", "40"), ("5", "50"), ("6", "60")),
        ),
        (
            ADD,
            Decimal(20),
            3,
            pairs(("0", "20"), ("1", "21"), ("2", "22"), ("3", "23"), ("4", "24")),
        ),
        # no multiple of 0.5, or only one point within 100
        (ADD, Decimal("0.25"), 2, ()),
        (MULTIPLY, Decimal(50), 2, ()),
    ],
)
def test_grid_points_are_the_rule_s_points_on_the_first_grid_with_enough(
    operation: Operation, number: Decimal, need: int, expected: NumberPairs
) -> None:
    """
    The points are those of the rule with whole x on the first grid, smallest steps first, with
    at least ``need`` of them, each coordinate on a gridline or halfway, at most 100.
    """
    assert generator._grid_points(operation, number, pattern_limits(), need) == expected


@pytest.mark.parametrize(
    ("graphs", "expected"),
    [
        ([pairs(("1", "4"), ("2", "5"), ("4", "7"))], QuadrantGrid(1, 9, 1, 9)),
        ([pairs(("2", "30"), ("4", "60"))], QuadrantGrid(1, 9, 5, 12)),
        ([pairs(("20", "1"))], QuadrantGrid(2, 10, 1, 9)),
        (
            [pairs(("2", "3"), ("4", "6")), pairs(("3", "2"), ("6", "4.5"))],
            QuadrantGrid(1, 9, 1, 9),
        ),
        ([pairs(("1", "0.25"))], None),
        # 2.5 is halfway only on a grid of ones, which can't reach 13
        ([pairs(("1", "2.5"), ("3", "13"))], None),
    ],
)
def test_fitted_grid_takes_each_axis_s_first_step_holding_every_point(
    graphs: list[NumberPairs], expected: QuadrantGrid | None
) -> None:
    """
    Each axis takes the first step that puts every coordinate on a gridline or halfway within
    12 gridlines, and as many gridlines as reach the largest, at least 9; no grid if an axis has
    no such step.
    """
    assert generator._fitted_grid(graphs) == expected


@pytest.mark.parametrize(
    ("low", "high", "scale", "count"),
    [(2, 6, 1, 5), (2, 1, 1, 0), (20, 35, 10, 14), (0, 9, 10, 9), (10, 10, 10, 0)],
)
def test_x_count_counts_whole_x_values_or_only_decimals(
    low: int, high: int, scale: int, count: int
) -> None:
    """From 2 to 6, five whole x-values; from 2.0 to 3.5 in tenths, 2.1 to 2.9 and 3.1 to 3.5."""
    assert generator._x_count(low, high, scale) == count


@pytest.mark.parametrize(
    ("low", "index", "scale", "unit"),
    [(2, 3, 1, 5), (20, 0, 10, 21), (20, 9, 10, 31), (0, 0, 10, 1)],
)
def test_nth_x_skips_whole_numbers_among_decimals(
    low: int, index: int, scale: int, unit: int
) -> None:
    """The tenth decimal x-value from 2.0 is 3.1, 3.0 being whole."""
    assert generator._nth_x(low, index, scale) == unit


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (Decimal(1), [Decimal(2), Decimal(3)]),
        (Decimal(5), [Decimal(3), Decimal(4), Decimal(6), Decimal(7)]),
        (Decimal("1.5"), [Decimal("0.5"), Decimal("2.5"), Decimal("3.5"), Decimal("0.75")]),
        (Decimal("0.25"), [Decimal("1.25"), Decimal("2.25"), Decimal("0.125")]),
    ],
)
def test_nearby_numbers_are_1_or_2_away_above_0_and_half_a_decimal(
    number: Decimal, expected: list[Decimal]
) -> None:
    """A slip reads a rule's number 1 or 2 more or less, above 0, or a decimal as its half."""
    assert generator._nearby_numbers(number) == expected


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (Decimal(4), []),
        (Decimal("1.5"), [Decimal(15), Decimal("0.15")]),
        (Decimal("0.25"), [Decimal("2.5"), Decimal("0.025")]),
        (Decimal("2.05"), [Decimal("20.5"), Decimal("0.205"), Decimal("2.5")]),
        (Decimal("3.07"), [Decimal("30.7"), Decimal("0.307"), Decimal("3.7")]),
    ],
)
def test_decimal_place_slips_move_the_point_or_read_hundredths_as_tenths(
    number: Decimal, expected: list[Decimal]
) -> None:
    """A decimal becomes 10 times and a tenth of itself, and with no tenths, 2.05 reads as 2.5;
    a whole number has no slips."""
    assert generator._decimal_place_slips(number) == expected


@pytest.mark.parametrize(
    ("operation", "number", "right", "shared", "places", "expected"),
    [
        (
            # y = x / 3 has thirds, so no inverse table
            MULTIPLY,
            Decimal(3),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            0,
            0,
            [
                (2.0, pairs(("2", "5"), ("4", "7"), ("5", "8"))),
                (0.25, pairs(("2", "2"), ("4", "4"), ("5", "5"))),
                (0.25, pairs(("2", "4"), ("4", "8"), ("5", "10"))),
                (0.25, pairs(("2", "8"), ("4", "16"), ("5", "20"))),
                (0.25, pairs(("2", "10"), ("4", "20"), ("5", "25"))),
                (2.0, pairs(("6", "2"), ("12", "4"), ("15", "5"))),
                (1.0, pairs(("2", "3"), ("4", "6"), ("5", "9"))),
            ],
        ),
        (
            # sharing the first pair: y = x stops increasing; count on replaces swapped and row
            # count
            MULTIPLY,
            Decimal(3),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            1,
            0,
            [
                (2.0, pairs(("2", "6"), ("4", "7"), ("5", "8"))),
                (1 / 3, pairs(("2", "6"), ("4", "8"), ("5", "10"))),
                (1 / 3, pairs(("2", "6"), ("4", "16"), ("5", "20"))),
                (1 / 3, pairs(("2", "6"), ("4", "20"), ("5", "25"))),
                (2.0, pairs(("2", "6"), ("4", "9"), ("5", "12"))),
            ],
        ),
        (
            # y = x - 2.5 goes below 0; half of 2.5 and a tenth of it have hundredths
            ADD,
            Decimal("2.5"),
            pairs(("1", "3.5"), ("2", "4.5"), ("4", "6.5")),
            0,
            1,
            [
                (2.0, pairs(("1", "2.5"), ("2", "5"), ("4", "10"))),
                (0.25, pairs(("1", "1.5"), ("2", "2.5"), ("4", "4.5"))),
                (0.25, pairs(("1", "2.5"), ("2", "3.5"), ("4", "5.5"))),
                (0.25, pairs(("1", "4.5"), ("2", "5.5"), ("4", "7.5"))),
                (0.25, pairs(("1", "5.5"), ("2", "6.5"), ("4", "8.5"))),
                (1.0, pairs(("1", "26"), ("2", "27"), ("4", "29"))),
                (2.0, pairs(("3.5", "1"), ("4.5", "2"), ("6.5", "4"))),
                (1.0, pairs(("1", "2.5"), ("2", "5"), ("4", "7.5"))),
            ],
        ),
    ],
)
def test_rule_tables_are_the_mistakes_tables_that_fit_weighted_by_kind(
    operation: Operation,
    number: Decimal,
    right: NumberPairs,
    shared: int,
    places: int,
    expected: list[tuple[float, NumberPairs]],
) -> None:
    """
    The wrong tables, in kind order (inverse, other operation, nearby numbers, decimal place,
    then count on, or swapped and row count), each kind's weight shared among the tables of it
    that fit: numbers from 0 to 125 with at most ``places`` places, columns increasing, no
    y-value the right table's past a shared first pair.
    """
    found = generator._rule_tables(operation, number, right, shared, places, pattern_limits())
    assert found == expected


@pytest.mark.parametrize(
    ("operation", "number", "base", "shared", "places", "chosen", "sampled", "expected"),
    [
        (
            MULTIPLY,
            Decimal(3),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            0,
            0,
            [1, 1, Decimal(3)],
            [[2]],
            pairs(("2", "6"), ("4", "12"), ("5", "18")),
        ),
        (
            # past a shared first pair: two slips, one down by 1, one up by a
            MULTIPLY,
            Decimal(3),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            1,
            0,
            [2, -1, Decimal(1), 1, Decimal(3)],
            [[1, 2]],
            pairs(("2", "6"), ("4", "11"), ("5", "18")),
        ),
        # 12 up by 10 passes 15
        (
            MULTIPLY,
            Decimal(3),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            0,
            0,
            [1, 1, Decimal(10)],
            [[1]],
            None,
        ),
        # 3.5 down by 10 is below 0
        (
            ADD,
            Decimal("2.5"),
            pairs(("1", "3.5"), ("2", "4.5"), ("4", "6.5")),
            0,
            1,
            [1, -1, Decimal(10)],
            [[0]],
            None,
        ),
    ],
)
def test_slipped_miscomputes_one_or_two_y_values_by_1_10_or_a(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    base: NumberPairs,
    shared: int,
    places: int,
    chosen: list[object],
    sampled: list[list[int]],
    expected: NumberPairs | None,
) -> None:
    """
    The rows drawn past the shared first pair each change by 1, 10, or under y = ax by a, up or
    down; no table if a y-value leaves 0 to 125 or the y-values stop increasing.

    - ``random.choice`` returns, in order: how many rows slip, then for each its sign and
      amount.
    - ``random.sample`` returns the rows that slip.
    """
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    assert generator._slipped(base, operation, number, shared, places, pattern_limits()) == expected


@pytest.mark.parametrize(
    ("blanks", "rows", "one_blank", "ranged", "drawn", "sampled", "chosen", "randoms", "expected"),
    [
        (Blanks.EVERY_Y, 4, False, [], [], [], [], [], ((), (0, 1, 2, 3))),
        (Blanks.EVERY_Y, 3, True, [], [], [], [], [], ((), (0, 1, 2))),
        (Blanks.Y, 4, True, [2], [], [], [Blanks.Y], [], ((), (2,))),
        (Blanks.X_AND_Y, 5, True, [4], [], [], [Blanks.X], [], ((4,), ())),
        (Blanks.Y, 4, False, [], [3], [[3, 0, 2]], [], [], ((), (0, 2, 3))),
        (Blanks.X, 5, False, [], [2], [[4, 1]], [], [], ((1, 4), ())),
        (Blanks.X_AND_Y, 3, False, [], [2], [[1, 0]], [], [], ((1,), (0,))),
        (Blanks.X_AND_Y, 4, False, [], [3], [[3, 0, 2]], [], [0.7], ((3,), (0, 2))),
        (Blanks.X_AND_Y, 4, False, [], [3], [[3, 0, 2]], [], [0.2], ((2, 3), (0,))),
    ],
)
def test_blank_cells_leave_out_every_y_one_number_or_some_pairs_x_or_y(
    monkeypatch: pytest.MonkeyPatch,
    blanks: Blanks,
    rows: int,
    one_blank: bool,
    ranged: list[int],
    drawn: list[int],
    sampled: list[list[int]],
    chosen: list[Blanks],
    randoms: list[float],
    expected: tuple[tuple[int, ...], tuple[int, ...]],
) -> None:
    """
    Every y for every y; with one blank, the pair drawn loses a number in a column its kind
    allows; else 2 to all but one of the pairs lose their y or x, or with x and y, the first
    drawn its x, the second its y, each other either.

    - ``random.randrange``, ``random.choice``: the pair and the column of one blank.
    - ``random.randint``, ``random.sample``: how many pairs lose a number, and which.
    - ``random.random``: below 0.5, a third or later pair drawn loses its x.
    """
    randrange_returns(monkeypatch, ranged)
    randint_returns(monkeypatch, drawn)
    sample_returns(monkeypatch, sampled)
    choice_returns(monkeypatch, chosen)
    random_returns(monkeypatch, randoms)
    assert generator._blank_cells(blanks, rows, one_blank) == expected


@pytest.mark.parametrize(
    (
        "operation",
        "number",
        "table",
        "blank_x",
        "blank_y",
        "kind_named",
        "drawn",
        "chosen",
        "sampled",
        "expected",
    ),
    [
        (
            # mistakes 2, 3, 4, 6, 7, 8, 10 and 18; -1 is below 0, and 5 and 9 are right
            ADD,
            Decimal(3),
            pairs(("1", "4"), ("2", "5"), ("4", "7"), ("6", "9")),
            (),
            (1, 3),
            False,
            0.1,
            [3],
            [[Decimal(18), Decimal(4), Decimal(7)]],
            (Decimal(4), Decimal(5), Decimal(7), Decimal(9), Decimal(18)),
        ),
        (
            # x from y = 12: 48, 8, 4, 2 and 12
            MULTIPLY,
            Decimal(4),
            pairs(("2", "8"), ("3", "12"), ("5", "20")),
            (1,),
            (),
            False,
            0.1,
            [4],
            [[Decimal(2), Decimal(4), Decimal(8), Decimal(48)]],
            (Decimal(2), Decimal(3), Decimal(4), Decimal(8), Decimal(48)),
        ),
        (
            # a decimal rule adds 25 and 0.25, the point slipped
            ADD,
            Decimal("0.5"),
            pairs(("1", "1.5"), ("2", "2.5"), ("3", "3.5")),
            (),
            (1,),
            False,
            0.1,
            [3],
            [[Decimal("0.25"), Decimal(25), Decimal(1)]],
            (Decimal("0.25"), Decimal(1), Decimal("2.5"), Decimal(25)),
        ),
        (
            # the first table, its shown 2, 4, 6 and 7 left out of the draw: 3, 8, 10 and 18
            ADD,
            Decimal(3),
            pairs(("1", "4"), ("2", "5"), ("4", "7"), ("6", "9")),
            (),
            (1, 3),
            False,
            0.9,
            [3],
            [[Decimal(3), Decimal(8), Decimal(18)], []],
            (Decimal(3), Decimal(5), Decimal(8), Decimal(9), Decimal(18)),
        ),
        (
            # only 0.25 and 25 aren't shown, so the third is one that is
            ADD,
            Decimal("0.5"),
            pairs(("1", "1.5"), ("2", "2.5"), ("3", "3.5")),
            (),
            (1,),
            False,
            0.9,
            [3],
            [[Decimal("0.25"), Decimal(25)], [Decimal(1)]],
            (Decimal("0.25"), Decimal(1), Decimal("2.5"), Decimal(25)),
        ),
        (
            # naming its kind: (1, 4) fits y = 4x, so 8 or 24 is among the mistakes; none was
            # drawn, and 24 takes the first's place
            ADD,
            Decimal(3),
            pairs(("1", "4"), ("2", "5"), ("4", "7"), ("6", "9")),
            (),
            (1, 3),
            True,
            0.9,
            [3, Decimal(24)],
            [[Decimal(3), Decimal(10), Decimal(18)], []],
            (Decimal(5), Decimal(9), Decimal(10), Decimal(18), Decimal(24)),
        ),
        (
            # 8 was drawn already
            ADD,
            Decimal(3),
            pairs(("1", "4"), ("2", "5"), ("4", "7"), ("6", "9")),
            (),
            (1, 3),
            True,
            0.9,
            [3],
            [[Decimal(3), Decimal(8), Decimal(18)], []],
            (Decimal(3), Decimal(5), Decimal(8), Decimal(9), Decimal(18)),
        ),
        (
            # (2, 8) fits y = x + 6, so x is 6 for y = 12, shown but the only such number
            MULTIPLY,
            Decimal(4),
            pairs(("2", "8"), ("3", "12"), ("5", "20"), ("6", "24")),
            (1,),
            (),
            True,
            0.9,
            [3, Decimal(6)],
            [[Decimal(48), Decimal(4)], [Decimal(2)]],
            (Decimal(2), Decimal(3), Decimal(4), Decimal(6)),
        ),
        (
            # mistakes make only 3 and 5 above 0, so 0 joins them: 0 x 1, 1 - 1 or x copied
            ADD,
            Decimal(1),
            pairs(("0", "1"), ("1", "2"), ("2", "3"), ("3", "4")),
            (),
            (0, 1, 3),
            False,
            0.9,
            [3],
            [[Decimal(5)], [Decimal(3)]],
            (Decimal(0), Decimal(1), Decimal(2), Decimal(3), Decimal(4), Decimal(5)),
        ),
        (
            # 1, 3 and 4 are three, so 0, from 1 - 1, stays out, though four were asked for
            ADD,
            Decimal(1),
            pairs(("1", "2"), ("2", "3"), ("3", "4")),
            (),
            (0,),
            False,
            0.1,
            [4],
            [[Decimal(1), Decimal(3), Decimal(4)]],
            (Decimal(1), Decimal(2), Decimal(3), Decimal(4)),
        ),
        (
            # only 2 and 3 above 0, and 0 is left out itself
            ADD,
            Decimal(1),
            pairs(("0", "1"), ("1", "2"), ("2", "3"), ("3", "4")),
            (0, 1),
            (),
            False,
            0.1,
            [3],
            [[Decimal(2), Decimal(3)]],
            (Decimal(0), Decimal(1), Decimal(2), Decimal(3)),
        ),
        (
            # naming its kind: beside 3 and 4 there is room for 1.5, as (2, 3) fits y = 1.5x, so
            # it replaces neither, and 0 stays out
            ADD,
            Decimal(1),
            pairs(("0", "1"), ("1", "2"), ("2", "3"), ("3", "4")),
            (),
            (0, 1),
            True,
            0.1,
            [3, Decimal("1.5")],
            [[Decimal(3), Decimal(4)]],
            (Decimal(1), Decimal("1.5"), Decimal(2), Decimal(3), Decimal(4)),
        ),
    ],
)
def test_bank_holds_the_numbers_left_out_and_numbers_from_mistakes(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    blank_x: tuple[int, ...],
    blank_y: tuple[int, ...],
    kind_named: bool,
    drawn: float,
    chosen: list[int],
    sampled: list[list[Decimal]],
    expected: tuple[Decimal, ...],
) -> None:
    """
    The bank holds each number left out and those drawn from mistakes above 0, at most 125, not
    a number left out, in ascending order; for a table naming its kind, one at least from a rule
    of the other kind that fits a whole pair, where there is one; and 0 only where a mistake
    makes it and there are fewer than three others.

    - ``random.random``: below 0.2, mistakes are drawn alike; else those the table shows are
      drawn only once the others run out.
    - ``random.choice``: how many numbers from mistakes, then the other kind's to put in.
    - ``random.sample``: which, from the mistakes in ascending order; when they aren't drawn
      alike, first from those not shown, then from those shown.
    """
    random_always_returns(monkeypatch, drawn)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    limits = pattern_limits()
    found = generator._bank(operation, number, table, blank_x, blank_y, limits, kind_named)
    assert found == expected


@pytest.mark.parametrize(
    (
        "operation",
        "number",
        "x_places",
        "rows",
        "lowest",
        "randoms",
        "chosen",
        "ranged",
        "sampled",
        "expected",
    ),
    [
        (
            # evenly spaced, 3 apart from the sixth x from 2
            MULTIPLY,
            Decimal(3),
            0,
            4,
            None,
            [0.9, 0.1],
            [3],
            [5],
            [],
            pairs(("7", "21"), ("10", "30"), ("13", "39"), ("16", "48")),
        ),
        (
            # drawn from 2 to 33
            MULTIPLY,
            Decimal(3),
            0,
            4,
            None,
            [0.9, 0.9],
            [],
            [],
            [[0, 5, 9, 31]],
            pairs(("2", "6"), ("7", "21"), ("11", "33"), ("33", "99")),
        ),
        (
            # x may start at 1
            MULTIPLY,
            Decimal(3),
            0,
            4,
            None,
            [0.1, 0.9],
            [],
            [],
            [[0, 1, 2, 3]],
            pairs(("1", "3"), ("2", "6"), ("3", "9"), ("4", "12")),
        ),
        (
            # five pairs of y = 12x from 2 to 8 are only 1 apart
            MULTIPLY,
            Decimal(12),
            0,
            5,
            None,
            [0.9, 0.1],
            [1],
            [2],
            [],
            pairs(("4", "48"), ("5", "60"), ("6", "72"), ("7", "84"), ("8", "96")),
        ),
        (
            # decimal x from 0.1 to 7.5, whole ones skipped
            ADD,
            Decimal("2.5"),
            1,
            3,
            None,
            [0.9],
            [],
            [],
            [[0, 9, 67]],
            pairs(("0.1", "2.6"), ("1.1", "3.6"), ("7.5", "10")),
        ),
        (
            # decimal x 2 apart: 3 and 4 apart leave no room under 7.5
            ADD,
            Decimal("2.5"),
            1,
            3,
            None,
            [0.1],
            [20],
            [0],
            [],
            pairs(("0.1", "2.6"), ("2.1", "4.6"), ("4.1", "6.6")),
        ),
        (
            # y from 2 in tenths; 2.5 would make x = 4y whole, so it is skipped
            DIVIDE,
            Decimal(4),
            1,
            3,
            None,
            [0.9, 0.9],
            [],
            [],
            [[0, 3, 4]],
            pairs(("8.4", "2.1"), ("9.6", "2.4"), ("10.4", "2.6")),
        ),
        (
            # from a lowest smaller quantity, never 1 by chance
            MULTIPLY,
            Decimal(3),
            0,
            4,
            2,
            [0.9],
            [],
            [],
            [[0, 1, 2, 31]],
            pairs(("2", "6"), ("3", "9"), ("4", "12"), ("33", "99")),
        ),
        (
            # x from 1, where it would be 0
            ADD,
            Decimal("2.5"),
            0,
            3,
            1,
            [0.9],
            [],
            [],
            [[0, 1, 6]],
            pairs(("1", "3.5"), ("2", "4.5"), ("7", "9.5")),
        ),
        (
            # y the smaller quantity, from 1
            SUBTRACT,
            Decimal(3),
            0,
            3,
            1,
            [0.9],
            [],
            [],
            [[0, 4, 96]],
            pairs(("4", "1"), ("8", "5"), ("100", "97")),
        ),
        (
            # y from 2 to 25, evenly spaced, 5 apart from the fourteenth
            DIVIDE,
            Decimal(4),
            0,
            3,
            2,
            [0.1],
            [5],
            [13],
            [],
            pairs(("60", "15"), ("80", "20"), ("100", "25")),
        ),
    ],
)
def test_pairs_are_evenly_spaced_or_drawn_from_the_x_values_the_limits_allow(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    x_places: int,
    rows: int,
    lowest: int | None,
    randoms: list[float],
    chosen: list[int],
    ranged: list[int],
    sampled: list[list[int]],
    expected: NumberPairs,
) -> None:
    """
    A table's x-values, with y at most 10 for y = x + 2.5 and 100 for y = ax, are a whole step
    apart from a start drawn among those leaving room, or a sample of every x-value allowed: every
    one whose smaller quantity, y under y = x - a and y = x / a, is at least ``lowest``.

    - ``random.random``: under y = ax and y = x / a without ``lowest``, first below 1/6 for the
      smaller quantity from 1; then below 0.5 for evenly spaced.
    - ``random.choice``, ``random.randrange``: the gap, in units of x's last place, and the
      start's index.
    - ``random.sample``: the indexes of the x-values drawn.
    """
    random_returns(monkeypatch, randoms)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    largest = 10 if operation is ADD else 100
    limits = pattern_limits(largest)
    found = generator._pairs(operation, number, x_places, rows, limits, lowest=lowest)
    assert found == expected


@pytest.mark.parametrize(
    ("randoms", "chosen", "drawn", "expected", "bounds"),
    [
        (
            [0.1, 0.9],
            ["none", "right"],
            [2],
            generator._ChoicePlan(True, False, False, False, "none", "right", 2),
            [(0, 3)],
        ),
        (
            [0.9, 0.1, 0.1, 0.1],
            ["copy"],
            [3],
            generator._ChoicePlan(False, True, True, True, "copy", "none", 3),
            [(0, 3)],
        ),
        (
            [0.9, 0.1, 0.5, 0.9],
            ["right"],
            [0],
            generator._ChoicePlan(False, True, False, False, "right", "none", 0),
            [(0, 2)],
        ),
        (
            [0.9, 0.9, 0.9],
            ["none", "copy"],
            [1],
            generator._ChoicePlan(False, False, False, False, "none", "copy", 1),
            [(0, 3)],
        ),
    ],
)
def test_choice_plan_draws_does_not_none_of_these_sharing_slips_mirror_and_rank(
    monkeypatch: pytest.MonkeyPatch,
    randoms: list[float],
    chosen: list[str],
    drawn: list[int],
    expected: generator._ChoicePlan,
    bounds: list[tuple[int, int]],
) -> None:
    """
    A plan asks which does NOT follow, or ends in "None of these", answering or not; shares the
    first pair or not; draws slips, and a mirror image only with neither shared first pair nor
    slips; and its rank from 0 to the wrong tables beside the right one, 2 when "None of these"
    takes a wrong table's place.

    - ``random.random``: does NOT; "None of these" (only without does NOT); it answering (only
      with it); a shared first pair.
    - ``random.choice``: slips, then a mirror image if drawn; ``random.randint``: the rank.
    """
    random_returns(monkeypatch, randoms)
    choice_returns(monkeypatch, chosen)
    found_bounds = randint_returns(monkeypatch, drawn)
    assert (generator._choice_plan(), found_bounds) == (expected, bounds)


@pytest.mark.parametrize(
    ("count", "question_types", "shown", "distinct_answers", "message"),
    [
        (3, [], [PatternShown.TABLE], False, "At least one question type is needed."),
        (
            3,
            [QuestionType.TABLE, QuestionType.GRAPH],
            [PatternShown.TABLE],
            True,
            "Different answers are for tables to complete, not graphs.",
        ),
        # one question, a table's: a type given none still refuses
        (
            1,
            [QuestionType.TABLE, QuestionType.RULE_NUMBER],
            [PatternShown.TABLE],
            False,
            "Finding the rule's number needs a story: tick Table from a story or Graph of a story.",
        ),
    ],
)
def test_generate_numerical_patterns_questions_errors(
    count: int,
    question_types: list[QuestionType],
    shown: list[PatternShown],
    distinct_answers: bool,
    message: str,
) -> None:
    """
    A sheet needs a type, different answers only for types with one, and settings that every
    type's generator takes.
    """
    with pytest.raises(ValueError) as error:
        generate_numerical_patterns_questions(
            count, question_types, shown=shown, distinct_answers=distinct_answers
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "rule_places",
        "given",
        "blanks",
        "forms",
        "fraction_bars",
        "kind_named",
        "multiple_choice",
        "distinct_answers",
        "decimal_x",
        "largest_number",
        "places",
        "message",
    ),
    [
        (
            3,
            [],
            [0],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "At least one operation is needed.",
        ),
        (
            3,
            [ADD],
            [],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "At least one kind of rule number is needed.",
        ),
        (
            3,
            [ADD],
            [0],
            [],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "At least one way to give the rule is needed.",
        ),
        (
            3,
            [ADD],
            [0],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            True,
            True,
            False,
            100,
            2,
            "Different answers are for tables to complete, not to choose.",
        ),
        (
            3,
            [ADD],
            [0],
            [EQUATION],
            [],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "At least one kind of blank leaving out one number is needed.",
        ),
        (
            3,
            [ADD],
            [0],
            [EQUATION],
            [Blanks.EVERY_Y],
            [DOWN],
            [False],
            False,
            False,
            True,
            False,
            100,
            2,
            "At least one kind of blank leaving out one number is needed.",
        ),
        (
            3,
            [ADD],
            [0],
            [EQUATION],
            [],
            [],
            [False],
            False,
            True,
            False,
            False,
            100,
            2,
            "At least one way to set out a table is needed.",
        ),
        (
            3,
            [ADD],
            [3],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "A rule's number has 0 to 2 decimal places.",
        ),
        (
            3,
            [ADD],
            [2],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            1,
            "A rule's number has 0 to 1 decimal places.",
        ),
        (
            3,
            [MULTIPLY],
            [0],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            11,
            2,
            "No rule fits these limits: raise the largest number, or allow more kinds of rule.",
        ),
        (
            3,
            [MULTIPLY],
            [1],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            True,
            False,
            False,
            5,
            2,
            "No rule fits these limits: raise the largest number, or allow more kinds of rule.",
        ),
        (
            3,
            [MULTIPLY],
            [2],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            True,
            100,
            2,
            "No rule fits these limits: raise the largest number, or allow more kinds of rule"
            " or whole x-values.",
        ),
        (
            3,
            [ADD],
            [2],
            [EQUATION, GRAPH],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            False,
            False,
            100,
            2,
            "No rule's points land on whole or half units within these limits, to give it as a"
            " graph: give it another way, tick Whole numbers or Tenths, or raise the largest"
            " number.",
        ),
        # y = x + 1 from 0 to 4 leaves out y-values 1 to 5 only
        (
            6,
            [ADD],
            [0],
            [EQUATION],
            [Blanks.Y],
            [DOWN],
            [False],
            False,
            False,
            True,
            False,
            5,
            2,
            "Cannot make 6 questions with different answers within these limits.",
        ),
        (
            *(3, [DIVIDE], [0], [EQUATION], [Blanks.Y], [DOWN], [], False, False, False, False),
            *(100, 2),
            "At least one way to write division is needed.",
        ),
        (
            *(3, [ADD], [0], [EQUATION], [Blanks.Y], [DOWN], [False], True, True, False, False),
            *(100, 2),
            "A table naming its kind is to complete, shown alone or in a story.",
        ),
        (
            *(3, [ADD], [0], [EQUATION, GRAPH], [Blanks.Y], [DOWN], [False], True, False, False),
            *(False, 100, 2),
            "A table naming its kind is to complete, shown alone or in a story.",
        ),
        (
            *(3, [ADD], [0], [EQUATION], [Blanks.EVERY_Y], [DOWN], [False], True, False, False),
            *(False, 100, 2),
            "Tables naming a kind need missing numbers other than every y-value.",
        ),
        (
            *(3, [ADD], [0], [STORY], [Blanks.Y], [LISTS], [False], True, False, False, False),
            *(100, 2),
            "A story's table naming its kind is set out down or across.",
        ),
    ],
)
def test_generate_pattern_table_questions_errors(
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    operations: list[Operation],
    rule_places: list[int],
    given: list[RuleGiven],
    blanks: list[Blanks],
    forms: list[TableForm],
    fraction_bars: list[bool],
    kind_named: bool,
    multiple_choice: bool,
    distinct_answers: bool,
    decimal_x: bool,
    largest_number: int,
    places: int,
    message: str,
) -> None:
    """
    Each request the table generator refuses raises ``ValueError`` with the whole message,
    naming the fix.

    - ``generator.DISTINCT_TRIES``: 5, so drawing for a new number left out gives up quickly.
    """
    monkeypatch.setattr(generator, "DISTINCT_TRIES", 5)
    with pytest.raises(ValueError) as error:
        generate_pattern_table_questions(
            count,
            operations=operations,
            rule_places=rule_places,
            given=given,
            blanks=blanks,
            forms=forms,
            fraction_bars=fraction_bars,
            kind_named=kind_named,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
            decimal_x=decimal_x,
            largest_number=largest_number,
            places=places,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operations", "rule_places", "given", "fraction_bars", "largest_number", "message"),
    [
        ([], [0], [EQUATION], [False], 100, "At least one operation is needed."),
        ([ADD], [], [EQUATION], [False], 100, "At least one kind of rule number is needed."),
        ([ADD], [0], [], [False], 100, "At least one way to give the rule is needed."),
        (
            [ADD],
            [0],
            [GRAPH, STORY_GRAPH],
            [False],
            100,
            "A graph to choose or points to plot can't give the rule as a graph: give it as an"
            " equation or a story too.",
        ),
        ([ADD], [3], [EQUATION], [False], 100, "A rule's number has 0 to 2 decimal places."),
        (
            [ADD],
            [2],
            [EQUATION],
            [False],
            100,
            "No rule's points land on whole or half units within these limits: tick Whole"
            " numbers or Tenths, or raise the largest number.",
        ),
        (
            [MULTIPLY],
            [0],
            [EQUATION],
            [False],
            11,
            "No rule's points land on whole or half units within these limits: tick Whole"
            " numbers or Tenths, or raise the largest number.",
        ),
        ([DIVIDE], [0], [EQUATION], [], 100, "At least one way to write division is needed."),
    ],
)
def test_generate_pattern_graph_questions_errors(
    operations: list[Operation],
    rule_places: list[int],
    given: list[RuleGiven],
    fraction_bars: list[bool],
    largest_number: int,
    message: str,
) -> None:
    """
    Each request the graph generator refuses raises ``ValueError`` with the whole message,
    naming the fix: hundredths under y = x + a never land on half units.
    """
    with pytest.raises(ValueError) as error:
        generate_pattern_graph_questions(
            3,
            operations=operations,
            rule_places=rule_places,
            given=given,
            fraction_bars=fraction_bars,
            largest_number=largest_number,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("question_type", "message"),
    [
        (QuestionType.TABLE, "No tables to choose fit these limits: raise the largest number."),
        (QuestionType.GRAPH, "No graphs to choose fit these limits: raise the largest number."),
    ],
)
def test_choice_numbers_and_graph_choices_errors(
    monkeypatch: pytest.MonkeyPatch, question_type: QuestionType, message: str
) -> None:
    """
    Tables or graphs to choose give up when no plan finds wrong tables for any number drawn.

    - ``generator._wrong_tables``: finds none.
    - ``generator.PLAN_TRIES``, ``generator.NUMBER_TRIES``: 2, so the tries end quickly.
    - ``random.random``: 0.99, so no question asks which table does NOT follow.
    """
    monkeypatch.setattr(generator, "_wrong_tables", lambda *args, **kwargs: None)
    monkeypatch.setattr(generator, "PLAN_TRIES", 2)
    monkeypatch.setattr(generator, "NUMBER_TRIES", 2)
    random_always_returns(monkeypatch, 0.99)
    with pytest.raises(ValueError) as error:
        generate_numerical_patterns_questions(
            1, [question_type], given=[EQUATION], multiple_choice=True
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operation", "smaller_decimals", "larger_decimals", "message"),
    [
        (ADD, True, False, "No add context has these decimals."),
        (MULTIPLY, False, True, "No multiply context has these decimals."),
    ],
)
def test_next_context_errors(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    smaller_decimals: bool,
    larger_decimals: bool,
    message: str,
) -> None:
    """
    No context fits when every context of the operation counts things.

    - ``generator.CONTEXTS``: socks, a count, for each operation.
    """
    monkeypatch.setattr(generator, "CONTEXTS", {ADD: (SOCKS,), MULTIPLY: (SOCKS,)})
    with pytest.raises(ValueError) as error:
        generator._next_context(
            {}, operation, smaller_decimals=smaller_decimals, larger_decimals=larger_decimals
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("question_type", "given", "message"),
    [
        (QuestionType.TABLE, [GRAPH], "Graph points with no grid."),
        (QuestionType.GRAPH, [EQUATION], "Graphs with no grid."),
    ],
)
def test_graph_question_and_given_graph_errors(
    monkeypatch: pytest.MonkeyPatch,
    question_type: QuestionType,
    given: list[RuleGiven],
    message: str,
) -> None:
    """
    A graph whose points no grid fits fails an assertion, as the points drawn always fit one.

    - ``generator._fitted_grid``: fits no grid.
    """
    monkeypatch.setattr(generator, "_fitted_grid", lambda graphs: None)
    with pytest.raises(AssertionError) as error:
        generate_numerical_patterns_questions(1, [question_type], given=given)
    assert str(error.value) == message
