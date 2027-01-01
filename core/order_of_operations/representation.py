"""
What an order of operations question shows: its question, the expressions and steps under it,
the wording of its options, the answer key's entry, and on a self-check tiles sheet, the answer
as the bank shows it. Expressions are pieces, so a PDF can stack their fractions.
"""

from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    Grouping,
    Number,
    NumberValue,
    Variable,
)
from core.arithmetic_expressions.evaluation import replaced, steps, value
from core.arithmetic_expressions.random_expressions import NumberKind
from core.arithmetic_expressions.representation import (
    expression_pieces,
    expression_text,
    value_pieces,
)
from core.basic_operations.data import Operation
from core.basic_operations.representation import SYMBOLS
from core.order_of_operations.data import (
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
    Pair,
    PairValue,
    ParenthesesQuestionData,
    QuestionType,
    Statement,
    StepBlankQuestionData,
    Then,
    Timing,
    ValueCountQuestionData,
    ValueQuestionData,
    WholeGroup,
    Why,
)
from core.question import BLANK
from core.self_check_tiles import TileQuestion
from core.written_numbers import Pieces, inline, merge_pieces

ORDER_OF_OPERATIONS_NAME = "Order of Operations"
QUESTION_TYPE_NAMES = {
    QuestionType.VALUE: "Find the value",
    QuestionType.NEXT_STEP: "Choose the next step",
    QuestionType.HAS_VALUE: "Which has the value?",
    QuestionType.FIRST_OPERATION: "Which operation first?",
    QuestionType.PARENTHESES: "What the parentheses and brackets show",
    QuestionType.FIND_ERROR: "Find the error",
}
# How deeply groups nest, by level, with what it looks like
LEVEL_NAMES = {
    0: "No grouping: 20 \N{MINUS SIGN} 3 \N{MULTIPLICATION SIGN} 4 + 6",
    1: "One level: 8 \N{MULTIPLICATION SIGN} (3.8 + 13.2) \N{MINUS SIGN} 6",
    2: "Two levels: [45 \N{MINUS SIGN} (6 + 3)] \N{MULTIPLICATION SIGN} 27",
}
NUMBER_KIND_NAMES = {
    NumberKind.WHOLE: "Whole numbers",
    NumberKind.DECIMAL: "Decimals",
    NumberKind.FRACTION: "Fractions",
}
NOUNS = {
    Operation.ADD: "addition",
    Operation.SUBTRACT: "subtraction",
    Operation.MULTIPLY: "multiplication",
    Operation.DIVIDE: "division",
}
RESULTS = {
    Operation.ADD: "sum",
    Operation.SUBTRACT: "difference",
    Operation.MULTIPLY: "product",
    Operation.DIVIDE: "quotient",
}
# Each operation as an instruction, and as done after something
DO = {
    Operation.ADD: "Add",
    Operation.SUBTRACT: "Subtract",
    Operation.MULTIPLY: "Multiply",
    Operation.DIVIDE: "Divide",
}
DOING = {
    Operation.ADD: "adding",
    Operation.SUBTRACT: "subtracting",
    Operation.MULTIPLY: "multiplying",
    Operation.DIVIDE: "dividing",
}
# What a part needs to have done to it, and the word before the other number
NEEDS = {
    Operation.ADD: ("added", "to"),
    Operation.SUBTRACT: ("subtracted", "from"),
    Operation.MULTIPLY: ("multiplied", "by"),
    Operation.DIVIDE: ("divided", "by"),
}
REASONS = {
    Why.IN_PARENTHESES: "the operation in the parentheses should be performed first",
    Why.IN_BRACKETS: "the operation in the brackets should be performed first",
    Why.MULTIPLYING_FIRST: "multiplication and division should be performed before addition "
    "and subtraction",
    Why.LEFT_TO_RIGHT: "it is the first operation when reading left to right",
    Why.RIGHT_TO_LEFT: "it is the first operation when reading right to left",
}
GROUP_NAMES = {
    GroupName.PARENTHESES: "parentheses",
    GroupName.BRACKETS: "brackets",
    GroupName.OUTER_PARENTHESES: "outer parentheses",
    GroupName.INNER_PARENTHESES: "inner parentheses",
}
EQUALS = " = "
# Written where a step's box goes, then swapped for it: no number on a sheet has five decimal
# places
_BOX_MARK = Decimal("0.00001")

