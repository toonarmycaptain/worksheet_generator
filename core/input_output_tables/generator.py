"""
Random generation of input-output table questions about a rule and its table, as multiple choice,
or for the student to write: tables to complete, and rules to write.
"""

import random
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import combinations, pairwise, permutations

from core.basic_operations.data import Operation
from core.input_output_tables.contexts import CONTEXTS, TableContext
from core.input_output_tables.data import (
    Blanks,
    InputOutputQuestion,
    InputOutputRuleQuestionData,
    InputOutputTableQuestionData,
    NumberPairs,
    QuestionType,
    Rule,
    RuleForm,
)
from core.input_output_tables.representation import SMALLER_FIRST, missing_numbers
from core.names import NAMES
from core.question import FreeResponse, Question, with_every

PAIRS = 4  # the number pairs in a table
BLANK_PAIRS = 3  # the pairs a table to complete leaves a number out of, so one pair stays whole
LARGEST_VALUE = 100  # every number in a table, the wrong tables' included, is from 1 to this
# The relation between a context's quantities for each operation: what makes the larger quantity
# from the smaller, whichever is the input
RELATIONS = {
    Operation.ADD: Operation.ADD,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.MULTIPLY,
    Operation.DIVIDE: Operation.MULTIPLY,
}
# The rule's number, for each relation
RULE_NUMBERS = {Operation.ADD: range(1, 21), Operation.MULTIPLY: range(2, 11)}
# A multiplication context's smaller quantities, which keep it within the 10 by 10 facts
MULTIPLICATION_SMALLER = range(1, 11)
WRONG_TABLES = 3  # beside the correct one, in a multiple-choice question
WRONG_NUMBER_REACH = 3  # a wrong rule's number is at most this far from the rule's
WRONG_TABLE_TRIES = 20  # wrong tables tried for a question's numbers before drawing new ones
SHARED_PAIRS = (1, 2)  # how many pairs all four shared-inputs tables agree in, with even chance
SLIPPED_PAIRS = (1, 2)  # how many pairs a table with slips miscomputes, with even chance
# How a multiple-choice question of each type asking for a table's rule shows its rules, each
# with even chance
RULE_FORMS = {
    QuestionType.SENTENCE: (RuleForm.SENTENCE,),
    QuestionType.STATEMENT: (RuleForm.STATEMENT, RuleForm.EXPLAINED),
}
# The same, for a question whose rule the student writes
WRITTEN_RULE_FORMS = {
    QuestionType.SENTENCE: (RuleForm.SENTENCE,),
    QuestionType.STATEMENT: (RuleForm.FACT, RuleForm.EXPLAINED, RuleForm.WRITTEN),
}
# The same, with distinct answers: the forms whose answer is one number
DISTINCT_RULE_FORMS = {QuestionType.STATEMENT: (RuleForm.FACT,)}
# The patterns of wrong rules, as _wrong_rules describes them, each as likely as it is frequent
# here: one operation with four numbers, the most easily confused, half the time
WRONG_RULE_PATTERNS = ("numbers", "numbers", "other operation", "reverse")

_INVERSES = {
    Operation.ADD: Operation.SUBTRACT,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.DIVIDE,
    Operation.DIVIDE: Operation.MULTIPLY,
}
# The operations of the other kind: multiplying and dividing against adding and subtracting
_OTHER_KIND = {
    Operation.ADD: (Operation.MULTIPLY, Operation.DIVIDE),
    Operation.SUBTRACT: (Operation.MULTIPLY, Operation.DIVIDE),
    Operation.MULTIPLY: (Operation.ADD, Operation.SUBTRACT),
    Operation.DIVIDE: (Operation.ADD, Operation.SUBTRACT),
}
_COLUMNS = {Blanks.OUTPUTS: (1,), Blanks.INPUTS: (0,), Blanks.INPUTS_AND_OUTPUTS: (0, 1)}


