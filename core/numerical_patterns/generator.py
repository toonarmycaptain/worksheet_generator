"""
Generate numerical patterns questions: tables of number pairs made by a rule, y = x + a,
y = x - a, y = ax or y = x / a, to complete or to choose, and graphs of its points, to plot or
to choose.
"""

import random
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from functools import lru_cache
from itertools import combinations, pairwise, product
from math import ceil, gcd

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns.data import (
    ADDITIVE_OPERATIONS,
    DECREASING_OPERATIONS,
    GRAPH_GIVENS,
    Blanks,
    NumberPairs,
    PatternGraphQuestion,
    PatternGraphQuestionData,
    PatternTableQuestion,
    PatternTableQuestionData,
    QuadrantGrid,
    Rule,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.dealing import deal_evenly, with_most
from core.numerical_patterns.representation import missing_numbers
from core.question import NONE_OF_THESE, FreeResponse, MultipleChoice, Question, multiple_choice
from core.table_contexts import CONTEXTS, TableContext

DEFAULT_LARGEST_NUMBER = 100
DEFAULT_LARGEST_ADDEND = 25
DEFAULT_LARGEST_FACTOR = 12
# Grade 5 writes decimals to hundredths, and divides by whole numbers only
DEFAULT_PLACES = 2
DEFAULT_DECIMAL_DIVISORS = False

OPERATIONS = (Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE)
RULE_PLACES = (0, 1, 2)  # the decimal places of a rule's number: whole, tenths, hundredths
ROWS = (3, 4, 4, 4, 5)  # a table's pairs, drawn from these: four most often
MOST_ROWS = max(ROWS)
# A hundredths rule number's last digit unless any is asked for: 0.25, 2.05, as exams use;
# 4.01 and 0.66 only on request
ROUND_HUNDREDTH = 5
# y = 1x and y = x / 1 are no pattern
LOWEST_WHOLE_RULE = {
    Operation.ADD: 1,
    Operation.SUBTRACT: 1,
    Operation.MULTIPLY: 2,
    Operation.DIVIDE: 2,
}
# The lowest smaller quantity: x under y = x + a and y = ax, y under y = x - a and y = x / a, as
# their tables are their inverses' read backwards; 0 and 1 under y = ax show little
LOWEST_X = {Operation.ADD: 0, Operation.SUBTRACT: 0, Operation.MULTIPLY: 2, Operation.DIVIDE: 2}
# of y = ax and y = x / a tables, those whose smaller quantity may be 1, its pair showing a
ONE_SHARE = 1 / 6
EVEN_SHARE = 0.5  # of tables, those whose x-values are evenly spaced
# of tables to choose, as an evenly spaced right table stands out beside wrong ones that go
# wrong after the first pair
CHOICE_EVEN_SHARE = 0.35
EVEN_GAPS = range(1, 6)  # the whole steps between evenly spaced x-values
FEWEST_BLANK_PAIRS = 2  # in a table to complete; at least one pair stays whole
# in a table to complete naming its rule's kind, the pairs left whole, so the kind and either
# pair give the rule
KIND_WHOLE_PAIRS = 2
WRONG_IN_BANK = (3, 4)  # a bank's numbers from mistakes, with even chance
WRONG_OVERSHOOT = Decimal("1.25")  # a bank's wrong numbers reach this times the largest number
# Of banks, those whose wrong numbers may repeat a number shown in the table, as a student who
# doesn't know copies one; the rest leave them out, as crossing them off needs no maths
SHOWN_IN_BANK_SHARE = 0.2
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
# its wrong graphs fit the same grid; a divisor is whole
GRAPH_RULE_UNITS = {
    Operation.ADD: Decimal("0.5"),
    Operation.SUBTRACT: Decimal("0.5"),
    Operation.MULTIPLY: Decimal("0.25"),
    Operation.DIVIDE: Decimal(1),
}
GRAPH_NUMBERS_CACHED = 64  # searches for graphed rules kept, the latest first

_INVERSES = {
    Operation.ADD: Operation.SUBTRACT,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.DIVIDE,
    Operation.DIVIDE: Operation.MULTIPLY,
}
# The other kind's operation a student mistakes the rule's for: the one in the same direction,
# as grade 3 pairs them; or, where its numbers don't fit, the opposite direction's
_OTHERS = {
    Operation.ADD: Operation.MULTIPLY,
    Operation.SUBTRACT: Operation.DIVIDE,
    Operation.MULTIPLY: Operation.ADD,
    Operation.DIVIDE: Operation.SUBTRACT,
}
_OPPOSITES = {Operation.SUBTRACT: Operation.MULTIPLY, Operation.DIVIDE: Operation.ADD}
# the columns, 0 for x and 1 for y, a kind of blank leaves a number out of
_BLANK_COLUMNS = {Blanks.X: (0,), Blanks.Y: (1,), Blanks.X_AND_Y: (0, 1), Blanks.EVERY_Y: ()}
# A number a table can leave out: its rule's operation and decimal places, and number; its pair;
# and its column in it, 0 for x and 1 for y
type _Cell = tuple[tuple[Operation, int], Decimal, tuple[Decimal, Decimal], int]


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
    suffice for as many questions as ``given``'s graph ways take, shared evenly, the first ways
    taking any left over. Counting stops at ``most``, as the numbers can run to millions under
    large limits.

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
    leave out, as ``_missing_cells`` finds them.
    """
    found: set[Decimal] = set()
    for _, _, pair, column in _missing_cells(kinds, numbers, blanks, decimal_x, limits):
        found.add(pair[column])
        if len(found) >= most:
            return most
    return len(found)


def _missing_cells(
    kinds: Sequence[tuple[Operation, int]],
    numbers: Mapping[tuple[Operation, int], Sequence[Decimal]] | None,
    blanks: Sequence[Blanks],
    decimal_x: bool,
    limits: _Limits,
) -> Iterator[_Cell]:
    """
    Yield each number a table with one number left out can leave out, once for each cell it can
    stand in: each x and y of a rule of ``kinds``, its number from ``numbers`` for its kind, or
    with ``None`` any ``_rule_count`` counts, x as ``_pairs`` may draw it, in the columns
    ``blanks`` allows; y only, under a rule that multiplies by a decimal, as ``_question`` has
    it without decimal divisors.
    """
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
            # 1 under y = ax and y = x / a, as _pairs may start there
            lowest = min(LOWEST_X[operation], 1)
            low, high = _x_units(operation, number, lowest, scale, limits)
            skip = _skip(operation, number, x_places)
            for index in range(_x_count(low, high, skip)):
                pair = _pair_at(operation, number, _nth_x(low, index, skip), x_places)
                for column in columns:
                    yield kind, number, pair, column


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
    fraction_bars: Sequence[bool] = (False,),
    kind_named: bool = False,
    used: set[Decimal] | None = None,
    dealt: Sequence[tuple[RuleGiven, Operation, TableForm]] | None = None,
) -> list[PatternTableQuestion]:
    """
    Generate ``count`` tables to complete, or to choose with ``multiple_choice``, each made by
    a rule, y = x ``operation`` a: y = x + a, y = x - a, y = ax or y = x / a. A table of
    y = x - a or y = x / a is its inverse's read backwards, y from ``LOWEST_X`` and x the
    larger, so no number is negative.

    Each question draws its rule's operation and the decimal places of its number, a, at random
    from the pairs of ``operations`` and ``rule_places`` that ``_rule_kinds`` allows, then a
    from those ``_rule_count`` counts. A decimal a has a non-zero last digit, so 0.25 counts as
    hundredths and 1.5 as tenths; a hundredths a ends in ``ROUND_HUNDREDTH`` (0.25, 2.05), or
    with ``any_hundredths`` in any digit (4.01). Its table has 3 to 5 pairs, as ``_pairs`` draws
    them, every x and y at most ``largest_number``. With ``decimal_x``, every x is a decimal, to
    as many places as ``places`` leaves beside a; else every x is whole. No number has more
    than ``places`` decimal places.

    ``given``, ``blanks`` and ``forms`` are shared evenly among the questions, as
    ``deal_evenly`` deals them, any left over at random; a table that names its kind in a story,
    whose headings alone name the story's quantities, never takes ``TableForm.LISTS``. With
    ``dealt``, each question takes its way of giving the rule, its operation and its form from
    there instead, as a sheet deals them over more than one type. A question given as
    ``RuleGiven.STORY`` or ``RuleGiven.STORY_GRAPH`` takes the next context from a shuffled deck
    of its operation's contexts that fits its numbers, as ``_next_context`` describes, so no
    context repeats on a sheet until all of them have been used. A question giving its rule as a
    graph, one of ``GRAPH_GIVENS``, draws its rule from those ``_graph_numbers`` keeps, and
    shows a graph of it as ``_given_graph`` draws one. Each table leaves out numbers as
    ``_blank_cells`` describes. With ``number_bank``, each has a bank of the numbers left out
    and numbers from mistakes, as ``_bank`` makes it. A table to choose leaves nothing out, has
    no bank, and ignores ``blanks``; its choices are as ``_choice_numbers`` describes.

    Without ``decimal_divisors``, a grade rule, a table whose rule multiplies by a decimal
    leaves out y-values only, as finding its x would divide by a decimal. Lifting it needs
    nothing else. A divisor, a under y = x / a, is whole whatever ``decimal_divisors`` says:
    with whole x, a decimal divisor would need room counted per divisor, every y a multiple of
    10**p / gcd(10**p, a's digits) for a's p places.

    A division rule's equation is written with a fraction bar or not as drawn from
    ``fraction_bars``, with even chance: ``(False, True)`` mixes them.

    With ``kind_named``, each table to complete names its rule's kind instead of giving the
    rule, ``given`` holding only ``RuleGiven.EQUATION``, for a table headed x and y, and
    ``RuleGiven.STORY``, for a story's table; it leaves at least ``KIND_WHOLE_PAIRS`` pairs
    whole, so has at least ``FEWEST_BLANK_PAIRS`` more, ``Blanks.EVERY_Y`` doesn't apply, and
    its bank holds a number from the other kind's rule too, as ``_bank`` describes.

    With ``distinct_answers``, as the self-check tiles case needs, each table leaves out one
    number, has no bank, and no two questions leave out the same number, nor one in ``used``,
    which gains each number left out, so another generator's tiles can share it;
    ``Blanks.EVERY_Y`` doesn't apply. Where ``DISTINCT_TRIES`` draws of a question find no new
    number, it leaves out one drawn from those left, in any column ``blanks`` allows, and then
    of any rule, if its own has none, so these may be shared less evenly. No more questions give
    their rule as a graph than graphed rules have numbers for, where ``given`` has another way.
    So it makes as many questions as ``count_possible_answers`` counts, if ``used`` starts
    empty.

    Raises ``ValueError`` if ``operations``, ``rule_places``, ``given`` or ``fraction_bars`` is
    empty; if ``blanks`` is empty for tables to complete, or holds only ``Blanks.EVERY_Y`` with
    ``distinct_answers`` or ``kind_named``; if ``kind_named`` is asked of tables to choose or
    with a rule given as a graph; if ``forms`` is empty, or with ``kind_named`` and
    ``RuleGiven.STORY`` holds only ``TableForm.LISTS``; if ``distinct_answers`` is asked of
    tables to choose; if a place in
    ``rule_places`` is past ``places``; if the limits leave no rule, as ``_rule_kinds``
    describes, or no tables to choose, as ``_choice_numbers`` does; if ``given`` holds one of
    ``GRAPH_GIVENS`` and no rule of the kinds left has points on a grid; or if
    ``distinct_answers`` has no new number left for a question to leave out.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not given:
        raise ValueError("At least one way to give the rule is needed.")
    if not fraction_bars:
        raise ValueError("At least one way to write division is needed.")
    if multiple_choice and distinct_answers:
        raise ValueError("Different answers are for tables to complete, not to choose.")
    if kind_named and (multiple_choice or GRAPH_GIVENS.intersection(given)):
        raise ValueError("A table naming its kind is to complete, shown alone or in a story.")
    if distinct_answers or kind_named:
        blanks = [kind for kind in blanks if kind is not Blanks.EVERY_Y]
    if kind_named and not blanks:
        raise ValueError("Tables naming a kind need missing numbers other than every y-value.")
    if multiple_choice:
        blanks = blanks or (Blanks.Y,)  # unused: a table to choose leaves nothing out
    if not blanks:
        raise ValueError("At least one kind of blank leaving out one number is needed.")
    if not forms:
        raise ValueError("At least one way to set out a table is needed.")
    if kind_named and RuleGiven.STORY in given and set(forms) == {TableForm.LISTS}:
        raise ValueError("A story's table naming its kind is set out down or across.")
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
    blank_kinds = deal_evenly([blanks] * count)
    if dealt is None:
        graphed = None
        if distinct_answers and graph_numbers:
            graphed = _missing_count(graph_kinds, graph_numbers, blanks, decimal_x, limits, count)
        givens = deal_evenly(with_most(count, given, GRAPH_GIVENS, graphed))
        # a mapping diagram's headings, List X and List Y, would drop the story's quantities
        row_forms = [form for form in forms if form is not TableForm.LISTS]
        table_forms = deal_evenly(
            [row_forms if kind_named and each is RuleGiven.STORY else forms for each in givens]
        )
        own_kinds = [graph_kinds if each in GRAPH_GIVENS else kinds for each in givens]
    else:
        givens = [each for each, _, _ in dealt]
        table_forms = [form for _, _, form in dealt]
        own_kinds = [[kind for kind in kinds if kind[0] is operation] for _, operation, _ in dealt]
    decks: dict[Operation, list[TableContext]] = {}
    used = set() if used is None else used
    made: dict[int, PatternTableQuestion] = {}
    # With distinct answers, the questions giving their rule as a graph are made first: their
    # rules are fewer, so the others' numbers left out don't use up theirs.
    order = sorted(range(count), key=lambda index: givens[index] not in GRAPH_GIVENS)
    for index in order if distinct_answers else range(count):
        graph_given = givens[index] in GRAPH_GIVENS
        # Without distinct answers the first question is kept. With them, opt-in, a question is
        # drawn again until its number left out is new. Small limits can have no more such
        # numbers than questions, so the last try, after DISTINCT_TRIES, starts from one of those
        # left, which always ends it.
        for attempt in range(DISTINCT_TRIES + 1):
            kind = random.choice(own_kinds[index])
            rule_numbers = graph_numbers[kind] if graph_given else None
            cell: _Cell | None = None
            if attempt == DISTINCT_TRIES:
                cell = _unused_cell(
                    [own_kinds[index], graph_kinds if graph_given else kinds],
                    graph_numbers if graph_given else None,
                    [[blank_kinds[index]], blanks],
                    used,
                    decimal_x,
                    limits,
                )
                if cell is None:
                    raise ValueError(
                        f"Cannot make {count} questions with different answers within these limits."
                    )
                kind, rule_numbers = cell[0], (cell[1],)
            question = _question(
                kind,
                rule_numbers,
                givens[index],
                blank_kinds[index],
                table_forms[index],
                decks,
                limits,
                decimal_x=decimal_x,
                number_bank=number_bank and not distinct_answers,
                one_blank=distinct_answers,
                multiple_choice=multiple_choice,
                kind_named=kind_named,
                fraction_bar=random.choice(fraction_bars),
            )
            if cell is not None:
                question = _leaving_out(question, *cell[2:])
            missing = missing_numbers(question.data)
            if not distinct_answers or missing[0] not in used:
                break
        if distinct_answers:
            used.add(missing[0])
        made[index] = question
    return [made[index] for index in range(count)]


def _unused_cell(
    kinds_in_turn: Sequence[Sequence[tuple[Operation, int]]],
    numbers: Mapping[tuple[Operation, int], Sequence[Decimal]] | None,
    blanks_in_turn: Sequence[Sequence[Blanks]],
    used: set[Decimal],
    decimal_x: bool,
    limits: _Limits,
) -> _Cell | None:
    """
    Return a number not in ``used`` that a table can leave out, drawn at random from those
    ``_missing_cells`` finds under the first of ``kinds_in_turn``, in a column the first of
    ``blanks_in_turn`` allows, to have one, or ``None`` if none has.
    """
    for kinds, blanks in product(kinds_in_turn, blanks_in_turn):
        cells = _missing_cells(kinds, numbers, blanks, decimal_x, limits)
        if unused := [cell for cell in cells if cell[2][cell[3]] not in used]:
            return random.choice(unused)
    return None


def _leaving_out(
    question: PatternTableQuestion, pair: tuple[Decimal, Decimal], column: int
) -> PatternTableQuestion:
    """
    Return ``question``, a table to complete, leaving out only ``pair``'s x, ``column`` 0, or its
    y, 1. ``pair`` follows the table's rule; where the table doesn't hold it, it takes the place
    of a pair drawn at random.
    """
    pairs = question.data.answer
    if pair not in pairs:
        row = random.randrange(len(pairs))
        pairs = tuple(sorted((*pairs[:row], pair, *pairs[row + 1 :])))
    blank = (pairs.index(pair),)
    blank_x, blank_y = (blank, ()) if column == 0 else ((), blank)
    data = replace(question.data, answer=pairs, blank_x=blank_x, blank_y=blank_y)
    return replace(question, data=data)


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
    fraction_bars: Sequence[bool] = (False,),
) -> list[PatternGraphQuestion]:
    """
    Generate ``count`` blank grids to plot ``PLOT_POINTS`` points of a rule on, or graphs to
    choose with ``multiple_choice``, each rule y = x ``operation`` a, as
    ``generate_pattern_table_questions`` has them.

    Each question draws its rule's operation and the decimal places of its number, a, from the
    pairs of ``operations`` and ``rule_places`` with a rule ``_graph_numbers`` keeps, then for a
    graph to choose its number of points from ``GRAPH_POINTS``, with even chance among those
    some kept rule has, then a from those rules. A kept a is a multiple of ``GRAPH_RULE_UNITS``
    (y = x + 4.5, y = 0.75x) with enough points on a grid ``_grid_points`` fits, every
    coordinate on a gridline or halfway between two, x whole: so a hundredths a under y = x + a
    or y = x - a is never kept, nor under y = ax unless it ends in 5. A graph to choose has
    three wrong graphs as ``_graph_choices`` makes them. ``given`` is shared evenly among the
    questions, any left over at random, but for ``GRAPH_GIVENS``, which a graph answering the
    question would give away; contexts are drawn as for tables, and a division rule's fraction
    bar from ``fraction_bars``.

    Raises ``ValueError`` if ``operations``, ``rule_places``, ``given`` or ``fraction_bars`` is
    empty, or ``given`` holds only ``GRAPH_GIVENS``; if a place in ``rule_places`` is past
    ``places``; if
    no rule of ``operations`` and ``rule_places`` is kept within the limits; or if
    ``_graph_choices`` finds no wrong graphs.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not given:
        raise ValueError("At least one way to give the rule is needed.")
    if not fraction_bars:
        raise ValueError("At least one way to write division is needed.")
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
    givens = deal_evenly([given] * count)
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
                fraction_bar=random.choice(fraction_bars),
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
    fraction_bar: bool = False,
) -> PatternGraphQuestion:
    """
    Return points to plot, or a graph to choose with ``multiple_choice``, of a rule of
    ``kind``, its operation and decimal places, with a number from ``numbers``, which
    ``_graph_numbers`` keeps for ``points`` points. Points to plot take one at random, and
    their answer is the first ``points`` of its points on the grid ``_grid_points`` fits, on a
    grid ``_fitted_grid`` fits to them. A division rule's equation has a fraction bar with
    ``fraction_bar``.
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
            smaller_decimals=operation in ADDITIVE_OPERATIONS and number % 1 != 0,
            larger_decimals=rule_place > 0,
        )
        texts = (context.title, context.rule, context.smaller_noun, context.larger_noun)
        name = random.choice(NAMES) if any("{name}" in text for text in texts) else None
    data = PatternGraphQuestionData(
        operation,
        number,
        answer,
        grid,
        given,
        context,
        name,
        fraction_bar=fraction_bar and operation is Operation.DIVIDE,
    )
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
    y: every point with a whole x, its smaller quantity (x, or y under y = x - a and y = x / a)
    from ``LOWEST_X``, y from 0 and whole under y = x / a, x and y at most the largest number
    and within ``MOST_GRID_LINES`` gridlines, each on a gridline or halfway between two. Returns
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
        points: list[tuple[Decimal, Decimal]] = []
        for whole in range(0, min(largest, MOST_GRID_LINES * x_step) + 1, x_gap):
            x = Decimal(whole)
            y = _apply(operation, number, x)
            smaller = y if operation in DECREASING_OPERATIONS else x
            if (
                0 <= y <= largest
                and smaller >= LOWEST_X[operation]
                and (operation is not Operation.DIVIDE or y % 1 == 0)
            ):
                points.append((x, y))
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
    ``decimal_x``, only pairs that ``_has_decimal_x`` keeps.

    Raises ``ValueError`` if ``operations`` holds only ``Operation.DIVIDE`` and
    ``rule_places`` no 0, as divisors are whole; or if no pair is left.
    """
    if set(operations) == {Operation.DIVIDE} and 0 not in rule_places:
        raise ValueError("Divide rules use whole numbers: tick Whole numbers, or another rule.")
    kinds = [
        (operation, rule_place)
        for operation in dict.fromkeys(operations)
        for rule_place in dict.fromkeys(rule_places)
        if _rule_count(operation, rule_place, limits) > 0
        and (not decimal_x or _has_decimal_x(operation, rule_place, limits))
    ]
    if not kinds:
        raise ValueError(
            "No rule fits these limits: raise the largest number, or allow more kinds of rule"
            + (" or whole x-values." if decimal_x else ".")
        )
    return kinds


def _has_decimal_x(operation: Operation, rule_place: int, limits: _Limits) -> bool:
    """
    Return whether a rule of ``operation`` with ``rule_place`` decimal places leaves room for x
    with places of its own: ``_x_places`` gives some, and under y = x / a, every divisor is
    below 10 to the power of those places, so some y with those places makes x = ay a decimal.
    On the page, with hundredths and factors to 99, it always is.
    """
    x_places = _x_places(operation, rule_place, limits)
    if x_places == 0:
        return False
    return operation is not Operation.DIVIDE or _highest_rule(operation, 0, limits) < 10**x_places


def _highest_rule(operation: Operation, rule_place: int, limits: _Limits) -> int:
    """
    Return the highest rule number, a, with ``rule_place`` decimal places, counted in units of
    that place, so 0.25 is 25. A table needs room for ``MOST_ROWS`` values of its smaller
    quantity from ``LOWEST_X`` with every x and y at most the largest number, so y = ax and
    y = x / a have no rule below a largest number of 6; past that, y = x + a and y = x - a have
    a up to the largest addend, and y = ax and y = x / a up to the largest factor. A decimal a
    stays below a whole cap, as ``_rule_count`` counts no number ending in 0.
    """
    scale: int = 10**rule_place
    largest = limits.largest_number
    if operation in ADDITIVE_OPERATIONS:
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
    ``limits.any_hundredths``. A divisor is whole, so y = x / a has no decimal rule.
    """
    if operation is Operation.DIVIDE and rule_place > 0:
        return 0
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
    """
    Return the decimal places the value ``_pairs`` draws can have beside a rule number with
    ``rule_place``: x's, as under y = ax their product has both's places; or under y = x / a,
    y's, x = ay having at most as many, a being whole.
    """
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
    kind_named: bool = False,
    fraction_bar: bool = False,
) -> PatternTableQuestion:
    """
    Return a table to complete, or to choose with ``multiple_choice``, of a rule of ``kind``,
    its operation and decimal places, its number drawn from ``numbers``, or with ``None`` as
    ``_rule_number`` draws it, its pairs set out in ``form``. With ``kind_named``, a table to
    complete names its rule's kind and keeps ``KIND_WHOLE_PAIRS`` pairs whole, its rows drawn
    from those of ``ROWS`` with room for them beside ``FEWEST_BLANK_PAIRS`` blanks unless it
    leaves out one number. A division rule's equation has a fraction bar with ``fraction_bar``.
    """
    fraction_bar = fraction_bar and kind[0] is Operation.DIVIDE
    whole = KIND_WHOLE_PAIRS if kind_named else 1
    rows = ROWS if one_blank else [each for each in ROWS if each >= FEWEST_BLANK_PAIRS + whole]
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
        pairs = _pairs(operation, number, x_places, random.choice(rows), limits)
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
            smaller_decimals=decimal_x or (decimal_rule and operation in ADDITIVE_OPERATIONS),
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
            fraction_bar=fraction_bar,
        )
        return Question(data, choices)
    if operation is Operation.MULTIPLY and rule_place > 0 and not limits.decimal_divisors:
        blanks = Blanks.Y if blanks in (Blanks.X, Blanks.X_AND_Y) else blanks
    blank_x, blank_y = _blank_cells(blanks, len(pairs), one_blank, whole)
    bank: tuple[Decimal, ...] = ()
    if number_bank:
        bank = _bank(operation, number, pairs, blank_x, blank_y, limits, kind_named)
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
        kind_named=kind_named,
        fraction_bar=fraction_bar,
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
    lowest: int | None = None,
) -> NumberPairs:
    """
    Return a table's pairs under the rule: ``rows`` of them, x increasing, its smaller quantity
    (x, or y under y = x - a and y = x / a) from ``lowest``, or with ``None`` from ``LOWEST_X``,
    or with chance ``ONE_SHARE`` from 1 under y = ax and y = x / a. The value drawn is x, or y
    under y = x / a, so every quotient is whole with whole x. With chance ``even_share`` the
    values drawn are evenly spaced, a whole step from ``EVEN_GAPS`` apart, where the limits leave
    room; else they are a sample of those the limits allow. With ``x_places``, every x is a
    decimal, the value drawn having up to that many places; else every x is whole.
    """
    scale: int = 10**x_places
    skip = _skip(operation, number, x_places)
    if lowest is None:
        lowest = LOWEST_X[operation]
        if operation in (Operation.MULTIPLY, Operation.DIVIDE) and random.random() < ONE_SHARE:
            lowest = 1
    low, high = _x_units(operation, number, lowest, scale, limits)
    gaps = [
        gap * scale for gap in EVEN_GAPS if _x_count(low, high - (rows - 1) * gap * scale, skip) > 0
    ]
    if gaps and random.random() < even_share:
        gap = random.choice(gaps)
        last_start = high - (rows - 1) * gap
        start = _nth_x(low, random.randrange(_x_count(low, last_start, skip)), skip)
        units = [start + row * gap for row in range(rows)]
    else:
        drawn = sorted(random.sample(range(_x_count(low, high, skip)), rows))
        units = [_nth_x(low, index, skip) for index in drawn]
    return tuple(_pair_at(operation, number, unit, x_places) for unit in units)


