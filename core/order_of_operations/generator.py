"""
Random generation of order of operations questions: exams' ways of asking, written or as
multiple choice, and on a self-check tiles sheet, forms whose answer is a number the question
doesn't print. Wrong choices come from the common mistakes in
``core.arithmetic_expressions.mistakes``.
"""

import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, pairwise, product

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    Grouping,
    GroupSymbols,
    Number,
    NumberValue,
)
from core.arithmetic_expressions.evaluation import (
    Path,
    allowed_paths,
    at,
    calculate,
    calculation_paths,
    replaced,
    step,
    steps,
    value,
    worked,
)
from core.arithmetic_expressions.mistakes import (
    BrokenPart,
    Mistake,
    broken_parts,
    distributed,
    mistaken_steps,
    mistaken_values,
    without_group,
)
from core.arithmetic_expressions.random_expressions import (
    ExpressionLimits,
    NumberKind,
    combine,
    fill,
    numbers_in,
    random_expression,
    random_shape,
    with_numbers,
    within,
    written_levels,
)
from core.arithmetic_expressions.representation import (
    expression_pieces,
    expression_text,
    is_grouped,
    is_ungrouped,
)
from core.basic_operations.data import Operation
from core.order_of_operations.data import (
    ALL_HAVE,
    NONE_HAVE,
    TILE_TYPES,
    BothReasons,
    BracketsQuestionData,
    ErrorChoice,
    ErrorReason,
    FindErrorQuestionData,
    FirstChoice,
    FirstOperationQuestionData,
    FirstResultQuestionData,
    GroupName,
    HasValueQuestionData,
    NextStepQuestionData,
    NumberAndGroup,
    Order,
    OrderOfOperationsQuestion,
    Pair,
    PairValue,
    ParenthesesQuestionData,
    QuestionType,
    SheetSettings,
    Statement,
    StepBlankQuestionData,
    Then,
    Timing,
    ValueCountQuestionData,
    ValueQuestionData,
    WholeGroup,
    Why,
)
from core.order_of_operations.representation import (
    brackets_statement_text,
    error_reason_text,
    statement_text,
    tile_answer,
)
from core.question import FreeResponse, MultipleChoice, Question, with_every

# How many operations an expression has, by how deeply its groups nest, as exams' do
OPERATIONS = {0: range(2, 5), 1: range(2, 5), 2: range(3, 6)}
# Four expressions are shown at once, so they're short, as exams' are
HAS_VALUE_OPERATIONS = {1: range(2, 4), 2: range(3, 4)}
# Enough for wrong first operations, three or four steps, or two equivalent expressions
LONG_OPERATIONS = range(3, 6)
PARENTHESES_OPERATIONS = range(3, 5)  # one group of two numbers, two operations or more outside
BRACKETS_OPERATIONS = range(3, 5)  # two in the brackets, one operation or two outside
# How often the parentheses around the wrong two numbers is a wrong choice about the brackets.
# Without it, only two choices name a group first; with it always, the answer is too often the
# choice most like the others
REGROUPED_SHARE = 3 / 4
# How often a wrong choice about the parentheses has the answer's second operation, which would
# otherwise mostly be the only one of its kind
SHARED_SECOND_SHARE = 5 / 6
FRACTION_SHARE = 1 / 10  # the chance a problem has a fraction, when other kinds are ticked too
DECIMAL_SHARE = 1 / 3  # the chance a problem has decimals, when whole numbers are ticked too
WRONG_OPTIONS = 3  # beside each correct option
HAS_VALUE_SHOWN = 4  # expressions to choose from, or count
STEP_COUNTS = (3, 4)  # steps in a worked simplification with an error
TOGETHER_SHARE = 1 / 3  # the chance a step works every operation that may be worked next
FINISH_SHARE = 1 / 2  # the chance a step works out a line of two operations at once
# How often the step that two choices to "Find the error" name is the error's. The answer is then
# one of the two, and often the only one of them about a group, so it's under half the time
RIGHT_STEP_TWICE_SHARE = 2 / 5
# How often a wrong choice says what a pair comes to, not what should come first, where a right one
# could say either
VALUE_CLAIM_SHARE = 1 / 2
# How often a wrong choice names two errors, where a line has a reason that does: beside an answer
# that names two, which would otherwise be the only one, and beside one that names one
TWO_BESIDE_TWO_SHARE = 9 / 10
TWO_BESIDE_ONE_SHARE = 1 / 7
# How often that wrong choice takes two sentences where a line could give either, near how often an
# answer naming two errors does
TWO_SENTENCES_SHARE = 1 / 4
TRIES = 300  # draws for a question that fits before giving up
# The same for a question that as few as 1 expression in 60 fit: on what the parentheses or brackets
# show, with choices of the lengths asked for, or an error in a certain step, under large limits
RARE_TRIES = 1_000
DISTINCT_TRIES = 50  # draws for a question that doesn't repeat one already on the sheet
# shapes drawn for an expression with a given value before drawing another value, which may be
# easier to reach
TARGET_TRIES = 30
HAS_VALUE_COUNTS = range(HAS_VALUE_SHOWN + 1)  # how many of the expressions can have the value
HAS_VALUE = QuestionType.HAS_VALUE

# Mistakes a step of working can show with a reason: a part that should have been worked as a whole
ORDER_MISTAKES = (
    Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
    Mistake.GROUPS_IGNORED,
    Mistake.LEFT_TO_RIGHT,
    Mistake.FIRST_NUMBER_MULTIPLIED,
)
# Slips in a calculation's numbers, whose reason is the calculation's value
SLIPS = (Mistake.DECIMAL_PARTS_LEFT_OUT, Mistake.WHOLE_NUMBER_IN_NUMERATOR)
DEFAULT_SETTINGS = SheetSettings()
_FIRST = (Operation.MULTIPLY, Operation.DIVIDE)
_ADDING = (Operation.ADD, Operation.SUBTRACT)


