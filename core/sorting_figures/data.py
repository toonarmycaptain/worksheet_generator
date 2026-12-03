"""
Data for sorting figures questions: the name of a figure, a list grouping figures, how many have
an attribute, statements about every figure in a group, which figure fits two sets or is not of
a kind, the groups real objects are sorted into, a figure's faces, edges and vertices, which
figures are two- or three-dimensional, 2-by-2 sorting tables, tables of check marks, the rule
that sorts two groups, and sorting figures into boxes or a Venn diagram. Cut figure and groups
questions come from ``core.cut_figures`` and ``core.figure_groups``.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.cut_figures.data import CutQuestionData, PieceNames, Sections
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.flat import ShownFigure
from core.figures.real_objects import OBJECT_SOLIDS, ShownObject
from core.figures.solid_views import ShownSolid
from core.figures.solids import SolidKind, SolidName
from core.figures.traits import Name, Part, Shown, Trait
from core.question import FreeResponse, MultipleChoice, Question, QuestionData

# A question's ``wording`` is drawn below this, a multiple of every count of wordings a
# question has, 2 or 3, so each wording comes up as often as the others
WORDINGS = 6

# A group a list counts figures in: a flat figure's name by its sides, or a circle; a solid's kind
type Group = FigureName | SolidKind


# The names a name question asks for, by what's shown: a pyramid of 7 or 8 sides is only ever
# called a pyramid, in lists and counts
FLAT_NAMES = (
    FigureName.TRIANGLE,
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.QUADRILATERAL,
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.HEPTAGON,
    FigureName.OCTAGON,
    FigureName.CIRCLE,
    FigureName.OVAL,
)
SOLID_NAMES = (
    SolidName.CUBE,
    SolidName.TRIANGULAR_PRISM,
    SolidName.RECTANGULAR_PRISM,
    SolidName.PENTAGONAL_PRISM,
    SolidName.HEXAGONAL_PRISM,
    SolidName.HEPTAGONAL_PRISM,
    SolidName.OCTAGONAL_PRISM,
    SolidName.TRIANGULAR_PYRAMID,
    SolidName.SQUARE_PYRAMID,
    SolidName.RECTANGULAR_PYRAMID,
    SolidName.PENTAGONAL_PYRAMID,
    SolidName.HEXAGONAL_PYRAMID,
    SolidName.CYLINDER,
    SolidName.CONE,
    SolidName.SPHERE,
)
OBJECT_SOLID_NAMES = tuple(name for name in SOLID_NAMES if name in set(OBJECT_SOLIDS.values()))


# The traits a flat or a solid question asks about, beside counts of parts
FLAT_TRAITS = (
    Trait.POLYGON,
    Trait.QUADRILATERAL,
    Trait.PARALLELOGRAM,
    Trait.EQUAL_SIDES,
    Trait.MORE_SIDES,
    Trait.NO_VERTICES,
)
SOLID_TRAITS = (
    Trait.PRISM,
    Trait.PYRAMID,
    Trait.CYLINDER,
    Trait.CONE,
    Trait.RECTANGULAR_PRISM,
    Trait.NO_VERTICES,
    Trait.TRIANGULAR_FACE,
    Trait.RECTANGULAR_FACE,
    Trait.TRIANGULAR_BASE,
    Trait.CIRCULAR_BASE,
    Trait.TWO_BASES,
    Trait.ONE_BASE,
    Trait.MORE_FACES,
    Trait.CURVED_SURFACE,
)
# Said of the other kind of figure, always false: a wrong statement's words, as items use them;
# keyed by whether they're said of solids
CROSS_TRAITS = {True: (Trait.POLYGON, Trait.QUADRILATERAL), False: (Trait.PRISM, Trait.CYLINDER)}


class QuestionType(StrEnum):
    """A kind of sorting figures question. Values are stable identifiers for the API and
    storage."""

    NAME = "name"  # the name that best describes a figure or an object's shape
    LISTS = "lists"  # how many figures are in each group
    HOW_MANY = "how_many"  # how many figures have an attribute
    STATEMENTS = "statements"  # which statements about a group of figures are true
    WHICH_FITS = "which_fits"  # which figure fits two sets, or is not a prism or a pyramid
    OBJECTS = "objects"  # the groups real objects are sorted into by their shapes
    COUNT_PARTS = "count_parts"  # a figure's faces, edges, vertices, bases, sides
    FLAT_OR_SOLID = "flat_or_solid"  # which figures are two- or three-dimensional
    TABLE = "table"  # which figure goes in each box of a 2-by-2 sorting table
    CHECKS = "checks"  # a table of check marks for the attributes each figure has
    SORTING_RULE = "sorting_rule"  # the attribute that sorts figures into two groups
    SORT = "sort"  # sorting figures into two boxes or a Venn diagram, or by a rule of one's own
    CUT = "cut"  # a cut figure's sections with a number of sides, or a puzzle's pieces' names
    GROUPS = "groups"  # which groups, each with an attribute, a figure could be put into


class Drawn(StrEnum):
    """What a question may show. Values are stable identifiers for the API and storage."""

    FLAT = "flat"  # two-dimensional figures
    SOLIDS = "solids"  # three-dimensional figures
    OBJECTS = "objects"  # real objects shaped like solids, standing in for them


@dataclass(frozen=True)
class NameQuestionData(QuestionData[Name]):
    """Shows ``shown``, a figure or an object, and asks for the name that best describes it, or
    the object's shape: ``answer``, the most particular."""

    shown: Shown
    answer: Name
    wording: int = 0