# Any question's data
type OrderOfOperationsQuestionData = (
    ValueQuestionData
    | NextStepQuestionData
    | StepBlankQuestionData
    | HasValueQuestionData
    | ValueCountQuestionData
    | FirstOperationQuestionData
    | FirstResultQuestionData
    | ParenthesesQuestionData
    | BracketsQuestionData
    | FindErrorQuestionData
)
# The data of the forms a self-check tiles sheet asks
type TileQuestionData = (
    ValueQuestionData | StepBlankQuestionData | ValueCountQuestionData | FirstResultQuestionData
)
# An option of any question
type Option = NumberValue | Expression | FirstChoice | Statement | ErrorChoice | str


def question(data: OrderOfOperationsQuestionData, choices: bool) -> str:
    """
    Return the question, as exams word it where they ask it, worded for lettered choices with
    ``choices``, else for a written answer. The expression, steps or expressions to circle are
    drawn below it, not written in it.
    """
    match data:
        case ValueQuestionData():
            return "What is the value of this expression?"
        case NextStepQuestionData():
            if data.shown and choices:
                return (
                    "Which expressions are equivalent to the expression shown? Select TWO "
                    "correct answers."
                )
            if data.shown:
                return "Circle the two expressions that are equivalent to the expression shown."
            if choices:
                return "Which expression is equivalent to the expression shown?"
            return "Write the expression after the next step."
        case StepBlankQuestionData():
            return "What number goes in the box?"
        case HasValueQuestionData():
            has = "has" if data.has else "does NOT have"
            target = number_text(data.target)
            if choices:
                return f"Which expression {has} a value of {target}?"
            return f"Circle the expression that {has} a value of {target}."
        case ValueCountQuestionData():
            return f"How many of these expressions have a value of {number_text(data.target)}?"
        case FirstOperationQuestionData():
            asked = "Which operation should be performed first when simplifying this expression?"
            return asked if choices else f"{asked} Explain why."
        case FirstResultQuestionData():
            return "What number does the first operation give?"
        case ParenthesesQuestionData():
            if not choices:
                return "What do the parentheses tell you to do in this expression?"
            if isinstance(data.answer, Timing):
                return "Which statement is true about the parentheses in this expression?"
            return "What do these parentheses indicate in the expression?"
        case BracketsQuestionData():
            if not choices:
                return f"What do the {_outer_symbols(data)} tell you to do in this expression?"
            return f"What do the {_outer_symbols(data)} indicate in the expression?"
        case FindErrorQuestionData():
            asked = (
                "An expression is incorrectly simplified as shown. In which step does the error "
                "first appear?"
            )
            return asked if choices else f"{asked} Explain the error."


def shown_lines(data: OrderOfOperationsQuestionData) -> list[Pieces]:
    """
    Return the lines drawn under the question: the expression; for a step with a box, the
    expression equal to the step; for a worked simplification, the given expression and each
    step, labelled. None for questions whose expressions are the ones to choose from or circle.
    """
    match data:
        case HasValueQuestionData() | ValueCountQuestionData():
            return []
        case StepBlankQuestionData():
            return [
                merge_pieces([*_pieces(data.expression, data.brackets), EQUALS, *boxed_step(data)])
            ]
        case FindErrorQuestionData():
            lines = [merge_pieces(["Given: ", *_error_pieces(data, data.expression)])]
            for number, each in enumerate(data.steps, start=1):
                lines.append(merge_pieces([f"Step {number}: ", *_error_pieces(data, each)]))
            return lines
    return [_pieces(data.expression, data.brackets)]


def boxed_step(data: StepBlankQuestionData) -> Pieces:
    """Return the step with its left-out number written as a box, ``BLANK``, to write in."""
    pieces = _pieces(replaced(data.step, data.blank, Number(_BOX_MARK)), data.brackets)
    mark = number_text(_BOX_MARK)
    return tuple(
        piece.replace(mark, BLANK) if isinstance(piece, str) else piece for piece in pieces
    )


def circled(data: OrderOfOperationsQuestionData, choices: bool) -> list[Pieces]:
    """
    Return the expressions drawn without letters under a question, to circle or to count: the
    five to choose two from and the four to choose one from, when written, and the four to
    count. None otherwise.
    """
    match data:
        case NextStepQuestionData() if data.shown and not choices:
            return [_pieces(each, data.brackets) for each in data.shown]
        case HasValueQuestionData() if not choices:
            return [_pieces(each, data.brackets) for each in data.expressions]
        case ValueCountQuestionData():
            return [_pieces(each, data.brackets) for each in data.expressions]
    return []


