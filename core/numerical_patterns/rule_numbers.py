"""
Generate questions asking for the number in a story's rule, y = x + a, y = x - a, y = ax or
y = x / a: a table, mapping diagram or graph of the story's pairs without the rule, for the
student to find how many cookies there were before any students arrived, or how many socks are in
each package.
"""

import random
from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal
from itertools import combinations, pairwise

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns.data import (
    ADDITIVE_OPERATIONS,
    DECREASING_OPERATIONS,
    GRAPHS_SHOWN,
    STORIES_SHOWN,
    NumberPairs,
    PatternNumberQuestion,
    PatternNumberQuestionData,
    PatternShown,
    QuadrantGrid,
    TableForm,
)
from core.numerical_patterns.dealing import Allowed, Dealt, deal_questions
from core.numerical_patterns.generator import (
    _INVERSES,
    DEFAULT_DECIMAL_DIVISORS,
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_PLACES,
    DISTINCT_TRIES,
    LOWEST_X,
    OPERATIONS,
    ROWS,
    RULE_PLACES,
    WRONG_CHOICES,
    WRONG_OVERSHOOT,
    _decimal_place_slips,
    _fits,
    _graph_numbers,
    _has_decimal_x,
    _Limits,
    _nth_rule,
    _one_pair_rules,
    _pairs,
    _rule_count,
    _rule_kinds,
    _rule_number,
    _skip,
    _swapped,
    _table_places,
    _weighted_order,
    _x_count,
    _x_places,
    _x_units,
)
from core.numerical_patterns.kinds import (
    KIND_GRAPH_POINTS,
    NO_GRAPHED_RULE,
    _named,
    _planted,
    _shown_graph,
    _shuffled,
    _story,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.table_contexts import TableContext

# The lowest smaller quantity shown. One lower would show the answer: 0 students beside 12
# cookies under y = x + 12, or 1 package beside 8 socks under y = 8x
LOWEST_SHOWN = {
    Operation.ADD: 1,
    Operation.SUBTRACT: 1,
    Operation.MULTIPLY: 2,
    Operation.DIVIDE: 2,
}
# How often each mistake _mistaken_numbers makes gives a wrong number, against the others that can
# in the question: those of y = x + a, which are y = x - a's too, and those of y = ax, which are
# y = x / a's. The mistakes that can be below the rule's number weigh most: the first larger
# quantity, two quantities added, and under y = ax the other operation and a change in the larger
# quantity are nearly always above it, and drawn as often would leave it second smallest in most
# questions.
MISTAKE_WEIGHTS: Mapping[Operation, Mapping[str, float]] = {
    Operation.ADD: {
        "copied": 2,
        "one pair": 2,
        "change": 4,
        "counted back": 4,
        "mixed rows": 1,
        "added": 0.5,
        "slip": 1,
    },
    Operation.MULTIPLY: {
        "copied": 2,
        "one pair": 1,
        "change": 4,
        "larger change": 0.5,
        "change divided": 2,
        "mixed rows": 2,
        "slip": 2,
        "decimal point": 1,
    },
}
# The mistakes that give at most one of a question's wrong numbers: two copied numbers would leave
# only two choices the pairs don't show, and two slips would leave the answer between them
SINGLE_MISTAKES = ("copied", "slip", "decimal point")
# Beside a decimal rule number, the most wrong numbers that are whole: the pairs' decimals rule
# whole numbers out at sight
MOST_WHOLE_BESIDE_DECIMAL = 1
# Of the DISTINCT_TRIES draws for a different answer, those under the question's own operation;
# the rest take any, as y = 2x to y = 12x have few whole numbers between them
OWN_OPERATION_TRIES = DISTINCT_TRIES // 2


def generate_rule_number_questions(
    count: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    shown: Sequence[PatternShown] = tuple(PatternShown),
    forms: Sequence[TableForm] = tuple(TableForm),
    multiple_choice: bool = False,
    decimal_x: bool = False,
    any_hundredths: bool = False,
    distinct_answers: bool = False,
    used: set[Decimal] | None = None,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
    decimal_divisors: bool = DEFAULT_DECIMAL_DIVISORS,
    fraction_bars: Sequence[bool] = (False,),
    dealt: Sequence[Dealt] | None = None,
) -> list[PatternNumberQuestion]:
    """
    Generate ``count`` questions that show a story's pairs, x increasing, and ask for the number
    in its rule, to write, or to choose from four with ``multiple_choice``, the wrong ones as
    ``_wrong_numbers`` makes them.

    The rules are as ``generate_pattern_table_questions`` draws them from ``operations``,
    ``rule_places`` and the limits, but each operation left takes an even share of the
    questions. No pair shows the number: the smaller quantity starts at ``LOWEST_SHOWN``. Those
    of ``shown`` in ``STORIES_SHOWN`` are shared evenly among the questions, the others ignored,
    as only a story asks for its number. A story's table has 3 to 5 pairs, as ``_shown_table``
    draws them, set out in one of ``forms``, shared evenly among the tables: a mapping diagram
    too, as the question's text says what each list shows. A story's graph has points as
    ``_shown_graph`` draws them, and is dealt no operation without a rule ``_graph_numbers``
    keeps. ``deal_questions`` deals these, as evenly as ``rule_number_allows`` lets them be, any
    left over at random; with ``dealt``, one for each question, they are dealt already, as a
    sheet deals them over more than one type. The story is the next of its operation's deck that
    fits its numbers, as ``_story`` takes it, told in one of its ``situations``, with even
    chance.

    With ``decimal_x``, a table's x-values are decimals under y = x + a and y = x - a where its
    rule leaves room, else whole. Under y = ax and y = x / a they stay whole without
    ``decimal_divisors``, a grade rule, as finding a would divide by a decimal; lifting it needs
    nothing else. In the answer key, a division rule is written with a fraction bar or not as
    drawn from ``fraction_bars``.

    With ``distinct_answers``, as the self-check tiles case needs, no two questions have the
    same answer, nor one in ``used``, which gains each answer. A question whose operation has no
    new number left takes any operation's, and no more are graphs than graphed rules have
    numbers for, where a table is shown too.

    Raises ``ValueError`` if ``operations``, ``rule_places``, ``shown`` or ``fraction_bars`` is
    empty; if ``shown`` holds none of ``STORIES_SHOWN``; if it holds
    ``PatternShown.STORY_TABLE`` and ``forms`` is empty; if a place in ``rule_places`` is past
    ``places``; if ``distinct_answers`` is asked with ``multiple_choice``; if the limits leave no
    rule, as ``_rule_kinds`` describes; if ``shown`` holds ``PatternShown.STORY_GRAPH`` and no
    rule left has points on a grid; or if ``distinct_answers`` finds no new number in
    ``DISTINCT_TRIES`` draws.
    """
    if multiple_choice and distinct_answers:
        raise ValueError("Different answers are for numbers to write, not to choose.")
    limits = _Limits(
        largest_number, largest_addend, largest_factor, places, decimal_divisors, any_hundredths
    )
    allowed = rule_number_allows(
        operations,
        rule_places,
        shown,
        forms,
        fraction_bars,
        limits,
        decimal_x=decimal_x,
        distinct_answers=distinct_answers,
    )
    if dealt is None:
        (dealt,) = deal_questions([(count, allowed)])
    kinds, graph_numbers = _shown_rules(operations, rule_places, allowed.shown, limits)
    decks: dict[Operation, list[TableContext]] = {}
    used = set() if used is None else used
    made: dict[int, PatternNumberQuestion] = {}
    # With distinct answers, graphs are made first: their rules are fewer, so the tables'
    # answers don't use up theirs.
    order = sorted(range(count), key=lambda each: dealt[each].shown not in GRAPHS_SHOWN)
    for index in order if distinct_answers else range(count):
        graphed = dealt[index].shown in GRAPHS_SHOWN
        operation = dealt[index].operation
        # Without distinct answers the first draw is kept. With them, opt-in, a rule is drawn
        # again until its number is new, and DISTINCT_TRIES ends it if there is none;
        # count_possible_rule_numbers says beforehand how many there are.
        for attempt in range(DISTINCT_TRIES):
            if attempt >= OWN_OPERATION_TRIES:
                operation = random.choice(
                    allowed.graph_operations if graphed else allowed.table_operations
                )
            kind, number = _drawn_rule(operation, kinds, graph_numbers if graphed else None, limits)
            if not distinct_answers or number not in used:
                break
        else:
            raise ValueError(
                f"Cannot make {count} questions with different answers within these limits."
            )
        if distinct_answers:
            used.add(number)
        made[index] = _number_question(
            kind,
            number,
            None if graphed else dealt[index].form,
            decks,
            limits,
            decimal_x=decimal_x,
            multiple_choice=multiple_choice,
            fraction_bar=random.choice(fraction_bars),
        )
    return [made[index] for index in range(count)]


def rule_number_allows(
    operations: Sequence[Operation],
    rule_places: Sequence[int],
    shown: Sequence[PatternShown],
    forms: Sequence[TableForm],
    fraction_bars: Sequence[bool],
    limits: _Limits,
    *,
    decimal_x: bool,
    distinct_answers: bool,
) -> Allowed:
    """
    Return what a question on a rule's number can be dealt with these settings, as
    ``generate_rule_number_questions`` describes them: a story only, and with
    ``distinct_answers``, no more graphs than graphed rules have different numbers.
    ``decimal_x`` changes nothing, as a rule without room for decimal x-values takes whole ones.
    Raises ``ValueError`` as that generator does for these settings.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not shown:
        raise ValueError("At least one way to show the pattern is needed.")
    if not fraction_bars:
        raise ValueError("At least one way to write division is needed.")
    stories = _stories_in(shown)
    if not stories:
        raise ValueError(
            "Finding the rule's number needs a story: tick Table from a story or Graph of a story."
        )
    if PatternShown.STORY_TABLE in stories and not forms:
        raise ValueError("At least one way to set out a table is needed.")
    if any(not 0 <= rule_place <= limits.places for rule_place in rule_places):
        raise ValueError(f"A rule's number has 0 to {limits.places} decimal places.")
    kinds, graph_numbers = _shown_rules(operations, rule_places, stories, limits)
    most_graphs = None
    if distinct_answers:
        most_graphs = len({number for numbers in graph_numbers.values() for number in numbers})
    return Allowed(
        stories,
        [operation for operation, _ in kinds],
        [operation for operation, _ in graph_numbers],
        {PatternShown.STORY_TABLE: forms},
        most_graphs,
    )


def _shown_rules(
    operations: Sequence[Operation],
    rule_places: Sequence[int],
    stories: Sequence[PatternShown],
    limits: _Limits,
) -> tuple[list[tuple[Operation, int]], dict[tuple[Operation, int], tuple[Decimal, ...]]]:
    """
    Return the kinds of rule a story's table can have, as ``_rule_kinds`` finds them, and with
    ``PatternShown.STORY_GRAPH`` in ``stories``, those its graph can, as ``_graphed`` does.

    Raises ``ValueError`` as ``_rule_kinds`` does, or if a graph can have no rule.
    """
    kinds = _rule_kinds(operations, rule_places, False, limits)
    graph_numbers: dict[tuple[Operation, int], tuple[Decimal, ...]] = {}
    if PatternShown.STORY_GRAPH in stories:
        graph_numbers = _graphed(kinds, limits)
        if not graph_numbers:
            raise ValueError(NO_GRAPHED_RULE)
    return kinds, graph_numbers


def count_possible_rule_numbers(
    most: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    shown: Sequence[PatternShown] = tuple(PatternShown),
    any_hundredths: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
) -> int:
    """
    Return how many questions ``generate_rule_number_questions`` can make with
    ``distinct_answers`` and these settings, counting no further than ``most``: each asks for
    one rule's number, no two the same. The numbers are those ``_rule_count`` counts for each
    kind of rule, one number once however many operations take it. A graph takes only those
    ``_graph_numbers`` keeps, so they must also suffice for as many questions as the graph's
    share of ``shown``, shared evenly, the first way taking any left over. Decimal x-values
    change no rule, so they change no count.

    Raises ``ValueError`` as ``generate_rule_number_questions`` does for these settings.
    """
    # its refusals, without drawing a question
    generate_rule_number_questions(
        0,
        operations=operations,
        rule_places=rule_places,
        shown=shown,
        any_hundredths=any_hundredths,
        distinct_answers=True,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_factor=largest_factor,
        places=places,
    )
    limits = _Limits(
        largest_number,
        largest_addend,
        largest_factor,
        places,
        DEFAULT_DECIMAL_DIVISORS,
        any_hundredths,
    )
    kinds = _rule_kinds(operations, rule_places, False, limits)
    stories = _stories_in(shown)
    graphed = 0
    if PatternShown.STORY_GRAPH in stories:
        graph_numbers = _graphed(kinds, limits).values()
        graphed = _different_count((each for numbers in graph_numbers for each in numbers), most)
    every = graphed
    if PatternShown.STORY_TABLE in stories:
        every = _different_count(
            (
                _nth_rule(*kind, limits, index)
                for kind in kinds
                for index in range(_rule_count(*kind, limits))
            ),
            most,
        )
    return max(
        count
        for count in range(every + 1)
        if sum(stories[index % len(stories)] is PatternShown.STORY_GRAPH for index in range(count))
        <= graphed
    )


def _stories_in(shown: Sequence[PatternShown]) -> list[PatternShown]:
    """Return those of ``shown`` that show a story, each once, in its order."""
    return [each for each in dict.fromkeys(shown) if each in STORIES_SHOWN]


def _different_count(numbers: Iterable[Decimal], most: int) -> int:
    """Return how many different numbers ``numbers`` holds, counting no further than ``most``."""
    found: set[Decimal] = set()
    for number in numbers:
        found.add(number)
        if len(found) >= most:
            return most
    return len(found)


def _graphed(
    kinds: Sequence[tuple[Operation, int]], limits: _Limits
) -> dict[tuple[Operation, int], tuple[Decimal, ...]]:
    """
    Return, for each of ``kinds`` that has any, the rule numbers whose graph has room for the
    fewest of ``KIND_GRAPH_POINTS`` points with the smaller quantity from ``LOWEST_SHOWN``.
    """
    graph_numbers: dict[tuple[Operation, int], tuple[Decimal, ...]] = {}
    for operation, rule_place in kinds:
        # _graph_numbers counts points from LOWEST_X, so as many more as _shown_graph leaves out
        points = min(KIND_GRAPH_POINTS) + LOWEST_SHOWN[operation] - LOWEST_X[operation]
        if numbers := _graph_numbers(operation, rule_place, points, limits):
            graph_numbers[operation, rule_place] = numbers
    return graph_numbers


def _drawn_rule(
    operation: Operation,
    kinds: Sequence[tuple[Operation, int]],
    graph_numbers: Mapping[tuple[Operation, int], Sequence[Decimal]] | None,
    limits: _Limits,
) -> tuple[tuple[Operation, int], Decimal]:
    """
    Return a rule of ``operation`` drawn at random, its kind, the operation and its number's
    decimal places, and then its number: a kind from ``kinds`` and a number as ``_rule_number``
    draws it; or for a graph, both from ``graph_numbers``.
    """
    fitting = kinds if graph_numbers is None else graph_numbers
    kind = random.choice([kind for kind in fitting if kind[0] is operation])
    if graph_numbers is None:
        return kind, _rule_number(*kind, limits)
    return kind, random.choice(graph_numbers[kind])


def _number_question(
    kind: tuple[Operation, int],
    number: Decimal,
    table_form: TableForm | None,
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    decimal_x: bool,
    multiple_choice: bool,
    fraction_bar: bool,
) -> PatternNumberQuestion:
    """
    Return a question asking for ``number``, the number in a story's rule of ``kind``, its
    operation and ``number``'s decimal places: its pairs in a table set out in ``table_form``,
    or with ``None``, on a graph. ``fraction_bar`` applies to a division rule only.
    """
    operation, rule_place = kind
    grid: QuadrantGrid | None = None
    x_places = 0
    if table_form is None:
        pairs, grid = _shown_graph(operation, number, limits, LOWEST_SHOWN[operation])
    else:
        divides_whole = operation in ADDITIVE_OPERATIONS or limits.decimal_divisors
        if decimal_x and divides_whole and _has_decimal_x(operation, rule_place, limits):
            x_places = _x_places(operation, rule_place, limits)
        pairs = _shown_table(operation, number, x_places, limits)
    context = _story(decks, operation, rule_place, x_places > 0)
    situation = random.choice(context.situations)
    asked = (situation, context.question, context.amount, context.rule)
    data = PatternNumberQuestionData(
        operation,
        number,
        pairs,
        context,
        situation,
        random.choice(NAMES) if _named(context, *asked) else None,
        TableForm.DOWN if table_form is None else table_form,
        grid,
        fraction_bar and operation is Operation.DIVIDE,
    )
    response: FreeResponse | MultipleChoice[Decimal] = FreeResponse()
    if multiple_choice:
        response = _number_choices(operation, number, pairs, limits)
    return Question(data, response)


def _shown_table(
    operation: Operation, number: Decimal, x_places: int, limits: _Limits
) -> NumberPairs:
    """
    Return the pairs of a table showing the rule, x ``operation`` ``number``: as many as
    ``ROWS`` draws, or as the limits leave room for if fewer, which ``_highest_rule`` keeps at 4
    or more; drawn as ``_pairs`` draws them, with the smaller quantity from ``LOWEST_SHOWN`` and
    up to ``x_places`` decimal places in x; and put through ``_planted``, so that one pair alone
    can mislead.
    """
    lowest = LOWEST_SHOWN[operation]
    low, high = _x_units(operation, number, lowest, 10**x_places, limits)
    room = _x_count(low, high, _skip(operation, number, x_places))
    rows = min(random.choice(ROWS), room)
    pairs = _pairs(operation, number, x_places, rows, limits, lowest=lowest)
    return _planted(operation, number, pairs, x_places, limits)


def _number_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> MultipleChoice[Decimal]:
    """Return ``number`` and three wrong numbers, as ``_wrong_numbers`` makes them, shuffled."""
    return multiple_choice((number,), _wrong_numbers(operation, number, pairs, limits))


def _wrong_numbers(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> tuple[Decimal, ...]:
    """
    Return ``WRONG_CHOICES`` numbers that mistakes read as the rule's from ``pairs``, as
    ``_mistaken_numbers`` makes them, the mistakes drawn in proportion to ``MISTAKE_WEIGHTS``.
    Each drawn gives two numbers, as from two rows, or one if it makes no more or is one of
    ``SINGLE_MISTAKES``, until there are three, so usually two of the three are one mistake's
    and the third another's. Two numbers of one mistake are often on the same side of the rule's
    number and near each other, so the answer is less often in the middle by size, or one of the
    two nearest choices, than beside three different mistakes.

    Each is above 0 and at most ``WRONG_OVERSHOOT`` times the largest number, and under y = ax
    and y = x / a none is 1, which a student crosses off at sight, as the two quantities differ.
    Beside a whole number, none has more decimal places than the pairs, so no choice counts half
    a cookie; beside a decimal, none has more than the limits allow, and at most
    ``MOST_WHOLE_BESIDE_DECIMAL`` is whole. Where that leaves too few, the mistakes' other
    numbers follow, whole or not, then ``number`` plus 1, 2 and 3, which the limits always leave
    room for.
    """
    decreasing = operation in DECREASING_OPERATIONS
    forward = _swapped(pairs) if decreasing else pairs
    rule = _INVERSES[operation] if decreasing else operation
    decimal = number % 1 != 0
    places = limits.places if decimal else _table_places([pairs])
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    excluded = {number} if rule is Operation.ADD else {number, Decimal(1)}
    mistakes: dict[str, list[Decimal]] = {}
    for mistake, values in _mistaken_numbers(rule, number, forward, limits).items():
        kept = [
            value
            for value in dict.fromkeys(values)
            if 0 < value <= ceiling and value not in excluded and _fits(value, places)
        ]
        if kept:
            mistakes[mistake] = _shuffled(kept)
    weights = MISTAKE_WEIGHTS[rule]
    wrong: list[Decimal] = []
    most_whole = MOST_WHOLE_BESIDE_DECIMAL if decimal else WRONG_CHOICES
    for mistake in _weighted_order([(weights[mistake], mistake) for mistake in mistakes]):
        most = 1 if mistake in SINGLE_MISTAKES else 2
        taken: list[Decimal] = []
        for value in mistakes[mistake]:
            whole = [each for each in (*wrong, *taken) if each % 1 == 0]
            if (
                len(taken) < most
                and value not in wrong
                and (value % 1 != 0 or len(whole) < most_whole)
            ):
                taken.append(value)
        wrong += taken
    others = _shuffled([value for values in mistakes.values() for value in values])
    nearby = [number + step for step in range(1, WRONG_CHOICES + 1)]
    return tuple(dict.fromkeys([*wrong, *others, *nearby]))[:WRONG_CHOICES]


def _mistaken_numbers(
    rule: Operation, number: Decimal, forward: NumberPairs, limits: _Limits
) -> dict[str, list[Decimal]]:
    """
    Return the numbers each mistake in ``MISTAKE_WEIGHTS`` for ``rule``, ``Operation.ADD`` or
    ``Operation.MULTIPLY``, reads as the rule's ``number``, before any is ruled out. Each pair of
    ``forward`` is the smaller quantity, then the larger, so a table of y = x - a is read as one
    of y = x + a, and one of y = x / a as one of y = ax. From 2 → 14, 5 → 17, 9 → 21 under
    y = x + 12, or 3 → 24, 4 → 32, 6 → 48 under y = 8x:

    - copied: the first larger quantity, 14 or 24, or the first or last smaller one, 2 or 3, 9
      or 6;
    - one pair: the other operation in one pair, as ``_one_pair_rules`` finds it, 14 / 2 = 7, or
      24 - 3 = 21;
    - change: the change in the smaller quantity between any two rows, 5 - 2 = 3 or 6 - 3 = 3,
      which under y = x + a is the larger's too;
    - larger change, under y = ax: the change in the larger quantity between any two rows,
      48 - 32 = 16;
    - change divided, under y = ax: the larger quantity's change from one row to the next divided
      by the smaller quantity there, not by its change, (32 - 24) / 4 = 2;
    - counted back, under y = x + a: the first larger quantity taken back by the first change,
      once or twice, 14 - 3 = 11 or 11 - 3 = 8, as if the count began there;
    - mixed rows: a larger quantity less the smaller one of the row before or after,
      14 - 5 = 9 or 17 - 2 = 15, or under y = ax divided by it, 24 / 4 = 6 or 48 / 4 = 12;
    - added, under y = x + a: the two quantities of one pair added, 14 + 2 = 16;
    - slip: 1 or 2 more or less, so its parity varies; for a decimal, also a tenth; and under
      y = x + a, also 10;
    - decimal point, under y = ax: a decimal's point slipped, as ``_decimal_place_slips`` has it.
    """
    smaller = [each for each, _ in forward]
    larger = [each for _, each in forward]
    neighbours = [
        (larger[row], smaller[other])
        for row in range(len(forward))
        for other in (row - 1, row + 1)
        if 0 <= other < len(forward)
    ]
    steps = [Decimal(1), Decimal(2)]
    if number % 1 != 0:
        steps.append(Decimal("0.1"))
    if rule is Operation.ADD:
        steps.append(Decimal(10))
    mistaken = {
        "copied": [larger[0], smaller[0], smaller[-1]],
        "one pair": [each for _, each in _one_pair_rules(rule, number, forward, limits)],
        "change": _changes(smaller),
        "slip": [number + sign * step for step in steps for sign in (-1, 1)],
    }
    if rule is Operation.ADD:
        first_change = larger[1] - larger[0]
        mistaken["counted back"] = [larger[0] - first_change, larger[0] - 2 * first_change]
        mistaken["mixed rows"] = [of_larger - of_smaller for of_larger, of_smaller in neighbours]
        mistaken["added"] = [of_smaller + of_larger for of_smaller, of_larger in forward]
    else:
        mistaken["larger change"] = _changes(larger)
        mistaken["change divided"] = [
            (after - before) / of_smaller
            for (before, after), of_smaller in zip(pairwise(larger), smaller[1:], strict=True)
        ]
        mistaken["mixed rows"] = [of_larger / of_smaller for of_larger, of_smaller in neighbours]
        mistaken["decimal point"] = _decimal_place_slips(number)
    return mistaken


def _changes(quantity: Sequence[Decimal]) -> list[Decimal]:
    """Return the change in ``quantity``, one of a table's columns, from each row to each later
    one."""
    return [after - before for before, after in combinations(quantity, 2)]
