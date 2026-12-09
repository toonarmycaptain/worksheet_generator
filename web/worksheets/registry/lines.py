"""Option fields and checks the three line kinds share."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Annotated

from ninja import Field

from core.line_equations.representation import (
    NUMBER_STYLE_NAMES,
)
from core.written_numbers import NumberStyle
from core.wrong_answers import WRONG_ANSWER_COUNT

from .common import Choice, smallest_raise, too_many_problems


class LineNumberStyleChoice(Choice, names=NUMBER_STYLE_NAMES):
    """The Numbers that aren't whole checkboxes: how lines' slopes and intercepts are written."""

    core: NumberStyle
    FRACTION = "fraction", NumberStyle.FRACTION
    DECIMAL = "decimal", NumberStyle.DECIMAL


SMALLEST_LARGEST_COORDINATE = 5  # exams' smallest grids run to 4, for graphing a line


SHEET_LARGEST_COORDINATE = 12  # the line sheets' default, so grids run from -12 to 12


LARGEST_LARGEST_COORDINATE = 60  # the generator lists each slope's y-intercepts, so stays quick


LARGEST_LARGEST_DENOMINATOR = 20


# The options both line sheets share
LargestCoordinate = Annotated[
    int,
    Field(
        ge=SMALLEST_LARGEST_COORDINATE,
        le=LARGEST_LARGEST_COORDINATE,
        title="Largest number in a point",
        description="Every point shown, and where each line crosses the axes, uses numbers from "
        "minus to plus this.",
    ),
]


LargestDenominator = Annotated[
    int,
    Field(
        ge=1,
        le=LARGEST_LARGEST_DENOMINATOR,
        title="Largest denominator",
        description="Of the slopes and intercepts: 1 makes them all whole numbers.",
    ),
]


WholeIntercepts = Annotated[bool, Field(title="Whole-number intercepts only")]


# The page shows this only while Two points is ticked (see builder.html).
BlankGrids = Annotated[
    bool,
    Field(
        title="Blank grid beside two points",
        description="About half the questions given two points have an empty coordinate grid "
        "beside them to work on.",
    ),
]


LineNumberStyles = Annotated[
    list[LineNumberStyleChoice],
    Field(min_length=1, title="Numbers that aren't whole"),
]


def ticked_number_styles(ticked: Sequence[LineNumberStyleChoice]) -> list[NumberStyle]:
    """Return the ticked number styles, each once, in the menu's order."""
    return [choice.core for choice in LineNumberStyleChoice if choice in ticked]


LineMultipleChoice = Annotated[
    bool,
    Field(
        title="Multiple choice",
        description=f"Lists {WRONG_ANSWER_COUNT + 1} choices under each line instead of an "
        "answer line: the wrong ones are common mistakes, such as the reciprocal of the slope.",
    ),
]


def boxes_to_untick[T](
    ticked: Sequence[T],
    askable: Callable[[Sequence[T]], bool],
    count: Callable[[Sequence[T]], int],
    problems: int,
) -> list[T]:
    """
    Return the ``ticked`` choices that on their own allow fewer than ``problems``, when unticking
    them all leaves choices that ``askable`` says can make a question and that ``count`` says
    allow ``problems``. Otherwise return none, since unticking them wouldn't help.
    """
    holding_back = [choice for choice in ticked if askable([choice]) and count([choice]) < problems]
    rest = [choice for choice in ticked if choice not in holding_back]
    if holding_back and askable(rest) and count(rest) >= problems:
        return holding_back
    return []


def enough_lines(
    problems: int,
    largest_coordinate: int,
    largest_denominator: int,
    repeats: str,
    count: Callable[[int, int], int],
    unticks: Callable[[], Sequence[str]],
) -> None:
    """
    Raise ``too_many_problems`` if a line sheet asks for more ``problems`` than ``count`` allows
    without ``repeats`` at its ``largest_coordinate`` (largest number in a point) and
    ``largest_denominator``. It suggests the boxes to untick that ``unticks`` names, and the
    smallest raise of each number that would allow the problems.
    """
    possible = count(largest_coordinate, largest_denominator)
    if problems <= possible:
        return
    raises = {
        "largest number in a point": smallest_raise(
            lambda value: count(value, largest_denominator),
            problems,
            largest_coordinate,
            LARGEST_LARGEST_COORDINATE,
        ),
        "largest denominator": smallest_raise(
            lambda value: count(largest_coordinate, value),
            problems,
            largest_denominator,
            LARGEST_LARGEST_DENOMINATOR,
        ),
    }
    raise too_many_problems(possible, repeats, "choice of lines and numbers", raises, unticks())