def option_pieces(data: OrderOfOperationsQuestionData, option: Option) -> Pieces:
    """
    Return a lettered choice as written: a value, an expression in the question's symbols, or a
    sentence.
    """
    match option:
        case str():  # a written last choice, such as "None of these"
            return (option,)
        case int() | Decimal() | Fraction():
            return value_pieces(option)
        case Number() | Variable() | Calculation():
            return _pieces(option, data.brackets)
        case FirstChoice():
            return (first_choice_text(option),)
        case Order() if isinstance(data, BracketsQuestionData):
            return (brackets_statement_text(data, option),)
        case Order() | Timing():
            return (statement_text(option),)
        case ErrorChoice():
            return (error_choice_text(option),)


def number_text(number: NumberValue) -> str:
    """Return a number written inline: 1,368, 2.7, 10 1/4."""
    return inline(value_pieces(number))


def pair_text(pair: Pair | NumberAndGroup) -> str:
    """
    Return a pair as written, with the minus sign: "72 - 6", "45 - (6 + 3)", "3 x [45 - 9]", or
    ``implied``, "4(3)", "3(49 - 41)", "(2 + 10)39".
    """
    brackets = isinstance(pair, NumberAndGroup) and pair.symbols is Grouping.BRACKETS
    opened, closed = "[]" if brackets else "()"
    left, right = (
        f"{opened}{pair_text(side)}{closed}" if isinstance(side, Pair) else number_text(side)
        for side in (pair.left, pair.right)
    )
    if pair.implied:
        grouped = isinstance(pair.left, Pair) or isinstance(pair.right, Pair)
        return f"{left}{right}" if grouped else f"{left}({right})"
    return f"{left} {SYMBOLS[pair.operation]} {right}"


def first_choice_text(choice: FirstChoice) -> str:
    """Return a first operation with its reason, as exams word it: "5 + 3, because ..."."""
    if choice.why is Why.BEFORE:
        assert choice.over is not None
        reason = f"{NOUNS[choice.pair.operation]} should be performed before {NOUNS[choice.over]}"
    else:
        reason = REASONS[choice.why]
    return f"{pair_text(choice.pair)}, because {reason}"


def statement_text(statement: Statement) -> str:
    """
    Return a statement about a group, as exams word them: "Subtract 6 from 72 before
    multiplying by 4", or "The parentheses indicate that 8 + 2 should be solved first."
    """
    if isinstance(statement, Timing):
        when = "first" if statement.first else "last"
        return f"The parentheses indicate that {pair_text(statement.pair)} should be solved {when}."
    first = statement.first
    return f"{_working_text(first, DO[first.operation])} before {_after(statement)}"


def brackets_statement_text(data: BracketsQuestionData, statement: Order) -> str:
    """
    Return a statement about the brackets in ``data``'s expression, in words, as
    ``statement_text`` returns it, or in symbols: "The brackets indicate that 45 - (6 + 3)
    should be solved before multiplying by 27."
    """
    if not data.symbols:
        return statement_text(statement)
    then = statement.then
    after = pair_text(then) if isinstance(then, NumberAndGroup) else _after(statement)
    return (
        f"The {_outer_symbols(data)} indicate that {pair_text(statement.first)} should be solved "
        f"before {after}."
    )


def error_choice_text(choice: ErrorChoice) -> str:
    """
    Return a step said to hold the error, with its reason: "Step 1, because 4 x 6 should be
    simplified before adding 3", "Step 2, because the whole expression in the parentheses needs
    to be multiplied by 39", or "Step 3, because 5 + 1.2 = 6.2".
    """
    return f"Step {choice.step}, because {error_reason_text(choice.reason)}"


def error_reason_text(reason: ErrorReason) -> str:
    """Return why a step is an error, as ``error_choice_text`` gives it after "because"."""
    match reason:
        case Order():
            return f"{pair_text(reason.first)} should be simplified before {_after(reason)}"
        case WholeGroup():
            return _whole_group_text(reason)
        case BothReasons(first, second):
            return f"{error_reason_text(first)}, and {error_reason_text(second)}"
        case PairValue(pair, result):
            return f"{pair_text(pair)} = {number_text(result)}"


