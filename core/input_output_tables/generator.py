"""
Random generation of input-output table questions about a rule and its table, as multiple choice,
or for the student to write: tables to complete, and rules to write.
"""

import random
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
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
# The limits' defaults: every number in a table, the wrong tables' included, is at most the
# first; an added or subtracted number at most the second; the smaller factor in a
# multiplication table's rows, and a division rule's divisor, at most the third
DEFAULT_LARGEST_NUMBER = 100
DEFAULT_LARGEST_ADDEND = 20
DEFAULT_LARGEST_SMALLER_FACTOR = 10
# The fewest smaller quantities a rule's table may choose from: a question asking for a
# multiplication rule drops 1, and four of five numbers in a row can have uneven gaps.
SMALLEST_POPULATION = PAIRS + 2
# The relation between a context's quantities for each operation: what makes the larger quantity
# from the smaller, whichever is the input
RELATIONS = {
    Operation.ADD: Operation.ADD,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.MULTIPLY,
    Operation.DIVIDE: Operation.MULTIPLY,
}
WRONG_TABLES = 3  # beside the correct one, in a multiple-choice question
WRONG_NUMBER_REACH = 3  # a wrong rule's number is at most this far from the rule's
# The smallest number a wrong rule to choose can have, for each operation. Wrong rules aren't held
# to the sheet's limits on rules, so times 1 and plus 1 can be offered beside times 2 and plus 2.
WRONG_RULE_LOWEST = {
    Operation.ADD: 1,
    Operation.SUBTRACT: 1,
    Operation.MULTIPLY: 1,
    Operation.DIVIDE: 2,
}
WRONG_TABLE_TRIES = 20  # wrong tables tried for a question's numbers before drawing new ones
PLAN_TRIES = 100  # numbers drawn for a question's plan before drawing a new plan
SHARED_PAIRS = (1, 2)  # how many pairs all four shared-inputs tables agree in, with even chance
SLIPPED_PAIRS = (1, 2)  # how many pairs a table with slips miscomputes, with even chance
# The gaps an evenly spaced table, as a question asking for the rule has half the time, can have
# between its smaller quantities, each with even chance among those that fit: exams' are 1 to 3
EVEN_GAPS = range(1, 6)
# How a multiple-choice question of each type asking for a table's rule shows its rules, each
# with even chance
RULE_FORMS = {
    QuestionType.SENTENCE: (RuleForm.SENTENCE,),
    QuestionType.STATEMENT: (RuleForm.STATEMENT, RuleForm.EXPLAINED, RuleForm.COMPARISON),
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
# The same for a comparison, which can't state multiplying or dividing
COMPARISON_PATTERNS = ("numbers", "numbers", "reverse")  # the reverse swaps the two quantities
# How often the row a wrong rule of the other operation fits is the first, the row students
# check first; otherwise it is one of the others, with even chance
MATCHING_FIRST_ROW_SHARE = 0.75

_INVERSES = {
    Operation.ADD: Operation.SUBTRACT,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.DIVIDE,
    Operation.DIVIDE: Operation.MULTIPLY,
}
# The operation of the other kind going the same way, which can fit a row of the rule's table:
# adding against multiplying, subtracting against dividing
_MATCHING = {
    Operation.ADD: Operation.MULTIPLY,
    Operation.MULTIPLY: Operation.ADD,
    Operation.SUBTRACT: Operation.DIVIDE,
    Operation.DIVIDE: Operation.SUBTRACT,
}
_COLUMNS = {Blanks.OUTPUTS: (1,), Blanks.INPUTS: (0,), Blanks.INPUTS_AND_OUTPUTS: (0, 1)}


@dataclass(frozen=True)
class _Plan:
    """
    The choices made once for a question, and kept while new numbers are drawn for it, so that
    drawing again when the numbers leave no room doesn't favour any choice: only after
    ``PLAN_TRIES`` draws, as within small limits some plans fit no numbers.

    The question is of ``question_type``, as multiple choice with ``multiple_choice``, and its
    operation is drawn from ``operations``. A table to choose shares its inputs among the four
    tables with ``shared_inputs``, as ``_shared_input_tables`` describes: all four agree in the
    pairs at ``shared_pairs``, its wrong tables are of ``shared_kinds``, and ``rank`` of them are
    smaller than the correct one. Without it, as ``_wrong_tables`` describes, its wrong tables'
    size is ``wrong_larger``, and its second wrong table has slips in ``slipped_cells``, or
    without any, follows a wrong rule. A question asking for the rule asks in ``form``, a
    comparison with the larger quantity as subject with ``larger_subject``, and its table is
    evenly spaced with ``even_gap``. As multiple choice, its wrong rules follow ``pattern`` with
    ``rank`` wrong numbers below the rule's and ``read_offs`` read off the table, and the table
    holds the rule's number with ``rule_in_table``, as ``_wrong_rules`` describes. In the
    ``"other operation"`` pattern, a wrong rule fits the pair at ``matching_row``, and its twin
    is below it with ``matching_rank`` 1, above it with 0; the twin read off the table, if
    ``read_offs`` is 1, is its twin with ``matching_read_off``, else the rule's, as
    ``_matching_rules`` describes. Fields a question doesn't use keep their defaults.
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
    larger_subject: bool = True
    even_gap: bool = False
    read_offs: int = 0
    rule_in_table: bool = False
    matching_row: int = 0
    matching_rank: int = 0
    matching_read_off: bool = False


@dataclass(frozen=True)
class _Limits:
    """
    A sheet's number limits, as ``_limits`` makes them: every number in a table, the wrong
    tables' included, is from 1 to ``largest_number``; in each row of a multiplication table the
    smaller factor is at most ``largest_smaller_factor``; and ``rule_numbers`` holds the numbers
    each operation's rule can have, ticked or not: the wrong rules' numbers read off a table are
    held to them. Other wrong rules are held only to ``largest_number``.
    """

    largest_number: int
    largest_smaller_factor: int
    rule_numbers: Mapping[Operation, tuple[int, ...]]


def _limits(
    operations: Collection[Operation],
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
) -> _Limits:
    """
    Return the ``_Limits`` for a sheet of ``operations``. A rule adds or subtracts a number from 1
    to ``largest_addend``, multiplies by one from 2, or divides by one from 2 to
    ``largest_smaller_factor``; each number is kept only if its table has at least
    ``SMALLEST_POPULATION`` smaller quantities to choose from, as ``_smaller_population`` gives
    them. Every operation has its numbers, ticked or not.

    Raises ``ValueError`` if an operation of ``operations`` has no numbers.
    """
    bare = _Limits(largest_number, largest_smaller_factor, {})
    candidates = {
        Operation.ADD: range(1, largest_addend + 1),
        Operation.SUBTRACT: range(1, largest_addend + 1),
        Operation.MULTIPLY: range(2, largest_number + 1),
        Operation.DIVIDE: range(2, largest_smaller_factor + 1),
    }
    rule_numbers = {
        operation: tuple(
            number
            for number in candidates[operation]
            if len(_smaller_population(RELATIONS[operation], number, bare)) >= SMALLEST_POPULATION
        )
        for operation in Operation
    }
    for operation in operations:
        if not rule_numbers[operation]:
            raise ValueError(
                f"No rule for {operation.name.lower()} fits within these limits: raise them."
            )
    return replace(bare, rule_numbers=rule_numbers)


def generate_input_output_table_questions(
    count: int,
    operations: Sequence[Operation],
    *,
    blanks: Blanks = Blanks.INPUTS_AND_OUTPUTS,
    question_types: Sequence[QuestionType] = (QuestionType.TABLE,),
    multiple_choice: bool = False,
    distinct_answers: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_smaller_factor: int = DEFAULT_LARGEST_SMALLER_FACTOR,
) -> list[InputOutputQuestion]:
    """
    Generate ``count`` questions, each with its operation drawn at random from ``operations``.

    Each question takes the next context from a shuffled deck of its relation's contexts, so no
    context repeats on a sheet until all of them have been used, and its rule's number at random
    from those its operation can have, as ``_limits`` gives them. A table has ``PAIRS`` pairs,
    whose smaller quantities increase with no two adjacent gaps equal: with equal gaps, a column
    could be completed by counting on, without the rule. A table given with its rule asked for
    is evenly spaced with even chance instead, as exams' are, as ``_rule_quantities`` describes.
    Every number in a table, the wrong tables' included, is from 1 to ``largest_number``; a rule
    adds or subtracts at most ``largest_addend``; in each row of a multiplication table the
    smaller factor, the rule's number or the smaller quantity, is at most
    ``largest_smaller_factor``, as is a division rule's divisor. So at 10, a table may multiply
    9 by 100, or 100 by 9, but never 23 by 27. Wrong rules, in the choices and the wrong tables,
    are held only to ``largest_number``, so they may add 21 or divide by 11, as exams' wrong
    answers do.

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
      even chance plain, with the context's fact and the rule as its reason, or as the context's
      comparison alone, "... 9 more ... than ..." or "... 4 times as many ... as ...", for a
      table of a context with comparisons: every addition context and some multiplication ones.
    Both choose among the rule and the wrong rules ``_wrong_rules`` makes. A comparison takes
    the next context with comparisons from the deck, as ``_next_context`` describes.

    Every question asking for the rule has a table that, about multiplication or division,
    leaves out 1: its pair would show the rule's number.

    With ``distinct_answers``, as the self-check tiles case needs, every answer is one number,
    and no two questions have the same answer: each table leaves out one number, and each
    statement asks for the fact's number.

    Raises ``ValueError`` if ``operations`` or ``question_types`` is empty, if the limits leave
    an operation too few rules, as ``_limits`` describes, if ``distinct_answers`` is given with
    ``multiple_choice`` or ``QuestionType.SENTENCE``, or asks for more questions than
    ``count_possible_answers`` allows.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not question_types:
        raise ValueError("At least one question type is needed.")
    limits = _limits(operations, largest_number, largest_addend, largest_smaller_factor)
    if distinct_answers:
        if multiple_choice:
            raise ValueError("Multiple-choice answers are letters, not numbers to keep distinct.")
        if QuestionType.SENTENCE in question_types:
            raise ValueError("A sentence's answer is an operation and a number, not one number.")
        possible = count_possible_answers(
            operations,
            blanks,
            question_types,
            largest_number=largest_number,
            largest_addend=largest_addend,
            largest_smaller_factor=largest_smaller_factor,
        )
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
        plan = _plan(types[index], multiple_choice, distinct_answers, operations, limits)
        question = None
        tries = 0
        while question is None:
            # When the numbers leave no room for the question, draw others; after PLAN_TRIES, a
            # new plan, as within small limits some plans fit no numbers, such as shared-inputs
            # multiplication tables mostly larger than the correct one when the largest number
            # is 20. With distinct answers this ends, as count_possible_answers leaves numbers
            # for every question.
            if tries == PLAN_TRIES:
                plan = _plan(types[index], multiple_choice, distinct_answers, operations, limits)
                tries = 0
            tries += 1
            operation = random.choice(plan.operations)
            relation = RELATIONS[operation]
            deck = decks.setdefault(relation, [])
            context = _next_context(deck, relation, plan.form is RuleForm.COMPARISON)
            question = _question(operation, context, blanks, plan, used, limits)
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
    *,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_smaller_factor: int = DEFAULT_LARGEST_SMALLER_FACTOR,
) -> int:
    """
    Return the most questions ``distinct_answers`` allows, for questions of ``operations`` shared
    among ``question_types`` as ``generate_input_output_table_questions`` shares them, within
    its limits: every answer must differ, the statements' from the rules' numbers, and the
    tables' from the numbers a table that leaves out ``blanks`` can leave out. With both types,
    all the answers come from the tables' numbers: the statements, made first, may take any of
    them, and the tables need the rest.

    Raises ``ValueError`` if the limits leave an operation too few rules, as ``_limits``
    describes.
    """
    limits = _limits(operations, largest_number, largest_addend, largest_smaller_factor)
    rule_numbers = {number for operation in operations for number in limits.rule_numbers[operation]}
    if QuestionType.TABLE not in question_types:
        return len(rule_numbers)
    possible = len(
        {
            _pair(operation, number, smaller)[column]
            for operation in set(operations)
            for number in limits.rule_numbers[operation]
            for smaller in _smaller_population(RELATIONS[operation], number, limits)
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


def _plan(
    question_type: QuestionType,
    multiple_choice: bool,
    distinct_answers: bool,
    operations: Sequence[Operation],
    limits: _Limits,
) -> _Plan:
    """
    Make a question's ``_Plan``. The shared-inputs look is chosen only if an operation other than
    division is given, and then the question's operation is drawn from those operations: dividing
    by a nearby number leaves fractions, so division has no shared-inputs tables. A rule to
    choose has its ``rank`` drawn from the places some rule of ``operations`` within ``limits``
    can take: each wrong number below the rule's is at least ``WRONG_RULE_LOWEST``, so dividing
    by 2, the only division rule when the largest divisor is 2, has none below it. A comparison
    draws its operation from those of ``operations`` whose relation has a context with
    comparisons. A rule to choose in the ``"other operation"`` pattern draws its one operation
    here, so it isn't drawn again with new numbers.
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
    comparable = tuple(
        operation
        for operation in operations
        if any(context.comparisons for context in CONTEXTS[RELATIONS[operation]])
    )
    if multiple_choice:
        forms = tuple(
            form
            for form in RULE_FORMS[question_type]
            if form is not RuleForm.COMPARISON or comparable
        )
    else:
        forms = (DISTINCT_RULE_FORMS if distinct_answers else WRITTEN_RULE_FORMS)[question_type]
    form = random.choice(forms) if len(forms) > 1 else forms[0]
    even_gap = random.choice((False, True))
    if not multiple_choice:
        return _Plan(question_type, False, tuple(operations), form=form, even_gap=even_gap)
    comparison = form is RuleForm.COMPARISON
    plan_operations = comparable if comparison else tuple(operations)
    pattern = random.choice(COMPARISON_PATTERNS if comparison else WRONG_RULE_PATTERNS)
    # the rule's number's place among the numbers: among four, or among two
    count = WRONG_TABLES if pattern == "numbers" else 1
    room = max(
        min(number - WRONG_RULE_LOWEST[operation], WRONG_NUMBER_REACH)
        for operation in plan_operations
        for number in limits.rule_numbers[operation]
    )
    rank = random.randrange(min(count, room) + 1)
    larger_subject = random.choice((True, False))
    if pattern == "other operation":
        # The operation is drawn once: addition tables fail more often, wanting a divisor at
        # the matching pair, so drawing it again with the numbers would favour multiplying.
        # One of the three wrong numbers, a twin's, may be read off the table, so the rule's
        # number is in it with chance read_offs in three, as in the "numbers" pattern.
        operation = random.choice(plan_operations)
        first = random.random() < MATCHING_FIRST_ROW_SHARE
        read_offs = random.randrange(2)
        return _Plan(
            question_type,
            True,
            (operation,),
            rank=rank,
            form=form,
            pattern=pattern,
            larger_subject=larger_subject,
            even_gap=even_gap,
            read_offs=read_offs,
            rule_in_table=random.randrange(WRONG_TABLES) < read_offs,
            matching_row=0 if first else random.choice(range(1, PAIRS)),
            matching_rank=random.randrange(2),
            matching_read_off=random.choice((False, True)),
        )
    read_offs = random.randrange(count + 1)
    return _Plan(
        question_type,
        True,
        plan_operations,
        rank=rank,
        form=form,
        pattern=pattern,
        larger_subject=larger_subject,
        even_gap=even_gap,
        read_offs=read_offs,
        rule_in_table=random.randrange(count) < read_offs,
    )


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
    limits: _Limits,
) -> InputOutputQuestion | None:
    """
    Make a question about ``context`` whose table follows ``operation``, as ``plan`` and
    ``generate_input_output_table_questions`` describe, within ``limits``. With ``used``, the
    answer is one number, which is not in ``used``.

    Returns ``None`` if its numbers leave no room for the question: no wrong tables for a table
    to choose, a table or wrong rules as ``plan`` asks for a rule to choose, or with ``used``, no
    number in the table that isn't used already, or a rule's number that is.
    """
    texts = (context.title, context.rule, *context.comparisons)
    name = random.choice(NAMES) if any("{name}" in text for text in texts) else None
    relation = RELATIONS[operation]
    number = _rule_number(operation, limits)
    asks_for_rule = plan.question_type is not QuestionType.TABLE
    if asks_for_rule and used is not None and number in used:
        return None
    # A table about multiplication whose rule is asked for leaves out 1: its pair would show the
    # rule's number, as 1 and 8 do for times 8, giving the answer or picking out its choices.
    without_one = asks_for_rule and relation is Operation.MULTIPLY
    population = _smaller_population(relation, number, limits)[without_one:]
    if asks_for_rule:
        quantities = _rule_quantities(population, relation, number, plan)
        if quantities is None:
            return None
    else:
        quantities = _smaller_quantities(population)
    pairs = tuple(_pair(operation, number, smaller) for smaller in quantities)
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
            wrong_tables = _shared_input_tables(pairs, operation, number, plan, limits)
        else:
            wrong_tables = _wrong_tables(
                pairs, operation, number, plan.wrong_larger, plan.slipped_cells, limits
            )
        if wrong_tables is None:
            return None
        table = InputOutputTableQuestionData(context, name, operation, number, pairs)
        return Question(table, with_every(pairs, wrong_tables))
    # "times as many" is said from the larger side only
    larger_subject = plan.larger_subject or relation is Operation.MULTIPLY
    rule_data = InputOutputRuleQuestionData(
        context, name, pairs, (operation, number), plan.form, larger_subject
    )
    if not plan.multiple_choice:
        return Question(rule_data, FreeResponse())
    wrong_rules = _wrong_rules(pairs, operation, number, plan, limits)
    if wrong_rules is None:
        return None
    return Question(rule_data, with_every((operation, number), wrong_rules))


def _next_context(deck: list[TableContext], relation: Operation, comparing: bool) -> TableContext:
    """
    Take the next context from ``deck``, a shuffled deck of ``relation``'s contexts, refilled
    when empty, so no context repeats until all of them have been used. With ``comparing``, take
    the next one with comparisons; when none is left, a new shuffled deck goes beneath the rest
    first, so the comparison contexts repeat before the others are used up.
    """
    if not deck or (comparing and not any(context.comparisons for context in deck)):
        fresh = list(CONTEXTS[relation])
        random.shuffle(fresh)
        deck[:0] = fresh
    if not comparing:
        return deck.pop()
    return deck.pop(max(index for index, context in enumerate(deck) if context.comparisons))


def _rule_number(operation: Operation, limits: _Limits) -> int:
    """
    Return a rule's number for ``operation``, at random from those ``limits`` allows. A
    multiplication rule larger than ``limits.largest_smaller_factor`` is chosen only as often as
    its rows are among all the rows the limits allow, each rule's rows being its smaller
    quantities: drawn evenly, rules such as times 137, with up to 7 groups, would crowd out
    those such as times 9, with up to 111.
    """
    numbers: Sequence[int] = limits.rule_numbers[operation]
    small = [number for number in numbers if number <= limits.largest_smaller_factor]
    large = [number for number in numbers if number > limits.largest_smaller_factor]
    if operation is Operation.MULTIPLY and large:
        rows = [
            sum(len(_smaller_population(Operation.MULTIPLY, number, limits)) for number in group)
            for group in (small, large)
        ]
        numbers = random.choices((small, large), weights=rows)[0]
    return random.choice(numbers)


def _smaller_population(relation: Operation, number: int, limits: _Limits) -> range:
    """
    Return the smaller quantities a table whose ``relation`` takes ``number`` can have, from 1:
    so the larger quantities are at most ``limits.largest_number``, and for multiplication, so
    each row's smaller factor is at most ``limits.largest_smaller_factor``: when ``number`` is
    larger than that, the smaller quantities are the smaller factors.
    """
    population = _wrong_population(relation, number, limits.largest_number)
    if relation is Operation.MULTIPLY and number > limits.largest_smaller_factor:
        return population[: limits.largest_smaller_factor]
    return population


def _wrong_population(relation: Operation, number: int, largest_number: int) -> range:
    """
    Return the smaller quantities a wrong rule's table whose ``relation`` takes ``number`` can
    have, from 1, so the larger quantities are at most ``largest_number``: a wrong rule isn't
    held to the largest smaller factor.
    """
    if relation is Operation.ADD:
        return range(1, largest_number - number + 1)
    return range(1, largest_number // number + 1)


def _smaller_quantities(population: range) -> list[int]:
    """
    Return ``PAIRS`` smaller quantities from ``population``, in increasing order, with no two
    adjacent gaps between them equal.
    """
    while True:
        smaller = sorted(random.sample(population, PAIRS))
        if _uneven(smaller):
            return smaller


def _uneven(quantities: Sequence[int]) -> bool:
    """Return whether no two adjacent gaps between the increasing ``quantities`` are equal."""
    gaps = [later - earlier for earlier, later in pairwise(quantities)]
    return all(first != second for first, second in pairwise(gaps))


def _rule_quantities(
    population: range, relation: Operation, number: int, plan: _Plan
) -> list[int] | None:
    """
    Return ``PAIRS`` smaller quantities from ``population``, in increasing order, for a table
    whose ``relation`` takes the rule's number, ``number``, asked for: with ``plan.even_gap``,
    evenly spaced, the gap from ``EVEN_GAPS`` with even chance among those that fit, else as
    ``_smaller_quantities`` gives them. As multiple choice, one of them is ``number`` with
    ``plan.rule_in_table``, at a place drawn with the gap, and none is without it: only a
    smaller quantity can be the rule's number, as the larger one is the smaller plus or times
    it, and 1 is left out of multiplication tables. In the ``"other operation"`` pattern, an
    addition table's quantity at ``plan.matching_row`` divides ``number``, so that multiplying
    fits its pair, as ``_matching_rules`` describes: the divisor is drawn, with the gap, from
    those with room for the quantities on either side. A table that must hold both has
    ``number`` at a later place than the divisor, as the divisor is the smaller.

    Returns ``None`` if the quantities drawn hold ``number`` when they mustn't, or if
    ``population`` has no room for those that must: none at all, or after
    ``WRONG_TABLE_TRIES`` draws, none with uneven gaps, as for 4 among 2 to 6.
    """
    holding = plan.multiple_choice and plan.rule_in_table
    dividing = (
        plan.multiple_choice and plan.pattern == "other operation" and relation is Operation.ADD
    )
    # the (place, quantity) pairs a table must hold, as one of these sets, in increasing order
    fixings: list[tuple[tuple[int, int], ...]] = []
    # the rule's number itself is no divisor, staying out of the table unless held
    divisors = [
        quantity
        for quantity in (population if dividing else ())
        if quantity != number and not number % quantity
    ]
    if holding and number not in population:
        pass  # no room for the rule's number
    elif holding and dividing:
        fixings = [
            ((plan.matching_row, divisor), (place, number))
            for place in range(plan.matching_row + 1, PAIRS)
            for divisor in divisors
        ]
    elif holding:
        fixings = [((place, number),) for place in range(PAIRS)]
    elif dividing:
        fixings = [((plan.matching_row, divisor),) for divisor in divisors]
    if (holding or dividing) and not fixings:
        return None
    span = PAIRS - 1  # gaps between the quantities
    smaller: list[int] | None = None
    if plan.even_gap and fixings:
        placements = [
            (gap, fixing)
            for gap in EVEN_GAPS
            for fixing in fixings
            if all(
                quantity + (index - place) * gap in population
                for place, quantity in fixing
                for index in (0, span)
            )
            and len({quantity - place * gap for place, quantity in fixing}) == 1
        ]
        if placements:
            gap, ((place, quantity), *_) = random.choice(placements)
            smaller = [quantity + (index - place) * gap for index in range(PAIRS)]
    elif dividing:

        def bounded(fixing: tuple[tuple[int, int], ...]) -> list[tuple[int, int]]:
            """The fixed (place, quantity) pairs, between a bound past each end."""
            return [(-1, population[0] - 1), *fixing, (PAIRS, population[-1] + 1)]

        # those with room between each two fixed quantities for the places between
        roomy = [
            fixing
            for fixing in fixings
            if all(
                later - earlier >= later_place - place
                for (place, earlier), (later_place, later) in pairwise(bounded(fixing))
            )
        ]
        for _ in range(WRONG_TABLE_TRIES if roomy else 0):
            fixing = random.choice(roomy)
            drawn = [quantity for _, quantity in fixing]
            for (place, earlier), (later_place, later) in pairwise(bounded(fixing)):
                drawn += random.sample(range(earlier + 1, later), later_place - place - 1)
            drawn.sort()
            if _uneven(drawn):
                smaller = drawn
                break
    elif plan.even_gap:
        gaps = [gap for gap in EVEN_GAPS if span * gap < len(population)]
        if gaps:
            gap = random.choice(gaps)
            start = random.choice(population[: len(population) - span * gap])
            smaller = [start + index * gap for index in range(PAIRS)]
    elif holding:
        others = [quantity for quantity in population if quantity != number]
        for _ in range(WRONG_TABLE_TRIES):
            drawn = sorted([*random.sample(others, span), number])
            if _uneven(drawn):
                smaller = drawn
                break
    else:
        smaller = _smaller_quantities(population)
    if smaller is None or (plan.multiple_choice and not holding and number in smaller):
        return None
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


def _wrong_rule_kinds(
    operation: Operation, number: int, largest_number: int
) -> tuple[list[Rule], list[Rule]]:
    """
    Return the two kinds of wrong rule exams offer for a wrong table: the rule's number with
    another operation, and the rule's operation with a number up to ``WRONG_NUMBER_REACH`` away.
    Each is held only to ``largest_number``: a rule is kept if it adds or subtracts at least 1,
    or multiplies or divides by at least 2, and its table has at least ``SMALLEST_POPULATION``
    smaller quantities, as ``_wrong_population`` gives them. A table times 1 is left out, as its
    outputs, the same as its inputs, would stand out. Either kind can be empty, as times 2 has
    no near number when the largest number is 12, but not both: a multiplication or division
    rule's number is at most a sixth of the largest number, so adding it fits, and an addition
    or subtraction rule, at most the largest number less ``SMALLEST_POPULATION``, has a
    neighbour that fits.
    """

    def fits(rule_operation: Operation, rule_number: int) -> bool:
        relation = RELATIONS[rule_operation]
        lowest = 2 if relation is Operation.MULTIPLY else 1
        return (
            rule_number >= lowest
            and len(_wrong_population(relation, rule_number, largest_number)) >= SMALLEST_POPULATION
        )

    near = range(number - WRONG_NUMBER_REACH, number + WRONG_NUMBER_REACH + 1)
    other_operations = [
        (other, number) for other in Operation if other is not operation and fits(other, number)
    ]
    other_numbers = [
        (operation, nearby) for nearby in near if nearby != number and fits(operation, nearby)
    ]
    return other_operations, other_numbers


def _wrong_tables(
    pairs: NumberPairs,
    operation: Operation,
    number: int,
    larger: bool,
    slipped_cells: Collection[tuple[int, int]],
    limits: _Limits,
) -> tuple[NumberPairs, NumberPairs, NumberPairs] | None:
    """
    Return three wrong tables for a table to choose, within ``limits``, or ``None`` if the
    numbers leave no room for them.

    The first is the correct table with its columns swapped, so the numbers of each quantity sit
    under the other's heading: exams offer this mistake more than any other. The
    second, with ``slipped_cells``, is the correct table with a slip in each, as ``_slipped``
    makes it; else it follows a wrong rule from ``_wrong_rule_kinds``, each kind that has one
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
      such as addition's numbers, up to the largest number, against multiplication's; and equal
      totals, common for slips that cancel, would count only as not larger.
    It gives up after ``WRONG_TABLE_TRIES``: the smallest tables leave no smaller one.
    """
    total = _total(pairs)
    kinds = [kind for kind in _wrong_rule_kinds(operation, number, limits.largest_number) if kind]
    # the totals the second table may have: above the correct table's with ``larger``, else below
    sizes = range(total + 1, 2 * PAIRS * limits.largest_number + 1) if larger else range(total)
    for _ in range(WRONG_TABLE_TRIES):
        if slipped_cells:
            with_slips = _slipped(pairs, operation, number, slipped_cells, limits)
            if with_slips is not None and _total(with_slips) in sizes:
                return _swapped(pairs), with_slips, _swapped(with_slips)
            continue
        wrong_operation, wrong_number = random.choice(random.choice(kinds))
        population = _wrong_population(
            RELATIONS[wrong_operation], wrong_number, limits.largest_number
        )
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
    pairs: NumberPairs,
    operation: Operation,
    number: int,
    cells: Collection[tuple[int, int]],
    limits: _Limits,
) -> NumberPairs | None:
    """
    Return the correct table with a number miscomputed in each of ``cells``, each as (pair's
    index, column), the column 0 for the input and 1 for the output. Each is a slip in the step
    that finds it from the other number of its pair: for addition and subtraction, off by 1 or by
    10, as a slip in counting or regrouping does; for multiplication and division, the larger
    number of a pair off by the smaller or by the rule's number, a neighbouring fact, or off by 1
    or 2, a slip in counting on (2 times 3 as 7; 7 times 8 as 58, still even), each with even
    chance; and the smaller off by 1, a quotient one away.

    Returns ``None`` if a number leaves 1 to ``limits.largest_number``, or a column stops
    increasing or has two adjacent gaps equal: every correct table's columns increase with
    uneven gaps, so a table out of order or evenly spaced would give itself away.
    """
    made = [list(pair) for pair in pairs]
    for index, column in cells:
        smaller, larger = sorted(pairs[index])
        amounts: tuple[int, ...]
        if RELATIONS[operation] is Operation.ADD:
            amounts = (1, 10)
        elif pairs[index][column] == larger:
            amounts = (smaller, number, 1, 2)
        else:
            amounts = (1,)
        made[index][column] += random.choice((1, -1)) * random.choice(amounts)
    if not all(1 <= value <= limits.largest_number for pair in made for value in pair):
        return None
    for side in (0, 1):
        gaps = [after[side] - before[side] for before, after in pairwise(made)]
        if min(gaps) <= 0 or any(first == second for first, second in pairwise(gaps)):
            return None
    return tuple((input_, output) for input_, output in made)


def _shared_input_tables(
    pairs: NumberPairs, operation: Operation, number: int, plan: _Plan, limits: _Limits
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
    output must be a whole number from 1 to ``limits.largest_number``, as ``_apply`` describes,
    though not held to the sheet's other limits, and a wrong table's outputs must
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
    other_operations, other_numbers = _wrong_rule_kinds(operation, number, limits.largest_number)
    candidates = [
        (wrong_rule, table)
        for wrong_rule in other_operations + other_numbers
        if (table := _right_in_pairs(pairs, shared, *wrong_rule, limits.largest_number)) is not None
    ]
    random.shuffle(candidates)
    total = _total(pairs)
    needed = sum(kind == "rule" for kind, _ in plan.shared_kinds)
    for chosen in permutations(candidates, needed):
        made = _kind_tables(pairs, (operation, number), plan.shared_kinds, chosen, limits)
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
    limits: _Limits,
) -> tuple[list[NumberPairs], list[int]] | None:
    """
    Return the wrong tables of ``kinds``, as ``_shared_kinds`` describes them, from the correct
    table ``pairs`` following ``rule`` and the wrong rules' tables ``chosen``, one for each
    ``"rule"`` in order; and beside them, each table's source: the position, the correct table
    counting as 0, of the shown table it is a copy of with slips, or -1 for none. Returns
    ``None`` if a table's slips fail within ``limits``, as ``_slipped`` describes.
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
        cells = [(index, 1) for index in slips]
        table = _slipped(base, *base_rule, cells, limits) if slips else base
        if table is None:
            return None
        sources.append(source if kind != "rule" else -1)
        tables.append(table)
    return tables, sources


def _wrong_rules(
    pairs: NumberPairs, operation: Operation, number: int, plan: _Plan, limits: _Limits
) -> tuple[Rule, Rule, Rule] | None:
    """
    Return three wrong rules to choose from beside the rule, ``operation`` ``number``, of the
    table ``pairs``, in the pattern ``plan.pattern``, or ``None`` if the table leaves no room
    for the wrong numbers ``plan`` asks for.

    In every pattern, each operation and each number is in as many of the four rules as every
    other, so the rule isn't the one the others have most in common with:
    - ``"numbers"``: the rule's operation with three other numbers, so only the
      number tells them apart, the likeliest mistake;
    - ``"reverse"``: the inverse operation with the rule's number, and both operations with
      another number;
    - ``"other operation"``: a wrong rule that fits one pair, so one pair can't settle the
      rule, as ``_matching_rules`` describes.

    In the first two, the wrong numbers, three for ``"numbers"`` and one for ``"reverse"``, are
    at least ``WRONG_RULE_LOWEST``, or 2 for a "times as many" comparison, and:
    - ``plan.read_offs`` of them are numbers of the table, read off it, as in "costs 48 cents"
      for a table whose changes are 3, 8, 23 and 48;
    - the rest are the steps between the rows of an evenly spaced table, as many as fit, as
      "times 2" and "times 6" for 5, 7, 9, 11 and 15, 21, 27, 33; then numbers up to
      ``WRONG_NUMBER_REACH`` from the rule's. None of these is a number of the table.
    A number read off or a step, beside multiplying or dividing, is at most the largest number
    a rule of each such operation can have within ``limits``, as "times 45" would stand out;
    other wrong numbers are held to none of the sheet's limits, as exams' aren't. The caller
    puts the rule's number in the table with chance ``plan.read_offs`` in the count of wrong
    numbers, so whether a number is in the table points to the answer at most a quarter of the
    time. ``plan.rank`` of the wrong numbers are below the rule's number, the rest above, so its
    place among the numbers, chosen by the caller with even chance among those some rule can
    take, doesn't give it away.
    """
    if plan.pattern == "other operation":
        return _matching_rules(pairs, operation, number, plan, limits)
    count = WRONG_TABLES if plan.pattern == "numbers" else 1
    other = _INVERSES[operation] if plan.pattern == "reverse" else operation
    cap = min(
        (
            max(limits.rule_numbers[used], default=0)
            for used in {operation, other}
            if RELATIONS[used] is Operation.MULTIPLY
        ),
        default=None,
    )
    lowest = WRONG_RULE_LOWEST[operation]
    if plan.form is RuleForm.COMPARISON and RELATIONS[operation] is Operation.MULTIPLY:
        lowest = 2  # "1 times as many" doesn't read
    read_off, steps, near = _wrong_numbers(pairs, number, lowest, cap, plan.even_gap)
    choices = [
        (read, rest)
        for read in combinations(read_off, plan.read_offs)
        for rest in combinations(steps + near, count - plan.read_offs)
        if sum(value < number for value in read + rest) == plan.rank
    ]
    if not choices:
        return None
    most_steps = max(len(set(rest) & set(steps)) for _, rest in choices)
    read, rest = random.choice(
        [(read, rest) for read, rest in choices if len(set(rest) & set(steps)) == most_steps]
    )
    numbers = read + rest
    if plan.pattern == "numbers":
        first, second, third = numbers
        return (operation, first), (operation, second), (operation, third)
    (nearby,) = numbers
    return (other, number), (operation, nearby), (other, nearby)


def _wrong_numbers(
    pairs: NumberPairs, number: int, lowest: int, cap: int | None, even_gap: bool
) -> tuple[list[int], list[int], list[int]]:
    """
    Return the wrong numbers for a rule's number, ``number``, of the table ``pairs``, by kind,
    each in increasing order, as ``_wrong_rules`` describes them: the numbers of the table; the
    steps between its rows, with ``even_gap``, that aren't numbers of it; and the numbers up to
    ``WRONG_NUMBER_REACH`` from ``number`` that are neither. Each is at least ``lowest`` and
    isn't ``number``; the table's numbers and the steps are at most ``cap``, unless it is
    ``None``.
    """
    table = {value for pair in pairs for value in pair}

    def fits(candidate: int, capped: bool) -> bool:
        return (
            candidate != number
            and candidate >= lowest
            and not (capped and cap is not None and candidate > cap)
        )

    read_off = sorted(value for value in table if fits(value, True))
    steps: list[int] = []
    if even_gap:
        gaps = {pairs[1][side] - pairs[0][side] for side in (0, 1)} - table
        steps = sorted(gap for gap in gaps if fits(gap, True))
    near = [
        nearby
        for nearby in range(number - WRONG_NUMBER_REACH, number + WRONG_NUMBER_REACH + 1)
        if fits(nearby, False) and nearby not in table and nearby not in steps
    ]
    return read_off, steps, near


def _matching_rules(
    pairs: NumberPairs, operation: Operation, number: int, plan: _Plan, limits: _Limits
) -> tuple[Rule, Rule, Rule] | None:
    """
    Return three wrong rules to choose from beside the rule, ``operation`` ``number``, of the
    table ``pairs``: the matching rule, which fits the pair at ``plan.matching_row``, and a twin
    of each rule. So a student who checks one pair finds two rules that fit it, and must check
    another.

    The matching rule's operation is ``_MATCHING``'s, of the other kind going the same way, as
    adding and multiplying both make more. In a pair whose smaller quantity is s and larger L,
    a multiplying or dividing rule's matching number is L - s, as 4 and 12 fit both times 3 and
    plus 8; an adding or subtracting rule's is L / s, as 4 and 12 fit both plus 8 and times 3,
    so the caller puts a divisor of ``number`` at that pair, as ``_rule_quantities`` does. Two
    different rules fit at most one pair the same, so every other pair settles it. The matching
    number is never the rule's: they are equal only for 2 and 2, which the table leaves out.

    Each twin has its rule's operation and a wrong number for its rule's, at least
    ``WRONG_RULE_LOWEST``, of the kinds ``_wrong_rules`` gives. If ``plan.read_offs`` is 1, one
    twin, the matching rule's with ``plan.matching_read_off``, else the rule's, is read off the
    table, so a number of the table doesn't point to the rule's operation; the caller puts the
    rule's number in the table with chance ``plan.read_offs`` in three, the count of wrong
    numbers, as in the ``"numbers"`` pattern. Every other twin is a step between the table's
    rows, as many as fit, else a number up to ``WRONG_NUMBER_REACH`` from its rule's: a step on
    both twins offsets the rule's number being the step between outputs, as for times 4 when
    the inputs go up by 1. A number read off or a step beside multiplying or dividing is at
    most the largest number a rule of that operation can have within ``limits``; other wrong
    numbers are held to none of the sheet's limits. The rule's twin is below it with
    ``plan.rank`` 1, the matching rule's with ``plan.matching_rank`` 1, each above with 0, so
    the caller sets both with even chance. Whenever times and plus fit the same pair, the times
    number is the smaller, so a twin on either side keeps "times the smaller number" from
    picking out the answer. The four numbers differ, the matching number isn't a number of the
    table, and no twin fits a pair.

    Returns ``None`` if the matching number is a number of the table, or if no twins meet all
    of that.
    """
    other = _MATCHING[operation]
    smaller, larger = sorted(pairs[plan.matching_row])
    matching = larger - smaller if RELATIONS[operation] is Operation.MULTIPLY else larger // smaller
    if matching in {value for pair in pairs for value in pair}:
        return None

    def twins(
        twin_operation: Operation, value: int, below: bool, read: bool
    ) -> tuple[list[int], set[int]]:
        """The twins of the rule ``twin_operation`` ``value`` on its side, and the steps."""
        relation = RELATIONS[twin_operation]
        multiplying = relation is Operation.MULTIPLY
        cap = max(limits.rule_numbers[twin_operation], default=0) if multiplying else None
        read_off, steps, near = _wrong_numbers(
            pairs, value, WRONG_RULE_LOWEST[twin_operation], cap, plan.even_gap
        )
        found = [
            twin
            for twin in (read_off if read else steps + near)
            if (twin < value) == below
            and not any(
                _apply(twin_operation, twin, input_, limits.largest_number) == output
                for input_, output in pairs
            )
        ]
        return found, set(steps)

    reading = plan.read_offs == 1
    rule_twins, rule_steps = twins(
        operation, number, plan.rank == 1, reading and not plan.matching_read_off
    )
    matching_twins, matching_steps = twins(
        other, matching, plan.matching_rank == 1, reading and plan.matching_read_off
    )
    choices = [
        (rule_twin, matching_twin)
        for rule_twin in rule_twins
        for matching_twin in matching_twins
        if len({number, rule_twin, matching, matching_twin}) == 4
    ]
    if not choices:
        return None

    def step_count(choice: tuple[int, int]) -> int:
        return (choice[0] in rule_steps) + (choice[1] in matching_steps)

    most_steps = max(map(step_count, choices))
    rule_twin, matching_twin = random.choice(
        [choice for choice in choices if step_count(choice) == most_steps]
    )
    return (operation, rule_twin), (other, matching), (other, matching_twin)


def _right_in_pairs(
    pairs: NumberPairs,
    shared: Collection[int],
    operation: Operation,
    number: int,
    largest_number: int,
) -> NumberPairs | None:
    """
    Return the table with the inputs of ``pairs``, its outputs in the pairs at ``shared`` those
    of ``pairs``, and in every other pair its input ``operation`` ``number``. Returns ``None`` if
    an output isn't a whole number from 1 to ``largest_number``, or the outputs don't increase.
    """
    made: list[tuple[int, int]] = []
    for index, (input_, output) in enumerate(pairs):
        new_output = (
            output if index in shared else _apply(operation, number, input_, largest_number)
        )
        if new_output is None or (made and new_output <= made[-1][1]):
            return None
        made.append((input_, new_output))
    return tuple(made)


def _apply(operation: Operation, number: int, value: int, largest_number: int) -> int | None:
    """
    Return ``value`` ``operation`` ``number``, or ``None`` if that isn't a whole number from 1 to
    ``largest_number``.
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
    return result if 1 <= result <= largest_number else None


def _swapped(pairs: NumberPairs) -> NumberPairs:
    """Return the table with its inputs and outputs swapped."""
    return tuple((output, input_) for input_, output in pairs)


def _total(pairs: NumberPairs) -> int:
    """Return the sum of every number in the table."""
    return sum(input_ + output for input_, output in pairs)
