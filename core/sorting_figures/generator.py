"""
Random generation of sorting figures questions: the name of a figure, a list grouping figures,
how many have an attribute, statements about a group, which solid fits two sets or is not a prism
or a pyramid, the groups real objects are sorted into, counting a figure's parts, which figures
are two- or three-dimensional, 2-by-2 sorting tables, tables of check marks, the rule sorting two
groups, sorting figures into boxes or a Venn diagram, the sections of a cut figure, and which
groups a figure could be put into, written, as multiple choice, or with distinct answers for a
self-check tiles sheet.

Figures are picked from the pools in ``core.figures``: a kind of figure first (triangles,
quadrilaterals, each count of sides, curved shapes; each kind of solid), so every kind is as
likely, then a name, then a figure, among only those that fit what the question needs, so
nothing is drawn again for failing to fit. No figure is shown twice in a question, and no figure
is shown whose fit to the question's attribute could be argued. Real objects stand in for solids:
a question shows solids or objects, never both. A checks, sorting rule, sort or groups question
may mix flat figures and solids, when both may be shown, about attributes either can have or
not. Cut
figures are made as ``core.cut_figures`` makes them, about each count of sides in turn.
"""

import random
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import combinations, permutations, product
from typing import Final, Literal

from core.cut_figures.data import CutForm, CutQuestionData, cut_of
from core.cut_figures.generator import (
    CUT_SIDES,
    HOW_MANY_MOST,
    PIECE_PAIRS,
    TRIANGLES_NAMES,
    TRIANGLES_SHARE,
    WHICH_COUNTS,
    cut_question,
    piece_name_choices,
    section_choices,
)
from core.drawn_objects import DrawnObject
from core.figure_groups.data import (
    FLAT_GROUP_NAMES,
    FLAT_GROUP_RULES,
    GROUP_ANSWERS,
    GroupsQuestionData,
)
from core.figure_groups.generator import (
    CLAIM_SIZE,
    claim_sizes,
    groups_choices,
    question_about,
    rule_sets,
    subjects,
)
from core.figures.attributes import FigureName, is_regular
from core.figures.cuts import TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX, sections_with
from core.figures.flat import (
    Curve,
    CurvedShape,
    Figure,
    LatticePolygon,
    RegularPolygon,
    ShownFigure,
)
from core.figures.real_objects import OBJECT_POSES, OBJECT_SOLIDS, ShownObject
from core.figures.shapes import (
    CURVED_SHAPES,
    IRREGULAR_SHARE,
    figures_named,
    random_figure,
    random_polygon,
    random_pose,
    resting_pose,
)
from core.figures.solid_shapes import random_solid, random_solid_pose, solids_named
from core.figures.solid_views import ShownSolid
from core.figures.solids import Solid, SolidKind, SolidName, solid_attributes
from core.figures.traits import (
    Fit,
    Name,
    Part,
    Shown,
    Trait,
    holds,
    name_fit,
    named_fit,
    object_solid,
    shown_name,
    solid_holds,
    solid_of,
)
from core.names import NAMES
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.sorting_figures.data import (
    CROSS_TRAITS,
    FLAT_NAMES,
    FLAT_TRAITS,
    OBJECT_SOLID_NAMES,
    SOLID_NAMES,
    SOLID_TRAITS,
    WORDINGS,
    BothSetsQuestionData,
    ChecksQuestionData,
    Classification,
    CountPartsQuestionData,
    DimensionsForm,
    DimensionsQuestionData,
    Drawn,
    FitsForm,
    Group,
    GroupCount,
    GroupList,
    GroupStatement,
    Heading,
    HowManyQuestionData,
    Item,
    ListsQuestionData,
    NameQuestionData,
    NotKindQuestionData,
    ObjectsQuestionData,
    Option,
    RuleForm,
    SortForm,
    SortingFiguresQuestion,
    SortingFiguresQuestionData,
    SortingRuleQuestionData,
    SortQuestionData,
    StatementsForm,
    StatementsQuestionData,
    TableQuestionData,
)
from core.sorting_figures.data import QuestionType as Type

WRONG_OPTIONS = 3  # beside the right choice, when one choice is right

# --- what each type can show

# The kinds of figure each type can be asked about: a solid's type can show objects in its place
TYPE_DRAWN = {
    Type.NAME: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.LISTS: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.HOW_MANY: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.STATEMENTS: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.WHICH_FITS: (Drawn.SOLIDS,),
    Type.OBJECTS: (Drawn.OBJECTS,),
    Type.COUNT_PARTS: (Drawn.FLAT, Drawn.SOLIDS),
    Type.FLAT_OR_SOLID: (Drawn.FLAT, Drawn.SOLIDS),  # both of them
    Type.TABLE: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.CHECKS: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.SORTING_RULE: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.SORT: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
    Type.CUT: (Drawn.FLAT,),
    Type.GROUPS: (Drawn.FLAT, Drawn.SOLIDS, Drawn.OBJECTS),
}

# --- pools

type _Key = FigureName | Curve | SolidName
type _Item = Figure | Solid | DrawnObject
# Flat figures and solids together, as a checks, sorting rule or sort question may show them
MIXED: Final = "mixed"
type _Kind = Drawn | Literal["mixed"]

# Each kind of figure a pick chooses among, as evenly as each other, its names within, keyed by
# the group a list counts it in, ``None`` for curved shapes no list counts
_FLAT_KINDS: dict[Group | None, tuple[_Key, ...]] = {
    FigureName.TRIANGLE: (FigureName.TRIANGLE,),
    FigureName.QUADRILATERAL: (
        FigureName.SQUARE,
        FigureName.RECTANGLE,
        FigureName.RHOMBUS,
        FigureName.PARALLELOGRAM,
        FigureName.TRAPEZOID,
        FigureName.QUADRILATERAL,
    ),
    FigureName.PENTAGON: (FigureName.PENTAGON,),
    FigureName.HEXAGON: (FigureName.HEXAGON,),
    FigureName.HEPTAGON: (FigureName.HEPTAGON,),
    FigureName.OCTAGON: (FigureName.OCTAGON,),
    FigureName.CIRCLE: (Curve.CIRCLE,),
    None: (Curve.OVAL, Curve.HALF_CIRCLE, Curve.BEAN, Curve.CRESCENT, Curve.ARC_BAND),
}
_SOLID_KINDS: dict[Group | None, tuple[_Key, ...]] = {
    SolidKind.PRISM: (
        SolidName.CUBE,
        SolidName.TRIANGULAR_PRISM,
        SolidName.RECTANGULAR_PRISM,
        SolidName.PENTAGONAL_PRISM,
        SolidName.HEXAGONAL_PRISM,
        SolidName.HEPTAGONAL_PRISM,
        SolidName.OCTAGONAL_PRISM,
    ),
    SolidKind.PYRAMID: (
        SolidName.TRIANGULAR_PYRAMID,
        SolidName.SQUARE_PYRAMID,
        SolidName.RECTANGULAR_PYRAMID,
        SolidName.PENTAGONAL_PYRAMID,
        SolidName.HEXAGONAL_PYRAMID,
        SolidName.HEPTAGONAL_PYRAMID,
        SolidName.OCTAGONAL_PYRAMID,
    ),
    SolidKind.CYLINDER: (SolidName.CYLINDER,),
    SolidKind.CONE: (SolidName.CONE,),
    SolidKind.SPHERE: (SolidName.SPHERE,),
}
_KINDS: dict[_Kind, dict[Group | None, tuple[_Key, ...]]] = {
    Drawn.FLAT: _FLAT_KINDS,
    Drawn.SOLIDS: _SOLID_KINDS,
    Drawn.OBJECTS: _SOLID_KINDS,
    MIXED: {**_FLAT_KINDS, **_SOLID_KINDS},
}

_NAMES: dict[Drawn, tuple[Name, ...]] = {
    Drawn.FLAT: FLAT_NAMES,
    Drawn.SOLIDS: SOLID_NAMES,
    Drawn.OBJECTS: OBJECT_SOLID_NAMES,
}
# Names a figure is often mistaken for, nearest first: a name question's wrong choices are the
# first two and one more, the third or another name of the same kind of figure
NEAR_NAMES: dict[Name, tuple[Name, ...]] = {
    FigureName.TRIANGLE: (
        FigureName.QUADRILATERAL,
        FigureName.PENTAGON,
        SolidName.TRIANGULAR_PYRAMID,
    ),
    FigureName.SQUARE: (FigureName.RECTANGLE, FigureName.RHOMBUS, SolidName.CUBE),
    FigureName.RECTANGLE: (
        FigureName.SQUARE,
        FigureName.PARALLELOGRAM,
        SolidName.RECTANGULAR_PRISM,
    ),
    FigureName.RHOMBUS: (FigureName.SQUARE, FigureName.PARALLELOGRAM, FigureName.TRAPEZOID),
    FigureName.PARALLELOGRAM: (FigureName.TRAPEZOID, FigureName.RHOMBUS, FigureName.RECTANGLE),
    FigureName.TRAPEZOID: (FigureName.PARALLELOGRAM, FigureName.QUADRILATERAL, FigureName.RHOMBUS),
    FigureName.QUADRILATERAL: (FigureName.TRAPEZOID, FigureName.PARALLELOGRAM, FigureName.PENTAGON),
    FigureName.PENTAGON: (FigureName.HEXAGON, FigureName.OCTAGON, FigureName.QUADRILATERAL),
    FigureName.HEXAGON: (FigureName.PENTAGON, FigureName.OCTAGON, FigureName.HEPTAGON),
    FigureName.HEPTAGON: (FigureName.HEXAGON, FigureName.OCTAGON, FigureName.PENTAGON),
    FigureName.OCTAGON: (FigureName.HEXAGON, FigureName.HEPTAGON, FigureName.PENTAGON),
    FigureName.CIRCLE: (FigureName.OVAL, SolidName.SPHERE, SolidName.CYLINDER),
    FigureName.OVAL: (FigureName.CIRCLE, SolidName.SPHERE, FigureName.RECTANGLE),
    SolidName.CUBE: (SolidName.RECTANGULAR_PRISM, SolidName.SQUARE_PYRAMID, FigureName.SQUARE),
    SolidName.TRIANGULAR_PRISM: (
        SolidName.TRIANGULAR_PYRAMID,
        SolidName.RECTANGULAR_PRISM,
        FigureName.TRIANGLE,
    ),
    SolidName.RECTANGULAR_PRISM: (
        SolidName.CUBE,
        SolidName.RECTANGULAR_PYRAMID,
        SolidName.TRIANGULAR_PRISM,
    ),
    SolidName.PENTAGONAL_PRISM: (
        SolidName.PENTAGONAL_PYRAMID,
        SolidName.HEXAGONAL_PRISM,
        FigureName.PENTAGON,
    ),
    SolidName.HEXAGONAL_PRISM: (
        SolidName.HEXAGONAL_PYRAMID,
        SolidName.PENTAGONAL_PRISM,
        SolidName.OCTAGONAL_PRISM,
    ),
    SolidName.HEPTAGONAL_PRISM: (
        SolidName.HEXAGONAL_PRISM,
        SolidName.OCTAGONAL_PRISM,
        FigureName.HEPTAGON,
    ),
    SolidName.OCTAGONAL_PRISM: (
        SolidName.HEPTAGONAL_PRISM,
        SolidName.HEXAGONAL_PRISM,
        FigureName.OCTAGON,
    ),
    SolidName.TRIANGULAR_PYRAMID: (
        SolidName.TRIANGULAR_PRISM,
        SolidName.SQUARE_PYRAMID,
        FigureName.TRIANGLE,
    ),
    SolidName.SQUARE_PYRAMID: (
        SolidName.RECTANGULAR_PYRAMID,
        SolidName.TRIANGULAR_PYRAMID,
        SolidName.CUBE,
    ),
    SolidName.RECTANGULAR_PYRAMID: (
        SolidName.RECTANGULAR_PRISM,
        SolidName.SQUARE_PYRAMID,
        SolidName.TRIANGULAR_PYRAMID,
    ),
    SolidName.PENTAGONAL_PYRAMID: (
        SolidName.PENTAGONAL_PRISM,
        SolidName.HEXAGONAL_PYRAMID,
        SolidName.SQUARE_PYRAMID,
    ),
    SolidName.HEXAGONAL_PYRAMID: (
        SolidName.HEXAGONAL_PRISM,
        SolidName.PENTAGONAL_PYRAMID,
        SolidName.CONE,
    ),
    SolidName.CYLINDER: (SolidName.CONE, SolidName.SPHERE, FigureName.CIRCLE),
    SolidName.CONE: (SolidName.CYLINDER, SolidName.TRIANGULAR_PYRAMID, SolidName.SPHERE),
    SolidName.SPHERE: (FigureName.CIRCLE, SolidName.CYLINDER, SolidName.CONE),
}

