"""
Data for equations for word problems: a multi-step story and the equation that represents it,
with a variable standing for the unknown, asked about in exams' ways: choose or write the equation,
fill in its signs, find the variable's value, or choose the expression that shows a result.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.arithmetic_expressions.data import Expression, GroupSymbols, NumberValue
from core.basic_operations.data import Operation
from core.question import FreeResponse, MultipleChoice, Question, QuestionData


class QuestionType(StrEnum):
    """
    A kind of question on an equations for word problems sheet. Each is asked written or as
    multiple choice, and some in a form for self-check tiles. Values are stable identifiers for
    the API and storage.
    """

    EQUATION = "equation"  # the equation for a story
    OPERATION_BOXES = "operation_boxes"  # the signs left out of a story's equation
    VALUE = "value"  # the variable's value, from an equation alone
    STORY_VALUE = "story_value"  # the variable's value, from a story and its equation
    WRITE_AND_SOLVE = "write_and_solve"  # a story's equation, and the variable's value
    RESULT_EXPRESSION = "result_expression"  # the expression that shows a story's result


# The types a self-check tiles sheet asks: their answer is a number the question doesn't print
TILE_TYPES = (QuestionType.VALUE, QuestionType.STORY_VALUE, QuestionType.WRITE_AND_SOLVE)

# The types whose stories may have amounts of money with cents; the others' numbers stay whole
CENTS_TYPES = (QuestionType.STORY_VALUE, QuestionType.RESULT_EXPRESSION)


class VariablePlace(StrEnum):
    """
    Where an equation's variable is. Values are stable identifiers for the API and storage.
    """

    ALONE = "alone"  # alone on one side: c = 45 - (5 x 3) + 17
    INSIDE = "inside"  # inside a calculation: 3 x p - 10 = 47


class NumberKind(StrEnum):
    """
    The kind of numbers a story's amounts are. Values are stable identifiers for the API and
    storage.
    """

    WHOLE = "whole"  # 127, $55
    CENTS = "cents"  # amounts of money with cents: $16.95, $7.50


@dataclass(frozen=True)
class SheetSettings:
    """
    What a sheet's stories and equations may be: how many operations each equation has,
    ``operations``, each problem's drawn from those given; where its variable may be,
    ``variable_places``; the kinds of number, ``numbers``; how a group with a group inside is
    written, ``symbols``; and the largest number in an equation or its working,
    ``largest_number``.
    """

    operations: tuple[int, ...] = (2, 3, 4)
    variable_places: tuple[VariablePlace, ...] = tuple(VariablePlace)
    numbers: tuple[NumberKind, ...] = tuple(NumberKind)
    symbols: GroupSymbols = GroupSymbols.BRACKETS
    largest_number: int = 2_000


@dataclass(frozen=True)
class Equation:
    """Two expressions with an equals sign between them, ``left`` = ``right``."""

    left: Expression
    right: Expression


@dataclass(frozen=True)
class StoryTable:
    """
    A table of a story's numbers: two column headings, then each row's label and its entry, a
    number or the variable.
    """

    headings: tuple[str, str]
    rows: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class WordedStory:
    """
    A story with its numbers in: ``text``, its sentences, and ``table`` if some of its numbers
    are in a table. ``variable`` stands for ``unknown``, what the variable's value means, worded to
    follow it: "m, the amount spent on the video game". ``result`` says what the story comes to,
    its variable's value in, for a story whose variable is alone: "there are 15 lightbulbs still in
    the case". ``money`` writes the variable's value as an amount of money.
    """

    text: str
    table: StoryTable | None
    variable: str
    unknown: str
    result: str | None
    money: bool


@dataclass(frozen=True)
class EquationQuestionData(QuestionData[Equation]):
    """
    Asks for the equation that represents ``story``: ``answer``. ``brackets`` writes a group
    with a group inside in brackets, else in parentheses.
    """

    story: WordedStory
    brackets: bool
    answer: Equation


@dataclass(frozen=True)
class OperationBoxesQuestionData(QuestionData[tuple[Operation, ...]]):
    """
    Shows ``equation``, which represents ``story``, with its signs left out, and asks for them:
    ``answer``, in the order written. ``brackets`` writes a group with a group inside in
    brackets, else in parentheses.
    """

    story: WordedStory
    equation: Equation
    brackets: bool
    answer: tuple[Operation, ...]


@dataclass(frozen=True)
class ValueQuestionData(QuestionData[NumberValue]):
    """
    Asks for the value of the variable in ``equation``: ``answer``. ``brackets`` writes a group
    with a group inside in brackets, else in parentheses.
    """

    equation: Equation
    brackets: bool
    answer: NumberValue


@dataclass(frozen=True)
class StoryValueQuestionData(QuestionData[NumberValue]):
    """
    Tells ``story`` with ``equation``, which represents it, and asks for the variable's value:
    ``answer``. ``brackets`` writes a group with a group inside in brackets, else in
    parentheses.
    """

    story: WordedStory
    equation: Equation
    brackets: bool
    answer: NumberValue


@dataclass(frozen=True)
class WriteAndSolveQuestionData(QuestionData[NumberValue]):
    """
    Asks for an equation that represents ``story``, such as ``equation``, and the variable's value:
    ``answer``. ``brackets`` writes a group with a group inside in brackets, else in
    parentheses.
    """

    story: WordedStory
    equation: Equation
    brackets: bool
    answer: NumberValue


@dataclass(frozen=True)
class ResultExpressionQuestionData(QuestionData[Expression]):
    """
    Asks for the expression that shows ``story``'s result: ``answer``. ``brackets`` writes a
    group with a group inside in brackets, else in parentheses.
    """

    story: WordedStory
    brackets: bool
    answer: Expression


# Each kind of question as presented. The tile forms are always written.
type EquationQuestion = Question[EquationQuestionData, FreeResponse | MultipleChoice[Equation]]
type OperationBoxesQuestion = Question[
    OperationBoxesQuestionData, FreeResponse | MultipleChoice[tuple[Operation, ...]]
]
type ValueQuestion = Question[ValueQuestionData, FreeResponse | MultipleChoice[NumberValue]]
type StoryValueQuestion = Question[
    StoryValueQuestionData, FreeResponse | MultipleChoice[NumberValue]
]
type WriteAndSolveQuestion = Question[
    WriteAndSolveQuestionData, FreeResponse | MultipleChoice[NumberValue]
]
type ResultExpressionQuestion = Question[
    ResultExpressionQuestionData, FreeResponse | MultipleChoice[Expression]
]

# Any question on an equations for word problems sheet
type WordProblemEquationsQuestion = (
    EquationQuestion
    | OperationBoxesQuestion
    | ValueQuestion
    | StoryValueQuestion
    | WriteAndSolveQuestion
    | ResultExpressionQuestion
)
