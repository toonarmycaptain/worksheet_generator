"""
Working out an arithmetic expression with a common mistake, for wrong answers: the values a
mistake comes to, and the next steps it writes. Each mistake is one that exams' most chosen wrong
answers show.

A scope is the whole expression or a group: what's worked together once the groups inside it are
done. Its parts are its numbers, variables and groups, in the order written, with the signs
between them.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from enum import StrEnum
from fractions import Fraction
from typing import assert_never

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    Grouping,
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
    scope_parts,
    step,
    steps,
    value,
)
from core.arithmetic_expressions.random_expressions import numbers_in, with_numbers
from core.arithmetic_expressions.representation import (
    expression_pieces,
    is_grouped,
    is_ungrouped,
)
from core.basic_operations.data import Operation

_ADDING = (Operation.ADD, Operation.SUBTRACT)

# A scope's parts: its numbers, variables and groups in the order written, each with its path,
# and the signs between them, each with whether it is left out, as in 3(25 + 19)
type _Parts = tuple[list[tuple[Path, Expression]], list[tuple[Operation, bool]]]

# What the calculation of an expression at a path comes to, read with a mistake; None if that
# divides by 0
type _Reading = Callable[[Expression, Path], NumberValue | None]


class Mistake(StrEnum):
    """
    A mistake in working out an expression, as exams' wrong answers show it. Values are stable
    identifiers for the API and storage.
    """

    # Left to right, ignoring the groups in the whole expression or a group:
    # 3(25 + 19) + 4(3) as 3 x 25 + 19 + 4 x 3 from left to right, 294
    GROUPS_IGNORED_LEFT_TO_RIGHT = "groups_ignored_left_to_right"
    # A group ignored, or all of them, x and ÷ still before + and -:
    # 8 x (3.8 + 13.2) - 6 as 8 x 3.8 + 13.2 - 6, 37.6
    GROUPS_IGNORED = "groups_ignored"
    # Groups kept, but left to right otherwise: 28 + 7 x (12 - 4) as 35 x (12 - 4), 280, and
    # 10[3 + (7 + 5) ÷ 3] as 10[15 ÷ 3], 50
    LEFT_TO_RIGHT = "left_to_right"
    # A number beside a group multiplies only the group's first number:
    # 4[4.5 - 2(1.2)] as 18 - 2(1.2), 15.6
    FIRST_NUMBER_MULTIPLIED = "first_number_multiplied"
    # The last operation left out: [36 + (3 x 2)] ÷ 6 as 42
    LAST_OPERATION_LEFT_OUT = "last_operation_left_out"
    # A number multiplying left out: 5.75(6 + 5) + 8.50(2 x 4) as 5.75(6 + 5) + 8.50(4), 97.25
    FACTOR_LEFT_OUT = "factor_left_out"
    # A sum or difference with a decimal worked on whole parts only: 5 + 1.2 as 6
    DECIMAL_PARTS_LEFT_OUT = "decimal_parts_left_out"
    # A whole number added to a fraction's numerator: 1/4 + 10 as 11/4
    WHOLE_NUMBER_IN_NUMERATOR = "whole_number_in_numerator"


@dataclass(frozen=True)
class BrokenPart:
    """
    A part of an expression, at ``path``, that has to be worked as a whole and that a mistake
    broke up: a group, 12 - 4 in 28 + 7 x (12 - 4) written 28 + 84 - 4, or a multiplication or
    division without symbols, 4 x 6 in 3 + 4 x 6 written 7 x 6. The part beside it, the other side
    of its calculation, was combined with some of it only: with ``too_early``, with its first
    number before it was worked, as 3 is with 4 in 7 x 6.
    """

    path: Path
    too_early: bool


def mistaken_values(expression: Expression, mistake: Mistake) -> tuple[NumberValue, ...]:
    """
    Return the values ``expression``, which has no variable, comes to with ``mistake``, apart
    from its value: each once, in a fixed order. A number multiplied by a group's first number, and
    a slip in a decimal or fraction, may be made at any step of the working; the other mistakes
    are made reading the given expression. Working that divides by 0 gives no value.
    """
    candidates: list[NumberValue | None]
    match mistake:
        case Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT:
            candidates = [
                _groups_ignored_left_to_right_value(expression, scope)
                for scope in _scopes(expression)
                if scope_parts(expression, scope)[1]
            ]
        case Mistake.GROUPS_IGNORED:
            everything = _rebuilt(expression, (), _parts(expression, (), lambda _: True))
            candidates = [
                _value_or_none(ignored)
                for ignored in (everything, *_each_broken_by_ignoring(expression))
            ]
        case Mistake.LEFT_TO_RIGHT:
            candidates = [_left_to_right_value(expression)]
        case (
            Mistake.FIRST_NUMBER_MULTIPLIED
            | Mistake.DECIMAL_PARTS_LEFT_OUT
            | Mistake.WHOLE_NUMBER_IN_NUMERATOR
        ):
            candidates = _step_mistake_values(expression, mistake)
        case Mistake.LAST_OPERATION_LEFT_OUT:
            candidates = _last_operation_left_out(expression)
        case Mistake.FACTOR_LEFT_OUT:
            candidates = [_value_or_none(left_out) for left_out in _factors_left_out(expression)]
        case _:
            assert_never(mistake)
    return _distinct(candidates, value(expression))


def mistaken_steps(expression: Expression, mistake: Mistake) -> tuple[Expression, ...]:
    """
    Return the next steps ``expression``, which has no variable, could be written with
    ``mistake``: each once, in a fixed order, only those that can be written and whose value
    isn't the expression's. Ignoring a group drops its symbols and works the next operation.
    Leaving out the last operation isn't a step, so it gives none.
    """
    candidates: list[Expression | None]
    match mistake:
        case Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT:
            candidates = [
                _first_two_combined(expression, scope, lambda _: True)
                for scope in _scopes(expression)
                if scope_parts(expression, scope)[1]
            ]
        case Mistake.GROUPS_IGNORED:
            candidates = [
                step(ignored) if allowed_paths(ignored) else ignored
                for ignored in _each_broken_by_ignoring(expression)
            ]
        case Mistake.LEFT_TO_RIGHT:
            candidates = [
                _first_two_combined(expression, scope, lambda _: False)
                for scope in _scopes(expression)
            ]
        case Mistake.FIRST_NUMBER_MULTIPLIED:
            candidates = [line for _, line in _first_numbers_multiplied(expression)]
        case Mistake.DECIMAL_PARTS_LEFT_OUT | Mistake.WHOLE_NUMBER_IN_NUMERATOR:
            candidates = list(_slips(expression, mistake))
        case Mistake.LAST_OPERATION_LEFT_OUT:
            candidates = []
        case Mistake.FACTOR_LEFT_OUT:
            candidates = list(_factors_left_out(expression))
        case _:
            assert_never(mistake)
    right = value(expression)
    found: list[Expression] = []
    for candidate in candidates:
        if (
            candidate is not None
            and candidate not in found
            and _value_or_none(candidate) not in (None, right)
            and _writable(candidate)
        ):
            found.append(candidate)
    return tuple(found)


def without_group(expression: Expression, group: Path) -> Expression:
    """
    Return ``expression`` with the group at ``group`` written without its symbols, read by the
    order of operations. The groups inside it keep theirs: [45 - (6 + 3)] x 27 without its
    brackets is 45 - (6 + 3) x 27.
    """
    parent = next(
        group[:end] for end in range(len(group) - 1, -1, -1) if _is_scope(expression, group[:end])
    )
    return _rebuilt(expression, parent, _parts(expression, parent, group.__eq__))


def broken_parts(
    expression: Expression, wrong: Expression, mistake: Mistake
) -> tuple[BrokenPart, ...]:
    """
    Return every part of ``expression`` that ``mistake`` broke up to write ``wrong``: a next step,
    or a ``Number`` for the value the mistake comes to. A part comes after those inside it, and
    after those written before it: 28 + 7 x (12 - 4) written 35 x 12 - 4 breaks up 12 - 4, then
    7 x (12 - 4).

    Empty if ``mistake`` doesn't write ``wrong`` from ``expression``, or breaks up no part: a
    slip, or something left out.
    """
    match mistake:
        case Mistake.GROUPS_IGNORED:
            found = _broken_by_ignoring(expression, wrong)
        case Mistake.FIRST_NUMBER_MULTIPLIED:
            found = _broken_by_multiplying(expression, wrong)
        case Mistake.LEFT_TO_RIGHT | Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT:
            ignoring = mistake is Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT
            found = _broken_left_to_right(expression, wrong, ignoring)
        case _:
            found = []
    # a calculation after its sides, 0 and 1
    return tuple(sorted(found, key=lambda part: (*part.path, 2)))


def distributed(expression: Expression, group: Path) -> Expression | None:
    """
    Return ``expression`` with the number beside the group at ``group`` multiplying each of the
    group's terms, or dividing it, in place of the group: (2 + 5 x 2)39 + 19 as
    2 x 39 + 5 x 2 x 39 + 19. ``None`` for a group of one term, for one that isn't multiplied or
    divided by a number, and where the terms would need symbols around them to be read as one
    amount: after a -, as in 10 - 3(4 + 5), and after a + as well, as in 14 + 5 x (35 - 31).
    """
    beside, whole = at(expression, group[:-1]), at(expression, group)
    assert isinstance(beside, Calculation) and isinstance(whole, Calculation)
    number_first = group[-1] == 1
    number = beside.left if number_first else beside.right
    if (
        not isinstance(number, Number)
        or whole.operation not in _ADDING
        or beside.operation in _ADDING
        or (beside.operation is Operation.DIVIDE and number_first)
    ):
        return None

    def multiplied(term: Expression) -> Calculation:
        # 5 x 36 ÷ 4, not 5 x (36 ÷ 4)
        if is_ungrouped(term) and not term.implied:
            return replace(term, left=multiplied(term.left))
        return Calculation(Operation.MULTIPLY, number, term)

    def spread(part: Expression) -> Calculation:
        if is_ungrouped(part) and part.operation in _ADDING:
            return replace(part, left=spread(part.left), right=spread(part.right))
        return multiplied(part) if number_first else Calculation(beside.operation, part, number)

    terms = replace(spread(replace(whole, grouping=Grouping.NONE)), grouping=beside.grouping)
    line = replaced(expression, group[:-1], terms)
    return line if _writable(line) else None


def _broken_by_ignoring(expression: Expression, wrong: Expression) -> list[BrokenPart]:
    """
    Return the parts of ``expression`` broken up by dropping the symbols of the first group that
    writes ``wrong``, or for a value that takes it, of every group.
    """
    ignored: list[tuple[Callable[[Path], bool], Expression]] = [
        (group.__eq__, without_group(expression, group)) for group in _scopes(expression)[1:]
    ]
    if isinstance(wrong, Number):
        everything = _rebuilt(expression, (), _parts(expression, (), lambda _: True))
        ignored.append((lambda _: True, everything))
    for through, dropped in ignored:
        stepped = not isinstance(wrong, Number) and allowed_paths(dropped)
        if _writes(step(dropped) if stepped else dropped, wrong):
            broken = _broken_paths(expression, (), _by_order(through))
            return [BrokenPart(path, too_early=False) for path in broken]
    return []


def _broken_by_multiplying(expression: Expression, wrong: Expression) -> list[BrokenPart]:
    """
    Return the parts of ``expression`` broken up by multiplying only a group's first number to
    write ``wrong``, or for a value, by doing so at any step of the working. A part keeps its path
    as the others are worked.
    """
    later = steps(expression)[:-1] if isinstance(wrong, Number) else ()
    for state in (expression, *later):
        for group, line in _first_numbers_multiplied(state):
            if not _writes(line, wrong):
                continue
            around, side = group[:-1], group[-1]
            beside = at(state, around)
            assert isinstance(beside, Calculation)
            # (3 + 4)2 is read as 2(3 + 4), where the 2 is beside the 3
            turned = replace(beside, left=beside.right, right=beside.left)
            read = _by_order((*around, 1).__eq__, first=(*around, 0))
            if side == 1:
                broken = _broken_paths(state, (), read)
            else:
                broken = [
                    (*around, 1 - path[len(around)], *path[len(group) :])
                    if len(path) > len(around) and path[: len(around)] == around
                    else path
                    for path in _broken_paths(replaced(state, around, turned), (), read)
                ]
            return [BrokenPart(path, too_early=False) for path in broken]
    return []


def _broken_left_to_right(
    expression: Expression, wrong: Expression, ignoring: bool
) -> list[BrokenPart]:
    """
    Return the parts of ``expression`` broken up by working it, or one of its groups, from left to
    right to write ``wrong``, the groups inside it ignored if ``ignoring``. A step combines only
    the first two numbers, so the one part it can break up too early is on the first one's right;
    a value breaks up every part so.
    """
    if not isinstance(wrong, Number):
        for scope in _scopes(expression):
            if _first_two_combined(expression, scope, lambda _: ignoring) == wrong:
                first = _parts(expression, scope, lambda _: ignoring)[0][0][0]
                read = _by_order(lambda _: ignoring, first)
                return [
                    BrokenPart(path, too_early=path == (*first[:-1], 1))
                    for path in _broken_paths(expression, scope, read)
                ]
        return []
    if not ignoring:
        if _left_to_right_value(expression) != wrong.value:
            return []
        scope, value_of = (), _left_to_right_value
    else:
        scopes = [
            scope
            for scope in _scopes(expression)
            if _groups_ignored_left_to_right_value(expression, scope) == wrong.value
        ]
        if not scopes:
            return []
        scope, value_of = scopes[0], _all_left_to_right_value
    broken = _broken_paths(expression, scope, lambda whole, path: value_of(at(whole, path)))
    return [BrokenPart(path, too_early=True) for path in broken]


def _broken_paths(expression: Expression, scope: Path, read: _Reading) -> list[Path]:
    """
    Return the paths of the parts inside the scope at ``scope`` that ``read`` breaks up: those
    where the calculation around the part reads differently once the part is worked by itself.

    It's tried on numbers unrelated to each other, as the expression's own can hide a part: in
    5[31 - (4 + 4)] written 155 - 4 + 4, the 4s cancel, so 155 is right for the brackets.
    """
    count = len(numbers_in(expression))
    expression = with_numbers(expression, [(index + 2) ** 5 + 1 for index in range(count)])
    found: list[Path] = []
    for path in calculation_paths(expression):
        if len(path) <= len(scope) or path[: len(scope)] != scope:
            continue
        alone, around = read(expression, path), path[:-1]
        if alone is None or (
            read(replaced(expression, path, Number(alone)), around) != read(expression, around)
        ):
            found.append(path)
    return found


def _by_order(through: Callable[[Path], bool], first: Path | None = None) -> _Reading:
    """
    Return a reading by the order of operations that sees through the groups ``through`` picks.
    With ``first``, the number there and the one after it are combined before anything else.
    """

    def read(expression: Expression, path: Path) -> NumberValue | None:
        operands, signs = _parts(expression, path, through)
        for index, (operand_path, operand) in enumerate(operands):
            if isinstance(operand, Calculation):  # a group kept, with those dropped inside it
                worked = read(expression, operand_path)
                if worked is None:
                    return None
                operands[index] = (operand_path, Number(worked))
        paths = [operand_path for operand_path, _ in operands]
        if first in paths[:-1]:
            index = paths.index(first)
            left, right = operands[index][1], operands[index + 1][1]
            combined = Calculation(signs.pop(index)[0], left, right)
            operands[index : index + 2] = [((), combined)]
        return _value_or_none(at(_rebuilt(expression, path, (operands, signs)), path))

    return read


def _writes(line: Expression, wrong: Expression) -> bool:
    """Return whether ``wrong`` is ``line``, or as a ``Number``, its value."""
    if isinstance(wrong, Number):
        return _value_or_none(line) == wrong.value
    return line == wrong


def _all_left_to_right_value(expression: Expression) -> NumberValue | None:
    """Return the value of ``expression`` worked from left to right, ignoring its groups."""
    return _groups_ignored_left_to_right_value(expression, ())


def _groups_ignored_left_to_right_value(expression: Expression, scope: Path) -> NumberValue | None:
    """
    Return the value of ``expression`` with the scope at ``scope`` worked from left to right,
    ignoring the groups inside it, and the rest worked correctly; ``None`` if it divides by 0.
    """
    operands, signs = _parts(expression, scope, lambda _: True)
    try:
        worked = _left_to_right([value(operand) for _, operand in operands], signs)
        return value(replaced(expression, scope, Number(worked)))
    except ZeroDivisionError:
        return None


def _left_to_right_value(expression: Expression) -> NumberValue | None:
    """
    Return the value of ``expression`` with each group worked before what's around it, but every
    scope from left to right; ``None`` if it divides by 0.
    """
    operands, signs = _parts(expression, (), lambda _: False)
    try:
        values: list[NumberValue] = []
        for _, operand in operands:
            group_value = _left_to_right_value(operand) if is_grouped(operand) else value(operand)
            if group_value is None:
                return None
            values.append(group_value)
        return _left_to_right(values, signs)
    except ZeroDivisionError:
        return None


def _left_to_right(values: list[NumberValue], signs: list[tuple[Operation, bool]]) -> NumberValue:
    """Return ``values`` combined by ``signs`` from left to right, whatever the operations."""
    result = values[0]
    for (operation, _), number in zip(signs, values[1:], strict=True):
        result = calculate(operation, result, number)
    return result


def _first_two_combined(
    expression: Expression, scope: Path, through: Callable[[Path], bool]
) -> Expression | None:
    """
    Return ``expression`` with the first two numbers of the scope at ``scope``, seeing through
    the groups ``through`` picks, combined by the sign between them, whatever its operation;
    ``None`` if there aren't two numbers there or it divides by 0.
    """
    operands, signs = _parts(expression, scope, through)
    if not signs:
        return None
    first, second = operands[0][1], operands[1][1]
    if not isinstance(first, Number) or not isinstance(second, Number):
        return None
    try:
        combined = Number(calculate(signs[0][0], first.value, second.value))
    except ZeroDivisionError:
        return None
    return _rebuilt(expression, scope, ([((), combined), *operands[2:]], signs[1:]))


def _each_broken_by_ignoring(expression: Expression) -> list[Expression]:
    """Return ``expression`` with each of its groups in turn written without its symbols."""
    return [without_group(expression, group) for group in _scopes(expression)[1:]]


def _first_numbers_multiplied(expression: Expression) -> Iterable[tuple[Path, Expression]]:
    """
    Yield each group of additions or subtractions beside a number that multiplies it, with
    ``expression`` where the number multiplies the group's first number only, the group's symbols
    dropped: 28 + 7 x (12 - 4) as 28 + 84 - 4, and [45 - (6 + 3)] x 27 as 1,215 - (6 + 3).
    """
    for scope in _scopes(expression):
        operands, signs = _parts(expression, scope, lambda _: False)
        for index, (operation, _) in enumerate(signs):
            (left_path, left), (right_path, right) = operands[index], operands[index + 1]
            # the two sides of one multiplication, not 60 ÷ 6 and a group after it
            if operation is not Operation.MULTIPLY or left_path[:-1] != right_path[:-1]:
                continue
            if isinstance(left, Number) and _is_sum_group(right):
                number, group_path = left, right_path
            elif _is_sum_group(left) and isinstance(right, Number):
                number, group_path = right, left_path
            else:
                continue
            group_operands, group_signs = _parts(expression, group_path, lambda _: False)
            first = group_operands[0][1]
            if not isinstance(first, Number):
                continue
            product = ((), Number(calculate(Operation.MULTIPLY, number.value, first.value)))
            line = _rebuilt(
                expression,
                scope,
                (
                    [*operands[:index], product, *group_operands[1:], *operands[index + 2 :]],
                    [*signs[:index], *group_signs, *signs[index + 1 :]],
                ),
            )
            yield group_path, line


def _slips(expression: Expression, mistake: Mistake) -> Iterable[Expression]:
    """
    Yield ``expression`` with each operation allowed next worked with ``mistake``, a slip in its
    numbers: the decimal parts left out (5 + 1.2 as 6) or the whole number added to the numerator
    (1/4 + 10 as 11/4), where the slip applies.
    """
    for path in allowed_paths(expression):
        calculation = at(expression, path)
        assert isinstance(calculation, Calculation)
        assert isinstance(calculation.left, Number) and isinstance(calculation.right, Number)
        left, right = calculation.left.value, calculation.right.value
        slipped = _slip(calculation.operation, left, right, mistake)
        if slipped is not None:
            yield replaced(expression, path, Number(slipped))


def _slip(
    operation: Operation, left: NumberValue, right: NumberValue, mistake: Mistake
) -> NumberValue | None:
    """Return ``left`` and ``right`` combined by ``operation`` with ``mistake``, or ``None`` if it
    doesn't apply."""
    fractions = [number for number in (left, right) if isinstance(number, Fraction)]
    match mistake:
        case Mistake.DECIMAL_PARTS_LEFT_OUT:
            if operation not in (Operation.ADD, Operation.SUBTRACT) or fractions:
                return None
            if all(number == int(number) for number in (left, right)):
                return None
            return calculate(operation, int(left), int(right))
        case Mistake.WHOLE_NUMBER_IN_NUMERATOR:
            wholes = [number for number in (left, right) if isinstance(number, int)]
            if operation is not Operation.ADD or len(fractions) != 1 or len(wholes) != 1:
                return None
            fraction = fractions[0]
            if fraction.denominator == 1:
                return None
            return Fraction(fraction.numerator + wholes[0], fraction.denominator)
        case _:
            return None