@dataclass(frozen=True)
class GroupCount:
    """A list's entry: ``count`` figures in ``group``, or, in a wrong list, called a special
    name, such as rectangles or cubes."""

    group: Group | SolidName
    count: int


@dataclass(frozen=True)
class GroupList:
    """A way of grouping figures: each group with how many are in it, in the order a list
    gives them."""

    counts: tuple[GroupCount, ...]


@dataclass(frozen=True)
class ListsQuestionData(QuestionData[GroupList]):
    """
    Shows ``figures``, all flat or all solids or objects, and asks how many are in each group:
    ``answer``, every group with a figure in it. Written, the student fills in a count beside
    each of ``groups``, which hold the answer's and one with none, written 0.
    """

    figures: tuple[Shown, ...]
    groups: tuple[Group, ...]
    answer: GroupList
    wording: int = 0


@dataclass(frozen=True)
class HowManyQuestionData(QuestionData[tuple[int, ...]]):
    """Shows ``figures`` and asks how many have ``trait``: ``answer`` holds their positions, in
    order. No figure shown is one ``trait`` could be argued about."""

    figures: tuple[Shown, ...]
    trait: Trait
    answer: tuple[int, ...]
    wording: int = 0


class StatementsForm(StrEnum):
    """How a statements question is asked. Values are stable identifiers for the API and
    storage."""

    ALL = "all"  # statements about every figure in a group
    TWO = "two"  # five such statements, two of them true: choose the two
    GROUPS = "groups"  # statements about every figure in Group X or in Group Y


@dataclass(frozen=True)
class GroupStatement:
    """A statement that every figure in a group has ``trait``: the one group shown, or with two,
    Group X (0) or Group Y (1)."""

    trait: Trait
    group: int | None = None


@dataclass(frozen=True)
class StatementsQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``groups`` of figures, one or, in the groups form, two, and ``statements`` about them,
    and asks which are true: ``answer``, their positions in order. Each false statement's trait
    is had by some of its group's figures, or is a solid's said of flat figures or a flat
    figure's of solids.
    """

    groups: tuple[tuple[Shown, ...], ...]
    form: StatementsForm
    statements: tuple[GroupStatement, ...]
    answer: tuple[int, ...]
    wording: int = 0


class FitsForm(StrEnum):
    """How a which fits question is asked. Values are stable identifiers for the API and
    storage."""

    BOTH = "both"  # which solid, by name, fits both sets' rules
    NOT = "not"  # which solid shown is not a prism, or not a pyramid


@dataclass(frozen=True)
class BothSetsQuestionData(QuestionData[SolidName]):
    """Gives two sets' ``rules`` and asks which of ``names`` can be put into both: ``answer``,
    the only one always fitting both. Of the rest, one fits only the first set, one only the
    second, and one neither, whichever solid of that name is meant."""

    person: str
    rules: tuple[Trait, Trait]
    names: tuple[SolidName, ...]
    answer: SolidName
    wording: int = 0


@dataclass(frozen=True)
class NotKindQuestionData(QuestionData[int]):
    """Shows ``figures``, solids, and asks which is not of ``kind``, a prism or a pyramid:
    ``answer``, its position. The others are all of ``kind``; among prisms, a cube."""

    figures: tuple[Shown, ...]
    kind: SolidKind
    answer: int
    wording: int = 0


@dataclass(frozen=True)
class Classification:
    """A table sorting objects into groups: each group's word with the positions of the objects
    in it, in order."""

    rows: tuple[tuple[SolidKind | SolidName, tuple[int, ...]], ...]


@dataclass(frozen=True)
class ObjectsQuestionData(QuestionData[Classification]):
    """Shows ``objects`` and asks how they're sorted into groups by their shapes: ``answer``,
    each group's word and its objects. Written, the student writes each object's group."""

    objects: tuple[ShownObject, ...]
    answer: Classification
    wording: int = 0


@dataclass(frozen=True)
class CountPartsQuestionData(QuestionData[int]):
    """Shows ``shown``, a flat figure or a solid, and asks how many of ``part`` it has:
    ``answer``. A solid with a curved surface is asked about its surfaces, never its faces or
    edges, which books count differently."""

    shown: ShownFigure | ShownSolid
    part: Part
    answer: int
    wording: int = 0


class DimensionsForm(StrEnum):
    """How a flat or solid question is asked. Values are stable identifiers for the API and
    storage."""

    WHICH = "which"  # five figures: which are three-dimensional, or two-dimensional
    HOW_MANY = "how_many"  # eight figures: how many are


@dataclass(frozen=True)
class DimensionsQuestionData(QuestionData[tuple[int, ...]]):
    """Shows ``figures``, flat and solid, and asks which are three-dimensional, or with
    ``solid`` False two-dimensional, or how many: ``answer`` holds their positions, in order."""

    figures: tuple[ShownFigure | ShownSolid, ...]
    form: DimensionsForm
    solid: bool
    answer: tuple[int, ...]
    wording: int = 0


# A table's item: a figure known by its name, or one shown, lettered
type Item = Name | Shown


@dataclass(frozen=True)
class Heading:
    """A table's heading, a box's or a Venn diagram's label: figures that have ``trait``, or
    with ``has`` False, those that don't."""

    trait: Trait
    has: bool = True


