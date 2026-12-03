"""
Data for groups questions: a table of a person's groups, each with an attribute its figures
have, and which groups a figure could be put into.
"""

from dataclasses import dataclass
from itertools import combinations

from core.figures.attributes import FigureName
from core.figures.traits import Name, Shown, Trait
from core.question import QuestionData

GROUPS = 3  # rules in a table, one a group
# Every answer: one, two or all three of the groups
GROUP_ANSWERS = tuple(
    groups for size in range(1, GROUPS + 1) for groups in combinations(range(GROUPS), size)
)
# The rules a table about flat figures takes, and the names its figures may be known by
FLAT_GROUP_RULES = (
    Trait.EQUAL_SIDES,
    Trait.SIDES_3,
    Trait.SIDES_4,
    Trait.SIDES_5,
    Trait.SIDES_6,
    Trait.VERTICES_3,
    Trait.VERTICES_4,
    Trait.VERTICES_5,
    Trait.VERTICES_6,
    Trait.MORE_SIDES,
    Trait.MORE_THAN_4_SIDES,
    Trait.POLYGON,
    Trait.QUADRILATERAL,
)
FLAT_GROUP_NAMES = (
    FigureName.TRIANGLE,
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.OCTAGON,
    FigureName.CIRCLE,
)


@dataclass(frozen=True)
class GroupsQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``rules``, one a group, in a table of ``person``'s figures, and asks which groups
    ``subject`` could be put into, ``answer``, their positions in order: a figure known by its
    name, or one of ``figures``, by its position. Written, a shown subject is the only figure.
    As multiple choice, the statements to choose from are about ``figures``, lettered, or
    without figures, about figures known by their names; the true one is about ``subject``.
    """

    person: str
    rules: tuple[Trait, ...]
    subject: Name | int
    answer: tuple[int, ...]
    figures: tuple[Shown, ...] = ()
    wording: int = 0


@dataclass(frozen=True)
class GroupClaim:
    """A statement that a figure, ``subject``, could be put into ``groups``, their positions in
    order, and no others: a name, or a shown figure's position."""

    subject: Name | int
    groups: tuple[int, ...]
