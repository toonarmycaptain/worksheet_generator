"""
Tests for what a sorting figures question shows: its wording, the labels under its figures, its
groups' boxes, a set's rules, statements, names to circle, a list's blanks, tables of objects'
groups, 2-by-2 and checks tables, sorting rule sentences, sort boxes and Venn diagrams, its
written choices, the answer key's entry, the word list and its tile question.
"""

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.drawn_objects import DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.flat import Curve, Pose, ShownFigure
from core.figures.real_objects import OBJECT_POSES, ShownObject
from core.figures.shapes import CURVED_SHAPES, figures_named
from core.figures.solid_shapes import solids_named
from core.figures.solid_views import ShownSolid, SolidPose
from core.figures.solids import SolidKind, SolidName
from core.figures.traits import Part, Shown, Trait
from core.self_check_tiles import TileQuestion
from core.sorting_figures.data import (
    BothSetsQuestionData,
    ChecksQuestionData,
    Classification,
    CountPartsQuestionData,
    DimensionsForm,
    DimensionsQuestionData,
    Group,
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
    SortingFiguresQuestionData,
    SortingRuleQuestionData,
    SortQuestionData,
    StatementsForm,
    StatementsQuestionData,
    TableQuestionData,
)
from core.sorting_figures.representation import (
    CHECK_MARK,
    answer_line,
    choice_text,
    choices_are_grids,
    choices_are_tables,
    classification_rows,
    figure_letters,
    figures,
    figures_are_choices,
    grid,
    group_labels,
    groups,
    heading_text,
    item_words,
    labels,
    list_blanks,
    object_label,
    objects_table,
    own_rule,
    question,
    rule_sentences,
    set_rules,
    solution,
    sort_boxes,
    sorting_figures_tile_question,
    statements,
    tile_answer,
    trait_text,
    uses_word_list,
    venn_labels,
    word_list,
    words_to_circle,
)
from tests.data import RECTANGLE_SQUARE_CUT


def _figure(name: FigureName) -> ShownFigure:
    """Return the first figure called ``name``, unturned."""
    return ShownFigure(figures_named(name)[0], Pose(0, False))


def _solid(name: SolidName) -> ShownSolid:
    """Return the first solid called ``name``, standing."""
    return ShownSolid(solids_named(name)[0], SolidPose())


def _object(kind: DrawnObject) -> ShownObject:
    """Return ``kind`` in its first position."""
    return ShownObject(kind, OBJECT_POSES[kind][0])


def _list(*counts: tuple[Group | SolidName, int]) -> GroupList:
    """Return a list of groups with their counts, in the order given."""
    return GroupList(tuple(GroupCount(group, count) for group, count in counts))


SQUARE = _figure(FigureName.SQUARE)
OTHER = _figure(FigureName.QUADRILATERAL)
TRIANGLE = _figure(FigureName.TRIANGLE)
PENTAGON = _figure(FigureName.PENTAGON)
HEXAGON = _figure(FigureName.HEXAGON)
CIRCLE = ShownFigure(next(each for each in CURVED_SHAPES if each.curve is Curve.CIRCLE))
CUBE = _solid(SolidName.CUBE)
TRIANGULAR_PRISM = _solid(SolidName.TRIANGULAR_PRISM)
RECTANGULAR_PRISM = _solid(SolidName.RECTANGULAR_PRISM)
OCTAGONAL_PRISM = _solid(SolidName.OCTAGONAL_PRISM)
SQUARE_PYRAMID = _solid(SolidName.SQUARE_PYRAMID)
TRIANGULAR_PYRAMID = _solid(SolidName.TRIANGULAR_PYRAMID)
HEXAGONAL_PYRAMID = _solid(SolidName.HEXAGONAL_PYRAMID)
CYLINDER = _solid(SolidName.CYLINDER)
CONE = _solid(SolidName.CONE)
SPHERE = _solid(SolidName.SPHERE)
NUMBER_CUBE = _object(DrawnObject.NUMBER_CUBE)
ICE_CREAM_CONE = _object(DrawnObject.ICE_CREAM_CONE)
STONE_PYRAMID = _object(DrawnObject.STONE_PYRAMID)
CAN = _object(DrawnObject.CAN)
CANDLE = _object(DrawnObject.CANDLE)
ERASER = _object(DrawnObject.ERASER)
TOOLBOX = _object(DrawnObject.TOOLBOX)
BALL = _object(DrawnObject.BALL)
RIDGE_TENT = _object(DrawnObject.RIDGE_TENT)