# --- lists

LIST_FIGURES = (5, 6)
LIST_GROUPS = (2, 3, 3, 4)  # groups with figures in them, three most often
# The groups a figure in a group is often counted in instead, nearest first: a flat figure's by
# a side more or less, a circle and a sphere taken for each other
NEAR_GROUPS: dict[Group | SolidName, tuple[Group, ...]] = {
    FigureName.TRIANGLE: (FigureName.QUADRILATERAL, FigureName.PENTAGON),
    FigureName.QUADRILATERAL: (FigureName.PENTAGON, FigureName.TRIANGLE),
    FigureName.PENTAGON: (FigureName.HEXAGON, FigureName.QUADRILATERAL),
    FigureName.HEXAGON: (FigureName.PENTAGON, FigureName.OCTAGON, FigureName.HEPTAGON),
    FigureName.HEPTAGON: (FigureName.OCTAGON, FigureName.HEXAGON),
    FigureName.OCTAGON: (FigureName.HEXAGON, FigureName.HEPTAGON),
    FigureName.CIRCLE: (SolidKind.SPHERE,),
    SolidKind.PRISM: (SolidKind.PYRAMID,),
    SolidKind.PYRAMID: (SolidKind.PRISM,),
    SolidKind.CYLINDER: (SolidKind.CONE, SolidKind.PRISM),
    SolidKind.CONE: (SolidKind.PYRAMID, SolidKind.CYLINDER),
    SolidKind.SPHERE: (FigureName.CIRCLE, SolidKind.CYLINDER),
}
# The order a list gives its groups in
GROUP_ORDER: tuple[Group, ...] = (*(key for key in _FLAT_KINDS if key), *SolidKind)

# --- how many, statements

HOW_MANY_FIGURES = 8
# The figures with the trait among a how many question's eight, each count as often as the rows
# of four counts from 0 to 8 that hold it, as ``_counts_beside`` chooses them: 0 and 8 once,
# 3 to 5 four times
HOW_MANY_COUNTS = tuple(
    count
    for count in range(HOW_MANY_FIGURES + 1)
    for _ in range(min(count, HOW_MANY_FIGURES - WRONG_OPTIONS) - max(count - WRONG_OPTIONS, 0) + 1)
)
HOW_MANY_TRAITS = {
    Drawn.FLAT: (
        Trait.MORE_SIDES,
        Trait.QUADRILATERAL,
        Trait.POLYGON,
        Trait.NO_VERTICES,
        Trait.PARALLELOGRAM,
    ),
    Drawn.SOLIDS: (
        Trait.PRISM,
        Trait.PYRAMID,
        Trait.NO_VERTICES,
        Trait.CURVED_SURFACE,
        Trait.TRIANGULAR_FACE,
        Trait.RECTANGULAR_FACE,
        Trait.CIRCULAR_BASE,
    ),
}
HOW_MANY_TRAITS[Drawn.OBJECTS] = HOW_MANY_TRAITS[Drawn.SOLIDS]
GROUP_SIZE = {Drawn.FLAT: 4, Drawn.SOLIDS: 3, Drawn.OBJECTS: 3}  # an all-figures group's
TWO_STATEMENTS = 5  # choices when two are right
TRUE_COUNTS = (1, 2, 2, 3)  # of a written statements question's four, two as often as one or 3
STATEMENTS = 4
# Group X's and Group Y's attributes, each figure in a group having its own and not the other's
GROUP_PAIRS = (
    (Trait.CURVED_SURFACE, Trait.PRISM),
    (Trait.CURVED_SURFACE, Trait.PYRAMID),
    (Trait.PRISM, Trait.PYRAMID),
    (Trait.TWO_BASES, Trait.ONE_BASE),
    (Trait.NO_VERTICES, Trait.PYRAMID),
)
XY_SIZE = 3

# --- which fits, objects

