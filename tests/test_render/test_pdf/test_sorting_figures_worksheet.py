"""
Tests for the sorting figures worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built with its response, so every type and
form appears.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/sorting_figures_worksheet_pdf_expecteds.txt``. The text includes every question in its
wording, the word list under the header on each page of a sheet with a name to write, flat
figures, solids and objects in a row or two rows at one scale, the labels under them, the
lettered figures, the groups in their boxes, a both sets question's rules and names to circle,
a list's blanks, a table of objects to fill in, the statements with True and False to circle,
the names to place in a box, a 2-by-2 table or a table of check marks to fill in or four small
ones to choose from, the sentences with phrases to circle, two boxes to sort into, the own rule
line, a Venn diagram, a cut figure's numbered sections, a groups table, the written choices in
rows, the tables to choose from, two single-figure problems side by side and wide ones alone,
the answer lines, the answer bank, the pattern, the answer key with its reasons and the page
breaks. To regenerate sections after an intended change, uncomment the
``write_section`` lines in ``test_pdf_draws_the_expected_text`` and run it (``-k`` selects
cases).
"""

from collections.abc import Sequence

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.drawn_objects import DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.flat import Curve, CurvedShape, Pose, ShownFigure
from core.figures.real_objects import OBJECT_POSES, ShownObject
from core.figures.shapes import figures_named, resting_pose
from core.figures.solid_shapes import solids_named
from core.figures.solid_views import ShownSolid, SolidPose
from core.figures.solids import SolidKind, SolidName
from core.figures.traits import Part, Trait
from core.question import FreeResponse, MultipleChoice, Question
from core.sorting_figures.data import (
    BothSetsQuestionData,
    ChecksQuestionData,
    Classification,
    CountPartsQuestionData,
    DimensionsForm,
    DimensionsQuestionData,
    GroupCount,
    GroupList,
    GroupStatement,
    Heading,
    HowManyQuestionData,
    ListsQuestionData,
    NameQuestionData,
    NotKindQuestionData,
    ObjectsQuestionData,
    RuleForm,
    SortForm,
    SortingFiguresQuestion,
    SortingRuleQuestionData,
    SortQuestionData,
    StatementsForm,
    StatementsQuestionData,
    TableQuestionData,
)
from tests.data import RECTANGLE_SQUARE_CUT
from tests.helpers import GOLDENS, pdf_text, read_sections, render_sorting_figures

EXPECTED = GOLDENS / "sorting_figures_worksheet_pdf_expecteds.txt"


def _turned(name: FigureName, index: int, turn: int = 30, mirrored: bool = False) -> ShownFigure:
    """Return the ``index``th figure called ``name``, turned."""
    return ShownFigure(figures_named(name)[index], Pose(turn, mirrored))


def _standing(name: FigureName, index: int) -> ShownFigure:
    """Return the ``index``th figure called ``name``, standing on a side."""
    figure = figures_named(name)[index]
    return ShownFigure(figure, resting_pose(figure))


def _solid(name: SolidName, index: int = 0) -> ShownSolid:
    """Return the ``index``th solid called ``name`` in the default pose."""
    return ShownSolid(solids_named(name)[index], SolidPose())


def _object(kind: DrawnObject) -> ShownObject:
    """Return an object in its first pose."""
    return ShownObject(kind, OBJECT_POSES[kind][0])


TRIANGLE, SQUARE, RECTANGLE, RHOMBUS, PARALLELOGRAM, TRAPEZOID, QUADRILATERAL = (
    FigureName.TRIANGLE,
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.QUADRILATERAL,
)
PENTAGON, HEXAGON, HEPTAGON, OCTAGON, CIRCLE, OVAL = (
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.HEPTAGON,
    FigureName.OCTAGON,
    FigureName.CIRCLE,
    FigureName.OVAL,
)
CUBE, HEXAGONAL_PRISM, TRIANGULAR_PRISM, SQUARE_PYRAMID, TRIANGULAR_PYRAMID = (
    SolidName.CUBE,
    SolidName.HEXAGONAL_PRISM,
    SolidName.TRIANGULAR_PRISM,
    SolidName.SQUARE_PYRAMID,
    SolidName.TRIANGULAR_PYRAMID,
)
CYLINDER, CONE, SPHERE = SolidName.CYLINDER, SolidName.CONE, SolidName.SPHERE
RECTANGULAR_PRISM = SolidName.RECTANGULAR_PRISM