@dataclass(frozen=True)
class _Plan:
    """
    The choices made once for a question, and kept while new numbers are drawn for it, so that
    drawing again when the numbers leave no room doesn't favour any choice.

    The question is of ``question_type``, as multiple choice with ``multiple_choice``, and its
    operation is drawn from ``operations``. A table to choose shares its inputs among the four
    tables with ``shared_inputs``, as ``_shared_input_tables`` describes: all four agree in the
    pairs at ``shared_pairs``, its wrong tables are of ``shared_kinds``, and ``rank`` of them are
    smaller than the correct one. Without it, as ``_wrong_tables`` describes, its wrong tables'
    size is ``wrong_larger``, and its second wrong table has slips in ``slipped_cells``, or
    without any, follows a wrong rule. A question asking for the rule asks in ``form``, and as
    multiple choice, its wrong rules follow ``pattern`` with ``rank`` wrong numbers below the
    rule's, as ``_wrong_rules`` describes. Fields a question doesn't use keep their defaults.
    """

    question_type: QuestionType
    multiple_choice: bool
    operations: tuple[Operation, ...]
    shared_inputs: bool = False
    shared_pairs: tuple[int, ...] = ()
    shared_kinds: tuple[tuple[str, tuple[int, ...]], ...] = ()
    wrong_larger: bool = False
    slipped_cells: tuple[tuple[int, int], ...] = ()
    rank: int = 0
    form: RuleForm = RuleForm.SENTENCE
    pattern: str = "numbers"


