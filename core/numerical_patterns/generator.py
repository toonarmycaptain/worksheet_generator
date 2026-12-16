"""
Generate numerical patterns questions: tables of number pairs made by a rule, y = ax or
y = x + a, to complete or to choose, and graphs of its points, to plot or to choose.
"""

import random
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal
from functools import lru_cache
from itertools import combinations, pairwise
from math import ceil

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    Blanks,
    NumberPairs,
    PatternGraphQuestion,
    PatternGraphQuestionData,
    PatternQuestion,
    PatternTableQuestion,
    PatternTableQuestionData,
    QuadrantGrid,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.representation import missing_numbers
from core.question import NONE_OF_THESE, FreeResponse, MultipleChoice, Question, multiple_choice
from core.table_contexts import CONTEXTS, TableContext

DEFAULT_LARGEST_NUMBER = 100
DEFAULT_LARGEST_ADDEND = 25
DEFAULT_LARGEST_FACTOR = 12
# Grade 5 writes decimals to hundredths, and divides by whole numbers only
DEFAULT_PLACES = 2
DEFAULT_DECIMAL_DIVISORS = False

OPERATIONS = (Operation.ADD, Operation.MULTIPLY)
RULE_PLACES = (0, 1, 2)  # the decimal places of a rule's number: whole, tenths, hundredths
ROWS = (3, 4, 4, 4, 5)  # a table's pairs, drawn from these: four most often
MOST_ROWS = max(ROWS)
# A hundredths rule number's last digit unless any is asked for: 0.25, 2.05, as exams use;
# 4.01 and 0.66 only on request
ROUND_HUNDREDTH = 5
LOWEST_WHOLE_RULE = {Operation.ADD: 1, Operation.MULTIPLY: 2}  # y = 1x is no pattern
LOWEST_X = {Operation.ADD: 0, Operation.MULTIPLY: 2}  # 0 and 1 under y = ax show little
ONE_SHARE = 1 / 6  # of y = ax tables, those whose x may be 1, its y showing a
EVEN_SHARE = 0.5  # of tables, those whose x-values are evenly spaced
# of tables to choose, as an evenly spaced right table stands out beside wrong ones that go
# wrong after the first pair
CHOICE_EVEN_SHARE = 0.35
EVEN_GAPS = range(1, 6)  # the whole steps between evenly spaced x-values
FEWEST_BLANK_PAIRS = 2  # in a table to complete; at least one pair stays whole
WRONG_IN_BANK = (3, 4)  # a bank's numbers from mistakes, with even chance
WRONG_OVERSHOOT = Decimal("1.25")  # a bank's wrong numbers reach this times the largest number
DISTINCT_TRIES = 1000  # questions drawn for one place before distinct answers give up

WRONG_CHOICES = 3  # beside the right table, in a table to choose
NOT_SHARE = 1 / 6  # of tables to choose, those asking which table does NOT follow the rule
NOT_ROWS = 3  # pairs in each of those tables, so four tables' different x-values fit under y = ax
NONE_SHARE = 1 / 6  # of the others, those whose last choice is "None of these"
NONE_RIGHT_SHARE = 0.25  # of those, the ones it answers, as often as each other letter
SHARED_FIRST_SHARE = 0.5  # of tables to choose, those whose four tables agree in the first pair
# A table to choose's slips, with even chance: none; the right table with slips; or a wrong
# table and a copy of it with slips. So the two most alike tables hold the right one only as
# often as chance would.
SLIPS = ("none", "none", "right", "copy")
SLIPPED_ROWS = (1, 2)  # how many pairs a table with slips miscomputes, with even chance
# A table to choose's mirror images, with even chance, when it has no slips and its tables don't
# share a first pair: none; the right table with x and y swapped; or a wrong table and a copy of
# it with x and y swapped, two mistakes at once, as exams pair them. So two tables holding the
# same pairs, swapped, hold the right one only as often as chance would.
MIRRORS = ("none", "right", "copy")
# How often each kind of wrong table is drawn, against the others: the first four are the
# mistakes students choose most on exams. A kind's weight is shared among its tables.
KIND_WEIGHTS = {
    "inverse": 2,
    "other operation": 2,
    "swapped": 2,
    "count on": 2,
    "row count": 1,
    "slip": 1,
    "decimal place": 1,
    "nearby number": 1,
}
NUMBER_TRIES = 20  # numbers drawn for a table to choose's plan before drawing a new plan
PLAN_TRIES = 50  # plans drawn for a table to choose before giving up

# A graph's gridline steps, smallest tried first, and how many gridlines each axis has
GRID_STEPS = (1, 2, 3, 5, 6, 10, 15, 20, 25, 30, 50, 100, 200, 250, 500, 1000)
FEWEST_GRID_LINES = 9
MOST_GRID_LINES = 12
GRAPH_POINTS = (2, 3)  # points on a graph to choose, with even chance, as many as fit
PLOT_POINTS = 3  # points a student plots, and the answer key shows
GIVEN_GRAPH_POINTS = (2, 3, 4, 5)  # points on a graph giving a table's rule, as exams show
# A graphed rule's number is a multiple of this, so its points land on whole or half units at
# whole x-values a step or two apart, as exams' graphed rules do (y = x + 4.5, y = 1.5x), and
# its wrong graphs fit the same grid
GRAPH_RULE_UNITS = {Operation.ADD: Decimal("0.5"), Operation.MULTIPLY: Decimal("0.25")}
GRAPH_NUMBERS_CACHED = 64  # searches for graphed rules kept, the latest first

_INVERSES = {Operation.ADD: Operation.SUBTRACT, Operation.MULTIPLY: Operation.DIVIDE}
_OTHERS = {Operation.ADD: Operation.MULTIPLY, Operation.MULTIPLY: Operation.ADD}
# the columns, 0 for x and 1 for y, a kind of blank leaves a number out of
_BLANK_COLUMNS = {Blanks.X: (0,), Blanks.Y: (1,), Blanks.X_AND_Y: (0, 1), Blanks.EVERY_Y: ()}


@dataclass(frozen=True)
class _Limits:
    """The limits every question keeps to, as ``generate_pattern_table_questions`` takes
    them."""

    largest_number: int
    largest_addend: int
    largest_factor: int
    places: int
    decimal_divisors: bool
    any_hundredths: bool


@dataclass(frozen=True)
class _ChoicePlan:
    """
    The choices made once for a table to choose, and kept while new numbers are drawn for it,
    so that drawing again when the numbers leave no room doesn't favour any choice: only after
    ``NUMBER_TRIES`` draws, as some plans fit few numbers.

    With ``does_not`` the question asks which table does NOT follow the rule, as
    ``_not_choices`` describes, and ``rank`` of the three tables that follow it add up to less
    than the one that doesn't. Else, as ``_wrong_tables`` describes, the last choice is "None of
    these" with ``none_last``, the answer with ``none_right``; the four tables agree in their
    first pair with ``shared_first``; ``slips`` is one of ``SLIPS`` and ``mirror`` one of
    ``MIRRORS``; and ``rank`` of the wrong tables shown beside the right one add up to less than
    it.
    """

    does_not: bool
    none_last: bool
    none_right: bool
    shared_first: bool
    slips: str
    mirror: str
    rank: int