TRI = _turned(TRIANGLE, 3, 120)
TRI_TWO = _turned(TRIANGLE, 7, 75, True)
EQUILATERAL = _standing(TRIANGLE, 41)  # regular: no triangle on the lattice is
SQ = _turned(SQUARE, 0, 45)
RE = _turned(RECTANGLE, 2)
RH = _turned(RHOMBUS, 1, 90)
TR = _turned(TRAPEZOID, 5, 180)
QU = _turned(QUADRILATERAL, 4, 60)
PENT = _turned(PENTAGON, 0, 0)
HEX = _standing(HEXAGON, 0)
HEPT = _turned(HEPTAGON, 0, 15)
OCT = _turned(OCTAGON, 0, 45)
CIRC = _standing(CIRCLE, 1)
OVL = ShownFigure(CurvedShape(Curve.OVAL, 4))
CRESCENT = ShownFigure(CurvedShape(Curve.CRESCENT, 2), Pose(90))

CUBE_SOLID = _solid(CUBE)
HEX_PRISM = _solid(HEXAGONAL_PRISM)
TRI_PRISM = _solid(TRIANGULAR_PRISM)
SQ_PYRAMID = _solid(SQUARE_PYRAMID)
CYL = _solid(CYLINDER)
CON = _solid(CONE)
SPH = _solid(SPHERE)
RECT_PRISM = _solid(RECTANGULAR_PRISM)
TOOLBOX, CAN, ICE_CREAM, STONE, BALL, ERASER, TENT = (
    _object(DrawnObject.TOOLBOX),
    _object(DrawnObject.CAN),
    _object(DrawnObject.ICE_CREAM_CONE),
    _object(DrawnObject.STONE_PYRAMID),
    _object(DrawnObject.BALL),
    _object(DrawnObject.ERASER),
    _object(DrawnObject.RIDGE_TENT),
)

EIGHT = (TRI, SQ, OVL, TR, PENT, RH, OCT, CRESCENT)
MIXED_FIVE = (SQ, CON, TRI, CUBE_SOLID, CIRC)
MIXED_EIGHT = (SQ, CYL, TRI, CUBE_SOLID, OVL, CON, PENT, SPH)
FOUR_QUADRILATERALS = (SQ, RE, TR, QU)
FOUR_OBJECTS = (
    _object(DrawnObject.TOOLBOX),
    _object(DrawnObject.CAN),
    _object(DrawnObject.ERASER),
    _object(DrawnObject.DRUM),
)