def solution(data: OrderOfOperationsQuestionData) -> str:
    """
    Return the answer key's entry, after the correct letters for lettered choices: the answer,
    with the working that shows it where it helps.
    """
    match data:
        case ValueQuestionData():
            return f"{number_text(data.answer)}: {_working(data.expression, data.brackets)}"
        case NextStepQuestionData():
            joined = " and " if data.shown else ", or "
            return joined.join(_text(each, data.brackets) for each in data.answer)
        case StepBlankQuestionData():
            filled = _text(data.step, data.brackets)
            return f"{number_text(data.answer)}: {_text(data.expression, data.brackets)} = {filled}"
        case HasValueQuestionData():
            values = "; ".join(_valued(each, data.brackets) for each in data.expressions)
            return f"{_text(data.answer, data.brackets)}. {values}"
        case ValueCountQuestionData():
            values = "; ".join(_valued(each, data.brackets) for each in data.expressions)
            return f"{data.answer}: {values}"
        case FirstOperationQuestionData():
            return first_choice_text(data.answer)
        case FirstResultQuestionData():
            return (
                f"{number_text(data.answer)}: {pair_text(data.pair)} = {number_text(data.answer)}"
            )
        case ParenthesesQuestionData():
            return statement_text(data.answer)
        case BracketsQuestionData():
            return brackets_statement_text(data, data.answer)
        case FindErrorQuestionData():
            should = ", or ".join(_error_text(data, each) for each in data.corrected)
            return f"{error_choice_text(data.answer)}. Step {data.answer.step} should be {should}."


def tile_answer(data: OrderOfOperationsQuestionData) -> str:
    """Return the answer as the self-check tiles bank shows it, inline: "972", "10 1/4"."""
    return inline(tile_answer_pieces(data))


def tile_answer_pieces(data: OrderOfOperationsQuestionData) -> Pieces:
    """Return the answer as the self-check tiles bank draws it, its fractions stacked."""
    match data:
        case ValueCountQuestionData():
            return (str(data.answer),)
        case ValueQuestionData() | StepBlankQuestionData() | FirstResultQuestionData():
            return value_pieces(data.answer)
    raise ValueError("Only a tiles form's answer is in the bank.")


def order_of_operations_tile_question(data: TileQuestionData) -> TileQuestion:
    """
    Convert a tiles form's data to a ``TileQuestion``: the prompt is the question, the answer as
    the bank shows it, and the solution the answer key's entry.
    """
    return TileQuestion(
        prompt=question(data, choices=False), answer=tile_answer(data), solution=solution(data)
    )


def _outer_symbols(data: BracketsQuestionData) -> str:
    """Return what the question calls the symbols around the outer group."""
    return "brackets" if data.brackets else "outer parentheses"


def _operand(side: NumberValue | Pair) -> str:
    """Return one side of an operation in words: "45", or a group's result, "the sum of 6 and 3"."""
    if isinstance(side, Pair):
        left, right = number_text(side.left), number_text(side.right)
        return f"the {RESULTS[side.operation]} of {left} and {right}"
    return number_text(side)


def _working_text(pair: Pair | NumberAndGroup, verb: str) -> str:
    """
    Return working ``pair``, in words after ``verb``, its operation in ``DO`` or ``DOING``:
    "Subtract 6 from 72", "multiplying 4 by 72", "Subtract the sum of 6 and 3 from 45".
    """
    left, right = _operand(pair.left), _operand(pair.right)
    match pair.operation:
        # not "Add 15 and the product of 5 and 2", which reads as three numbers added
        case Operation.ADD if isinstance(pair.left, Pair):
            return f"{verb} {right} to {left}"
        case Operation.ADD if isinstance(pair.right, Pair):
            return f"{verb} {left} to {right}"
        case Operation.ADD:
            return f"{verb} {left} and {right}"
        case Operation.SUBTRACT:
            return f"{verb} {right} from {left}"
        case Operation.MULTIPLY | Operation.DIVIDE:
            return f"{verb} {left} by {right}"


def _after(statement: Order) -> str:
    """Return what a statement says is done second: "multiplying by 4", "adding 4 and 6"."""
    then = statement.then
    if isinstance(then, Then):
        return _doing_with_result(then, statement.first)
    return _working_text(then, DOING[then.operation])


def _doing_with_result(then: Then, first: Pair | NumberAndGroup) -> str:
    """
    Return what's done with the result of ``first``: "multiplying by 4", "adding 4",
    "subtracting 6", or with the result on the right, "subtracting the sum from 72", "dividing
    40 by the sum". With ``then.names_result``, the others name it too: "multiplying the sum by
    4", "adding 4 to the product".
    """
    number = _operand(then.number)
    # not "Add 5 to the sum of 6 and 3 before multiplying the sum by 4", or "Multiply 45 by 27
    # before subtracting the product of 6 and 3 from the product", which could be either one
    same_noun = isinstance(then.number, Pair) and then.number.operation is first.operation
    unclear = isinstance(first, NumberAndGroup) or same_noun
    result = "the result" if unclear else f"the {RESULTS[first.operation]}"
    if not then.names_result and (
        then.result_left or then.operation in (Operation.ADD, Operation.MULTIPLY)
    ):
        by = " by" if then.operation in (Operation.MULTIPLY, Operation.DIVIDE) else ""
        return f"{DOING[then.operation]}{by} {number}"
    left, right = (result, number) if then.result_left else (number, result)
    match then.operation:
        case Operation.ADD:
            return f"adding {number} to {result}"
        case Operation.SUBTRACT:
            return f"subtracting {right} from {left}"
        case Operation.MULTIPLY:
            return f"multiplying {left} by {right}"
        case Operation.DIVIDE:
            return f"dividing {left} by {right}"