def generate_numerical_patterns_questions(
    count: int,
    question_types: Sequence[QuestionType] = (QuestionType.TABLE, QuestionType.GRAPH),
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    given: Sequence[RuleGiven] = tuple(RuleGiven),
    blanks: Sequence[Blanks] = tuple(Blanks),
    forms: Sequence[TableForm] = tuple(TableForm),
    multiple_choice: bool = False,
    number_bank: bool = True,
    decimal_x: bool = False,
    any_hundredths: bool = False,
    distinct_answers: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
    decimal_divisors: bool = DEFAULT_DECIMAL_DIVISORS,
) -> list[PatternQuestion]:
    """
    Generate a sheet's ``count`` questions, shared as evenly as can be among
    ``question_types``, in shuffled order: tables as ``generate_pattern_table_questions`` makes
    them, and graphs as ``generate_pattern_graph_questions`` does, each given the settings it
    takes. Each ticked type's generator runs even when it gets no question, so its refusals
    don't depend on how the questions were shared; with ``count`` 0, nothing is drawn but every
    refusal is checked.

    Raises ``ValueError`` if ``question_types`` is empty or holds ``QuestionType.KIND``, which
    this sheet doesn't make yet; if ``distinct_answers`` is asked with ``QuestionType.GRAPH``,
    which has no single number to answer; or as either generator does.
    """
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if QuestionType.KIND in question_types:
        raise ValueError("Questions on a pattern's kind aren't made yet.")
    if distinct_answers and QuestionType.GRAPH in question_types:
        raise ValueError("Different answers are for tables to complete, not graphs.")
    types = _spread(list(dict.fromkeys(question_types)), count)
    tables: Iterator[PatternQuestion] = iter(())
    graphs: Iterator[PatternQuestion] = iter(())
    if QuestionType.TABLE in types or QuestionType.TABLE in question_types:
        tables = iter(
            generate_pattern_table_questions(
                types.count(QuestionType.TABLE),
                operations=operations,
                rule_places=rule_places,
                given=given,
                blanks=blanks,
                forms=forms,
                multiple_choice=multiple_choice,
                number_bank=number_bank,
                decimal_x=decimal_x,
                any_hundredths=any_hundredths,
                distinct_answers=distinct_answers,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
                decimal_divisors=decimal_divisors,
            )
        )
    if QuestionType.GRAPH in question_types:
        graphs = iter(
            generate_pattern_graph_questions(
                types.count(QuestionType.GRAPH),
                operations=operations,
                rule_places=rule_places,
                given=given,
                multiple_choice=multiple_choice,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
            )
        )
    return [next(tables if kind is QuestionType.TABLE else graphs) for kind in types]


def count_possible_answers(
    most: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    given: Sequence[RuleGiven] = tuple(RuleGiven),
    blanks: Sequence[Blanks] = tuple(Blanks),
    decimal_x: bool = False,
    any_hundredths: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
    decimal_divisors: bool = DEFAULT_DECIMAL_DIVISORS,
) -> int:
    """
    Return how many tables to complete ``generate_pattern_table_questions`` can make with
    ``distinct_answers`` and these settings, counting no further than ``most``: each table
    leaves out one number, no two tables the same one. The numbers are each x and y a table of
    a kind ``_rule_kinds`` keeps can hold, in a column ``blanks`` allows. A question giving its
    rule as a graph draws only rules ``_graph_numbers`` keeps, so their numbers must also
    suffice for as many questions as ``given``'s graph ways take, shared as ``_spread`` shares
    them. Counting stops at ``most``, as the numbers can run to millions under large limits.

    Raises ``ValueError`` as ``generate_pattern_table_questions`` does for these settings.
    """
    # its refusals, without drawing a question
    generate_pattern_table_questions(
        0,
        operations=operations,
        rule_places=rule_places,
        given=given,
        blanks=blanks,
        decimal_x=decimal_x,
        any_hundredths=any_hundredths,
        distinct_answers=True,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_factor=largest_factor,
        places=places,
        decimal_divisors=decimal_divisors,
    )
    limits = _Limits(
        largest_number, largest_addend, largest_factor, places, decimal_divisors, any_hundredths
    )
    kinds = _rule_kinds(operations, rule_places, decimal_x, limits)
    every = _missing_count(kinds, None, blanks, decimal_x, limits, most)
    graphed = most
    if GRAPH_GIVENS.intersection(given):
        graph_numbers = {
            kind: _graph_numbers(*kind, min(GIVEN_GRAPH_POINTS), limits) for kind in kinds
        }
        graphed = _missing_count(kinds, graph_numbers, blanks, decimal_x, limits, most)
    return max(
        count
        for count in range(every + 1)
        if sum(given[index % len(given)] in GRAPH_GIVENS for index in range(count)) <= graphed
    )


def _missing_count(
    kinds: Sequence[tuple[Operation, int]],
    numbers: Mapping[tuple[Operation, int], Sequence[Decimal]] | None,
    blanks: Sequence[Blanks],
    decimal_x: bool,
    limits: _Limits,
    most: int,
) -> int:
    """
    Return how many different numbers, up to ``most``, a table with one number left out can
    leave out: each x and y of a rule of ``kinds``, its number from ``numbers`` for its kind,
    or with ``None`` any ``_rule_count`` counts, x as ``_pairs`` may draw it, in the columns
    ``blanks`` allows; y only, under a rule that multiplies by a decimal, as ``_question`` has
    it without decimal divisors.
    """
    found: set[Decimal] = set()
    for kind in kinds:
        operation, rule_place = kind
        if operation is Operation.MULTIPLY and rule_place > 0 and not limits.decimal_divisors:
            columns = {1}
        else:
            columns = {column for each in blanks for column in _BLANK_COLUMNS[each]}
        x_places = _x_places(operation, rule_place, limits) if decimal_x else 0
        scale: int = 10**x_places
        rule_numbers: Iterable[Decimal] = (
            numbers[kind]
            if numbers is not None
            else (
                _nth_rule(operation, rule_place, limits, index)
                for index in range(_rule_count(operation, rule_place, limits))
            )
        )
        for number in rule_numbers:
            lowest = min(LOWEST_X[operation], 1)  # 1 under y = ax, as _pairs may start there
            low, high = _x_units(operation, number, lowest, scale, limits)
            for index in range(_x_count(low, high, scale)):
                x = Decimal(_nth_x(low, index, scale)).scaleb(-x_places)
                pair = (x, _apply(operation, number, x))
                found.update(pair[column] for column in columns)
                if len(found) >= most:
                    return most
    return len(found)