NAME_FLAT = NameQuestionData(OTHER, FigureName.QUADRILATERAL, 0)
NAME_SOLID = NameQuestionData(CUBE, SolidName.CUBE, 0)
NAME_OBJECT = NameQuestionData(NUMBER_CUBE, SolidName.CUBE, 0)
LISTS_FLAT = ListsQuestionData(
    (SQUARE, TRIANGLE, OTHER, PENTAGON, SQUARE),
    (FigureName.TRIANGLE, FigureName.QUADRILATERAL, FigureName.PENTAGON, FigureName.HEXAGON),
    _list((FigureName.TRIANGLE, 1), (FigureName.QUADRILATERAL, 3), (FigureName.PENTAGON, 1)),
    0,
)
LISTS_OBJECTS = ListsQuestionData(
    (CAN, ERASER, STONE_PYRAMID),
    (SolidKind.PRISM, SolidKind.PYRAMID, SolidKind.CYLINDER, SolidKind.SPHERE),
    _list((SolidKind.PRISM, 1), (SolidKind.PYRAMID, 1), (SolidKind.CYLINDER, 1)),
    1,
)
HOW_MANY_FLAT = HowManyQuestionData((SQUARE, CIRCLE), Trait.MORE_SIDES, (0,), 1)
HOW_MANY_OBJECTS = HowManyQuestionData((ERASER, CAN, BALL), Trait.PRISM, (0,), 0)
# every figure a square and a rhombus: equal side lengths, not prisms; a cross word false
STATEMENTS_FLAT = StatementsQuestionData(
    ((SQUARE, SQUARE),),
    StatementsForm.ALL,
    (
        GroupStatement(Trait.EQUAL_SIDES),
        GroupStatement(Trait.PRISM),
        GroupStatement(Trait.QUADRILATERAL),
        GroupStatement(Trait.NO_VERTICES),
    ),
    (0, 2),
    0,
)
STATEMENTS_SOLIDS = StatementsQuestionData(
    ((CUBE, CYLINDER),),
    StatementsForm.TWO,
    (
        GroupStatement(Trait.PRISM),
        GroupStatement(Trait.CURVED_SURFACE),
        GroupStatement(Trait.TWO_BASES),
        GroupStatement(Trait.POLYGON),
        GroupStatement(Trait.CONE),
    ),
    (0, 2),
    0,
)
STATEMENTS_GROUPS = StatementsQuestionData(
    ((ERASER, TOOLBOX), (CAN, BALL)),
    StatementsForm.GROUPS,
    (
        GroupStatement(Trait.PRISM, 0),
        GroupStatement(Trait.CURVED_SURFACE, 1),
        GroupStatement(Trait.CONE, 1),
        GroupStatement(Trait.CURVED_SURFACE, 0),
    ),
    (0,),
    1,
)
BOTH_SETS = BothSetsQuestionData(
    "Ana",
    (Trait.TRIANGULAR_FACE, Trait.PRISM),
    (SolidName.CUBE, SolidName.TRIANGULAR_PYRAMID, SolidName.TRIANGULAR_PRISM, SolidName.SPHERE),
    SolidName.TRIANGULAR_PRISM,
    0,
)
NOT_PRISM = NotKindQuestionData(
    (CUBE, TRIANGULAR_PRISM, CONE, RECTANGULAR_PRISM), SolidKind.PRISM, 2, 0
)
NOT_PYRAMID = NotKindQuestionData(
    (SQUARE_PYRAMID, TRIANGULAR_PYRAMID, CYLINDER, HEXAGONAL_PYRAMID), SolidKind.PYRAMID, 2, 1
)
OBJECTS = ObjectsQuestionData(
    (ERASER, CAN, TOOLBOX, CANDLE),
    Classification(((SolidKind.PRISM, (0, 2)), (SolidKind.CYLINDER, (1, 3)))),
    1,
)
COUNT_SIDES = CountPartsQuestionData(SQUARE, Part.SIDES, 4, 2)
COUNT_EDGES = CountPartsQuestionData(OCTAGONAL_PRISM, Part.EDGES, 24, 1)
HOW_MANY_SOLID = DimensionsQuestionData(
    (SQUARE, CUBE, CIRCLE, CONE, TRIANGLE, SPHERE, PENTAGON, CYLINDER),
    DimensionsForm.HOW_MANY,
    True,
    (1, 3, 5, 7),
    1,
)
WHICH_FLAT = DimensionsQuestionData(
    (SQUARE, CUBE, CIRCLE, CONE, TRIANGLE), DimensionsForm.WHICH, False, (0, 2, 4), 0
)
BASES = (Heading(Trait.ONE_BASE), Heading(Trait.TWO_BASES))
CURVED = (Heading(Trait.CURVED_SURFACE), Heading(Trait.CURVED_SURFACE, False))
# names, the sphere left over: neither 1 base nor 2
TABLE_NAMED = TableQuestionData(
    (
        SolidName.SPHERE,
        SolidName.CUBE,
        SolidName.CYLINDER,
        SolidName.SQUARE_PYRAMID,
        SolidName.CONE,
    ),
    BASES,
    CURVED,
    (4, 3, 2, 1),
    0,
)
TABLE_FIGURES = TableQuestionData(
    (SQUARE, TRIANGLE, OTHER, PENTAGON),
    (Heading(Trait.SIDES_3), Heading(Trait.SIDES_4)),
    (Heading(Trait.EQUAL_SIDES), Heading(Trait.EQUAL_SIDES, False)),
    (1, 3, 0, 2),
    1,
)
# the ball left over
TABLE_OBJECTS = TableQuestionData(
    (CAN, TOOLBOX, ICE_CREAM_CONE, STONE_PYRAMID, BALL),
    (Heading(Trait.TWO_BASES), Heading(Trait.ONE_BASE)),
    CURVED,
    (0, 1, 2, 3),
    1,
)
CHECKS_NAMED = ChecksQuestionData(
    (SolidName.CUBE, SolidName.SQUARE_PYRAMID, SolidName.SPHERE),
    (Trait.PRISM, Trait.PYRAMID),
    ((True, False, False), (False, True, False)),
    0,
)
CHECKS_FIGURES = ChecksQuestionData(
    (SQUARE, TRIANGLE, CIRCLE),
    (Trait.QUADRILATERAL, Trait.NO_VERTICES),
    ((True, False, False), (False, False, True)),
    1,
)
CHECKS_OBJECTS = ChecksQuestionData(
    (TOOLBOX, CAN, STONE_PYRAMID),
    (Trait.PRISM, Trait.CURVED_SURFACE),
    ((True, False, False), (False, True, False)),
    0,
)
RULE_ONE = SortingRuleQuestionData(
    ((TRIANGULAR_PRISM, CUBE), (SQUARE_PYRAMID, CONE, SPHERE)),
    RuleForm.ONE,
    ((Trait.PYRAMID, Trait.POLYGON_BASE, Trait.VERTICES_5, Trait.PRISM),),
    (Trait.PRISM,),
    0,
)
RULE_TWO = SortingRuleQuestionData(
    ((CUBE, RECTANGULAR_PRISM), (SPHERE, CYLINDER)),
    RuleForm.TWO,
    (
        (Trait.QUADRILATERAL, Trait.CURVED_SURFACE, Trait.PRISM),
        (Trait.RECTANGULAR_FACE, Trait.MORE_VERTICES, Trait.NO_VERTICES),
    ),
    (Trait.PRISM, Trait.NO_VERTICES),
    1,
)
RULE_OBJECTS = SortingRuleQuestionData(
    ((TOOLBOX, RIDGE_TENT), (CAN, BALL, STONE_PYRAMID)),
    RuleForm.ONE,
    ((Trait.CURVED_SURFACE, Trait.PRISM, Trait.VERTICES_8, Trait.PYRAMID),),
    (Trait.PRISM,),
    1,
)
SORT_BOXES = SortQuestionData(
    (SQUARE, CIRCLE, TRIANGLE, PENTAGON, OTHER, HEXAGON),
    SortForm.BOXES,
    (Trait.QUADRILATERAL,),
    (1, 0, 0, 0, 1, 0),
    0,
)
# outside, both, outside, no vertices only, outside, circular base only
SORT_VENN = SortQuestionData(
    (TOOLBOX, CAN, STONE_PYRAMID, BALL, ERASER, ICE_CREAM_CONE),
    SortForm.VENN,
    (Trait.NO_VERTICES, Trait.CIRCULAR_BASE),
    (0, 3, 0, 1, 0, 2),
    1,
)
SORT_OWN = SortQuestionData(
    (CUBE, CONE, SPHERE, CYLINDER, SQUARE_PYRAMID, TRIANGULAR_PRISM),
    SortForm.OWN,
    (Trait.CURVED_SURFACE,),
    (0, 1, 1, 1, 0, 0),
    0,
)
# the 6 by 6 square cut into a rectangle, a square and two triangles: sections 1 to 4
RECTANGLE_SQUARE = ShownFigure(RECTANGLE_SQUARE_CUT)
CUT_WHICH = CutQuestionData(RECTANGLE_SQUARE, CutForm.WHICH, (0, 1), 0)
CUT_HOW_MANY = CutQuestionData(RECTANGLE_SQUARE, CutForm.HOW_MANY, (2, 3), 1, 3)
CUT_NAMES = CutQuestionData(RECTANGLE_SQUARE, CutForm.NAMES, (0, 1), 0)
GROUPS_NAMED = GroupsQuestionData(
    "Maria", (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.SIDES_3), FigureName.SQUARE, (0, 1)
)
# multiple choice about Figure X, the triangle
GROUPS_FLAT = GroupsQuestionData(
    "Ana",
    (Trait.SIDES_4, Trait.SIDES_3, Trait.MORE_SIDES),
    1,
    (1,),
    (SQUARE, TRIANGLE, PENTAGON, HEXAGON),
    1,
)
# written, about the one object shown
GROUPS_OBJECT = GroupsQuestionData(
    "Ben", (Trait.NO_VERTICES, Trait.PRISM, Trait.PYRAMID), 0, (0,), (BALL,)
)
# multiple choice about the ball
GROUPS_OBJECTS = GroupsQuestionData(
    "Ben",
    (Trait.NO_VERTICES, Trait.PRISM, Trait.PYRAMID),
    1,
    (0,),
    (CAN, BALL, STONE_PYRAMID, TOOLBOX),
)


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "expected"),
    [
        (NAME_FLAT, False, False, "Write the name that best describes this figure."),
        (
            NameQuestionData(SQUARE, FigureName.SQUARE, 1),
            True,
            False,
            "What is the best name for this figure?",
        ),
        # a tile asks as a choice does, wordings counted round
        (
            NameQuestionData(SQUARE, FigureName.SQUARE, 3),
            False,
            True,
            "Which name best describes this figure?",
        ),
        (NAME_OBJECT, False, False, "Write the name that best describes the shape of this dice."),
        (
            NameQuestionData(ICE_CREAM_CONE, SolidName.CONE, 2),
            True,
            False,
            "Which figure has the same shape as the ice cream?",
        ),
        (
            NameQuestionData(ICE_CREAM_CONE, SolidName.CONE, 1),
            False,
            True,
            "What is the best name for the shape of the ice cream?",
        ),
        (
            LISTS_FLAT,
            True,
            False,
            "The figures shown can be sorted into groups. Which list shows a correct way to group "
            "the figures?",
        ),
        (
            LISTS_OBJECTS,
            False,
            False,
            "Sort these objects into groups. Write the number in each group. Some groups may "
            "have 0.",
        ),
        (
            HOW_MANY_FLAT,
            False,
            False,
            "2 figures are shown. How many of them are polygons with more than 3 sides?",
        ),
        (HOW_MANY_OBJECTS, True, False, "How many of the objects are shaped like prisms?"),
        (
            HowManyQuestionData((ERASER, CAN, BALL), Trait.CURVED_SURFACE, (1, 2), 2),
            False,
            True,
            "How many of these objects have a curved surface?",
        ),
        (
            STATEMENTS_FLAT,
            False,
            False,
            "A group of figures is shown. Circle True or False for each statement.",
        ),
        (
            StatementsQuestionData(
                ((SQUARE, SQUARE),), StatementsForm.ALL, STATEMENTS_FLAT.statements, (0,), 1
            ),
            True,
            False,
            "Which statement is true about every one of these figures?",
        ),
        (
            STATEMENTS_SOLIDS,
            True,
            False,
            "A group of figures is shown. Which statements appear to be true about the group of "
            "figures? Circle the TWO correct answers.",
        ),
        (
            StatementsQuestionData(
                ((ERASER, TOOLBOX),), StatementsForm.TWO, STATEMENTS_SOLIDS.statements, (0, 2), 1
            ),
            True,
            False,
            "Which TWO statements are true about all of these objects? Circle the TWO correct "
            "answers.",
        ),
        (
            StatementsQuestionData(
                ((CUBE, CUBE),), StatementsForm.TWO, STATEMENTS_SOLIDS.statements, (0, 2), 1
            ),
            False,
            False,
            "Is each statement about these figures true or false? Circle one.",
        ),
        (
            STATEMENTS_GROUPS,
            True,
            False,
            "The objects shown are sorted into Group X and Group Y. Which statement is true?",
        ),
        (
            StatementsQuestionData(
                ((CUBE,), (CONE,)), StatementsForm.GROUPS, STATEMENTS_GROUPS.statements, (0,), 0
            ),
            True,
            False,
            "Some figures are sorted into two groups. Which statement about the figures is true?",
        ),
        (
            STATEMENTS_GROUPS,
            False,
            False,
            "The objects shown are sorted into Group X and Group Y. Is each statement true or "
            "false? Circle one.",
        ),
        (
            BOTH_SETS,
            True,
            False,
            "Ana sorts three-dimensional figures into two sets as described. Which figure can Ana "
            "sort into both Set 1 and Set 2?",
        ),
        (
            BothSetsQuestionData(
                "Ana", BOTH_SETS.rules, BOTH_SETS.names, SolidName.TRIANGULAR_PRISM, 1
            ),
            False,
            False,
            "Ana puts three-dimensional figures into two sets by their attributes. Circle the "
            "figure Ana could put into both sets.",
        ),
        (NOT_PRISM, False, False, "Circle the figure that is NOT a prism."),
        (NOT_PYRAMID, True, False, "Which figure CANNOT be classified as a pyramid?"),
        (
            NOT_PYRAMID,
            False,
            False,
            "One of these figures CANNOT be classified as a pyramid. Circle it.",
        ),
        (
            OBJECTS,
            False,
            False,
            "Sort these objects into groups by their shape. Write each object's group: prism, "
            "cylinder, cone, or sphere.",
        ),
        (
            ObjectsQuestionData(OBJECTS.objects, OBJECTS.answer, 0),
            True,
            False,
            "The objects shown can be classified into groups based on their shape. Which table "
            "best represents the classifications for these objects?",
        ),
        # a flat figure is never called by its name, which says how many sides it has
        (COUNT_SIDES, False, False, "How many sides does this figure have?"),
        (COUNT_EDGES, False, True, "How many edges does this octagonal prism have?"),
        (
            CountPartsQuestionData(OCTAGONAL_PRISM, Part.FACES, 10, 2),
            False,
            False,
            "This figure is an octagonal prism. How many faces does it have?",
        ),
        (
            CountPartsQuestionData(CONE, Part.CURVED_SURFACES, 1, 5),
            True,
            False,
            "This figure is a cone. How many curved surfaces does it have?",
        ),
        (
            CountPartsQuestionData(CUBE, Part.VERTICES, 8, 0),
            False,
            False,
            "How many vertices does this figure have?",
        ),
        (
            HOW_MANY_SOLID,
            False,
            False,
            "A group of figures is shown. How many of the figures are three-dimensional?",
        ),
        (
            DimensionsQuestionData(
                HOW_MANY_SOLID.figures, DimensionsForm.HOW_MANY, False, (0, 2, 4, 6), 0
            ),
            False,
            True,
            "How many of these figures are two-dimensional?",
        ),
        (WHICH_FLAT, True, False, "Which figures are two-dimensional?"),
        (
            DimensionsQuestionData(WHICH_FLAT.figures, DimensionsForm.WHICH, True, (1, 3), 1),
            False,
            False,
            "Circle every figure in the group that is three-dimensional.",
        ),
        # an item left over
        (
            TABLE_NAMED,
            False,
            False,
            "Sort the figures into groups by their attributes. Write each name in the correct box."
            " Not every name is used.",
        ),
        (
            TABLE_NAMED,
            True,
            False,
            "Sort the figures into groups by their attributes. Which table shows each figure in "
            "the correct box?",
        ),
        (
            TABLE_FIGURES,
            False,
            False,
            "Write each letter in the box of the table where it belongs.",
        ),
        (
            TABLE_OBJECTS,
            True,
            False,
            "Which table sorts the objects correctly by their attributes?",
        ),
        (
            CHECKS_NAMED,
            False,
            False,
            "Put a check mark in each box where the figure has the attribute.",
        ),
        (
            CHECKS_FIGURES,
            False,
            False,
            "Complete the table. Put a check mark for each attribute the figure has.",
        ),
        (
            CHECKS_OBJECTS,
            True,
            False,
            "A table shows the attributes of some objects, with a check mark for each attribute an "
            "object has. Which table is correct?",
        ),
        (
            RULE_ONE,
            False,
            False,
            "The figures in Set A have an attribute that the figures in Set B do not have. Circle "
            "the words that complete the sentence.",
        ),
        (
            RULE_TWO,
            False,
            False,
            "How were the figures sorted? Circle the words that complete each sentence.",
        ),
        (
            RULE_OBJECTS,
            True,
            False,
            "The objects are sorted into two sets. Which describes all the objects in Set A and "
            "none of the objects in Set B?",
        ),
        (SORT_BOXES, True, False, "Which figures are quadrilaterals?"),
        (SORT_BOXES, False, False, "Sort the figures. Write each letter in the correct box."),
        (
            SORT_VENN,
            False,
            False,
            "Write the name of each object in the Venn diagram. Some go outside both circles.",
        ),
        (SORT_VENN, True, False, "Which objects belong in both circles of the Venn diagram?"),
        (
            SORT_OWN,
            False,
            False,
            "Sort the figures into two groups by an attribute. Write the rule for each group and "
            "the letters of its figures.",
        ),
        # a cut figure's sections, each form
        (
            CUT_WHICH,
            False,
            False,
            "A figure is divided into 4 sections, as shown. Write the numbers of the 2 sections "
            "that are quadrilaterals.",
        ),
        (
            CUT_WHICH,
            True,
            False,
            "A figure is divided into 4 sections, as shown. Which 2 sections are quadrilaterals?",
        ),
        (CUT_HOW_MANY, False, True, "How many sections of this figure are triangles?"),
        (
            CUT_NAMES,
            False,
            False,
            "A puzzle has 4 pieces, as shown. Write the name that best describes each of the 2 "
            "quadrilaterals that are pieces of the puzzle.",
        ),
        # groups: a named figure, figures shown, objects shown
        (
            GROUPS_NAMED,
            False,
            False,
            "Maria put figures into groups based on certain attributes. Sometimes Maria put "
            "figures into more than one group. Write the number of every group a square could be "
            "put into.",
        ),
        (
            GROUPS_NAMED,
            True,
            False,
            "Maria put figures into groups based on certain attributes. Sometimes Maria put "
            "figures into more than one group. Which statement is true?",
        ),
        (
            GROUPS_FLAT,
            True,
            False,
            "Ana sorted figures into groups by their attributes. Some figures went into more than "
            "one group. Which statement about the figures shown is true?",
        ),
        (
            GROUPS_OBJECT,
            False,
            False,
            "Ben put figures into groups based on certain attributes. Sometimes Ben put figures "
            "into more than one group. Write the number of every group this object could be put "
            "into.",
        ),
        (
            GROUPS_OBJECTS,
            True,
            False,
            "Ben put figures into groups based on certain attributes. Sometimes Ben put figures "
            "into more than one group. Which statement about the objects is true?",
        ),
    ],
)
def test_question(
    data: SortingFiguresQuestionData, choices: bool, tiles: bool, expected: str
) -> None:
    """The question, by its wording, for choices, a tile or a written answer."""
    assert question(data, choices, tiles) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        # the letters a flat or solid question's choices and key name
        (WHICH_FLAT, False, ("Figure V", "Figure W", "Figure X", "Figure Y", "Figure Z")),
        (
            DimensionsQuestionData((SQUARE, CUBE, CIRCLE), DimensionsForm.WHICH, True, (1,), 0),
            True,
            ("Figure V", "Figure W", "Figure X"),
        ),
        (HOW_MANY_SOLID, False, ()),
        # each object's name, or a word that doesn't say its shape
        (NAME_OBJECT, False, ("dice",)),
        (LISTS_OBJECTS, True, ("can", "eraser", "stone mer")),
        (OBJECTS, True, ("eraser", "can", "toolbox", "candle")),
        (HOW_MANY_FLAT, False, ()),
        (NAME_SOLID, False, ()),
        # figures that are the choices are lettered as choices are
        (NOT_PRISM, True, ()),
        (NOT_PRISM, False, ()),
        # objects in Group X's and Group Y's boxes, not in a row
        (STATEMENTS_GROUPS, False, ()),
        # figures in a table, checks or sort question are lettered, ending at Z
        (TABLE_FIGURES, False, ("Figure W", "Figure X", "Figure Y", "Figure Z")),
        (CHECKS_FIGURES, True, ("Figure X", "Figure Y", "Figure Z")),
        (
            SORT_BOXES,
            False,
            ("Figure U", "Figure V", "Figure W", "Figure X", "Figure Y", "Figure Z"),
        ),
        (TABLE_OBJECTS, False, ("can", "toolbox", "ice cream", "stone mer", "ball")),
        (SORT_VENN, True, ("toolbox", "can", "stone mer", "ball", "eraser", "ice cream")),
        # names, not figures; a sorting rule's figures are in boxes
        (TABLE_NAMED, False, ()),
        (RULE_ONE, False, ()),
        # a groups question's figures are lettered W to Z, its objects named; one figure has none
        (GROUPS_FLAT, True, ("Figure W", "Figure X", "Figure Y", "Figure Z")),
        (GROUPS_OBJECTS, True, ("can", "ball", "stone mer", "toolbox")),
        (GROUPS_OBJECT, False, ("ball",)),
        (GroupsQuestionData("Ana", (Trait.SIDES_4,), 0, (0,), (SQUARE,)), False, ()),
        (GROUPS_NAMED, False, ()),
        (CUT_WHICH, False, ()),
    ],
)
def test_labels(data: SortingFiguresQuestionData, choices: bool, expected: tuple[str, ...]) -> None:
    """The labels under a question's figures, in order."""
    assert labels(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (NAME_FLAT, (OTHER,)),
        (COUNT_EDGES, (OCTAGONAL_PRISM,)),
        (LISTS_OBJECTS, (CAN, ERASER, STONE_PYRAMID)),
        (HOW_MANY_FLAT, (SQUARE, CIRCLE)),
        (NOT_PYRAMID, (SQUARE_PYRAMID, TRIANGULAR_PYRAMID, CYLINDER, HEXAGONAL_PYRAMID)),
        (WHICH_FLAT, (SQUARE, CUBE, CIRCLE, CONE, TRIANGLE)),
        (OBJECTS, (ERASER, CAN, TOOLBOX, CANDLE)),
        (STATEMENTS_FLAT, (SQUARE, SQUARE)),
        # shown in boxes, or not shown
        (STATEMENTS_GROUPS, ()),
        (BOTH_SETS, ()),
        (TABLE_FIGURES, (SQUARE, TRIANGLE, OTHER, PENTAGON)),
        (CHECKS_OBJECTS, (TOOLBOX, CAN, STONE_PYRAMID)),
        (SORT_OWN, (CUBE, CONE, SPHERE, CYLINDER, SQUARE_PYRAMID, TRIANGULAR_PRISM)),
        # names, or figures in boxes
        (TABLE_NAMED, ()),
        (CHECKS_NAMED, ()),
        (RULE_ONE, ()),
        (CUT_NAMES, (RECTANGLE_SQUARE,)),
        (GROUPS_FLAT, (SQUARE, TRIANGLE, PENTAGON, HEXAGON)),
        (GROUPS_OBJECT, (BALL,)),
        (GROUPS_NAMED, ()),
    ],
)
def test_figures(data: SortingFiguresQuestionData, expected: tuple[Shown, ...]) -> None:
    """The figures a question shows in a row, in order."""
    assert figures(data) == expected