def _whole_group_text(group: WholeGroup) -> str:
    """
    Return what the whole of a group is done with: "the whole expression in the brackets needs
    to be subtracted from 14", "36 needs to be divided by the whole expression in the brackets".
    What's done next follows it: "... needs to be multiplied by 2 and subtracted from 900", or
    where the other number is what's divided or subtracted, "..., and 48 needs to be divided by
    the result".

    What's done after the other number is divided follows with "then": "36 needs to be divided by
    the whole expression in the parentheses and then multiplied by 2", as with "and" alone it could
    be the parentheses that are multiplied. Nothing follows a subtraction (``_broken_reason``), of
    which "then" would say the wrong thing.

    A group with its ``expression`` is named by that: "the whole expression 25 - 10 needs to be
    multiplied by the sum of 2 and 7".
    """
    if group.expression is None:
        result = f"the whole expression in the {GROUP_NAMES[group.symbols]}"
    else:
        inside = replace(group.expression, grouping=Grouping.NONE)
        result = f"the whole expression {expression_text(inside, sign_before_implied=True)}"
    # what each clause is about, whether that's the other number, and what is done to it:
    # "multiplied", "by 2"
    clauses: list[tuple[str, bool, list[tuple[str, str]]]] = []
    for then in (group.then, *group.later):
        done, joined = NEEDS[then.operation]
        other = _operand(then.number)
        # "36 needs to be divided by" the group, and "3 needs to be subtracted from" it
        about_other = (then.operation is Operation.DIVIDE and not then.result_left) or (
            then.operation is Operation.SUBTRACT and then.result_left
        )
        if about_other or not clauses:
            clauses.append((other if about_other else result, about_other, []))
        clauses[-1][2].append((done, f"{joined} {result if about_other else other}"))
        result = "the result"
    return ", and ".join(
        f"{about} needs to be {_done_text(done, in_turn)}" for about, in_turn, done in clauses
    )


def _done_text(done: Sequence[tuple[str, str]], in_turn: bool) -> str:
    """
    Return what is done to something, in order: "multiplied by 2 and subtracted from 900", or
    where it's one thing each time, "multiplied by 14 and by 8". With ``in_turn``, each is said to
    follow the one before: "divided by the result, then multiplied by 2, and then subtracted from
    50".
    """
    if in_turn:
        *before, last = [f"{verb} {what}" for verb, what in done]
        if not before:
            return last
        return f"{', then '.join(before)}{',' if len(before) > 1 else ''} and then {last}"
    same = len({verb for verb, _ in done}) == 1
    items = [
        what if same and index else f"{verb} {what}" for index, (verb, what) in enumerate(done)
    ]
    if len(items) <= 2:
        return " and ".join(items)
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _pieces(expression: Expression, brackets: bool) -> Pieces:
    """Return ``expression`` as pieces, a group with a group inside in brackets if ``brackets``."""
    return expression_pieces(expression, brackets=brackets)


def _text(expression: Expression, brackets: bool) -> str:
    """Return ``expression`` written inline, as ``_pieces`` writes it."""
    return inline(_pieces(expression, brackets))


def _valued(expression: Expression, brackets: bool) -> str:
    """Return ``expression`` and its value: "(36 - 3) x 4 = 132"."""
    return f"{_text(expression, brackets)} = {number_text(value(expression))}"


def _working(expression: Expression, brackets: bool) -> str:
    """Return ``expression``'s working, one operation at a time: "28 + 7 x (12 - 4) = ..."."""
    return " = ".join(_text(each, brackets) for each in (expression, *steps(expression)))


def _error_pieces(data: FindErrorQuestionData, expression: Expression) -> Pieces:
    """Return a line of a worked simplification as pieces, as the question writes its lines."""
    return expression_pieces(
        expression, brackets=data.brackets, sign_before_implied=data.sign_before_implied
    )


def _error_text(data: FindErrorQuestionData, expression: Expression) -> str:
    """Return a line of a worked simplification written inline."""
    return inline(_error_pieces(data, expression))