SET_RULES = (
    Trait.PRISM,
    Trait.PYRAMID,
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
NOT_FIGURES = 4
NOT_KINDS = (SolidKind.PRISM, SolidKind.PYRAMID)
OBJECT_GROUPS = (SolidKind.PRISM, SolidKind.CYLINDER, SolidKind.CONE, SolidKind.SPHERE)
OBJECTS_PER_GROUP = 2
# --- count parts, flat or solid

FLAT_PARTS = (Part.SIDES, Part.VERTICES)
POLYHEDRON_PARTS = (Part.FACES, Part.EDGES, Part.VERTICES, Part.BASES)
CURVED_PARTS = (Part.FLAT_SURFACES, Part.CURVED_SURFACES, Part.VERTICES, Part.BASES)
SPHERE_PARTS = (Part.FLAT_SURFACES, Part.CURVED_SURFACES, Part.VERTICES)
COUNT_SIDES = range(3, 9)  # a flat figure's whose sides or vertices are counted
DIMENSION_FIGURES = 5
DIMENSION_COUNTS = (2, 3)  # of five, those of the kind asked for
# A flat or solid question's ways: how many or which, of the solids (True) or flat figures
DIMENSION_WAYS = tuple(product(DimensionsForm, (True, False)))
TILE_TYPES = (Type.NAME, Type.HOW_MANY, Type.COUNT_PARTS, Type.FLAT_OR_SOLID, Type.CUT, Type.GROUPS)
# --- tables, sorting rules, sorting

# The traits a table, checks, sorting rule or sort question is about, by kind of figure: mixed,
# those that flat figures and solids alike have or not, as a flat figure has no faces
_FLAT_COUNTS = (
    Trait.SIDES_3,
    Trait.SIDES_4,
    Trait.SIDES_5,
    Trait.SIDES_6,
    Trait.MORE_THAN_4_SIDES,
    Trait.VERTICES_3,
    Trait.VERTICES_4,
    Trait.VERTICES_5,
    Trait.VERTICES_6,
)
_SOLID_COUNTS = (
    Trait.FACES_4,
    Trait.FACES_5,
    Trait.FACES_6,
    Trait.EDGES_6,
    Trait.EDGES_8,
    Trait.EDGES_9,
    Trait.EDGES_12,
    Trait.MORE_EDGES,
    Trait.VERTICES_4,
    Trait.VERTICES_5,
    Trait.VERTICES_6,
    Trait.VERTICES_8,
    Trait.MORE_VERTICES,
)
SORT_TRAITS: dict[_Kind, tuple[Trait, ...]] = {
    Drawn.FLAT: (*FLAT_TRAITS, *_FLAT_COUNTS),
    Drawn.SOLIDS: (*SET_RULES, Trait.POLYGON_BASE, *_SOLID_COUNTS),
    MIXED: (
        Trait.POLYGON,
        Trait.QUADRILATERAL,
        Trait.NO_VERTICES,
        Trait.PRISM,
        Trait.PYRAMID,
        Trait.CURVED_SURFACE,
        Trait.TRIANGULAR_FACE,
        Trait.RECTANGULAR_FACE,
        Trait.CIRCULAR_BASE,
        Trait.VERTICES_3,
        Trait.VERTICES_4,
        Trait.VERTICES_5,
        Trait.VERTICES_6,
        Trait.VERTICES_8,
        Trait.MORE_VERTICES,
    ),
}
SORT_TRAITS[Drawn.OBJECTS] = SORT_TRAITS[Drawn.SOLIDS]
# A 2-by-2 table's pairs of headings, rows or columns, no figure fitting both of a pair: a pair
# of two traits may leave figures out, as a sphere has neither 1 base nor 2
_FLAT_SPLITS = (
    Trait.POLYGON,
    Trait.QUADRILATERAL,
    Trait.PARALLELOGRAM,
    Trait.MORE_SIDES,
    Trait.EQUAL_SIDES,
    Trait.NO_VERTICES,
    *_FLAT_COUNTS,
)
_SOLID_SPLITS = (
    Trait.NO_VERTICES,
    Trait.CURVED_SURFACE,
    Trait.TRIANGULAR_FACE,
    Trait.MORE_FACES,
    Trait.FACES_5,
    Trait.FACES_6,
    Trait.EDGES_12,
    Trait.VERTICES_6,
    Trait.MORE_VERTICES,
)
TABLE_SPLITS = {
    Drawn.FLAT: (
        (Heading(Trait.SIDES_3), Heading(Trait.SIDES_4)),
        (Heading(Trait.VERTICES_5), Heading(Trait.VERTICES_6)),
        *((Heading(trait), Heading(trait, False)) for trait in _FLAT_SPLITS),
    ),
    Drawn.SOLIDS: (
        (Heading(Trait.ONE_BASE), Heading(Trait.TWO_BASES)),
        (Heading(Trait.CIRCULAR_BASE), Heading(Trait.POLYGON_BASE)),
        (Heading(Trait.PRISM), Heading(Trait.PYRAMID)),
        (Heading(Trait.FACES_5), Heading(Trait.FACES_6)),
        (Heading(Trait.VERTICES_5), Heading(Trait.VERTICES_6)),
        (Heading(Trait.EDGES_8), Heading(Trait.EDGES_12)),
        *((Heading(trait), Heading(trait, False)) for trait in _SOLID_SPLITS),
    ),
}
TABLE_SPLITS[Drawn.OBJECTS] = TABLE_SPLITS[Drawn.SOLIDS]
# The names a table or checks question gives: not "quadrilateral", which a reader takes for any
# quadrilateral, a square included
_ITEM_NAMES: dict[_Kind, tuple[Name, ...]] = {
    Drawn.FLAT: tuple(name for name in FLAT_NAMES if name is not FigureName.QUADRILATERAL),
    Drawn.SOLIDS: SOLID_NAMES,
}
_ITEM_NAMES[MIXED] = (*_ITEM_NAMES[Drawn.FLAT], *SOLID_NAMES)
TABLE_BOXES = 4
CHECK_ITEMS = 3
_CHECK_ROWS = ((True, True), (True, False), (False, True), (False, False))
RULE_SETS = (2, 3)  # the figures in Set A, which share the rule, and in Set B
RULE_GROUP = 2  # the figures in each group of a two rules question
RULE_PHRASES = {RuleForm.ONE: 4, RuleForm.TWO: 3}  # to choose among, for each rule
SORT_FIGURES = 6
SORT_HAVING = (2, 3, 4)  # of six figures in two boxes, those with the trait
VENN_EXTRA = 2  # figures beyond one in each of a Venn diagram's four places, where there's room


@dataclass(frozen=True)
class _Settings:
    """A sheet's settings: what may be shown, whether flat figures are turned, and whether
    questions have lettered choices."""

    drawn: frozenset[Drawn]
    turned: bool
    choices: bool


def can_make(question_type: Type, drawn: Iterable[Drawn]) -> bool:
    """Whether a question of ``question_type`` can be made showing only ``drawn``: a flat or
    solid question needs both flat figures and solids; another, any kind it can show."""
    ticked = set(drawn)
    if question_type is Type.FLAT_OR_SOLID:
        return {Drawn.FLAT, Drawn.SOLIDS} <= ticked
    return any(each in ticked for each in TYPE_DRAWN[question_type])


def generate_sorting_figures_questions(
    count: int,
    question_types: Sequence[Type],
    drawn: Iterable[Drawn] = tuple(Drawn),
    *,
    turned: bool = True,
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[SortingFiguresQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled, each
    showing only figures of ``drawn``: flat figures, solids, real objects in a solid's place.

    Each question takes the kind of figure, the form, the attribute or the answer its type has
    used least so far, so a sheet varies. With ``turned``, flat figures are turned and mirrored
    at random; without, each stands on a side. Solids are always shown in mixed positions.
    Written, each asks for its answer; with ``multiple_choice``, it has lettered choices whose
    wrong ones are the usual mistakes.

    With ``distinct_answers``, as the self-check tiles case needs, no two answers are the same:
    names and counts are each used once. Types with no single answer are left out, and a type
    that runs out of answers gives its place to the next.

    Raises ``ValueError`` if ``question_types`` is empty, if a type can't be made from ``drawn``
    (see ``can_make``), if both ``multiple_choice`` and ``distinct_answers`` are given, if
    ``distinct_answers`` is given with none of ``TILE_TYPES``, or if it asks for more than
    ``count_possible_answers``.
    """
    settings = _Settings(frozenset(drawn), turned, multiple_choice)
    if not question_types:
        raise ValueError("A question type is needed.")
    unmade = [each.value for each in question_types if not can_make(each, settings.drawn)]
    if unmade:
        raise ValueError(f"These types can't be made from what's drawn: {', '.join(unmade)}.")
    if multiple_choice and distinct_answers:
        raise ValueError("Multiple-choice questions have no answers to keep distinct.")
    if distinct_answers:
        return _tiles_sheet(count, question_types, settings)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    used: Counter[object] = Counter()
    questions = []
    for question_type in types:
        data = _question(question_type, settings, used)
        response = _response(data) if multiple_choice else FreeResponse()
        questions.append(Question(data, response))
    return questions


def _least_used[Kind](kinds: Sequence[Kind], used: Counter[object], key: object) -> Kind:
    """Return one of ``kinds`` used least so far under ``key``, at random among those, and count
    it."""
    fewest = min(used[key, kind] for kind in kinds)
    kind = random.choice([each for each in kinds if used[key, each] == fewest])
    used[key, kind] += 1
    return kind


def _drawn(question_type: Type, settings: _Settings) -> tuple[Drawn, ...]:
    """Return the kinds of figure a question of ``question_type`` can show on this sheet."""
    return tuple(each for each in TYPE_DRAWN[question_type] if each in settings.drawn)


def _sort_kinds(question_type: Type, settings: _Settings) -> tuple[_Kind, ...]:
    """Return the kinds of figure a checks, sorting rule, sort or groups question can show on
    this sheet: each ticked, and flat figures and solids mixed when both are."""
    kinds: tuple[_Kind, ...] = _drawn(question_type, settings)
    if {Drawn.FLAT, Drawn.SOLIDS} <= settings.drawn:
        kinds += (MIXED,)
    return kinds


def _question(
    question_type: Type, settings: _Settings, used: Counter[object]
) -> SortingFiguresQuestionData:
    """Return a question of ``question_type``, its kind of figure, form, attribute or answer
    the one used least so far."""
    match question_type:
        case Type.NAME:
            kind = _least_used(_drawn(question_type, settings), used, question_type)
            name = _least_used(_NAMES[kind], used, (question_type, kind))
            return name_question(kind, name, settings)
        case Type.LISTS:
            kind = _least_used(_drawn(question_type, settings), used, question_type)
            return lists_question(kind, settings)
        case Type.HOW_MANY:
            kind = _least_used(_drawn(question_type, settings), used, question_type)
            trait = _least_used(HOW_MANY_TRAITS[kind], used, (question_type, kind))
            return how_many_question(kind, trait, settings)
        case Type.STATEMENTS:
            kind = _least_used(_drawn(question_type, settings), used, question_type)
            forms = tuple(StatementsForm) if kind is not Drawn.FLAT else _FLAT_STATEMENT_FORMS
            form = _least_used(forms, used, (question_type, kind))
            return statements_question(kind, form, settings)
        case Type.WHICH_FITS:
            if _least_used(tuple(FitsForm), used, question_type) is FitsForm.BOTH:
                return both_sets_question()
            return not_kind_question(_least_used(NOT_KINDS, used, (question_type, "kind")))
        case Type.OBJECTS:
            return objects_question()
        case Type.COUNT_PARTS:
            kind = _least_used(_drawn(question_type, settings), used, question_type)
            return count_parts_question(kind, settings, used)
        case Type.FLAT_OR_SOLID:
            # each way of asking used before any is used again
            asked, solid = _least_used(DIMENSION_WAYS, used, question_type)
            return dimensions_question(asked, solid, settings)
        case Type.TABLE:
            drawn = _least_used(_drawn(question_type, settings), used, question_type)
            named = _least_used(_item_forms(question_type, drawn), used, (question_type, drawn))
            return table_question(drawn, named, settings)
        case Type.CHECKS:
            sort_kind = _least_used(_sort_kinds(question_type, settings), used, question_type)
            named = _least_used(
                _item_forms(question_type, sort_kind), used, (question_type, sort_kind)
            )
            return checks_question(sort_kind, named, settings)
        case Type.SORTING_RULE:
            sort_kind = _least_used(_sort_kinds(question_type, settings), used, question_type)
            # as multiple choice, a rule is asked of one set only
            rule_forms = (RuleForm.ONE,) if settings.choices else tuple(RuleForm)
            rule_form = _least_used(rule_forms, used, (question_type, sort_kind))
            return sorting_rule_question(sort_kind, rule_form, settings)
        case Type.SORT:
            sort_kind = _least_used(_sort_kinds(question_type, settings), used, question_type)
            # a rule of the student's own has no choices to give
            sort_forms = (SortForm.BOXES, SortForm.VENN) if settings.choices else tuple(SortForm)
            sort_form = _least_used(sort_forms, used, (question_type, sort_kind))
            return sort_question(sort_kind, sort_form, settings)
        case Type.CUT:
            return _cut(settings, used)
        case Type.GROUPS:
            sort_kind = _least_used(_sort_kinds(question_type, settings), used, question_type)
            # objects are always shown, never named
            ways = (True,) if sort_kind is Drawn.OBJECTS else (False, True)
            shown = _least_used(ways, used, (question_type, sort_kind, "shown"))
            answers = _group_answers(sort_kind, shown)
            groups = _least_used(answers, used, (question_type, sort_kind, shown))
            return groups_question(sort_kind, groups, shown, settings)


# Group X and Group Y are solids' attributes only
_FLAT_STATEMENT_FORMS = (StatementsForm.ALL, StatementsForm.TWO)


# --- figures


@cache
def _pool(kind: _Kind, key: _Key) -> tuple[_Item, ...]:
    """Return every figure, solid or object of ``kind`` called ``key``, or a curved shape of
    that curve: mixed, a flat figure or a solid, as ``key`` names.

    Raises ``ValueError`` for a name ``kind`` has none of, such as a solid's for flat figures.
    """
    match kind, key:
        case "mixed", SolidName():
            return _pool(Drawn.SOLIDS, key)
        case "mixed", _:
            return _pool(Drawn.FLAT, key)
        case Drawn.FLAT, Curve():
            return tuple(each for each in CURVED_SHAPES if each.curve is key)
        case Drawn.FLAT, FigureName():
            return figures_named(key)
        case Drawn.SOLIDS, SolidName():
            return solids_named(key)
        case Drawn.OBJECTS, SolidName():
            return tuple(each for each in OBJECT_POSES if OBJECT_SOLIDS[each] is key)
    raise ValueError(f"No {kind} figure is called {key.value}.")


@cache
def _item_holds(trait: Trait, kind: _Kind, item: _Item) -> bool | None:
    """Whether a figure, solid or object of ``kind`` has ``trait``, as ``holds`` says."""
    match item:
        case DrawnObject():
            return solid_holds(trait, object_solid(item))
        case LatticePolygon() | RegularPolygon() | CurvedShape():
            return holds(trait, ShownFigure(item))
        case _:
            return solid_holds(trait, item)


# What a pick must be: each trait had or not, or with ``None`` either, but beyond argument
type _Wanted = Mapping[Trait, bool | None]


def _fits(kind: _Kind, item: _Item, wanted: _Wanted) -> bool:
    """Whether ``item`` has each of ``wanted``'s traits, or doesn't, as it says, beyond
    argument."""
    for trait, value in wanted.items():
        found = _item_holds(trait, kind, item)
        if found is None or (value is not None and found is not value):
            return False
    return True


def _candidates(
    kind: _Kind,
    wanted: _Wanted,
    taken: Iterable[_Item] = (),
    group: Group | None = None,
) -> list[list[tuple[_Item, ...]]]:
    """Return what a pick may choose from: for each kind of figure (only ``group``'s, if
    given), the pools of its names that have a figure fitting ``wanted`` not in ``taken``,
    each holding only those, leaving out kinds with none."""
    kinds = _KINDS[kind]
    chosen = {group: kinds[group]} if group is not None else kinds
    shut = set(taken)
    found = [
        [
            pool
            for key in keys
            if (
                pool := tuple(
                    e for e in _pool(kind, key) if e not in shut and _fits(kind, e, wanted)
                )
            )
        ]
        for keys in chosen.values()
    ]
    return [each for each in found if each]


def _available(kind: _Kind, wanted: _Wanted, group: Group | None = None) -> int:
    """Return how many figures of ``kind`` fit ``wanted``, in ``group`` if given."""
    return sum(len(pool) for pools in _candidates(kind, wanted, (), group) for pool in pools)


def _member(
    kind: _Kind,
    settings: _Settings,
    taken: set[_Item],
    wanted: _Wanted | None = None,
    group: Group | None = None,
) -> Shown:
    """
    Return a random figure of ``kind`` fitting ``wanted``, in ``group`` if given, not one of
    ``taken``, and add it there: a kind of figure first, then a name, then a figure, a polygon
    of 5 or more sides irregular ``IRREGULAR_SHARE`` of the time when its pool has both.

    Raises ``IndexError`` when no figure fits, which callers rule out by ``_available``.
    """
    pools = random.choice(_candidates(kind, wanted or {}, taken, group))
    pool = random.choice(pools)
    regular = [each for each in pool if _regular_polygon(each)]
    irregular = [each for each in pool if not _regular_polygon(each)]
    if regular and irregular and _many_sided(pool[0]):
        pool = tuple(irregular if random.random() < IRREGULAR_SHARE else regular)
    item = random.choice(pool)
    taken.add(item)
    return _shown(kind, item, settings)


def _regular_polygon(item: _Item) -> bool:
    """Whether ``item`` is a regular polygon."""
    return isinstance(item, LatticePolygon | RegularPolygon) and is_regular(item)


def _many_sided(item: _Item) -> bool:
    """Whether ``item`` is a polygon of 5 or more sides, regular by default."""
    return isinstance(item, LatticePolygon | RegularPolygon) and item.sides >= 5


def _shown(kind: _Kind, item: _Item, settings: _Settings) -> Shown:
    """Return ``item`` as shown: a flat figure turned at random, or standing on a side unless
    ``settings.turned``; a solid in a random clear pose; an object in one of its own."""
    match item:
        case DrawnObject():
            return ShownObject(item, random.choice(OBJECT_POSES[item]))
        case LatticePolygon() | RegularPolygon() | CurvedShape():
            pose = random_pose() if settings.turned else resting_pose(item)
            return ShownFigure(item, pose)
        case _:
            return ShownSolid(item, random_solid_pose(item))


def _placed[Item](
    first: Sequence[Item], rest: Sequence[Item]
) -> tuple[tuple[Item, ...], tuple[int, ...]]:
    """Return ``first`` and ``rest`` shuffled together, and the positions ``first`` landed in,
    in order."""
    tagged = [(item, True) for item in first] + [(item, False) for item in rest]
    random.shuffle(tagged)
    return (
        tuple(item for item, _ in tagged),
        tuple(index for index, (_, mark) in enumerate(tagged) if mark),
    )


# --- name


def name_question(kind: Drawn, name: Name, settings: _Settings) -> NameQuestionData:
    """Return a name question whose answer is ``name``: a flat figure, a solid, or an object of
    that shape, by ``kind``."""
    match kind:
        case Drawn.FLAT:
            assert isinstance(name, FigureName)
            figure = random_figure(name)
            shown: Shown = ShownFigure(
                figure, random_pose() if settings.turned else resting_pose(figure)
            )
        case Drawn.SOLIDS:
            assert isinstance(name, SolidName)
            solid = random_solid(name)
            shown = ShownSolid(solid, random_solid_pose(solid))
        case Drawn.OBJECTS:
            assert isinstance(name, SolidName)
            object_kind = random.choice(_pool(Drawn.OBJECTS, name))
            assert isinstance(object_kind, DrawnObject)
            shown = ShownObject(object_kind, random.choice(OBJECT_POSES[object_kind]))
    return NameQuestionData(shown, name, random.randrange(WORDINGS))


def _wrong_names(answer: Name) -> tuple[Name, ...]:
    """Return three wrong names: the two nearest the answer, then its third nearest or another
    name of its kind of figure, as likely as each other."""
    near = NEAR_NAMES[answer]
    same = FLAT_NAMES if isinstance(answer, FigureName) else SOLID_NAMES
    third = [near[2], *(each for each in same if each is not answer and each not in near)]
    return (near[0], near[1], random.choice(third))


# --- lists


def lists_question(kind: Drawn, settings: _Settings) -> ListsQuestionData:
    """
    Return a lists question: five or six figures of ``kind`` in two to four groups, each group
    as many as its pool holds; written, the groups to count in are those and one near one with
    none, which the student writes 0 beside.
    """
    groups = [group for group in _KINDS[kind] if group is not None and _available(kind, {}, group)]
    chosen = random.sample(groups, min(random.choice(LIST_GROUPS), len(groups)))
    room = {group: _available(kind, {}, group) for group in chosen}
    counts: dict[Group | SolidName, int] = dict.fromkeys(chosen, 1)
    for _ in range(random.choice(LIST_FIGURES) - len(chosen)):
        open_groups = [group for group in chosen if counts[group] < room[group]]
        if open_groups:
            counts[random.choice(open_groups)] += 1
    taken: set[_Item] = set()
    figures = [
        _member(kind, settings, taken, group=group)
        for group in chosen
        for _ in range(counts[group])
    ]
    random.shuffle(figures)
    answer = _ordered_list(counts)
    absent = [
        near
        for group in chosen
        for near in NEAR_GROUPS[group]
        if near not in chosen and near in _KINDS[kind]
    ]
    shown_groups = (*chosen, random.choice(absent)) if absent else tuple(chosen)
    ordered = tuple(sorted(shown_groups, key=GROUP_ORDER.index))
    return ListsQuestionData(tuple(figures), ordered, answer, random.randrange(WORDINGS))


def _ordered_list(counts: Mapping[Group | SolidName, int]) -> GroupList:
    """Return counts as a list gives them: in ``GROUP_ORDER``, a special name just after its
    group, groups with none left out."""
    return GroupList(
        tuple(
            GroupCount(group, count)
            for group, count in sorted(counts.items(), key=lambda item: _order(item[0]))
            if count
        )
    )


def _order(group: Group | SolidName) -> float:
    """Return where a list puts ``group``: a special name just after the group it's in."""
    if group in GROUP_ORDER:
        return GROUP_ORDER.index(group)
    return GROUP_ORDER.index(_SPECIAL_GROUP[group]) + 0.5


# The special names a wrong list calls a group's figures, each with the group it's in, and the
# names of the figures in that group it fits
SPECIAL_NAMES: dict[FigureName | SolidName, frozenset[Name]] = {
    FigureName.RECTANGLE: frozenset({FigureName.RECTANGLE, FigureName.SQUARE}),
    FigureName.SQUARE: frozenset({FigureName.SQUARE}),
    FigureName.RHOMBUS: frozenset({FigureName.RHOMBUS, FigureName.SQUARE}),
    FigureName.PARALLELOGRAM: frozenset(
        {FigureName.PARALLELOGRAM, FigureName.RECTANGLE, FigureName.RHOMBUS, FigureName.SQUARE}
    ),
    FigureName.TRAPEZOID: frozenset({FigureName.TRAPEZOID}),
    SolidName.CUBE: frozenset({SolidName.CUBE}),
    SolidName.RECTANGULAR_PRISM: frozenset({SolidName.RECTANGULAR_PRISM, SolidName.CUBE}),
    SolidName.TRIANGULAR_PRISM: frozenset({SolidName.TRIANGULAR_PRISM}),
    SolidName.SQUARE_PYRAMID: frozenset({SolidName.SQUARE_PYRAMID}),
    SolidName.TRIANGULAR_PYRAMID: frozenset({SolidName.TRIANGULAR_PYRAMID}),
}
_SPECIAL_GROUP: dict[Group | SolidName, Group] = {
    **dict.fromkeys(
        (
            FigureName.RECTANGLE,
            FigureName.SQUARE,
            FigureName.RHOMBUS,
            FigureName.PARALLELOGRAM,
            FigureName.TRAPEZOID,
        ),
        FigureName.QUADRILATERAL,
    ),
    **dict.fromkeys(
        (SolidName.CUBE, SolidName.RECTANGULAR_PRISM, SolidName.TRIANGULAR_PRISM), SolidKind.PRISM
    ),
    **dict.fromkeys((SolidName.SQUARE_PYRAMID, SolidName.TRIANGULAR_PYRAMID), SolidKind.PYRAMID),
}


def shown_group(shown: Shown) -> Group | None:
    """Return the group a list counts ``shown`` in: a polygon by its sides, a circle, a solid
    by its kind; ``None`` for another curved shape."""
    if isinstance(shown, ShownFigure):
        figure = shown.figure
        if isinstance(figure, CurvedShape):
            return FigureName.CIRCLE if figure.curve is Curve.CIRCLE else None
        assert isinstance(figure, LatticePolygon | RegularPolygon)  # never a cut figure
        return next(group for group in _FLAT_KINDS if group and _SIDES[group] == figure.sides)
    assert isinstance(shown, ShownSolid | ShownObject)
    return solid_attributes(solid_of(shown)).kind


_SIDES: dict[Group, int] = {
    FigureName.TRIANGLE: 3,
    FigureName.QUADRILATERAL: 4,
    FigureName.PENTAGON: 5,
    FigureName.HEXAGON: 6,
    FigureName.HEPTAGON: 7,
    FigureName.OCTAGON: 8,
    FigureName.CIRCLE: 0,
}


# A wrong list's mistake: moves of figures from one group to another, made in turn, each one
# figure or the group's whole count
type _Move = tuple[Group | SolidName, Group | SolidName, bool]
type _Mistake = tuple[_Move, ...]


def _made(counts: Mapping[Group | SolidName, int], mistake: _Mistake) -> GroupList | None:
    """Return ``counts`` as a list with ``mistake`` made, or ``None`` if a move takes from a
    group with none."""
    changed = dict(counts)
    for source, target, whole in mistake:
        if not changed.get(source):
            return None
        figures = changed[source] if whole else 1
        changed[source] -= figures
        changed[target] = changed.get(target, 0) + figures
    return _ordered_list(changed)


def _counts(group_list: GroupList) -> dict[Group | SolidName, int]:
    """Return each group in ``group_list`` with its count."""
    return {each.group: each.count for each in group_list.counts}


def _touched(mistake: _Mistake) -> set[Group | SolidName]:
    """Return the groups ``mistake`` moves figures from or to."""
    return {group for source, target, _ in mistake for group in (source, target)}


def _wrong_lists(data: ListsQuestionData) -> tuple[GroupList, ...]:
    """
    Return three wrong lists, each with as many figures as the right one: two by different
    mistakes, the third by both (see ``_square``), so where no square can be made, three by
    one mistake each, of different kinds where there are three.

    Mistakes, by kind: one figure counted in a near group not shown; one counted in another
    group shown; two groups counted as one, near ones where any are shown; a cube listed on its
    own beside the prisms, which alone isn't wrong, so with one figure counted in a wrong group
    too; and a group called by a special name, such as rectangles, that some figure in it
    isn't.
    """
    right = _counts(data.answer)

    def slips(counts: Mapping[Group | SolidName, int]) -> list[_Move]:
        return [
            (group, near, False)
            for group in counts
            if group in NEAR_GROUPS and counts[group]
            for near in NEAR_GROUPS[group]
            if near not in counts
        ] + [
            (group, other, False)
            for group in counts
            if counts[group] and group in GROUP_ORDER
            for other in counts
            if other != group and other in GROUP_ORDER
        ]

    # a group of one moved to a group not shown only renames it
    absent: list[_Mistake] = [
        (move,) for move in slips(right) if move[1] not in right and right[move[0]] > 1
    ]
    present: list[_Mistake] = [
        ((group, other, False),) for group in right for other in right if other != group
    ]
    merged: list[_Mistake] = [
        ((group, other, True),)
        for group in right
        for other in right
        if other in NEAR_GROUPS.get(group, ())
    ] or [((group, other, True),) for group in right for other in right if other != group]
    names = [shown_name(shown) for shown in data.figures]
    not_wrong = {data.answer}
    cube_split: list[_Mistake] = []
    if SolidName.CUBE in names and right.get(SolidKind.PRISM, 0) > 1:
        split: _Move = (SolidKind.PRISM, SolidName.CUBE, False)
        alone = _made(right, (split,))
        assert alone is not None  # two or more prisms
        not_wrong.add(alone)
        cube_split = [(split, move) for move in slips(_counts(alone))]
    special: list[_Mistake] = [
        ((group, name, True),)
        for name, fitting in SPECIAL_NAMES.items()
        if (group := _SPECIAL_GROUP[name]) in right
        and any(
            n in fitting
            for n, shown in zip(names, data.figures, strict=True)
            if shown_group(shown) == group
        )
        and any(
            n not in fitting
            for n, shown in zip(names, data.figures, strict=True)
            if shown_group(shown) == group
        )
    ]
    kinds = [absent, present, merged, cube_split, special]
    return _square(right, kinds, not_wrong) or _one_mistake_each(right, kinds, not_wrong)


def _square(
    right: Mapping[Group | SolidName, int],
    kinds: Sequence[Sequence[_Mistake]],
    not_wrong: set[GroupList],
) -> tuple[GroupList, ...] | None:
    """
    Return three wrong lists: ``right`` with one mistake, with another, and with both, so each
    of the four lists is one mistake from two others and none is the one the others gather
    round, as each wrong list one mistake from the right one would make it; or ``None`` if no
    two mistakes among ``kinds`` make four different lists, none in ``not_wrong``.

    The two mistakes are, by the first of these that any pair is: of different kinds and
    touching different groups, so neither undoes or hides the other; of one kind, touching
    different groups; of different kinds; of one kind. Among pairs of the first that any pair
    is, each pair of kinds is as likely, whatever its count of mistakes, then each pair.
    """
    mistakes = [(kind, mistake) for kind, pool in enumerate(kinds) for mistake in pool]
    ways: dict[tuple[bool, bool], dict[tuple[int, int], list[tuple[GroupList, ...]]]] = {}
    for (kind, first), (other_kind, second) in combinations(mistakes, 2):
        one, two = _made(right, first), _made(right, second)
        both = _made(_counts(one), second) if one is not None else None
        lists = (one, two, both)
        if None in lists or len(set(lists)) < 3 or not_wrong & set(lists):
            continue
        apart = not _touched(first) & _touched(second)
        way = ways.setdefault((apart, kind != other_kind), {})
        way.setdefault((kind, other_kind), []).append(tuple(filter(None, lists)))
    for key in ((True, True), (True, False), (False, True), (False, False)):
        if key in ways:
            return random.choice(ways[key][random.choice(list(ways[key]))])
    return None


def _one_mistake_each(
    right: Mapping[Group | SolidName, int],
    kinds: Sequence[Sequence[_Mistake]],
    not_wrong: set[GroupList],
) -> tuple[GroupList, ...]:
    """Return up to three wrong lists, ``right`` with one mistake each, none in ``not_wrong``,
    each of a different kind among ``kinds`` where there are three."""
    made = [[each for mistake in pool if (each := _made(right, mistake))] for pool in kinds]
    random.shuffle(made)
    wrong: list[GroupList] = []
    for pool in (*made, [each for kind in made for each in kind]):
        random.shuffle(pool)
        pick = next((each for each in pool if each not in wrong and each not in not_wrong), None)
        if pick is not None and len(wrong) < WRONG_OPTIONS:
            wrong.append(pick)
    return tuple(wrong)


# --- how many


def how_many_question(
    kind: Drawn, trait: Trait, settings: _Settings, wanted: int | None = None
) -> HowManyQuestionData:
    """Return a how many question: eight figures of ``kind``, ``wanted`` of them with ``trait``,
    or a count from ``HOW_MANY_COUNTS`` the pools allow, the rest without."""
    yes, no = _available(kind, {trait: True}), _available(kind, {trait: False})
    counts = [each for each in HOW_MANY_COUNTS if each <= yes and HOW_MANY_FIGURES - each <= no]
    count = random.choice(counts) if wanted is None else wanted
    taken: set[_Item] = set()
    having = [_member(kind, settings, taken, {trait: True}) for _ in range(count)]
    rest = [_member(kind, settings, taken, {trait: False}) for _ in range(HOW_MANY_FIGURES - count)]
    figures, answer = _placed(having, rest)
    return HowManyQuestionData(figures, trait, answer, random.randrange(WORDINGS))


def _how_many_kinds(count: int, drawn: Iterable[Drawn]) -> list[tuple[Drawn, Trait]]:
    """Return every kind of figure in ``drawn`` and trait a how many question can have
    ``count`` figures with, in ``TYPE_DRAWN``'s order, whatever order ``drawn`` iterates in."""
    ticked = set(drawn)
    return [
        (kind, trait)
        for kind in TYPE_DRAWN[Type.HOW_MANY]
        if kind in ticked
        for trait in HOW_MANY_TRAITS[kind]
        if _available(kind, {trait: True}) >= count
        and _available(kind, {trait: False}) >= HOW_MANY_FIGURES - count
    ]


# --- statements


@cache
def _trait_sets(kind: Drawn, size: int) -> tuple[tuple[Trait, ...], ...]:
    """Return every set of ``size`` traits of ``kind``'s figures that enough figures share for
    a group, no set two traits of which always go together."""
    traits = FLAT_TRAITS if kind is Drawn.FLAT else SOLID_TRAITS
    need = GROUP_SIZE[kind]
    return tuple(
        each
        for each in combinations(traits, size)
        if _available(kind, dict.fromkeys(each, True)) >= need
    )


def statements_question(
    kind: Drawn, form: StatementsForm, settings: _Settings
) -> StatementsQuestionData:
    """
    Return a statements question about figures of ``kind``: a group sharing one trait, two for
    choosing two, or written one to three, and statements about it, the false ones each about a
    trait some of the group have, a solid's said of flat figures, or the reverse; or two groups,
    X and Y, each sharing a trait the other lacks, one statement true of one of them.
    """
    if form is StatementsForm.GROUPS:
        return _xy_question(kind, settings)
    if form is StatementsForm.TWO:
        true_count, shown = 2, TWO_STATEMENTS
    else:
        true_count = 1 if settings.choices else random.choice(TRUE_COUNTS)
        shown = WRONG_OPTIONS + 1 if settings.choices else STATEMENTS
    right = random.choice(_trait_sets(kind, true_count))
    taken: set[_Item] = set()
    group = tuple(
        _member(kind, settings, taken, dict.fromkeys(right, True)) for _ in range(GROUP_SIZE[kind])
    )
    wrong = _false_traits(group, right, kind, shown - true_count)
    statements, answer = _placed(
        [GroupStatement(each) for each in right], [GroupStatement(each) for each in wrong]
    )
    return StatementsQuestionData((group,), form, statements, answer, random.randrange(WORDINGS))


def _false_traits(
    group: Sequence[Shown], right: Sequence[Trait], kind: Drawn, count: int
) -> list[Trait]:
    """Return ``count`` traits not every figure in ``group`` has: those some have, at random,
    then the other kind of figure's, then those none has."""
    traits = FLAT_TRAITS if kind is Drawn.FLAT else SOLID_TRAITS
    found = {trait: {holds(trait, shown) for shown in group} for trait in traits}
    some = [trait for trait, values in found.items() if values == {True, False}]
    none = [trait for trait, values in found.items() if values == {False}]
    cross = list(CROSS_TRAITS[kind is not Drawn.FLAT])
    for pool in (some, cross, none):
        random.shuffle(pool)
    ordered = [each for each in (*some, *cross, *none) if each not in right]
    return ordered[:count]


def _xy_question(kind: Drawn, settings: _Settings) -> StatementsQuestionData:
    """Return a Group X and Group Y question: three figures each, X's having one trait of a pair
    and not the other, Y's the reverse, and statements about either, one true."""
    pairs = [
        pair
        for pair in GROUP_PAIRS
        if _available(kind, {pair[0]: True, pair[1]: False}) >= XY_SIZE
        and _available(kind, {pair[0]: False, pair[1]: True}) >= XY_SIZE
    ]
    first, second = random.sample(random.choice(pairs), 2)
    taken: set[_Item] = set()
    groups = tuple(
        tuple(_member(kind, settings, taken, {own: True, other: False}) for _ in range(XY_SIZE))
        for own, other in ((first, second), (second, first))
    )
    side = random.randrange(2)
    right = GroupStatement((first, second)[side], side)
    crossed = GroupStatement((second, first)[side], side)  # the other group's trait
    others = [
        GroupStatement(trait, index)
        for index in (0, 1)
        for trait in _false_traits(groups[index], (first, second), kind, len(SOLID_TRAITS))
        if trait not in CROSS_TRAITS[True]
    ]
    random.shuffle(others)
    wrong = [crossed, *[each for each in others if each != crossed][: WRONG_OPTIONS - 1]]
    statements, (answer,) = _placed([right], wrong)
    return StatementsQuestionData(
        groups, StatementsForm.GROUPS, statements, (answer,), random.randrange(WORDINGS)
    )


# --- which fits


@cache
def _set_pairs() -> tuple[tuple[Trait, Trait], ...]:
    """Return every ordered pair of rules some named solid always fits both of, some only the
    first, some only the second, and some neither."""
    return tuple(
        (first, second)
        for first in SET_RULES
        for second in SET_RULES
        if first is not second and all(_fitting(first, second, ways) for ways in _WAYS)
    )


_WAYS = (
    (Fit.ALWAYS, Fit.ALWAYS),
    (Fit.ALWAYS, Fit.NEVER),
    (Fit.NEVER, Fit.ALWAYS),
    (Fit.NEVER, Fit.NEVER),
)


def _fitting(first: Trait, second: Trait, ways: tuple[Fit, Fit]) -> list[SolidName]:
    """Return the named solids whose fit to ``first`` and ``second`` is ``ways``."""
    return [name for name in SOLID_NAMES if (name_fit(name, first), name_fit(name, second)) == ways]


def both_sets_question() -> BothSetsQuestionData:
    """Return a both sets question: two rules, and four solids by name, one always fitting both,
    one only the first, one only the second, and one neither."""
    rules = random.choice(_set_pairs())
    right, *wrong = (random.choice(_fitting(*rules, ways)) for ways in _WAYS)
    names, (answer,) = _placed([right], wrong)
    return BothSetsQuestionData(
        random.choice(NAMES), rules, names, names[answer], random.randrange(WORDINGS)
    )


def not_kind_question(kind: SolidKind) -> NotKindQuestionData:
    """Return a not a prism or not a pyramid question: four solids, three of ``kind``, a cube
    among prisms, each called something different, and one of another kind."""
    names = [each for each in _SOLID_KINDS[kind] if each in SOLID_NAMES]
    chosen = list(random.sample(names, NOT_FIGURES - 1))
    if kind is SolidKind.PRISM and SolidName.CUBE not in chosen:
        chosen[0] = SolidName.CUBE
    other = random.choice([each for each in _SOLID_KINDS if each is not kind])
    odd_name = random.choice([each for each in _SOLID_KINDS[other] if each in SOLID_NAMES])
    assert isinstance(odd_name, SolidName)
    solids = [random_solid(name) for name in chosen if isinstance(name, SolidName)]
    odd = random_solid(odd_name)
    figures, (answer,) = _placed(
        [ShownSolid(odd, random_solid_pose(odd))],
        [ShownSolid(each, random_solid_pose(each)) for each in solids],
    )
    return NotKindQuestionData(figures, kind, answer, random.randrange(WORDINGS))


# --- objects


def objects_question() -> ObjectsQuestionData:
    """Return an objects question: two objects in each of two groups of shapes, shown in a
    random order, each group's word its kind of solid."""
    groups = random.sample(OBJECT_GROUPS, 2)
    picked = [
        random.sample(
            [each for each in OBJECT_POSES if _object_kind(each) is group], OBJECTS_PER_GROUP
        )
        for group in groups
    ]
    order = [kind for kinds in picked for kind in kinds]
    random.shuffle(order)
    objects = tuple(ShownObject(kind, random.choice(OBJECT_POSES[kind])) for kind in order)
    rows = tuple(
        (group, tuple(sorted(order.index(kind) for kind in kinds)))
        for group, kinds in zip(groups, picked, strict=True)
    )
    return ObjectsQuestionData(objects, Classification(rows), random.randrange(WORDINGS))


def _object_kind(kind: DrawnObject) -> SolidKind:
    """Return the kind of solid an object is shaped like."""
    return solid_attributes(object_solid(kind)).kind


def _wrong_classifications(data: ObjectsQuestionData) -> tuple[Classification, ...]:
    """
    Return three wrong tables: one object swapped between the groups; that swap with the
    groups' words swapped too; and the right groups with their words swapped. Each word and
    each group of objects is in two tables, and each pairing of the two in one, so how often
    either comes up says nothing.
    """
    (first, first_objects), (second, second_objects) = data.answer.rows
    out, back = random.choice(first_objects), random.choice(second_objects)
    first_swapped = tuple(sorted({*first_objects} - {out} | {back}))
    second_swapped = tuple(sorted({*second_objects} - {back} | {out}))
    return (
        Classification(((first, first_swapped), (second, second_swapped))),
        Classification(((second, first_swapped), (first, second_swapped))),
        Classification(((second, first_objects), (first, second_objects))),
    )


# --- count parts


def part_count(shown: ShownFigure | ShownSolid, part: Part) -> int:
    """Return how many of ``part`` a shown polygon or solid has."""
    if isinstance(shown, ShownFigure):
        figure = shown.figure
        assert isinstance(figure, LatticePolygon | RegularPolygon)  # only polygons' are counted
        return figure.sides
    found = solid_attributes(shown.solid)
    counts = {
        Part.FACES: found.faces,
        Part.EDGES: found.edges,
        Part.VERTICES: found.vertices,
        Part.BASES: found.bases,
        Part.FLAT_SURFACES: found.flat_surfaces,
        Part.CURVED_SURFACES: found.curved_surfaces,
    }
    count = counts[part]
    assert count is not None  # a curved solid's faces and edges are never asked
    return count


def solid_parts(solid: Solid) -> tuple[Part, ...]:
    """Return the parts of ``solid`` a question may ask it to count."""
    match solid_attributes(solid).kind:
        case SolidKind.PRISM | SolidKind.PYRAMID:
            return POLYHEDRON_PARTS
        case SolidKind.SPHERE:
            return SPHERE_PARTS
        case _:
            return CURVED_PARTS


def count_parts_question(
    kind: Drawn, settings: _Settings, used: Counter[object]
) -> CountPartsQuestionData:
    """Return a count parts question: a polygon of 3 to 8 sides, its sides or vertices, or a
    solid, its parts, each the one used least so far."""
    taken: set[_Item] = set()
    if kind is Drawn.FLAT:
        shown = _member(kind, settings, taken, {Trait.POLYGON: True})
        part = _least_used(FLAT_PARTS, used, (Type.COUNT_PARTS, kind))
    else:
        shown = _member(kind, settings, taken)
        assert isinstance(shown, ShownSolid)
        part = _least_used(solid_parts(shown.solid), used, (Type.COUNT_PARTS, kind))
    assert isinstance(shown, ShownFigure | ShownSolid)
    return CountPartsQuestionData(shown, part, part_count(shown, part), random.randrange(WORDINGS))


def _count_parts_for(
    count: int, drawn: Iterable[Drawn], settings: _Settings
) -> CountPartsQuestionData | None:
    """Return a count parts question whose answer is ``count``, or ``None`` if none can have it:
    a polygon by its sides, or a solid by name, its part chosen among those with that count."""
    ticked = set(drawn)
    ways: list[tuple[SolidName | None, Part]] = []
    if Drawn.FLAT in ticked and count in COUNT_SIDES:
        ways += [(None, part) for part in FLAT_PARTS]
    if Drawn.SOLIDS in ticked:
        ways += [
            (name, part)
            for name in _COUNTED_SOLIDS
            for part in solid_parts(solids_named(name)[0])
            if part_count(ShownSolid(solids_named(name)[0]), part) == count
        ]
    if not ways:
        return None
    name, part = random.choice(ways)
    if name is None:
        figure = random_polygon(count)
        pose = random_pose() if settings.turned else resting_pose(figure)
        shown: ShownFigure | ShownSolid = ShownFigure(figure, pose)
    else:
        solid = random_solid(name)
        shown = ShownSolid(solid, random_solid_pose(solid))
    return CountPartsQuestionData(shown, part, count, random.randrange(WORDINGS))


# Every solid's name, a pyramid of 7 or 8 sides too: its parts' counts are its name's
_COUNTED_SOLIDS = tuple(
    name for keys in _SOLID_KINDS.values() for name in keys if isinstance(name, SolidName)
)


def _wrong_part_counts(data: CountPartsQuestionData) -> tuple[int, ...]:
    """
    Return three wrong counts placed so the right one's place among the four, smallest first,
    says nothing: that place is chosen at random, no lower than the counts from 0 below it
    allow; each side is filled first with the figure's other parts' counts that fall on it, up
    to two in all, as a student counting faces for edges does, then with the counts nearest
    the right one.
    """
    answer = data.answer
    room = {False: random.randrange(min(WRONG_OPTIONS, answer) + 1)}  # below the right count
    room[True] = WRONG_OPTIONS - room[False]
    others: list[int] = []
    if isinstance(data.shown, ShownSolid):
        parts = solid_parts(data.shown.solid)
        others = sorted({part_count(data.shown, part) for part in parts} - {answer})
    random.shuffle(others)
    sides: dict[bool, list[int]] = {False: [], True: []}
    for count in others:
        side = sides[count > answer]
        if len(side) < room[count > answer] and len(sides[False]) + len(sides[True]) < 2:
            side.append(count)
    nearest = {
        False: range(answer - 1, -1, -1),
        True: range(answer + 1, answer + 2 * WRONG_OPTIONS),
    }
    for above, side in sides.items():
        side += [each for each in nearest[above] if each not in side][: room[above] - len(side)]
    return (*sides[False], *sides[True])


# --- flat or solid


def dimensions_question(
    form: DimensionsForm, solid: bool, settings: _Settings, wanted: int | None = None
) -> DimensionsQuestionData:
    """Return a flat or solid question in ``form``: five figures, two or three of the kind asked
    for, three-dimensional with ``solid``, else two-dimensional; or eight, ``wanted`` of them,
    or a count from ``HOW_MANY_COUNTS``, for how many."""
    if form is DimensionsForm.HOW_MANY:
        shown = HOW_MANY_FIGURES
        count = random.choice(HOW_MANY_COUNTS) if wanted is None else wanted
    else:
        shown, count = DIMENSION_FIGURES, random.choice(DIMENSION_COUNTS)
    asked, other = (Drawn.SOLIDS, Drawn.FLAT) if solid else (Drawn.FLAT, Drawn.SOLIDS)
    taken: set[_Item] = set()
    found = [_member(asked, settings, taken) for _ in range(count)]
    rest = [_member(other, settings, taken) for _ in range(shown - count)]
    placed, answer = _placed(found, rest)
    # flat figures and solids only, never objects
    figures = tuple(each for each in placed if isinstance(each, ShownFigure | ShownSolid))
    return DimensionsQuestionData(figures, form, solid, answer, random.randrange(WORDINGS))


# --- tables


def _item_forms(question_type: Type, kind: _Kind) -> tuple[bool, ...]:
    """Return whether a table or checks question about ``kind`` can give names (True) and
    figures shown (False): objects are always shown, and flat figures known by their names
    can't fill a 2-by-2 table, as their attributes nest (every quadrilateral is a polygon)."""
    if kind is Drawn.OBJECTS:
        return (False,)
    if question_type is Type.TABLE and isinstance(kind, Drawn) and not _table_pairs(kind, True):
        return (False,)
    return (True, False)


def _name_fits(name: Name, wanted: _Wanted) -> bool:
    """Whether every figure called ``name`` has each of ``wanted``'s traits, or doesn't, as it
    says, judged by ``named_fit``."""
    for trait, value in wanted.items():
        found = named_fit(name, trait)
        if found is Fit.SOMETIMES or (
            value is not None and found is not (Fit.ALWAYS if value else Fit.NEVER)
        ):
            return False
    return True


def _names_fitting(kind: _Kind, wanted: _Wanted) -> list[Name]:
    """Return the names of ``kind`` a table or checks question may give that fit ``wanted``."""
    return [name for name in _ITEM_NAMES[kind] if _name_fits(name, wanted)]


def _item_count(kind: _Kind, named: bool, wanted: _Wanted) -> int:
    """Return how many names, if ``named``, or figures of ``kind`` fit ``wanted``."""
    return len(_names_fitting(kind, wanted)) if named else _available(kind, wanted)


def _item(
    kind: _Kind, named: bool, settings: _Settings, taken: set[_Item], wanted: _Wanted
) -> Item:
    """Return a random name, if ``named``, or figure of ``kind`` fitting ``wanted``: a figure
    not one of ``taken``, added there. Each caller's wants are never all met by one name."""
    if named:
        return random.choice(_names_fitting(kind, wanted))
    return _member(kind, settings, taken, wanted)


type _Split = tuple[Heading, Heading]


def _box(rows: _Split, columns: _Split, row: int, column: int) -> dict[Trait, bool]:
    """Return what an item in a table's box must be: its row's and its column's headings, and
    not the other row's or column's, when that one names another trait."""
    wanted: dict[Trait, bool] = {}
    for split, index in ((rows, row), (columns, column)):
        own, other = split[index], split[1 - index]
        wanted[own.trait] = own.has
        if other.trait is not own.trait:
            wanted[other.trait] = not other.has
    return wanted


def _gap(split: _Split, other: _Split) -> dict[Trait, bool | None] | None:
    """Return what an item fitting neither heading of ``split`` must be, beyond argument under
    ``other``'s headings too, or ``None`` when every figure fits one, as each has a trait or
    not."""
    if split[0].trait is split[1].trait:
        return None
    gap: dict[Trait, bool | None] = {heading.trait: not heading.has for heading in split}
    return gap | {heading.trait: None for heading in other}


@cache
def _table_pairs(kind: Drawn, named: bool) -> tuple[tuple[_Split, _Split], ...]:
    """Return every pair of rows and columns a table of ``kind``'s names, if ``named``, or
    figures can have, an item fitting each of its four boxes. Rows and columns never share a
    trait, as "Has exactly 6 vertices" rows would with "5 vertices" and "6 vertices" columns."""
    return tuple(
        (rows, columns)
        for rows, columns in permutations(TABLE_SPLITS[kind], 2)
        if not {each.trait for each in rows} & {each.trait for each in columns}
        and all(
            _item_count(kind, named, _box(rows, columns, row, column))
            for row in range(2)
            for column in range(2)
        )
    )


def table_question(kind: Drawn, named: bool, settings: _Settings) -> TableQuestionData:
    """Return a 2-by-2 table question about ``kind``'s names, if ``named``, or figures: an item
    for each box, and when the rows' or columns' headings leave some out, one more fitting no
    box and beyond argument under every heading, all shuffled."""
    rows, columns = random.choice(_table_pairs(kind, named))
    wanted: list[_Wanted] = [
        _box(rows, columns, row, column) for row in range(2) for column in range(2)
    ]
    gaps = [
        gap
        for split, other in ((rows, columns), (columns, rows))
        if (gap := _gap(split, other)) is not None and _item_count(kind, named, gap)
    ]
    if gaps:
        wanted.append(random.choice(gaps))
    taken: set[_Item] = set()
    picked = [_item(kind, named, settings, taken, each) for each in wanted]
    order = list(range(len(picked)))
    random.shuffle(order)
    items = tuple(picked[index] for index in order)
    answer = tuple(order.index(box) for box in range(TABLE_BOXES))
    return TableQuestionData(items, rows, columns, answer, random.randrange(WORDINGS))


# A table's mistake: two boxes' items swapped, or the item left over put in a box
type _TableMove = tuple[int, int] | int
_TABLE_SWAPS = ((0, 1), (2, 3), (0, 2), (1, 3))  # within a row, then within a column


def _wrong_tables(data: TableQuestionData) -> tuple[tuple[int, ...], ...]:
    """
    Return three wrong tables: two mistakes, each two items swapped within a row or a column,
    as when a heading is misread, or the item left over put in a box, and both mistakes
    together. Each box a mistake touches shows each of its items in two tables of the four,
    so the items most often in a box are no guide.
    """
    spare = [index for index in range(len(data.items)) if index not in data.answer]
    moves: list[_TableMove] = [*_TABLE_SWAPS, *(range(TABLE_BOXES) if spare else ())]
    pairs = [
        (first, second)
        for first, second in combinations(moves, 2)
        if not (isinstance(first, int) and isinstance(second, int))  # one spare to place
    ]
    first, second = random.choice(pairs)

    def moved(boxes: tuple[int, ...], move: _TableMove) -> tuple[int, ...]:
        changed = list(boxes)
        if isinstance(move, int):
            changed[move] = spare[0]
        else:
            one, other = move
            changed[one], changed[other] = changed[other], changed[one]
        return tuple(changed)

    return (
        moved(data.answer, first),
        moved(data.answer, second),
        moved(moved(data.answer, first), second),
    )


# --- checks


@cache
def _check_sets(
    kind: _Kind, named: bool
) -> tuple[tuple[tuple[Trait, Trait], tuple[tuple[bool, bool], ...]], ...]:
    """
    Return every checks table of ``kind``'s names, if ``named``, or figures: two traits, and
    for each of three items whether it has each, no two items alike, each trait had by one
    item or two, and the two traits not checked alike.
    """
    found = []
    for traits in combinations(SORT_TRAITS[kind], 2):
        rows = [
            each
            for each in _CHECK_ROWS
            if _item_count(kind, named, dict(zip(traits, each, strict=True)))
        ]
        for checks in permutations(rows, CHECK_ITEMS):
            by_trait = list(zip(*checks, strict=True))
            if all(len(set(row)) == 2 for row in by_trait) and by_trait[0] != by_trait[1]:
                found.append((traits, checks))
    return tuple(found)


def checks_question(kind: _Kind, named: bool, settings: _Settings) -> ChecksQuestionData:
    """Return a checks question about ``kind``'s names, if ``named``, or figures: two traits,
    in either order, and three items, each with its own pair of check marks."""
    traits, checks = random.choice(_check_sets(kind, named))
    if random.random() < 0.5:
        traits = (traits[1], traits[0])
        checks = tuple((second, first) for first, second in checks)
    taken: set[_Item] = set()
    items = tuple(
        _item(kind, named, settings, taken, dict(zip(traits, each, strict=True))) for each in checks
    )
    answer = tuple(tuple(row) for row in zip(*checks, strict=True))
    return ChecksQuestionData(items, traits, answer, random.randrange(WORDINGS))


def _wrong_checks(answer: tuple[tuple[bool, ...], ...]) -> tuple[tuple[tuple[bool, ...], ...], ...]:
    """
    Return three wrong checks tables: two mistakes, each one box checked wrongly or a whole
    row the wrong way round, as when "has vertices" is read as "has no vertices", and both
    together. Every box a mistake touches is checked in two tables of the four.
    """
    boxes = [(row, column) for row in range(len(answer)) for column in range(len(answer[0]))]
    mistakes = [frozenset({box}) for box in boxes] + [
        frozenset(box for box in boxes if box[0] == row) for row in range(len(answer))
    ]
    first, second = random.sample(mistakes, 2)

    def flipped(changed: frozenset[tuple[int, int]]) -> tuple[tuple[bool, ...], ...]:
        return tuple(
            tuple(value != ((row, column) in changed) for column, value in enumerate(checks))
            for row, checks in enumerate(answer)
        )

    return flipped(first), flipped(second), flipped(first ^ second)


# --- sorting rule


@cache
def _one_rule_pairs(kind: _Kind) -> tuple[tuple[Trait, Trait], ...]:
    """Return every rule and second trait a one rule question about ``kind`` can have: two
    figures with both, one without the rule but with the second, and two more without it."""
    traits = SORT_TRAITS[kind]
    having, others = RULE_SETS
    return tuple(
        (rule, shared)
        for rule in traits
        for shared in traits
        if rule is not shared
        and _available(kind, {rule: True, shared: True}) >= having
        and _available(kind, {rule: False, shared: True}) >= 1
        and _available(kind, {rule: False}) >= others
    )


@cache
def _two_rule_pairs(kind: _Kind) -> tuple[tuple[Trait, Trait], ...]:
    """Return every pair of traits a two rules question about ``kind`` can have: two figures
    with the first and not the second, and two the reverse."""
    traits = SORT_TRAITS[kind]
    return tuple(
        (first, second)
        for first in traits
        for second in traits
        if first is not second
        and _available(kind, {first: True, second: False}) >= RULE_GROUP
        and _available(kind, {first: False, second: True}) >= RULE_GROUP
    )


def sorting_rule_question(
    kind: _Kind, form: RuleForm, settings: _Settings
) -> SortingRuleQuestionData:
    """
    Return a sorting rule question about ``kind``: Set A's two figures sharing the rule and a
    second trait, Set B's three without the rule, one of them with the second trait; or in the
    two rules form, Group A's two figures with one trait and not another, Group B's the
    reverse. Each rule comes with phrases to choose from, as ``_rule_options`` makes them.
    """
    taken: set[_Item] = set()
    if form is RuleForm.ONE:
        rule, shared = random.choice(_one_rule_pairs(kind))
        having, others = RULE_SETS
        first = tuple(
            _member(kind, settings, taken, {rule: True, shared: True}) for _ in range(having)
        )
        second = [_member(kind, settings, taken, {rule: False, shared: True})]
        second += [_member(kind, settings, taken, {rule: False}) for _ in range(others - 1)]
        random.shuffle(second)
        groups = (first, tuple(second))
        answer: tuple[Trait, ...] = (rule,)
    else:
        own, other = random.choice(_two_rule_pairs(kind))
        groups = (
            tuple(_member(kind, settings, taken, {own: True, other: False}) for _ in range(2)),
            tuple(_member(kind, settings, taken, {own: False, other: True}) for _ in range(2)),
        )
        answer = (own, other)
    # The two sentences share no phrase: one in both would be the other sentence's answer, or
    # wrong in both, and either way give itself away.
    options: tuple[tuple[Trait, ...], ...] = (
        _rule_options(groups, answer[0], kind, form, answer[1:]),
    )
    if form is RuleForm.TWO:
        options += (_rule_options((groups[1], groups[0]), answer[1], kind, form, options[0]),)
    return SortingRuleQuestionData(groups, form, options, answer, random.randrange(WORDINGS))


def _rule_options(
    groups: tuple[tuple[Shown, ...], tuple[Shown, ...]],
    right: Trait,
    kind: _Kind,
    form: RuleForm,
    avoid: Sequence[Trait],
) -> tuple[Trait, ...]:
    """
    Return ``right``, every figure of the first of ``groups`` having it and none of the second,
    among wrong traits, shuffled: one every figure of the first has but so do some of the
    second, one only some of the first have, and one some of the second have and none of the
    first, then any of those, then the other kind of figure's, then one no figure has. No
    trait any figure's fit to could be argued is used, nor any of ``avoid``.
    """
    traits = SORT_TRAITS[kind]
    first = {trait: {holds(trait, shown) for shown in groups[0]} for trait in traits}
    second = {trait: {holds(trait, shown) for shown in groups[1]} for trait in traits}
    clear = [
        each
        for each in traits
        if None not in first[each] | second[each] and each != right and each not in avoid
    ]
    shared = [each for each in clear if first[each] == {True} and True in second[each]]
    partly = [each for each in clear if first[each] == {True, False}]
    reverse = [each for each in clear if first[each] == {False} and True in second[each]]
    none = [each for each in clear if first[each] == second[each] == {False}]
    cross = [
        each
        for each in CROSS_TRAITS[kind is not Drawn.FLAT]
        if each not in traits and each not in avoid
    ]
    for pool in (shared, partly, reverse, none, cross):
        random.shuffle(pool)
    heads = [pool[0] for pool in (shared, partly, reverse) if pool]
    random.shuffle(heads)
    rest = [each for each in (*shared, *partly, *reverse) if each not in heads]
    random.shuffle(rest)
    wrong = list(dict.fromkeys((*heads, *rest, *cross, *none)))[: RULE_PHRASES[form] - 1]
    options, _ = _placed([right], wrong)
    return options


# --- sort


@cache
def _box_traits(kind: _Kind) -> tuple[Trait, ...]:
    """Return every trait two boxes of ``kind``'s figures can be sorted by: enough figures with
    it and without it for any count ``SORT_HAVING`` allows."""
    most = max(SORT_HAVING)
    return tuple(
        trait
        for trait in SORT_TRAITS[kind]
        if _available(kind, {trait: True}) >= most and _available(kind, {trait: False}) >= most
    )


def _place_wants(traits: Sequence[Trait], place: int) -> dict[Trait, bool]:
    """Return what a figure in ``place`` of a sort question must be: with each of ``traits``
    whose bit ``place`` has, in order from the lowest, and without the others."""
    return {trait: bool(place & (1 << index)) for index, trait in enumerate(traits)}


@cache
def _venn_rooms(kind: _Kind, traits: tuple[Trait, Trait]) -> tuple[int, ...]:
    """Return how many figures of ``kind`` fit each of a Venn diagram's four places."""
    return tuple(_available(kind, _place_wants(traits, place)) for place in range(4))


@cache
def _venn_pairs(kind: _Kind) -> tuple[tuple[Trait, Trait], ...]:
    """Return every pair of traits a Venn diagram of ``kind``'s figures can have: a figure for
    each of its four places, and room for the extra figures in some."""
    return tuple(
        pair
        for pair in combinations(SORT_TRAITS[kind], 2)
        if min(rooms := _venn_rooms(kind, pair)) >= 1
        and sum(min(room, 1 + VENN_EXTRA) for room in rooms) >= SORT_FIGURES
    )


def sort_question(kind: _Kind, form: SortForm, settings: _Settings) -> SortQuestionData:
    """
    Return a sort question about six figures of ``kind``: for a Venn diagram, two traits, a
    figure in each of its four places, half the time a second in the overlap when it has room,
    and the rest outside the overlap where there are figures to spare; for two boxes or a rule
    of the student's own, a trait two to four of the figures have, the rest not.
    """
    if form is SortForm.VENN:
        pair = random.choice(_venn_pairs(kind))
        traits: tuple[Trait, ...] = pair
        rooms = _venn_rooms(kind, pair)
        if random.random() < 0.5:
            traits, rooms = (pair[1], pair[0]), (rooms[0], rooms[2], rooms[1], rooms[3])
        # The overlap holds two figures half the times it has room, else one, so its right
        # list is among the longest choices as often as the shortest (_overlap_choices)
        places = list(range(4))
        if rooms[3] > 1 and random.random() < 0.5:
            places.append(3)
        for _ in range(SORT_FIGURES - len(places)):
            spare = [each for each in range(3) if rooms[each] > places.count(each)]
            places.append(random.choice(spare) if spare else 3)
    else:
        traits = (random.choice(_box_traits(kind)),)
        having = random.choice(SORT_HAVING)
        places = [1] * having + [0] * (SORT_FIGURES - having)
    random.shuffle(places)
    taken: set[_Item] = set()
    figures = tuple(_member(kind, settings, taken, _place_wants(traits, place)) for place in places)
    return SortQuestionData(figures, form, traits, tuple(places), random.randrange(WORDINGS))


# A mistake in choosing the figures in a Venn diagram's overlap: those taken out, those put in
type _OverlapMove = tuple[tuple[int, ...], tuple[int, ...]]


def _overlap_choices(answer: tuple[int, ...]) -> MultipleChoice[Option]:
    """
    Return four lists of the figures in a Venn diagram's overlap to choose from: the right one,
    and two mistakes and both together, each mistake a figure in one circle only put in, an
    overlap figure left out, or one swapped for the other. One mistake at least takes a figure
    out, so the right list isn't the figures every list shares. An overlap of one figure can
    only have one put in and a swap, so the right list is among the two shortest; an overlap
    of more has one left out and a swap, so the right list is among the two longest.
    """
    both = [index for index, place in enumerate(answer) if place == 3]
    one = [index for index, place in enumerate(answer) if place in (1, 2)]
    adds: list[_OverlapMove] = [((), (index,)) for index in one]
    takes: list[_OverlapMove] = [((index,), ()) for index in both if len(both) > 1]
    takes += [((index,), (other,)) for index in both for other in one]
    pairs = [
        (first, second)
        for first, second in combinations((*adds, *takes), 2)
        if first in takes or second in takes
        if not {*first[0], *first[1]} & {*second[0], *second[1]}
    ]
    drops = [move for move in takes if not move[1]]
    balanced = [pair for pair in pairs if (pair[0] in drops) != (pair[1] in drops)]
    balanced = [pair for pair in balanced if pair[0] in takes and pair[1] in takes]
    first, second = random.choice(balanced or pairs)

    def moved(chosen: Iterable[int], *moves: _OverlapMove) -> tuple[int, ...]:
        found = set(chosen)
        for out, into in moves:
            found = (found - set(out)) | set(into)
        return tuple(sorted(found))

    right = tuple(both)
    return multiple_choice(
        (right,), (moved(right, first), moved(right, second), moved(right, first, second))
    )


# --- cut figures


def _cut(settings: _Settings, used: Counter[object]) -> CutQuestionData:
    """
    Return a cut figure question, its form the one used least so far; for which or how many,
    the sides asked about too, a how many question with choices only triangles' or
    quadrilaterals', a which question whose cut misses its count asking about other sides it
    has a count of; for names, the pair of names aimed at, or ``TRIANGLES_SHARE`` of
    the time, a puzzle of triangles but for a square and a parallelogram, as on Quadrilaterals.
    """
    form = _least_used(tuple(CutForm), used, Type.CUT)
    if form is CutForm.NAMES and random.random() < TRIANGLES_SHARE:
        return cut_question(
            form, settings.turned, counts=(2,), names=TRIANGLES_NAMES, only_triangles=True
        )
    if form is CutForm.NAMES:
        names = _least_used(PIECE_PAIRS, used, (Type.CUT, form))
        return cut_question(form, settings.turned, names=names)
    if form is CutForm.HOW_MANY:
        # with choices, only sides whose counts aren't capped, or the right count, 0 or 1 of
        # pentagons or hexagons, would mostly be the smallest choice
        asked = CUT_CHOICE_SIDES if settings.choices else CUT_SIDES
        sides = _least_used(asked, used, (Type.CUT, form))
        return cut_question(form, settings.turned, sides)
    sides = _least_used(CUT_SIDES, used, (Type.CUT, form))
    others = {each: counts for each, counts in WHICH_COUNTS.items() if each != sides}
    return cut_question(form, settings.turned, sides, other_sides=others)


# The sides a how many cut figure question with choices asks about: triangles, quadrilaterals
CUT_CHOICE_SIDES = tuple(each for each in CUT_SIDES if each not in HOW_MANY_MOST)


@cache
def _cut_tile_sides(count: int) -> tuple[int, ...]:
    """Return the sides a tiles sheet's how many cut figure question can ask about when its
    answer is ``count``: those a hand-drawn figure has ``count`` sections with, so a cut that
    misses always has a figure to fall back on."""
    return tuple(
        sides
        for sides in CUT_SIDES
        if any(
            len(sections_with(each, sides)) == count
            for each in (TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX)
        )
    )


# A tiles sheet's how many cut figure questions' answers: 0 to 3, as the hand-drawn figures have
CUT_TILE_COUNTS = tuple(count for count in range(max(CUT_SIDES) + 1) if _cut_tile_sides(count))


def _cut_tile_question(count: int, settings: _Settings) -> CutQuestionData:
    """Return a how many cut figure question whose answer is ``count``, about sides chosen at
    random among those ``_cut_tile_sides`` allows, a cut that misses asking about others."""
    sides = random.choice(_cut_tile_sides(count))
    others = {each: (count,) for each in CUT_SIDES if each != sides}
    return cut_question(
        CutForm.HOW_MANY, settings.turned, sides, counts=(count,), other_sides=others
    )


# --- groups

# The rules a groups question's table takes, by kind of figure: flat figures' as on
# Quadrilaterals; solids' and objects' in a solid's words, with counts of their parts; mixed,
# those flat figures and solids alike have or not
GROUP_TRAITS: dict[_Kind, tuple[Trait, ...]] = {
    Drawn.FLAT: FLAT_GROUP_RULES,
    Drawn.SOLIDS: (
        Trait.NO_VERTICES,
        Trait.PRISM,
        Trait.PYRAMID,
        Trait.TRIANGULAR_FACE,
        Trait.RECTANGULAR_FACE,
        Trait.CIRCULAR_BASE,
        Trait.ONE_BASE,
        Trait.TWO_BASES,
        *_SOLID_COUNTS,
    ),
    MIXED: SORT_TRAITS[MIXED],
}
GROUP_TRAITS[Drawn.OBJECTS] = GROUP_TRAITS[Drawn.SOLIDS]
# The names a groups question's figure may be known by, and no two of its rules may pick out
# the same figures among, by kind of figure: an object is always shown, never named
_GROUP_NAMES: dict[_Kind, tuple[Name, ...]] = {
    Drawn.FLAT: FLAT_GROUP_NAMES,
    Drawn.SOLIDS: SOLID_NAMES,
    Drawn.OBJECTS: OBJECT_SOLID_NAMES,
    MIXED: (*FLAT_GROUP_NAMES, *SOLID_NAMES),
}


def _only(rule: Trait, others: Sequence[Name]) -> bool:
    """Whether no figure called one of ``others`` has ``rule``."""
    return all(named_fit(name, rule) is Fit.NEVER for name in others)


def _mixes(rules: Iterable[Trait]) -> bool:
    """Whether ``rules`` hold one only flat figures can have and one only solids can, so a
    table of them is about both."""
    chosen = set(rules)
    return any(_only(rule, SOLID_NAMES) for rule in chosen) and any(
        _only(rule, FLAT_GROUP_NAMES) for rule in chosen
    )


@cache
def _group_sets(kind: _Kind) -> tuple[tuple[Trait, ...], ...]:
    """Return every set of rules a groups question about ``kind`` can have, no two picking out
    the same figures among its names, as ``rule_sets`` gives them; mixed, each about both flat
    figures and solids (see ``_mixes``)."""
    sets = rule_sets(GROUP_TRAITS[kind], _GROUP_NAMES[kind])
    return tuple(each for each in sets if _mixes(each)) if kind == MIXED else sets


@cache
def _named_group_subjects(kind: _Kind, size: int) -> tuple[tuple[Name, tuple[Trait, ...]], ...]:
    """Return every name a groups question about ``kind`` with ``size`` groups for an answer
    can be about, with a set of rules of which every figure of that name has ``size`` and none
    the rest; none for objects, which are never named."""
    if kind is Drawn.OBJECTS:
        return ()
    rules = GROUP_TRAITS[kind]
    kinds = [(name, {rule: named_fit(name, rule) for rule in rules}) for name in _GROUP_NAMES[kind]]
    return subjects(size, _group_sets(kind), kinds)


@cache
def _drawn_group_subjects(
    kind: _Kind, size: int
) -> tuple[tuple[tuple[Trait, ...], tuple[Trait, ...]], ...]:
    """
    Return every set of rules a groups question about a shown figure of ``kind`` with ``size``
    groups for an answer can have, with the ``size`` of them some figure has beyond argument,
    lacking the rest beyond argument too. Figures are compared by which rules they have, each
    way once, so it's quick for pools of thousands.
    """
    rules = GROUP_TRAITS[kind]
    patterns = {
        tuple(_item_holds(rule, kind, item) for rule in rules)
        for keys in _KINDS[kind].values()
        for key in keys
        for item in _pool(kind, key)
    }
    place = {rule: index for index, rule in enumerate(rules)}
    found = []
    for chosen in _group_sets(kind):
        insides = {
            tuple(rule for rule in chosen if pattern[place[rule]])
            for pattern in patterns
            if all(pattern[place[rule]] is not None for rule in chosen)
        }
        found += [(chosen, inside) for inside in sorted(insides) if len(inside) == size]
    return tuple(found)


def _group_answers(kind: _Kind, drawn: bool) -> tuple[tuple[int, ...], ...]:
    """Return the answers a groups question about ``kind``, its figure shown with ``drawn``,
    else named, can have: those with as many groups as some figure can be put into."""
    find = _drawn_group_subjects if drawn else _named_group_subjects
    return tuple(each for each in GROUP_ANSWERS if find(kind, len(each)))


def groups_question(
    kind: _Kind, groups: tuple[int, ...], drawn: bool, settings: _Settings
) -> GroupsQuestionData:
    """
    Return a groups question about ``kind`` whose answer is ``groups``: three rules with no two
    alike, and a figure that has those groups' rules and lacks the others' beyond argument,
    known by its name, or with ``drawn``, shown. As multiple choice, a shown figure comes with
    three others of other names, beyond argument on every rule, each to have a false statement
    claiming a count of groups from ``claim_sizes``: so each has the groups ``CLAIM_SIZE`` says
    claim that many, where a figure of a name not yet shown can.
    """
    if not drawn:
        name, rules = random.choice(_named_group_subjects(kind, len(groups)))
        return question_about(groups, rules, [named_fit(name, rule) for rule in rules], name)
    rules, inside = random.choice(_drawn_group_subjects(kind, len(groups)))
    fits = [Fit.ALWAYS if rule in inside else Fit.NEVER for rule in rules]
    taken: set[_Item] = set()
    subject = _member(kind, settings, taken, {rule: rule in inside for rule in rules})
    if not settings.choices:
        return question_about(groups, rules, fits, 0, (subject,))
    # each other figure of a name not yet shown, so no two statements are about one name
    shut = {each for item in taken for each in _pool(kind, _key_of(kind, item))}
    others = []
    for size in claim_sizes():
        insides = [
            inside
            for had, claimed in CLAIM_SIZE.items()
            if claimed == size
            for inside in combinations(rules, had)
        ]
        random.shuffle(insides)
        wanted: _Wanted = next(
            (
                want
                for inside in insides
                if _candidates(kind, want := {rule: rule in inside for rule in rules}, shut)
            ),
            dict.fromkeys(rules),
        )
        before = set(shut)
        others.append(_member(kind, settings, shut, wanted))
        shut |= {each for item in shut - before for each in _pool(kind, _key_of(kind, item))}
    figures, (position,) = _placed([subject], others)
    return question_about(groups, rules, fits, position, figures)


def _key_of(kind: _Kind, item: _Item) -> _Key:
    """Return the name or curve of ``kind``'s pools that holds ``item``."""
    return next(key for keys in _KINDS[kind].values() for key in keys if item in _pool(kind, key))


def _claim_names(data: GroupsQuestionData) -> tuple[Name, ...]:
    """Return the names a named groups question's other statements may be about: flat
    figures' or solids', as its subject is, or both when its rules are about both."""
    if _mixes(data.rules):
        return _GROUP_NAMES[MIXED]
    return _GROUP_NAMES[Drawn.SOLIDS if isinstance(data.subject, SolidName) else Drawn.FLAT]


# --- choices


def _response(data: SortingFiguresQuestionData) -> MultipleChoice[Option]:
    """Return lettered choices for ``data``: names, lists, counts, statements, the figures
    themselves, tables or lists of figures, the wrong ones the usual mistakes."""
    match data:
        case NameQuestionData():
            return multiple_choice((data.answer,), _wrong_names(data.answer))
        case ListsQuestionData():
            return multiple_choice((data.answer,), _wrong_lists(data))
        case HowManyQuestionData():
            right = len(data.answer)
            return multiple_choice((right,), _counts_beside(right, len(data.figures)))
        case StatementsQuestionData():
            return MultipleChoice(data.statements, frozenset(data.answer))
        case BothSetsQuestionData():
            return MultipleChoice(data.names, frozenset({data.names.index(data.answer)}))
        case NotKindQuestionData():
            return MultipleChoice(tuple(range(len(data.figures))), frozenset({data.answer}))
        case ObjectsQuestionData():
            return multiple_choice((data.answer,), _wrong_classifications(data))
        case CountPartsQuestionData():
            return multiple_choice((data.answer,), _wrong_part_counts(data))
        case DimensionsQuestionData() if data.form is DimensionsForm.HOW_MANY:
            right = len(data.answer)
            return multiple_choice((right,), _counts_beside(right, len(data.figures)))
        case DimensionsQuestionData():
            return _paired_lists(data.answer, len(data.figures))
        case TableQuestionData():
            return multiple_choice((data.answer,), _wrong_tables(data))
        case ChecksQuestionData():
            return multiple_choice((data.answer,), _wrong_checks(data.answer))
        case SortingRuleQuestionData():
            options = data.options[0]
            return MultipleChoice(options, frozenset({options.index(data.answer[0])}))
        case SortQuestionData() if data.form is SortForm.VENN:
            return _overlap_choices(data.answer)
        case SortQuestionData():
            having = tuple(index for index, place in enumerate(data.answer) if place)
            return _paired_lists(having, len(data.figures))
        case CutQuestionData() if data.form is CutForm.WHICH:
            return section_choices(data)
        case CutQuestionData() if data.form is CutForm.HOW_MANY:
            right = len(data.answer)
            return multiple_choice((right,), _counts_beside(right, len(cut_of(data).sections)))
        case CutQuestionData():
            return piece_name_choices(data)
        case GroupsQuestionData() if data.figures:
            return groups_choices(data, ())
        case GroupsQuestionData():
            return groups_choices(data, _claim_names(data))


def _counts_beside(right: int, shown: int) -> tuple[int, ...]:
    """
    Return three wrong counts beside ``right``: with it, four counts in a row from 0 to
    ``shown``, any row that holds it as likely. With a right count as likely as the rows that
    hold it (``HOW_MANY_COUNTS``), each count in a row is as likely right, so neither its place
    nor an end of the row, 0 or ``shown``, says anything.
    """
    lowest = max(right - WRONG_OPTIONS, 0)
    lowest += random.randrange(min(right, shown - WRONG_OPTIONS) - lowest + 1)
    return tuple(count for count in range(lowest, lowest + WRONG_OPTIONS + 1) if count != right)


def _paired_lists(answer: tuple[int, ...], figures: int) -> MultipleChoice[Option]:
    """
    Return four lists of figures to choose from: ``answer``, a near miss leaving one out or
    adding one, and the figures missing from each, so every figure is in two lists and how
    often a figure comes up says nothing.
    """
    ways = [(index, False) for index in answer if len(answer) > 1] + [
        (index, True) for index in range(figures) if index not in answer
    ]
    index, adds = random.choice(ways)
    near = tuple(sorted({*answer, index} if adds else set(answer) - {index}))

    def rest(chosen: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(each for each in range(figures) if each not in chosen)

    return multiple_choice((answer,), (rest(answer), near, rest(near)))


# --- tiles


def _name_pool(drawn: Iterable[Drawn]) -> list[Name]:
    """Return every name a name question can have showing ``drawn``, each once."""
    return list(dict.fromkeys(name for kind in drawn for name in _NAMES[kind]))


def _count_pools(question_types: Sequence[Type], drawn: frozenset[Drawn]) -> dict[Type, set[int]]:
    """Return the counts each counting type among ``question_types`` can have as its answer."""
    pools: dict[Type, set[int]] = {}
    if Type.HOW_MANY in question_types:
        pools[Type.HOW_MANY] = {each for each in HOW_MANY_COUNTS if _how_many_kinds(each, drawn)}
    if Type.FLAT_OR_SOLID in question_types:
        pools[Type.FLAT_OR_SOLID] = set(HOW_MANY_COUNTS)
    if Type.COUNT_PARTS in question_types:
        counts = set(COUNT_SIDES) if Drawn.FLAT in drawn else set()
        if Drawn.SOLIDS in drawn:
            counts |= {
                part_count(ShownSolid(solids_named(name)[0]), part)
                for name in _COUNTED_SOLIDS
                for part in solid_parts(solids_named(name)[0])
            }
        pools[Type.COUNT_PARTS] = counts
    if Type.CUT in question_types:
        pools[Type.CUT] = set(CUT_TILE_COUNTS)
    return pools


def _group_ways(
    settings: _Settings,
) -> dict[tuple[int, ...], list[tuple[_Kind, bool]]]:
    """Return each answer a groups question can have on this sheet, with the kinds of figure
    and whether it's shown, of each way it can be made."""
    ways: dict[tuple[int, ...], list[tuple[_Kind, bool]]] = {}
    for kind in _sort_kinds(Type.GROUPS, settings):
        for drawn in (False, True):
            for answer in _group_answers(kind, drawn):
                ways.setdefault(answer, []).append((kind, drawn))
    return ways


def count_possible_answers(question_types: Sequence[Type], drawn: Iterable[Drawn]) -> int:
    """Return the most questions of ``question_types`` a self-check tiles sheet showing
    ``drawn`` can have with distinct answers: the names, for name questions, every count the
    counting types can have, and the groups, for groups questions."""
    ticked = frozenset(drawn)
    settings = _Settings(ticked, True, False)
    types = [each for each in question_types if each in TILE_TYPES and can_make(each, ticked)]
    names = len(_name_pool(_drawn(Type.NAME, settings))) if Type.NAME in types else 0
    counts = set().union(*_count_pools(types, ticked).values())
    groups = len(_group_ways(settings)) if Type.GROUPS in types else 0
    return names + len(counts) + groups


def _tiles_sheet(
    count: int, question_types: Sequence[Type], settings: _Settings
) -> list[SortingFiguresQuestion]:
    """
    Make the questions of a self-check tiles sheet, as ``generate_sorting_figures_questions``
    describes for ``distinct_answers``: the slots shared in turn among the ticked types that
    have one answer, each taking an answer not yet used, or the next type's when its own have
    run out. A flat or solid question, or a cut figure question, asks how many.
    """
    types = [each for each in question_types if each in TILE_TYPES]
    if not types:
        raise ValueError("A self-check tiles sheet asks none of these types: none has one answer.")
    possible = count_possible_answers(types, settings.drawn)
    if count > possible:
        raise ValueError(f"These types have {possible} different answers, not {count}.")
    names = _name_pool(_drawn(Type.NAME, settings))
    pools = _count_pools(types, settings.drawn)
    counts = sorted(set().union(*pools.values()))
    group_ways = _group_ways(settings) if Type.GROUPS in types else {}
    groups = list(group_ways)
    random.shuffle(names)
    random.shuffle(counts)
    random.shuffle(groups)
    questions: list[SortingFiguresQuestion] = []
    for slot in range(count):
        start = slot % len(types)
        data: SortingFiguresQuestionData | None = None
        for question_type in (*types[start:], *types[:start]):
            if question_type is Type.NAME and names:
                name = names.pop()
                kind = random.choice(
                    [each for each in _drawn(Type.NAME, settings) if name in _NAMES[each]]
                )
                data = name_question(kind, name, settings)
                break
            if question_type is Type.GROUPS and groups:
                answer_groups = groups.pop()
                sort_kind, shown = random.choice(group_ways[answer_groups])
                data = groups_question(sort_kind, answer_groups, shown, settings)
                break
            fitting = [each for each in counts if each in pools.get(question_type, set())]
            if not fitting:
                continue
            answer = fitting[-1]
            counts.remove(answer)
            if question_type is Type.HOW_MANY:
                kind, trait = random.choice(_how_many_kinds(answer, settings.drawn))
                data = how_many_question(kind, trait, settings, answer)
            elif question_type is Type.FLAT_OR_SOLID:
                solid = random.random() < 0.5
                data = dimensions_question(DimensionsForm.HOW_MANY, solid, settings, answer)
            elif question_type is Type.CUT:
                data = _cut_tile_question(answer, settings)
            else:
                data = _count_parts_for(answer, settings.drawn, settings)
            break
        assert data is not None  # count is at most the answers the types have between them
        questions.append(Question(data, FreeResponse()))
    random.shuffle(questions)
    return questions
