"""
Deal a numerical patterns sheet's ticked options among its questions: how each shows its pattern,
shared evenly among its type's questions, then its rule's operation and how its table is set out,
each shared evenly over the whole sheet.
"""

import random
from collections import Counter
from collections.abc import Collection, Hashable, Mapping, Sequence
from dataclasses import dataclass
from itertools import islice

from core.basic_operations.data import Operation
from core.numerical_patterns.data import GRAPHS_SHOWN, TABLES_SHOWN, PatternShown, TableForm


@dataclass(frozen=True)
class Allowed:
    """
    What a question of one type, on a pattern shown without its rule, can be dealt: a way of
    ``shown``; one of ``table_operations`` for its rule, or for a graph, ``graph_operations``,
    those with a rule that fits a grid; and one of ``forms`` for its way of showing a table.
    ``most_graphs`` is how many graphs the type has different answers for, ``None`` for any
    number.
    """

    shown: Sequence[PatternShown]
    table_operations: Sequence[Operation]
    graph_operations: Sequence[Operation]
    forms: Mapping[PatternShown, Sequence[TableForm]]
    most_graphs: int | None = None


@dataclass(frozen=True)
class Dealt:
    """What one question is dealt. A graph has no table to set out, so ``form`` is
    ``TableForm.DOWN``, unused."""

    shown: PatternShown
    operation: Operation
    form: TableForm


def deal_questions(types: Sequence[tuple[int, Allowed]]) -> list[list[Dealt]]:
    """
    Return what each question is dealt, a list for each of ``types``, a type's number of
    questions and what they allow. The ways of showing are dealt first, to each type by itself:
    over all of them together, a type that shows only stories would take every story from one
    that shows other patterns too. Then the operations are dealt over all the types together, and
    then the ways to set out a table. Each is dealt as ``deal_evenly`` deals it.
    """
    each_allows = [allowed for count, allowed in types for _ in range(count)]
    shown = [
        way
        for count, allowed in types
        for way in deal_evenly(with_most(count, allowed.shown, GRAPHS_SHOWN, allowed.most_graphs))
    ]
    questions = list(zip(each_allows, shown, strict=True))
    operations = deal_evenly(
        [
            allowed.graph_operations if way in GRAPHS_SHOWN else allowed.table_operations
            for allowed, way in questions
        ]
    )
    forms = iter(
        deal_evenly([allowed.forms[way] for allowed, way in questions if way in TABLES_SHOWN])
    )
    dealt = iter(
        [
            Dealt(way, operation, next(forms) if way in TABLES_SHOWN else TableForm.DOWN)
            for way, operation in zip(shown, operations, strict=True)
        ]
    )
    return [list(islice(dealt, count)) for count, _ in types]


def deal_evenly[Option: Hashable](allowed: Sequence[Sequence[Option]]) -> list[Option]:
    """
    Return one option for each question, of those ``allowed`` holds for it, shared as evenly as
    they let it be: no other deal gives the options dealt least more. So every option is dealt
    where there are questions enough that can take them, and where there are too few, or some
    over, which options miss out, or go round again, is random.
    """
    dealt: dict[int, Option] = {}
    questions = list(range(len(allowed)))
    random.shuffle(questions)
    for question in questions:
        # Each option this question could have, by the question that would take it: its own, and
        # then any that a question dealt one of these would give up for another of its own.
        takers: dict[Option, int] = {}
        reached = [question]
        for taker in reached:
            options = list(dict.fromkeys(allowed[taker]))
            random.shuffle(options)
            for option in options:
                if option not in takers:
                    takers[option] = taker
                    reached += [each for each, taken in dealt.items() if taken == option]
        times = Counter(dealt.values())
        taking = min(takers, key=lambda option: times[option])
        while (taker := takers[taking]) != question:
            dealt[taker], taking = taking, dealt[taker]
        dealt[question] = taking
    return [dealt[question] for question in range(len(allowed))]


def with_most[Option](
    count: int, options: Sequence[Option], limited: Collection[Option], most: int | None
) -> list[Sequence[Option]]:
    """
    Return the options each of ``count`` questions can be dealt, for ``deal_evenly``:
    ``options``, but with ``most``, for only that many questions, drawn at random; the rest can't
    be dealt those of ``limited``, unless there are no others.
    """
    others = [option for option in options if option not in limited] or options
    if most is None or most >= count:
        return [options] * count
    allowed = [options] * most + [others] * (count - most)
    random.shuffle(allowed)
    return allowed