def _step_mistake_values(expression: Expression, mistake: Mistake) -> list[NumberValue | None]:
    """Return the values of ``expression`` with ``mistake`` made at each step of its working, and
    the rest worked correctly."""
    working = steps(expression)
    candidates: list[NumberValue | None] = []
    for state in (expression, *working[:-1]):
        if mistake is Mistake.FIRST_NUMBER_MULTIPLIED:
            mistaken = [line for _, line in _first_numbers_multiplied(state)]
        else:
            mistaken = list(_slips(state, mistake))
        candidates.extend(_value_or_none(wrong) for wrong in mistaken)
    return candidates


def _last_operation_left_out(expression: Expression) -> list[NumberValue | None]:
    """
    Return the values worked out just before the last operation, the top calculation's, as if
    it were left out: each of its sides that is a calculation. [36 + (3 x 2)] ÷ 6 gives 42.
    """
    if not isinstance(expression, Calculation):
        return []
    return [
        _value_or_none(side)
        for side in (expression.left, expression.right)
        if isinstance(side, Calculation)
    ]


def _factors_left_out(expression: Expression) -> Iterable[Expression]:
    """
    Yield ``expression`` with each number that multiplies left out, the other side of its
    multiplication in its place: 8.50(2 x 4) as 8.50(4), and 2(3.50 - 0.80) as (3.50 - 0.80).
    """
    for scope in _scopes(expression):
        for path in scope_parts(expression, scope)[0]:
            calculation = at(expression, path)
            assert isinstance(calculation, Calculation)
            if calculation.operation is not Operation.MULTIPLY:
                continue
            for number, other in (
                (calculation.left, calculation.right),
                (calculation.right, calculation.left),
            ):
                if not isinstance(number, Number):
                    continue
                kept = other
                if isinstance(other, Calculation) and other.grouping is Grouping.NONE:
                    kept = replace(other, grouping=calculation.grouping)
                yield replaced(expression, path, kept)


