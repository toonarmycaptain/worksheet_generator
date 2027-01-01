"""
Data for order of operations questions: exams' ways of asking about simplifying an expression
(its value, an equivalent step, which expression has a value, the first operation, what the
parentheses or brackets indicate, where a worked simplification goes wrong), and forms of some of
them whose answer is a number the question doesn't print, for self-check tiles.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    Grouping,
    GroupSymbols,
    NumberValue,
)
from core.arithmetic_expressions.evaluation import Path
from core.arithmetic_expressions.random_expressions import NumberKind
from core.basic_operations.data import Operation
from core.question import FreeResponse, MultipleChoice, Question, QuestionData


class QuestionType(StrEnum):
    """
    A kind of question on an order of operations sheet. Each is asked written or as multiple
    choice, and some in a form for self-check tiles. Values are stable identifiers for the API
    and storage.
    """

    VALUE = "value"  # the value of an expression
    NEXT_STEP = "next_step"  # an expression equivalent to it, one or two of them
    HAS_VALUE = "has_value"  # which expression has a value, or does not
    FIRST_OPERATION = "first_operation"  # the operation performed first, and why
    PARENTHESES = "parentheses"  # what the parentheses, or the brackets, indicate
    FIND_ERROR = "find_error"  # the step where a worked simplification first goes wrong


# The types a self-check tiles sheet asks, in forms whose answer is a number the question doesn't
# print
TILE_TYPES = (
    QuestionType.VALUE,
    QuestionType.NEXT_STEP,
    QuestionType.HAS_VALUE,
    QuestionType.FIRST_OPERATION,
)


@dataclass(frozen=True)
class SheetSettings:
    """
    What a sheet's expressions may be: how deeply their groups nest, ``levels``, each problem's
    drawn from those given; the kinds of number, ``numbers``; how a group with a group inside is
    written, ``symbols``; whether a multiplication may leave out its sign, ``implied``; and the
    largest number written, and the largest multiplier or divisor.
    """

    levels: tuple[int, ...] = (1, 2)
    numbers: tuple[NumberKind, ...] = tuple(NumberKind)
    symbols: GroupSymbols = GroupSymbols.BRACKETS
    implied: bool = True
    largest_number: int = 50
    largest_multiplier: int = 12


@dataclass(frozen=True)
class Pair:
    """
    Two numbers and the operation between them, as written next to each other, such as 72 - 6.
    They needn't be one calculation of the expression: 2 + 4 in 6[(1 x 2) + (4 x 2)] is a pair.
    ``implied`` writes a multiplication without its sign, as the expression does: 4(3).
    """

    left: NumberValue
    operation: Operation
    right: NumberValue
    implied: bool = False


@dataclass(frozen=True)
class NumberAndGroup:
    """
    A number and a group of two numbers, with the operation between them, such as 45 - (6 + 3):
    one of ``left`` and ``right`` is the group. Like a ``Pair``, it needn't be one calculation
    of the expression: (6 + 3) x 27 in [45 - (6 + 3)] x 27 is one across the brackets' edge.
    ``symbols`` are the group's as written, brackets for [45 - 9] once its inner group is worked,
    and ``implied`` is as for a ``Pair``: 3(49 - 41).
    """

    left: NumberValue | Pair
    operation: Operation
    right: NumberValue | Pair
    symbols: Grouping = Grouping.PARENTHESES
    implied: bool = False


# A does-NOT question's last choices, said outright, since "None of these" would be a double
# negative there: right when every expression shown has the value, or when none has it
ALL_HAVE, NONE_HAVE = "All of them have this value", "None of them have this value"


@dataclass(frozen=True)
class ValueQuestionData(QuestionData[NumberValue]):
    """
    Asks for the value of ``expression``: ``answer``. ``brackets`` writes a group with a group
    inside in brackets, else in parentheses.
    """

    expression: Expression
    brackets: bool
    answer: NumberValue


@dataclass(frozen=True)
class NextStepQuestionData(QuestionData[tuple[Expression, ...]]):
    """
    Asks for an expression equivalent to ``expression``, later in its working: ``answer``.

    Without ``shown``, it asks for one: written, the step after it, either of those in
    ``answer`` (one operation worked, or all those that may be worked next together); with
    lettered choices, one of them. With ``shown``, five expressions in order, it asks for the two
    in ``answer``, lines of its working, circled or chosen.
    """

    expression: Expression
    brackets: bool
    answer: tuple[Expression, ...]
    shown: tuple[Expression, ...] = ()


@dataclass(frozen=True)
class StepBlankQuestionData(QuestionData[NumberValue]):
    """
    Shows ``expression`` equal to ``step``, a line of its working, with the number at ``blank``
    in ``step`` left out; the student finds it: ``answer``. For self-check tiles.
    """

    expression: Expression
    brackets: bool
    step: Expression
    blank: Path
    answer: NumberValue


@dataclass(frozen=True)
class HasValueQuestionData(QuestionData[Expression]):
    """
    Asks which of ``expressions``, in order, has a value of ``target``, or with ``has`` off,
    which does not: ``answer``. Each of the others comes to the value its look asks about only
    by a common mistake.
    """

    expressions: tuple[Expression, ...]
    target: NumberValue
    has: bool
    brackets: bool
    answer: Expression


@dataclass(frozen=True)
class ValueCountQuestionData(QuestionData[int]):
    """
    Asks how many of ``expressions`` have a value of ``target``: ``answer``. Each of the others
    comes to it by a common mistake. For self-check tiles.
    """

    expressions: tuple[Expression, ...]
    target: NumberValue
    brackets: bool
    answer: int


class Why(StrEnum):
    """
    A reason given for performing an operation first. Values are stable identifiers for the API
    and storage.
    """

    IN_PARENTHESES = "in_parentheses"  # because the operation in the parentheses...
    IN_BRACKETS = "in_brackets"  # because the operation in the brackets...
    MULTIPLYING_FIRST = "multiplying_first"  # because x and ÷ come before + and -
    LEFT_TO_RIGHT = "left_to_right"  # because it is the first operation reading left to right
    RIGHT_TO_LEFT = "right_to_left"  # because it is the first reading right to left
    BEFORE = "before"  # because one operation should be performed before another


@dataclass(frozen=True)
class FirstChoice:
    """
    An operation said to be performed first, ``pair``, and why. A ``Why.BEFORE`` reason says the
    pair's operation comes before ``over``: "because multiplication should be performed before
    addition".
    """

    pair: Pair
    why: Why
    over: Operation | None = None


@dataclass(frozen=True)
class FirstOperationQuestionData(QuestionData[FirstChoice]):
    """Asks which operation is performed first in ``expression``, and why: ``answer``."""

    expression: Expression
    brackets: bool
    answer: FirstChoice


@dataclass(frozen=True)
class FirstResultQuestionData(QuestionData[NumberValue]):
    """
    Asks what number the operation performed first in ``expression``, ``pair``, gives:
    ``answer``. For self-check tiles.
    """

    expression: Expression
    brackets: bool
    pair: Pair
    answer: NumberValue


@dataclass(frozen=True)
class Then:
    """
    What is done after a first operation: ``operation`` with ``number``, a number or a group of
    two, the first result on its left with ``result_left``. "multiplying by 4", "subtracting the
    sum from 72", "subtracting the sum of 6 and 3".

    ``names_result`` names the first result where it could go unsaid, "multiplying the sum by
    4". "subtracting the sum from 72" names it either way.
    """

    operation: Operation
    number: NumberValue | Pair
    result_left: bool
    names_result: bool = False


@dataclass(frozen=True)
class Order:
    """A statement that ``first`` is done before ``then``: "Subtract 6 from 72 before ..."."""

    first: Pair | NumberAndGroup
    then: Pair | NumberAndGroup | Then


@dataclass(frozen=True)
class Timing:
    """
    A statement that the parentheses indicate ``pair`` should be solved first, or with ``first``
    off, last.
    """

    pair: Pair
    first: bool


type Statement = Order | Timing


@dataclass(frozen=True)
class ParenthesesQuestionData(QuestionData[Statement]):
    """
    Asks what the parentheses in ``expression``, its only group, indicate: ``answer``. An
    ``Order`` answers "What do these parentheses indicate?", and a ``Timing``, "Which statement
    is true about the parentheses?"; a written question always asks the first.
    """

    expression: Expression
    brackets: bool
    answer: Statement


@dataclass(frozen=True)
class BracketsQuestionData(QuestionData[Order]):
    """
    Asks what the brackets in ``expression`` indicate: ``answer``. They hold a number and a group
    of two numbers, the expression's only other group. With ``brackets`` off they are written as
    parentheses, and the question asks about the outer parentheses.

    With ``symbols``, each choice writes its first operation in symbols, "The brackets indicate
    that 45 - (6 + 3) should be solved before multiplying by 27", else in words, "Subtract the
    sum of 6 and 3 from 45 before multiplying by 27". A written question's answer is in words.
    """

    expression: Expression
    brackets: bool
    answer: Order
    symbols: bool = False


class GroupName(StrEnum):
    """
    What a sentence calls the symbols around a group. Values are stable identifiers for the API
    and storage.
    """

    PARENTHESES = "parentheses"
    BRACKETS = "brackets"
    # Where a group with a group inside it is written in parentheses too
    OUTER_PARENTHESES = "outer_parentheses"
    INNER_PARENTHESES = "inner_parentheses"


@dataclass(frozen=True)
class WholeGroup:
    """
    A statement that the whole of the group in ``symbols`` is what ``then`` is done with: "the
    whole expression in the parentheses needs to be multiplied by 39". With ``then.result_left``
    off, the group is on the right: "36 needs to be divided by the whole expression in ...".

    ``later`` is what is done next with the result, in order, where that takes the whole of it
    too: "... needs to be multiplied by 2 and subtracted from 900".

    ``expression`` is the group itself, given where another group in the same symbols is named
    beside it, to name each by what's in it: "the whole expression 25 - 10 needs to be ...".
    """

    symbols: GroupName
    then: Then
    later: tuple[Then, ...] = ()
    expression: Calculation | None = None


@dataclass(frozen=True)
class BothReasons:
    """
    Two reasons that together say why one step is wrong: "7 x (12 - 4) should be simplified before
    adding 28, and the whole expression in the parentheses needs to be multiplied by 7".
    """

    first: Order | WholeGroup
    second: Order | WholeGroup


@dataclass(frozen=True)
class PairValue:
    """A statement that ``pair`` comes to ``value``, which may be wrong: "5 + 1.2 = 6.2"."""

    pair: Pair
    value: NumberValue


type ErrorReason = Order | WholeGroup | BothReasons | PairValue


@dataclass(frozen=True)
class ErrorChoice:
    """
    A step said to hold the error, ``step``, counting from 1, and why, ``reason``: an operation
    that should be simplified before another, a group that should be worked with as a whole, two
    of these, or what two numbers come to, which the step doesn't show.
    """

    step: int
    reason: ErrorReason


@dataclass(frozen=True)
class FindErrorQuestionData(QuestionData[ErrorChoice]):
    """
    Shows ``expression`` simplified in ``steps``, one of them wrong, and asks in which step the
    error first appears, and why: ``answer``. The steps after it are worked correctly from the
    wrong line. ``sign_before_implied`` writes a x or ÷ just before a multiplication without its
    sign, as in 60 ÷ 6[2 + 8], which the answer doesn't depend on.

    ``corrected`` is what the wrong step should be: the line before it with an operation worked in
    what the answer's reason names, or names first, or for the last step, that line's value. Where
    the step broke up a group that a number multiplies or divides, there may be two versions, the
    first with the number given to each of the group's terms: (2 + 5 x 2)39 + 19 is
    78 + 5 x 2 x 39 + 19, or (2 + 10)39 + 19. After a + or -, there is only the one that keeps
    the group: 14 + 5 x (35 - 31) is 14 + 5 x 4.
    """

    expression: Expression
    steps: tuple[Expression, ...]
    brackets: bool
    answer: ErrorChoice
    corrected: tuple[Expression, ...]
    sign_before_implied: bool = False


# Each kind of question as presented. The tile forms are always written.
# A multiple-choice question can end in a written choice, such as "None of these".
type ValueQuestion = Question[ValueQuestionData, FreeResponse | MultipleChoice[NumberValue | str]]
type NextStepQuestion = Question[
    NextStepQuestionData, FreeResponse | MultipleChoice[Expression | str]
]
type HasValueQuestion = Question[
    HasValueQuestionData, FreeResponse | MultipleChoice[Expression | str]
]
type FirstOperationQuestion = Question[
    FirstOperationQuestionData, FreeResponse | MultipleChoice[FirstChoice | str]
]
type ParenthesesQuestion = Question[
    ParenthesesQuestionData, FreeResponse | MultipleChoice[Statement | str]
]
type BracketsQuestion = Question[BracketsQuestionData, FreeResponse | MultipleChoice[Order | str]]
type FindErrorQuestion = Question[
    FindErrorQuestionData, FreeResponse | MultipleChoice[ErrorChoice | str]
]
type StepBlankQuestion = Question[StepBlankQuestionData, FreeResponse]
type ValueCountQuestion = Question[ValueCountQuestionData, FreeResponse]
type FirstResultQuestion = Question[FirstResultQuestionData, FreeResponse]

# Any question on an order of operations sheet
type OrderOfOperationsQuestion = (
    ValueQuestion
    | NextStepQuestion
    | HasValueQuestion
    | FirstOperationQuestion
    | ParenthesesQuestion
    | BracketsQuestion
    | FindErrorQuestion
    | StepBlankQuestion
    | ValueCountQuestion
    | FirstResultQuestion
)
