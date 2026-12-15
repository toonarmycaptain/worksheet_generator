"""
What an equations for word problems question shows: its story with the numbers in, its question,
the equations and expressions under it, the wording of its options, the answer key's entry, and
on a self-check tiles sheet, the answer as the bank shows it.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from decimal import Decimal

from core.arithmetic_expressions.data import Calculation, Expression, Number, NumberValue, Variable
from core.arithmetic_expressions.evaluation import value
from core.arithmetic_expressions.representation import (
    expression_text,
    value_pieces,
    with_symbols,
)
from core.basic_operations.data import Operation
from core.basic_operations.representation import SYMBOLS
from core.question import BLANK
from core.self_check_tiles import TileQuestion
from core.word_problem_equations.data import (
    Equation,
    EquationQuestionData,
    NumberKind,
    OperationBoxesQuestionData,
    QuestionType,
    ResultExpressionQuestionData,
    StoryTable,
    StoryValueQuestionData,
    ValueQuestionData,
    VariablePlace,
    WordedStory,
    WriteAndSolveQuestionData,
)
from core.word_problem_equations.stories import UNKNOWN, Story
from core.written_numbers import inline

WORD_PROBLEM_EQUATIONS_NAME = "Equations for Multi-Step Problems"
QUESTION_TYPE_NAMES = {
    QuestionType.EQUATION: "Equation for a story",
    QuestionType.OPERATION_BOXES: "Missing signs in an equation",
    QuestionType.VALUE: "Value of the unknown in an equation",
    QuestionType.STORY_VALUE: "Value of the unknown, with its story",
    QuestionType.WRITE_AND_SOLVE: "Write an equation and solve it",
    QuestionType.RESULT_EXPRESSION: "Expression for a story's result",
}
VARIABLE_PLACE_NAMES = {
    VariablePlace.ALONE: (
        "Alone on one side: c = 45 \N{MINUS SIGN} (5 \N{MULTIPLICATION SIGN} 3) + 17"
    ),
    VariablePlace.INSIDE: (
        "Inside the equation: 3 \N{MULTIPLICATION SIGN} p \N{MINUS SIGN} 10 = 47"
    ),
}
NUMBER_KIND_NAMES = {
    NumberKind.WHOLE: "Whole numbers",
    NumberKind.CENTS: "Money with cents",
}
EQUALS = " = "
_NAME_SLOT = re.compile(r"\{n(\d)\}")
_SIGN_TEXT = frozenset(SYMBOLS.values())

# Any question's data
type WordProblemEquationsQuestionData = (
    EquationQuestionData
    | OperationBoxesQuestionData
    | ValueQuestionData
    | StoryValueQuestionData
    | WriteAndSolveQuestionData
    | ResultExpressionQuestionData
)
# The data of the forms a self-check tiles sheet asks
type TileQuestionData = ValueQuestionData | StoryValueQuestionData | WriteAndSolveQuestionData
# The data of the questions whose answer is the variable's value
type VariableValueQuestionData = TileQuestionData


def name_count(story: Story) -> int:
    """Return how many names ``story`` tells of: the highest ``{n1}``, ``{n2}`` or ``{n3}``."""
    texts = (story.text, story.unknown, story.result or "")
    return max((int(found) for text in texts for found in _NAME_SLOT.findall(text)), default=0)


def worded_story(
    story: Story, numbers: Mapping[str, NumberValue], names: Sequence[str]
) -> WordedStory:
    """
    Return ``story`` with its ``numbers`` and ``names`` in, ``names`` the first, second and third
    it tells of, as many as ``name_count``. Its unknown's slots take its variable, and its result
    the unknown's value.
    """
    slots = {
        name: number_text(number, money=name in story.money)
        for name, number in numbers.items()
        if name != UNKNOWN
    }
    slots[UNKNOWN] = story.variable
    named = {f"n{index}": name for index, name in enumerate(names, start=1)}
    table = None
    if story.table is not None:
        rows = tuple((label, slots[slot]) for label, slot in story.table.rows)
        table = StoryTable(story.table.headings, rows)
    result = None
    if story.result is not None:
        answer = number_text(numbers[UNKNOWN], money=UNKNOWN in story.money)
        result = story.result.format(r=answer, **named)
    return WordedStory(
        text=story.text.format(**slots, **named),
        table=table,
        variable=story.variable,
        unknown=story.unknown.format(**named),
        result=result,
        money=UNKNOWN in story.money,
    )


def number_text(number: NumberValue, money: bool = False) -> str:
    """
    Return ``number`` written inline with commas, an amount of money with cents, a ``Decimal``,
    in two places: 1,368, 16.95, 55.00.
    """
    return inline(value_pieces(number, money=money))


def side_text(expression: Expression, *, brackets: bool) -> str:
    """
    Return one side of an equation, or an expression, written inline: its groups in parentheses,
    a group with parentheses inside in brackets with ``brackets``, as exams write them, else in
    parentheses too, whatever symbols ``expression`` has; and its amounts of money with cents in
    two places.
    """
    return expression_text(with_symbols(expression), money=True, brackets=brackets)


def equation_text(equation: Equation, *, brackets: bool) -> str:
    """Return ``equation`` written inline, its sides as ``side_text``: "3 x p - 10 = 47"."""
    return (
        side_text(equation.left, brackets=brackets)
        + EQUALS
        + side_text(equation.right, brackets=brackets)
    )


def boxes_text(equation: Equation, *, brackets: bool) -> str:
    """
    Return ``equation`` written as ``equation_text``, each of its signs a ``BLANK``:
    "94 = 32 ☐ b ☐ 30".
    """
    written = equation_text(equation, brackets=brackets)
    return "".join(BLANK if each in _SIGN_TEXT else each for each in written)


def filled_text(equation: Equation, signs: Sequence[Operation], *, brackets: bool) -> str:
    """Return ``boxes_text`` of ``equation`` with ``signs`` in its boxes, in order."""
    filled = iter(SYMBOLS[sign] for sign in signs)
    boxes = boxes_text(equation, brackets=brackets)
    return "".join(next(filled) if each == BLANK else each for each in boxes)


def signs_text(signs: Sequence[Operation]) -> str:
    """Return signs as a choice names them: "x, +"."""
    return ", ".join(SYMBOLS[sign] for sign in signs)


def question(data: WordProblemEquationsQuestionData, choices: bool) -> str:
    """
    Return the question, as exams word it, worded for lettered choices with ``choices``, else
    for a written answer. The story, its table and the equation are drawn above it, not written
    in it.
    """
    match data:
        case EquationQuestionData():
            find = _find(data.story)
            if choices:
                return f"Which equation can be used to find {find}?"
            return f"Write an equation that can be used to find {find}."
        case OperationBoxesQuestionData():
            if choices:
                return "Which signs complete the equation, in order?"
            return "Write a sign in each box to complete the equation."
        case ValueQuestionData():
            return f"What is the value of {_variable_name(data.equation)}?"
        case StoryValueQuestionData():
            variable = data.story.variable
            return (
                f"The equation can be used to find {_find(data.story)}. What is the value of "
                f"{variable}?"
            )
        case WriteAndSolveQuestionData():
            variable = data.story.variable
            ask = "What is" if choices else "Then find"
            end = "?" if choices else "."
            return (
                f"Write an equation that can be used to find {_find(data.story)}. {ask} the "
                f"value of {variable}{end}"
            )
        case ResultExpressionQuestionData():
            if choices:
                return f"Which expression can be used to show that {data.story.result}?"
            return f"Write an expression that can be used to show that {data.story.result}."


def solution(data: WordProblemEquationsQuestionData) -> str:
    """
    Return the answer key's entry, after the correct letters for lettered choices: the answer,
    with the working that shows it where it helps.
    """
    brackets = data.brackets
    match data:
        case EquationQuestionData():
            return equation_text(data.answer, brackets=brackets)
        case OperationBoxesQuestionData():
            filled = filled_text(data.equation, data.answer, brackets=brackets)
            return f"{signs_text(data.answer)}: {filled}"
        case ValueQuestionData() | StoryValueQuestionData():
            solved = equation_text(_solved(data.equation, data.answer), brackets=brackets)
            return f"{_variable_value(data)}: {solved}"
        case WriteAndSolveQuestionData():
            return f"{equation_text(data.equation, brackets=brackets)}; {_variable_value(data)}"
        case ResultExpressionQuestionData():
            result = number_text(value(data.answer), money=data.story.money)
            return f"{side_text(data.answer, brackets=brackets)}{EQUALS}{result}"


def option_text(
    option: Equation | Expression | tuple[Operation, ...] | NumberValue, *, brackets: bool
) -> str:
    """
    Return a lettered choice written inline: an equation or an expression, a group with a group
    inside in brackets with ``brackets``, else in parentheses; signs; or a value.
    """
    match option:
        case Equation():
            return equation_text(option, brackets=brackets)
        case Number() | Variable() | Calculation():
            return side_text(option, brackets=brackets)
        case tuple():
            return signs_text(option)
        case _:
            return number_text(option, money=isinstance(option, Decimal))


def tile_answer(data: TileQuestionData) -> str:
    """Return the answer as the self-check tiles bank shows it: "19", "16.95"."""
    return number_text(data.answer, money=isinstance(data.answer, Decimal))


def word_problem_equations_tile_question(data: TileQuestionData) -> TileQuestion:
    """
    Convert a tiles form's data to a ``TileQuestion``: the prompt is the question, the answer as
    the bank shows it, and the solution the answer key's entry.
    """
    return TileQuestion(
        prompt=question(data, choices=False), answer=tile_answer(data), solution=solution(data)
    )


def _find(story: WordedStory) -> str:
    """Return the variable and what it stands for: "m, the amount spent on the video game"."""
    return f"{story.variable}, {story.unknown}"


def _variable_value(data: VariableValueQuestionData) -> str:
    """Return the variable with its value: "p = 19"."""
    answer = number_text(data.answer, money=isinstance(data.answer, Decimal))
    return f"{_variable_name(data.equation)}{EQUALS}{answer}"


def equation_variable(equation: Equation) -> Variable | None:
    """Return ``equation``'s variable, or ``None`` if it has none."""
    for side in (equation.left, equation.right):
        found = _variable(side)
        if found is not None:
            return found
    return None


def _variable_name(equation: Equation) -> str:
    """Return the name of ``equation``'s variable. Raises ``ValueError`` if it has none."""
    variable = equation_variable(equation)
    if variable is None:
        raise ValueError("The equation has no variable.")
    return variable.name


def _variable(expression: Expression) -> Variable | None:
    """Return the variable in ``expression``, or ``None`` if it has none."""
    match expression:
        case Variable():
            return expression
        case Calculation(left=left, right=right):
            return _variable(left) or _variable(right)
        case _:
            return None


def _solved(equation: Equation, variable_value: NumberValue) -> Equation:
    """Return ``equation`` with ``variable_value`` in place of its variable."""
    return Equation(_put(equation.left, variable_value), _put(equation.right, variable_value))


def _put(expression: Expression, variable_value: NumberValue) -> Expression:
    """Return ``expression`` with ``variable_value`` in place of its variable."""
    match expression:
        case Variable():
            return Number(variable_value)
        case Calculation(left=left, right=right):
            return replace(
                expression, left=_put(left, variable_value), right=_put(right, variable_value)
            )
        case _:
            return expression