@pytest.mark.parametrize(
    ("data", "expected_groups", "expected_labels"),
    [
        (STATEMENTS_GROUPS, ((ERASER, TOOLBOX), (CAN, BALL)), ("Group X", "Group Y")),
        (STATEMENTS_FLAT, (), ()),
        (NAME_SOLID, (), ()),
        (
            RULE_ONE,
            ((TRIANGULAR_PRISM, CUBE), (SQUARE_PYRAMID, CONE, SPHERE)),
            ("Set A", "Set B"),
        ),
        (RULE_TWO, ((CUBE, RECTANGULAR_PRISM), (SPHERE, CYLINDER)), ("Group A", "Group B")),
        (SORT_BOXES, (), ()),
    ],
)
def test_groups_and_group_labels(
    data: SortingFiguresQuestionData,
    expected_groups: tuple[tuple[Shown, ...], ...],
    expected_labels: tuple[str, ...],
) -> None:
    """The groups a question shows in boxes, Group X then Group Y or a sorting rule's two, and the
    labels beside them."""
    assert (groups(data), group_labels(data)) == (expected_groups, expected_labels)


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (
            STATEMENTS_FLAT,
            False,
            (
                "All the figures have equal side lengths.",
                "All the figures are prisms.",
                "All the figures are quadrilaterals.",
                "All the figures have no vertices.",
            ),
        ),
        (
            STATEMENTS_GROUPS,
            False,
            (
                "All the objects in Group X are shaped like prisms.",
                "All the objects in Group Y have a curved surface.",
                "All the objects in Group Y are shaped like cones.",
                "All the objects in Group X have a curved surface.",
            ),
        ),
        # the choices, then
        (STATEMENTS_FLAT, True, ()),
        (NAME_FLAT, False, ()),
    ],
)
def test_statements(
    data: SortingFiguresQuestionData, choices: bool, expected: tuple[str, ...]
) -> None:
    """The statements a written statements question has the student circle True or False
    beside."""
    assert statements(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (BOTH_SETS, False, ("Cube", "Triangular pyramid", "Triangular prism", "Sphere")),
        (BOTH_SETS, True, ()),
        (NOT_PRISM, False, ()),
    ],
)
def test_words_to_circle(
    data: SortingFiguresQuestionData, choices: bool, expected: tuple[str, ...]
) -> None:
    """The names a written both sets question has the student circle one of."""
    assert words_to_circle(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (LISTS_FLAT, False, ("triangles", "quadrilaterals", "pentagons", "hexagons")),
        (LISTS_OBJECTS, False, ("prisms", "pyramids", "cylinders", "spheres")),
        (LISTS_FLAT, True, ()),
        (HOW_MANY_FLAT, False, ()),
    ],
)
def test_list_blanks(
    data: SortingFiguresQuestionData, choices: bool, expected: tuple[str, ...]
) -> None:
    """The groups a written lists question has the student write a count beside, each as it
    follows its blank."""
    assert list_blanks(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (
            ObjectsQuestionData(
                (NUMBER_CUBE, CAN, STONE_PYRAMID, ICE_CREAM_CONE), OBJECTS.answer, 0
            ),
            False,
            (("Dice", ""), ("Can", ""), ("Stone mer", ""), ("Ice cream", "")),
        ),
        (OBJECTS, True, ()),
        (LISTS_OBJECTS, False, ()),
    ],
)
def test_objects_table(
    data: SortingFiguresQuestionData, choices: bool, expected: tuple[tuple[str, str], ...]
) -> None:
    """The rows of the table a written objects question has the student fill in: each object's
    name and a blank."""
    assert objects_table(data, choices) == expected