NAME_FLAT = NameQuestionData(QU, QUADRILATERAL, 0)  # none of the five names fit
NAME_OBJECT = NameQuestionData(_object(DrawnObject.CAN), CYLINDER, 1)
NAME_SOLID = NameQuestionData(HEX_PRISM, HEXAGONAL_PRISM, 2)
NAME_STANDING = NameQuestionData(_standing(TRAPEZOID, 5), TRAPEZOID, 1)
PARTS_SOLID = CountPartsQuestionData(CUBE_SOLID, Part.FACES, 6, 1)
PARTS_FLAT = CountPartsQuestionData(HEPT, Part.VERTICES, 7)
LISTS = ListsQuestionData(
    (TRI, SQ, PENT, TRI_TWO, RE),
    (TRIANGLE, QUADRILATERAL, PENTAGON, HEXAGON),  # none of the last
    GroupList((GroupCount(TRIANGLE, 2), GroupCount(QUADRILATERAL, 2), GroupCount(PENTAGON, 1))),
    1,
)
LISTS_SOLIDS = ListsQuestionData(
    (CUBE_SOLID, CON, HEX_PRISM, SQ_PYRAMID, SPH, TRI_PRISM),
    (SolidKind.PRISM, SolidKind.PYRAMID, SolidKind.CYLINDER, SolidKind.CONE, SolidKind.SPHERE),
    GroupList(
        (
            GroupCount(SolidKind.PRISM, 3),
            GroupCount(SolidKind.PYRAMID, 1),
            GroupCount(SolidKind.CONE, 1),
            GroupCount(SolidKind.SPHERE, 1),
        )
    ),
)
HOW_MANY_QUADRILATERALS = HowManyQuestionData(EIGHT, Trait.QUADRILATERAL, (1, 3, 5), 1)
HOW_MANY_POLYGONS = HowManyQuestionData(EIGHT, Trait.POLYGON, (0, 1, 3, 4, 5, 6))
HOW_MANY_NO_VERTICES = HowManyQuestionData(EIGHT, Trait.NO_VERTICES, (2, 7), 2)
HOW_MANY_MORE_SIDES = HowManyQuestionData(EIGHT, Trait.MORE_SIDES, (1, 3, 4, 5, 6))
ALL_STATEMENTS = StatementsQuestionData(
    (FOUR_QUADRILATERALS,),
    StatementsForm.ALL,
    (
        GroupStatement(Trait.QUADRILATERAL),
        GroupStatement(Trait.PARALLELOGRAM),
        GroupStatement(Trait.MORE_SIDES),
        GroupStatement(Trait.PRISM),
    ),
    (0, 2),
)
ALL_CHOICES = StatementsQuestionData(  # one statement true, as multiple choice has
    (FOUR_QUADRILATERALS,),
    StatementsForm.ALL,
    (
        GroupStatement(Trait.PARALLELOGRAM),
        GroupStatement(Trait.QUADRILATERAL),
        GroupStatement(Trait.PRISM),
        GroupStatement(Trait.NO_VERTICES),
    ),
    (1,),
)
GROUPS_STATEMENTS = StatementsQuestionData(
    (
        (
            _object(DrawnObject.BALL),
            _object(DrawnObject.MARBLE),
            _object(DrawnObject.ORANGE),
        ),
        (
            _object(DrawnObject.TOOLBOX),
            _object(DrawnObject.BRICK),
            _object(DrawnObject.NUMBER_CUBE),
        ),
    ),
    StatementsForm.GROUPS,
    (
        GroupStatement(Trait.CURVED_SURFACE, 1),
        GroupStatement(Trait.CURVED_SURFACE, 0),
        GroupStatement(Trait.PRISM, 0),
        GroupStatement(Trait.PYRAMID, 1),
    ),
    (1,),
    1,
)
TWO_STATEMENTS = StatementsQuestionData(
    ((CUBE_SOLID, TRI_PRISM, HEX_PRISM),),
    StatementsForm.TWO,
    (
        GroupStatement(Trait.PYRAMID),
        GroupStatement(Trait.PRISM),
        GroupStatement(Trait.CURVED_SURFACE),
        GroupStatement(Trait.TWO_BASES),
        GroupStatement(Trait.CIRCULAR_BASE),
    ),
    (1, 3),
)
# a triangular prism fits both sets; a cube only the first, a triangular pyramid only the
# second, a sphere neither
BOTH = BothSetsQuestionData(
    "Maria",
    (Trait.PRISM, Trait.TRIANGULAR_FACE),
    (CUBE, TRIANGULAR_PYRAMID, TRIANGULAR_PRISM, SPHERE),
    TRIANGULAR_PRISM,
    1,
)
NOT_PRISM = NotKindQuestionData(
    (CUBE_SOLID, TRI_PRISM, SQ_PYRAMID, HEX_PRISM), SolidKind.PRISM, 2
)  # a cube among the prisms
NOT_PYRAMID = NotKindQuestionData(
    (_solid(TRIANGULAR_PYRAMID), SQ_PYRAMID, CYL, _solid(SolidName.HEXAGONAL_PYRAMID)),
    SolidKind.PYRAMID,
    2,
    1,
)
OBJECTS = ObjectsQuestionData(
    FOUR_OBJECTS,
    Classification(((SolidKind.PRISM, (0, 2)), (SolidKind.CYLINDER, (1, 3)))),
)
WHICH_SOLID = DimensionsQuestionData(MIXED_FIVE, DimensionsForm.WHICH, True, (1, 3))
WHICH_FLAT = DimensionsQuestionData(MIXED_FIVE, DimensionsForm.WHICH, False, (0, 2, 4), 1)
DIMENSIONS_HOW_MANY = DimensionsQuestionData(
    MIXED_EIGHT, DimensionsForm.HOW_MANY, True, (1, 3, 5, 7)
)