def _parts(expression: Expression, scope: Path, through: Callable[[Path], bool]) -> _Parts:
    """
    Return the parts of the scope at ``scope``, seeing through the groups ``through`` picks as
    if their symbols weren't there. A left-out sign beside a group seen through is written:
    3(25 + 19) seen through is 3 x 25 + 19.
    """
    operands: list[tuple[Path, Expression]] = []
    signs: list[tuple[Operation, bool]] = []

    def opened(part: Expression, path: Path) -> bool:
        return is_grouped(part) and through(path)

    def visit(part: Expression, path: Path, top: bool) -> None:
        if isinstance(part, Calculation) and (
            top or part.grouping is Grouping.NONE or through(path)
        ):
            left, right = (*path, 0), (*path, 1)
            visit(part.left, left, False)
            implied = part.implied and not (opened(part.left, left) or opened(part.right, right))
            signs.append((part.operation, implied))
            visit(part.right, right, False)
        else:
            operands.append((path, part))

    visit(at(expression, scope), scope, True)
    return operands, signs


def _rebuilt(expression: Expression, scope: Path, parts: _Parts) -> Expression:
    """
    Return ``expression`` with the scope at ``scope`` replaced by ``parts``, read by the order of
    operations; the scope keeps its symbols unless it is now a single number.
    """
    operands = [operand for _, operand in parts[0]]
    signs = parts[1]
    # multiplications without their signs first, then x and ÷, then + and -
    for joins in (
        lambda _, implied: implied,
        lambda operation, _: operation in (Operation.MULTIPLY, Operation.DIVIDE),
        lambda _, __: True,
    ):
        operands, signs = _joined(operands, signs, joins)
    new = operands[0]
    old = at(expression, scope)
    if isinstance(new, Calculation) and isinstance(old, Calculation):
        new = replace(new, grouping=old.grouping)
    return replaced(expression, scope, new)