@pytest.mark.parametrize(
    ("classification", "expected"),
    [
        (OBJECTS.answer, (("Prism", "Eraser, Toolbox"), ("Cylinder", "Can, Candle"))),
        # a wrong table: an object swapped, and the words swapped
        (
            Classification(((SolidKind.CYLINDER, (0, 1)), (SolidKind.PRISM, (2, 3)))),
            (("Cylinder", "Eraser, Can"), ("Prism", "Toolbox, Candle")),
        ),
    ],
)
def test_classification_rows(
    classification: Classification, expected: tuple[tuple[str, str], ...]
) -> None:
    """A table of the objects' groups as a choice shows it: each group's word and its objects."""
    assert classification_rows(classification, OBJECTS) == expected


@pytest.mark.parametrize(
    ("data", "choices", "are_choices", "are_tables"),
    [
        (NOT_PRISM, True, True, False),
        (NOT_PRISM, False, False, False),
        (OBJECTS, True, False, True),
        (OBJECTS, False, False, False),
        (NAME_SOLID, True, False, False),
        # drawn by ``grid``, not as objects' groups
        (TABLE_NAMED, True, False, False),
    ],
)
def test_figures_or_tables_as_choices(
    data: SortingFiguresQuestionData, choices: bool, are_choices: bool, are_tables: bool
) -> None:
    """Whether a question's figures are its lettered choices, and whether its choices are tables
    of objects' groups."""
    assert (figures_are_choices(data, choices), choices_are_tables(data, choices)) == (
        are_choices,
        are_tables,
    )


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "line", "words"),
    [
        (NAME_FLAT, False, False, True, True),
        (NAME_OBJECT, True, False, False, False),
        (NAME_SOLID, False, True, False, False),
        (HOW_MANY_FLAT, False, False, True, False),
        (HOW_MANY_FLAT, False, True, False, False),
        (COUNT_EDGES, False, False, True, False),
        (HOW_MANY_SOLID, False, False, True, False),
        (WHICH_FLAT, False, False, False, False),
        (LISTS_FLAT, False, False, False, False),
        (STATEMENTS_FLAT, False, False, False, False),
        (OBJECTS, False, False, False, False),
        # answered in a table, by circling, or in boxes
        (TABLE_NAMED, False, False, False, False),
        (CHECKS_FIGURES, False, False, False, False),
        (RULE_ONE, False, False, False, False),
        (SORT_VENN, False, False, False, False),
        # sections' numbers, a count or groups' numbers on a line; pieces' names from the list
        (CUT_WHICH, False, False, True, False),
        (CUT_HOW_MANY, False, False, True, False),
        (CUT_NAMES, False, False, True, True),
        (CUT_NAMES, True, False, False, False),
        (CUT_HOW_MANY, False, True, False, False),
        (GROUPS_NAMED, False, False, True, False),
        (GROUPS_FLAT, True, False, False, False),
    ],
)
def test_answer_line_and_word_list(
    data: SortingFiguresQuestionData, choices: bool, tiles: bool, line: bool, words: bool
) -> None:
    """Whether a question's answer goes on a line, and whether it's a name the word list
    holds."""
    assert (answer_line(data, choices, tiles), uses_word_list(data, choices, tiles)) == (
        line,
        words,
    )