def _pair_at(
    operation: Operation, number: Decimal, unit: int, x_places: int
) -> tuple[Decimal, Decimal]:
    """
    Return the pair whose value ``_pairs`` draws is ``unit`` in units of 1 / 10**``x_places``:
    that value is x, or y under y = x / a, x then being ay.
    """
    value = Decimal(unit).scaleb(-x_places)
    if operation is Operation.DIVIDE:
        return value * number, value
    return value, _apply(operation, number, value)


def _x_units(
    operation: Operation, number: Decimal, lowest: int, scale: int, limits: _Limits
) -> tuple[int, int]:
    """
    Return the lowest and highest value ``_pairs`` draws for the rule, x ``operation``
    ``number``, in units of 1 / ``scale``: x, from where the smaller quantity is ``lowest``
    (x, or y under y = x - a) to the highest whose x and y are at most the largest number; or
    under y = x / a, y, from ``lowest`` to the highest whose x is.
    """
    largest = Decimal(limits.largest_number)
    match operation:
        case Operation.ADD:
            low, high = Decimal(lowest), largest - number
        case Operation.SUBTRACT:
            low, high = number + lowest, largest
        case Operation.MULTIPLY:
            low, high = Decimal(lowest), min(largest, largest / number)
        case Operation.DIVIDE:
            low, high = Decimal(lowest), largest / number
    return (
        int((low * scale).to_integral_value(rounding=ROUND_CEILING)),
        int((high * scale).to_integral_value(rounding=ROUND_FLOOR)),
    )