CURVED = (Heading(Trait.CURVED_SURFACE), Heading(Trait.CURVED_SURFACE, False))
# the sphere left over: it has no base
TABLE_NAMED = TableQuestionData(
    (SPHERE, CUBE, CYLINDER, SQUARE_PYRAMID, CONE),
    (Heading(Trait.ONE_BASE), Heading(Trait.TWO_BASES)),
    CURVED,
    (4, 3, 2, 1),
)
TABLE_FIGURES = TableQuestionData(
    (SQ, EQUILATERAL, TR, TRI),
    (Heading(Trait.SIDES_3), Heading(Trait.SIDES_4)),
    (Heading(Trait.EQUAL_SIDES), Heading(Trait.EQUAL_SIDES, False)),
    (1, 3, 0, 2),
    1,
)
# the ball left over
TABLE_OBJECTS = TableQuestionData(
    (CAN, TOOLBOX, ICE_CREAM, STONE, BALL),
    (Heading(Trait.TWO_BASES), Heading(Trait.ONE_BASE)),
    CURVED,
    (0, 1, 2, 3),
    1,
)
CHECKS_NAMED = ChecksQuestionData(
    (CUBE, SQUARE_PYRAMID, SPHERE),
    (Trait.PRISM, Trait.PYRAMID),
    ((True, False, False), (False, True, False)),
)
CHECKS_FIGURES = ChecksQuestionData(
    (SQ, TRI, CIRC),
    (Trait.QUADRILATERAL, Trait.NO_VERTICES),
    ((True, False, False), (False, False, True)),
    1,
)
CHECKS_OBJECTS = ChecksQuestionData(
    (TOOLBOX, CAN, STONE),
    (Trait.PRISM, Trait.CURVED_SURFACE),
    ((True, False, False), (False, True, False)),
    2,
)
RULE_ONE = SortingRuleQuestionData(
    ((TRI_PRISM, CUBE_SOLID), (SQ_PYRAMID, CON, SPH)),
    RuleForm.ONE,
    ((Trait.VERTICES_8, Trait.POLYGON_BASE, Trait.CURVED_SURFACE, Trait.PRISM),),
    (Trait.PRISM,),
)
RULE_TWO = SortingRuleQuestionData(
    ((CUBE_SOLID, RECT_PRISM), (SPH, CYL)),
    RuleForm.TWO,
    (
        (Trait.PYRAMID, Trait.CURVED_SURFACE, Trait.PRISM),
        (Trait.RECTANGULAR_FACE, Trait.MORE_VERTICES, Trait.NO_VERTICES),
    ),
    (Trait.PRISM, Trait.NO_VERTICES),
    1,
)
RULE_OBJECTS = SortingRuleQuestionData(
    ((TOOLBOX, TENT), (CAN, BALL, STONE)),
    RuleForm.ONE,
    ((Trait.CURVED_SURFACE, Trait.PYRAMID, Trait.VERTICES_8, Trait.PRISM),),
    (Trait.PRISM,),
    1,
)
# a hexagon among the solids, at one scale with them
RULE_MIXED = SortingRuleQuestionData(
    ((CUBE_SOLID, TRI_PRISM), (SQ_PYRAMID, HEX, CYL)),
    RuleForm.ONE,
    ((Trait.PYRAMID, Trait.VERTICES_6, Trait.CURVED_SURFACE, Trait.PRISM),),
    (Trait.PRISM,),
    2,
)
SORT_BOXES = SortQuestionData(
    (SQ, CIRC, TRI, PENT, QU, HEX), SortForm.BOXES, (Trait.QUADRILATERAL,), (1, 0, 0, 0, 1, 0)
)
# outside, both, outside, no vertices only, outside, circular base only
SORT_VENN = SortQuestionData(
    (TOOLBOX, CAN, STONE, BALL, ERASER, ICE_CREAM),
    SortForm.VENN,
    (Trait.NO_VERTICES, Trait.CIRCULAR_BASE),
    (0, 3, 0, 1, 0, 2),
    1,
)
SORT_OWN = SortQuestionData(
    (CUBE_SOLID, CON, SPH, CYL, SQ_PYRAMID, TRI_PRISM),
    SortForm.OWN,
    (Trait.CURVED_SURFACE,),
    (0, 1, 1, 1, 0, 0),
)
# the 6 by 6 square cut into a 2 by 6 rectangle, a 4 by 4 square and two triangles
CUT_FIGURE = ShownFigure(RECTANGLE_SQUARE_CUT)
CUT_WHICH = CutQuestionData(CUT_FIGURE, CutForm.WHICH, (0, 1))
CUT_HOW_MANY = CutQuestionData(CUT_FIGURE, CutForm.HOW_MANY, (2, 3), 1, 3)
CUT_NAMES = CutQuestionData(CUT_FIGURE, CutForm.NAMES, (0, 1))
GROUPS_NAMED = GroupsQuestionData(
    "Maria", (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.SIDES_3), SQUARE, (0, 1)
)
GROUPS_OBJECT = GroupsQuestionData(  # written, the one object shown
    "Ben", (Trait.NO_VERTICES, Trait.PRISM, Trait.PYRAMID), 0, (0,), (BALL,)
)
GROUPS_FLAT = GroupsQuestionData(  # about Figure X, the triangle
    "Ana", (Trait.SIDES_4, Trait.SIDES_3, Trait.MORE_SIDES), 1, (1,), (SQ, TRI, PENT, HEX), 1
)
GROUPS_OBJECTS = GroupsQuestionData(  # about the ball
    "Ben", (Trait.NO_VERTICES, Trait.PRISM, Trait.PYRAMID), 1, (0,), (CAN, BALL, STONE, TOOLBOX)
)