def generate_order_of_operations_questions(
    count: int,
    question_types: Sequence[QuestionType],
    settings: SheetSettings = DEFAULT_SETTINGS,
    *,
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[OrderOfOperationsQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled, with
    expressions within ``settings``. No question repeats one already on the sheet unless the
    settings leave no other.

    Each is written, or with ``multiple_choice``, has lettered choices. With
    ``distinct_answers``, as the self-check tiles case needs, each is written in its tiles form
    (see ``_tile_question``) and no two answers are the same. "How many have the value?" can
    only have 0 to 4, so once those run out its place goes to the next ticked type that has a
    tiles form.

    Raises ``ValueError`` if ``question_types`` or ``settings.levels`` or ``settings.numbers``
    is empty, if both ``multiple_choice`` and ``distinct_answers`` are given, if
    ``distinct_answers`` is given with a type not in ``TILE_TYPES``, or if it asks for more
    questions than ``tile_answers_limit`` allows.
    """
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if not settings.levels or not settings.numbers:
        raise ValueError("At least one level of grouping and one kind of number are needed.")
    if multiple_choice and distinct_answers:
        raise ValueError("Multiple-choice questions have no answers to keep distinct.")
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    draw = _Draw(settings)
    if distinct_answers:
        return _tile_questions(types, question_types, draw, count)
    questions: list[OrderOfOperationsQuestion] = []
    for question_type in types:
        question = _question(question_type, draw, multiple_choice)
        for _ in range(DISTINCT_TRIES):
            if question.data not in (each.data for each in questions):
                break
            question = _question(question_type, draw, multiple_choice)
        questions.append(question)
    return questions


def tile_answers_limit(question_types: Sequence[QuestionType]) -> int | None:
    """
    Return the most questions with different answers the tiles forms of ``question_types`` can
    make, or ``None`` when that's more than any sheet asks: "How many have the value?" alone can
    only have 0 to 4, and every other tiles form gives a number from an expression.
    """
    if set(question_types) & set(TILE_TYPES) == {QuestionType.HAS_VALUE}:
        return len(HAS_VALUE_COUNTS)
    return None


class _Draw:
    """Drawing each problem's level of grouping, kind of number and group symbols from settings."""

    def __init__(self, settings: SheetSettings) -> None:
        self.settings = settings

    def level(self, grouped: bool = False) -> int:
        """
        Return a level of grouping from the settings', each with even chance; with ``grouped``,
        only those with a group, or 1 if there are none.
        """
        levels = [level for level in self.settings.levels if level or not grouped]
        return random.choice(levels or [1])

    def kind(self) -> NumberKind:
        """
        Return a kind of number from the settings': fractions in about ``FRACTION_SHARE`` of
        problems, decimals in about ``DECIMAL_SHARE`` of the rest, when whole numbers are ticked
        too.
        """
        numbers = self.settings.numbers
        others = [kind for kind in numbers if kind is not NumberKind.FRACTION]
        if NumberKind.FRACTION in numbers and (not others or random.random() < FRACTION_SHARE):
            return NumberKind.FRACTION
        if NumberKind.DECIMAL in others and (
            NumberKind.WHOLE not in others or random.random() < DECIMAL_SHARE
        ):
            return NumberKind.DECIMAL
        return NumberKind.WHOLE

    def brackets(self) -> bool:
        """Return whether a problem writes a group with a group inside in brackets."""
        match self.settings.symbols:
            case GroupSymbols.BRACKETS:
                return True
            case GroupSymbols.PARENTHESES:
                return False
            case GroupSymbols.MIXED:
                return random.random() < 1 / 2

    def limits(
        self,
        level: int,
        operations: range,
        kind: NumberKind | None = None,
        sign_before_implied: bool = False,
    ) -> ExpressionLimits:
        """Return an expression's limits: ``level``, ``operations``, and the settings' others."""
        return ExpressionLimits(
            levels=level,
            operations=operations,
            numbers=kind or self.kind(),
            largest_number=self.settings.largest_number,
            largest_multiplier=self.settings.largest_multiplier,
            implied=self.settings.implied,
            sign_before_implied=sign_before_implied,
        )


def _question(question_type: QuestionType, draw: _Draw, choices: bool) -> OrderOfOperationsQuestion:
    """Make a question of ``question_type``, with lettered choices if ``choices`` is set."""
    # drawn once, not per try, so the expressions a rank or step rules out don't skew them
    rank = random.randrange(WRONG_OPTIONS + 1)
    total = random.choice(STEP_COUNTS)
    error = random.randint(1, total)
    asks_parentheses = draw.level(grouped=True) == 1
    symbols = random.random() < 1 / 2
    # in words, a statement naming only two numbers first is always shorter than the answer about
    # the brackets
    shorter = random.randint(0 if symbols or asks_parentheses else 1, WRONG_OPTIONS)
    shared = random.random() < SHARED_SECOND_SHARE
    regroups = random.random() < REGROUPED_SHARE
    # where the choices about the brackets go, the answer 0 and ignoring the brackets 1; fewer
    # expressions have choices for a right "None of these", so drawn per try it would be rarer
    places = with_every(0, range(1, WRONG_OPTIONS + 1), kept=(1,))
    makers: dict[QuestionType, Callable[[], OrderOfOperationsQuestion | None]] = {
        QuestionType.VALUE: lambda: _value_question(draw, choices, rank),
        QuestionType.NEXT_STEP: lambda: _next_step_question(draw, choices),
        QuestionType.HAS_VALUE: lambda: _has_value_question(draw, choices),
        QuestionType.FIRST_OPERATION: lambda: _first_operation_question(draw, choices),
        QuestionType.PARENTHESES: lambda: (
            _parentheses_question(draw, choices, symbols, shorter, shared)
            if asks_parentheses
            else _brackets_question(draw, choices, symbols, shorter, regroups, places)
        ),
        QuestionType.FIND_ERROR: lambda: _find_error_question(draw, choices, total, error),
    }
    rare = question_type in (QuestionType.PARENTHESES, QuestionType.FIND_ERROR)
    tries = RARE_TRIES if rare else TRIES
    return _first_made(makers[question_type], tries)


def _first_made(
    make: Callable[[], OrderOfOperationsQuestion | None], tries: int = TRIES
) -> OrderOfOperationsQuestion:
    """
    Return the first question ``make`` makes in ``tries`` draws; it returns ``None`` when the
    expression it drew can't ask its question. Raises ``ValueError`` if none is made.
    """
    for _ in range(tries):
        question = make()
        if question is not None:
            return question
    raise ValueError("No question of this type fits these settings.")


def _value_question(draw: _Draw, choices: bool, rank: int = 0) -> OrderOfOperationsQuestion | None:
    """
    Make a question asking for an expression's value. With ``choices``, the wrong values are
    those the mistakes come to, one from each of three mistakes where they can be, and ``rank``
    of them below the answer, so the answer is as likely to be the smallest choice as the
    largest: most mistakes leave something out, so they'd mostly be smaller. ``None`` if the
    expression's mistakes can't give the answer that rank.
    """
    level = draw.level()
    limits = draw.limits(level, OPERATIONS[level])
    expression = random_expression(limits)
    answer = value(expression)
    data = ValueQuestionData(expression, draw.brackets(), answer)
    if not choices:
        return Question(data, FreeResponse())
    wrong = _wrong_values(expression, answer, limits.numbers)
    below = [each for each in wrong if each < answer][:rank]
    above = [each for each in wrong if each > answer][: WRONG_OPTIONS - rank]
    if len(below) + len(above) < WRONG_OPTIONS:
        return None
    return Question(data, with_every(answer, (*below, *above)))


def _next_step_question(
    draw: _Draw, choices: bool, two: bool | None = None
) -> OrderOfOperationsQuestion | None:
    """
    Make a question asking for an equivalent expression: with even chance, unless ``two`` says,
    one or two of them.

    One: written, the next step, which may work one operation or all those that may be worked
    next; with ``choices``, either of those against three wrong steps. Two: five expressions to
    circle or choose from, the next step and a later line of the working, and three wrong steps.
    Wrong steps are those the mistakes write from the expression, or from its next step, as
    an exam's 35 x 8 is from 28 + 7 x 8.
    """
    two = random.random() < 1 / 2 if two is None else two
    level = draw.level()
    limits = draw.limits(level, LONG_OPERATIONS if two else OPERATIONS[level])
    expression = random_expression(limits)
    brackets = draw.brackets()
    accepted = tuple(dict.fromkeys((step(expression), step(expression, together=True))))
    wrong = _wrong_steps(expression, limits, brackets)
    if not two:
        data = NextStepQuestionData(expression, brackets, accepted)
        if not choices:
            return Question(data, FreeResponse())
        if len(wrong) < WRONG_OPTIONS:
            return None
        correct = random.choice(accepted)
        chosen = wrong[:WRONG_OPTIONS]
        # the wrong steps can come from the step after, so they may have fewer operations left;
        # the right one mustn't be the only one with the most
        if _operation_count(correct) > max(_operation_count(each) for each in chosen):
            return None
        # the other accepted step and the lines after it are equivalent too, for "All of these"
        later = [line for line in steps(correct) if isinstance(line, Calculation)]
        more = [each for each in dict.fromkeys((*accepted, *later)) if each != correct]
        # a wrong step with the most operations stays beside a wrong last choice, for the same
        # reason
        most = max(chosen, key=_operation_count)
        response = with_every(correct, chosen, random.sample(more, len(more)), kept=(most,))
        return Question(data, response)
    first = random.choice(accepted)
    later = [line for line in steps(first) if isinstance(line, Calculation)]
    if not later or len(wrong) < WRONG_OPTIONS:
        return None
    lines: tuple[Expression, ...] = (first, random.choice(later))
    shown = [*lines, *wrong[:WRONG_OPTIONS]]
    random.shuffle(shown)
    data = NextStepQuestionData(expression, brackets, lines, tuple(shown))
    if not choices:
        return Question(data, FreeResponse())
    indexes = frozenset(index for index, each in enumerate(shown) if each in lines)
    return Question(data, MultipleChoice(tuple(shown), indexes))


def _has_value_question(
    draw: _Draw, choices: bool, count: int | None = None
) -> OrderOfOperationsQuestion | None:
    """
    Make a question about which of four expressions has a value, drawn as some expression's
    value is. With even chance it asks which has it, the others coming to it only by a common
    mistake, or which does NOT, the one coming to it only by a mistake (see ``_misleading``).
    With ``count``, for self-check tiles, it asks how many have it, and ``count`` of them do.
    Each expression has a group, so it has one to mistake.
    """
    level = draw.level(grouped=True)
    limits = draw.limits(level, HAS_VALUE_OPERATIONS[level])
    target = value(random_expression(limits))
    has = random.random() < 1 / 2
    having = count if count is not None else (1 if has else HAS_VALUE_SHOWN - 1)
    try:
        right = [random_expression(limits, target, TARGET_TRIES) for _ in range(having)]
    except ValueError:
        return None
    misleading = [_misleading(limits, target) for _ in range(HAS_VALUE_SHOWN - having)]
    wrong = [each for each in misleading if each is not None]
    shown = [*right, *wrong]
    if len(wrong) < len(misleading) or len(set(shown)) < HAS_VALUE_SHOWN:
        return None
    random.shuffle(shown)
    brackets = draw.brackets()
    if count is not None:
        return Question(
            ValueCountQuestionData(tuple(shown), target, brackets, count), FreeResponse()
        )
    answer = right[0] if has else wrong[0]
    if not choices:
        data = HasValueQuestionData(tuple(shown), target, has, brackets, answer)
        return Question(data, FreeResponse())
    # "All of these" (or, asking which does NOT, "None of them have this value") needs two more
    # like the answer: expressions with the value, or that come to it only by a mistake
    if has:
        try:
            more = [random_expression(limits, target, TARGET_TRIES) for _ in range(2)]
        except ValueError:
            more = []
        response = with_every(answer, wrong, _new(more, shown))
    else:
        found = [_misleading(limits, target) for _ in range(2)]
        more_wrong = _new([each for each in found if each is not None], shown)
        response = with_every(answer, right, more_wrong, (NONE_HAVE, ALL_HAVE))
    expressions = tuple(each for each in response.options if not isinstance(each, str))
    return Question(HasValueQuestionData(expressions, target, has, brackets, answer), response)


def _new(found: Sequence[Expression], shown: Sequence[Expression]) -> list[Expression]:
    """Return ``found`` without any already in ``shown`` or found before."""
    return [each for each in dict.fromkeys(found) if each not in shown]


def _misleading(limits: ExpressionLimits, target: NumberValue) -> Expression | None:
    """
    Return an expression within ``limits`` whose value isn't ``target`` but which comes to it
    with its groups ignored, or with even chance, worked left to right with its groups ignored,
    as an exam's (36 - 3) x 4 comes to 24 and 100 ÷ (2 ÷ 2) to 25. Its numbers are drawn so the
    expression without its groups has that value, then the groups put back. ``None`` if no
    such expression was found.
    """
    for _ in range(TARGET_TRIES):
        shape = random_shape(limits)
        placeholders = [number for _, number in numbers_in(shape)]
        signs = [(operation, False) for operation, _ in _signs(shape)]
        left_to_right = random.random() < 1 / 2
        flat = (
            _left_to_right(placeholders, signs) if left_to_right else combine(placeholders, signs)
        )
        filled = fill(flat, limits, target)
        if filled is None:
            continue
        candidate = with_numbers(shape, [number.value for _, number in numbers_in(filled)])
        mistake = Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT if left_to_right else Mistake.GROUPS_IGNORED
        if (
            within(candidate, limits)
            and written_levels(candidate, limits) == limits.levels
            and target in mistaken_values(candidate, mistake)
        ):
            return candidate
    return None


def _first_operation_question(
    draw: _Draw, choices: bool, result: bool = False
) -> OrderOfOperationsQuestion | None:
    """
    Make a question asking which operation is performed first, and why, of an expression with
    only one operation that can be first. With ``result``, for self-check tiles, it asks what
    number that operation gives instead.

    The wrong choices, each a pair of numbers written next to each other other than the right
    one, are as exams': the first pair reading left to right, and the first reading right to
    left; a multiplication or division "because multiplication should be performed before
    addition", which ignores the groups; and the misreadings that multiplication comes before
    division, or addition before subtraction, wherever one follows the other.
    """
    level = draw.level()
    expression = random_expression(draw.limits(level, LONG_OPERATIONS))
    paths = allowed_paths(expression)
    if len(paths) != 1:
        return None
    first = _pair_at(expression, paths[0])
    brackets = draw.brackets()
    if result:
        answer = calculate(first.operation, first.left, first.right)
        data = FirstResultQuestionData(expression, brackets, first, answer)
        return Question(data, FreeResponse())
    correct = FirstChoice(first, _why_first(expression, paths[0], brackets))
    data_first = FirstOperationQuestionData(expression, brackets, correct)
    if not choices:
        return Question(data_first, FreeResponse())
    wrong = _wrong_first_choices(expression, correct, brackets)
    if len(wrong) < WRONG_OPTIONS:
        return None
    # a wrong choice with the right choice's reason, where there is one, so the reason alone
    # doesn't pick it out: the one exam item has none, and only its right one names parentheses
    alike = [choice for choice in wrong if choice.why is correct.why]
    rest = [choice for choice in wrong if choice.why is not correct.why]
    chosen = random.sample(alike, 1) if alike else []
    chosen += random.sample(rest, min(len(rest), WRONG_OPTIONS - len(chosen)))
    if len(chosen) < WRONG_OPTIONS:
        return None
    return Question(data_first, with_every(correct, chosen))


def _why_first(expression: Expression, path: Path, brackets: bool) -> Why:
    """
    Return why the operation at ``path`` is performed first: it's in a group, whose symbols are
    named; else x and ÷ come before + and - when both are in the expression; else it's the first
    reading left to right.
    """
    for end in range(len(path), -1, -1):
        part = at(expression, path[:end])
        if is_grouped(part):
            if part.grouping is Grouping.BRACKETS and brackets:
                return Why.IN_BRACKETS
            return Why.IN_PARENTHESES
    operations = {operation for operation, _ in _signs(expression)}
    if _pair_at(expression, path).operation in _FIRST and operations & set(_ADDING):
        return Why.MULTIPLYING_FIRST
    return Why.LEFT_TO_RIGHT


def _wrong_first_choices(
    expression: Expression, correct: FirstChoice, brackets: bool
) -> list[FirstChoice]:
    """
    Return the wrong choices ``_first_operation_question`` describes, one per pair, each with a
    reason it has, the right choice's reason first where a pair has it. A pair across a group's
    edge, such as 4 x 72 in 4(72 - 6), is said to be in the group.
    """
    first = correct.pair
    pairs = [pair for pair, _ in _pairs(expression)]
    numbers = numbers_in(expression)
    candidates = [
        FirstChoice(pairs[0], Why.LEFT_TO_RIGHT),
        FirstChoice(pairs[-1], Why.RIGHT_TO_LEFT),
    ]
    for index, (pair, own) in enumerate(_pairs(expression)):
        touched = _touched_group(expression, numbers[index][0], numbers[index + 1][0], brackets)
        if own is None and touched is not None:
            candidates.append(FirstChoice(pair, touched))
    adding = [pair.operation for pair in pairs if pair.operation in _ADDING]
    multiplying = [pair for pair in pairs if pair.operation in _FIRST]
    if adding and multiplying:
        candidates.append(FirstChoice(multiplying[0], Why.BEFORE, adding[0]))
        # the rule, true, of a x or ÷ that isn't first: a group's, or one to its left, is
        candidates += [FirstChoice(pair, Why.MULTIPLYING_FIRST) for pair in multiplying]
    for index, pair in enumerate(pairs):
        earlier = {each.operation for each in pairs[:index]}
        if pair.operation is Operation.MULTIPLY and Operation.DIVIDE in earlier:
            candidates.append(FirstChoice(pair, Why.BEFORE, Operation.DIVIDE))
        if pair.operation is Operation.ADD and Operation.SUBTRACT in earlier:
            candidates.append(FirstChoice(pair, Why.BEFORE, Operation.SUBTRACT))
    random.shuffle(candidates)
    candidates.sort(key=lambda candidate: candidate.why is not correct.why)
    found: dict[Pair, FirstChoice] = {}
    for candidate in candidates:
        if candidate.pair != first and candidate.pair not in found:
            found[candidate.pair] = candidate
    return list(found.values())


def _touched_group(expression: Expression, first: Path, second: Path, brackets: bool) -> Why | None:
    """
    Return the reason naming the group that holds one of the numbers at ``first`` and
    ``second`` but not the other, the innermost such group, or ``None`` if there is none.
    """
    for path, other in ((first, second), (second, first)):
        for end in range(len(path), 0, -1):
            part = at(expression, path[:end])
            if is_grouped(part) and other[:end] != path[:end]:
                if part.grouping is Grouping.BRACKETS and brackets:
                    return Why.IN_BRACKETS
                return Why.IN_PARENTHESES
    return None


def _parentheses_question(
    draw: _Draw, choices: bool, timing: bool, shorter: int, shared: bool
) -> OrderOfOperationsQuestion | None:
    """
    Make a question asking what the parentheses indicate, in an expression whose only group is
    two numbers, next to a number, with two operations or more outside it, and whose value the
    parentheses change, as exams' are.

    Multiple choice asks "What do these parentheses indicate?", answered with the group's
    operation before the one beside it ("Subtract 6 from 72 before multiplying by 4"), or with
    ``timing``, "Which statement is true?", answered "...indicate that 72 - 6 should be solved
    first". Written, it always asks the first. Wrong choices are exams' kinds: an operation
    across the group's edge first ("Multiply 4 by 72 before subtracting 6"), an operation
    outside it first ("Divide 10 by 5 before adding 4", or "...before subtracting 6 from 72"),
    and for the statements, the group last, and other pairs first and last, so no pair is named
    a different number of times from the rest.

    Without ``timing``, ``shorter`` of the wrong choices are shorter than the answer, any choice
    naming its first result to fit, and ``shared`` says whether one of them has the answer's
    second operation, so neither gives the answer away. ``None`` if the expression's can't.
    """
    limits = draw.limits(1, PARENTHESES_OPERATIONS)
    expression = random_expression(limits)
    groups = [path for path in calculation_paths(expression) if is_grouped(at(expression, path))]
    if len(groups) != 1 or not groups[0]:
        return None
    group_path = groups[0]
    group = at(expression, group_path)
    parent = at(expression, group_path[:-1])
    assert isinstance(group, Calculation) and isinstance(parent, Calculation)
    beside = parent.left if group_path[-1] else parent.right
    if not (
        isinstance(group.left, Number)
        and isinstance(group.right, Number)
        and isinstance(beside, Number)
        and _written_parentheses(expression) == 1
        and mistaken_values(expression, Mistake.GROUPS_IGNORED)
    ):
        return None
    inside = Pair(group.left.value, group.operation, group.right.value)
    then = Then(parent.operation, beside.value, result_left=group_path[-1] == 0)
    order = Order(inside, then)
    if not choices:
        return Question(ParenthesesQuestionData(expression, True, order), FreeResponse())
    pairs = _pairs(expression)
    in_group = {(*group_path, 0), (*group_path, 1)}
    numbers = numbers_in(expression)
    across: list[tuple[int, Pair]] = []  # pairs with one number in the group
    outside: list[tuple[int, Pair]] = []  # pairs with neither
    for index, (pair, _) in enumerate(pairs):
        inner = [path in in_group for path in (numbers[index][0], numbers[index + 1][0])]
        if any(inner) and not all(inner):
            across.append((index, pair))
        elif not any(inner):
            outside.append((index, pair))
    if not timing:
        orders = [
            _across_first(pair, inside, numbers[index][0] in in_group) for index, pair in across
        ]
        for index, pair in outside:
            orders.append(Order(pair, _next_operation(pairs, numbers, index)))
            if pair != inside:
                orders.append(Order(pair, inside))
        wrong = [
            each
            for each in dict.fromkeys(orders)
            if each != order and _statement_fits(each, limits.numbers)
        ]
        sets = [
            (order, *chosen)
            for chosen in combinations(wrong, WRONG_OPTIONS)
            if shared == any(each.then.operation is parent.operation for each in chosen)
        ]
        worded = _worded_to_fit(sets, statement_text, shorter)
        if worded is None:
            return None
        order, *rest = worded
        return Question(ParenthesesQuestionData(expression, True, order), with_every(order, rest))
    answer: Statement = Timing(inside, first=True)
    others = [
        pair
        for _, pair in across + outside
        if pair != inside and _statement_fits(Timing(pair, True), limits.numbers)
    ]
    if not others:
        return None
    # another pair named twice, first and last, as the group's pair is, or the group's pair
    # named once, as another is, so a pair named a different number of times isn't the key
    named_twice = random.choice(others)
    statements: list[Statement] = [Timing(named_twice, True), Timing(named_twice, False)]
    remaining = [pair for pair in others if pair != named_twice]
    if remaining and random.random() < 1 / 2:
        statements.append(Timing(random.choice(remaining), first=random.random() < 1 / 2))
    else:
        statements.append(Timing(inside, first=False))
    return Question(
        ParenthesesQuestionData(expression, True, answer), with_every(answer, statements)
    )


def _brackets_question(
    draw: _Draw,
    choices: bool,
    symbols: bool,
    shorter: int,
    regroups: bool,
    places: MultipleChoice[int | str],
) -> OrderOfOperationsQuestion | None:
    """
    Make a question asking what the brackets indicate, in an expression whose brackets hold a
    number and a group of two numbers, its only other group, next to a number, and whose value
    changes without the brackets: [45 - (6 + 3)] x 27. The choices are in words, or with
    ``symbols``, in symbols.

    The answer is the brackets' operation before the one beside them: "Subtract the sum of 6 and
    3 from 45 before multiplying by 27". One wrong choice is always ignoring the brackets,
    "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45", as only it names
    the inner group in its first operation, as the answer does. With ``regroups``, another has
    the parentheses around the wrong two numbers, "Add 3 to the difference of 45 and 6 before
    multiplying by 27", and comes to a different value. The rest are: only the brackets' number
    multiplied, "Multiply 45 by 27 before..."; what the inner group indicates, "Add 6 and 3
    before subtracting the sum from 45"; where there is one, an operation outside the brackets
    first; and without ``regroups``, an operation across the inner group's edge first, ignoring
    it, "Subtract 6 from 45 before adding 3", unless that comes to the brackets' value.

    ``shorter`` of the wrong choices are shorter than the answer, so its length doesn't give it
    away: it mostly ends "multiplying by 27" where theirs end "adding 3", so it would be the
    longest about half the time. Any choice may name its first result to fit, "multiplying the
    result by 27".

    ``places`` holds the lettered choices by number, with any last choice: 0 the answer, 1
    ignoring the brackets, then the other wrong ones. Without 0, "None of these" is right, and
    what the inner group indicates isn't offered: it's true of the inner group, and nothing
    better is there. ``None`` if no wording of the expression's choices fits.
    """
    limits = draw.limits(2, BRACKETS_OPERATIONS)
    expression = random_expression(limits)
    groups = [path for path in calculation_paths(expression) if is_grouped(at(expression, path))]
    if len(groups) != 2 or _written_parentheses(expression) != 2:
        return None
    outer_path, inner_path = sorted(groups, key=len)
    if not outer_path or inner_path[:-1] != outer_path:
        return None
    outer, inner = at(expression, outer_path), at(expression, inner_path)
    parent = at(expression, outer_path[:-1])
    assert isinstance(outer, Calculation) and isinstance(inner, Calculation)
    assert isinstance(parent, Calculation)
    inner_left, outer_left = inner_path[-1] == 0, outer_path[-1] == 0
    number = outer.right if inner_left else outer.left
    beside = parent.right if outer_left else parent.left
    if not (
        isinstance(inner.left, Number)
        and isinstance(inner.right, Number)
        and isinstance(number, Number)
        and isinstance(beside, Number)
        and value(without_group(expression, outer_path)) != value(expression)
    ):
        return None
    inside = Pair(inner.left.value, inner.operation, inner.right.value)
    group = (
        NumberAndGroup(inside, outer.operation, number.value)
        if inner_left
        else NumberAndGroup(number.value, outer.operation, inside)
    )
    answer_then = Then(parent.operation, beside.value, result_left=outer_left)
    answer = Order(group, answer_then)
    data = BracketsQuestionData(expression, draw.brackets(), answer, symbols=choices and symbols)
    if not choices:
        return Question(data, FreeResponse())
    # the number beside the brackets worked first with the inner group, then with the number
    with_inner = Order(
        NumberAndGroup(inside, parent.operation, beside.value)
        if outer_left
        else NumberAndGroup(beside.value, parent.operation, inside),
        Then(outer.operation, number.value, result_left=inner_left),
    )
    with_number = Order(
        Pair(number.value, parent.operation, beside.value)
        if outer_left
        else Pair(beside.value, parent.operation, number.value),
        Then(outer.operation, inside, result_left=not inner_left),
    )
    across = (
        Pair(inside.right, outer.operation, number.value)
        if inner_left
        else Pair(number.value, outer.operation, inside.left)
    )
    numbers = numbers_in(expression)
    outside = [
        pair
        for index, (pair, _) in enumerate(_pairs(expression))
        if all(path[: len(outer_path)] != outer_path for path, _ in numbers[index : index + 2])
    ]
    # the parentheses around the bracket's other two numbers: [(45 - 6) + 3] x 27
    regrouped = Order(
        NumberAndGroup(inside.left, inside.operation, across)
        if inner_left
        else NumberAndGroup(across, inside.operation, inside.right),
        answer_then,
    )
    regrouped_fits = _statement_fits(
        Order(across, answer_then), limits.numbers
    ) and _statement_fits(regrouped, limits.numbers)
    # as [(1 + 2) + 6] does for [1 + (2 + 6)]: working across the inner group's edge isn't wrong
    comes_to_same = regrouped_fits and _first_value(regrouped) == _first_value(answer)
    across_first = _across_first(across, inside, group_first=inner_left)
    inner_first = Order(inside, Then(outer.operation, number.value, result_left=inner_left))
    candidates = [
        with_number,
        *([] if comes_to_same else [across_first]),
        *([inner_first] if 0 in places.options else []),
        *(Order(pair, group) for pair in outside),
    ]
    if not _statement_fits(with_inner, limits.numbers):
        return None
    wrong = [each for each in candidates if _statement_fits(each, limits.numbers)]
    pairs: Iterable[tuple[Order, ...]]
    if regroups:
        if not regrouped_fits or comes_to_same:
            return None
        # not beside across_first, the same misreading, which would make the answer too typical
        pairs = [(regrouped, each) for each in wrong if each != across_first]
    else:
        pairs = combinations(wrong, WRONG_OPTIONS - 1)
    worded = _worded_to_fit(
        [(answer, with_inner, *pair) for pair in pairs],
        lambda each: brackets_statement_text(data, each),
        shorter,
    )
    if worded is None:
        return None
    options = tuple(each if isinstance(each, str) else worded[each] for each in places.options)
    return Question(
        replace(data, answer=worded[0]), MultipleChoice(options, places.correct_indexes)
    )


def _worded_to_fit(
    sets: Sequence[tuple[Order, ...]], text: Callable[[Order], str], shorter: int
) -> tuple[Order, ...] | None:
    """
    Return one of ``sets`` of choices, each with its answer first and no first result named,
    worded so that ``shorter`` of the others are shorter than the answer, as ``text`` writes
    them, and none is its length. A set with two choices that say the same is left out, before
    naming a result could make them read differently: both 5 + 6 in (5 + 6) x 2 x 5 + 6 come
    "before multiplying by 2". ``None`` if no wording of any set fits.
    """
    fitting: list[tuple[Order, ...]] = []
    for choices in sets:
        if len({text(each) for each in choices}) < len(choices):
            continue
        for worded in product(*map(_wordings, choices)):
            length, *others = (len(text(each)) for each in worded)
            if length not in others and shorter == sum(other < length for other in others):
                fitting.append(worded)
    return random.choice(fitting) if fitting else None


def _wordings(statement: Order) -> list[Order]:
    """
    Return ``statement`` as given, and where its first result goes unsaid, naming it:
    "...before adding 5" and "...before adding 5 to the product".
    """
    then = statement.then
    if isinstance(then, Then) and (
        then.result_left or then.operation in (Operation.ADD, Operation.MULTIPLY)
    ):
        return [statement, replace(statement, then=replace(then, names_result=True))]
    return [statement]


def _across_first(pair: Pair, inside: Pair, group_first: bool) -> Order:
    """
    Return the statement that ``pair``, across the group's edge, comes first, then the group's
    operation with its other number: "Multiply 4 by 72 before subtracting 6" for 4(72 - 6), or
    "Divide 2 by 2 before adding 8" for (8 + 2) ÷ 2. ``group_first`` says the pair's first
    number is the group's.
    """
    if group_first:
        return Order(pair, Then(inside.operation, inside.left, result_left=False))
    return Order(pair, Then(inside.operation, inside.right, result_left=True))


def _next_operation(
    pairs: Sequence[tuple[Pair, Path | None]],
    numbers: Sequence[tuple[Path, Number]],
    index: int,
) -> Then:
    """
    Return the operation written after the pair at ``index``, with its number, as done next
    ("Divide 10 by 5 before adding 4"), or before it if the pair is last.
    """
    if index + 1 < len(pairs):
        return Then(pairs[index + 1][0].operation, numbers[index + 2][1].value, result_left=True)
    return Then(pairs[index - 1][0].operation, numbers[index - 1][1].value, result_left=False)


def _statement_fits(statement: Statement, kind: NumberKind) -> bool:
    """
    Return whether every operation ``statement`` names both sides of can be done by a student of
    its numbers: no subtraction below 0, no division by 0, and no division with a remainder for
    whole numbers, or with more than two decimal places for decimals, as the right statement
    never has one. What is done next with a first result isn't checked: "Multiply the sum of 6
    and 3 by 27 before subtracting the result from 45" fits, though 45 - 243 is below 0.
    """
    pairs: list[Pair | NumberAndGroup] = [
        statement.pair if isinstance(statement, Timing) else statement.first
    ]
    if isinstance(statement, Order) and not isinstance(statement.then, Then):
        pairs.append(statement.then)
    for pair in pairs:
        left, right = _side_value(pair.left), _side_value(pair.right)
        if pair.operation is Operation.SUBTRACT and left < right:
            return False
        if pair.operation is Operation.DIVIDE:
            if right == 0:
                return False
            quotient = Fraction(left) / Fraction(right)
            places = {NumberKind.WHOLE: 1, NumberKind.DECIMAL: 100}.get(kind)
            if places is not None and (quotient * places).denominator != 1:
                return False
    return True


def _first_value(order: Order) -> NumberValue:
    """Return the value of what ``order`` says is done first."""
    first = order.first
    return calculate(first.operation, _side_value(first.left), _side_value(first.right))


def _side_value(side: NumberValue | Pair) -> NumberValue:
    """Return the value of one side of an operation, a number or a group of two."""
    if isinstance(side, Pair):
        return calculate(side.operation, side.left, side.right)
    return side


def _find_error_question(
    draw: _Draw, choices: bool, total: int, error: int
) -> OrderOfOperationsQuestion | None:
    """
    Make a question showing an expression simplified in ``total`` steps, the one numbered
    ``error`` wrong, and asking in which step the error first appears, and why. The caller draws
    them, so each step is equally likely to hold the error; ``None`` if this expression can't
    have it there. The steps before it are right; the wrong step is a step a mistake writes,
    or for the last, the value a mistake comes to, from two operations or more; the steps after
    it are worked correctly from the wrong line. A step works one operation, every one that may
    be worked next, or a line of two at once. The reason is the part the mistake broke up: a
    group, which should have been multiplied, say, as a whole, or a x or ÷, which should have
    come before the operation beside it. A step that broke up two or more gives them all
    (``_broken_reason``). For a slip in a calculation's numbers, the reason is the value. The right
    step works an operation in what the reason names, or names first (``_corrected``).

    Where a x or ÷ comes just before a multiplication without its sign, as in 60 ÷ 6[2 + 8],
    the steps are kept only if the step holding the error is the same read either way.

    The choices name three steps, one of them twice (``_wrong_error_choices``).
    """
    level = draw.level()
    # Every step works an operation or more, so an expression too short for the error's step
    # could never be drawn with it: one operation for each step before the error, the error's,
    # and one for each step after it, or in the last step, a line of two operations or more to
    # go wrong in. Drawing only long enough expressions leaves the others' chances as they were.
    fewest = total + 1 if error == total else total
    operations = range(max(fewest, LONG_OPERATIONS.start), LONG_OPERATIONS.stop)
    limits = draw.limits(level, operations, sign_before_implied=draw.settings.implied)
    expression = random_expression(limits)
    brackets = draw.brackets()
    made = _wrong_working(expression, limits, total, error, brackets)
    if made is None:
        return None
    lines, answer, corrected = made
    shown = (expression, *lines)
    if not _same_error_either_way(shown, error):
        return None
    sign_before_implied = any(
        written_levels(line, replace(limits, sign_before_implied=False)) is None
        for line in (*shown, *corrected)
    )
    data = FindErrorQuestionData(
        expression, lines, brackets, answer, corrected, sign_before_implied
    )
    if not choices:
        return Question(data, FreeResponse())
    wrong = _wrong_error_choices(shown, error, answer, limits.numbers, brackets)
    return Question(data, with_every(answer, wrong))


def _wrong_working(
    expression: Expression, limits: ExpressionLimits, total: int, error: int, brackets: bool
) -> tuple[tuple[Expression, ...], ErrorChoice, tuple[Expression, ...]] | None:
    """
    Return ``total`` lines simplifying ``expression`` with the error in line ``error``, as
    ``_find_error_question`` describes, the right choice, and what line ``error`` should be, in
    one version or two; ``None`` if this expression can't have its error there.
    """
    line = expression
    lines: list[Expression] = []
    for _ in range(error - 1):
        if not isinstance(line, Calculation):
            return None
        line = _next_line(line)
        lines.append(line)
    before = line
    if not isinstance(before, Calculation):
        return None
    last = error == total
    if last and _operation_count(before) < 2:
        return None
    candidates: list[tuple[Expression, Mistake]] = []
    for mistake in (*ORDER_MISTAKES, *(() if last else SLIPS)):
        if last:
            found: Iterable[Expression] = (
                Number(each)
                for each in mistaken_values(before, mistake)
                if _fits_value(each, limits)
            )
        else:
            found = (
                each
                for each in mistaken_steps(before, mistake)
                if isinstance(each, Calculation) and _shows(each, limits)
            )
        candidates += [(each, mistake) for each in found]
    if not candidates:
        return None
    wrong, mistake = random.choice(candidates)
    rest = _working_to_number(wrong, total - error)
    if rest is None or not all(_shows(each, limits) for each in rest):
        return None
    lines += [wrong, *rest]
    if mistake in SLIPS:
        slipped = _slipped(before, wrong)
        if slipped is None:
            return None
        pair = _pair_at(before, slipped)
        slip = PairValue(pair, calculate(pair.operation, pair.left, pair.right))
        return tuple(lines), ErrorChoice(error, slip), (_worked_in(before, slipped),)
    parts = broken_parts(before, wrong, mistake)
    found_reason = _broken_reason(before, parts, brackets)
    if found_reason is None:
        return None
    reason, named = found_reason
    if last:
        corrected: tuple[Expression, ...] = (Number(value(before)),)
    else:
        corrected = _corrected(before, named, parts, limits)
    return tuple(lines), ErrorChoice(error, reason), corrected


def _corrected(
    line: Expression, named: Path, parts: Sequence[BrokenPart], limits: ExpressionLimits
) -> tuple[Expression, ...]:
    """
    Return what the step after ``line`` that broke up ``parts`` should be: an operation worked in
    the part at ``named``, which its reason names first. Before it, where the first group broken
    up can be ``distributed``, comes that version, with an operation worked in the group's terms.
    A group the reason names second, 5 + 3 in 3 + 4 x 6 + [2(5 + 3)], has its terms left, and the
    first thing named worked: 3 + 24 + [2 x 5 + 2 x 3].
    """
    corrected = (_worked_in(line, named),)
    groups = [part.path for part in parts if is_grouped(at(line, part.path))]
    spread = distributed(line, groups[0]) if groups else None
    if spread is None or not _shows(spread, limits):
        return corrected
    named_first = groups[0][: len(named)] == named
    return _worked_in(spread, groups[0][:-1] if named_first else named), *corrected


def _worked_in(line: Expression, part: Path) -> Expression:
    """Return ``line`` with the first operation of its part at ``part`` worked."""
    return replaced(line, part, step(at(line, part)))


def _broken_reason(
    line: Expression, parts: Sequence[BrokenPart], brackets: bool
) -> tuple[Order | WholeGroup | BothReasons, Path] | None:
    """
    Return why breaking up ``parts`` of ``line``, each after those inside it, is an error, and
    the path of the group or operation it names first: each part's own reason
    (``_part_reason``), the outer part's first.

    A x or ÷ around a group already named takes no reason of its own, as what's done next with
    the group's result says it: in 900 - 2(21 + 3) written 900 - 42 + 3, the group "needs to be
    multiplied by 2 and subtracted from 900". It does take one where what's before it was combined
    too early, since the order is an error of its own there: in 28 + 7 x (12 - 4) written
    35 x 12 - 4, 7 x (12 - 4) comes before adding 28. A + or - around a group always does: in
    100 - [4 - (3 - 2)], it isn't 3 - 2 that's subtracted from 100.

    Two groups in the same symbols, as in (25 - 10)(2 + 7), are each named by what's in them;
    where that says the same of both, one reason is given.

    ``None`` if there are no parts, if more than two reasons are left, or if one can't be given.
    """
    # each with the path it reaches, and the path of what it names
    given: list[tuple[Path, Order | WholeGroup, Path]] = []
    for part in parts:
        path, whole = part.path, at(line, part.path)
        assert isinstance(whole, Calculation)
        own = _part_reason(line, path, brackets)
        inside, group, named = given[-1] if given else ((), None, ())
        if (
            isinstance(group, WholeGroup)
            and inside[:-1] == path
            and whole.operation in _FIRST
            and (own is None or not part.too_early)
        ):
            then = _then(line, path)
            if then is None:
                return None
            given[-1] = (path, replace(group, later=(*group.later, then)), named)
        elif own is None:
            return None
        else:
            given.append((path, *own))
    match sorted(given, key=lambda each: each[0]):
        case [(_, reason, named)]:
            return reason, named
        case [(_, WholeGroup() as first, named), (_, WholeGroup() as second, other)] if (
            first.symbols is second.symbols
        ):
            one, two = at(line, named), at(line, other)
            assert isinstance(one, Calculation) and isinstance(two, Calculation)
            first_named = replace(first, expression=one)
            second_named = replace(second, expression=two)
            # the same sentence says both of (1 + 2) + (1 + 2)
            if error_reason_text(first_named) == error_reason_text(second_named):
                return first, named
            return BothReasons(first_named, second_named), named
        case [(_, first, named), (_, second, _)]:
            return BothReasons(first, second), named
    return None


def _part_reason(
    line: Expression, part: Path, brackets: bool
) -> tuple[Order | WholeGroup, Path] | None:
    """
    Return why breaking up the part of ``line`` at ``part`` is an error, and the path of what that
    names: a group is worked with as a whole, and a x or ÷ without symbols comes before the
    operation beside it. Of several in a row, 4 x 6 ÷ 2 in 3 + 4 x 6 ÷ 2, that's the first.
    ``None`` if an operation in it has a side that isn't a number or two, or if a row is
    subtracted or divided by, as in 30 - 4 x 3 x 2: "before subtracting the product from 30" would
    be the wrong product. Also for a product that's multiplied, as 5 x (8 - 6)3 may be multiplied
    in any order.
    """
    then, broken = _then(line, part), at(line, part)
    assert isinstance(broken, Calculation)
    if then is None:
        return None
    if is_grouped(broken):
        return WholeGroup(_group_name(line, part, brackets), then), part
    if is_ungrouped(broken.left) and then.operation in (Operation.SUBTRACT, Operation.DIVIDE):
        return None
    if broken.operation is then.operation is Operation.MULTIPLY:
        return None
    while is_ungrouped(broken.left):
        broken, part = broken.left, (*part, 0)
    first = _pair_or_group(broken, brackets)
    return None if first is None else (Order(first, then), part)


def _then(line: Expression, part: Path) -> Then | None:
    """
    Return what is done with the part of ``line`` at ``part``, the operation on it and the part
    beside it; ``None`` if that part isn't a number or two.
    """
    beside = at(line, part[:-1])
    assert isinstance(beside, Calculation)
    other = _number_or_pair(beside.left if part[-1] else beside.right)
    return None if other is None else Then(beside.operation, other, result_left=part[-1] == 0)


def _number_or_pair(expression: Expression) -> NumberValue | Pair | None:
    """
    Return a number's value, or a calculation on two numbers as a pair, with its sign left out
    where it is in ``expression``; ``None`` for others.
    """
    match expression:
        case Number(number):
            return number
        case Calculation(operation, Number(left), Number(right)):
            return Pair(left, operation, right, expression.implied)
    return None


def _pair_or_group(calculation: Calculation, brackets: bool) -> Pair | NumberAndGroup | None:
    """
    Return ``calculation`` on two numbers, or on a number and a group of two, in brackets only
    with ``brackets``; ``None`` for any other.
    """
    left, right = _number_or_pair(calculation.left), _number_or_pair(calculation.right)
    if left is None or right is None:
        return None
    if not isinstance(left, Pair) and not isinstance(right, Pair):
        return Pair(left, calculation.operation, right, calculation.implied)
    group = calculation.left if isinstance(left, Pair) else calculation.right
    if not is_grouped(group) or (isinstance(left, Pair) and isinstance(right, Pair)):
        return None
    symbols = group.grouping if brackets else Grouping.PARENTHESES
    return NumberAndGroup(left, calculation.operation, right, symbols, calculation.implied)


def _group_name(line: Expression, group: Path, brackets: bool) -> GroupName:
    """
    Return what a sentence calls the symbols of the group of ``line`` at ``group``; without
    ``brackets``, all are parentheses, so one inside another is the inner ones.
    """
    whole = at(line, group)
    assert isinstance(whole, Calculation)
    if brackets:
        in_brackets = whole.grouping is Grouping.BRACKETS
        return GroupName.BRACKETS if in_brackets else GroupName.PARENTHESES
    if any(path and is_grouped(at(whole, path)) for path in calculation_paths(whole)):
        return GroupName.OUTER_PARENTHESES
    if any(is_grouped(at(line, group[:end])) for end in range(len(group))):
        return GroupName.INNER_PARENTHESES
    return GroupName.PARENTHESES


def _next_line(line: Calculation) -> Expression:
    """
    Return the line after ``line`` in a worked simplification: with ``FINISH_SHARE`` chance for
    a line of two operations or fewer, its value; else a step working one operation, or with
    ``TOGETHER_SHARE`` chance, every operation that may be worked next.
    """
    if _operation_count(line) <= 2 and random.random() < FINISH_SHARE:
        return Number(value(line))
    return step(line, together=random.random() < TOGETHER_SHARE)


def _working_to_number(start: Expression, count: int) -> tuple[Expression, ...] | None:
    """Return ``count`` lines working ``start`` correctly to a number, ``None`` if none is found."""
    for _ in range(TRIES // 10):
        lines: list[Expression] = []
        line = start
        while isinstance(line, Calculation) and len(lines) < count:
            line = _next_line(line)
            lines.append(line)
        if len(lines) == count and isinstance(line, Number):
            return tuple(lines)
    return None


def _slipped(before: Expression, wrong: Expression) -> Path | None:
    """
    Return the path of the pair worked with a slip from ``before`` to ``wrong``, or ``None`` if
    none was.
    """
    for path in allowed_paths(before):
        part = at(wrong, path) if _has_path(wrong, path) else None
        if isinstance(part, Number) and replaced(before, path, part) == wrong:
            return path
    return None


def _same_error_either_way(shown: Sequence[Expression], error: int) -> bool:
    """
    Return whether the first line whose value differs from the line before it is ``error``,
    both read correctly and with each multiplication without its sign misread from left to
    right after a x or ÷, as (60 ÷ 6)[2 + 8]. That reading is a misreading of the notation, not
    a second valid one; the question just mustn't reward or punish it.
    """
    for read in (lambda each: each, _misread):
        try:
            values = [value(read(line)) for line in shown]
        except ZeroDivisionError:
            return False
        changed = [index for index in range(1, len(values)) if values[index] != values[index - 1]]
        if not changed or changed[0] != error:
            return False
    return True


def _misread(expression: Expression) -> Expression:
    """
    Return ``expression`` with each multiplication without its sign just after a x or ÷ read as
    if its sign were there, left to right: 60 ÷ 6[2 + 8] as (60 ÷ 6) x [2 + 8], and 36 ÷ 2(3)(2)
    as (36 ÷ 2) x 3 x 2.
    """
    if not isinstance(expression, Calculation):
        return expression
    node = replace(expression, left=_misread(expression.left), right=_misread(expression.right))
    while (
        node.operation in _FIRST
        and not node.implied
        and is_ungrouped(node.right)
        and node.right.implied
    ):
        inner = node.right
        node = Calculation(
            Operation.MULTIPLY,
            _misread(Calculation(node.operation, node.left, inner.left)),
            inner.right,
            grouping=node.grouping,
        )
    return node


def _wrong_error_choices(
    shown: Sequence[Expression], error: int, answer: ErrorChoice, kind: NumberKind, brackets: bool
) -> list[ErrorChoice]:
    """
    Return three wrong choices for a worked simplification ``shown``, the given expression then
    its steps: each names a step with a wrong reason.

    Two name other steps than the error's, with a reason that's true of the line before the
    step (``_true_reasons``), as the answer's is, but that the step didn't break. The third
    names one of those steps, or the error's, a second time, with a reason that's false of its
    line (``_false_reasons``), so the error's step never has two true ones. One of the two may
    name two errors (``_two_error_reasons``), as an answer can.

    Another step whose line gives no such reason takes another choice's, the answer's as often
    as a wrong one's, so a reason given twice says nothing; if they're used up, a value its pair
    doesn't come to. No reason is given three times. Reasons are compared as written, since
    4 x 6 reads the same before adding a 3 on either side of it.
    """
    last = len(shown) - 1
    others = [number for number in range(1, len(shown)) if number != error]
    random.shuffle(others)
    share = TWO_BESIDE_TWO_SHARE if _names_two_errors(answer.reason) else TWO_BESIDE_ONE_SHARE
    two: dict[int, Sequence[ErrorReason]] = {}
    if random.random() < share:
        for number in others:
            two[number] = _two_error_reasons(shown[number - 1], brackets)
    with_two = next((number for number, reasons in two.items() if reasons), None)
    if with_two is not None:  # one of the two steps named, either one
        others.remove(with_two)
        others.insert(random.randrange(2), with_two)
    twice, false = error, _false_reasons(shown[error - 1], kind, last=error == last)
    if not false or random.random() >= RIGHT_STEP_TWICE_SHARE:
        twice = others[0]
        false = _false_reasons(shown[twice - 1], kind, last=twice == last)
    named = [(twice, false)]
    for number in others[:2]:
        if number == with_two:
            named.append((number, two[number]))
        else:
            true = _true_reasons(shown[number - 1], kind, number == last, brackets)
            named.append((number, true))
    choices = [answer]
    # steps with no reason of their own come last, when there are more choices to take one from
    for number, own in sorted(named, key=lambda each: not each[1]):
        given = [choice.reason for choice in choices]
        said = [error_reason_text(reason) for reason in given]
        said_here = {
            text for choice, text in zip(choices, said, strict=True) if choice.step == number
        }
        taken = [given[:1], given[1:]]
        random.shuffle(taken)
        for reasons in (own, *taken, _wrong_pair_values(shown[number - 1], kind)):
            unused = [
                reason
                for reason in reasons
                if (text := error_reason_text(reason)) not in said_here and said.count(text) < 2
            ]
            if unused:
                choices.append(ErrorChoice(number, random.choice(unused)))
                break
    return choices[1:]


def _true_reasons(
    line: Expression, kind: NumberKind, last: bool, brackets: bool
) -> Sequence[ErrorReason]:
    """
    Return reasons a step after ``line`` could be wrong for, all of one kind: that a group
    should be worked with as a whole, or in a line without groups, that an operation should come
    before the one beside it, or what a pair that a slip can be made in comes to. The ``last``
    step's error is never a slip.
    """
    groups = [
        _part_reason(line, path, brackets)
        for path in calculation_paths(line)
        if path and is_grouped(at(line, path))
    ]
    whole = [reason for reason, _ in filter(None, groups)]
    if whole:
        return whole
    slipped = [
        _slipped(line, wrong)
        for mistake in (() if last else SLIPS)
        for wrong in mistaken_steps(line, mistake)
    ]
    pairs = [_pair_at(line, path) for path in slipped if path is not None]
    values = [PairValue(pair, calculate(pair.operation, pair.left, pair.right)) for pair in pairs]
    return _orders_or_values(_order_claims(line, kind, true=True), values)


def _names_two_errors(reason: ErrorReason) -> bool:
    """Return whether ``reason`` names two errors or more, in one sentence or two."""
    return isinstance(reason, BothReasons) or (
        isinstance(reason, WholeGroup) and bool(reason.later)
    )


def _two_error_reasons(line: Expression, brackets: bool) -> list[ErrorReason]:
    """
    Return reasons naming two errors that a step after ``line`` could have made, all in one
    sentence or, with ``TWO_SENTENCES_SHARE`` chance where there are both, all in two. They are as
    ``_broken_reason`` gives them, for each group and another part of ``line`` that a mistake can
    break up with it, a group or a x or ÷ before a + or -. The x or ÷ around a group, on the right
    of a + or -, gives two: the group "needs to be multiplied by 7 and added to 28", or with the
    order an error of its own, "7 x (12 - 4) should be simplified before adding 28, and ...".
    """
    groups: list[BrokenPart] = []
    others: list[BrokenPart] = []
    for path in calculation_paths(line):
        if not path:
            continue
        part, around = at(line, path), at(line, path[:-1])
        assert isinstance(part, Calculation) and isinstance(around, Calculation)
        if is_grouped(part):
            groups.append(BrokenPart(path, too_early=False))
        elif part.operation in _FIRST:
            others.append(BrokenPart(path, too_early=False))
            if path[-1] and around.operation in _ADDING:
                others.append(BrokenPart(path, too_early=True))
    in_one: list[ErrorReason] = []
    in_two: list[ErrorReason] = []
    for one, other in (*combinations(groups, 2), *product(groups, others)):
        beside = one.path[:-1] == other.path
        if other in others and not beside and not other.too_early:
            continue  # "4 x 6 should be simplified before multiplying by 2" isn't an error
        parts = sorted((one, other), key=lambda part: (*part.path, 2))
        found = _broken_reason(line, parts, brackets)
        if found is None:
            continue
        reason, _ = found
        if isinstance(reason, BothReasons):
            in_two.append(reason)
        elif _names_two_errors(reason):
            in_one.append(reason)
    if in_two and (not in_one or random.random() < TWO_SENTENCES_SHARE):
        return in_two
    return in_one


def _false_reasons(line: Expression, kind: NumberKind, last: bool) -> Sequence[ErrorReason]:
    """
    Return reasons for an error in the step after ``line`` that are false of ``line``, all of
    one kind: that an operation worked second should come first, or a value a pair doesn't come
    to. Whole numbers and the ``last`` step have no values, since a right reason there is never
    one.
    """
    values = [] if last or kind is NumberKind.WHOLE else _wrong_pair_values(line, kind)
    return _orders_or_values(_order_claims(line, kind, true=False), values)


def _orders_or_values(
    orders: Sequence[Order], values: Sequence[PairValue]
) -> Sequence[Order | PairValue]:
    """Return one of the two that isn't empty, ``values`` with ``VALUE_CLAIM_SHARE`` chance."""
    if values and (not orders or random.random() < VALUE_CLAIM_SHARE):
        return values
    return orders


def _wrong_pair_values(line: Expression, kind: NumberKind) -> list[PairValue]:
    """Return values that the pairs of ``line`` that may be worked next don't come to."""
    return [
        PairValue(pair, wrong)
        for pair in (_number_or_pair(at(line, path)) for path in allowed_paths(line))
        if isinstance(pair, Pair)
        for wrong in _near_misses(calculate(pair.operation, pair.left, pair.right), kind)
    ]


def _order_claims(line: Expression, kind: NumberKind, true: bool) -> list[Order]:
    """
    Return statements about each three numbers written in a row in ``line`` whose two operations
    can't be worked in either order: with ``true``, that the one worked first comes first, unless
    a group's edge is between them, else that the one worked second does, as "78 + 5 should be
    simplified before multiplying by 2" says of 78 + 5 x 2. There are none about a x or ÷ just
    before a multiplication without its sign, as in 60 ÷ 6[2 + 8], which may be misread.
    """
    numbers, signs = numbers_in(line), _signs(line)
    found: list[Order] = []
    for index, ((first, first_path), (second, second_path)) in enumerate(pairwise(signs)):
        left, middle, right = (number.value for _, number in numbers[index : index + 3])
        orders = [
            Order(
                Pair(left, first, middle, _pair_implied(line, first_path)),
                Then(second, right, result_left=True),
            ),
            Order(
                Pair(middle, second, right, _pair_implied(line, second_path)),
                Then(first, left, result_left=False),
            ),
        ]
        if not all(_statement_fits(order, kind) for order in orders):
            continue
        try:
            results = [
                calculate(second, _first_value(orders[0]), right),
                calculate(first, left, _first_value(orders[1])),
            ]
        except ZeroDivisionError:
            continue
        # both calculations have the middle number in them, so the longer path is inside the other
        outer, inner = sorted((first_path, second_path), key=len)
        within = at(line, inner)
        assert isinstance(within, Calculation)
        misread = inner == second_path and within.implied and first in _FIRST
        if results[0] == results[1] or misread:
            continue
        right_order, wrong_order = orders if inner == first_path else reversed(orders)
        edges = range(len(outer) + 1, len(inner) + 1)
        if not true:
            found.append(wrong_order)
        elif not any(is_grouped(at(line, inner[:end])) for end in edges):
            found.append(right_order)
    return found


def _pair_implied(line: Expression, path: Path) -> bool:
    """
    Return whether the calculation of ``line`` at ``path`` is two numbers multiplied without a
    sign, 4(3); not 3(49 - 41), where 3 x 49 isn't written so.
    """
    pair = _number_or_pair(at(line, path))
    return isinstance(pair, Pair) and pair.implied


def _near_misses(right: NumberValue, kind: NumberKind) -> list[NumberValue]:
    """
    Return values close to ``right`` that a slip would give, above 0: one more or less, and for
    decimals a tenth more or less, or for fractions a whole more or less.
    """
    steps_away: list[NumberValue] = [1, 10]
    if kind is NumberKind.DECIMAL and not isinstance(right, int):
        steps_away = [Decimal("0.1"), 1]
    found = []
    for away in steps_away:
        for near in (
            calculate(Operation.ADD, right, away),
            calculate(Operation.SUBTRACT, right, away),
        ):
            if near > 0:
                found.append(near)
    return found


def _tile_questions(
    types: Sequence[QuestionType],
    question_types: Sequence[QuestionType],
    draw: _Draw,
    count: int,
) -> list[OrderOfOperationsQuestion]:
    """
    Make the questions of a self-check tiles sheet, of ``types`` in order, as
    ``generate_order_of_operations_questions`` describes for ``distinct_answers``.
    """
    not_tiles = [each for each in question_types if each not in TILE_TYPES]
    if not_tiles:
        listed = ", ".join(each.value for each in not_tiles)
        raise ValueError(f"These question types have no self-check tiles form: {listed}.")
    limit = tile_answers_limit(question_types)
    if limit is not None and count > limit:
        raise ValueError(
            f"Cannot make {count} questions with different answers: only {limit} possible."
        )
    used: set[str] = set()
    made: dict[int, OrderOfOperationsQuestion] = {}
    # the counts first, as they can only be 0 to 4, which other answers could take
    for index in sorted(range(len(types)), key=lambda each: types[each] is not HAS_VALUE):
        question_type = types[index]
        counts = [each for each in HAS_VALUE_COUNTS if str(each) not in used]
        if question_type is HAS_VALUE and not counts:
            question_type = next(each for each in question_types if each is not HAS_VALUE)
        for _ in range(TRIES):
            question = _tile_question(question_type, draw, counts)
            answer = tile_answer(question.data)
            if answer not in used:
                used.add(answer)
                made[index] = question
                break
        else:
            raise ValueError("Cannot make questions with different answers for these settings.")
    return [made[index] for index in range(len(types))]


def _tile_question(
    question_type: QuestionType, draw: _Draw, counts: Sequence[int]
) -> OrderOfOperationsQuestion:
    """
    Make a self-check tiles sheet's question of ``question_type``, in a form whose answer is a
    number the question doesn't print: an expression's value; a line of its working with one
    number it worked out left as a box; how many of four expressions have a value, one of
    ``counts``; or what number the first operation gives.
    """
    match question_type:
        case QuestionType.VALUE:
            return _first_made(lambda: _value_question(draw, choices=False))
        case QuestionType.NEXT_STEP:
            return _first_made(lambda: _step_blank_question(draw))
        case QuestionType.HAS_VALUE:
            count = random.choice(counts)
            return _first_made(lambda: _has_value_question(draw, False, count))
        case QuestionType.FIRST_OPERATION:
            return _first_made(lambda: _first_operation_question(draw, False, result=True))
    raise ValueError(f"{question_type.value} has no self-check tiles form.")


def _step_blank_question(draw: _Draw) -> OrderOfOperationsQuestion | None:
    """
    Make a question showing an expression equal to its next step, or the step after, one
    operation at a time, with one of the numbers worked out so far left as a box: "28 + 7 x
    (12 - 4) = 28 + ☐" (56).
    """
    level = draw.level()
    expression = random_expression(draw.limits(level, OPERATIONS[level]))
    line = expression
    results: set[Path] = set()
    lines: list[tuple[Expression, set[Path]]] = []
    while isinstance(line, Calculation) and allowed_paths(line):
        path = allowed_paths(line)[0]
        line = worked(line, path)
        results = {each for each in results if each[: len(path)] != path} | {path}
        if isinstance(line, Calculation):
            lines.append((line, results))
    if not lines:
        return None
    shown, worked_out = random.choice(lines[:2])
    blank = random.choice(sorted(worked_out))
    part = at(shown, blank)
    assert isinstance(part, Number)
    data = StepBlankQuestionData(expression, draw.brackets(), shown, blank, part.value)
    return Question(data, FreeResponse())


def _wrong_values(
    expression: Expression, answer: NumberValue, kind: NumberKind
) -> list[NumberValue]:
    """
    Return the values ``expression``'s mistakes come to, of the answer's kind, in an order that
    takes one from each mistake, the mistakes in random order, before a second from any.
    """
    by_mistake: list[list[NumberValue]] = []
    for mistake in random.sample(list(Mistake), len(Mistake)):
        found = [each for each in mistaken_values(expression, mistake) if _like_answer(each, kind)]
        random.shuffle(found)
        by_mistake.append(found)
    chosen: list[NumberValue] = []
    for index in range(max(map(len, by_mistake), default=0)):
        for found in by_mistake:
            if index < len(found) and found[index] != answer and found[index] not in chosen:
                chosen.append(found[index])
    return chosen


def _wrong_steps(
    expression: Expression, limits: ExpressionLimits, brackets: bool
) -> list[Expression]:
    """
    Return the steps the mistakes write from ``expression`` and from its next step, each an
    expression that can be written on the sheet and within ``limits``, in an order that takes
    one from each mistake, in random order, before a second from any.
    """
    right = set(steps(expression)) | {step(expression, together=True)}
    by_mistake: list[list[Expression]] = []
    for mistake in random.sample(list(Mistake), len(Mistake)):
        found: list[Expression] = [
            each
            for line in (expression, step(expression))
            if isinstance(line, Calculation)
            for each in mistaken_steps(line, mistake)
            if isinstance(each, Calculation)
            and each not in right
            and _shows(each, limits, brackets)
        ]
        random.shuffle(found)
        by_mistake.append(found)
    chosen: list[Expression] = []
    for index in range(max(map(len, by_mistake), default=0)):
        for found in by_mistake:
            if index < len(found) and found[index] not in chosen:
                chosen.append(found[index])
    return chosen


def _shows(expression: Expression, limits: ExpressionLimits, brackets: bool = True) -> bool:
    """Return whether ``expression`` can be written on the sheet and its working fits ``limits``."""
    try:
        expression_pieces(
            expression, brackets=brackets, sign_before_implied=limits.sign_before_implied
        )
    except ValueError:
        return False
    return within(expression, limits)


def _fits_value(number: NumberValue, limits: ExpressionLimits) -> bool:
    """Return whether ``number`` can be a line of working within ``limits``."""
    return within(Number(number), limits)


def _like_answer(number: NumberValue, kind: NumberKind) -> bool:
    """
    Return whether ``number`` is a believable wrong value for an expression of ``kind``: above
    0, and whole for whole numbers, with at most two decimal places for decimals, or not a
    decimal for fractions. A decimal among whole answers would be wrong on sight.
    """
    if number <= 0:
        return False
    match kind:
        case NumberKind.WHOLE:
            return isinstance(number, int)
        case NumberKind.DECIMAL:
            return not isinstance(number, Fraction) and (Fraction(number) * 100).denominator == 1
        case NumberKind.FRACTION:
            return not isinstance(number, Decimal)


def _pairs(expression: Expression) -> list[tuple[Pair, Path | None]]:
    """
    Return each two numbers written next to each other in ``expression``, with the operation
    between them, as a pair, in order: with the path of the calculation it is, or ``None`` for
    one across a group's edge, such as 2 + 4 in 6[(1 x 2) + (4 x 2)].
    """
    numbers = numbers_in(expression)
    found: list[tuple[Pair, Path | None]] = []
    for ((left_path, left), (right_path, right)), (operation, common) in zip(
        pairwise(numbers), _signs(expression), strict=True
    ):
        own = left_path == (*common, 0) and right_path == (*common, 1)
        found.append((Pair(left.value, operation, right.value), common if own else None))
    return found


def _signs(expression: Expression) -> list[tuple[Operation, Path]]:
    """
    Return the operation between each two numbers written next to each other in
    ``expression``, with the path of the calculation it belongs to.
    """
    found: list[tuple[Operation, Path]] = []
    for (left_path, _), (right_path, _) in pairwise(numbers_in(expression)):
        common = 0
        while left_path[common] == right_path[common]:
            common += 1
        path = left_path[:common]
        part = at(expression, path)
        assert isinstance(part, Calculation)
        found.append((part.operation, path))
    return found


def _pair_at(expression: Expression, path: Path) -> Pair:
    """Return the calculation on two numbers at ``path`` as a pair."""
    part = at(expression, path)
    assert isinstance(part, Calculation)
    assert isinstance(part.left, Number) and isinstance(part.right, Number)
    return Pair(part.left.value, part.operation, part.right.value)


def _left_to_right(
    terms: Sequence[Expression], signs: Sequence[tuple[Operation, bool]]
) -> Expression:
    """Return ``terms`` joined by ``signs`` from left to right, whatever their operations."""
    expression = terms[0]
    for (operation, _), term in zip(signs, terms[1:], strict=True):
        expression = Calculation(operation, expression, term)
    return expression


def _operation_count(expression: Expression) -> int:
    """Return how many operations ``expression`` has."""
    return len(calculation_paths(expression))


def _written_parentheses(expression: Expression) -> int:
    """Return how many pairs of grouping symbols ``expression`` is written with."""
    text = expression_text(expression)
    return text.count("(") + text.count("[")


def _has_path(expression: Expression, path: Path) -> bool:
    """Return whether ``expression`` has a part at ``path``."""
    part = expression
    for side in path:
        if not isinstance(part, Calculation):
            return False
        part = part.right if side else part.left
    return True