def _skip(operation: Operation, number: Decimal, x_places: int) -> int:
    """
    Return the step whose multiples ``_x_count`` skips among the values ``_pairs`` draws, in
    units of 1 / 10**``x_places``, so every x is a decimal: 1, skipping none, for whole x; under
    y = x / a, whose value drawn is y, 10**``x_places`` / gcd(a, 10**``x_places``), the y-values
    whose x = ay is whole; else 10**``x_places``, the whole x-values. ``_has_decimal_x`` keeps
    every divisor below 10**``x_places``, so the first is never 1 with ``x_places``.
    """
    if x_places == 0:
        return 1
    scale: int = 10**x_places
    if operation is Operation.DIVIDE:
        return scale // gcd(int(number), scale)
    return scale


def _x_count(low: int, high: int, skip: int) -> int:
    """
    Return how many values lie from ``low`` to ``high``, both counted in units, that aren't
    multiples of ``skip``; with ``skip`` 1, every one.
    """
    if high < low:
        return 0
    if skip == 1:
        return high - low + 1
    return _non_multiples(high, skip) - _non_multiples(low - 1, skip)


def _nth_x(low: int, index: int, skip: int) -> int:
    """Return the value at ``index`` among those ``_x_count`` counts from ``low``."""
    if skip == 1:
        return low + index
    return _nth_non_multiple(_non_multiples(low - 1, skip) + index, skip)