WRITTEN: list[SortingFiguresQuestion] = [
    Question(data, FreeResponse())
    for data in (
        NAME_FLAT,  # two single-figure problems side by side
        NAME_OBJECT,  # the word list has every flat figure's name and every solid's
        NAME_SOLID,
        PARTS_SOLID,  # the key: "6 (a cube has 6 faces)"
        LISTS,  # a blank for each group, one for none
        HOW_MANY_QUADRILATERALS,
        ALL_STATEMENTS,  # True and False to circle beside each
        GROUPS_STATEMENTS,  # Group X and Group Y in boxes
        BOTH,  # both sets' rules, the names to circle
        NOT_PRISM,  # a cube among the prisms: the key says it is one
        OBJECTS,  # a table to fill in
        PARTS_FLAT,  # alone, between wide problems
        WHICH_SOLID,  # Figure V to Z
        DIMENSIONS_HOW_MANY,
    )
]

CHOICES: list[SortingFiguresQuestion] = [
    Question(
        NAME_FLAT,
        MultipleChoice(
            (TRAPEZOID, PARALLELOGRAM, QUADRILATERAL, FigureName.PENTAGON), frozenset({2})
        ),
    ),
    Question(NAME_OBJECT, MultipleChoice((CONE, CYLINDER, SPHERE, CUBE), frozenset({1}))),
    Question(
        LISTS,
        MultipleChoice(
            (
                GroupList(
                    (GroupCount(TRIANGLE, 1), GroupCount(QUADRILATERAL, 3), GroupCount(PENTAGON, 1))
                ),
                LISTS.answer,
                GroupList((GroupCount(TRIANGLE, 2), GroupCount(PENTAGON, 3))),
                GroupList((GroupCount(QUADRILATERAL, 4), GroupCount(PENTAGON, 1))),
            ),
            frozenset({1}),
        ),
    ),
    Question(HOW_MANY_QUADRILATERALS, MultipleChoice((2, 3, 4, 5), frozenset({1}))),
    Question(ALL_CHOICES, MultipleChoice(ALL_CHOICES.statements, frozenset({1}))),
    Question(TWO_STATEMENTS, MultipleChoice(TWO_STATEMENTS.statements, frozenset({1, 3}))),
    Question(
        GROUPS_STATEMENTS,
        MultipleChoice(GROUPS_STATEMENTS.statements, frozenset({1})),
    ),
    Question(BOTH, MultipleChoice(BOTH.names, frozenset({2}))),
    Question(NOT_PRISM, MultipleChoice((0, 1, 2, 3), frozenset({2}))),
    Question(NOT_PYRAMID, MultipleChoice((0, 1, 2, 3), frozenset({2}))),
    Question(
        OBJECTS,
        MultipleChoice(
            (
                Classification(((SolidKind.PRISM, (0, 3)), (SolidKind.CYLINDER, (1, 2)))),
                OBJECTS.answer,
                Classification(((SolidKind.CYLINDER, (0, 2)), (SolidKind.PRISM, (1, 3)))),
                Classification(((SolidKind.CYLINDER, (0, 3)), (SolidKind.PRISM, (1, 2)))),
            ),
            frozenset({1}),
        ),
    ),
    Question(PARTS_SOLID, MultipleChoice((5, 6, 8, 12), frozenset({1}))),
    Question(PARTS_FLAT, MultipleChoice((6, 7, 8, 9), frozenset({1}))),
    Question(
        WHICH_SOLID,
        MultipleChoice(((0, 2, 4), (1, 3), (1, 2, 3), (0, 2, 3, 4)), frozenset({1})),
    ),
    Question(DIMENSIONS_HOW_MANY, MultipleChoice((3, 4, 5, 6), frozenset({1}))),
]

