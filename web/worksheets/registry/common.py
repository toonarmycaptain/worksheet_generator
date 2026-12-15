"""Option fields, checks and helpers that more than one kind shares."""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from typing import Annotated, Any, ClassVar, Self, get_args

from ninja import Field, Schema
from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

from core.arithmetic_expressions.data import GroupSymbols
from core.arithmetic_expressions.representation import GROUP_SYMBOLS_NAMES
from core.basic_operations.data import Operation, TwoStepShape
from core.basic_operations.generator import (
    LARGEST_GROUP_SIZE,
    LARGEST_WORD_PROBLEM_NUMBER,
    SMALLEST_WORD_PROBLEM_NUMBER,
    WORD_PROBLEM_GROUP_SIZES,
    two_step_shapes,
)
from core.basic_operations.regrouping import REGROUPING_NAMES, Regrouping
from core.basic_operations.representation import (
    OPERATION_NAMES,
)
from core.comparing_fractions.representation import (
    REPRESENTATION_NAMES as COMPARING_FRACTIONS_REPRESENTATION_NAMES,
)
from core.fraction_models.pictures import Representation as FractionsRepresentation
from core.self_check_tiles import SLOTS, conventional_slot_of, random_slot_of
from core.written_numbers import FractionStyle
from render.pdf.page import Header

MAX_PROBLEMS = 20  # caps the work one request asks of the server; renderers add pages as needed


Title = Annotated[str, Field(min_length=1, max_length=80)]


Label = Annotated[str, Field(max_length=40)]


Problems = Annotated[int, Field(ge=1, le=MAX_PROBLEMS)]