def _joined(
    operands: list[Expression],
    signs: list[tuple[Operation, bool]],
    joins: Callable[[Operation, bool], bool],
) -> tuple[list[Expression], list[tuple[Operation, bool]]]:
    """Return ``operands`` with each pair whose sign ``joins`` picks made one calculation, from
    left to right, and the signs left between them."""
    joined = [operands[0]]
    left: list[tuple[Operation, bool]] = []
    for (operation, implied), operand in zip(signs, operands[1:], strict=True):
        if joins(operation, implied):
            joined[-1] = Calculation(operation, joined[-1], operand, implied=implied)
        else:
            left.append((operation, implied))
            joined.append(operand)
    return joined, left


def _scopes(expression: Expression) -> list[Path]:
    """Return the paths of the whole expression and its groups, outer groups first, in the order
    written."""
    paths: list[Path] = [()]

    def visit(part: Expression, path: Path) -> None:
        if isinstance(part, Calculation):
            if path and part.grouping is not Grouping.NONE:
                paths.append(path)
            visit(part.left, (*path, 0))
            visit(part.right, (*path, 1))

    visit(expression, ())
    return paths


def _is_scope(expression: Expression, path: Path) -> bool:
    """Return whether ``path`` tops a scope: the whole expression, or a group."""
    return not path or is_grouped(at(expression, path))


def _is_sum_group(expression: Expression) -> bool:
    """Return whether ``expression`` is a group whose last operation is + or -."""
    return is_grouped(expression) and expression.operation in _ADDING


def _value_or_none(expression: Expression) -> NumberValue | None:
    """Return ``expression``'s value, or ``None`` if working it out divides by 0."""
    try:
        return value(expression)
    except ZeroDivisionError:
        return None


def _writable(expression: Expression) -> bool:
    """Return whether ``expression`` can be written in some way."""
    try:
        expression_pieces(expression, sign_before_implied=True)
    except ValueError:
        return False
    return True


def _distinct(
    candidates: Iterable[NumberValue | None], right: NumberValue
) -> tuple[NumberValue, ...]:
    """Return ``candidates`` other than ``None`` and ``right``, each once, in order."""
    found: list[NumberValue] = []
    for candidate in candidates:
        if candidate is not None and candidate != right and candidate not in found:
            found.append(candidate)
    return tuple(found)