def generate_pattern_table_questions(
    count: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    given: Sequence[RuleGiven] = tuple(RuleGiven),
    blanks: Sequence[Blanks] = tuple(Blanks),
    forms: Sequence[TableForm] = tuple(TableForm),
    multiple_choice: bool = False,
    number_bank: bool = True,
    decimal_x: bool = False,
    any_hundredths: bool = False,
    distinct_answers: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
    decimal_divisors: bool = DEFAULT_DECIMAL_DIVISORS,
) -> list[PatternTableQuestion]:
    """
    Generate ``count`` tables to complete, or to choose with ``multiple_choice``, each made by
    a rule, y = ax for ``Operation.MULTIPLY`` or y = x + a for ``Operation.ADD``.

    Each question draws its rule's operation and the decimal places of its number, a, at random
    from the pairs of ``operations`` and ``rule_places`` that ``_rule_kinds`` allows, then a
    from those ``_rule_count`` counts. A decimal a has a non-zero last digit, so 0.25 counts as
    hundredths and 1.5 as tenths; a hundredths a ends in ``ROUND_HUNDREDTH`` (0.25, 2.05), or
    with ``any_hundredths`` in any digit (4.01). Its table has 3 to 5 pairs, as ``_pairs`` draws
    them, every x and y at most ``largest_number``. With ``decimal_x``, every x is a decimal, to
    as many places as ``places`` leaves beside a; else every x is whole. No number has more
    than ``places`` decimal places.

    ``given``, ``blanks`` and ``forms`` are shared evenly among the questions, then shuffled;
    tables to complete leave out ``TableForm.LISTS``, which only tables to choose take. A question
    given as ``RuleGiven.STORY`` or ``RuleGiven.STORY_GRAPH`` takes the next context from a
    shuffled deck of its operation's contexts that fits its numbers, as ``_next_context``
    describes, so no context repeats on a sheet until all of them have been used. A question
    giving its rule as a graph, one of ``GRAPH_GIVENS``, draws its rule from those
    ``_graph_numbers`` keeps, and shows a graph of it as ``_given_graph`` draws one. Each table
    leaves out numbers as ``_blank_cells`` describes. With ``number_bank``, each has a bank of
    the numbers left out and numbers from mistakes, as ``_bank`` makes it. A table to choose
    leaves nothing out, has no bank, and ignores ``blanks``; its choices are as
    ``_choice_numbers`` describes.

    Without ``decimal_divisors``, a grade rule, a table whose rule multiplies by a decimal
    leaves out y-values only, as finding its x would divide by a decimal. Lifting it needs
    nothing else.

    With ``distinct_answers``, as the self-check tiles case needs, each table leaves out one
    number, has no bank, and no two questions leave out the same number; ``Blanks.EVERY_Y``
    doesn't apply.

    Raises ``ValueError`` if ``operations``, ``rule_places`` or ``given`` is empty; if
    ``blanks`` is empty for tables to complete, or holds only ``Blanks.EVERY_Y`` with
    ``distinct_answers``; if ``forms`` is empty, or for tables to complete holds only
    ``TableForm.LISTS``; if ``distinct_answers`` is asked of tables to choose; if a place in
    ``rule_places`` is past ``places``; if the limits leave no rule, as ``_rule_kinds``
    describes, or no tables to choose, as ``_choice_numbers`` does; if ``given`` holds one of
    ``GRAPH_GIVENS`` and no rule of the kinds left has points on a grid; or if
    ``distinct_answers`` finds no new number to leave out in ``DISTINCT_TRIES`` questions.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not given:
        raise ValueError("At least one way to give the rule is needed.")
    if multiple_choice and distinct_answers:
        raise ValueError("Different answers are for tables to complete, not to choose.")
    if distinct_answers:
        blanks = [kind for kind in blanks if kind is not Blanks.EVERY_Y]
    if multiple_choice:
        blanks = blanks or (Blanks.Y,)  # unused: a table to choose leaves nothing out
    if not blanks:
        raise ValueError("At least one kind of blank leaving out one number is needed.")
    if not multiple_choice:
        forms = [form for form in forms if form is not TableForm.LISTS]
    if not forms:
        raise ValueError(
            "List X and List Y diagrams are for tables to choose: tick tables down or across too."
            if not multiple_choice
            else "At least one way to set out a table is needed."
        )
    if any(not 0 <= rule_place <= places for rule_place in rule_places):
        raise ValueError(f"A rule's number has 0 to {places} decimal places.")
    limits = _Limits(
        largest_number, largest_addend, largest_factor, places, decimal_divisors, any_hundredths
    )
    kinds = _rule_kinds(operations, rule_places, decimal_x, limits)
    graph_numbers: dict[tuple[Operation, int], tuple[Decimal, ...]] = {}
    if GRAPH_GIVENS.intersection(given):
        for kind in kinds:
            if numbers := _graph_numbers(*kind, min(GIVEN_GRAPH_POINTS), limits):
                graph_numbers[kind] = numbers
        if not graph_numbers:
            raise ValueError(
                "No rule's points land on whole or half units within these limits, to give it"
                " as a graph: give it another way, tick Whole numbers or Tenths, or raise the"
                " largest number."
            )
    graph_kinds = list(graph_numbers)
    givens = _spread(given, count)
    blank_kinds = _spread(blanks, count)
    table_forms = _spread(forms, count)
    decks: dict[Operation, list[TableContext]] = {}
    used: set[Decimal] = set()
    made: dict[int, PatternTableQuestion] = {}
    # With distinct answers, the questions giving their rule as a graph are made first: their
    # rules are fewer, so the others' numbers left out don't use up theirs.
    order = sorted(range(count), key=lambda index: givens[index] not in GRAPH_GIVENS)
    for index in order if distinct_answers else range(count):
        # Without distinct answers the first question is kept. With them, opt-in, a question is
        # drawn again until its number left out is new; within the limits the page allows,
        # there are many more such numbers than questions, and DISTINCT_TRIES ends it if not.
        for _ in range(DISTINCT_TRIES):
            graph_given = givens[index] in GRAPH_GIVENS
            kind = random.choice(graph_kinds if graph_given else kinds)
            question = _question(
                kind,
                graph_numbers[kind] if graph_given else None,
                givens[index],
                blank_kinds[index],
                table_forms[index],
                decks,
                limits,
                decimal_x=decimal_x,
                number_bank=number_bank and not distinct_answers,
                one_blank=distinct_answers,
                multiple_choice=multiple_choice,
            )
            missing = missing_numbers(question.data)
            if not distinct_answers or missing[0] not in used:
                break
        else:
            raise ValueError(
                f"Cannot make {count} questions with different answers within these limits."
            )
        if distinct_answers:
            used.add(missing[0])
        made[index] = question
    return [made[index] for index in range(count)]


def generate_pattern_graph_questions(
    count: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    given: Sequence[RuleGiven] = (RuleGiven.EQUATION, RuleGiven.STORY),
    multiple_choice: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
) -> list[PatternGraphQuestion]:
    """
    Generate ``count`` blank grids to plot ``PLOT_POINTS`` points of a rule on, or graphs to
    choose with ``multiple_choice``, each rule y = ax for ``Operation.MULTIPLY`` or y = x + a
    for ``Operation.ADD``.

    Each question draws its rule's operation and the decimal places of its number, a, from the
    pairs of ``operations`` and ``rule_places`` with a rule ``_graph_numbers`` keeps, then for a
    graph to choose its number of points from ``GRAPH_POINTS``, with even chance among those
    some kept rule has, then a from those rules. A kept a is a multiple of ``GRAPH_RULE_UNITS``
    (y = x + 4.5, y = 0.75x) with enough points on a grid ``_grid_points`` fits, every
    coordinate on a gridline or halfway between two, x whole: so a hundredths a under y = x + a
    is never kept, nor under y = ax unless it ends in 5. A graph to choose has three wrong
    graphs as ``_graph_choices`` makes them. ``given`` is shared evenly among the questions,
    then shuffled, but for ``GRAPH_GIVENS``, which a graph answering the question would give
    away; contexts are drawn as for tables.

    Raises ``ValueError`` if ``operations``, ``rule_places`` or ``given`` is empty, or
    ``given`` holds only ``GRAPH_GIVENS``; if a place in ``rule_places`` is past ``places``; if
    no rule of ``operations`` and ``rule_places`` is kept within the limits; or if
    ``_graph_choices`` finds no wrong graphs.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not given:
        raise ValueError("At least one way to give the rule is needed.")
    given = [kind for kind in given if kind not in GRAPH_GIVENS]
    if not given:
        raise ValueError(
            "A graph to choose or points to plot can't give the rule as a graph: give it as an"
            " equation or a story too."
        )
    if any(not 0 <= rule_place <= places for rule_place in rule_places):
        raise ValueError(f"A rule's number has 0 to {places} decimal places.")
    limits = _Limits(
        largest_number,
        largest_addend,
        largest_factor,
        places,
        DEFAULT_DECIMAL_DIVISORS,
        any_hundredths=False,
    )
    counts = GRAPH_POINTS if multiple_choice else (PLOT_POINTS,)
    rules: dict[tuple[Operation, int], dict[int, tuple[Decimal, ...]]] = {}
    for operation in dict.fromkeys(operations):
        for rule_place in dict.fromkeys(rule_places):
            kept = {
                points: numbers
                for points in counts
                if (
                    numbers := _graph_numbers(
                        operation, rule_place, points, limits, choosable=multiple_choice
                    )
                )
            }
            if kept:
                rules[operation, rule_place] = kept
    if not rules:
        raise ValueError(
            "No rule's points land on whole or half units within these limits: tick Whole"
            " numbers or Tenths, or raise the largest number."
        )
    kinds = list(rules)
    givens = _spread(given, count)
    decks: dict[Operation, list[TableContext]] = {}
    questions: list[PatternGraphQuestion] = []
    for index in range(count):
        kind = random.choice(kinds)
        points = random.choice(list(rules[kind]))
        questions.append(
            _graph_question(
                kind,
                rules[kind][points],
                points,
                givens[index],
                decks,
                limits,
                multiple_choice=multiple_choice,
            )
        )
    return questions


def _graph_question(
    kind: tuple[Operation, int],
    numbers: Sequence[Decimal],
    points: int,
    given: RuleGiven,
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    multiple_choice: bool,
) -> PatternGraphQuestion:
    """
    Return points to plot, or a graph to choose with ``multiple_choice``, of a rule of
    ``kind``, its operation and decimal places, with a number from ``numbers``, which
    ``_graph_numbers`` keeps for ``points`` points. Points to plot take one at random, and
    their answer is the first ``points`` of its points on the grid ``_grid_points`` fits, on a
    grid ``_fitted_grid`` fits to them.
    """
    operation, rule_place = kind
    choices: MultipleChoice[NumberPairs] | None = None
    if multiple_choice:
        number, answer, choices = _graph_choices(operation, numbers, points, limits)
        graphs: Sequence[NumberPairs] = choices.options
    else:
        number = random.choice(numbers)
        answer = _grid_points(operation, number, limits, points)[:points]
        graphs = [answer]
    grid = _fitted_grid(graphs)
    if grid is None:  # _grid_points and _graph_choices keep only points a grid fits
        raise AssertionError("Graphs with no grid.")
    context: TableContext | None = None
    name: str | None = None
    if given is RuleGiven.STORY:
        context = _next_context(
            decks,
            operation,
            smaller_decimals=operation is Operation.ADD and number % 1 != 0,
            larger_decimals=rule_place > 0,
        )
        texts = (context.title, context.rule, context.smaller_noun, context.larger_noun)
        name = random.choice(NAMES) if any("{name}" in text for text in texts) else None
    data = PatternGraphQuestionData(operation, number, answer, grid, given, context, name)
    return Question(data, choices if choices is not None else FreeResponse())