class Choice(StrEnum):
    """
    A menu's choices, in the order the page shows them. Each member is written as
    ``NAME = "value", core, "Label"``: the value the page and API send, what it means in core,
    and the page's label. The label may be left out when the subclass names core's table of
    names, ``class QuestionTypeChoice(Choice, names=QUESTION_TYPE_NAMES)``, which then supplies
    it; a member with no core meaning, such as "mixed", writes ``None`` and its label. Each
    subclass annotates ``core`` with its core type, which mypy can't check against the members:
    a test does. A menu with an extra choice is a union of two, joined by ``JoinMenus``.
    """

    core: object
    _label: str | None
    # assigned in __init_subclass__: a value in the class body would make it a member
    _names: ClassVar[Mapping[Any, str]]

    def __init_subclass__(cls, names: Mapping[Any, str] | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls._names = names or {}

    def __new__(cls, value: str, core: object = None, label: str | None = None) -> Self:
        member = str.__new__(cls, value)
        member._value_ = value
        member.core = core
        member._label = label
        return member

    @property
    def label(self) -> str:
        """The page's label: the member's own, or else core's name for its core meaning."""
        return self._label if self._label is not None else self._names[self.core]

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        return _menu_schema(cls)


class Mixed(Choice):
    """
    A dropdown's last choice on sheets that offer it: each question takes one of the options
    ticked under the dropdown. Joined to the dropdown's menu by ``JoinMenus``.
    """

    core: None
    MIXED = "mixed", None, "mixed"


class JoinMenus:
    """
    Makes a union of menus one menu, its choices in order:
    ``Annotated[WrittenFormChoice | Mixed, JoinMenus()]``. Without it, a value in neither
    would be refused once for each menu. ``mixed`` gives the joined ``Mixed`` this page's own
    label, ``JoinMenus("Mix")``.
    """

    def __init__(self, mixed: str | None = None) -> None:
        self.mixed = mixed

    def __get_pydantic_core_schema__(
        self, source: Any, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        menus: tuple[type[Choice], ...] = get_args(source)
        return _menu_schema(
            (choice for menu in menus for choice in menu),
            {Mixed.MIXED: self.mixed} if self.mixed else {},
        )


def _menu_schema(
    choices: Iterable[Choice], relabelled: Mapping[Choice, str] | None = None
) -> CoreSchema:
    """
    Return the Pydantic schema of a field offering ``choices``: checked as a Literal of their
    values is, so a refused value's 422 lists them, then given as the member. Its JSON schema
    carries an ``enum`` of the values and their ``labels``, which the page reads (views.py);
    ``relabelled`` replaces the labels of the choices it names.
    """
    by_value = {choice.value: choice for choice in choices}
    labels = {
        value: (relabelled or {}).get(choice, choice.label) for value, choice in by_value.items()
    }
    return core_schema.no_info_after_validator_function(
        by_value.__getitem__,
        core_schema.literal_schema(list(by_value)),
        metadata={"pydantic_js_updates": {"labels": labels}},
    )


class OperationChoice(Choice, names=OPERATION_NAMES):
    """The Operations checkboxes, labelled by each operation's sheet title."""

    core: Operation
    ADD = "add", Operation.ADD
    SUBTRACT = "subtract", Operation.SUBTRACT
    MULTIPLY = "multiply", Operation.MULTIPLY
    DIVIDE = "divide", Operation.DIVIDE


# A checkbox for each operation; each kind sets which are ticked
Operations = Annotated[list[OperationChoice], Field(min_length=1, title="Operations")]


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


class RegroupingChoice(Choice, names=REGROUPING_NAMES):
    """The Regrouping radio buttons."""

    core: Regrouping
    NEVER = "never", Regrouping.NEVER
    MIXED = "mixed", Regrouping.MIXED
    ALWAYS = "always", Regrouping.ALWAYS


class StepsChoice(Choice):
    """The Steps radio buttons, meaning whether a problem takes two steps."""

    core: bool
    ONE = "one", False, "One step"
    TWO = "two", True, "Two steps"


class GroupSymbolsChoice(Choice, names=GROUP_SYMBOLS_NAMES):
    """The Groups inside groups radio buttons: each way of writing them, as it looks."""

    core: GroupSymbols
    BRACKETS = "brackets", GroupSymbols.BRACKETS
    PARENTHESES = "parentheses", GroupSymbols.PARENTHESES
    MIXED = "mixed", GroupSymbols.MIXED


class ComparingFractionsRepresentationChoice(
    Choice, names=COMPARING_FRACTIONS_REPRESENTATION_NAMES
):
    """The fraction sheets' Representations checkboxes."""

    core: FractionsRepresentation
    STRIP = "strip", FractionsRepresentation.STRIP
    GRID = "grid", FractionsRepresentation.GRID
    CIRCLE = "circle", FractionsRepresentation.CIRCLE
    OTHER_SHAPE = "other_shape", FractionsRepresentation.OTHER_SHAPE
    GROUP = "group", FractionsRepresentation.GROUP
    LINE = "line", FractionsRepresentation.LINE
    WALL = "wall", FractionsRepresentation.WALL
    NONE = "none", FractionsRepresentation.NONE


class FractionStyleChoice(Choice):
    """
    The Fraction style checkboxes. Each label is the fraction drawn as it looks; the page shows
    them as markup (see views._field).
    """

    core: FractionStyle
    STACKED = (
        "stacked",
        FractionStyle.STACKED,
        '<span class="stacked-fraction" aria-label="3 over 4"><span>3</span><span>4</span></span>',
    )
    SLASH = "slash", FractionStyle.SLASH, "3/4"
    SLANTED = (
        "slanted",
        FractionStyle.SLANTED,
        '<span class="slanted-fraction" aria-label="3 slash 4">'
        "<sup>3</sup>&frasl;<sub>4</sub></span>",
    )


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


class TilePatternChoice(Choice):
    """
    The tile Pattern radio buttons, meaning the function that gives each tile's slot: simple, a
    conventional picture; complex, tiles in arbitrary slots.
    """

    core: Callable[[int], Sequence[int]]
    SIMPLE = "simple", conventional_slot_of, "simple"
    COMPLEX = "complex", random_slot_of, "complex"


# The page shows it under the tiles box.
TilePattern = Annotated[
    TilePatternChoice,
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


def ticked_operations(ticked: Sequence[OperationChoice]) -> list[Operation]:
    """Return the ticked operations, each once, in the menu's order."""
    return [choice.core for choice in OperationChoice if choice in ticked]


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


def tile_slots(pattern: TilePatternChoice, tiles: int) -> Sequence[int]:
    """Return the slot of each of ``tiles`` tiles' answers, for the tile ``pattern``."""
    return pattern.core(tiles)