def _non_multiples(number: int, scale: int) -> int:
    """Return how many numbers from 1 to ``number`` aren't multiples of ``scale``, 0 for
    ``number`` 0 or -1."""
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
    first_y = pairs[0][1]
    other = _rule_table(_OTHERS[operation], number, xs, first_y, shared)
    if operation in _OPPOSITES and not _fits_wrong(other, pairs, shared, places, limits):
        other = _rule_table(_OPPOSITES[operation], number, xs, first_y, shared)
    kinds = {
        "inverse": [_rule_table(_INVERSES[operation], number, xs, first_y, shared)],
        "other operation": [other],
        "nearby number": [
            _rule_table(operation, nearby, xs, first_y, shared)
            for nearby in _nearby_numbers(number)
        ],
        "decimal place": [
            _rule_table(operation, slip, xs, first_y, shared)
            for slip in _decimal_place_slips(number)
        ],
    }
    if shared:
        kinds["count on"] = [tuple((x, first_y + row * number) for row, x in enumerate(xs))]
    else:
        kinds["swapped"] = [_swapped(pairs)]
        if operation in (Operation.ADD, Operation.MULTIPLY):  # as exams show it
            kinds["row count"] = [tuple((x, (row + 1) * number) for row, x in enumerate(xs))]
    weighted: list[tuple[float, NumberPairs]] = []
    for kind, tables in kinds.items():
        kept = [table for table in tables if _fits_wrong(table, pairs, shared, places, limits)]
        weighted += [(KIND_WEIGHTS[kind] / len(kept), table) for table in kept]
    return weighted


