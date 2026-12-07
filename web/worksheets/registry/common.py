"""Option fields, checks and helpers that more than one kind shares."""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Annotated, Literal

from ninja import Field, Schema
from pydantic import JsonValue

from core.basic_operations.data import Operation, TwoStepShape
from core.basic_operations.generator import (
    LARGEST_GROUP_SIZE,
    LARGEST_WORD_PROBLEM_NUMBER,
    SMALLEST_WORD_PROBLEM_NUMBER,
    WORD_PROBLEM_GROUP_SIZES,
    two_step_shapes,
)
from core.basic_operations.representation import (
    OPERATION_NAMES,
)
from core.self_check_tiles import SLOTS, conventional_slot_of, random_slot_of
from core.written_numbers import FractionStyle
from render.pdf.page import Header

MAX_PROBLEMS = 20  # caps the work one request asks of the server; renderers add pages as needed


Title = Annotated[str, Field(min_length=1, max_length=80)]


Label = Annotated[str, Field(max_length=40)]


Problems = Annotated[int, Field(ge=1, le=MAX_PROBLEMS)]


OperationChoice = Literal["add", "subtract", "multiply", "divide"]  # an Operation value


# Operations checkbox labels: each operation's sheet title
OPERATION_LABELS: dict[str, JsonValue] = {
    operation.value: name for operation, name in OPERATION_NAMES.items()
}


# A checkbox for each operation; each kind sets which are ticked
Operations = Annotated[
    list[OperationChoice],
    Field(min_length=1, title="Operations", json_schema_extra={"labels": OPERATION_LABELS}),
]


# A word-problem sheet's largest number, at least the smallest sum; each kind sets its default
WordProblemLargestNumber = Annotated[
    int,
    Field(
        ge=2 * SMALLEST_WORD_PROBLEM_NUMBER, le=LARGEST_WORD_PROBLEM_NUMBER, title="Largest number"
    ),
]


# A word-problem sheet's largest size of equal group, for multiplication and division, which the
# page shows only while one of them is ticked
LargestGroupSize = Annotated[
    int,
    Field(
        ge=WORD_PROBLEM_GROUP_SIZES[0],
        le=LARGEST_GROUP_SIZE,
        title="Largest group size",
        json_schema_extra={"operations": ["multiply", "divide"]},
    ),
]


StepsChoice = Literal["one", "two"]


STEPS_LABELS: dict[str, JsonValue] = {"one": "One step", "two": "Two steps"}


# a comparing fractions Representation value
ComparingFractionsRepresentationChoice = Literal[
    "strip", "grid", "circle", "other_shape", "group", "line", "wall", "none"
]


# a FractionStyle value
FractionStyleChoice = Literal["stacked", "slash", "slanted"]


# Fraction style checkbox labels: each style's fraction, drawn as it looks; the page shows them as
# markup (see views._field)
FRACTION_STYLE_LABELS: dict[str, JsonValue] = {
    FractionStyle.STACKED.value: '<span class="stacked-fraction" aria-label="3 over 4">'
    "<span>3</span><span>4</span></span>",
    FractionStyle.SLASH.value: "3/4",
    FractionStyle.SLANTED.value: '<span class="slanted-fraction" aria-label="3 slash 4">'
    "<sup>3</sup>&frasl;<sub>4</sub></span>",
}


AnswerKey = Annotated[bool, Field(title="Add an answer key page")]


NameDateLine = Annotated[bool, Field(title="Add Name/Date blanks")]


SelfCheckTiles = Annotated[
    bool,
    Field(
        title="Self-check tile answers",
        description="Swaps the answer lines or choices for an answer bank and a picture to match "
        f"against the flipped case. That sets the questions to {SLOTS}, one for each tile: ask "
        "for fewer, such as 2 or 4, and the other tiles go unused.",
    ),
]


# simple: a conventional picture; complex: tiles in arbitrary slots. The page shows it under the
# tiles box.
TilePattern = Annotated[
    Literal["simple", "complex"],
    Field(title="Pattern", json_schema_extra={"input": "radio", "under": "self_check_tiles"}),
]


