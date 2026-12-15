"""
Random generation of equations for word problems questions: a story from the bank, its numbers
drawn so that its equation holds with whole numbers, or amounts of money with cents, and every
value in its working fits the sheet's largest number; then exams' ways of asking about it,
written or as multiple choice, and on a self-check tiles sheet, the forms whose answer is the
variable's value. Wrong choices come from the mistakes students make writing or solving the
equation.
"""

import random
import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from difflib import SequenceMatcher
from fractions import Fraction
from functools import cache, lru_cache
from itertools import combinations, product

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    Grouping,
    GroupSymbols,
    Number,
    NumberValue,
    Variable,
)
from core.arithmetic_expressions.evaluation import calculate, value
from core.arithmetic_expressions.mistakes import Mistake, mistaken_values
from core.arithmetic_expressions.representation import (
    is_grouped,
    is_ungrouped,
    parse,
    with_symbols,
)
from core.basic_operations.data import Operation
from core.basic_operations.representation import SYMBOLS
from core.names import NAMES, NameDealer
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.word_problem_equations.data import (
    CENTS_TYPES,
    TILE_TYPES,
    Equation,
    EquationQuestionData,
    NumberKind,
    OperationBoxesQuestionData,
    QuestionType,
    ResultExpressionQuestionData,
    SheetSettings,
    StoryValueQuestionData,
    ValueQuestionData,
    VariablePlace,
    WordedStory,
    WordProblemEquationsQuestion,
    WriteAndSolveQuestionData,
)
from core.word_problem_equations.representation import (
    EQUALS,
    equation_text,
    equation_variable,
    filled_text,
    name_count,
    side_text,
    tile_answer,
    worded_story,
)
from core.word_problem_equations.stories import STORIES, UNKNOWN, Kind, Range, Story

AMOUNT_SHARE = 4  # an amount is at most the largest number over this, so a few sum within it
CENTS_SHARE = 1 / 2  # the chance each amount of money has cents, in a story drawn with cents
CENTS_STEP = 5  # cents are a multiple of this: $16.95, $7.50
DRAW_TRIES = 50  # draws of a story's numbers before taking its lowest
# The chance a story that can have cents does, in a type that may, when whole numbers are ticked
CENTS_CHANCE = 1 / 3
SWAP_SHARE = 1 / 2  # questions writing the equation's sides the other way round
IMPLIED_SHARE = 1 / 4  # questions leaving out x beside a group and between numbers: 6(3)
EXTRA_GROUPS_SHARE = 1 / 4  # questions with ( ) around a x or ÷ added or subtracted: (18 x 4) + z
WRONG_OPTIONS = 3  # beside the correct option
NEAR = 10  # how far from the answer a wrong value fills in, when mistakes give too few
WRONG_ABOVE_SHARE = 1 / 4  # how far past the largest number a wrong value may be, as a share of it
SPARE_POOL = 12  # wrong equations to choose three from, where no square can be made
FEWEST_STORIES = 3  # a question type needs this many stories that fit the settings
TILE_TRIES = 300  # questions drawn for one whose answer isn't on the sheet yet
# Stories and limits ``suits`` remembers: a request's limit, and the limits a search for the
# smallest that suits tries, for every story, without growing over a server's life
SUITS_CACHE = 4_096
DEFAULT_SETTINGS = SheetSettings()

# The operation that undoes each, for a number on an operation's left: t - 6 = 9 gives t = 9 + 6
_UNDO = {
    Operation.ADD: Operation.SUBTRACT,
    Operation.SUBTRACT: Operation.ADD,
    Operation.MULTIPLY: Operation.DIVIDE,
    Operation.DIVIDE: Operation.MULTIPLY,
}
_FLIPPED = _UNDO  # a sign flipped: + for -, x for ÷, and back
# The sign changes a student makes most, preferred among wrong signs for the boxes
_ONE_SIGN = {
    Operation.ADD: (Operation.SUBTRACT, Operation.MULTIPLY),
    Operation.SUBTRACT: (Operation.ADD,),
    Operation.MULTIPLY: (Operation.DIVIDE, Operation.ADD),
    Operation.DIVIDE: (Operation.MULTIPLY,),
}
_ADDING = (Operation.ADD, Operation.SUBTRACT)
_PIECE = re.compile(r"[\d,.]+|\S")  # a number, or one other character, of an equation's text
_OPERATION_OF = {symbol: operation for operation, symbol in SYMBOLS.items()}
# Mistakes working out an expression whose values are wrong values; no fractions on the sheet
_VALUE_MISTAKES = tuple(each for each in Mistake if each is not Mistake.WHOLE_NUMBER_IN_NUMERATOR)
_VARIABLE_VALUE_TYPES = (QuestionType.VALUE, QuestionType.STORY_VALUE, QuestionType.WRITE_AND_SOLVE)

type Numbers = dict[str, NumberValue]