LAYOUTS_WRITTEN: list[SortingFiguresQuestion] = [
    Question(data, FreeResponse())
    for data in (
        TABLE_NAMED,  # the names in a box above the table; the key says the sphere is not used
        TABLE_FIGURES,
        TABLE_OBJECTS,  # the objects' labels in the key
        CHECKS_NAMED,
        CHECKS_FIGURES,  # drawn check marks in the key
        CHECKS_OBJECTS,
        RULE_ONE,  # Set A and Set B, a sentence with four phrases to circle
        RULE_TWO,  # Group A and Group B, two sentences with three phrases each
        RULE_OBJECTS,
        RULE_MIXED,
        SORT_BOXES,  # two labelled boxes
        SORT_VENN,
        SORT_OWN,  # a rule line in each box; the key's example
    )
]

LAYOUTS_CHOICES: list[SortingFiguresQuestion] = [
    Question(
        TABLE_NAMED,
        MultipleChoice(((4, 3, 2, 1), (0, 3, 2, 1), (3, 4, 2, 1), (3, 0, 2, 1)), frozenset({0})),
    ),
    Question(
        TABLE_FIGURES,
        MultipleChoice(((3, 1, 0, 2), (0, 3, 1, 2), (1, 3, 0, 2), (0, 1, 3, 2)), frozenset({2})),
    ),
    Question(
        CHECKS_NAMED,
        MultipleChoice(
            (
                ((True, False, True), (False, True, False)),
                ((True, False, False), (True, False, True)),
                ((True, False, True), (True, False, True)),
                CHECKS_NAMED.answer,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        CHECKS_FIGURES,
        MultipleChoice(
            (
                ((True, True, False), (False, False, True)),
                CHECKS_FIGURES.answer,
                ((True, False, False), (True, True, False)),
                ((True, True, False), (True, True, False)),
            ),
            frozenset({1}),
        ),
    ),
    Question(RULE_ONE, MultipleChoice(RULE_ONE.options[0], frozenset({3}))),
    Question(RULE_OBJECTS, MultipleChoice(RULE_OBJECTS.options[0], frozenset({3}))),
    Question(
        SORT_BOXES,
        MultipleChoice(((1, 2, 3, 5), (0, 4), (0, 3), (1, 2, 4, 5)), frozenset({1})),
    ),
    Question(SORT_VENN, MultipleChoice(((1, 3), (3,), (1,), (3, 5)), frozenset({2}))),
]

CUT_GROUPS_WRITTEN: list[SortingFiguresQuestion] = [
    Question(data, FreeResponse())
    for data in (
        CUT_WHICH,
        CUT_HOW_MANY,
        CUT_NAMES,  # a long answer line; the word list has the flat figures' names
        GROUPS_NAMED,  # the groups table, no figure
        GROUPS_OBJECT,
    )
]

CUT_GROUPS_CHOICES: list[SortingFiguresQuestion] = [
    Question(
        CUT_WHICH,
        MultipleChoice(
            (Sections((0, 1)), Sections((1, 2)), Sections((0, 2)), Sections((2, 3))),
            frozenset({0}),
        ),
    ),
    Question(CUT_HOW_MANY, MultipleChoice((1, 2, 3, 4), frozenset({1}))),
    Question(
        CUT_NAMES,
        MultipleChoice(
            (
                PieceNames((SQUARE, SQUARE)),
                PieceNames((SQUARE, RECTANGLE)),
                PieceNames((RECTANGLE, RECTANGLE)),
                PieceNames((RECTANGLE, TRAPEZOID)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        GROUPS_NAMED,
        MultipleChoice(
            (
                GroupClaim(RECTANGLE, (0, 1)),
                GroupClaim(SQUARE, (0, 1)),
                GroupClaim(PENTAGON, (0, 2)),
                GroupClaim(TRIANGLE, (0, 1, 2)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        GROUPS_FLAT,
        MultipleChoice(
            (
                GroupClaim(0, (0, 1)),
                GroupClaim(1, (1,)),
                GroupClaim(2, (1, 2)),
                GroupClaim(3, (0, 2)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        GROUPS_OBJECTS,
        MultipleChoice(
            (
                GroupClaim(0, (0, 1)),
                GroupClaim(1, (0,)),
                GroupClaim(2, (0, 2)),
                GroupClaim(3, (0, 1)),
            ),
            frozenset({1}),
        ),
    ),
]

# twelve different answers: the names triangle, cylinder, hexagonal prism and oval, and the counts
# 3, 7, 6, 1, 2, 8, 5 and 12
TILES: list[SortingFiguresQuestion] = [
    Question(data, FreeResponse())
    for data in (
        NameQuestionData(TRI, TRIANGLE),
        HOW_MANY_QUADRILATERALS,
        PARTS_FLAT,
        NAME_OBJECT,
        HOW_MANY_POLYGONS,
        CountPartsQuestionData(CON, Part.VERTICES, 1),
        NAME_SOLID,
        HOW_MANY_NO_VERTICES,
        CountPartsQuestionData(CUBE_SOLID, Part.VERTICES, 8, 2),
        NameQuestionData(OVL, OVAL, 1),
        HOW_MANY_MORE_SIDES,
        CountPartsQuestionData(CUBE_SOLID, Part.EDGES, 12, 2),
    )
]


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key", "word_list", "title", "label"),
    [
        ("written", WRITTEN, None, True, True, "Sorting Shapes and Solids", "Sheet A"),
        ("choices", CHOICES, None, True, True, "Sorting Shapes and Solids", "Sheet A"),
        (
            "layouts_written",
            LAYOUTS_WRITTEN,
            None,
            True,
            True,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        (
            "layouts_choices",
            LAYOUTS_CHOICES,
            None,
            True,
            True,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        (
            "cut_groups_written",
            CUT_GROUPS_WRITTEN,
            None,
            True,
            True,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        (
            "cut_groups_choices",
            CUT_GROUPS_CHOICES,
            None,
            True,
            True,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        # a written name question without the word list
        (
            "no_word_list",
            [Question(NAME_FLAT, FreeResponse()), Question(NAME_STANDING, FreeResponse())],
            None,
            False,
            False,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        (
            "tiles",
            TILES,
            (7, 9, 10, 6, 4, 8, 0, 3, 11, 1, 5, 2),
            True,
            True,
            "Sorting Shapes and Solids",
            "Sheet A",
        ),
        ("other_title_and_label", WRITTEN[:1], None, False, True, "Shapes", "Day 2"),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[SortingFiguresQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
    word_list: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``sorting_figures_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, its figures, labels, groups, rules and
    choices, its answer line, blanks or table, the word list, the rows of problems and their
    page breaks, the answer bank and pattern, the answer key, and the title and label.
    """
    actual = pdf_text(
        render_sorting_figures(questions, slot_of, answer_key, title, label, word_list=word_list)
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)

    assert actual == read_sections(EXPECTED).get(case_name)