def at_most_one_question_per_tile(problems: int) -> None:
    """Raise ``ValueError`` if ``problems`` exceeds the tile count, since question n uses tile n."""
    if problems > SLOTS:
        raise ValueError(f"problems: self-check tiles has {SLOTS} tiles, so at most {SLOTS}")


def smallest_raise(count: Callable[[int], int], needed: int, current: int, top: int) -> int | None:
    """
    Return the smallest limit above ``current``, up to ``top``, that allows ``needed`` questions.

    ``count`` gives the number of possible questions at a value of one limit. Every such count
    is non-decreasing in its limit, so a binary search finds the value in a few evaluations.
    Returns ``None`` if even ``top`` falls short.
    """
    if current >= top or count(top) < needed:
        return None
    low, high = current + 1, top
    while low < high:
        middle = (low + high) // 2
        if count(middle) >= needed:
            high = middle
        else:
            low = middle + 1
    return low


def ticked_operations(ticked: Sequence[str]) -> list[Operation]:
    """Return the ticked operations, each once, in the order of ``Operation``."""
    return [operation for operation in Operation if operation.value in ticked]


def two_steps_can_be_made(
    operations: Sequence[Operation], shapes: Collection[TwoStepShape] | None
) -> None:
    """
    Raise ``ValueError`` if no shape of two-step problem among ``shapes``, or among all if
    ``None``, has both its operations in ``operations``. Every shape a strip diagram shows adds or
    subtracts. Every operation has a shape of its own, such as multiplying twice, so among all
    shapes there is always one.
    """
    if not two_step_shapes(operations, shapes):
        raise ValueError("operations: two steps need addition or subtraction")


def too_many_problems(
    possible: int,
    repeats: str,
    limits: str,
    raises: Mapping[str, int | str | None],
    unticks: Sequence[str] = (),
) -> ValueError:
    """
    Return the error for requesting more problems than the limits allow, with suggested fixes.

    ``possible`` is how many problems ``limits`` allow without ``repeats``. ``raises`` maps each
    limit, named as in the message, to the smallest value that would allow the requested
    problems, as a number or as written, such as the range "0-15", or to ``None`` when raising
    that limit alone cannot. ``unticks`` names, by their
    labels, the ticked choices whose unticking together would allow them. When no problem is
    possible, lowering the number of problems can't help, so it isn't suggested.
    """
    fixes = [f"lower problems to {possible}"] if possible else []
    fixes += [f"untick {listed(unticks)}"] if unticks else []
    fixes += [
        f"raise the {limit} to {value:,}"
        if isinstance(value, int)
        else f"raise the {limit} to {value}"
        for limit, value in raises.items()
        if value is not None
    ]
    if possible:
        message = f"problems: at most {possible} without {repeats} for that {limits}."
    else:
        message = f"problems: none possible for that {limits}."
    if fixes:
        advice = ", or ".join(fixes)
        message += f" {advice[0].upper()}{advice[1:]}."
    return ValueError(message)


def listed(names: Sequence[str]) -> str:
    """Return ``names`` as a list in a sentence: "A", "A and B", "A, B and C"."""
    return " and ".join(filter(None, (", ".join(names[:-1]), names[-1])))


class HeaderOptions(Schema):
    """Options for the page header and footer of every core kind. Each kind sets its title."""

    title: Title
    label: Label = "Sheet A"
    name_line: NameDateLine = False

    def header(self) -> Header:
        """The page header these options describe, as the renderers take it."""
        return Header(title=self.title, label=self.label, name_line=self.name_line)


def tile_slots(pattern: TilePattern, tiles: int) -> Sequence[int]:
    """Return the slot of each of ``tiles`` tiles' answers, for the tile ``pattern``."""
    make_slots = conventional_slot_of if pattern == "simple" else random_slot_of
    return make_slots(tiles)
