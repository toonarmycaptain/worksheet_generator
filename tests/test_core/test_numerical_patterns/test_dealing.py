"""
Test dealing a sheet's ticked options among its questions: each shared as evenly as the questions
let it be, and at random which miss out or go round again.
"""

from collections import Counter
from collections.abc import Callable, Sequence

import pytest

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    TABLES_SHOWN,
    Blanks,
    PatternGraphQuestionData,
    PatternNumberQuestionData,
    PatternQuestion,
    PatternShown,
    PatternTableQuestionData,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.dealing import (
    Allowed,
    Dealt,
    deal_evenly,
    deal_questions,
    with_most,
)
from core.numerical_patterns.sheet import generate_numerical_patterns_questions
from tests.helpers import reverse_shuffle

ADD, SUBTRACT, MULTIPLY, DIVIDE = (
    Operation.ADD,
    Operation.SUBTRACT,
    Operation.MULTIPLY,
    Operation.DIVIDE,
)
DOWN, ACROSS, LISTS = TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS
TABLE, STORY_TABLE = PatternShown.TABLE, PatternShown.STORY_TABLE
GRAPH, STORY_GRAPH = PatternShown.GRAPH, PatternShown.STORY_GRAPH
KIND, RULE_NUMBER = QuestionType.KIND, QuestionType.RULE_NUMBER


def _shown(question: PatternQuestion) -> PatternShown:
    """Return how ``question``, on a pattern's kind or a rule's number, shows its pattern."""
    data = question.data
    if isinstance(data, PatternNumberQuestionData):
        return STORY_TABLE if data.grid is None else STORY_GRAPH
    if isinstance(data, PatternTableQuestionData):
        return STORY_TABLE if data.given is RuleGiven.STORY else TABLE
    assert not isinstance(data, PatternGraphQuestionData)
    return data.shown


def _forms(questions: Sequence[PatternQuestion]) -> list[TableForm]:
    """Return how each of ``questions`` that shows its pattern as a table sets it out."""
    found = []
    for each in questions:
        if _shown(each) in TABLES_SHOWN:
            assert not isinstance(each.data, PatternGraphQuestionData)
            table = isinstance(each.data, PatternTableQuestionData)
            found.append(each.data.form if table else each.data.table_form)
    return found


@pytest.mark.parametrize(
    ("allowed", "expected"),
    [
        # the last question is dealt first, the last option
        ([[DOWN, ACROSS, LISTS]] * 6, [DOWN, ACROSS, LISTS, DOWN, ACROSS, LISTS]),
        # too few for all, and one left over
        ([[DOWN, ACROSS, LISTS]] * 2, [ACROSS, LISTS]),
        ([[DOWN, ACROSS]] * 3, [ACROSS, DOWN, ACROSS]),
        # an option given twice is no likelier
        ([[DOWN, ACROSS, DOWN]], [ACROSS]),
        # the last, dealt a diagram, gives it up for the only question that can take no other
        ([[LISTS], [DOWN, LISTS]], [LISTS, DOWN]),
        # and through another question: LISTS from the second, ACROSS from the third
        ([[LISTS], [ACROSS, LISTS], [DOWN, ACROSS]], [LISTS, ACROSS, DOWN]),
        ([[LISTS]] * 2, [LISTS, LISTS]),
        ([], []),
    ],
)
def test_options_are_dealt_the_least_dealt_first(
    monkeypatch: pytest.MonkeyPatch,
    allowed: list[list[TableForm]],
    expected: list[TableForm],
) -> None:
    """
    Each question takes the option dealt least of those it can have, or that others can give up
    for one of their own.

    - ``random.shuffle`` reverses the questions, and each one's options.
    """
    reverse_shuffle(monkeypatch)
    assert deal_evenly(allowed) == expected