def _graph_choices(
    operation: Operation, numbers: Sequence[Decimal], points: int, limits: _Limits
) -> tuple[Decimal, NumberPairs, MultipleChoice[NumberPairs]]:
    """
    Return a graph to choose's rule number, drawn from ``numbers``, its right graph's points
    and its choices: the right graph, ``points`` points drawn from those ``_grid_points``
    finds, and three wrong graphs as ``_wrong_tables`` makes them, with a plan as
    ``_graph_plan`` draws it, all four on one grid ``_fitted_grid`` fits; shuffled.

    Raises ``ValueError`` if ``PLAN_TRIES`` plans each find no numbers with room for their
    choices in ``NUMBER_TRIES`` draws.
    """
    # Every number has wrong graphs for some plan, as _choosable keeps them, and most plans fit
    # most numbers; the tries end it if not.
    for _ in range(PLAN_TRIES):
        plan = _graph_plan()
        for _ in range(NUMBER_TRIES):
            number = random.choice(numbers)
            on_grid = _grid_points(operation, number, limits, points)
            pairs = tuple(sorted(random.sample(on_grid, points)))
            wrong = _wrong_tables(
                operation,
                number,
                pairs,
                plan,
                WRONG_CHOICES,
                limits,
                fits=lambda graphs: _fitted_grid(graphs) is not None,
            )
            if wrong is not None:
                return number, pairs, multiple_choice((pairs,), wrong)
    raise ValueError("No graphs to choose fit these limits: raise the largest number.")


def _graph_plan() -> _ChoicePlan:
    """
    Return a plan for a graph to choose, as ``_choice_plan`` draws one for a table, but never
    asking which does NOT follow the rule, nor with "None of these".
    """
    shared_first = random.random() < SHARED_FIRST_SHARE
    slips = random.choice(SLIPS)
    return _ChoicePlan(
        False,
        False,
        False,
        shared_first,
        slips,
        _mirror(shared_first, slips),
        random.randint(0, WRONG_CHOICES),
    )


def _mirror(shared_first: bool, slips: str) -> str:
    """
    Return a plan's mirror images, one of ``MIRRORS`` with even chance, or ``"none"`` with
    ``shared_first``, as a swapped table can't share the first pair, or with slips, so no table
    is in both the two most alike tables and a mirror pair, which would pick it out.
    """
    return random.choice(MIRRORS) if not shared_first and slips == "none" else "none"


# Each search walks every rule within the limits; a request asks it twice, checking the
# settings and then drawing, and pages ask the same limits again
@lru_cache(maxsize=GRAPH_NUMBERS_CACHED)
def _graph_numbers(
    operation: Operation,
    rule_place: int,
    points: int,
    limits: _Limits,
    *,
    choosable: bool = False,
) -> tuple[Decimal, ...]:
    """
    Return every rule number ``_rule_count`` counts with at least ``points`` points on a grid,
    as ``_grid_points`` finds them, and with ``choosable``, for a graph to choose, whose first
    ``points`` of those ``_choosable`` allows.
    """
    numbers: list[Decimal] = []
    for index in range(_rule_count(operation, rule_place, limits)):
        number = _nth_rule(operation, rule_place, limits, index)
        on_grid = _grid_points(operation, number, limits, points)
        if on_grid and (not choosable or _choosable(operation, number, on_grid[:points], limits)):
            numbers.append(number)
    return tuple(numbers)


def _choosable(operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits) -> bool:
    """
    Return whether the right graph ``pairs`` has at least ``WRONG_CHOICES`` wrong graphs that
    ``_rule_tables`` makes, with its first pair shared or not, each on one grid with it, as
    ``_fitted_grid`` fits one. A large rule's graph has too few (y = 50x beside y = x + 50 and
    y = x / 50), so it isn't drawn only to fail. The right graph swapped counts, though only a
    plan's mirror image shows it: not counting it would drop most rules over 1 with hundredths,
    leaving those under 1, whose right graph is nearly always the lowest.
    """
    places = _table_places([pairs])
    return any(
        sum(
            _fitted_grid([pairs, table]) is not None
            for _, table in _rule_tables(operation, number, pairs, shared, places, limits)
        )
        >= WRONG_CHOICES
        for shared in (0, 1)
    )