def generate_input_output_table_questions(
    count: int,
    operations: Sequence[Operation],
    *,
    blanks: Blanks = Blanks.INPUTS_AND_OUTPUTS,
    question_types: Sequence[QuestionType] = (QuestionType.TABLE,),
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[InputOutputQuestion]:
    """
    Generate ``count`` questions, each with its operation drawn at random from ``operations``.

    Each question takes the next context from a shuffled deck of its relation's contexts, so no
    context repeats on a sheet until all of them have been used, and its rule's number at random
    from ``RULE_NUMBERS``. A table has ``PAIRS`` pairs, whose smaller quantities increase with no
    two adjacent gaps equal: with equal gaps, a column could be completed by counting on, without
    the rule. For addition and subtraction, every number is from 1 to ``LARGEST_VALUE``; for
    multiplication and division, the smaller quantities are from 1 to 10.

    The questions are shared evenly among ``question_types``, then shuffled. Without
    ``multiple_choice``, the student writes each answer:
    - ``QuestionType.TABLE``: a table to complete, which leaves a number out of ``BLANK_PAIRS``
      of its pairs, chosen at random: each one's output, its input, or with
      ``Blanks.INPUTS_AND_OUTPUTS`` either, with at least one of each;
    - ``QuestionType.SENTENCE``: the table given, a sentence completed with its rule's operation
      and number;
    - ``QuestionType.STATEMENT``: the table given, with even chance the context's fact completed
      with the rule's number, the fact and the rule as its reason completed, or a true statement
      of the rule written.

    With ``multiple_choice``, ``blanks`` doesn't apply:
    - ``QuestionType.TABLE``: the rule given, its table chosen from lettered tables, with even
      chance in either look, as ``_wrong_tables`` and ``_shared_input_tables`` describe;
    - ``QuestionType.SENTENCE``: the table given, a sentence completed with its rule, its
      operation and number chosen from those of the rules to choose from;
    - ``QuestionType.STATEMENT``: the table given, the true statement of its rule chosen, with
      even chance plain or with the context's fact and the rule as its reason.
    Both choose among the rule and the wrong rules ``_wrong_rules`` makes.

    Every question asking for the rule has a table that, about multiplication or division,
    leaves out 1: its pair would show the rule's number.

    With ``distinct_answers``, as the self-check tiles case needs, every answer is one number,
    and no two questions have the same answer: each table leaves out one number, and each
    statement asks for the fact's number.

    Raises ``ValueError`` if ``operations`` or ``question_types`` is empty, if
    ``distinct_answers`` is given with ``multiple_choice`` or ``QuestionType.SENTENCE``, or asks
    for more questions than ``count_possible_answers`` allows.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if distinct_answers:
        if multiple_choice:
            raise ValueError("Multiple-choice answers are letters, not numbers to keep distinct.")
        if QuestionType.SENTENCE in question_types:
            raise ValueError("A sentence's answer is an operation and a number, not one number.")
        possible = count_possible_answers(operations, blanks, question_types)
        if count > possible:
            raise ValueError(
                f"Cannot make {count} questions with different answers: only {possible} possible."
            )
    types = [question_types[index % len(question_types)] for index in range(count)]
    if len(question_types) > 1:
        random.shuffle(types)
    order = list(range(count))
    if distinct_answers:
        # The questions asking for a rule are made first, so the tables can't use up their few
        # numbers; each question still goes in its shuffled place.
        order.sort(key=lambda index: types[index] is QuestionType.TABLE)
    decks: dict[Operation, list[TableContext]] = {}
    used: set[int] | None = set() if distinct_answers else None
    made: dict[int, InputOutputQuestion] = {}
    for index in order:
        plan = _plan(types[index], multiple_choice, distinct_answers, operations)
        question = None
        while question is None:
            # When the numbers leave no room for the question, draw others. With distinct
            # answers this ends, as count_possible_answers leaves numbers for every question.
            operation = random.choice(plan.operations)
            relation = RELATIONS[operation]
            if not decks.get(relation):
                decks[relation] = list(CONTEXTS[relation])
                random.shuffle(decks[relation])
            question = _question(operation, decks[relation].pop(), blanks, plan, used)
        if used is not None:
            data = question.data
            if isinstance(data, InputOutputTableQuestionData):
                used.update(missing_numbers(data))
            else:
                used.add(data.number)
        made[index] = question
    return [made[index] for index in range(count)]


def count_possible_answers(
    operations: Sequence[Operation],
    blanks: Blanks,
    question_types: Sequence[QuestionType] = (QuestionType.TABLE,),
) -> int:
    """
    Return the most questions ``distinct_answers`` allows, for questions of ``operations`` shared
    among ``question_types`` as ``generate_input_output_table_questions`` shares them: every
    answer must differ, the statements' from the rules' numbers, and the tables' from the numbers
    a table that leaves out ``blanks`` can leave out. With both types, all the answers come from
    the tables' numbers: the statements, made first, may take any of them, and the tables need
    the rest.
    """
    rule_numbers = {number for operation in operations for number in _rule_numbers(operation)}
    if QuestionType.TABLE not in question_types:
        return len(rule_numbers)
    possible = len(
        {
            _pair(operation, number, smaller)[column]
            for operation in set(operations)
            for number in _rule_numbers(operation)
            for smaller in _smaller_population(RELATIONS[operation], number)
            for column in _COLUMNS[blanks]
        }
    )
    if QuestionType.STATEMENT not in question_types:
        return possible
    # the most statements among ``count`` questions, the types taking turns from the first
    place = question_types.index(QuestionType.STATEMENT)
    return max(
        count
        for count in range(possible + 1)
        if len(range(place, count, len(question_types))) <= len(rule_numbers)
    )


def _rule_numbers(operation: Operation) -> range:
    """Return the numbers a rule of ``operation`` can have."""
    return RULE_NUMBERS[RELATIONS[operation]]


def _plan(
    question_type: QuestionType,
    multiple_choice: bool,
    distinct_answers: bool,
    operations: Sequence[Operation],
) -> _Plan:
    """
    Make a question's ``_Plan``. The shared-inputs look is chosen only if an operation other than
    division is given, and then the question's operation is drawn from those operations: dividing
    by a nearby number leaves fractions, so division has no shared-inputs tables.
    """
    if question_type is QuestionType.TABLE:
        if not multiple_choice:
            return _Plan(question_type, False, tuple(operations))
        shareable = tuple(
            operation for operation in operations if operation is not Operation.DIVIDE
        )
        shared_inputs = random.choice((False, True)) if shareable else False
        if shared_inputs:
            shared_pairs = tuple(sorted(random.sample(range(PAIRS), random.choice(SHARED_PAIRS))))
            return _Plan(
                question_type,
                True,
                shareable,
                shared_inputs=True,
                shared_pairs=shared_pairs,
                shared_kinds=_shared_kinds(shared_pairs),
                rank=random.randrange(WRONG_TABLES + 1),
            )
        wrong_larger = random.choice((True, False))
        # half with slips, in either column with even chance, half with a wrong rule
        slipped_cells: tuple[tuple[int, int], ...] = ()
        if random.choice((True, False)):
            column = random.choice((0, 1))
            slipped_pairs = random.sample(range(PAIRS), random.choice(SLIPPED_PAIRS))
            slipped_cells = tuple((index, column) for index in sorted(slipped_pairs))
        return _Plan(
            question_type,
            True,
            tuple(operations),
            wrong_larger=wrong_larger,
            slipped_cells=slipped_cells,
        )
    if multiple_choice:
        forms = RULE_FORMS[question_type]
    else:
        forms = (DISTINCT_RULE_FORMS if distinct_answers else WRITTEN_RULE_FORMS)[question_type]
    form = random.choice(forms) if len(forms) > 1 else forms[0]
    if not multiple_choice:
        return _Plan(question_type, False, tuple(operations), form=form)
    pattern = random.choice(WRONG_RULE_PATTERNS)
    # the rule's number's place among the numbers: among four, or among two
    rank = random.randrange(4 if pattern == "numbers" else 2)
    return _Plan(question_type, True, tuple(operations), rank=rank, form=form, pattern=pattern)


def _shared_kinds(shared_pairs: Collection[int]) -> tuple[tuple[str, tuple[int, ...]], ...]:
    """
    Return the kinds of a shared-inputs question's three wrong tables, each as (kind, the indexes
    of the pairs whose outputs it miscomputes), the pairs from ``SLIPPED_PAIRS`` of those outside
    ``shared_pairs``:
    - ``"correct"``, with even chance: the correct table with slips;
    - ``"rule"`` then ``"copy"``, with even chance: a wrong rule's table, and a copy of it with
      slips;
    - ``"rule"`` for the rest: a wrong rule's table, with even chance with slips too.
    A table with slips agrees with its source in most pairs, so the correct table is in such a
    pair as often as it is out of one: the two most alike tables point to it no more than away
    from it.
    """
    open_pairs = [index for index in range(PAIRS) if index not in shared_pairs]

    def slips() -> tuple[int, ...]:
        return tuple(sorted(random.sample(open_pairs, random.choice(SLIPPED_PAIRS))))

    kinds: list[tuple[str, tuple[int, ...]]] = []
    if random.choice((True, False)):
        kinds.append(("correct", slips()))
    if random.choice((True, False)):
        kinds += [("rule", ()), ("copy", slips())]
    while len(kinds) < WRONG_TABLES:
        kinds.append(("rule", slips() if random.choice((True, False)) else ()))
    return tuple(kinds)


def _question(
    operation: Operation,
    context: TableContext,
    blanks: Blanks,
    plan: _Plan,
    used: set[int] | None,
) -> InputOutputQuestion | None:
    """
    Make a question about ``context`` whose table follows ``operation``, as ``plan`` and
    ``generate_input_output_table_questions`` describe. With ``used``, the answer is one number,
    which is not in ``used``.

    Returns ``None`` if its numbers leave no room for the question: no wrong tables for a table
    to choose, or with ``used``, no number in the table that isn't used already, or a rule's
    number that is.
    """
    name = random.choice(NAMES) if "{name}" in context.title + context.rule else None
    relation = RELATIONS[operation]
    number = random.choice(RULE_NUMBERS[relation])
    asks_for_rule = plan.question_type is not QuestionType.TABLE
    if asks_for_rule and used is not None and number in used:
        return None
    # A table about multiplication whose rule is asked for leaves out 1: its pair would show the
    # rule's number, as 1 and 8 do for times 8, giving the answer or picking out its choices.
    without_one = asks_for_rule and relation is Operation.MULTIPLY
    population = _smaller_population(relation, number)[without_one:]
    pairs = tuple(_pair(operation, number, smaller) for smaller in _smaller_quantities(population))
    if not asks_for_rule and not plan.multiple_choice:
        cells = _blank_cells(pairs, blanks, used)
        if cells is None:
            return None
        blank_inputs, blank_outputs = cells
        data = InputOutputTableQuestionData(
            context, name, operation, number, pairs, blank_inputs, blank_outputs
        )
        return Question(data, FreeResponse())
    if not asks_for_rule:
        if plan.shared_inputs:
            wrong_tables = _shared_input_tables(pairs, operation, number, plan)
        else:
            wrong_tables = _wrong_tables(
                pairs, operation, number, plan.wrong_larger, plan.slipped_cells
            )
        if wrong_tables is None:
            return None
        table = InputOutputTableQuestionData(context, name, operation, number, pairs)
        return Question(table, with_every(pairs, wrong_tables))
    rule_data = InputOutputRuleQuestionData(context, name, pairs, (operation, number), plan.form)
    if not plan.multiple_choice:
        return Question(rule_data, FreeResponse())
    wrong_rules = _wrong_rules(operation, number, plan.pattern, plan.rank)
    if wrong_rules is None:
        return None
    return Question(rule_data, with_every((operation, number), wrong_rules))


def _smaller_population(relation: Operation, number: int) -> range:
    """
    Return the smaller quantities a table can have: from ``MULTIPLICATION_SMALLER``, or for
    addition, from 1 to ``LARGEST_VALUE`` less ``number``, so the larger are at most
    ``LARGEST_VALUE``.
    """
    if relation is Operation.MULTIPLY:
        return MULTIPLICATION_SMALLER
    return range(1, LARGEST_VALUE - number + 1)


def _smaller_quantities(population: range) -> list[int]:
    """
    Return ``PAIRS`` smaller quantities from ``population``, in increasing order, with no two
    adjacent gaps between them equal.
    """
    while True:
        smaller = sorted(random.sample(population, PAIRS))
        gaps = [later - earlier for earlier, later in pairwise(smaller)]
        if all(first != second for first, second in pairwise(gaps)):
            return smaller


def _pair(operation: Operation, number: int, smaller: int) -> tuple[int, int]:
    """
    Return the (input, output) pair for a context's smaller quantity, in a table following
    ``operation`` ``number``.
    """
    larger = smaller + number if RELATIONS[operation] is Operation.ADD else smaller * number
    return (smaller, larger) if operation in SMALLER_FIRST else (larger, smaller)


def _blank_cells(
    pairs: NumberPairs, blanks: Blanks, used: set[int] | None
) -> tuple[tuple[int, ...], tuple[int, ...]] | None:
    """
    Return the indexes of the pairs whose inputs, and of those whose outputs, the table leaves
    out, as ``generate_input_output_table_questions`` describes. With ``used``, there is one,
    whose number is not in ``used``, or ``None`` if every number the table could leave out is.
    """
    if used is not None:
        cells = [
            (index, column)
            for index in range(len(pairs))
            for column in _COLUMNS[blanks]
            if pairs[index][column] not in used
        ]
        if not cells:
            return None
        index, column = random.choice(cells)
        return ((index,), ()) if column == 0 else ((), (index,))
    whole = random.randrange(len(pairs))
    indexes = [index for index in range(len(pairs)) if index != whole]
    if blanks is Blanks.OUTPUTS:
        return (), tuple(indexes)
    if blanks is Blanks.INPUTS:
        return tuple(indexes), ()
    inputs = sorted(random.sample(indexes, random.randint(1, BLANK_PAIRS - 1)))
    return tuple(inputs), tuple(index for index in indexes if index not in inputs)


def _wrong_rule_kinds(operation: Operation, number: int) -> tuple[list[Rule], list[Rule]]:
    """
    Return the two kinds of wrong rule exams offer: the rule's number with another
    operation, and the rule's operation with a number up to ``WRONG_NUMBER_REACH`` away. A rule
    whose number its operation doesn't take, such as multiplying by 15, is left out. Neither kind
    is ever empty: every operation's inverse takes its number, and every operation takes a number
    one away from any of its own.
    """
    numbers = RULE_NUMBERS[RELATIONS[operation]]
    near = range(number - WRONG_NUMBER_REACH, number + WRONG_NUMBER_REACH + 1)
    other_operations = [
        (other, number)
        for other in Operation
        if other is not operation and number in RULE_NUMBERS[RELATIONS[other]]
    ]
    other_numbers = [
        (operation, nearby) for nearby in near if nearby != number and nearby in numbers
    ]
    return other_operations, other_numbers


def _wrong_tables(
    pairs: NumberPairs,
    operation: Operation,
    number: int,
    larger: bool,
    slipped_cells: Collection[tuple[int, int]],
) -> tuple[NumberPairs, NumberPairs, NumberPairs] | None:
    """
    Return three wrong tables for a table to choose, or ``None`` if the numbers leave no room for
    them.

    The first is the correct table with its columns swapped, so the numbers of each quantity sit
    under the other's heading: exams offer this mistake more than any other. The
    second, with ``slipped_cells``, is the correct table with a slip in each, as ``_slipped``
    makes it; else it follows a wrong rule from ``_wrong_rule_kinds``, each kind
    with even chance, made as a table of the wrong rule's own would be, from smaller quantities
    of its own. The third is the second swapped.

    Every table thus has a swapped twin, so the numbers alone mustn't give the answer away:
    - a wrong rule's table has no number in the same pair as in the correct table, so no column,
      and no number in the same place, that the most tables share points to the answer. A table
      with slips shares a whole column with the correct table, as the twins of both share the
      other column, so the shared columns point to either pair of twins with even chance, as
      long as the caller puts ``slipped_cells`` in either column with even chance, and keeps them
      when new numbers are drawn, as a slip in some cells fails more often than in others;
    - the second table's numbers add up to more than the correct table's with ``larger``, else
      to less, so neither do the largest or smallest numbers, as long as the caller sets
      ``larger`` with even chance. A wrong operation would otherwise make one size more often,
      such as addition's numbers, from 1 to 100, against multiplication's; and equal totals,
      common for slips that cancel, would count only as not larger.
    It gives up after ``WRONG_TABLE_TRIES``: the smallest tables leave no smaller one.
    """
    total = _total(pairs)
    kinds = _wrong_rule_kinds(operation, number)
    # the totals the second table may have: above the correct table's with ``larger``, else below
    sizes = range(total + 1, 2 * PAIRS * LARGEST_VALUE + 1) if larger else range(total)
    for _ in range(WRONG_TABLE_TRIES):
        if slipped_cells:
            with_slips = _slipped(pairs, operation, number, slipped_cells)
            if with_slips is not None and _total(with_slips) in sizes:
                return _swapped(pairs), with_slips, _swapped(with_slips)
            continue
        wrong_operation, wrong_number = random.choice(random.choice(kinds))
        population = _smaller_population(RELATIONS[wrong_operation], wrong_number)
        wrong = tuple(
            _pair(wrong_operation, wrong_number, smaller)
            for smaller in _smaller_quantities(population)
        )
        if _total(wrong) in sizes and not any(
            set(correct_pair) & set(wrong_pair)
            for correct_pair, wrong_pair in zip(pairs, wrong, strict=True)
        ):
            return _swapped(pairs), wrong, _swapped(wrong)
    return None


def _slipped(
    pairs: NumberPairs, operation: Operation, number: int, cells: Collection[tuple[int, int]]
) -> NumberPairs | None:
    """
    Return the correct table with a number miscomputed in each of ``cells``, each as (pair's
    index, column), the column 0 for the input and 1 for the output. Each is a slip in the step
    that finds it from the other number of its pair: for addition and subtraction, off by 1 or by
    10, as a slip in counting or regrouping does; for multiplication and division, the larger
    number of a pair off by the smaller or by the rule's number, a neighbouring fact, and the
    smaller off by 1, a quotient one away.

    Returns ``None`` if a number leaves 1 to ``LARGEST_VALUE``, or a column stops increasing or
    has two adjacent gaps equal: every correct table's columns increase with uneven gaps, so a
    table out of order or evenly spaced would give itself away.
    """
    made = [list(pair) for pair in pairs]
    for index, column in cells:
        smaller, larger = sorted(pairs[index])
        amounts: tuple[int, ...]
        if RELATIONS[operation] is Operation.ADD:
            amounts = (1, 10)
        elif pairs[index][column] == larger:
            amounts = (smaller, number)
        else:
            amounts = (1,)
        made[index][column] += random.choice((1, -1)) * random.choice(amounts)
    if not all(1 <= value <= LARGEST_VALUE for pair in made for value in pair):
        return None
    for side in (0, 1):
        gaps = [after[side] - before[side] for before, after in pairwise(made)]
        if min(gaps) <= 0 or any(first == second for first, second in pairwise(gaps)):
            return None
    return tuple((input_, output) for input_, output in made)


def _shared_input_tables(
    pairs: NumberPairs, operation: Operation, number: int, plan: _Plan
) -> tuple[NumberPairs, NumberPairs, NumberPairs] | None:
    """
    Return three wrong tables with the correct table's inputs, as many exams' are, or
    ``None`` if the numbers leave no room for them.

    All four tables agree in the pairs at ``plan.shared_pairs``, as exams' tables
    often agree in their first, so a student who checks only those can't tell them apart; the
    caller chooses how many, from ``SHARED_PAIRS``, and which at random, so they follow no
    pattern. The wrong tables are of ``plan.shared_kinds``, as ``_shared_kinds`` describes. A
    wrong rule's table, from ``_wrong_rule_kinds``, follows that rule in every other pair, as
    exams' tables that are right in their first pair go wrong after it; a table
    with slips has its outputs in the pairs given miscomputed, as ``_slipped`` makes them. Every
    output must be a whole number from 1 to ``LARGEST_VALUE``, and a wrong table's outputs must
    increase with its inputs, as the correct table's do, so that no table out of order gives
    itself away. So the numbers alone don't give the answer away:
    - outside the shared pairs, two tables have the same output only where one is the other with
      slips elsewhere, so no output the most tables share points to the answer more often than
      away from it;
    - ``plan.rank`` of the wrong tables have numbers adding up to less than the correct table's,
      and the rest more. The caller sets ``plan.rank`` from 0 to 3 with even chance, so the
      correct table is as likely to be the smallest as the largest, or either between.
    The wrong rules are shuffled, and the first that meet both are taken.
    """
    shared = plan.shared_pairs
    other_operations, other_numbers = _wrong_rule_kinds(operation, number)
    candidates = [
        (wrong_rule, table)
        for wrong_rule in other_operations + other_numbers
        if (table := _right_in_pairs(pairs, shared, *wrong_rule)) is not None
    ]
    random.shuffle(candidates)
    total = _total(pairs)
    needed = sum(kind == "rule" for kind, _ in plan.shared_kinds)
    for chosen in permutations(candidates, needed):
        made = _kind_tables(pairs, (operation, number), plan.shared_kinds, chosen)
        if made is None:
            continue
        tables, sources = made
        if sum(_total(table) < total for table in tables) != plan.rank or any(
            _total(table) == total for table in tables
        ):
            continue
        every = (pairs, *tables)
        # each table's position in ``every`` with its source's: the only two that may agree
        alike = {(source, position + 1) for position, source in enumerate(sources)}
        if all(
            every[first][index][1] != every[second][index][1]
            for first, second in combinations(range(len(every)), 2)
            if (first, second) not in alike
            for index in range(len(pairs))
            if index not in shared
        ):
            first_table, second_table, third_table = tables
            return first_table, second_table, third_table
    return None


def _kind_tables(
    pairs: NumberPairs,
    rule: Rule,
    kinds: Sequence[tuple[str, tuple[int, ...]]],
    chosen: Sequence[tuple[Rule, NumberPairs]],
) -> tuple[list[NumberPairs], list[int]] | None:
    """
    Return the wrong tables of ``kinds``, as ``_shared_kinds`` describes them, from the correct
    table ``pairs`` following ``rule`` and the wrong rules' tables ``chosen``, one for each
    ``"rule"`` in order; and beside them, each table's source: the position, the correct table
    counting as 0, of the shown table it is a copy of with slips, or -1 for none. Returns
    ``None`` if a table's slips fail, as ``_slipped`` describes.
    """
    tables: list[NumberPairs] = []
    sources: list[int] = []
    rules = iter(chosen)
    base, base_rule, source = pairs, rule, 0
    for kind, slips in kinds:
        if kind == "rule":
            base_rule, base = next(rules)
            source = len(tables) + 1
        elif kind == "correct":
            base, base_rule, source = pairs, rule, 0
        table = _slipped(base, *base_rule, [(index, 1) for index in slips]) if slips else base
        if table is None:
            return None
        sources.append(source if kind != "rule" else -1)
        tables.append(table)
    return tables, sources


def _wrong_rules(
    operation: Operation, number: int, pattern: str, rank: int
) -> tuple[Rule, Rule, Rule] | None:
    """
    Return three wrong rules to choose from beside the rule, in one of three patterns, or
    ``None`` if the rule's number leaves no room for ``rank`` wrong numbers below it.

    In every pattern, each operation and each number is in as many of the four rules as every
    other, so the rule isn't the one the others have most in common with:
    - ``"numbers"``: the rule's operation with three other numbers, so only the
      number tells them apart, the likeliest mistake;
    - ``"other operation"``: an operation of the other kind, adding or subtracting against
      multiplying or dividing, with the rule's number, and both operations with another number;
    - ``"reverse"``: the same with the inverse operation.
    The other numbers are up to ``WRONG_NUMBER_REACH`` from the rule's, among the numbers its
    operation takes, so they are as likely as the rule's to turn up in the table. ``rank`` of
    them are below the rule's number, the rest above, so its place among the numbers, chosen by
    the caller with even chance, doesn't give it away.
    """
    numbers_taken = RULE_NUMBERS[RELATIONS[operation]]
    near = range(number - WRONG_NUMBER_REACH, number + WRONG_NUMBER_REACH + 1)
    below = [other for other in near if other < number and other in numbers_taken]
    above = [other for other in near if other > number and other in numbers_taken]
    count = WRONG_TABLES if pattern == "numbers" else 1
    if len(below) < rank or len(above) < count - rank:
        return None
    numbers = (random.sample(below, rank) if rank else []) + (
        random.sample(above, count - rank) if count > rank else []
    )
    if pattern == "numbers":
        first, second, third = numbers
        return (operation, first), (operation, second), (operation, third)
    reverse = pattern == "reverse"
    other = _INVERSES[operation] if reverse else random.choice(_OTHER_KIND[operation])
    (nearby,) = numbers
    return (other, number), (operation, nearby), (other, nearby)


def _right_in_pairs(
    pairs: NumberPairs, shared: Collection[int], operation: Operation, number: int
) -> NumberPairs | None:
    """
    Return the table with the inputs of ``pairs``, its outputs in the pairs at ``shared`` those
    of ``pairs``, and in every other pair its input ``operation`` ``number``. Returns ``None`` if
    an output isn't a whole number from 1 to ``LARGEST_VALUE``, or the outputs don't increase.
    """
    made: list[tuple[int, int]] = []
    for index, (input_, output) in enumerate(pairs):
        new_output = output if index in shared else _apply(operation, number, input_)
        if new_output is None or (made and new_output <= made[-1][1]):
            return None
        made.append((input_, new_output))
    return tuple(made)


def _apply(operation: Operation, number: int, value: int) -> int | None:
    """
    Return ``value`` ``operation`` ``number``, or ``None`` if that isn't a whole number from 1 to
    ``LARGEST_VALUE``.
    """
    match operation:
        case Operation.ADD:
            result = value + number
        case Operation.SUBTRACT:
            result = value - number
        case Operation.MULTIPLY:
            result = value * number
        case Operation.DIVIDE:
            if value % number:
                return None
            result = value // number
    return result if 1 <= result <= LARGEST_VALUE else None


def _swapped(pairs: NumberPairs) -> NumberPairs:
    """Return the table with its inputs and outputs swapped."""
    return tuple((output, input_) for input_, output in pairs)


def _total(pairs: NumberPairs) -> int:
    """Return the sum of every number in the table."""
    return sum(input_ + output for input_, output in pairs)