def _rule_table(
    operation: Operation, number: Decimal, xs: Sequence[Decimal], first_y: Decimal, shared: int
) -> NumberPairs:
    """Return the table the rule, x ``operation`` ``number``, makes of ``xs``, its first y
    ``first_y`` with ``shared`` 1."""
    return tuple(
        (x, first_y if shared and row == 0 else _apply(operation, number, x))
        for row, x in enumerate(xs)
    )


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


def _weighted_order[Item: Hashable](weighted: Sequence[tuple[float, Item]]) -> list[Item]:
    """
    Return the items of ``weighted`` in a random order where each comes first in proportion
    to its weight, each item once.
    """
    ordered = sorted(weighted, key=lambda each: random.random() ** (1 / each[0]), reverse=True)
    return list(dict.fromkeys(item for _, item in ordered))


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
    shuffled, when none is left. So a table of decimal y-values never counts socks. Under
    y = x - a and y = x / a, the deck is their inverse's, x being the larger quantity, so
    y = x + a and y = x - a share one.

    Raises ``ValueError`` if no context of the operation fits.
    """
    forward = _INVERSES[operation] if operation in DECREASING_OPERATIONS else operation
    deck = decks.setdefault(forward, [])
    for _ in range(2):
        for index, context in enumerate(deck):
            if (context.smaller_decimals or not smaller_decimals) and (
                context.larger_decimals or not larger_decimals
            ):
                return deck.pop(index)
        deck[:] = CONTEXTS[forward]
        random.shuffle(deck)
    raise ValueError(f"No {forward.name.lower()} context has these decimals.")


def _blank_cells(
    blanks: Blanks, rows: int, one_blank: bool, whole: int = 1
) -> tuple[tuple[int, ...], ...]:
    """
    Return the indexes of the pairs whose x, then whose y, is left out: every y with
    ``Blanks.EVERY_Y``; else, with ``one_blank``, one number, in a column ``blanks`` allows;
    else ``FEWEST_BLANK_PAIRS`` to all but ``whole`` of the pairs, each losing its x or its y
    as ``blanks`` says, with ``Blanks.X_AND_Y`` at least one of each.
    """
    if blanks is Blanks.EVERY_Y:
        return (), tuple(range(rows))
    if one_blank:
        row = random.randrange(rows)
        columns = (Blanks.X, Blanks.Y) if blanks is Blanks.X_AND_Y else (blanks,)
        return ((row,), ()) if random.choice(columns) is Blanks.X else ((), (row,))
    chosen = random.sample(range(rows), random.randint(FEWEST_BLANK_PAIRS, rows - whole))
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
    kind_named: bool = False,
) -> tuple[Decimal, ...]:
    """
    Return the bank for a table: each number left out once, and ``WRONG_IN_BANK`` numbers drawn
    from those mistakes make, or as many as there are, all in ascending order. The mistakes are
    those ``_wrong_ys`` and ``_wrong_xs`` list; each wrong number is above 0, has at most the
    places allowed, is at most ``WRONG_OVERSHOOT`` times the largest number, and isn't a number
    left out. Numbers shown in the table are drawn only once the others run out, except with
    chance ``SHOWN_IN_BANK_SHARE``, when every number is drawn alike. With ``kind_named``, the
    mistakes also take the other kind's rule from a whole pair, as ``_one_pair_rules`` finds
    them, applied to each x left out, undone, and each y; if one survives and none was drawn,
    one replaces the first drawn, or joins those of a bank short of the fewest: one not shown in
    the table where there is one, unless every number is drawn alike.

    A bank still short of the fewest ``WRONG_IN_BANK`` holds 0 too, where a mistake makes it, as
    1 - 1 does for 2 under y = x + 1, and it isn't left out. No other bank does, or 0 would be
    an obvious wrong number in every one.
    """
    right = {pairs[row][0] for row in blank_x} | {pairs[row][1] for row in blank_y}
    shown = {x for row, (x, _) in enumerate(pairs) if row not in blank_x}
    shown |= {y for row, (_, y) in enumerate(pairs) if row not in blank_y}
    any_shown = random.random() < SHOWN_IN_BANK_SHARE
    shown_ys = [y for row, (_, y) in enumerate(pairs) if row not in blank_y]
    candidates: set[Decimal] = set()
    for row in blank_y:
        candidates.update(_wrong_ys(operation, number, pairs, row, shown_ys, limits.places))
    for row in blank_x:
        candidates.update(_wrong_xs(operation, number, pairs[row]))
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    wrong = sorted(
        value
        for value in candidates
        if 0 < value <= ceiling and _fits(value, limits.places) and value not in right
    )
    count = min(random.choice(WRONG_IN_BANK), len(wrong))
    if any_shown:
        drawn = random.sample(wrong, count)
    else:
        fresh = [value for value in wrong if value not in shown]
        drawn = random.sample(fresh, min(count, len(fresh)))
        repeats = [value for value in wrong if value in shown]
        drawn += random.sample(repeats, count - len(drawn))
    if kind_named:
        whole = tuple(pair for row, pair in enumerate(pairs) if row not in {*blank_x, *blank_y})
        slips: set[Decimal] = set()
        for slip_operation, slip_number in _one_pair_rules(operation, number, whole, limits):
            undone = _INVERSES[slip_operation]
            slips.update(_apply(undone, slip_number, pairs[row][1]) for row in blank_x)
            slips.update(_apply(slip_operation, slip_number, pairs[row][0]) for row in blank_y)
        kept = sorted(
            value
            for value in slips
            if 0 < value <= ceiling and _fits(value, limits.places) and value not in right
        )
        if not any_shown:
            kept = [value for value in kept if value not in shown] or kept
        if kept and not slips.intersection(drawn):
            if len(drawn) >= min(WRONG_IN_BANK):
                drawn.pop(0)
            drawn.append(random.choice(kept))
    if len(drawn) < min(WRONG_IN_BANK) and 0 in candidates - right:
        drawn.append(Decimal(0))
    return tuple(sorted(right | set(drawn)))


def _one_pair_rules(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> list[Rule]:
    """
    Return the rules of the other kind, in the same direction, that each fit one of ``pairs``,
    in its order: under y = x + a, y = (y / x)x for a pair whose y / x is whole or ends in .5,
    as ``_fits_multiplying`` keeps (6 → 24 under y = x + 18 fits y = 4x); under y = x - a,
    y = x / (x / y) for a pair whose x / y is whole and above 1, as divisors are whole (24 → 6
    under y = x - 18 fits y = x / 4); under y = ax, y = x + (y - x) for a pair whose y is above
    its x (6 → 30 under y = 5x fits y = x + 24); under y = x / a, y = x - (x - y) for a pair
    whose y is below its x (30 → 6 under y = x / 5 fits y = x - 24). Each has at most the
    places allowed.
    """
    match operation:
        case Operation.ADD:
            return [
                (Operation.MULTIPLY, y / x) for x, y in pairs if _fits_multiplying(x, y, limits)
            ]
        case Operation.SUBTRACT:
            return [(Operation.DIVIDE, x / y) for x, y in pairs if y > 0 and x > y and x % y == 0]
        case Operation.MULTIPLY:
            return [
                (Operation.ADD, y - x) for x, y in pairs if y > x and _fits(y - x, limits.places)
            ]
        case Operation.DIVIDE:
            return [
                (Operation.SUBTRACT, x - y)
                for x, y in pairs
                if x > y and _fits(x - y, limits.places)
            ]


def _fits_multiplying(x: Decimal, y: Decimal, limits: _Limits) -> bool:
    """
    Return whether y = (y / x)x is a rule a student might read from the one pair: y / x above 1,
    whole or ending in .5, as exams' wrong reasons have them (4, 3, 1.5), with at most the places
    allowed.
    """
    if x <= 0:
        return False
    ratio = y / x
    return ratio > 1 and (ratio * 2) % 1 == 0 and _fits(ratio, limits.places)


def _wrong_ys(
    operation: Operation,
    number: Decimal,
    pairs: NumberPairs,
    row: int,
    shown_ys: Sequence[Decimal],
    places: int,
) -> list[Decimal]:
    """
    Return the y-values mistakes make for the pair at ``row``: the inverse operation applied to
    x; the other operation, as ``_OTHERS`` has it, or where that gives no number above 0 with at
    most ``places`` places, as ``_OPPOSITES`` has it; counting on, the pair before's y plus a; a
    slip of one step, (x + 1)a and (x - 1)a under y = ax, else y + 1 and y - 1; x copied;
    another y shown; and for a decimal a, the decimal point slipped, 10y and y / 10.
    """
    x, y = pairs[row]
    other = _apply(_OTHERS[operation], number, x)
    if operation in _OPPOSITES and not (other > 0 and _fits(other, places)):
        other = _apply(_OPPOSITES[operation], number, x)
    step = number if operation is Operation.MULTIPLY else Decimal(1)
    wrong = [_apply(_INVERSES[operation], number, x), other, y + step, y - step]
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
    Return the x-values mistakes make for ``pair``, its y shown: the rule applied to y, as y + a
    for x + a; the other operation, as ``_OTHERS`` has it, undone, as y / a for x + a; a slip of
    one, x + 1 and x - 1; and y copied.
    """
    x, y = pair
    undone = _INVERSES[_OTHERS[operation]]
    return [_apply(operation, number, y), _apply(undone, number, y), x + 1, x - 1, y]


def _fits(value: Decimal, places: int) -> bool:
    """Return whether ``value`` has at most ``places`` decimal places."""
    return value.scaleb(places) % 1 == 0