def generate_word_problem_equation_questions(
    count: int,
    question_types: Sequence[QuestionType],
    settings: SheetSettings = DEFAULT_SETTINGS,
    *,
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[WordProblemEquationsQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled, each
    on a story whose equation's operations and variable's place ``settings`` allow (the result
    expression type, whose expression shows no variable, uses stories with the variable alone), its
    numbers within ``settings.largest_number``. Each problem's number of operations and variable
    place is drawn evenly from those with stories, then a story not yet told on the sheet if
    one is left. A money story is told with cents in about ``CENTS_CHANCE`` of the questions of
    ``CENTS_TYPES`` when both kinds of number are ticked, and always with cents alone.

    Each is written, or with ``multiple_choice``, has lettered choices. With
    ``distinct_answers``, as the self-check tiles case needs, each is written and no two
    answers are the same.

    Raises ``ValueError`` if ``question_types``, ``settings.operations``,
    ``settings.variable_places`` or ``settings.numbers`` is empty; if both ``multiple_choice``
    and ``distinct_answers`` are given; if ``distinct_answers`` is given with a type not in
    ``TILE_TYPES``; if only cents are ticked with a type not in ``CENTS_TYPES``; or if fewer
    than ``FEWEST_STORIES`` stories fit the settings for a type, naming the fix: raising the
    largest number if the ticks allow enough stories, else ticking more.
    """
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if not settings.operations or not settings.variable_places or not settings.numbers:
        raise ValueError(
            "At least one number of operations, one place for the variable and one kind of number "
            "are needed."
        )
    if multiple_choice and distinct_answers:
        raise ValueError("Multiple-choice questions have no answers to keep distinct.")
    if distinct_answers:
        not_tiles = [each for each in question_types if each not in TILE_TYPES]
        if not_tiles:
            listed = ", ".join(each.value for each in not_tiles)
            raise ValueError(f"These question types have no self-check tiles form: {listed}.")
    stories = _Stories(settings, question_types)
    names = NameDealer(NAMES)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    if distinct_answers:
        return _tile_questions(types, stories, names)
    return [_question(each, stories, names, multiple_choice) for each in types]


class _Stories:
    """
    The stories each question type may tell under a sheet's settings, by number of operations
    and variable place, and the stories told on the sheet so far.
    """

    def __init__(self, settings: SheetSettings, question_types: Iterable[QuestionType]) -> None:
        self.settings = settings
        self._told: set[Story] = set()
        self._cells = {each: self._suiting(each) for each in set(question_types)}

    def pick(self, question_type: QuestionType) -> tuple[Story, bool]:
        """
        Return a story for a question of ``question_type``, as
        ``generate_word_problem_equation_questions`` describes, and whether it has cents.
        """
        cells = self._cells[question_type]
        stories = cells[random.choice(sorted(cells))]
        story = random.choice([each for each in stories if each not in self._told] or stories)
        self._told.add(story)
        return story, self._cents(question_type, story)

    def _suiting(self, question_type: QuestionType) -> dict[tuple[int, VariablePlace], list[Story]]:
        """
        Return the stories ``question_type`` may tell, by number of operations and variable
        place. Raises ``ValueError`` as ``generate_word_problem_equation_questions`` describes.
        """
        settings = self.settings
        if NumberKind.WHOLE not in settings.numbers and question_type not in CENTS_TYPES:
            raise ValueError(
                f"Questions of type {question_type.value} have whole numbers only: tick Whole "
                "numbers."
            )
        ticked = _ticked_stories(question_type, settings)
        cells: dict[tuple[int, VariablePlace], list[Story]] = {}
        for story in ticked:
            if suits(story, settings.largest_number):
                cell = (operation_count(story), variable_place(story))
                cells.setdefault(cell, []).append(story)
        if sum(len(each) for each in cells.values()) < FEWEST_STORIES:
            if len(ticked) >= FEWEST_STORIES:
                fix = "raise the largest number"
            elif question_type is QuestionType.RESULT_EXPRESSION:
                fix = "tick Whole numbers or more numbers of operations"
            else:
                fix = (
                    "tick Whole numbers, more numbers of operations or another place for the "
                    "variable"
                )
            raise ValueError(
                f"Too few stories fit these settings for questions of type {question_type.value}:"
                f" {fix}."
            )
        return cells

    def _cents(self, question_type: QuestionType, story: Story) -> bool:
        """Return whether a question of ``question_type`` tells ``story`` with cents."""
        numbers = self.settings.numbers
        if question_type not in CENTS_TYPES or NumberKind.CENTS not in numbers:
            return False
        if not can_have_cents(story):
            return False
        return NumberKind.WHOLE not in numbers or random.random() < CENTS_CHANCE


def story_counts(
    question_type: QuestionType, settings: SheetSettings = DEFAULT_SETTINGS
) -> tuple[int, int]:
    """
    Return how many stories questions of ``question_type`` may tell under ``settings``' ticks,
    whatever the largest number, and how many of those suit ``settings.largest_number``. The
    generator needs ``FEWEST_STORIES`` that suit; with fewer, raising the largest number helps
    only if the first count reaches it.
    """
    ticked = _ticked_stories(question_type, settings)
    return len(ticked), sum(suits(story, settings.largest_number) for story in ticked)


def _ticked_stories(question_type: QuestionType, settings: SheetSettings) -> list[Story]:
    """
    Return the stories in the bank whose number of operations and variable place ``settings``
    tick, the variable alone for the result expression type, and which can have cents when only
    cents are ticked, whatever the largest number.
    """
    cents_only = NumberKind.WHOLE not in settings.numbers
    places = settings.variable_places
    if question_type is QuestionType.RESULT_EXPRESSION:
        places = (VariablePlace.ALONE,)
    return [
        story
        for story in STORIES
        if operation_count(story) in settings.operations
        and variable_place(story) in places
        and (not cents_only or can_have_cents(story))
    ]


@dataclass(frozen=True)
class _Problem:
    """
    A story with its numbers drawn: ``worded``, and ``equation``, written as the bank writes it,
    the variable's value ``answer``.
    """

    worded: WordedStory
    equation: Equation
    answer: NumberValue


@dataclass(frozen=True)
class _Style:
    """
    How a question writes its equations, the same in every choice: its sides the other way
    round, ``swapped``; x left out beside a group and between numbers, ``implied``; and ( )
    around a x or ÷ added or subtracted, ``groups``.
    """

    swapped: bool = False
    implied: bool = False
    groups: bool = False


def _question(
    question_type: QuestionType, stories: _Stories, names: NameDealer, choices: bool
) -> WordProblemEquationsQuestion:
    """
    Make a question of ``question_type``, with lettered choices if ``choices`` is set, its
    groups with groups inside written as ``_brackets`` draws them.
    """
    story, cents = stories.pick(question_type)
    settings = stories.settings
    problem = _problem(story, settings.largest_number, cents, names)
    brackets = _brackets(settings.symbols)
    match question_type:
        case QuestionType.EQUATION:
            return _equation_question(problem, choices, brackets)
        case QuestionType.OPERATION_BOXES:
            return _boxes_question(problem, choices, brackets)
        case QuestionType.RESULT_EXPRESSION:
            return _result_question(problem, choices, brackets)
        case _:
            return _value_question(
                question_type, problem, choices, brackets, settings.largest_number
            )


def _brackets(symbols: GroupSymbols) -> bool:
    """
    Return whether a question writes a group with a group inside in brackets: as ``symbols``
    say, or with even chance for ``GroupSymbols.MIXED``.
    """
    match symbols:
        case GroupSymbols.BRACKETS:
            return True
        case GroupSymbols.PARENTHESES:
            return False
        case GroupSymbols.MIXED:
            return random.random() < 1 / 2


def _problem(story: Story, largest_number: int, cents: bool, names: NameDealer) -> _Problem:
    """
    Return ``story`` with its numbers drawn within ``largest_number``, its amounts of money
    with cents if ``cents``, written in two places then, whole or not.
    """
    numbers = draw_numbers(story, largest_number, cents)
    if cents:
        numbers = {
            name: Decimal(number) if name in story.money and isinstance(number, int) else number
            for name, number in numbers.items()
        }
    left, right = equation_sides(story)
    equation = Equation(
        _filled(left, story.variable, numbers), _filled(right, story.variable, numbers)
    )
    worded = worded_story(story, numbers, names.take(name_count(story)))
    return _Problem(worded, equation, numbers[UNKNOWN])


def _filled(
    expression: Expression, variable: str, numbers: Mapping[str, NumberValue]
) -> Expression:
    """Return ``expression`` with ``numbers`` for its variables and ``variable`` for its unknown."""
    match expression:
        case Variable(name=name):
            return Variable(variable) if name == UNKNOWN else Number(numbers[name])
        case Calculation(left=left, right=right):
            return replace(
                expression,
                left=_filled(left, variable, numbers),
                right=_filled(right, variable, numbers),
            )
        case _:
            return expression


def _drawn_style(boxes: bool = False, swaps: bool = True) -> _Style:
    """
    Return a question's style, drawn at the shares above; never a sign left out with ``boxes``,
    whose signs are the question, and sides never swapped without ``swaps``.
    """
    return _Style(
        swapped=swaps and random.random() < SWAP_SHARE,
        implied=not boxes and random.random() < IMPLIED_SHARE,
        groups=random.random() < EXTRA_GROUPS_SHARE,
    )


def _styled(equation: Equation, style: _Style) -> Equation | None:
    """
    Return ``equation`` written in ``style``, each group with the symbols it is written in, or
    ``None`` if its text wouldn't read back as it by the order of operations.
    """
    left, right = (
        with_symbols(_styled_side(side, style)) for side in (equation.left, equation.right)
    )
    styled = Equation(right, left) if style.swapped else Equation(left, right)
    return styled if _reads_back(styled.left) and _reads_back(styled.right) else None


def _styled_equation(equation: Equation, style: _Style) -> tuple[Equation, _Style]:
    """
    Return ``equation`` written in ``style``, or if it can't be, only with its sides as
    ``style`` has them, and the style it is written in.
    """
    styled = _styled(equation, style)
    if styled is not None:
        return styled, style
    plain = _Style(swapped=style.swapped)
    styled = _styled(equation, plain)
    if styled is None:
        raise ValueError(f"The equation {equation} can't be written.")
    return styled, plain


def _styled_side(expression: Expression, style: _Style) -> Expression:
    """
    Return ``expression`` written in ``style``: a x left out before a group or between numbers,
    6(3) and 3(47 - 31) but never (47 - 31)3, and ( ) around a x or ÷ added or subtracted,
    (18 x 4) + z and [(c + 3) x 2] - 4, where the style has them; never a sign left out beside a
    variable.
    """
    if not isinstance(expression, Calculation):
        return expression
    left, right = _styled_side(expression.left, style), _styled_side(expression.right, style)
    implied = expression.implied or (
        style.implied
        and expression.operation is Operation.MULTIPLY
        and expression.grouping is Grouping.NONE
        and (isinstance(left, Number) or is_grouped(left))
        and (is_grouped(right) or (isinstance(left, Number) and isinstance(right, Number)))
    )
    if style.groups and expression.operation in _ADDING:
        left, right = (
            replace(side, grouping=Grouping.PARENTHESES)
            if is_ungrouped(side) and side.operation not in _ADDING and not side.implied
            else side
            for side in (left, right)
        )
    return replace(expression, left=left, right=right, implied=implied)


def _reads_back(expression: Expression) -> bool:
    """
    Return whether ``expression``'s text reads back as it, by the order of operations, written
    with brackets, as every check here writes it: the symbols change no reading, and brackets
    nest under stricter rules than parentheses.
    """
    try:
        return parse(side_text(expression, brackets=True)) == expression
    except ValueError:
        return False


def _equation_question(
    problem: _Problem, choices: bool, brackets: bool
) -> WordProblemEquationsQuestion:
    """Make a question asking for the equation for a story."""
    answer, style = _styled_equation(problem.equation, _drawn_style())
    data = EquationQuestionData(problem.worded, brackets, answer)
    if not choices:
        return Question(data, FreeResponse())
    wrong = _wrong_equations(problem, style)
    return Question(data, multiple_choice((answer,), tuple(wrong)))


def _boxes_question(
    problem: _Problem, choices: bool, brackets: bool
) -> WordProblemEquationsQuestion:
    """
    Make a question showing a story's equation with its signs left out, asking for them. Wrong
    choices are other signs that don't make the equation hold, those changing one sign the way
    students do first.
    """
    equation, _ = _styled_equation(problem.equation, _drawn_style(boxes=True))
    signs = _written_signs(equation)
    data = OperationBoxesQuestionData(problem.worded, equation, brackets, signs)
    if not choices:
        return Question(data, FreeResponse())
    wrong = _sign_square(equation, signs, problem.answer)
    if wrong is None:
        one_sign, others = [], []
        for each in product(Operation, repeat=len(signs)):
            if each == signs or _filled_holds(equation, each, problem.answer):
                continue
            changed = [(old, new) for old, new in zip(signs, each, strict=True) if old != new]
            if len(changed) == 1 and changed[0][1] in _ONE_SIGN[changed[0][0]]:
                one_sign.append(each)
            else:
                others.append(each)
        random.shuffle(one_sign)
        random.shuffle(others)
        wrong = tuple([*one_sign, *others][:WRONG_OPTIONS])
    return Question(data, multiple_choice((signs,), wrong))


def _sign_square(
    equation: Equation, signs: tuple[Operation, ...], variable_value: NumberValue
) -> tuple[tuple[Operation, ...], ...] | None:
    """
    Return three wrong sign choices for ``equation``, whose signs are ``signs``, as the items
    make them: one sign changed, another changed, and both, so each choice differs from two
    others in one sign and none agrees with the rest more than the answer does (x, + beside
    +, +, x, - and +, -). Changes students make first come first. ``None`` if every such three
    has one that makes the equation hold at ``variable_value``.
    """

    def changes(index: int) -> list[Operation]:
        first = list(_ONE_SIGN[signs[index]])
        rest = [each for each in Operation if each is not signs[index] and each not in first]
        return random.sample(first, len(first)) + random.sample(rest, len(rest))

    def changed(news: Mapping[int, Operation]) -> tuple[Operation, ...]:
        return tuple(news.get(index, sign) for index, sign in enumerate(signs))

    places = list(combinations(range(len(signs)), 2))
    random.shuffle(places)
    for first, second in places:
        for new_first, new_second in product(changes(first), changes(second)):
            square = (
                changed({first: new_first}),
                changed({second: new_second}),
                changed({first: new_first, second: new_second}),
            )
            if not any(_filled_holds(equation, each, variable_value) for each in square):
                return square
    return None


def _filled_holds(
    equation: Equation, signs: Sequence[Operation], variable_value: NumberValue
) -> bool:
    """
    Return whether ``equation`` with ``signs`` written in its boxes, read by the order of
    operations, holds at ``variable_value``.
    """
    filled = _with_signs(equation, signs)
    try:
        return value(filled.left, variable_value) == value(filled.right, variable_value)
    except ZeroDivisionError:
        return False


def _written_signs(equation: Equation) -> tuple[Operation, ...]:
    """Return ``equation``'s signs in the order written."""
    return _signs_in(equation_text(equation, brackets=True))


def _signs_in(text: str) -> tuple[Operation, ...]:
    """Return the signs written in ``text``, in order."""
    return tuple(_OPERATION_OF[each] for each in text if each in _OPERATION_OF)


def _with_signs(equation: Equation, signs: Sequence[Operation]) -> Equation:
    """
    Return ``equation`` as written with ``signs`` in place of its own, in order, read by the
    order of operations: 47 + 7 x 211 with x, + is 47 x 7 + 211.
    """
    left, right = filled_text(equation, signs, brackets=True).split(EQUALS)
    return Equation(parse(left), parse(right))


def _result_question(
    problem: _Problem, choices: bool, brackets: bool
) -> WordProblemEquationsQuestion:
    """Make a question asking for the expression that shows a story's result."""
    equation, style = _styled_equation(problem.equation, _drawn_style(swaps=False))
    answer = _expression_side(equation)
    data = ResultExpressionQuestionData(problem.worded, brackets, answer)
    if not choices:
        return Question(data, FreeResponse())
    wrong = tuple(_expression_side(each) for each in _wrong_equations(problem, style))
    return Question(data, multiple_choice((answer,), wrong))


def _value_question(
    question_type: QuestionType,
    problem: _Problem,
    choices: bool,
    brackets: bool,
    largest_number: int,
) -> WordProblemEquationsQuestion:
    """
    Make a question of ``question_type`` asking for the variable's value. With ``choices``, the
    wrong values are those mistakes come to, a little past ``largest_number`` at most (by
    ``WRONG_ABOVE_SHARE`` of it, and at least ``NEAR``), as a mistake's value can be: 13 or 15
    beside 3 x 4 = 12 at a largest number of 12. A random number of them are below the answer,
    so the answer is as likely to be the smallest choice as the largest.
    """
    equation, _ = _styled_equation(problem.equation, _drawn_style())
    answer = problem.answer
    presented: FreeResponse | MultipleChoice[NumberValue] = FreeResponse()
    if choices:
        rank = random.randrange(WRONG_OPTIONS + 1)
        highest = largest_number + max(NEAR, int(largest_number * WRONG_ABOVE_SHARE))
        wrong = [each for each in _wrong_values(problem) if each <= highest]
        presented = multiple_choice((answer,), _ranked(answer, wrong, rank, highest))
    match question_type:
        case QuestionType.VALUE:
            return Question(ValueQuestionData(equation, brackets, answer), presented)
        case QuestionType.STORY_VALUE:
            data = StoryValueQuestionData(problem.worded, equation, brackets, answer)
            return Question(data, presented)
        case _:
            written = WriteAndSolveQuestionData(problem.worded, equation, brackets, answer)
            return Question(written, presented)


def _tile_questions(
    types: Sequence[QuestionType], stories: _Stories, names: NameDealer
) -> list[WordProblemEquationsQuestion]:
    """
    Make the written questions of a self-check tiles sheet, of ``types`` in order, no two
    answers the same.

    Raises ``ValueError`` if ``TILE_TRIES`` questions of a type all have an answer already on
    the sheet. Drawing again ends there; with values up to the largest number, it rarely needs
    more than one.
    """
    used: set[str] = set()
    made: list[WordProblemEquationsQuestion] = []
    for question_type in types:
        for _ in range(TILE_TRIES):
            question = _question(question_type, stories, names, choices=False)
            assert isinstance(
                question.data,
                ValueQuestionData | StoryValueQuestionData | WriteAndSolveQuestionData,
            )
            answer = tile_answer(question.data)
            if answer not in used:
                used.add(answer)
                made.append(question)
                break
        else:
            raise ValueError(
                "Cannot make questions with different answers for these settings: raise the "
                "largest number."
            )
    return made


def _expression_side(equation: Equation) -> Calculation:
    """
    Return the side of ``equation`` with its operations. Raises ``ValueError`` if neither has.
    """
    for side in (equation.left, equation.right):
        if isinstance(side, Calculation):
            return side
    raise ValueError("The equation has no operations.")


def _wrong_equations(problem: _Problem, style: _Style) -> list[Equation]:
    """
    Return ``WRONG_OPTIONS`` wrong equations for ``problem`` in ``style``. Where they can be,
    they are a square, as the items make them: a mistake in the signs, another mistake
    elsewhere, and both (``_squares``), so none agrees with the rest more than the answer does.
    Else (a few stories, such as s = (95 - 15) ÷ 4, whose working must stay whole) they are
    from the first ``SPARE_POOL`` of the mistakes ``_mistaken_equations`` makes, a kind at a
    time in a random order so the kinds mix, then other signs, the fewest changed first: the
    first three of them (``_uncentred``) of which one is as like the rest as the answer is.
    Each doesn't hold at the variable's value, has no number below 0 or out of whole cents in its
    working where the variable is alone, and is written differently from the answer and the rest.

    Raises ``ValueError`` if too few are found.
    """
    equation = problem.equation
    cents = _has_cents(equation.left) or _has_cents(equation.right)
    right, _ = _styled_equation(equation, style)

    def kept(candidates: Iterable[Equation], wanted: int) -> list[Equation]:
        written = {equation_text(right, brackets=True)}
        found: list[Equation] = []
        for candidate in candidates:
            if not _wrong_fits(candidate, problem.answer, cents):
                continue
            styled = _styled(candidate, style)
            if styled is None or equation_text(styled, brackets=True) in written:
                continue
            written.add(equation_text(styled, brackets=True))
            found.append(styled)
            if len(found) == wanted:
                break
        return found

    kinds = _mistaken_equations(equation)
    random.shuffle(kinds)
    others = _other_signs(equation)
    for square in _squares(equation, kinds, others):
        found = kept(square, WRONG_OPTIONS)
        if len(found) == WRONG_OPTIONS:
            return found
    found = kept(_taking_turns([*kinds, others]), SPARE_POOL)
    if len(found) >= WRONG_OPTIONS:
        return _uncentred(right, found)
    raise ValueError(f"Too few wrong equations for {equation_text(equation, brackets=True)}.")


def _uncentred(answer: Equation, wrong: Sequence[Equation]) -> list[Equation]:
    """
    Return the first ``WRONG_OPTIONS`` of ``wrong``, in the order ``combinations`` takes them,
    of which one is written as like the rest as ``answer`` is, by ``_unlikeness``, so the
    answer isn't the choice most like the others; else the first ``WRONG_OPTIONS``.
    """
    for three in combinations(wrong, WRONG_OPTIONS):
        choices = [answer, *three]
        unlike = [sum(_unlikeness(each, other) for other in choices) for each in choices]
        if min(unlike[1:]) <= unlike[0]:
            return list(three)
    return list(wrong[:WRONG_OPTIONS])


def _unlikeness(first: Equation, second: Equation) -> float:
    """
    Return how unlike ``first`` and ``second`` are written, from 0 (the same) to 1: the share
    of their numbers, variables, signs and symbols that don't match, in order.
    """
    first_pieces, second_pieces = (
        _PIECE.findall(equation_text(each, brackets=True)) for each in (first, second)
    )
    return 1 - SequenceMatcher(None, first_pieces, second_pieces, autojunk=False).ratio()


def _squares(
    equation: Equation, kinds: Sequence[Sequence[Equation]], others: Sequence[Equation]
) -> Iterator[tuple[Equation, Equation, Equation]]:
    """
    Yield threes of wrong equations for ``equation``: one with other signs, one with another
    of ``kinds``' mistakes in other places, and that one with the first's signs too, read by
    the order of operations (3 x p + 10 and 3(p - 10), then 3(p + 10), for 3 x p - 10). The
    signs come from ``kinds``' mistakes that change only signs, then from ``others``; the other
    mistake from the kinds that change more than signs, then the rest, each in turns.
    """
    signs = _written_signs(equation)
    text = equation_text(equation, brackets=True)
    written: list[tuple[Equation, str]] = []
    for each in [*_taking_turns(kinds), *others]:
        try:
            written.append((each, equation_text(each, brackets=True)))
        except ValueError:  # groups nested too deep to write
            continue
    alike = [
        (each, each_text, _signs_in(each_text))
        for each, each_text in written
        if each_text != text and len(_signs_in(each_text)) == len(signs)
    ]
    sign_only = [
        filled_text(equation, each_signs, brackets=True) == each_text
        for _, each_text, each_signs in alike
    ]
    sign_changes = dict.fromkeys(
        each_signs for (_, _, each_signs), only in zip(alike, sign_only, strict=True) if only
    )
    seconds = [
        (each, each_signs)
        for (each, _, each_signs), only in sorted(
            zip(alike, sign_only, strict=True), key=lambda pair: pair[1]
        )
    ]
    for changed in sign_changes:
        first = _with_signs(equation, changed)
        for second, second_signs in seconds:
            if any(
                new != old and other != old
                for old, new, other in zip(signs, changed, second_signs, strict=True)
            ):
                continue
            both = [
                new if new != old else other
                for old, new, other in zip(signs, changed, second_signs, strict=True)
            ]
            yield first, second, _with_signs(second, both)


def _mistaken_equations(equation: Equation) -> list[list[Equation]]:
    """
    Return the equations students write for ``equation``'s story by mistake, by kind: the sign
    at the variable changed between + and - (127 = 55 + 31 - m for the rest); the grouping moved,
    (a op b) op c for a op (b op c) or back (3(p - 10) for 3 x p - 10); + for x, grouped
    ((5 + 3) for 5 x 3); the last operation's sign flipped (- 17 for + 17); another sign
    flipped; two numbers in each other's places (5 x 436.85 - 143.70 for 5 x 143.70 - 436.85);
    and the variable and the story's total swapped (m = 55 + 31 + 127).
    """
    expression = _expression_side(equation)
    variable = equation_variable(equation)

    def variable_sign(calculation: Calculation) -> Iterator[Expression]:
        if calculation.operation in _ADDING and variable in (calculation.left, calculation.right):
            yield replace(calculation, operation=_FLIPPED[calculation.operation])

    def plus_for_times(calculation: Calculation) -> Iterator[Expression]:
        if calculation.operation is Operation.MULTIPLY:
            yield replace(calculation, operation=Operation.ADD, grouping=Grouping.PARENTHESES)

    def flipped(calculation: Calculation) -> Iterator[Expression]:
        if calculation is not expression:
            yield replace(calculation, operation=_FLIPPED[calculation.operation])

    kinds: list[list[Expression]] = [
        list(_each_rewritten(expression, variable_sign)),
        list(_each_rewritten(expression, _regrouped)),
        list(_each_rewritten(expression, plus_for_times)),
        [replace(expression, operation=_FLIPPED[expression.operation])],
        list(_each_rewritten(expression, flipped)),
        _numbers_swapped(expression),
    ]
    sides = [[_with_side(equation, _unwrapped(each)) for each in kind] for kind in kinds]
    single = equation.right if expression is equation.left else equation.left
    if isinstance(single, Number) and variable is not None:
        swapped = _with_variable(expression, single)
        sides.append([Equation(variable, swapped)])
    return sides


def _other_signs(equation: Equation) -> list[Equation]:
    """
    Return ``equation`` with each other choice of signs written in place of its own, read by the
    order of operations, the fewest changed first.
    """
    signs = _written_signs(equation)
    choices = [each for each in product(Operation, repeat=len(signs)) if each != signs]
    random.shuffle(choices)
    choices.sort(key=lambda each: sum(old != new for old, new in zip(signs, each, strict=True)))
    return [_with_signs(equation, each) for each in choices]


def _numbers_swapped(expression: Expression) -> list[Expression]:
    """
    Return ``expression`` with each two of its numbers that differ in each other's places, in a
    random order: a count with the wrong amount, 5 x 436.85 - 143.70 for 5 x 143.70 - 436.85.
    """
    numbers = _numbers_in_order(expression)
    found: list[Expression] = []
    for first, second in combinations(range(len(numbers)), 2):
        if numbers[first] != numbers[second]:
            swapped = list(numbers)
            swapped[first], swapped[second] = numbers[second], numbers[first]
            found.append(_with_numbers(expression, iter(swapped)))
    random.shuffle(found)
    return found


def _wrong_fits(equation: Equation, variable_value: NumberValue, cents: bool) -> bool:
    """
    Return whether ``equation`` can be a wrong choice: it doesn't hold at ``variable_value``, and
    where its variable is alone, every value in its working is above 0 and whole, or with
    ``cents``, in whole cents, as a sheet's numbers are.
    """
    try:
        holds = value(equation.left, variable_value) == value(equation.right, variable_value)
        if holds:
            return False
        if isinstance(equation.left, Variable) or isinstance(equation.right, Variable):
            expression = _expression_side(equation)
            return all(
                _tidy(each, cents) is not None for each in _calculation_values(expression, {})
            )
    except ZeroDivisionError:
        return False
    return True


def _wrong_values(problem: _Problem) -> list[NumberValue]:
    """
    Return the wrong values of ``problem``'s variable that mistakes come to, a kind at a time in
    a random order so the kinds mix: where the variable is alone, working out the expression with
    each of ``_VALUE_MISTAKES``; where it is inside, the values working backwards reaches
    before its last step; and the variable's value in each of ``_mistaken_equations``. Each is
    above 0 and whole, or in whole cents for a variable that is money with cents, and is listed
    once.
    """
    equation, answer = problem.equation, problem.answer
    expression = _expression_side(equation)
    variable = equation_variable(equation)
    kinds: list[Sequence[NumberValue | None]] = []
    if variable in (equation.left, equation.right):
        kinds += [list(mistaken_values(expression, each)) for each in _VALUE_MISTAKES]
    elif variable is not None:
        single = equation.right if expression is equation.left else equation.left
        kinds.append(_targets(expression, value(single), variable, {})[1:-1])
    for kind in _mistaken_equations(equation):
        kinds.append([_variable_value(each) for each in kind])
    random.shuffle(kinds)
    cents = isinstance(answer, Decimal)
    found: list[NumberValue] = []
    for each in _taking_turns(kinds):
        tidy = None if each is None else _tidy(each, cents)
        if tidy is not None and tidy != answer and tidy not in found:
            found.append(tidy)
    return found


def _ranked(
    answer: NumberValue, wrong: Sequence[NumberValue], rank: int, highest: int
) -> tuple[NumberValue, ...]:
    """
    Return ``WRONG_OPTIONS`` of ``wrong``, in its order, ``rank`` of them below ``answer``;
    where it has too few on a side, values up to ``NEAR`` away fill in, below while they stay
    above 0, and above while they stay within ``highest``; then the other side's. ``highest``
    must be at least ``NEAR`` past ``answer``, so enough always do.
    """
    below = [each for each in wrong if each < answer][:rank]
    above = [each for each in wrong if each > answer][: WRONG_OPTIONS - rank]
    taken = {answer, *below, *above}
    offsets = random.sample(range(1, NEAR + 1), NEAR)
    downs = [answer - each for each in offsets if answer - each > 0 and answer - each not in taken]
    ups = [answer + each for each in offsets if answer + each not in taken]
    within = [each for each in ups if each <= highest]
    short = rank - len(below)
    filling = [
        *downs[:short],
        *within,
        *downs[short:],
    ]
    return (*below, *above, *filling[: WRONG_OPTIONS - len(below) - len(above)])


def _tidy(number: NumberValue, cents: bool) -> NumberValue | None:
    """
    Return ``number`` as a sheet writes it if it is above 0 and whole, or with ``cents``, in
    whole cents: an ``int``, or a ``Decimal`` with ``cents``; else ``None``.
    """
    exact = Fraction(number)
    if exact <= 0:
        return None
    if not cents:
        return exact.numerator if exact.denominator == 1 else None
    if (exact * 100).denominator != 1:
        return None
    return Decimal(int(exact * 100)).scaleb(-2)


def _has_cents(expression: Expression) -> bool:
    """Return whether ``expression`` has an amount of money with cents, a ``Decimal``."""
    match expression:
        case Number(value=number):
            return isinstance(number, Decimal)
        case Calculation(left=left, right=right):
            return _has_cents(left) or _has_cents(right)
        case _:
            return False


def _variable_value(equation: Equation) -> NumberValue | None:
    """
    Return the value of ``equation``'s variable that makes it hold, or ``None`` if it has no
    variable or working it out divides by 0.
    """
    variable = equation_variable(equation)
    if variable is None:
        return None
    if _has(equation.right, variable):
        equation = Equation(equation.right, equation.left)
    try:
        return _targets(equation.left, value(equation.right), variable, {})[-1]
    except ZeroDivisionError:
        return None


def _with_side(equation: Equation, expression: Expression) -> Equation:
    """Return ``equation`` with ``expression`` for the side with its operations."""
    if isinstance(equation.left, Calculation):
        return Equation(expression, equation.right)
    return Equation(equation.left, expression)


def _with_variable(expression: Expression, number: Number) -> Expression:
    """Return ``expression`` with ``number`` in place of its variable."""
    match expression:
        case Variable():
            return number
        case Calculation(left=left, right=right):
            return replace(
                expression, left=_with_variable(left, number), right=_with_variable(right, number)
            )
        case _:
            return expression


def _each_rewritten(
    expression: Expression, rewrite: Callable[[Calculation], Iterable[Expression]]
) -> Iterator[Expression]:
    """Yield ``expression`` with one of its calculations as each of ``rewrite``'s rewrites."""
    if not isinstance(expression, Calculation):
        return
    yield from rewrite(expression)
    for left in _each_rewritten(expression.left, rewrite):
        yield replace(expression, left=left)
    for right in _each_rewritten(expression.right, rewrite):
        yield replace(expression, right=right)


def _regrouped(calculation: Calculation) -> Iterator[Expression]:
    """
    Yield ``calculation`` with its grouping moved: (a op b) op c as a op (b op c), and back, the
    new group in ( ) only where the order of operations needs them.
    """
    match calculation:
        case Calculation(left=Calculation() as inner, right=last):
            moved = Calculation(calculation.operation, inner.right, last)
            grouped = _grouped(moved, inner.operation, on_right=True)
            yield replace(inner, right=grouped, grouping=calculation.grouping)
        case _:
            pass
    match calculation:
        case Calculation(left=first, right=Calculation() as inner):
            moved = Calculation(calculation.operation, first, inner.left)
            grouped = _grouped(moved, inner.operation, on_right=False)
            yield replace(inner, left=grouped, grouping=calculation.grouping)
        case _:
            pass


def _grouped(inner: Calculation, outer: Operation, on_right: bool) -> Calculation:
    """
    Return ``inner`` in ( ) if, on ``outer``'s right with ``on_right``, else its left, the
    order of operations needs them to work it first.
    """
    inner_first = inner.operation not in _ADDING and outer in _ADDING
    needed = not inner_first if on_right else inner.operation in _ADDING and outer not in _ADDING
    return replace(inner, grouping=Grouping.PARENTHESES if needed else Grouping.NONE)


def _unwrapped(expression: Expression) -> Expression:
    """Return ``expression`` without symbols around it, as a whole side of an equation is."""
    if is_grouped(expression):
        return replace(expression, grouping=Grouping.NONE)
    return expression


def _numbers_in_order(expression: Expression) -> list[NumberValue]:
    """Return ``expression``'s numbers in the order they're written."""
    match expression:
        case Number(value=number):
            return [number]
        case Calculation(left=left, right=right):
            return [*_numbers_in_order(left), *_numbers_in_order(right)]
        case _:
            return []


def _with_numbers(expression: Expression, numbers: Iterator[NumberValue]) -> Expression:
    """Return ``expression`` with ``numbers``, taken in written order, for its own."""
    match expression:
        case Number():
            return Number(next(numbers))
        case Calculation(left=left, right=right):
            left = _with_numbers(left, numbers)
            return replace(expression, left=left, right=_with_numbers(right, numbers))
        case _:
            return expression


def _taking_turns[Item](kinds: Sequence[Sequence[Item]]) -> Iterator[Item]:
    """Yield the first of each of ``kinds`` in turn, then the second of each, and so on."""
    for index in range(max((len(each) for each in kinds), default=0)):
        for kind in kinds:
            if index < len(kind):
                yield kind[index]


@cache
def equation_sides(story: Story) -> tuple[Expression, Expression]:
    """Return ``story``'s equation as two expressions, its slot names as variables."""
    left, right = story.equation.split("=")
    return parse(left), parse(right)


def variable_place(story: Story) -> VariablePlace:
    """Return where the unknown is in ``story``'s equation."""
    alone = Variable(UNKNOWN) in equation_sides(story)
    return VariablePlace.ALONE if alone else VariablePlace.INSIDE


def operation_count(story: Story) -> int:
    """Return how many operations ``story``'s equation has."""
    return sum(_operation_count(side) for side in equation_sides(story))


def can_have_cents(story: Story) -> bool:
    """
    Return whether ``story`` can be told with amounts of money with cents: it has money, and no
    division, which with cents rarely comes out even.
    """
    operations = {_operations(side) for side in equation_sides(story)}
    return bool(story.money) and not any(Operation.DIVIDE in each for each in operations)


@lru_cache(maxsize=SUITS_CACHE)
def suits(story: Story, largest_number: int) -> bool:
    """
    Return whether ``story``'s numbers fit ``largest_number`` often enough to draw: it has
    ``lowest_numbers``, and with its counts at the middle of their ranges, its other numbers
    can be set as ``lowest_numbers`` sets them so that every value in its working is above 0
    and at most ``largest_number``, so a typical draw of its counts leaves its sizes room.
    """
    roomy = _smallest(
        story,
        largest_number,
        lambda numbers: _within(story, numbers, largest_number),
        counts_middle=True,
    )
    return roomy is not None and lowest_numbers(story, largest_number) is not None


def draw_numbers(story: Story, largest_number: int, cents: bool = False) -> Numbers:
    """
    Return ``story``'s numbers, its unknown's among them, drawn as the bank's module describes so
    that its equation holds, every number is at least 2, and every value in its working is above
    0 and at most ``largest_number``. With ``cents``, its amounts of money may have cents, and at
    least one does, if ``can_have_cents``; otherwise every number is whole.

    A draw that doesn't fit is drawn again, up to ``DRAW_TRIES`` times, and then the story's
    lowest numbers, ``lowest_numbers``, are taken, so drawing always ends. A story that ``suits``
    ``largest_number`` rarely needs them.

    Raises ``ValueError`` if even the lowest numbers don't fit ``largest_number``.
    """
    with_cents = cents and can_have_cents(story)
    for _ in range(DRAW_TRIES):
        drawn = _drawn(story, largest_number, with_cents)
        numbers = _completed(story, drawn, largest_number, with_cents)
        if numbers is not None:
            return numbers
    numbers = lowest_numbers(story, largest_number)
    if numbers is None:
        raise ValueError(f"No numbers up to {largest_number} fit the story {story.equation!r}.")
    return numbers


def lowest_numbers(story: Story, largest_number: int) -> Numbers | None:
    """
    Return ``story``'s smallest whole numbers that fit ``largest_number`` as ``draw_numbers``
    checks them, or ``None`` if ``_smallest`` finds none: its counts at their lowest, and
    every other number at its lowest but the first, in the bank's order, that must be raised
    for them to fit, such as the amount a product is taken from in ``x = a - b * c + d``.
    """
    numbers = _smallest(
        story,
        largest_number,
        lambda numbers: _completed(story, numbers, largest_number, cents=False) is not None,
    )
    if numbers is None:
        return None
    return _completed(story, numbers, largest_number, cents=False)


def _smallest(
    story: Story,
    largest_number: int,
    fits: Callable[[dict[str, int]], bool],
    counts_middle: bool = False,
) -> dict[str, int] | None:
    """
    Return ``story``'s drawn numbers at ``_lowest`` if they ``fit``; otherwise with the first
    of its sizes, amounts and multiples, in the bank's order, that can make them fit raised to
    the least value up to ``largest_number`` that does; ``None`` if none can alone. A multiple
    stays a multiple of its base.
    """
    numbers = _lowest(story, counts_middle)
    if fits(numbers):
        return numbers
    multiples = dict(story.multiples)
    for name, range_ in story.ranges:
        if range_.kind is Kind.COUNT and name not in multiples:
            continue
        step = numbers[multiples[name]] if name in multiples else 1

        def holds(times: int, name: str = name, step: int = step) -> bool:
            return fits({**numbers, name: times * step})

        least = _least(holds, numbers[name] // step, largest_number // step)
        if least is not None:
            return {**numbers, name: least * step}
    return None


def _least(holds: Callable[[int], bool], low: int, high: int) -> int | None:
    """
    Return the least whole number from ``low`` to ``high`` that ``holds``, or ``None`` if none
    of the numbers probed does. Probes go ``low``, ``low`` + 1, + 3, + 7, … doubling their step,
    then halve the gap below the first that holds, which finds the least wherever every number
    from it up to that probe holds, as raising a number that a value is taken from does.
    """
    below, probe = low - 1, low
    while probe <= high:
        if holds(probe):
            while below + 1 < probe:
                middle = (below + probe) // 2
                if holds(middle):
                    probe = middle
                else:
                    below = middle
            return probe
        below, probe = probe, low + 2 * (probe - low) + 1
    return None


def _lowest(story: Story, counts_middle: bool = False) -> dict[str, int]:
    """
    Return ``story``'s drawn numbers each at its lowest, or with ``counts_middle`` its counts at
    the middle of their ranges; a multiple is the lowest multiple of its base from its own lowest,
    at least twice its base, so dividing by its base doesn't come to 1.
    """
    numbers: dict[str, int] = {}
    for name, range_ in story.ranges:
        if counts_middle and range_.high is not None:
            numbers[name] = (range_.low + range_.high) // 2
        else:
            numbers[name] = range_.low
    for name, base in story.multiples:
        numbers[name] = numbers[base] * max(2, -(-numbers[name] // numbers[base]))
    return numbers


def _drawn(story: Story, largest_number: int, cents: bool) -> Numbers:
    """
    Return ``story``'s numbers drawn from their ranges, all but its derived number: its counts
    first, then its sizes, amounts and multiples in a random order, each size or amount within
    its ``_room``, and an amount up to its share of ``largest_number`` too. A number with no
    room, or a multiple whose range holds no multiple of its base from twice it, is left out, so
    the draw doesn't fit.
    """
    ranges = dict(story.ranges)
    multiples = dict(story.multiples)
    whole: dict[str, int] = {}
    for name, range_ in story.ranges:
        if range_.kind is Kind.COUNT and name not in multiples:
            whole[name] = random.randint(*_bounds(range_, largest_number))
    later = [name for name, _ in story.ranges if name not in whole]
    random.shuffle(later)
    for name in later:
        range_ = ranges[name]
        low, high = _bounds(range_, largest_number)
        if range_.kind is not Kind.COUNT:
            room = _room(story, name, whole, largest_number)
            if room is None:
                continue
            low = room[0]
            high = room[1] if range_.kind is Kind.SIZE else min(high, room[1])
        base = multiples.get(name)
        if base is not None:
            low, high = max(2, -(-low // whole[base])), high // whole[base]
        if low <= high:
            whole[name] = random.randint(low, high) * (1 if base is None else whole[base])
    return _with_cents(story, whole) if cents else dict(whole)


def _bounds(range_: Range, largest_number: int) -> tuple[int, int]:
    """
    Return a count's or an amount's lowest and highest, an amount's highest a share of
    ``largest_number``.
    """
    if range_.high is None:
        highest = largest_number // AMOUNT_SHARE
    else:
        highest = min(range_.high, largest_number)
    return range_.low, max(range_.low, highest)


def _room(
    story: Story, name: str, drawn: Mapping[str, int], largest_number: int
) -> tuple[int, int] | None:
    """
    Return the least and the highest value of ``story``'s size or amount ``name``, from its
    lowest up to ``largest_number``, that keep ``story`` ``_within`` ``largest_number``, with
    the numbers ``drawn`` so far and the rest at their lowest; ``None`` if none does. The least
    is above the lowest for an amount a value is taken from, which must outgrow it. The highest
    is found by halving the range left, which finds it wherever larger values give larger values
    in the working, as they do in the bank's stories.

    A number drawn before the amount it is taken from has no room, as that amount is still at
    its lowest, so the draw doesn't fit and is drawn again.
    """
    numbers = {**_lowest(story), **drawn}

    def holds(value: int) -> bool:
        return _within(story, {**numbers, name: value}, largest_number)

    low = _least(holds, dict(story.ranges)[name].low, largest_number)
    if low is None:
        return None
    least, high = low, largest_number
    while low < high:
        middle = (low + high + 1) // 2
        if holds(middle):
            low = middle
        else:
            high = middle - 1
    return least, low


def _with_cents(story: Story, whole: Mapping[str, int]) -> Numbers:
    """
    Return ``whole`` with cents on each amount of money in it at ``CENTS_SHARE``, and on the last
    one the story writes, not its unknown, if none of those has them yet: cents on the unknown
    alone can leave every number in the story whole, $75.00 and $976.00 with n = 206.50.
    """
    numbers: Numbers = dict(whole)
    amounts = [name for name, _ in story.ranges if name in story.money and name in whole]
    chosen = [name for name in amounts if random.random() < CENTS_SHARE]
    written = [name for name in amounts if name != UNKNOWN]
    if not any(name in written for name in chosen):
        chosen += written[-1:]
    for name in chosen:
        numbers[name] = whole[name] + Decimal(random.randrange(CENTS_STEP, 100, CENTS_STEP)) / 100
    return numbers


def _completed(
    story: Story, numbers: Mapping[str, NumberValue], largest_number: int, cents: bool
) -> Numbers | None:
    """
    Return ``numbers`` with ``story``'s derived number worked out so that its equation holds, or
    ``None`` if a number is missing, a number is below 2, or a number or a value in the working
    doesn't ``_fit``.
    """
    if any(name not in numbers for name, _ in story.ranges):
        return None
    try:
        completed = _with_derived(story, numbers)
        left, right = (_evaluated(side, completed) for side in equation_sides(story))
        working = list(_working(story, completed))
    except ZeroDivisionError:
        return None
    fits = left == right and all(number >= 2 for number in completed.values())
    fits = fits and all(
        _fits(value, largest_number, cents) for value in [*completed.values(), *working]
    )
    fits = fits and not any(_trivial(side, completed) for side in equation_sides(story))
    return completed if fits else None


def _trivial(expression: Expression, numbers: Mapping[str, NumberValue]) -> bool:
    """
    Return whether a step of ``expression``, its variables' values in ``numbers``, does nothing a
    student need work out: a division coming to 1, 5 ÷ 5; or a division undoing a multiplication
    by the same number, 54 x 8 ÷ 8, (35 ÷ 7) x 7 or 7 x (35 ÷ 7).

    Raises ``ZeroDivisionError`` for division by 0.
    """
    if not isinstance(expression, Calculation):
        return False
    left, right = expression.left, expression.right
    if expression.operation is Operation.DIVIDE:
        divisor = _evaluated(right, numbers)
        if _evaluated(left, numbers) == divisor:
            return True
        if isinstance(left, Calculation) and left.operation is Operation.MULTIPLY:
            factors = (_evaluated(left.left, numbers), _evaluated(left.right, numbers))
            if divisor in factors:
                return True
    if expression.operation is Operation.MULTIPLY:
        for quotient, other in ((left, right), (right, left)):
            if (
                isinstance(quotient, Calculation)
                and quotient.operation is Operation.DIVIDE
                and _evaluated(quotient.right, numbers) == _evaluated(other, numbers)
            ):
                return True
    return _trivial(left, numbers) or _trivial(right, numbers)


def _within(story: Story, numbers: Mapping[str, NumberValue], largest_number: int) -> bool:
    """
    Return whether every number of ``story``, its derived one worked out from ``numbers``, and
    every value in its working is above 0 and at most ``largest_number``, whatever their kind.
    So a size added or multiplied has room up to where a value passes the limit, and a size
    subtracted up to where a value reaches 0.
    """
    try:
        completed = _with_derived(story, numbers)
        values = [*completed.values(), *_working(story, completed)]
    except ZeroDivisionError:
        return False
    return all(0 < value <= largest_number for value in values)


def _with_derived(story: Story, numbers: Mapping[str, NumberValue]) -> Numbers:
    """
    Return ``numbers`` with ``story``'s derived number worked out so that its equation holds.

    Raises ``ZeroDivisionError`` for division by 0.
    """
    left, right = equation_sides(story)
    derived = Variable(story.derived)
    if _has(left, derived):
        value = _solved(left, _evaluated(right, numbers), derived, numbers)
    else:
        value = _solved(right, _evaluated(left, numbers), derived, numbers)
    return {**numbers, story.derived: value}


def _solved(
    side: Expression, target: NumberValue, derived: Variable, numbers: Mapping[str, NumberValue]
) -> NumberValue:
    """Return the value of ``derived``, once in ``side``, that makes ``side`` come to ``target``."""
    return _targets(side, target, derived, numbers)[-1]


def _targets(
    side: Expression, target: NumberValue, derived: Variable, numbers: Mapping[str, NumberValue]
) -> list[NumberValue]:
    """
    Return the values that working backwards from ``target`` finds each calculation holding
    ``derived`` in ``side`` must come to, from ``target`` itself, the whole side's, to
    ``derived``'s value: 3 x p - 10 = 47 gives 47, 57, 19.

    Raises ``ZeroDivisionError`` for division by 0.
    """
    found = [target]
    while isinstance(side, Calculation):
        operation = side.operation
        if _has(side.left, derived):
            target = calculate(_UNDO[operation], target, _evaluated(side.right, numbers))
            side = side.left
        else:
            other = _evaluated(side.left, numbers)
            if operation in (Operation.ADD, Operation.MULTIPLY):
                target = calculate(_UNDO[operation], target, other)
            else:
                target = calculate(operation, other, target)
            side = side.right
        found.append(target)
    return found


def _evaluated(expression: Expression, numbers: Mapping[str, NumberValue]) -> NumberValue:
    """
    Return ``expression``'s value, its variables' values in ``numbers``.

    Raises ``ZeroDivisionError`` for division by 0.
    """
    match expression:
        case Number(value=value):
            return value
        case Variable(name=name):
            return numbers[name]
        case Calculation(operation=operation, left=left, right=right):
            return calculate(operation, _evaluated(left, numbers), _evaluated(right, numbers))


def _working(story: Story, numbers: Mapping[str, NumberValue]) -> Iterator[NumberValue]:
    """
    Yield the value of every calculation in ``story``'s equation, its variables' values in
    ``numbers``.

    Raises ``ZeroDivisionError`` for division by 0.
    """
    for side in equation_sides(story):
        yield from _calculation_values(side, numbers)


def _calculation_values(
    expression: Expression, numbers: Mapping[str, NumberValue]
) -> Iterator[NumberValue]:
    """Yield the value of every calculation in ``expression``."""
    if isinstance(expression, Calculation):
        yield _evaluated(expression, numbers)
        yield from _calculation_values(expression.left, numbers)
        yield from _calculation_values(expression.right, numbers)


def _fits(number: NumberValue, largest_number: int, cents: bool) -> bool:
    """
    Return whether ``number`` is above 0, at most ``largest_number``, and whole, or with
    ``cents`` in whole cents.
    """
    kind = isinstance(number, int) or (
        cents and isinstance(number, Decimal) and number == number.quantize(Decimal("0.01"))
    )
    return kind and 0 < number <= largest_number


def _has(expression: Expression, variable: Variable) -> bool:
    """Return whether ``variable`` is in ``expression``."""
    match expression:
        case Calculation(left=left, right=right):
            return _has(left, variable) or _has(right, variable)
        case _:
            return expression == variable


def _operation_count(expression: Expression) -> int:
    """Return how many calculations ``expression`` has."""
    match expression:
        case Calculation(left=left, right=right):
            return 1 + _operation_count(left) + _operation_count(right)
        case _:
            return 0


def _operations(expression: Expression) -> frozenset[Operation]:
    """Return the operations in ``expression``."""
    match expression:
        case Calculation(operation=operation, left=left, right=right):
            return frozenset({operation}) | _operations(left) | _operations(right)
        case _:
            return frozenset()