FLAT_WORDS = (
    "triangle",
    "square",
    "rectangle",
    "rhombus",
    "parallelogram",
    "trapezoid",
    "quadrilateral",
    "pentagon",
    "hexagon",
    "heptagon",
    "octagon",
    "circle",
    "oval",
)
SOLID_WORDS = (
    "cube",
    "triangular prism",
    "rectangular prism",
    "pentagonal prism",
    "hexagonal prism",
    "heptagonal prism",
    "octagonal prism",
    "triangular pyramid",
    "square pyramid",
    "rectangular pyramid",
    "pentagonal pyramid",
    "hexagonal pyramid",
    "cylinder",
    "cone",
    "sphere",
)
OBJECT_WORDS = (
    "cube",
    "triangular prism",
    "rectangular prism",
    "square pyramid",
    "cylinder",
    "cone",
    "sphere",
)


@pytest.mark.parametrize(
    ("questions", "expected"),
    [
        ((NAME_FLAT, HOW_MANY_FLAT), FLAT_WORDS),
        ((NAME_OBJECT,), OBJECT_WORDS),
        # every solid's name holds every object's shape's
        ((NAME_OBJECT, NAME_SOLID), SOLID_WORDS),
        ((NAME_OBJECT, NAME_FLAT), (*FLAT_WORDS, *OBJECT_WORDS)),
        ((NAME_SOLID, NAME_FLAT), (*FLAT_WORDS, *SOLID_WORDS)),
        ((HOW_MANY_FLAT, COUNT_EDGES), ()),
        # a puzzle's pieces are named from the flat figures' names, whatever its form
        ((CUT_HOW_MANY,), FLAT_WORDS),
        ((CUT_NAMES, NAME_OBJECT), (*FLAT_WORDS, *OBJECT_WORDS)),
        ((GROUPS_NAMED,), ()),
    ],
)
def test_word_list(
    questions: tuple[SortingFiguresQuestionData, ...], expected: tuple[str, ...]
) -> None:
    """The names a sheet's written name questions are answered from, by what they show."""
    assert word_list(questions) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (
            NAME_FLAT,
            False,
            "quadrilateral (it does not appear to be a square, rectangle, rhombus, "
            "parallelogram, or trapezoid)",
        ),
        (NAME_OBJECT, True, "cube"),
        (LISTS_FLAT, True, "1 triangle, 3 quadrilaterals, and 1 pentagon"),
        # written, each group asked about, those with none too
        (LISTS_FLAT, False, "1 triangle, 3 quadrilaterals, 1 pentagon, 0 hexagons"),
        (LISTS_OBJECTS, False, "1 prism, 1 pyramid, 1 cylinder, 0 spheres"),
        (HOW_MANY_FLAT, False, "1"),
        (HowManyQuestionData((SQUARE, CIRCLE), Trait.NO_VERTICES, (), 0), True, "0"),
        (STATEMENTS_FLAT, False, "1 True, 2 False, 3 True, 4 False"),
        (
            STATEMENTS_SOLIDS,
            True,
            "All the figures are prisms. All the figures have exactly 2 bases.",
        ),
        (STATEMENTS_GROUPS, True, "All the objects in Group X are shaped like prisms."),
        (STATEMENTS_GROUPS, False, "1 True, 2 False, 3 False, 4 False"),
        (BOTH_SETS, False, "triangular prism (it has at least 1 triangular face and is a prism)"),
        (NOT_PRISM, True, "the cone; the others are prisms (a cube is a prism)"),
        (NOT_PYRAMID, True, "the cylinder; the others are pyramids"),
        (
            NotKindQuestionData(
                (TRIANGULAR_PRISM, OCTAGONAL_PRISM, SPHERE, RECTANGULAR_PRISM),
                SolidKind.PRISM,
                2,
                0,
            ),
            False,
            "the sphere; the others are prisms",
        ),
        (OBJECTS, False, "Prism: Eraser, Toolbox; Cylinder: Can, Candle"),
        (COUNT_SIDES, False, "4"),
        (COUNT_EDGES, False, "24 (an octagonal prism has 24 edges)"),
        (CountPartsQuestionData(CONE, Part.VERTICES, 1, 0), False, "1 (a cone has 1 vertex)"),
        (
            CountPartsQuestionData(SPHERE, Part.FLAT_SURFACES, 0, 0),
            True,
            "0 (a sphere has 0 flat surfaces)",
        ),
        (HOW_MANY_SOLID, False, "4"),
        (WHICH_FLAT, True, "Figures V, X, and Z (the flat figures)"),
        (
            DimensionsQuestionData(WHICH_FLAT.figures, DimensionsForm.WHICH, True, (1, 3), 0),
            False,
            "Figures W and Y (the solids)",
        ),
        (
            DimensionsQuestionData(WHICH_FLAT.figures, DimensionsForm.WHICH, True, (2,), 0),
            False,
            "Figure X only (the solids)",
        ),
        (
            TABLE_NAMED,
            False,
            "Has exactly 1 base, has a curved surface: Cone; Has exactly 1 base, has no curved "
            "surface: Square pyramid; Has exactly 2 bases, has a curved surface: Cylinder; Has "
            "exactly 2 bases, has no curved surface: Cube; not used: Sphere",
        ),
        (
            TABLE_FIGURES,
            True,
            "Has exactly 3 sides, has all sides congruent: X; Has exactly 3 sides, does not have "
            "all sides congruent: Z; Has exactly 4 sides, has all sides congruent: W; Has exactly "
            "4 sides, does not have all sides congruent: Y",
        ),
        (
            TABLE_OBJECTS,
            False,
            "Has exactly 2 bases, has a curved surface: Can; Has exactly 2 bases, has no curved "
            "surface: Toolbox; Has exactly 1 base, has a curved surface: Ice cream; Has exactly 1 "
            "base, has no curved surface: Stone mer; not used: Ball",
        ),
        (CHECKS_NAMED, False, "Is a prism: Cube; Is a pyramid: Square pyramid"),
        (CHECKS_FIGURES, True, "Is a quadrilateral: X; Has no vertices: Z"),
        (CHECKS_OBJECTS, False, "Is shaped like a prism: Toolbox; Has a curved surface: Can"),
        (RULE_ONE, False, "Only the figures in Set A are prisms"),
        (
            RULE_TWO,
            False,
            "Only the figures in Group A are prisms; Only the figures in Group B have no vertices",
        ),
        (RULE_OBJECTS, True, "Only the objects in Set A are shaped like prisms"),
        (
            SORT_BOXES,
            False,
            "Is a quadrilateral: Figures U and Y; is not a quadrilateral: Figures V, W, X, and Z",
        ),
        # the overlap and each circle's own figures, then those outside both
        (
            SORT_VENN,
            True,
            "has no vertices only: Ball; both: Can; has at least 1 circular base only: Ice cream; "
            "outside both circles: Toolbox, stone mer, and eraser",
        ),
        (
            SORT_OWN,
            False,
            "Answers vary. For example: Has a curved surface: Figures V, W, and X; has no curved "
            "surface: Figures U, Y, and Z",
        ),
        (CUT_WHICH, False, "Sections 1 and 2 (each has 4 sides)"),
        (CUT_HOW_MANY, False, "2 (sections 3 and 4)"),
        (CUT_NAMES, True, "square and rectangle (pieces 1 and 2)"),
        (GROUPS_NAMED, False, "Groups 1 and 2"),
        (GROUPS_NAMED, True, "A square could be put into Groups 1 and 2 only."),
        (GROUPS_FLAT, True, "Figure X could be put into Group 2 only."),
        # objects are called by their names
        (GROUPS_OBJECTS, True, "The ball could be put into Group 1 only."),
        (GROUPS_OBJECT, False, "Group 1"),
    ],
)
def test_solution(data: SortingFiguresQuestionData, choices: bool, expected: str) -> None:
    """The answer key's entry: the answer, and why."""
    assert solution(data, choices) == expected


