"""
Generate questions on a numerical pattern's kind, additive or multiplicative: a pattern made by
a rule, y = x + a, y = x - a, y = ax or y = x / a, shown without its rule as a table or a graph,
for the student to say which kind it is, and why; a table to complete that names its rule's kind
instead of the rule; or tables or graphs to choose the one of a named kind from.
"""

import random
from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from itertools import pairwise
from math import gcd

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns.data import (
    ADDITIVE_OPERATIONS,
    CIRCLE_WORDINGS,
    DECREASING_CIRCLE_WORDINGS,
    DECREASING_OPERATIONS,
    DECREASING_SENTENCE_WORDINGS,
    GRAPHS_SHOWN,
    SENTENCE_WORDINGS,
    TABLES_SHOWN,
    Blanks,
    ChoiceRule,
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternGraphQuestion,
    PatternGraphQuestionData,
    PatternKindQuestion,
    PatternKindQuestionData,
    PatternQuestion,
    PatternShown,
    PatternTableQuestion,
    PatternTableQuestionData,
    QuadrantGrid,
    Reason,
    Rule,
    RuleGiven,
    Statement,
    TableForm,
    Wording,
)
from core.numerical_patterns.dealing import Allowed, Dealt, deal_questions
from core.numerical_patterns.generator import (
    _INVERSES,
    _OPPOSITES,
    _OTHERS,
    CHOICE_EVEN_SHARE,
    DEFAULT_DECIMAL_DIVISORS,
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_PLACES,
    LOWEST_X,
    OPERATIONS,
    ROWS,
    RULE_PLACES,
    WRONG_CHOICES,
    WRONG_OVERSHOOT,
    _apply,
    _fits,
    _fitted_grid,
    _graph_numbers,
    _grid_points,
    _has_decimal_x,
    _increasing,
    _Limits,
    _nearby_numbers,
    _next_context,
    _on_grid,
    _one_pair_rules,
    _pairs,
    _question,
    _rule_count,
    _rule_kinds,
    _rule_number,
    _slipped,
    _swapped,
    _table_places,
    _x_places,
    _x_units,
    generate_pattern_table_questions,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.table_contexts import TableContext

# How questions ask, with even chance among those a question's pattern allows: statements to
# choose most often, as exams ask. "which" is tables or graphs to choose the one of a named kind
# from, "table" a table to complete that names its kind; the others are KindForm's values.
CHOICE_FORMS = ("statement", "statement", "sentence", "which")
WRITTEN_FORMS = ("sentence", "circle", "explain", "table")
KIND_GRAPH_POINTS = (3, 4, 5, 6)  # points on a graph showing a pattern, with even chance
WHICH_GRAPH_POINTS = (3, 4)  # points on each graph to choose, with even chance
WHICH_TRIES = 20  # draws of tables or graphs to choose before asking for a statement instead
# Of tables or graphs to choose the one of a named kind from, with rules of both kinds ticked,
# those with one wrong choice that follows no rule beside two of the other kind; with rules of
# one kind ticked, every wrong choice follows none
NEITHER_SHARE = 0.25
# How a table to complete that names its kind gives its story, by how the pattern is shown
TABLE_GIVENS = {PatternShown.TABLE: RuleGiven.EQUATION, PatternShown.STORY_TABLE: RuleGiven.STORY}
# A table's x-values, with even chance: increasing most often; decreasing; or in no order, a
# story table's only, beside a first column naming each pair, which a table without a story
# takes as increasing
ROW_ORDERS = ("increasing", "increasing", "increasing", "increasing", "decreasing", "labelled")
INPUT_OUTPUT_SHARE = 0.25  # of tables without a story, those headed Input and Output
# Statements to choose: the three wrong ones beside the true one, with even chance among those
# the table allows, each from an exam's choices
STATEMENT_SETS = ("both kinds", "x facts", "greater", "greater and less")
# Of statements to choose, the true one among them, those in the longer wording: as often for
# the true one as for a wrong one, so neither a longer wording nor its ending marks a wrong
# statement, and the true statement, a rule, isn't always the longest
LONGER_SHARE = 1 / 3
BANK_RULES = 4  # rules in a sentence's bank beside the two kinds, half of each operation
CIRCLE_BANK_NUMBERS = 4  # numbers in a circled sentence's bank
NO_GRAPHED_RULE = (
    "No rule's points land on whole or half units within these limits, to show it as a graph:"
    " tick Whole numbers or Tenths, or raise the largest number."
)


def generate_pattern_kind_questions(
    count: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    shown: Sequence[PatternShown] = tuple(PatternShown),
    blanks: Sequence[Blanks] = tuple(Blanks),
    forms: Sequence[TableForm] = tuple(TableForm),
    multiple_choice: bool = False,
    number_bank: bool = True,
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
) -> list[PatternQuestion]:
    """
    Generate ``count`` questions on whether a pattern is additive or multiplicative. With
    ``multiple_choice``: statements to choose from; lettered completions of a sentence; or
    tables or graphs to choose the one of a named kind from, as ``_which_table`` and
    ``_which_graph`` make them. Else: a sentence to complete, with or without a bank; a sentence
    to circle words in; the kind to write and explain; or a table to complete that names its
    rule's kind instead of the rule, as ``generate_pattern_table_questions`` makes it with
    ``kind_named``. Each form is drawn at random from ``CHOICE_FORMS`` or ``WRITTEN_FORMS``,
    among those the question's pattern allows: a table to complete only for a pattern shown as
    a table, with a kind in ``blanks`` other than ``Blanks.EVERY_Y``. Tables or graphs to
    choose that can't be drawn ask for a statement instead.

    The rules are as ``generate_pattern_table_questions`` draws them from ``operations``,
    ``rule_places`` and the limits, but each operation left takes an even share of the
    questions, so with all four ticked the two kinds are answers equally often, though with one
    kind's ticked, the right one of graphs to choose can be of its other operation; ``decimal_x``
    narrows them only while ``shown`` holds a table, as a graph's x-values are whole. A table
    shown has 3 to 5 pairs, drawn as ``_pairs`` draws them, holding a pair that also fits a rule
    of the other operation where ``_planted`` can find one, set out in an order drawn from
    ``ROW_ORDERS``. A graph shown has points as ``_shown_graph`` draws them, its rule one of
    those ``_graph_numbers`` keeps for its fewest points; no graph is dealt an operation without
    such a rule. ``shown`` is shared evenly among the questions, and ``forms`` among those shown
    as a table: a story's table never takes ``TableForm.LISTS``; a graph takes none, its data
    holding ``TableForm.DOWN``; and a mapping diagram is headed List X and List Y, never Input
    and Output. ``deal_questions`` deals these and the operations, as evenly as ``kind_allows``
    lets them be, any left over at random; with ``dealt``, one for each question, they are dealt
    already, as a sheet deals them over more than one type. A story takes the next context from
    a shuffled deck of its operation's contexts that fits its numbers, as ``_next_context``
    describes. A pattern whose y is less than its x, under y = x - a or y = x / a, takes its
    sentences' wordings from ``DECREASING_SENTENCE_WORDINGS`` and ``DECREASING_CIRCLE_WORDINGS``.

    With ``number_bank``, a sentence to complete has a bank of words, a sentence to circle words
    in a bank of numbers for its blank, as ``_sentence_bank`` and ``_circle_bank`` make them,
    and a table to complete a bank as ``generate_pattern_table_questions`` makes it.
    ``decimal_divisors`` and ``fraction_bars`` reach the tables to complete, as that generator
    takes them.

    With ``distinct_answers``, as the self-check tiles case needs, every question is a table
    to complete that names its kind, made by ``generate_pattern_table_questions`` with
    ``distinct_answers`` and ``used``, each pattern shown as a table given as an equation alone
    or a story: no two leave out the same number, nor one in ``used``.

    Raises ``ValueError`` if ``operations``, ``rule_places``, ``shown`` or ``fraction_bars`` is
    empty; if ``shown`` holds one of ``TABLES_SHOWN`` and ``forms`` is empty, or holds
    ``PatternShown.STORY_TABLE`` and ``forms`` neither ``TableForm.DOWN`` nor
    ``TableForm.ACROSS``; if a place in ``rule_places`` is past ``places``; if the limits
    leave no rule, as ``_rule_kinds`` describes; if ``shown`` holds one of ``GRAPHS_SHOWN`` and
    no rule left has points on a grid; if ``distinct_answers`` is asked without a pattern shown
    as a table; or with ``distinct_answers``, as ``generate_pattern_table_questions`` does.
    """
    limits = _Limits(
        largest_number, largest_addend, largest_factor, places, decimal_divisors, any_hundredths
    )
    allowed = kind_allows(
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
    if distinct_answers:
        return list(
            generate_pattern_table_questions(
                count,
                operations=operations,
                rule_places=rule_places,
                given=[TABLE_GIVENS[each] for each in allowed.shown],
                blanks=blanks,
                forms=forms,
                multiple_choice=multiple_choice,
                number_bank=False,
                decimal_x=decimal_x,
                any_hundredths=any_hundredths,
                distinct_answers=True,
                used=used,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
                decimal_divisors=decimal_divisors,
                fraction_bars=fraction_bars,
                kind_named=True,
                dealt=[(TABLE_GIVENS[each.shown], each.operation, each.form) for each in dealt],
            )
        )
    kinds, graph_numbers = _shown_rules(operations, rule_places, shown, decimal_x, limits)
    decimal_x = decimal_x and any(each in TABLES_SHOWN for each in shown)
    table_blanks = [each for each in blanks if each is not Blanks.EVERY_Y]
    decks: dict[Operation, list[TableContext]] = {}
    questions: list[PatternQuestion] = []
    for each_dealt in dealt:
        shown_now, operation, table_form = each_dealt.shown, each_dealt.operation, each_dealt.form
        fitting = graph_numbers if shown_now in GRAPHS_SHOWN else kinds
        kind = random.choice([kind for kind in fitting if kind[0] is operation])
        form = random.choice(
            [
                each
                for each in (CHOICE_FORMS if multiple_choice else WRITTEN_FORMS)
                if each != "table" or (shown_now in TABLES_SHOWN and table_blanks)
            ]
        )
        question: PatternQuestion | None = None
        if form == "table":
            question = _question(
                kind,
                None,
                TABLE_GIVENS[shown_now],
                random.choice(table_blanks),
                table_form,
                decks,
                limits,
                decimal_x=decimal_x,
                number_bank=number_bank,
                one_blank=False,
                multiple_choice=False,
                kind_named=True,
                fraction_bar=random.choice(fraction_bars),
            )
        elif form == "which" and shown_now in TABLES_SHOWN:
            question = _which_table(
                kind, shown_now, table_form, operations, decks, limits, decimal_x=decimal_x
            )
        elif form == "which":
            question = _which_graph(kind, shown_now, operations, decks, limits)
        if question is None:
            question = _kind_question(
                kind,
                graph_numbers.get(kind, ()),
                shown_now,
                table_form,
                KindForm.STATEMENT if form == "which" else KindForm(form),
                decks,
                limits,
                decimal_x=decimal_x,
                number_bank=number_bank,
                multiple_choice=multiple_choice,
            )
        questions.append(question)
    return questions


def kind_allows(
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
    Return what a question on a pattern's kind can be dealt with these settings, as
    ``generate_pattern_kind_questions`` describes them: with ``distinct_answers``, a table only;
    and for a story's table, no mapping diagram, as its headings, List X and List Y, would drop
    the story's quantities. Raises ``ValueError`` as that generator does for these settings.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not shown:
        raise ValueError("At least one way to show the pattern is needed.")
    if not fraction_bars:
        raise ValueError("At least one way to write division is needed.")
    tables_shown = [each for each in dict.fromkeys(shown) if each in TABLES_SHOWN]
    if tables_shown and not forms:
        raise ValueError("At least one way to set out a table is needed.")
    if PatternShown.STORY_TABLE in shown and set(forms) == {TableForm.LISTS}:
        raise ValueError("A story's table is set out down or across.")
    if any(not 0 <= rule_place <= limits.places for rule_place in rule_places):
        raise ValueError(f"A rule's number has 0 to {limits.places} decimal places.")
    if distinct_answers:
        if not tables_shown:
            raise ValueError(
                "Self-check tiles need a table to complete: tick Table or Table from a story."
            )
        shown = tables_shown
    kinds, graph_numbers = _shown_rules(operations, rule_places, shown, decimal_x, limits)
    return Allowed(
        shown,
        [operation for operation, _ in kinds],
        [operation for operation, _ in graph_numbers],
        {
            PatternShown.TABLE: forms,
            PatternShown.STORY_TABLE: [form for form in forms if form is not TableForm.LISTS],
        },
    )


def _shown_rules(
    operations: Sequence[Operation],
    rule_places: Sequence[int],
    shown: Sequence[PatternShown],
    decimal_x: bool,
    limits: _Limits,
) -> tuple[list[tuple[Operation, int]], dict[tuple[Operation, int], tuple[Decimal, ...]]]:
    """
    Return the kinds of rule a pattern shown as a table can have, as ``_rule_kinds`` finds them,
    and with one of ``GRAPHS_SHOWN`` in ``shown``, those a graph can, each with the numbers
    ``_graph_numbers`` keeps for the fewest of ``KIND_GRAPH_POINTS``. ``decimal_x`` narrows them
    only while ``shown`` holds a table, as a graph's x-values are whole.

    Raises ``ValueError`` as ``_rule_kinds`` does, or if a graph can have no rule.
    """
    decimal_x = decimal_x and any(each in TABLES_SHOWN for each in shown)
    kinds = _rule_kinds(operations, rule_places, decimal_x, limits)
    graph_numbers: dict[tuple[Operation, int], tuple[Decimal, ...]] = {}
    if any(each in GRAPHS_SHOWN for each in shown):
        fewest = min(KIND_GRAPH_POINTS)
        for kind in kinds:
            if numbers := _graph_numbers(*kind, fewest, limits):
                graph_numbers[kind] = numbers
        if not graph_numbers:
            raise ValueError(NO_GRAPHED_RULE)
    return kinds, graph_numbers


def _kind_question(
    kind: tuple[Operation, int],
    graph_numbers: Sequence[Decimal],
    shown: PatternShown,
    table_form: TableForm,
    form: KindForm,
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    decimal_x: bool,
    number_bank: bool,
    multiple_choice: bool,
) -> PatternKindQuestion:
    """
    Return a question asking in ``form`` for the kind of a pattern made by a rule of ``kind``,
    its operation and its number's decimal places, shown as ``shown``: a table with its pairs
    set out in ``table_form``, or a graph, its rule's number drawn from ``graph_numbers``.
    """
    operation, rule_place = kind
    grid: QuadrantGrid | None = None
    x_places = 0
    if shown in GRAPHS_SHOWN:
        number = random.choice(graph_numbers)
        pairs, grid = _shown_graph(operation, number, limits)
    else:
        x_places = _x_places(operation, rule_place, limits) if decimal_x else 0
        number = _rule_number(operation, rule_place, limits)
        pairs = _pairs(operation, number, x_places, random.choice(ROWS), limits)
        pairs = _planted(operation, number, pairs, x_places, limits)
    context: TableContext | None = None
    name: str | None = None
    input_output = False
    if shown in (PatternShown.STORY_TABLE, PatternShown.STORY_GRAPH):
        context = _story(decks, operation, rule_place, x_places > 0)
        name = random.choice(NAMES) if _named(context) else None
    elif shown is PatternShown.TABLE and table_form is not TableForm.LISTS:
        input_output = random.random() < INPUT_OUTPUT_SHARE
    label_column: LabelColumn | None = None
    row_names: tuple[str, ...] = ()
    # a graph's points stand in increasing order of x
    order = random.choice(ROW_ORDERS) if grid is None else "increasing"
    if order == "decreasing":
        pairs = pairs[::-1]
    elif order == "labelled" and context is not None and context.labelled:
        pairs = _unordered(pairs)
        # a story naming one person takes days, so no other name stands beside it
        label_column = LabelColumn.DAY if name is not None else random.choice(tuple(LabelColumn))
        if label_column is LabelColumn.NAME:
            row_names = tuple(random.sample(NAMES, len(pairs)))
    decreasing = operation in DECREASING_OPERATIONS
    if form is KindForm.SENTENCE:
        wording = random.choice(DECREASING_SENTENCE_WORDINGS if decreasing else SENTENCE_WORDINGS)
    elif form is KindForm.CIRCLE:
        wording = random.choice(DECREASING_CIRCLE_WORDINGS if decreasing else CIRCLE_WORDINGS)
    else:
        wording = random.choice(tuple(Wording))
    answer = Statement(operation, Reason.RULE, operation, number)
    response: FreeResponse | MultipleChoice[Statement] = FreeResponse()
    bank: tuple[Rule, ...] = ()
    if form is KindForm.STATEMENT:
        response = _statement_choices(operation, number, pairs, limits)
        # the true statement as worded among the choices, the longer wording maybe
        answer = response.options[min(response.correct_indexes)]
    elif form is KindForm.SENTENCE and multiple_choice:
        response = _completion_choices(operation, number, pairs, limits)
    elif form is KindForm.SENTENCE and number_bank:
        bank = _sentence_bank(operation, number, pairs, limits)
    elif form is KindForm.CIRCLE and number_bank:
        bank = _circle_bank(operation, number, pairs, limits)
    data = PatternKindQuestionData(
        operation,
        number,
        answer,
        pairs,
        form,
        wording,
        shown,
        table_form,
        input_output,
        context,
        name,
        label_column,
        row_names,
        bank,
        grid,
    )
    return Question(data, response)


def _shown_graph(
    operation: Operation, number: Decimal, limits: _Limits, lowest: int | None = None
) -> tuple[NumberPairs, QuadrantGrid]:
    """
    Return the points of a graph showing the pattern of the rule, x ``operation`` ``number``,
    and its grid: ``KIND_GRAPH_POINTS`` points, with even chance, or the most below that fit,
    drawn as ``_graph_points`` draws them from those ``_grid_points`` finds, on the grid
    ``_fitted_grid`` fits to them. The rule is one ``_graph_numbers`` keeps for the fewest
    points, so some count fits.

    With ``lowest``, no less than ``LOWEST_X``, points whose smaller quantity is below it are
    left out. There are at most as many as ``lowest`` is above ``LOWEST_X``, x being whole, so
    the rule is one ``_graph_numbers`` keeps for that many points more.
    """
    wanted = random.choice(KIND_GRAPH_POINTS)
    fewest = min(KIND_GRAPH_POINTS)
    left_out = 0 if lowest is None else lowest - LOWEST_X[operation]
    on_grid = next(
        found
        for count in range(wanted, fewest - 1, -1)
        if (found := _grid_points(operation, number, limits, count + left_out))
    )
    if lowest is not None:
        smaller = 1 if operation in DECREASING_OPERATIONS else 0
        on_grid = tuple(point for point in on_grid if point[smaller] >= lowest)
    points = _graph_points(operation, number, on_grid, min(wanted, len(on_grid)), limits)
    return points, _grid_of([points])


def _grid_of(graphs: Sequence[NumberPairs]) -> QuadrantGrid:
    """
    Return the grid ``_fitted_grid`` fits to ``graphs``: points drawn from those
    ``_grid_points`` finds, which lie on a grid it found, or from those ``_points_on`` finds on
    such a grid.
    """
    grid = _fitted_grid(graphs)
    if grid is None:
        raise AssertionError("Graph points with no grid.")
    return grid


def _points_on(
    grid: QuadrantGrid, operation: Operation, number: Decimal, limits: _Limits
) -> NumberPairs:
    """
    Return the points of the rule, x ``operation`` ``number``, that lie on ``grid``, as
    ``_grid_points`` keeps them on a grid of its own: x whole, a half step apart or a step
    apart when a half step isn't whole; the smaller quantity from ``LOWEST_X``; y whole under
    y = x / a; both at most the largest number, within the grid's gridlines and each on a
    gridline or halfway between two.
    """
    x_gap = grid.x_step // 2 if grid.x_step % 2 == 0 else grid.x_step
    x_top = min(limits.largest_number, grid.x_step * grid.x_lines)
    y_top = min(limits.largest_number, grid.y_step * grid.y_lines)
    points: list[tuple[Decimal, Decimal]] = []
    for whole in range(0, x_top + 1, x_gap):
        x = Decimal(whole)
        y = _apply(operation, number, x)
        smaller = y if operation in DECREASING_OPERATIONS else x
        if (
            y <= y_top
            and _on_grid(y, grid.y_step)
            and smaller >= LOWEST_X[operation]
            and (operation is not Operation.DIVIDE or y % 1 == 0)
        ):
            points.append((x, y))
    return tuple(points)


def _graph_points(
    operation: Operation, number: Decimal, on_grid: NumberPairs, count: int, limits: _Limits
) -> NumberPairs:
    """
    Return ``count`` of the points ``on_grid``, of the rule x ``operation`` ``number``, drawn at
    random, x increasing. Under y = x + a and y = x - a, if none drawn also fits a rule of the
    other kind, as ``_one_pair_rules`` finds them, one drawn at random gives way to a point of
    ``on_grid`` that does, where there is one, so the student checks every point and not one.
    """
    points = random.sample(on_grid, count)
    if operation in ADDITIVE_OPERATIONS and not _one_pair_rules(
        operation, number, tuple(points), limits
    ):
        fitting = [
            point
            for point in on_grid
            if point not in points and _one_pair_rules(operation, number, (point,), limits)
        ]
        if fitting:
            points[random.randrange(count)] = random.choice(fitting)
    return tuple(sorted(points))


def _reach(on_grid: NumberPairs, count: int) -> NumberPairs:
    """
    Return the first of ``on_grid``, in increasing order of x, up to a number drawn at random
    from ``count`` to all of them: how far a graph to choose reaches. A line with a slope near 1
    crosses the whole grid where a steep or a flat one doesn't, so graphs drawn from all their
    points would leave the one of a kind other than the rest reaching furthest.
    """
    return on_grid[: random.randint(count, len(on_grid))]


def _which_table(
    kind: tuple[Operation, int],
    shown: PatternShown,
    table_form: TableForm,
    operations: Sequence[Operation],
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    decimal_x: bool,
) -> PatternTableQuestion | None:
    """
    Return tables to choose the one whose pattern is of the kind of a rule of ``kind``, its
    operation and its number's decimal places, from, or ``None`` if none can be drawn. The right
    table's pairs are drawn as ``_pairs`` draws them, with ``CHOICE_EVEN_SHARE``, and each of
    three wrong tables' likewise under a rule of its own: of the other kind, or of the named
    kind made to follow no rule by a mistake, as ``_neither_tables`` makes them, each mistake
    once where it can be; its operation as ``_wrong_operations`` draws it, its number's places
    as ``_wrong_place`` finds them. All have as many pairs, drawn from ``ROWS``, and every
    additive table following a rule is put through ``_planted``. Shown as
    ``PatternShown.STORY_TABLE``, each table has a story of its own, each the next of its
    operation's deck as ``_story`` takes it, a name drawn for each, none twice. The four tables
    are drawn again until they, their stories and the rules followed all differ, up to
    ``WHICH_TRIES`` times, then ``None``. The tables are set out in ``table_form``.
    """
    operation, rule_place = kind
    x_places = _x_places(operation, rule_place, limits) if decimal_x else 0
    following, neither = _wrong_operations(operation, operations)
    kinds = [kind]
    for other in (*following, *neither):
        place = _wrong_place(other, rule_place, x_places, limits)
        if place is None:
            return None
        kinds.append((other, place))
    rows = random.choice(ROWS)
    story = shown is PatternShown.STORY_TABLE
    first_neither = len(kinds) - len(neither)
    # Drawn again until the four tables and their stories differ; with rules of two kinds and
    # decks of several stories they nearly always do at once, and WHICH_TRIES ends it if not
    for _ in range(WHICH_TRIES):
        rules = [(each, _rule_number(each, place, limits)) for each, place in kinds]
        tables: list[NumberPairs] = []
        mistakes: list[str] = []
        for index, (each, number) in enumerate(rules):
            pairs = _pairs(each, number, x_places, rows, limits, CHOICE_EVEN_SHARE)
            if index < first_neither:
                tables.append(_planted(each, number, pairs, x_places, limits))
            elif made := _mistaken(_neither_tables(each, number, pairs, limits), mistakes):
                tables.append(made)
        contexts = _stories(decks, kinds, x_places > 0) if story else [None] * len(kinds)
        if len(tables) == len(rules) and _different(rules[:first_neither], tables, contexts):
            break
    else:
        return None
    choices = multiple_choice((tables[0],), tuple(tables[1:]))
    data = PatternTableQuestionData(
        operation,
        rules[0][1],
        tables[0],
        form=table_form,
        kind_named=True,
        choice_rules=_choice_rules(rules, tables, contexts, choices.options),
    )
    return Question(data, choices)


def _which_graph(
    kind: tuple[Operation, int],
    shown: PatternShown,
    operations: Sequence[Operation],
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
) -> PatternGraphQuestion | None:
    """
    Return graphs to choose the one whose pattern is of the kind of a rule of ``kind``, its
    operation and its number's decimal places, from, or ``None`` if none can be drawn. Each
    graph has ``WHICH_GRAPH_POINTS`` points, with even chance, as ``_graph_points`` draws them
    from the first points of its rule ``_reach`` keeps: the first one's from those
    ``_grid_points`` finds for a rule of ``kind`` that ``_graph_numbers`` keeps for them, and
    each of three others' from those ``_points_on`` finds on the grid ``_fitted_grid`` fits to
    every point ``_grid_points`` found, under a rule that ``_graph_numbers`` keeps, with that
    many there: of the other kind and not yet drawn, or of the named kind, to be made to follow
    no rule; its operation as ``_wrong_operations`` draws it, its number's places ``kind``'s,
    else whole. The first is the right one, unless all four are of the named kind: then one
    drawn at random is, so its rule can be another of ``operations`` of that kind, or whole.
    The wrong ones of the named kind are each changed by a mistake, as ``_neither_graphs``
    makes them, each mistake once where it can be. All four lie on one grid, as
    ``_fitted_grid`` fits it. Shown as ``PatternShown.STORY_GRAPH``, each has a story of its
    own, as for ``_which_table``. Drawn again, points and all, until they all differ, up to
    ``WHICH_TRIES`` times, then ``None``.
    """
    operation, rule_place = kind
    story = shown is PatternShown.STORY_GRAPH
    # Drawn again until the four graphs and their stories differ; WHICH_TRIES ends it if not
    for _ in range(WHICH_TRIES):
        count = random.choice(WHICH_GRAPH_POINTS)
        numbers = _graph_numbers(operation, rule_place, count, limits)
        if not numbers:
            continue
        number = random.choice(numbers)
        on_grid = _grid_points(operation, number, limits, count)
        graphs = [_graph_points(operation, number, _reach(on_grid, count), count, limits)]
        # the grid holding every point of the first rule, not only those drawn, so the first
        # graph isn't the one reaching its edges
        first_grid = _grid_of([on_grid])
        rules = [(operation, number)]
        kinds = [kind]
        following, neither = _wrong_operations(operation, operations)
        for index, other in enumerate((*following, *neither)):
            follows = index < len(following)
            for place in dict.fromkeys((rule_place, 0)):
                fitting = [
                    (each, on_grid)
                    for each in _graph_numbers(other, place, count, limits)
                    if (not follows or (other, each) not in rules)
                    and len(on_grid := _points_on(first_grid, other, each, limits)) >= count
                ]
                if fitting:
                    break
            else:
                break
            number, on_grid = random.choice(fitting)
            rules.append((other, number))
            kinds.append((other, place))
            graphs.append(_graph_points(other, number, _reach(on_grid, count), count, limits))
        if len(kinds) <= WRONG_CHOICES:
            continue
        if not following:
            # On a grid fitted to the first rule the others' numbers are mostly smaller, so were
            # the first always right it would stand out, the flattest under y = x / a
            right = random.randrange(len(graphs))
            rules[0], rules[right] = rules[right], rules[0]
            kinds[0], kinds[right] = kinds[right], kinds[0]
            graphs[0], graphs[right] = graphs[right], graphs[0]
        mistakes: list[str] = []
        first_neither = 1 + len(following)
        spoiled = [
            made
            for points in graphs[first_neither:]
            if (made := _mistaken(_neither_graphs(points, first_grid, limits), mistakes))
            is not None
        ]
        if len(spoiled) < len(neither):
            continue
        graphs[first_neither:] = spoiled
        contexts = _stories(decks, kinds, False) if story else [None] * len(kinds)
        if _different(rules[:first_neither], graphs, contexts):
            break
    else:
        return None
    grid = _grid_of(graphs)
    choices = multiple_choice((graphs[0],), tuple(graphs[1:]))
    data = PatternGraphQuestionData(
        *rules[0],
        graphs[0],
        grid,
        kind_named=True,
        choice_rules=_choice_rules(rules, graphs, contexts, choices.options),
    )
    return Question(data, choices)


def _wrong_operations(
    operation: Operation, operations: Sequence[Operation]
) -> tuple[list[Operation], list[Operation]]:
    """
    Return the operations of the wrong tables or graphs to choose beside one of ``operation``'s
    kind, ``WRONG_CHOICES`` in all, each drawn at random from ``operations``: first those
    following a rule of the other kind, then those made from a rule of ``operation``'s kind to
    follow none. Where ``operations`` holds no rule of the other kind, every one follows none,
    so no rule unticked is shown; else one with ``NEITHER_SHARE``.
    """
    additive = operation in ADDITIVE_OPERATIONS
    ticked = list(dict.fromkeys(operations))
    others = [each for each in ticked if (each in ADDITIVE_OPERATIONS) != additive]
    same = [each for each in ticked if (each in ADDITIVE_OPERATIONS) == additive] or [operation]
    neither = int(random.random() < NEITHER_SHARE) if others else WRONG_CHOICES
    return (
        [random.choice(others) for _ in range(WRONG_CHOICES - neither)],
        [random.choice(same) for _ in range(neither)],
    )


def _neither_tables(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> dict[str, NumberPairs]:
    """
    Return the tables that mistakes make of ``pairs``, under the rule x ``operation``
    ``number``, so that they follow no rule, as ``_follows_a_rule`` finds: by mistake, each with
    the same x-values:
    - "off": a pair or two miscomputed, as ``_slipped`` makes them;
    - "changing": the number added or multiplied by 1 more in each pair than the one before;
    - "count on": each y the one before plus the rule's number, whatever x does;
    - "row count", under y = x + a and y = ax only, as exams show it: y is a times the pair's
      place, 1 to the last.
    Under y = x - a and y = x / a, each is its inverse rule's table, y = x + a or y = ax, read
    backwards: the larger quantity, x, is made by the mistake. Only tables whose numbers lie
    from 0 to ``WRONG_OVERSHOOT`` times the largest number, with no more decimal places than
    ``pairs``, and whose columns increase, as ``pairs``' do, are kept.
    """
    forward = operation not in DECREASING_OPERATIONS
    rule = operation if forward else _INVERSES[operation]
    base = pairs if forward else _swapped(pairs)
    xs = [x for x, _ in base]
    first_y = base[0][1]
    places = _table_places([pairs])
    made: dict[str, NumberPairs | None] = {
        "off": _slipped(base, rule, number, 0, places, limits),
        "changing": tuple((x, _apply(rule, number + row, x)) for row, x in enumerate(xs)),
        "count on": tuple((x, first_y + row * number) for row, x in enumerate(xs)),
    }
    if forward:
        made["row count"] = tuple((x, (row + 1) * number) for row, x in enumerate(xs))
    ceiling = limits.largest_number * WRONG_OVERSHOOT
    kept: dict[str, NumberPairs] = {}
    for mistake, table in made.items():
        if table is None:
            continue
        shown = table if forward else _swapped(table)
        if (
            all(0 <= value <= ceiling and _fits(value, places) for pair in shown for value in pair)
            and all(_increasing(column) for column in zip(*shown, strict=True))
            and not _follows_a_rule(shown)
        ):
            kept[mistake] = shown
    return kept


def _neither_graphs(
    points: NumberPairs, grid: QuadrantGrid, limits: _Limits
) -> dict[str, NumberPairs]:
    """
    Return the graphs that mistakes make of ``points`` so that they follow no rule, as
    ``_follows_a_rule`` finds, each point on ``grid``: by mistake, each with the same x-values:
    - "off": one point's y, drawn at random, a gridline or half of one higher or lower;
    - "changing": each y a gridline or half of one further above the rule's than the one
      before, so the number added or multiplied changes from point to point.
    Half a gridline is taken only where it has no more decimal places than ``points``, so a
    story's counts stay whole. Only graphs whose y-values lie on a gridline or halfway between
    two, within the grid and at most ``WRONG_OVERSHOOT`` times the largest number, are kept.
    """
    gridline = Decimal(grid.y_step)
    places = _table_places([points])
    step = random.choice([each for each in (gridline / 2, gridline) if _fits(each, places)])
    off = random.randrange(len(points))
    made = {
        "off": tuple(
            (x, y + random.choice((1, -1)) * step if index == off else y)
            for index, (x, y) in enumerate(points)
        ),
        "changing": tuple((x, y + index * step) for index, (x, y) in enumerate(points)),
    }
    top = min(Decimal(grid.y_step * grid.y_lines), limits.largest_number * WRONG_OVERSHOOT)
    return {
        mistake: graph
        for mistake, graph in made.items()
        if all(_on_grid(y, grid.y_step) and y <= top for _, y in graph)
        and not _follows_a_rule(graph)
    }


def _mistaken(made: dict[str, NumberPairs], mistakes: list[str]) -> NumberPairs | None:
    """
    Return one of ``made``'s tables or graphs, drawn at random from those of a mistake not in
    ``mistakes`` where there are any, so a question's mistakes differ, and add its mistake to
    ``mistakes``; ``None`` if ``made`` is empty.
    """
    if not made:
        return None
    mistake = random.choice([each for each in made if each not in mistakes] or list(made))
    mistakes.append(mistake)
    return made[mistake]


def _follows_a_rule(pairs: NumberPairs) -> bool:
    """
    Return whether ``pairs`` follow a rule y = x + a, y = x - a, y = ax or y = x / a: each y
    the same amount from its x, or the same multiple of it, y 0 where x is.
    """
    if len({y - x for x, y in pairs}) == 1:
        return True
    first = next(((x, y) for x, y in pairs if x), None)
    return first is not None and all(y * first[0] == first[1] * x for x, y in pairs)


def _wrong_place(
    operation: Operation, rule_place: int, x_places: int, limits: _Limits
) -> int | None:
    """
    Return the decimal places of a wrong table's rule number, under ``operation``:
    ``rule_place``, else 0, the first the limits leave a rule at, as ``_rule_count`` counts
    them, and with ``x_places``, room for x-values with as many places, as ``_has_decimal_x``
    and ``_x_places`` find it; ``None`` if neither.
    """
    for place in dict.fromkeys((rule_place, 0)):
        decimal_room = _has_decimal_x(operation, place, limits) and (
            _x_places(operation, place, limits) >= x_places
        )
        if _rule_count(operation, place, limits) > 0 and (not x_places or decimal_room):
            return place
    return None


def _stories(
    decks: dict[Operation, list[TableContext]],
    kinds: Sequence[tuple[Operation, int]],
    decimal_x: bool,
) -> list[TableContext | None]:
    """Return a story for each of ``kinds``, its operation and decimal places, as ``_story``
    takes it."""
    return [_story(decks, operation, rule_place, decimal_x) for operation, rule_place in kinds]


def _different(
    rules: Sequence[Rule], drawn: Sequence[NumberPairs], contexts: Sequence[TableContext | None]
) -> bool:
    """
    Return whether tables or graphs to choose differ: each rule ``rules`` holds, those the
    tables or graphs following one follow, each one's pairs, and each story, by its title, where
    they have stories.
    """
    titles = {context.title for context in contexts if context is not None}
    return (
        len(set(rules)) == len(rules)
        and len(set(drawn)) == len(drawn)
        and len(titles) in (0, len(contexts))
    )


def _choice_rules(
    rules: Sequence[Rule],
    drawn: Sequence[NumberPairs],
    contexts: Sequence[TableContext | None],
    options: Sequence[NumberPairs],
) -> tuple[ChoiceRule, ...]:
    """
    Return each choice's rule and story, in the order of ``options``: ``drawn`` holds each
    table's or graph's pairs, under the rule in ``rules`` and with the story in ``contexts`` at
    the same place, each story naming a person given a name of its own.
    """
    names = random.sample(NAMES, len(rules))
    by_pairs = {
        pairs: ChoiceRule(
            operation,
            number,
            context,
            name if context is not None and _named(context) else None,
        )
        for pairs, (operation, number), context, name in zip(
            drawn, rules, contexts, names, strict=True
        )
    }
    return tuple(by_pairs[each] for each in options)


def _story(
    decks: dict[Operation, list[TableContext]],
    operation: Operation,
    rule_place: int,
    decimal_x: bool,
) -> TableContext:
    """
    Return the next context from ``operation``'s deck, as ``_next_context`` takes it, whose
    quantities can be decimals where those of a rule with ``rule_place`` decimal places, and
    with ``decimal_x`` decimal x-values, can be.
    """
    decimal_rule = rule_place > 0
    return _next_context(
        decks,
        operation,
        smaller_decimals=decimal_x or (decimal_rule and operation in ADDITIVE_OPERATIONS),
        larger_decimals=decimal_x or decimal_rule,
    )


def _named(context: TableContext, *asked: str) -> bool:
    """
    Return whether ``context`` has a ``{name}`` slot in its title, headings or nouns, or in
    ``asked``, any more of its texts that a question shows.
    """
    texts = (
        *asked,
        context.title,
        context.smaller,
        context.larger,
        context.smaller_noun,
        context.larger_noun,
    )
    return any("{name}" in text for text in texts)


def _planted(
    operation: Operation, number: Decimal, pairs: NumberPairs, x_places: int, limits: _Limits
) -> NumberPairs:
    """
    Return ``pairs`` holding a pair that also fits a rule of the other kind, as
    ``_one_pair_rules`` finds them, so the student checks every pair and not one. Every pair
    under y = ax, a above 1, and under y = x / a fits one; under y = x + a and y = x - a,
    ``pairs`` is returned as it is if one of its pairs fits, else with one pair, drawn at
    random, given an x that fits instead, drawn from the whole x-values the limits allow, the
    pairs then in increasing order of x. Where no whole x fits, or x-values are decimals,
    ``pairs`` is returned as it is.
    """
    if (
        operation not in ADDITIVE_OPERATIONS
        or x_places
        or _one_pair_rules(operation, number, pairs, limits)
    ):
        return pairs
    low, high = _x_units(operation, number, 1, 1, limits)
    taken = {x for x, _ in pairs}
    candidates = (
        (Decimal(x), _apply(operation, number, Decimal(x)))
        for x in range(low, high + 1)
        if Decimal(x) not in taken
    )
    fitting = [pair for pair in candidates if _one_pair_rules(operation, number, (pair,), limits)]
    if not fitting:
        return pairs
    row = random.randrange(len(pairs))
    replaced = [*pairs[:row], random.choice(fitting), *pairs[row + 1 :]]
    return tuple(sorted(replaced))


def _unordered(pairs: NumberPairs) -> NumberPairs:
    """Return ``pairs`` shuffled, their x-values neither increasing nor decreasing."""
    shuffled = random.sample(pairs, len(pairs))
    xs = [x for x, _ in shuffled]
    if _increasing(xs) or _increasing(xs[::-1]):
        shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
    return tuple(shuffled)


def _x_step(pairs: NumberPairs) -> Decimal | None:
    """Return the step from each x-value to the next as shown, or ``None`` if they differ."""
    steps = {after - before for (before, _), (after, _) in pairwise(pairs)}
    if len(steps) != 1:
        return None
    (step,) = steps
    return step or None


def _x_factor(pairs: NumberPairs) -> Decimal | None:
    """
    Return the greatest whole number above 1 that every x-value is a multiple of, or ``None``
    if there is none or an x-value is a decimal.
    """
    if any(x % 1 != 0 for x, _ in pairs):
        return None
    factor = gcd(*(int(x) for x, _ in pairs))
    return Decimal(factor) if factor > 1 else None


def _statement_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> MultipleChoice[Statement]:
    """
    Return four statements to choose from, the true one and three from a set drawn from
    ``STATEMENT_SETS``, among those the table allows. Each set, as an exam's choices, names each
    kind twice, and gives exactly two statements a rule of their own kind as a reason, the true
    one and one whose rule is false:

    - "both kinds": the true rule and a rule fitting one pair, as ``_one_pair_rules`` finds one,
      each with each kind;
    - "x facts": the true kind because of x's step, which, up or down, isn't by the rule's
      number; the other kind because of the other operation with the rule's number; the other
      kind because every x is a multiple of a number. Only where the x-values are evenly spaced
      and share a factor;
    - "greater": each kind because each y is greater than its x; the other kind because of a
      rule fitting one pair;
    - "greater and less": the other kind because each y is greater than its x; the true kind
      because each x is less than its y; the other kind because of the other operation with
      the rule's number.

    Under y = x - a and y = x / a, y is less than x, and the comparisons say so. The other
    operation is as ``_other_rule`` gives it. Each statement, the true one too, takes the
    longer wording with ``LONGER_SHARE``.
    """
    other = _OTHERS[operation]
    right = Statement(operation, Reason.RULE, operation, number)
    same_number = Statement(other, Reason.RULE, *_other_rule(operation, number))
    sets: list[tuple[Statement, ...]] = []
    if one_pair := _one_pair_rules(operation, number, pairs, limits):
        rule_operation, rule_number = random.choice(one_pair)
        sets.append(
            (
                Statement(operation, Reason.RULE, rule_operation, rule_number),
                Statement(other, Reason.RULE, rule_operation, rule_number),
                Statement(other, Reason.RULE, operation, number),
            )
        )
        sets.append(
            (
                Statement(other, Reason.GREATER),
                Statement(operation, Reason.GREATER),
                Statement(other, Reason.RULE, rule_operation, rule_number),
            )
        )
    step = _x_step(pairs)
    factor = _x_factor(pairs)
    if step is not None and abs(step) != number and factor is not None:
        sets.append(
            (
                Statement(operation, Reason.X_STEP, number=step),
                same_number,
                Statement(other, Reason.X_MULTIPLE, number=factor),
            )
        )
    sets.append((Statement(other, Reason.GREATER), Statement(operation, Reason.LESS), same_number))
    right, *wrong = (
        replace(statement, longer=True) if random.random() < LONGER_SHARE else statement
        for statement in (right, *random.choice(sets))
    )
    return multiple_choice((right,), tuple(wrong))


def _completion_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> MultipleChoice[Statement]:
    """
    Return four completions of a sentence to choose from, each a kind and a rule: each kind with
    the true rule, and with a false rule of the other kind, one fitting one pair as
    ``_one_pair_rules`` finds it, or with none, the other operation with the rule's number, as
    ``_other_rule`` gives it.
    """
    other = _OTHERS[operation]
    one_pair = _one_pair_rules(operation, number, pairs, limits)
    fallback = _other_rule(operation, number)
    wrong_operation, wrong_number = random.choice(one_pair) if one_pair else fallback
    return multiple_choice(
        (Statement(operation, Reason.RULE, operation, number),),
        (
            Statement(operation, Reason.RULE, wrong_operation, wrong_number),
            Statement(other, Reason.RULE, wrong_operation, wrong_number),
            Statement(other, Reason.RULE, operation, number),
        ),
    )


def _sentence_bank(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> tuple[Rule, ...]:
    """
    Return the rules a sentence's bank offers, ``BANK_RULES`` of them, half of each kind, as an
    exam's bank has them, sorted by kind, additive first, then by number: the true rule and one
    with a nearby number; and of the other kind, rules of the other operation in the same
    direction, those fitting one pair, as ``_one_pair_rules`` finds them, drawn at random, then
    the rule's number, then nearby ones; then, under y = x - a and y = x / a, those of
    ``_OPPOSITES``' operation with the rule's number and nearby ones. Fewer only if too few such
    rules can be written.
    """
    other = _OTHERS[operation]
    half = BANK_RULES // 2
    nearby = _usable(operation, _shuffled(_nearby_numbers(number)), limits)
    same = [number, *(each for each in nearby if each != number)][:half]
    one_pair = _one_pair_rules(operation, number, pairs, limits)
    other_numbers = [rule_number for _, rule_number in _shuffled(one_pair)]
    numbers = [number, *_shuffled(_nearby_numbers(number))]
    others = [(other, each) for each in _usable(other, other_numbers + numbers, limits)]
    if operation in _OPPOSITES:
        opposite = _OPPOSITES[operation]
        others += [(opposite, each) for each in _usable(opposite, numbers, limits)]
    rules = [(operation, each) for each in same] + list(dict.fromkeys(others))[:half]
    return tuple(sorted(rules, key=lambda rule: (rule[0] not in ADDITIVE_OPERATIONS, rule[1])))


def _circle_bank(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> tuple[Rule, ...]:
    """
    Return the rules whose numbers a circled sentence's bank offers, ``CIRCLE_BANK_NUMBERS`` of
    them, each number different, in increasing order of number: the true rule; a rule of the
    other operation fitting one pair, as ``_one_pair_rules`` finds them, drawn at random; then,
    drawn at random together, the other rules fitting one pair and the true operation with
    nearby numbers. A rule fitting one pair under y = ax or y = x / a nearly always has a larger
    number than the true rule's, so filling the bank with them would make the true number the
    smallest. Fewer only if too few such numbers can be written.
    """
    one_pair = _shuffled(_one_pair_rules(operation, number, pairs, limits))
    nearby = [(operation, each) for each in _usable(operation, _nearby_numbers(number), limits)]
    candidates = [(operation, number), *one_pair[:1], *_shuffled(one_pair[1:] + nearby)]
    rules: dict[Decimal, Rule] = {}
    for rule in candidates:
        rules.setdefault(rule[1], rule)
    chosen = list(rules.values())[:CIRCLE_BANK_NUMBERS]
    return tuple(sorted(chosen, key=lambda rule: rule[1]))


def _other_rule(operation: Operation, number: Decimal) -> Rule:
    """
    Return the rule of the other kind, in the same direction, with ``number``: y = x + a for
    y = ax and back, y = x - a for y = x / a and back; but for y = x - a with ``number`` not
    whole, which no division rule can take, ``_OPPOSITES``' y = ax.
    """
    other = _OTHERS[operation]
    if other is Operation.DIVIDE and number % 1 != 0:
        return _OPPOSITES[operation], number
    return other, number


def _shuffled[Item](items: Sequence[Item]) -> list[Item]:
    """Return ``items`` in a random order."""
    return random.sample(items, len(items))


def _usable(operation: Operation, numbers: Sequence[Decimal], limits: _Limits) -> list[Decimal]:
    """
    Return those of ``numbers``, in their order, that a rule of ``operation`` can use: above 0,
    with at most the places allowed; for multiplying and dividing, not 1; for dividing, whole.
    """
    multiplicative = operation in (Operation.MULTIPLY, Operation.DIVIDE)
    return [
        number
        for number in numbers
        if number > 0
        and _fits(number, limits.places)
        and not (multiplicative and number == 1)
        and not (operation is Operation.DIVIDE and number % 1 != 0)
    ]