@pytest.mark.parametrize(
    ("allowed", "expected"),
    [
        # a story's tables, three of six, are never diagrams
        ([[DOWN, ACROSS]] * 3 + [[DOWN, ACROSS, LISTS]] * 3, [2, 2, 2]),
        # one table can be a diagram, in any place
        ([[DOWN, ACROSS], [DOWN, ACROSS, LISTS], [DOWN, ACROSS]], [1, 1, 1]),
        ([[DOWN, ACROSS]] * 4 + [[DOWN, ACROSS, LISTS]], [2, 2, 1]),
        ([[DOWN]] * 5 + [[DOWN, ACROSS, LISTS]] * 2, [5, 1, 1]),
        ([[DOWN, ACROSS, LISTS]] * 4, [2, 1, 1]),
    ],
)
def test_no_deal_shares_options_more_evenly(
    allowed: list[list[TableForm]], expected: list[int]
) -> None:
    """
    However the questions and options are shuffled, each question has an option it allows, and
    the options are shared as evenly as the questions let them be: how often each is dealt, most
    first, is the same in each of 50 deals.
    """
    deals = [deal_evenly(allowed) for _ in range(50)]
    shares = {tuple(sorted(Counter(each).values(), reverse=True)) for each in deals}
    kept = all(form in forms for each in deals for form, forms in zip(each, allowed, strict=True))
    assert (shares, kept) == ({tuple(expected)}, True)


@pytest.mark.parametrize(
    ("count", "options", "most", "expected"),
    [
        (3, [TABLE, GRAPH], None, [[TABLE, GRAPH]] * 3),
        (3, [TABLE, GRAPH], 3, [[TABLE, GRAPH]] * 3),
        (3, [TABLE, GRAPH], 1, [[TABLE], [TABLE], [TABLE, GRAPH]]),
        (2, [TABLE, GRAPH], 0, [[TABLE], [TABLE]]),
        # no others to deal
        (2, [GRAPH], 1, [[GRAPH], [GRAPH]]),
        (0, [TABLE, GRAPH], 1, []),
    ],
)
def test_only_so_many_questions_can_be_dealt_limited_options(
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    options: list[PatternShown],
    most: int | None,
    expected: list[list[PatternShown]],
) -> None:
    """
    As many questions as ``most`` can be dealt a graph, or all of them with ``None``.

    - ``random.shuffle`` reverses, so these are the last ones.
    """
    reverse_shuffle(monkeypatch)
    assert with_most(count, options, [GRAPH], most) == expected