@pytest.mark.parametrize(
    ("option", "data", "expected"),
    [
        (FigureName.SQUARE, NAME_FLAT, "Square"),
        (SolidName.TRIANGULAR_PRISM, NAME_SOLID, "Triangular prism"),
        (
            _list((SolidKind.PRISM, 2), (SolidName.CUBE, 1), (SolidKind.SPHERE, 1)),
            LISTS_OBJECTS,
            "2 prisms, 1 cube, and 1 sphere",
        ),
        (
            _list((SolidKind.CONE, 1), (SolidKind.CYLINDER, 2)),
            LISTS_OBJECTS,
            "1 cone and 2 cylinders",
        ),
        (
            _list(
                (FigureName.RHOMBUS, 2),
            ),
            LISTS_FLAT,
            "2 rhombuses",
        ),
        (GroupStatement(Trait.PRISM), STATEMENTS_SOLIDS, "All the figures are prisms."),
        (
            GroupStatement(Trait.CONE, 1),
            STATEMENTS_GROUPS,
            "All the objects in Group Y are shaped like cones.",
        ),
        ((0, 2), WHICH_FLAT, "Figures V and X"),
        ((4,), WHICH_FLAT, "Figure Z only"),
        (3, HOW_MANY_FLAT, "3"),
        (0, COUNT_EDGES, "0"),
        # drawn: a figure, a table
        (2, NOT_PRISM, None),
        (OBJECTS.answer, OBJECTS, None),
        (True, HOW_MANY_FLAT, None),
        (Trait.PRISM, RULE_ONE, "They are prisms."),
        (Trait.VERTICES_5, RULE_ONE, "They have exactly 5 vertices."),
        (Trait.PRISM, RULE_OBJECTS, "They are shaped like prisms."),
        ((0, 4), SORT_BOXES, "Figures U and Y"),
        ((1,), SORT_VENN, "Can"),
        ((1, 5), SORT_VENN, "Can and ice cream"),
        ((), SORT_VENN, "none"),
        # drawn: a 2-by-2 table, a checks table
        ((4, 3, 2, 1), TABLE_NAMED, None),
        (((True, False, False), (False, True, False)), CHECKS_NAMED, None),
        (Sections((2, 3)), CUT_WHICH, "Sections 3 and 4"),
        (PieceNames((FigureName.SQUARE, FigureName.RECTANGLE)), CUT_NAMES, "Square and rectangle"),
        (
            GroupClaim(FigureName.SQUARE, (0, 1, 2)),
            GROUPS_NAMED,
            "A square could be put into all the groups.",
        ),
        (GroupClaim(3, (1, 2)), GROUPS_FLAT, "Figure Z could be put into Groups 2 and 3 only."),
        (GroupClaim(2, (2,)), GROUPS_OBJECTS, "The stone mer could be put into Group 3 only."),
    ],
)
def test_choice_text(
    option: object, data: SortingFiguresQuestionData, expected: str | None
) -> None:
    """A written choice, or ``None`` for one that's drawn."""
    assert choice_text(option, data) == expected