@dataclass(frozen=True)
class TableQuestionData(QuestionData[tuple[int, ...]]):
    """
    Gives ``items``, all names or all figures shown, and a 2-by-2 table, its rows headed by
    ``rows`` and its columns by ``columns``, and asks which item goes in each box: ``answer``,
    an item's position for each box, row by row. Each item fits its box's two headings and
    neither other; an item left over fits neither heading of the rows, or of the columns.
    """

    items: tuple[Item, ...]
    rows: tuple[Heading, Heading]
    columns: tuple[Heading, Heading]
    answer: tuple[int, ...]
    wording: int = 0


@dataclass(frozen=True)
class ChecksQuestionData(QuestionData[tuple[tuple[bool, ...], ...]]):
    """Gives ``items``, all names or all figures shown, a table's columns, and ``traits``, its
    rows, and asks which boxes get a check mark: ``answer``, for each trait, whether each item
    has it. Every row has a box checked and one not, and no two items are checked alike."""

    items: tuple[Item, ...]
    traits: tuple[Trait, Trait]
    answer: tuple[tuple[bool, ...], ...]
    wording: int = 0


class RuleForm(StrEnum):
    """How a sorting rule question is asked. Values are stable identifiers for the API and
    storage."""

    ONE = "one"  # what Set A's figures have and Set B's don't
    TWO = "two"  # what Group A's figures have and Group B's don't, and the reverse


@dataclass(frozen=True)
class SortingRuleQuestionData(QuestionData[tuple[Trait, ...]]):
    """
    Shows two ``groups`` of figures and asks for the rule that sorts them: ``answer``, a trait
    every figure of the first group has and none of the second, and in the two rules form, a
    second trait the reverse. ``options`` holds the traits to choose among for each rule, the
    right one among them.
    """

    groups: tuple[tuple[Shown, ...], tuple[Shown, ...]]
    form: RuleForm
    options: tuple[tuple[Trait, ...], ...]
    answer: tuple[Trait, ...]
    wording: int = 0


class SortForm(StrEnum):
    """How a sort question is asked. Values are stable identifiers for the API and storage."""

    BOXES = "boxes"  # two boxes: figures with a trait, and those without
    VENN = "venn"  # a Venn diagram of two traits
    OWN = "own"  # two groups by a rule the student chooses


@dataclass(frozen=True)
class SortQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``figures`` and asks the student to sort them by ``traits``: one for two boxes, two
    for a Venn diagram, or with ``form`` own, a rule of the student's own, ``traits`` holding
    the key's example. ``answer`` is each figure's place: 1 if it has the first trait, plus 2
    if it has the second, so in a Venn diagram 0 is outside both circles and 3 in both.
    """

    figures: tuple[Shown, ...]
    form: SortForm
    traits: tuple[Trait, ...]
    answer: tuple[int, ...]
    wording: int = 0


type SortingFiguresQuestionData = (
    NameQuestionData
    | ListsQuestionData
    | HowManyQuestionData
    | StatementsQuestionData
    | BothSetsQuestionData
    | NotKindQuestionData
    | ObjectsQuestionData
    | CountPartsQuestionData
    | DimensionsQuestionData
    | TableQuestionData
    | ChecksQuestionData
    | SortingRuleQuestionData
    | SortQuestionData
    | CutQuestionData
    | GroupsQuestionData
)
# A choice is a name, a list of groups, a count, a statement, a shown figure's position, a table
# of objects' groups, the positions of figures or of a table's items, a table of check marks, a
# trait, a cut figure's sections, names of a puzzle's pieces, or a statement about groups
type Option = (
    Name
    | GroupList
    | int
    | GroupStatement
    | Classification
    | tuple[int, ...]
    | tuple[tuple[bool, ...], ...]
    | Trait
    | Sections
    | PieceNames
    | GroupClaim
)
type SortingFiguresQuestion = Question[
    SortingFiguresQuestionData, FreeResponse | MultipleChoice[Option]
]