def _grid_points(operation: Operation, number: Decimal, limits: _Limits, need: int) -> NumberPairs:
    """
    Return the points of the rule, x ``operation`` ``number``, on the first grid with at least
    ``need`` of them, trying steps from ``GRID_STEPS`` for x, smallest first, and for each, for
    y: every point with a whole x from ``LOWEST_X``, x and y at most the largest number and
    within ``MOST_GRID_LINES`` gridlines, each on a gridline or halfway between two. Returns
    no points if no grid has ``need``, or if a isn't a multiple of ``GRAPH_RULE_UNITS``.
    """
    if number % GRAPH_RULE_UNITS[operation] != 0:
        return ()
    largest = limits.largest_number
    for x_step in GRID_STEPS:
        if x_step > largest:
            break
        # Whole x-values a half step apart, or a step apart when a half step isn't whole
        x_gap = x_step // 2 if x_step % 2 == 0 else x_step
        first = -(-LOWEST_X[operation] // x_gap) * x_gap
        points = [
            (Decimal(x), y)
            for x in range(first, min(largest, MOST_GRID_LINES * x_step) + 1, x_gap)
            if (y := _apply(operation, number, Decimal(x))) <= largest
        ]
        if len(points) < need:
            continue
        for y_step in GRID_STEPS:
            if y_step > largest:
                break
            top = min(largest, MOST_GRID_LINES * y_step)
            # y rises with x, so a grid below the need-th point's y keeps too few
            if points[need - 1][1] > top:
                continue
            kept = tuple((x, y) for x, y in points if y <= top and _on_grid(y, y_step))
            if len(kept) >= need:
                return kept
    return ()


def _fitted_grid(graphs: Sequence[NumberPairs]) -> QuadrantGrid | None:
    """
    Return the grid that holds every point of ``graphs``: for each axis, the first step in
    ``GRID_STEPS`` that puts every coordinate on a gridline or halfway between two, within
    ``MOST_GRID_LINES`` gridlines, and as many gridlines as reach the largest coordinate, at
    least ``FEWEST_GRID_LINES``. Returns ``None`` if an axis has no such step.
    """
    axes: list[int] = []
    for column in (0, 1):
        values = [pair[column] for graph in graphs for pair in graph]
        top = max(values)
        step = next(
            (
                step
                for step in GRID_STEPS
                if top <= MOST_GRID_LINES * step and all(_on_grid(value, step) for value in values)
            ),
            None,
        )
        if step is None:
            return None
        axes += [step, max(FEWEST_GRID_LINES, ceil(top / step))]
    return QuadrantGrid(*axes)


def _on_grid(value: Decimal, step: int) -> bool:
    """Return whether ``value`` lies on a gridline ``step`` apart, or halfway between two."""
    return value >= 0 and value * 2 % step == 0


def _rule_kinds(
    operations: Sequence[Operation], rule_places: Sequence[int], decimal_x: bool, limits: _Limits
) -> list[tuple[Operation, int]]:
    """
    Return each pair of an operation in ``operations`` and a number of decimal places in
    ``rule_places`` that has a rule within the limits, as ``_rule_count`` counts them. With
    ``decimal_x``, y = ax keeps only rules whose places leave x at least one of its own: a and x
    together have at most ``limits.places``.

    Raises ``ValueError`` if no pair is left.
    """
    kinds = [
        (operation, rule_place)
        for operation in dict.fromkeys(operations)
        for rule_place in dict.fromkeys(rule_places)
        if _rule_count(operation, rule_place, limits) > 0
        and (not decimal_x or _x_places(operation, rule_place, limits) > 0)
    ]
    if not kinds:
        raise ValueError(
            "No rule fits these limits: raise the largest number, or allow more kinds of rule"
            + (" or whole x-values." if decimal_x else ".")
        )
    return kinds


def _highest_rule(operation: Operation, rule_place: int, limits: _Limits) -> int:
    """
    Return the highest rule number, a, with ``rule_place`` decimal places, counted in units of
    that place, so 0.25 is 25. A table needs room for ``MOST_ROWS`` x-values from ``LOWEST_X``
    with every x and y at most the largest number, so y = ax has no rule below a largest number
    of 6; past that, y = x + a has a up to the largest
    addend, and y = ax up to the largest factor. A decimal a stays below a whole cap, as
    ``_rule_count`` counts no number ending in 0.
    """
    scale: int = 10**rule_place
    largest = limits.largest_number
    if operation is Operation.ADD:
        return min(limits.largest_addend, largest - MOST_ROWS + 1) * scale
    last_x = MOST_ROWS + LOWEST_X[Operation.MULTIPLY] - 1
    if largest < last_x:  # x is itself at most the largest number, whatever a is
        return 0
    room = largest * scale // last_x
    return min(limits.largest_factor * scale, room)


def _rule_count(operation: Operation, rule_place: int, limits: _Limits) -> int:
    """
    Return how many rule numbers there are up to ``_highest_rule``: whole ones from
    ``LOWEST_WHOLE_RULE``, and for a decimal place, only those with a non-zero last digit, as
    1.50 is tenths; for hundredths, only those ending in ``ROUND_HUNDREDTH`` unless
    ``limits.any_hundredths``.
    """
    highest = _highest_rule(operation, rule_place, limits)
    if rule_place == 0:
        return max(0, highest - LOWEST_WHOLE_RULE[operation] + 1)
    if _round_hundredths(rule_place, limits):
        return max(0, (highest + 10 - ROUND_HUNDREDTH) // 10)
    return max(0, highest - highest // 10)


def _rule_number(operation: Operation, rule_place: int, limits: _Limits) -> Decimal:
    """Return a rule number drawn at random from those ``_rule_count`` counts."""
    index = random.randrange(_rule_count(operation, rule_place, limits))
    return _nth_rule(operation, rule_place, limits, index)


def _nth_rule(operation: Operation, rule_place: int, limits: _Limits, index: int) -> Decimal:
    """Return the rule number at ``index``, from 0, among those ``_rule_count`` counts."""
    if rule_place == 0:
        return Decimal(LOWEST_WHOLE_RULE[operation] + index)
    if _round_hundredths(rule_place, limits):
        return Decimal(index * 10 + ROUND_HUNDREDTH).scaleb(-rule_place)
    return Decimal(_nth_non_multiple(index, 10)).scaleb(-rule_place)


def _round_hundredths(rule_place: int, limits: _Limits) -> bool:
    """Return whether rule numbers with ``rule_place`` decimal places end in
    ``ROUND_HUNDREDTH``: hundredths, without ``limits.any_hundredths``."""
    return rule_place == 2 and not limits.any_hundredths


def _x_places(operation: Operation, rule_place: int, limits: _Limits) -> int:
    """Return the decimal places a decimal x can have beside a rule number with ``rule_place``:
    under y = ax their product has both's places."""
    if operation is Operation.MULTIPLY:
        return limits.places - rule_place
    return limits.places


def _question(
    kind: tuple[Operation, int],
    numbers: Sequence[Decimal] | None,
    given: RuleGiven,
    blanks: Blanks,
    form: TableForm,
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    decimal_x: bool,
    number_bank: bool,
    one_blank: bool,
    multiple_choice: bool,
) -> PatternTableQuestion:
    """
    Return a table to complete, or to choose with ``multiple_choice``, of a rule of ``kind``,
    its operation and decimal places, its number drawn from ``numbers``, or with ``None`` as
    ``_rule_number`` draws it, its pairs set out in ``form``.
    """
    operation, rule_place = kind
    x_places = _x_places(operation, rule_place, limits) if decimal_x else 0
    choices: MultipleChoice[NumberPairs | str] | None = None
    does_not = False
    if multiple_choice:
        number, pairs, does_not, choices = _choice_numbers(
            operation, rule_place, numbers, x_places, limits
        )
    else:
        number = _draw_rule(operation, rule_place, numbers, limits)
        pairs = _pairs(operation, number, x_places, random.choice(ROWS), limits)
    graph: NumberPairs = ()
    grid: QuadrantGrid | None = None
    if given in GRAPH_GIVENS:
        graph, grid = _given_graph(operation, number, limits)
    context: TableContext | None = None
    name: str | None = None
    if given in (RuleGiven.STORY, RuleGiven.STORY_GRAPH):
        decimal_rule = rule_place > 0
        context = _next_context(
            decks,
            operation,
            smaller_decimals=decimal_x or (decimal_rule and operation is Operation.ADD),
            larger_decimals=decimal_x or decimal_rule,
        )
        texts = (context.title, context.rule, context.smaller_noun, context.larger_noun)
        name = random.choice(NAMES) if any("{name}" in text for text in texts) else None
    if choices is not None:
        data = PatternTableQuestionData(
            operation,
            number,
            pairs,
            given,
            context,
            name,
            does_not=does_not,
            graph=graph,
            grid=grid,
            form=form,
        )
        return Question(data, choices)
    if operation is Operation.MULTIPLY and rule_place > 0 and not limits.decimal_divisors:
        blanks = Blanks.Y if blanks in (Blanks.X, Blanks.X_AND_Y) else blanks
    blank_x, blank_y = _blank_cells(blanks, len(pairs), one_blank)
    bank = _bank(operation, number, pairs, blank_x, blank_y, limits) if number_bank else ()
    data = PatternTableQuestionData(
        operation,
        number,
        pairs,
        given,
        context,
        name,
        blank_x,
        blank_y,
        bank,
        graph=graph,
        grid=grid,
        form=form,
    )
    return Question(data, FreeResponse())


def _draw_rule(
    operation: Operation, rule_place: int, numbers: Sequence[Decimal] | None, limits: _Limits
) -> Decimal:
    """Return a rule number drawn from ``numbers``, or with ``None`` as ``_rule_number`` draws
    it."""
    if numbers is None:
        return _rule_number(operation, rule_place, limits)
    return random.choice(numbers)


def _given_graph(
    operation: Operation, number: Decimal, limits: _Limits
) -> tuple[NumberPairs, QuadrantGrid]:
    """
    Return the points of a graph giving the rule, x ``operation`` ``number``, and its grid:
    ``GIVEN_GRAPH_POINTS`` points, with even chance, or the most below that fit, drawn from
    those ``_grid_points`` finds, on the grid ``_fitted_grid`` fits to them. The rule is one
    ``_graph_numbers`` keeps, with at least the fewest points, so some count fits.
    """
    wanted = random.choice(GIVEN_GRAPH_POINTS)
    fewest = min(GIVEN_GRAPH_POINTS)
    on_grid = next(
        found
        for count in range(wanted, fewest - 1, -1)
        if (found := _grid_points(operation, number, limits, count))
    )
    points = tuple(sorted(random.sample(on_grid, min(wanted, len(on_grid)))))
    grid = _fitted_grid([points])
    if grid is None:  # every point _grid_points keeps lies on a grid it found
        raise AssertionError("Graph points with no grid.")
    return points, grid


def _pairs(
    operation: Operation,
    number: Decimal,
    x_places: int,
    rows: int,
    limits: _Limits,
    even_share: float = EVEN_SHARE,
) -> NumberPairs:
    """
    Return a table's pairs under the rule: ``rows`` of them, x increasing from above
    ``LOWEST_X``, or with chance ``ONE_SHARE`` from 1 under y = ax. With chance
    ``even_share`` the x-values are evenly spaced, a whole step from ``EVEN_GAPS`` apart, where
    the limits leave room; else they are a sample of those the limits allow. With
    ``x_places``, every x is a decimal with up to that many places; else every x is whole.
    """
    scale: int = 10**x_places
    lowest = LOWEST_X[operation]
    if operation is Operation.MULTIPLY and random.random() < ONE_SHARE:
        lowest = 1
    low, high = _x_units(operation, number, lowest, scale, limits)
    gaps = [
        gap * scale
        for gap in EVEN_GAPS
        if _x_count(low, high - (rows - 1) * gap * scale, scale) > 0
    ]
    if gaps and random.random() < even_share:
        gap = random.choice(gaps)
        last_start = high - (rows - 1) * gap
        start = _nth_x(low, random.randrange(_x_count(low, last_start, scale)), scale)
        units = [start + row * gap for row in range(rows)]
    else:
        drawn = sorted(random.sample(range(_x_count(low, high, scale)), rows))
        units = [_nth_x(low, index, scale) for index in drawn]
    xs = [Decimal(unit).scaleb(-x_places) for unit in units]
    return tuple((x, _apply(operation, number, x)) for x in xs)


def _x_units(
    operation: Operation, number: Decimal, lowest: int, scale: int, limits: _Limits
) -> tuple[int, int]:
    """
    Return the lowest and highest x a table of the rule, x ``operation`` ``number``, may have,
    in units of 1 / ``scale``: from ``lowest`` to the highest whose y is at most the largest
    number, and which is itself.
    """
    largest = Decimal(limits.largest_number)
    top = largest - number if operation is Operation.ADD else min(largest, largest / number)
    return lowest * scale, int((top * scale).to_integral_value(rounding=ROUND_FLOOR))


def _x_count(low: int, high: int, scale: int) -> int:
    """
    Return how many x-values lie from ``low`` to ``high``, both counted in units of
    1 / ``scale``: every whole one with ``scale`` 1, else only those that aren't whole.
    """
    if high < low:
        return 0
    if scale == 1:
        return high - low + 1
    return _non_multiples(high, scale) - _non_multiples(low, scale)


def _nth_x(low: int, index: int, scale: int) -> int:
    """Return the x-value at ``index`` among those ``_x_count`` counts from ``low``."""
    if scale == 1:
        return low + index
    return _nth_non_multiple(_non_multiples(low, scale) + index, scale)


def _non_multiples(number: int, scale: int) -> int:
    """Return how many numbers from 1 to ``number`` aren't multiples of ``scale``."""
    return number - number // scale


def _nth_non_multiple(index: int, scale: int) -> int:
    """Return the positive number at ``index``, from 0, among those that aren't multiples of
    ``scale``: with ``scale`` 10, 1 to 9, then 11."""
    return index // (scale - 1) * scale + index % (scale - 1) + 1


def _apply(operation: Operation, number: Decimal, x: Decimal) -> Decimal:
    """Return the y the rule, or a wrong rule, makes from ``x``: x ``operation`` ``number``."""
    match operation:
        case Operation.ADD:
            return x + number
        case Operation.SUBTRACT:
            return x - number
        case Operation.MULTIPLY:
            return x * number
        case Operation.DIVIDE:
            return x / number


def _choice_numbers(
    operation: Operation,
    rule_place: int,
    numbers: Sequence[Decimal] | None,
    x_places: int,
    limits: _Limits,
) -> tuple[Decimal, NumberPairs, bool, MultipleChoice[NumberPairs | str]]:
    """
    Return a table to choose's rule number, its right table, whether it asks which table does
    NOT follow the rule, and its choices, as ``_not_choices`` or ``_table_choices`` makes them
    from a plan drawn by ``_choice_plan``. The rule number, as ``_draw_rule`` draws it from
    ``numbers``, and table are drawn as for a table to complete, but a table asking which does
    NOT has ``NOT_ROWS`` pairs.

    Raises ``ValueError`` if ``PLAN_TRIES`` plans each find no numbers with room for their
    choices in ``NUMBER_TRIES`` draws.
    """
    # Within the limits the page allows, most plans fit most numbers; the tries end it if not.
    for _ in range(PLAN_TRIES):
        plan = _choice_plan()
        for _ in range(NUMBER_TRIES):
            number = _draw_rule(operation, rule_place, numbers, limits)
            rows = NOT_ROWS if plan.does_not else random.choice(ROWS)
            pairs = _pairs(operation, number, x_places, rows, limits, CHOICE_EVEN_SHARE)
            if plan.does_not:
                choices = _not_choices(operation, number, pairs, x_places, plan.rank, limits)
            else:
                choices = _table_choices(operation, number, pairs, plan, limits)
            if choices is not None:
                return number, pairs, plan.does_not, choices
    raise ValueError("No tables to choose fit these limits: raise the largest number.")


def _choice_plan() -> _ChoicePlan:
    """
    Return a plan for a table to choose: does NOT with chance ``NOT_SHARE``; else "None of
    these" last with chance ``NONE_SHARE``, answering with ``NONE_RIGHT_SHARE``; the first
    pair shared with ``SHARED_FIRST_SHARE``; slips from ``SLIPS``; mirror images as ``_mirror``
    draws them; and a rank from 0 to the number of other tables shown, with even chance.
    """
    does_not = random.random() < NOT_SHARE
    none_last = not does_not and random.random() < NONE_SHARE
    none_right = none_last and random.random() < NONE_RIGHT_SHARE
    others = WRONG_CHOICES - (none_last and not none_right)
    shared_first = random.random() < SHARED_FIRST_SHARE
    slips = random.choice(SLIPS)
    return _ChoicePlan(
        does_not,
        none_last,
        none_right,
        shared_first,
        slips,
        _mirror(shared_first, slips),
        random.randint(0, others),
    )


def _table_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, plan: _ChoicePlan, limits: _Limits
) -> MultipleChoice[NumberPairs | str] | None:
    """
    Return the choices of a table to choose, ``pairs`` the right table, as ``plan`` asks: the
    right table and ``WRONG_CHOICES`` wrong ones from ``_wrong_tables``, shuffled; or with
    ``plan.none_last``, "None of these" after one fewer wrong table beside the right one, or
    with ``plan.none_right``, after ``WRONG_CHOICES`` wrong tables alone. Returns ``None`` if
    the numbers leave no room for the wrong tables.
    """
    count = WRONG_CHOICES - (plan.none_last and not plan.none_right)
    wrong = _wrong_tables(operation, number, pairs, plan, count, limits)
    if wrong is None:
        return None
    if plan.none_right:
        shown = random.sample(wrong, len(wrong))
        return MultipleChoice((*shown, NONE_OF_THESE), frozenset({len(shown)}))
    choices = multiple_choice((pairs,), wrong)
    if plan.none_last:
        return MultipleChoice((*choices.options, NONE_OF_THESE), choices.correct_indexes)
    return choices


def _wrong_tables(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    plan: _ChoicePlan,
    count: int,
    limits: _Limits,
    fits: Callable[[Sequence[NumberPairs]], bool] | None = None,
) -> tuple[NumberPairs, ...] | None:
    """
    Return ``count`` wrong tables for the right table ``pairs``, or ``None`` if the numbers
    leave no room for them as ``plan`` asks. With ``fits``, only wrong tables that it allows
    beside the right one, all together, are returned, as graphs on one grid need.

    Every wrong table has the right table's x-values, but a swapped one. With
    ``plan.shared_first``, every table agrees with the right one in the first pair, as exams'
    tables that go wrong after it do, so a student who checks only that pair can't tell them
    apart, nor pick the right table as the one sharing it with a count-on table. The wrong
    tables are those ``_rule_tables`` makes but the right table swapped, drawn by weight as
    ``_weighted_order`` orders them, and with ``plan.slips`` ``"right"`` the right table with
    slips, or with ``"copy"`` the first wrong table drawn and a copy of it with slips, as
    ``_slipped`` makes them; or with ``plan.mirror`` ``"right"`` the right table swapped, or
    with ``"copy"`` the first wrong table drawn and a copy of it swapped. So the numbers alone
    don't give the answer away:
    - the two most alike tables, sharing all but a slip or two, hold the right table as often
      as two wrong ones, as ``SLIPS`` describes; and two tables holding the same pairs, swapped,
      hold it as often as two wrong ones, as ``MIRRORS`` describes;
    - ``plan.rank`` of the wrong tables are smaller than the right one, as ``_size`` measures
      them, and the rest larger, so the right table is as likely the largest as the smallest,
      or between. Unless "None of these" answers, when the rank doesn't apply.
    The first tables in that order that meet both, all different, are taken.
    """
    shared = int(plan.shared_first)
    places = _table_places([pairs])
    weighted = _rule_tables(operation, number, pairs, shared, places, limits)
    swapped = _swapped(pairs)
    candidates = [
        table
        for table in _weighted_order(weighted)
        if table != swapped and (fits is None or fits([pairs, table]))
    ]
    # _mirror draws a mirror image only for a plan without slips, so a plan adds at most one
    added: NumberPairs | None = None
    if plan.slips == "right":
        added = _slipped(pairs, operation, number, shared, places, limits)
    elif plan.mirror == "right":
        added = swapped if _fits_wrong(swapped, pairs, shared, places, limits) else None
    if added is None and "right" in (plan.slips, plan.mirror):
        return None
    size = _size(pairs)
    extra = int(plan.slips != "none" or plan.mirror != "none")
    for chosen in combinations(candidates, count - extra):
        tables = list(chosen)
        copy: NumberPairs | None = None
        if added is not None:
            tables.append(added)
        elif plan.slips == "copy":
            copy = _slipped(tables[0], operation, number, shared, places, limits)
        elif plan.mirror == "copy":
            # An inverse table swapped follows the rule: (x, x - a) becomes (x - a, x)
            copy = _swapped(tables[0])
            if _follows(operation, number, copy) or not _fits_wrong(
                copy, pairs, shared, places, limits
            ):
                copy = None
        if extra and added is None:
            if copy is None:
                continue
            tables.append(copy)
        sizes = [_size(table) for table in tables]
        if (
            len({pairs, *tables}) == count + 1
            and (
                plan.none_right
                or (size not in sizes and sum(other < size for other in sizes) == plan.rank)
            )
            and (fits is None or fits([pairs, *tables]))
        ):
            return tuple(tables)
    return None


def _not_choices(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    x_places: int,
    rank: int,
    limits: _Limits,
) -> MultipleChoice[NumberPairs | str] | None:
    """
    Return the choices of a question asking which table does NOT follow the rule: ``pairs``
    and two more tables that follow it, and one that doesn't, each with as many pairs and
    x-values no other table has, so no y-value shared between right tables picks them out;
    shuffled. The wrong table is made from a fourth right table as ``_rule_tables`` makes them,
    in either form, or with slips, as ``_slipped`` does, drawn by weight; the fourth is any of
    the tables but ``pairs``, tried in random order. So the numbers alone don't pick it out,
    the first is taken:
    - whose y-values have as many decimal places as some right table's, and are all even when
      every right table's y-values are;
    - whose y-values are evenly spaced exactly when the fourth table's are, so as often as the
      right tables' (count on and row count always are, and slips seldom);
    - with no y-value a right table has, as right tables share none, their x-values differing;
    - with ``rank`` of the right tables smaller than it, as ``_size`` measures them and as
      ``_total`` does, so the answer is as likely the largest table as the smallest, or between,
      whether a student adds its y-values or all its numbers.
    Returns ``None`` if the numbers leave no such table, or an x-value repeats.
    """
    rows = len(pairs)
    tables = [
        pairs,
        *(_pairs(operation, number, x_places, rows, limits, CHOICE_EVEN_SHARE) for _ in range(3)),
    ]
    if len({x for table in tables for x, _ in table}) < len(tables) * rows:
        return None
    places = _table_places(tables)
    # Any table but ``pairs``, which ``answer`` holds, may become the wrong one: whichever lands
    # at ``rank``
    for base in random.sample(tables[1:], len(tables) - 1):
        right = [table for table in tables if table is not base]
        weighted = [
            *_rule_tables(operation, number, base, 0, places, limits),
            *_rule_tables(operation, number, base, 1, places, limits),
        ]
        slipped = _slipped(base, operation, number, 0, places, limits)
        if slipped is not None:
            weighted.append((KIND_WEIGHTS["slip"], slipped))
        y_places = {_table_places([table], column=1) for table in right}
        all_even = all(y % 2 == 0 for table in right for _, y in table)
        right_ys = {y for table in right for _, y in table}
        right_xs = {x for table in right for x, _ in table}
        base_even = _evenly_spaced([y for _, y in base])
        for wrong in _weighted_order(weighted):
            ys = [y for _, y in wrong]
            if (
                # A swapped table's x-values are the base's y-values, which may be another's x
                right_xs.isdisjoint(x for x, _ in wrong)
                and all(_ranks(measure, wrong, right) == rank for measure in (_size, _total))
                and _table_places([wrong], column=1) in y_places
                and (not all_even or all(y % 2 == 0 for y in ys))
                and _evenly_spaced(ys) == base_even
                and right_ys.isdisjoint(ys)
            ):
                return multiple_choice((wrong,), tuple(right))
    return None


def _rule_tables(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    shared: int,
    places: int,
    limits: _Limits,
) -> list[tuple[float, NumberPairs]]:
    """
    Return the wrong tables that mistakes make for the right table ``pairs``, each beside its
    weight: its kind's from ``KIND_WEIGHTS``, shared among the kind's tables. Each has the right
    table's x-values, and with ``shared`` 1 its first y-value:
    - inverse: y = x - a for y = x + a, y = x / a for y = ax;
    - other operation: y = ax for y = x + a, and y = x + a for y = ax;
    - nearby number: a 1 or 2 more or less, or for a decimal, a / 2;
    - decimal place, for a decimal a only: 10a, a / 10, or a hundredths digit read as tenths,
      2.5 for 2.05;
    - count on, with ``shared`` 1 only: each y the one before plus a, whatever x does;
    - swapped, with ``shared`` 0 only: the right table's x-values and y-values exchanged;
    - row count, with ``shared`` 0 only: y is a times the pair's place, 1 to the last.
    Only tables that ``_fits_wrong`` allows are kept.
    """
    xs = [x for x, _ in pairs]
    rules: dict[str, list[tuple[Operation, Decimal]]] = {
        "inverse": [(_INVERSES[operation], number)],
        "other operation": [(_OTHERS[operation], number)],
        "nearby number": [(operation, nearby) for nearby in _nearby_numbers(number)],
        "decimal place": [(operation, slip) for slip in _decimal_place_slips(number)],
    }
    first_y = pairs[0][1]
    kinds = {
        kind: [
            tuple(
                (x, first_y if shared and row == 0 else _apply(rule_operation, rule_number, x))
                for row, x in enumerate(xs)
            )
            for rule_operation, rule_number in kind_rules
        ]
        for kind, kind_rules in rules.items()
    }
    if shared:
        kinds["count on"] = [tuple((x, first_y + row * number) for row, x in enumerate(xs))]
    else:
        kinds["swapped"] = [_swapped(pairs)]
        kinds["row count"] = [tuple((x, (row + 1) * number) for row, x in enumerate(xs))]
    weighted: list[tuple[float, NumberPairs]] = []
    for kind, tables in kinds.items():
        kept = [table for table in tables if _fits_wrong(table, pairs, shared, places, limits)]
        weighted += [(KIND_WEIGHTS[kind] / len(kept), table) for table in kept]
    return weighted


def _nearby_numbers(number: Decimal) -> list[Decimal]:
    """Return the rule numbers near ``number`` that a slip reads: 1 or 2 more, 1 or 2 less
    where that is above 0, and for a decimal, half."""
    nearby = [number + step for step in (-2, -1, 1, 2) if number + step > 0]
    return [*nearby, number / 2] if number % 1 != 0 else nearby


def _decimal_place_slips(number: Decimal) -> list[Decimal]:
    """
    Return the numbers a decimal ``number`` becomes with its decimal point slipped, 10 times
    and a tenth of it, and with a hundredths digit read as tenths when its tenths digit is 0:
    2.5 for 2.05. A whole number has none.
    """
    if number % 1 == 0:
        return []
    slips = [number * 10, number / 10]
    hundredths = int(number * 100) % 10
    if number * 10 % 1 != 0 and int(number * 10) % 10 == 0:
        slips.append(int(number) + Decimal(hundredths) / 10)
    return slips


def _fits_wrong(
    table: NumberPairs, pairs: NumberPairs, shared: int, places: int, limits: _Limits
) -> bool:
    """
    Return whether a wrong table can stand beside the right table ``pairs``: each number from 0
    to ``WRONG_OVERSHOOT`` times the largest number with at most ``places`` decimal places, the
    right table's most, so no table stands out by its decimals; each column increasing, as the
    right table's do; and no y-value the same as the right table's in the same pair past the
    first ``shared``, so no y-value most tables share picks out the right one.
    """
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    if not all(0 <= value <= ceiling and _fits(value, places) for pair in table for value in pair):
        return False
    if not all(_increasing(column) for column in zip(*table, strict=True)):
        return False
    return all(
        wrong[1] != right[1] for wrong, right in zip(table[shared:], pairs[shared:], strict=True)
    )


def _slipped(
    base: NumberPairs,
    operation: Operation,
    number: Decimal,
    shared: int,
    places: int,
    limits: _Limits,
) -> NumberPairs | None:
    """
    Return ``base`` with ``SLIPPED_ROWS`` of its y-values past the first ``shared``
    miscomputed, each with even chance up or down by 1 or 10, a slip in counting or regrouping,
    or under y = ax also by a, a neighbouring fact. So a slip changes a whole number's parity
    only some of the time. Returns ``None`` if a number leaves 0 to ``WRONG_OVERSHOOT`` times
    the largest number, or the y-values stop increasing.
    """
    rows = range(shared, len(base))
    chosen = random.sample(rows, min(random.choice(SLIPPED_ROWS), len(rows)))
    amounts = [Decimal(1), Decimal(10), *([number] if operation is Operation.MULTIPLY else [])]
    ys = [y for _, y in base]
    for row in chosen:
        ys[row] += random.choice((1, -1)) * random.choice(amounts)
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    if not (all(0 <= y <= ceiling and _fits(y, places) for y in ys) and _increasing(ys)):
        return None
    return tuple((x, y) for (x, _), y in zip(base, ys, strict=True))


def _swapped(table: NumberPairs) -> NumberPairs:
    """Return ``table`` with its x-values and y-values exchanged."""
    return tuple((y, x) for x, y in table)


def _follows(operation: Operation, number: Decimal, table: NumberPairs) -> bool:
    """Return whether every pair of ``table`` follows the rule, x ``operation`` ``number``."""
    return all(y == _apply(operation, number, x) for x, y in table)


def _weighted_order(weighted: Sequence[tuple[float, NumberPairs]]) -> list[NumberPairs]:
    """
    Return the tables of ``weighted`` in a random order where each comes first in proportion
    to its weight, each table once.
    """
    ordered = sorted(weighted, key=lambda item: random.random() ** (1 / item[0]), reverse=True)
    return list(dict.fromkeys(table for _, table in ordered))


def _table_places(tables: Sequence[NumberPairs], column: int | None = None) -> int:
    """Return the most decimal places of a number in ``tables``, or only in ``column``, 0 for
    the x-values and 1 for the y-values."""
    values = [
        value
        for table in tables
        for pair in table
        for index, value in enumerate(pair)
        if column in (None, index)
    ]
    return max(next(places for places in range(29) if _fits(value, places)) for value in values)


def _increasing(values: Sequence[Decimal]) -> bool:
    """Return whether ``values`` increase."""
    return all(before < after for before, after in pairwise(values))


def _evenly_spaced(values: Sequence[Decimal]) -> bool:
    """Return whether ``values`` go up or down by the same step each time."""
    return len({after - before for before, after in pairwise(values)}) <= 1


def _total(table: NumberPairs) -> Decimal:
    """
    Return a table's size as a student compares tables with different x-values: the sum of
    every number in it.
    """
    return sum((value for pair in table for value in pair), Decimal(0))


def _ranks(
    measure: Callable[[NumberPairs], Decimal], table: NumberPairs, others: Sequence[NumberPairs]
) -> int | None:
    """
    Return how many of ``others`` are smaller than ``table`` by ``measure``, or ``None`` if one
    ties it.
    """
    size = measure(table)
    sizes = [measure(other) for other in others]
    return None if size in sizes else sum(other < size for other in sizes)


def _size(table: NumberPairs) -> Decimal:
    """
    Return a table's size as a student compares them: the sum of its y-values, as most tables
    to choose share their x-values, and a swapped table holds the same numbers as the right one.
    """
    return sum((y for _, y in table), Decimal(0))


def _next_context(
    decks: dict[Operation, list[TableContext]],
    operation: Operation,
    *,
    smaller_decimals: bool,
    larger_decimals: bool,
) -> TableContext:
    """
    Take the first context in ``operation``'s deck in ``decks`` whose quantities can be
    decimals where the table's are, refilling the deck with all of the operation's contexts,
    shuffled, when none is left. So a table of decimal y-values never counts socks.

    Raises ``ValueError`` if no context of the operation fits.
    """
    deck = decks.setdefault(operation, [])
    for _ in range(2):
        for index, context in enumerate(deck):
            if (context.smaller_decimals or not smaller_decimals) and (
                context.larger_decimals or not larger_decimals
            ):
                return deck.pop(index)
        deck[:] = CONTEXTS[operation]
        random.shuffle(deck)
    raise ValueError(f"No {operation.name.lower()} context has these decimals.")


def _blank_cells(blanks: Blanks, rows: int, one_blank: bool) -> tuple[tuple[int, ...], ...]:
    """
    Return the indexes of the pairs whose x, then whose y, is left out: every y with
    ``Blanks.EVERY_Y``; else, with ``one_blank``, one number, in a column ``blanks`` allows;
    else ``FEWEST_BLANK_PAIRS`` to all but one of the pairs, each losing its x or its y as
    ``blanks`` says, with ``Blanks.X_AND_Y`` at least one of each.
    """
    if blanks is Blanks.EVERY_Y:
        return (), tuple(range(rows))
    if one_blank:
        row = random.randrange(rows)
        columns = (Blanks.X, Blanks.Y) if blanks is Blanks.X_AND_Y else (blanks,)
        return ((row,), ()) if random.choice(columns) is Blanks.X else ((), (row,))
    chosen = random.sample(range(rows), random.randint(FEWEST_BLANK_PAIRS, rows - 1))
    if blanks is Blanks.Y:
        return (), tuple(sorted(chosen))
    if blanks is Blanks.X:
        return tuple(sorted(chosen)), ()
    # The first pair drawn loses its x, the second its y, and each other either, with even chance
    xs = {chosen[0]} | {row for row in chosen[2:] if random.random() < 0.5}
    return tuple(sorted(xs)), tuple(sorted(set(chosen) - xs))


def _bank(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    blank_x: tuple[int, ...],
    blank_y: tuple[int, ...],
    limits: _Limits,
) -> tuple[Decimal, ...]:
    """
    Return the bank for a table: each number left out once, and ``WRONG_IN_BANK`` numbers drawn
    from those mistakes make, or as many as there are, all in ascending order. The mistakes are
    those ``_wrong_ys`` and ``_wrong_xs`` list; each wrong number is above 0, has at most the
    places allowed, is at most ``WRONG_OVERSHOOT`` times the largest number, and isn't a number
    left out.
    """
    right = {pairs[row][0] for row in blank_x} | {pairs[row][1] for row in blank_y}
    shown_ys = [y for row, (_, y) in enumerate(pairs) if row not in blank_y]
    candidates: set[Decimal] = set()
    for row in blank_y:
        candidates.update(_wrong_ys(operation, number, pairs, row, shown_ys))
    for row in blank_x:
        candidates.update(_wrong_xs(operation, number, pairs[row]))
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    wrong = sorted(
        value
        for value in candidates
        if 0 < value <= ceiling and _fits(value, limits.places) and value not in right
    )
    drawn = random.sample(wrong, min(random.choice(WRONG_IN_BANK), len(wrong)))
    return tuple(sorted(right | set(drawn)))


def _wrong_ys(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    row: int,
    shown_ys: Sequence[Decimal],
) -> list[Decimal]:
    """
    Return the y-values mistakes make for the pair at ``row``: the inverse operation, x - a or
    x / a; the other operation, ax for x + a and x + a for ax; counting on, the pair before's y
    plus a; a slip of one step, (x + 1)a and (x - 1)a, or y + 1 and y - 1; x copied; another
    y shown; and for a decimal a, the decimal point slipped, 10y and y / 10.
    """
    x, y = pairs[row]
    if operation is Operation.MULTIPLY:
        wrong = [x / number, x + number, y + number, y - number]
    else:
        wrong = [x - number, x * number, y + 1, y - 1]
    if row > 0:
        wrong.append(pairs[row - 1][1] + number)
    wrong.append(x)
    wrong.extend(shown_ys)
    if number % 1 != 0:
        wrong.extend((y * 10, y / 10))
    return wrong


def _wrong_xs(
    operation: Operation, number: Decimal, pair: tuple[Decimal, Decimal]
) -> list[Decimal]:
    """
    Return the x-values mistakes make for ``pair``, its y shown: the rule applied to y, y + a
    or ay; the other operation undone, y / a for x + a and y - a for ax; a slip of one, x + 1
    and x - 1; and y copied.
    """
    x, y = pair
    if operation is Operation.MULTIPLY:
        return [y * number, y - number, x + 1, x - 1, y]
    return [y + number, y / number, x + 1, x - 1, y]


def _fits(value: Decimal, places: int) -> bool:
    """Return whether ``value`` has at most ``places`` decimal places."""
    return value.scaleb(places) % 1 == 0


def _spread[Kind](kinds: Sequence[Kind], count: int) -> list[Kind]:
    """Return ``count`` of ``kinds``, shared as evenly as can be, shuffled."""
    spread = [kinds[index % len(kinds)] for index in range(count)]
    if len(kinds) > 1:
        random.shuffle(spread)
    return spread