@pytest.mark.parametrize(
    ("trait", "objects", "expected"),
    [
        (Trait.PRISM, False, "are prisms"),
        (Trait.PRISM, True, "are shaped like prisms"),
        (Trait.RECTANGULAR_PRISM, True, "are shaped like rectangular prisms"),
        # objects have it as their solids do
        (Trait.CURVED_SURFACE, True, "have a curved surface"),
        (Trait.MORE_SIDES, False, "are polygons with more than 3 sides"),
        (Trait.POLYGON_BASE, False, "have at least one polygon base"),
        # counts
        (Trait.SIDES_3, False, "have exactly 3 sides"),
        (Trait.MORE_VERTICES, False, "have more than 5 vertices"),
        (Trait.EDGES_12, True, "have exactly 12 edges"),
    ],
)
def test_trait_text(trait: Trait, objects: bool, expected: str) -> None:
    """What figures with ``trait`` are or have, or what objects are shaped like."""
    assert trait_text(trait, objects) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (BOTH_SETS, ("Set 1: has at least 1 triangular face", "Set 2: is a prism")),
        (
            BothSetsQuestionData(
                "Ana", (Trait.CIRCULAR_BASE, Trait.ONE_BASE), BOTH_SETS.names, SolidName.CONE, 0
            ),
            ("Set 1: has at least 1 circular base", "Set 2: has exactly 1 base"),
        ),
        (NOT_PRISM, ()),
    ],
)
def test_set_rules(data: SortingFiguresQuestionData, expected: tuple[str, ...]) -> None:
    """A both sets question's sets with their rules, a line each."""
    assert set_rules(data) == expected


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        (DrawnObject.NUMBER_CUBE, "dice"),
        (DrawnObject.ICE_CREAM_CONE, "ice cream"),
        (DrawnObject.STONE_PYRAMID, "stone mer"),
        (DrawnObject.CAN, "can"),
        (DrawnObject.PAPER_TOWEL_ROLL, "paper towel roll"),
    ],
)
def test_object_label(kind: DrawnObject, expected: str) -> None:
    """The label under an object: its name, or a word that doesn't say its shape."""
    assert object_label(kind) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            NAME_FLAT,
            TileQuestion(
                prompt="Which name best describes this figure?",
                answer="quadrilateral",
                solution="quadrilateral (it does not appear to be a square, rectangle, rhombus, "
                "parallelogram, or trapezoid)",
            ),
        ),
        (
            COUNT_EDGES,
            TileQuestion(
                prompt="How many edges does this octagonal prism have?",
                answer="24",
                solution="24 (an octagonal prism has 24 edges)",
            ),
        ),
        (
            HowManyQuestionData((ERASER, CAN, BALL), Trait.CURVED_SURFACE, (1, 2), 0),
            TileQuestion(
                prompt="How many of the objects have a curved surface?", answer="2", solution="2"
            ),
        ),
        (
            HOW_MANY_SOLID,
            TileQuestion(
                prompt="A group of figures is shown. How many of the figures are "
                "three-dimensional?",
                answer="4",
                solution="4",
            ),
        ),
        (
            CUT_HOW_MANY,
            TileQuestion(
                prompt="How many sections of this figure are triangles?",
                answer="2",
                solution="2 (sections 3 and 4)",
            ),
        ),
        (
            GROUPS_NAMED,
            TileQuestion(
                prompt="Maria put figures into groups based on certain attributes. Sometimes "
                "Maria put figures into more than one group. Write the number of every group a "
                "square could be put into.",
                answer="Groups 1 and 2",
                solution="Groups 1 and 2",
            ),
        ),
    ],
)
def test_sorting_figures_tile_question(
    data: SortingFiguresQuestionData, expected: TileQuestion
) -> None:
    """A question as a tile: the question, the name or count, and the key's entry."""
    assert sorting_figures_tile_question(data) == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (LISTS_FLAT, "ListsQuestionData has no single answer for a tile."),
        (STATEMENTS_FLAT, "StatementsQuestionData has no single answer for a tile."),
        (BOTH_SETS, "BothSetsQuestionData has no single answer for a tile."),
        (NOT_PRISM, "NotKindQuestionData has no single answer for a tile."),
        (OBJECTS, "ObjectsQuestionData has no single answer for a tile."),
        (TABLE_NAMED, "TableQuestionData has no single answer for a tile."),
        (CHECKS_NAMED, "ChecksQuestionData has no single answer for a tile."),
        (RULE_ONE, "SortingRuleQuestionData has no single answer for a tile."),
        (SORT_BOXES, "SortQuestionData has no single answer for a tile."),
        (CUT_WHICH, "CutQuestionData has no single answer for a tile."),
        (CUT_NAMES, "CutQuestionData has no single answer for a tile."),
    ],
)
def test_tile_answer_errors(data: SortingFiguresQuestionData, message: str) -> None:
    """A question with no single answer, a name or a count, has none for a tile."""
    with pytest.raises(ValueError) as error:
        tile_answer(data)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("heading", "objects", "expected"),
    [
        (Heading(Trait.ONE_BASE), False, "Has exactly 1 base"),
        (Heading(Trait.NO_VERTICES, False), False, "Has vertices"),
        (Heading(Trait.EQUAL_SIDES, False), False, "Does not have all sides congruent"),
        (Heading(Trait.POLYGON_BASE, False), False, "Has no polygon base"),
        (Heading(Trait.MORE_SIDES), False, "Has more than 3 sides"),
        # counts
        (Heading(Trait.FACES_5), False, "Has exactly 5 faces"),
        (Heading(Trait.MORE_THAN_4_SIDES), False, "Has more than 4 sides"),
        (Heading(Trait.MORE_EDGES, False), False, "Does not have more than 8 edges"),
        # objects are shaped like solids
        (Heading(Trait.PRISM), True, "Is shaped like a prism"),
        (Heading(Trait.PYRAMID, False), True, "Is not shaped like a pyramid"),
        (Heading(Trait.CURVED_SURFACE), True, "Has a curved surface"),
    ],
)
def test_heading_text(heading: Heading, objects: bool, expected: str) -> None:
    """A table's heading or a box's or circle's label, said of one figure or object."""
    assert heading_text(heading, objects) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (TABLE_NAMED, False, ("Sphere", "Cube", "Cylinder", "Square pyramid", "Cone")),
        (TABLE_NAMED, True, ()),
        # figures shown, or not a 2-by-2 table
        (TABLE_FIGURES, False, ()),
        (CHECKS_NAMED, False, ()),
    ],
)
def test_item_words(
    data: SortingFiguresQuestionData, choices: bool, expected: tuple[str, ...]
) -> None:
    """The names a written 2-by-2 table question gives to write in its boxes."""
    assert item_words(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "option", "expected"),
    [
        # blank, to fill in
        (
            TABLE_NAMED,
            None,
            (
                ("", "Has a curved surface", "Has no curved surface"),
                ("Has exactly 1 base", None, None),
                ("Has exactly 2 bases", None, None),
            ),
        ),
        (
            TABLE_NAMED,
            (4, 3, 2, 1),
            (
                ("", "Has a curved surface", "Has no curved surface"),
                ("Has exactly 1 base", "Cone", "Square pyramid"),
                ("Has exactly 2 bases", "Cylinder", "Cube"),
            ),
        ),
        (
            TABLE_FIGURES,
            (1, 3, 0, 2),
            (
                ("", "Has all sides congruent", "Does not have all sides congruent"),
                ("Has exactly 3 sides", "X", "Z"),
                ("Has exactly 4 sides", "W", "Y"),
            ),
        ),
        (
            TABLE_OBJECTS,
            (0, 1, 2, 3),
            (
                ("", "Has a curved surface", "Has no curved surface"),
                ("Has exactly 2 bases", "Can", "Toolbox"),
                ("Has exactly 1 base", "Ice cream", "Stone mer"),
            ),
        ),
        (
            CHECKS_NAMED,
            None,
            (
                ("", "Cube", "Square pyramid", "Sphere"),
                ("Is a prism", None, None, None),
                ("Is a pyramid", None, None, None),
            ),
        ),
        (
            CHECKS_OBJECTS,
            ((True, False, False), (False, True, False)),
            (
                ("", "Toolbox", "Can", "Stone mer"),
                ("Is shaped like a prism", CHECK_MARK, None, None),
                ("Has a curved surface", None, CHECK_MARK, None),
            ),
        ),
        # a wrong choice
        (
            CHECKS_FIGURES,
            ((False, False, False), (False, False, True)),
            (
                ("", "X", "Y", "Z"),
                ("Is a quadrilateral", None, None, None),
                ("Has no vertices", None, None, CHECK_MARK),
            ),
        ),
        (RULE_ONE, None, ()),
    ],
)
def test_grid(
    data: SortingFiguresQuestionData, option: object, expected: tuple[tuple[object, ...], ...]
) -> None:
    """A 2-by-2 or checks table, row by row, headings first: blank, or filled in as a choice or
    the answer."""
    assert grid(data, option) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (TABLE_NAMED, True, True),
        (CHECKS_FIGURES, True, True),
        (TABLE_NAMED, False, False),
        (SORT_BOXES, True, False),
    ],
)
def test_choices_are_grids(data: SortingFiguresQuestionData, choices: bool, expected: bool) -> None:
    """Whether a multiple-choice question's choices are tables ``grid`` draws."""
    assert choices_are_grids(data, choices) is expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (
            RULE_ONE,
            False,
            (
                (
                    "Only the figures in Set A",
                    (
                        "are pyramids",
                        "have at least one polygon base",
                        "have exactly 5 vertices",
                        "are prisms",
                    ),
                ),
            ),
        ),
        (
            RULE_TWO,
            False,
            (
                (
                    "Only the figures in Group A",
                    ("are quadrilaterals", "have a curved surface", "are prisms"),
                ),
                (
                    "Only the figures in Group B",
                    (
                        "have at least one rectangular face",
                        "have more than 5 vertices",
                        "have no vertices",
                    ),
                ),
            ),
        ),
        (
            RULE_OBJECTS,
            False,
            (
                (
                    "Only the objects in Set A",
                    (
                        "have a curved surface",
                        "are shaped like prisms",
                        "have exactly 8 vertices",
                        "are shaped like pyramids",
                    ),
                ),
            ),
        ),
        # the choices, then
        (RULE_ONE, True, ()),
        (SORT_BOXES, False, ()),
    ],
)
def test_rule_sentences(
    data: SortingFiguresQuestionData,
    choices: bool,
    expected: tuple[tuple[str, tuple[str, ...]], ...],
) -> None:
    """A written sorting rule question's sentences: each one's start and the phrases to circle
    one of."""
    assert rule_sentences(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected_boxes", "expected_rule"),
    [
        (SORT_BOXES, False, ("Is a quadrilateral", "Is not a quadrilateral"), False),
        (SORT_OWN, False, ("Group 1", "Group 2"), True),
        # a Venn diagram, choices, or not a sort question
        (SORT_VENN, False, (), False),
        (SORT_BOXES, True, (), False),
        (TABLE_NAMED, False, (), False),
    ],
)
def test_sort_boxes_and_own_rule(
    data: SortingFiguresQuestionData,
    choices: bool,
    expected_boxes: tuple[str, ...],
    expected_rule: bool,
) -> None:
    """A written sort question's two boxes' labels, and whether each has a line for its rule."""
    assert (sort_boxes(data, choices), own_rule(data)) == (expected_boxes, expected_rule)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (SORT_VENN, ("Has no vertices", "Has at least 1 circular base")),
        (SORT_BOXES, ()),
        (CHECKS_NAMED, ()),
    ],
)
def test_venn_labels(data: SortingFiguresQuestionData, expected: tuple[str, ...]) -> None:
    """A sort question's Venn diagram's circles' labels, in order."""
    assert venn_labels(data) == expected


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (6, ("U", "V", "W", "X", "Y", "Z")),
        (5, ("V", "W", "X", "Y", "Z")),
        (3, ("X", "Y", "Z")),
    ],
)
def test_figure_letters(count: int, expected: tuple[str, ...]) -> None:
    """The letters of figures in a row, ending at Z."""
    assert figure_letters(count) == expected