def test_each_type_is_dealt_only_what_it_allows(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Two questions of a type that shows tables or graphs, whose graphs only multiply, and two of
    one that shows a story's table only, never a mapping diagram: each type shares its own ways
    of showing, the operations even out over both types, and a graph has no form.

    - ``random.shuffle`` reverses the questions, and each one's options.
    """
    reverse_shuffle(monkeypatch)
    either = Allowed([TABLE, GRAPH], [ADD, MULTIPLY], [MULTIPLY], {TABLE: [DOWN, LISTS]})
    story = Allowed([STORY_TABLE], [ADD, MULTIPLY], [], {STORY_TABLE: [DOWN]})
    assert deal_questions([(2, either), (2, story)]) == [
        [Dealt(TABLE, ADD, LISTS), Dealt(GRAPH, MULTIPLY, DOWN)],
        [Dealt(STORY_TABLE, ADD, DOWN), Dealt(STORY_TABLE, MULTIPLY, DOWN)],
    ]


@pytest.mark.parametrize("tiles", [False, True])
@pytest.mark.parametrize("operations", [[MULTIPLY, ADD, SUBTRACT, DIVIDE], [DIVIDE, ADD]])
@pytest.mark.parametrize("count", [4, 6, 12])
def test_a_sheet_of_both_types_shares_the_rules_evenly(
    count: int, operations: list[Operation], tiles: bool
) -> None:
    """
    On a sheet of questions on a pattern's kind and on a rule's number, every ticked operation
    is there, none dealt over one more than another, in each of 20 sheets, tiles or not.
    """
    gaps = set()
    for _ in range(20):
        questions = generate_numerical_patterns_questions(
            count, [KIND, RULE_NUMBER], operations=operations, distinct_answers=tiles
        )
        rules = Counter(each.data.operation for each in questions)
        shares = [rules[operation] for operation in operations]
        gaps.add((min(shares) > 0, max(shares) - min(shares) <= 1))
    assert gaps == {(True, True)}


@pytest.mark.parametrize(
    ("count", "tiles", "expected"),
    [
        # three questions of each type: a kind's miss one way of four, at random
        (6, False, {(1, 1, 1, 0, 2, 1)}),
        (8, False, {(1, 1, 1, 1, 2, 2)}),
        (12, False, {(2, 2, 1, 1, 3, 3)}),
        # a kind's tiles are tables to complete
        (8, True, {(2, 2, 0, 0, 2, 2)}),
    ],
)
def test_each_type_on_a_sheet_of_both_shares_its_own_ways_of_showing(
    count: int, tiles: bool, expected: set[tuple[int, ...]]
) -> None:
    """
    Questions on a pattern's kind share all four ways of showing it, and those on a rule's
    number the two with a story, so the second type never takes the stories from the first: how
    many questions each way has, most first, a kind's four then a rule's number's two, in each
    of 20 sheets.
    """
    shares = set()
    for _ in range(20):
        questions = generate_numerical_patterns_questions(
            count, [KIND, RULE_NUMBER], distinct_answers=tiles
        )
        numbers = [each for each in questions if isinstance(each.data, PatternNumberQuestionData)]
        kinds = Counter(_shown(each) for each in questions if each not in numbers)
        stories = Counter(_shown(each) for each in numbers)
        shares.add(
            (
                *sorted((kinds[way] for way in PatternShown), reverse=True),
                *sorted((stories[way] for way in (STORY_TABLE, STORY_GRAPH)), reverse=True),
            )
        )
    assert shares == expected


@pytest.mark.parametrize(
    ("count", "shown", "expected"),
    [
        # four tables, two of each type
        (4, [TABLE, STORY_TABLE], [2, 1, 1]),
        (8, list(PatternShown), [2, 1, 1]),
        (16, list(PatternShown), [3, 3, 2]),
        # the kind questions' tables are all a story's, so only the others can be diagrams
        (6, [STORY_TABLE], [2, 2, 2]),
    ],
)
def test_a_sheet_of_both_types_shares_the_ways_to_set_out_a_table_evenly(
    count: int, shown: list[PatternShown], expected: list[int]
) -> None:
    """
    A sheet of both types with as many tables as ways to set one out has each way, shared over
    all its tables, in each of 20 sheets.
    """
    shares = set()
    for _ in range(20):
        questions = generate_numerical_patterns_questions(count, [KIND, RULE_NUMBER], shown=shown)
        shares.add(tuple(sorted(Counter(_forms(questions)).values(), reverse=True)))
    assert shares == {tuple(expected)}


def _operation(question: PatternQuestion) -> Operation:
    """Return the operation of ``question``'s rule."""
    return question.data.operation


def _form(question: PatternQuestion) -> TableForm | None:
    """Return how ``question`` sets out the table it shows its pattern as, ``None`` for a graph."""
    return next(iter(_forms([question])), None)


def _given(question: PatternQuestion) -> RuleGiven:
    """Return how ``question``, a table to complete or a graph to choose, gives its rule."""
    assert isinstance(question.data, PatternTableQuestionData | PatternGraphQuestionData)
    return question.data.given


def _table_form(question: PatternQuestion) -> TableForm:
    """Return how ``question``, a table to complete, is set out."""
    assert isinstance(question.data, PatternTableQuestionData)
    return question.data.form


def _columns_blank(question: PatternQuestion) -> tuple[bool, bool]:
    """Return whether ``question``, a table to complete, leaves out an x and a y."""
    assert isinstance(question.data, PatternTableQuestionData)
    return bool(question.data.blank_x), bool(question.data.blank_y)


@pytest.mark.parametrize(
    ("question_type", "found", "expected"),
    [
        (KIND, _operation, {ADD, SUBTRACT, MULTIPLY, DIVIDE}),
        (KIND, _shown, set(PatternShown)),
        (KIND, _form, {None, *TableForm}),
        (RULE_NUMBER, _operation, {ADD, SUBTRACT, MULTIPLY, DIVIDE}),
        (RULE_NUMBER, _shown, {STORY_TABLE, STORY_GRAPH}),
        (RULE_NUMBER, _form, {None, *TableForm}),
        (QuestionType.TABLE, _given, set(RuleGiven)),
        (QuestionType.TABLE, _table_form, set(TableForm)),
        (QuestionType.TABLE, _columns_blank, {(True, False), (False, True)}),
        (QuestionType.GRAPH, _given, {RuleGiven.EQUATION, RuleGiven.STORY}),
    ],
)
def test_any_ticked_option_can_be_on_a_sheet_of_one_question(
    question_type: QuestionType,
    found: Callable[[PatternQuestion], object],
    expected: set[object],
) -> None:
    """With one question, too few for every option, each one ticked is on some of 300 sheets."""
    sheets = [
        generate_numerical_patterns_questions(1, [question_type], blanks=[Blanks.Y, Blanks.X])
        for _ in range(300)
    ]
    assert {found(each) for (each,) in sheets} == expected
