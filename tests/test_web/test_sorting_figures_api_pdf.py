"""
Tests for the sorting figures PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions and fails that comparison. An invalid request must return 422
with the Django Ninja validation error and no PDF headers. The renderer itself is tested in
``test_sorting_figures_worksheet``.

The PDF tests replace these functions:

- ``random.choice`` returns the last item: the kind of figure, the name and the form used least
  that comes last, the last figure, solid or object of a pool, its last pose, a flat figure's
  turn of 345 degrees, mirrored, and the last of the wrong names.
- ``random.shuffle`` reverses the list, so a multiple-choice question's correct option is last
  and a tiles sheet's questions come out in reverse.
- ``random.sample`` takes the first items, and ``random.random`` always returns 0.99, so no
  polygon is irregular.
- ``random.randrange`` returns the case's wordings, and in a multiple-choice how many question
  the place of its row of counts.
- ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns the slots
  of a real case.
"""

from fractions import Fraction
from typing import Any

import pytest
from django.test import Client

from core.cut_figures.data import CutForm, CutQuestionData
from core.drawn_objects import DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.flat import Curve, CurvedShape, CutFigure, LatticePolygon, Pose, ShownFigure
from core.figures.lattice import Lattice
from core.figures.real_objects import OBJECT_POSES, ShownObject
from core.figures.shapes import figures_named, resting_pose
from core.figures.solid_shapes import clear_poses, solids_named
from core.figures.solid_views import ShownSolid
from core.figures.solids import SolidKind, SolidName
from core.figures.traits import Part, Trait
from core.question import FreeResponse, MultipleChoice, Question
from core.sorting_figures.data import (
    ChecksQuestionData,
    CountPartsQuestionData,
    Heading,
    HowManyQuestionData,
    NameQuestionData,
    NotKindQuestionData,
    RuleForm,
    SortForm,
    SortingFiguresQuestion,
    SortingRuleQuestionData,
    SortQuestionData,
    TableQuestionData,
)
from tests.data import REAL_CASE_SLOTS
from tests.helpers import (
    choose_last,
    conventional_slot_of_returns,
    pdf_text,
    random_always_returns,
    randrange_returns,
    refused,
    render_sorting_figures,
    reverse_shuffle,
    sample_first,
)

TRAPEZOID, PARALLELOGRAM, RHOMBUS, RECTANGLE, SQUARE, TRIANGLE, OVAL = (
    FigureName.TRAPEZOID,
    FigureName.PARALLELOGRAM,
    FigureName.RHOMBUS,
    FigureName.RECTANGLE,
    FigureName.SQUARE,
    FigureName.TRIANGLE,
    FigureName.OVAL,
)
OVAL_FIGURE = figures_named(OVAL)[-1]


def _objects(*kinds: DrawnObject) -> tuple[ShownObject, ...]:
    """Return ``kinds`` as objects in their last pose."""
    return tuple(ShownObject(each, OBJECT_POSES[each][-1]) for each in kinds)


def _turned(name: FigureName) -> ShownFigure:
    """Return the last figure called ``name``, turned 345 degrees and mirrored, the last pose."""
    return ShownFigure(figures_named(name)[-1], Pose(345, True))


def _solid(name: SolidName, index: int = -1) -> ShownSolid:
    """Return the ``index``th solid called ``name``, by default the last, in the first clear pose
    of its last position."""
    solid = solids_named(name)[index]
    return ShownSolid(solid, clear_poses(solid)[-1][0])


ORANGE, MARBLE, GLOBE, FOOTBALL, BASKETBALL, BASEBALL, BALL, STONE_PYRAMID = (
    DrawnObject.ORANGE,
    DrawnObject.MARBLE,
    DrawnObject.GLOBE,
    DrawnObject.FOOTBALL,
    DrawnObject.BASKETBALL,
    DrawnObject.BASEBALL,
    DrawnObject.BALL,
    DrawnObject.STONE_PYRAMID,
)
RIDGE_TENT, CHOCOLATE_BOX = DrawnObject.RIDGE_TENT, DrawnObject.CHOCOLATE_BOX
CAN, CANDLE, DRUM, ROLL, CONE, HAT = (
    DrawnObject.CAN,
    DrawnObject.CANDLE,
    DrawnObject.DRUM,
    DrawnObject.PAPER_TOWEL_ROLL,
    DrawnObject.ICE_CREAM_CONE,
    DrawnObject.PARTY_HAT,
)


def _how_many(
    figures: tuple[ShownObject, ...], answer: tuple[int, ...], wording: int
) -> SortingFiguresQuestion:
    """Return a written how many question: how many of ``figures`` have a circular base."""
    return Question(
        HowManyQuestionData(figures, Trait.CIRCULAR_BASE, answer, wording), FreeResponse()
    )


def _name(
    shown: ShownFigure | ShownObject, answer: FigureName | SolidName, wording: int
) -> SortingFiguresQuestion:
    """Return a written name question."""
    return Question(NameQuestionData(shown, answer, wording), FreeResponse())


# the hexagon on the triangle lattice that the scripted cutting search makes for a written how
# many and which question about six-sided sections: section 6 is its only hexagon
HEXAGON_CUT = ShownFigure(
    CutFigure(
        LatticePolygon(((6, 0), (12, 0), (12, 6), (6, 12), (0, 12), (0, 6)), Lattice.TRIANGLE),
        (
            ((2, 12), (0, 12), (0, 6), (2, 4)),
            ((Fraction(15, 2), Fraction(21, 2)), (6, 12), (2, 12), (2, 8)),
            ((12, 6), (Fraction(15, 2), Fraction(21, 2)), (Fraction(27, 8), Fraction(69, 8))),
            ((12, 2), (12, 6), (Fraction(25, 4), Fraction(31, 4))),
            ((Fraction(15, 2), 0), (12, 0), (12, 2), (Fraction(73, 8), Fraction(39, 8))),
            (
                (Fraction(27, 8), Fraction(69, 8)),
                (2, 8),
                (2, 4),
                (6, 0),
                (Fraction(15, 2), 0),
                (Fraction(253, 32), Fraction(39, 32)),
            ),
            (
                (Fraction(253, 32), Fraction(39, 32)),
                (Fraction(73, 8), Fraction(39, 8)),
                (Fraction(25, 4), Fraction(31, 4)),
                (Fraction(27, 8), Fraction(69, 8)),
            ),
        ),
    ),
    Pose(270, False),
)


@pytest.mark.parametrize(
    ("url", "randrange_drawn", "status", "expected_json", "pdf_data", "filename"),
    [
        (
            # the defaults, with 1 problem: it takes the first type, name, showing an object, the
            # last kind of figure shown, and the last name of an object's shape, a sphere
            "/api/worksheets/sorting_figures.pdf?problems=1&sheet=1ab2c3",
            [2],
            200,
            None,
            {
                "questions": [_name(_objects(ORANGE)[0], SolidName.SPHERE, 2)],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # written, flat shapes standing, without the word list: an oval, the last flat name
            "/api/worksheets/sorting_figures.pdf?question_types=name&drawn=flat"
            "&turn_figures=false&word_list=false&problems=1&sheet=1ab2c3",
            [1],
            200,
            None,
            {
                "questions": [_name(ShownFigure(OVAL_FIGURE, resting_pose(OVAL_FIGURE)), OVAL, 1)],
                "slot_of": None,
                "answer_key": False,
                "word_list": False,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # every option for multiple choice: how many objects have a circular base, six, its
            # row of counts from 4, and a name, its wrong names the nearest two and the last of
            # the other solids' names
            "/api/worksheets/sorting_figures.pdf?question_types=name&question_types=how_many"
            "&multiple_choice=true&problems=2&answer_key=true&name_line=true&title=Shapes"
            "&label=Week+3&sheet=1ab2c3",
            [4, 1, 3],
            200,
            None,
            {
                "questions": [
                    Question(
                        HowManyQuestionData(
                            _objects(MARBLE, ORANGE, CAN, CANDLE, DRUM, ROLL, CONE, HAT),
                            Trait.CIRCULAR_BASE,
                            (2, 3, 4, 5, 6, 7),
                            4,
                        ),
                        MultipleChoice((7, 5, 4, 6), frozenset({3})),
                    ),
                    Question(
                        NameQuestionData(_objects(ORANGE)[0], SolidName.SPHERE, 3),
                        MultipleChoice(
                            (
                                SolidName.HEXAGONAL_PYRAMID,
                                SolidName.CYLINDER,
                                FigureName.CIRCLE,
                                SolidName.SPHERE,
                            ),
                            frozenset({3}),
                        ),
                    ),
                ],
                "slot_of": None,
                "answer_key": True,
                "word_list": True,
                "title": "Shapes",
                "label": "Week 3",
                "name_line": True,
            },
            "sorting_figures-week-3.pdf",
        ),
        (
            # tiles, 12 problems: the names dealt in turn from the first, a triangle, and the
            # counts from 0 for how many, the objects with a circular base the last trait that
            # fits; the questions in reverse, and the simple pattern's slots
            "/api/worksheets/sorting_figures.pdf?question_types=name&question_types=how_many"
            "&self_check_tiles=true&problems=12&answer_key=true&sheet=1ab2c3",
            [0, 1, 2, 3, 4, 5, 0, 1, 2, 3, 4, 5],
            200,
            None,
            {
                "questions": [
                    _how_many(
                        _objects(GLOBE, MARBLE, ORANGE, CANDLE, DRUM, ROLL, CONE, HAT),
                        (3, 4, 5, 6, 7),
                        5,
                    ),
                    _name(_turned(TRAPEZOID), TRAPEZOID, 4),
                    _how_many(
                        _objects(FOOTBALL, GLOBE, MARBLE, ORANGE, DRUM, ROLL, CONE, HAT),
                        (4, 5, 6, 7),
                        3,
                    ),
                    _name(_turned(PARALLELOGRAM), PARALLELOGRAM, 2),
                    _how_many(
                        _objects(BASKETBALL, FOOTBALL, GLOBE, MARBLE, ORANGE, ROLL, CONE, HAT),
                        (5, 6, 7),
                        1,
                    ),
                    _name(_turned(RHOMBUS), RHOMBUS, 0),
                    _how_many(
                        _objects(BASEBALL, BASKETBALL, FOOTBALL, GLOBE, MARBLE, ORANGE, CONE, HAT),
                        (6, 7),
                        5,
                    ),
                    _name(_turned(RECTANGLE), RECTANGLE, 4),
                    _how_many(
                        _objects(BALL, BASEBALL, BASKETBALL, FOOTBALL, GLOBE, MARBLE, ORANGE, HAT),
                        (7,),
                        3,
                    ),
                    _name(_turned(SQUARE), SQUARE, 2),
                    _how_many(
                        _objects(
                            STONE_PYRAMID,
                            BALL,
                            BASEBALL,
                            BASKETBALL,
                            FOOTBALL,
                            GLOBE,
                            MARBLE,
                            ORANGE,
                        ),
                        (),
                        1,
                    ),
                    _name(_turned(TRIANGLE), TRIANGLE, 0),
                ],
                "slot_of": REAL_CASE_SLOTS,
                "answer_key": True,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # only solids, 2 problems, each type once, in reverse: counting a sphere's vertices,
            # the last part, then the pyramids, three of them in the last pose of each, among
            # which the sphere is not a pyramid
            "/api/worksheets/sorting_figures.pdf?question_types=which_fits"
            "&question_types=count_parts&drawn=solids&problems=2&sheet=1ab2c3",
            [3, 1],
            200,
            None,
            {
                "questions": [
                    Question(
                        CountPartsQuestionData(_solid(SolidName.SPHERE), Part.VERTICES, 0, 3),
                        FreeResponse(),
                    ),
                    Question(
                        NotKindQuestionData(
                            (
                                _solid(SolidName.RECTANGULAR_PYRAMID),
                                _solid(SolidName.SQUARE_PYRAMID),
                                _solid(SolidName.TRIANGULAR_PYRAMID),
                                _solid(SolidName.SPHERE),
                            ),
                            SolidKind.PYRAMID,
                            3,
                            1,
                        ),
                        FreeResponse(),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # a 2-by-2 table of solids: the last pair of headings, more than 5 vertices or not by
            # 5 faces or not; its wrong tables reversed, so the right one is last
            "/api/worksheets/sorting_figures.pdf?question_types=table&drawn=solids"
            "&multiple_choice=true&problems=1&sheet=1ab2c3",
            [1],
            200,
            None,
            {
                "questions": [
                    Question(
                        TableQuestionData(
                            (
                                _solid(SolidName.SPHERE),
                                _solid(SolidName.RECTANGULAR_PYRAMID),
                                _solid(SolidName.OCTAGONAL_PYRAMID),
                                _solid(SolidName.TRIANGULAR_PRISM),
                            ),
                            (Heading(Trait.MORE_VERTICES), Heading(Trait.MORE_VERTICES, False)),
                            (Heading(Trait.FACES_5), Heading(Trait.FACES_5, False)),
                            (3, 2, 1, 0),
                            1,
                        ),
                        MultipleChoice(
                            ((1, 0, 3, 2), (3, 0, 1, 2), (1, 2, 3, 0), (3, 2, 1, 0)),
                            frozenset({3}),
                        ),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # check marks for flat shapes: exactly 5 or 6 vertices, an arc band, the last curved
            # shape, and the last hexagon and pentagon
            "/api/worksheets/sorting_figures.pdf?question_types=checks&drawn=flat&problems=1"
            "&sheet=1ab2c3",
            [2],
            200,
            None,
            {
                "questions": [
                    Question(
                        ChecksQuestionData(
                            (
                                ShownFigure(CurvedShape(Curve.ARC_BAND, 4), Pose(345, True)),
                                _turned(FigureName.HEXAGON),
                                _turned(FigureName.PENTAGON),
                            ),
                            (Trait.VERTICES_5, Trait.VERTICES_6),
                            ((False, False, True), (False, True, False)),
                            2,
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # the sorting rule for objects, more than 5 vertices, among four phrases, the right
            # one last
            "/api/worksheets/sorting_figures.pdf?question_types=sorting_rule&drawn=objects"
            "&multiple_choice=true&problems=1&sheet=1ab2c3",
            [3],
            200,
            None,
            {
                "questions": [
                    Question(
                        SortingRuleQuestionData(
                            (
                                _objects(RIDGE_TENT, CHOCOLATE_BOX),
                                _objects(MARBLE, ORANGE, STONE_PYRAMID),
                            ),
                            RuleForm.ONE,
                            (
                                (
                                    Trait.PYRAMID,
                                    Trait.FACES_5,
                                    Trait.VERTICES_5,
                                    Trait.MORE_VERTICES,
                                ),
                            ),
                            (Trait.MORE_VERTICES,),
                            3,
                        ),
                        MultipleChoice(
                            (Trait.PYRAMID, Trait.FACES_5, Trait.VERTICES_5, Trait.MORE_VERTICES),
                            frozenset({3}),
                        ),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # sort by a rule of one's own, the last form, with flat shapes and solids ticked:
            # spheres and octagonal pyramids, the key's example more than 5 vertices
            "/api/worksheets/sorting_figures.pdf?question_types=sort&drawn=flat&drawn=solids"
            "&problems=1&sheet=1ab2c3",
            [4],
            200,
            None,
            {
                "questions": [
                    Question(
                        SortQuestionData(
                            (
                                _solid(SolidName.SPHERE),
                                _solid(SolidName.SPHERE, -2),
                                _solid(SolidName.OCTAGONAL_PYRAMID),
                                _solid(SolidName.OCTAGONAL_PYRAMID, -2),
                                _solid(SolidName.OCTAGONAL_PYRAMID, -3),
                                _solid(SolidName.OCTAGONAL_PYRAMID, -4),
                            ),
                            SortForm.OWN,
                            (Trait.MORE_VERTICES,),
                            (0, 0, 1, 1, 1, 1),
                            4,
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # cut figures, written: the forms used least, names first, then how many and which.
            # The names puzzle takes the last pair, a parallelogram (section 5) and a trapezoid
            # (section 4); section 6 is a quadrilateral with no special name, the rest are
            # triangles. How many and which ask about the last count of sides, 6. These came
            # from a run of the scripted search, each checked against the cutting rules.
            "/api/worksheets/sorting_figures.pdf?question_types=cut&problems=3&sheet=1ab2c3",
            [2, 0, 1],
            200,
            None,
            {
                "questions": [
                    Question(
                        CutQuestionData(
                            ShownFigure(
                                CutFigure(
                                    LatticePolygon(((0, 0), (8, 8), (0, 8))),
                                    (
                                        ((2, 8), (0, 8), (0, 6)),
                                        ((4, 8), (2, 8), (4, 6)),
                                        ((6, 6), (8, 8), (4, 8)),
                                        ((4, 8), (4, 6), (5, 5), (6, 6)),
                                        ((1, 7), (0, 6), (0, 0), (1, 1)),
                                        ((5, 5), (2, 8), (1, 7), (1, 5)),
                                        ((1, 5), (1, 1), (5, 5)),
                                    ),
                                ),
                                Pose(270, False),
                            ),
                            CutForm.NAMES,
                            (3, 4, 5),
                            2,
                        ),
                        FreeResponse(),
                    ),
                    Question(
                        CutQuestionData(HEXAGON_CUT, CutForm.HOW_MANY, (5,), 0, 6), FreeResponse()
                    ),
                    Question(
                        CutQuestionData(HEXAGON_CUT, CutForm.WHICH, (5,), 1, 6), FreeResponse()
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            # groups, multiple choice, every kind of figure shown: the last name, Carla. Solids:
            # only the octagonal prism, the last figure, has a rectangular face and more than 5
            # vertices but not 3 vertices; the wrong statements put a prism with no 3 vertices
            # into all three groups. Objects: only the ridge tent, the last, has 5 faces and 6
            # vertices; a roll, a party hat or an orange has no more than 5 vertices. These came
            # from a run of the scripted generator, each checked against the groups' rules.
            "/api/worksheets/sorting_figures.pdf?question_types=groups&multiple_choice=true"
            "&problems=2&sheet=1ab2c3",
            [3, 0],
            200,
            None,
            {
                "questions": [
                    Question(
                        GroupsQuestionData(
                            "Carla",
                            (Trait.VERTICES_3, Trait.RECTANGULAR_FACE, Trait.MORE_VERTICES),
                            3,
                            (1, 2),
                            (
                                _solid(SolidName.PENTAGONAL_PRISM),
                                _solid(SolidName.HEXAGONAL_PRISM),
                                _solid(SolidName.HEPTAGONAL_PRISM),
                                _solid(SolidName.OCTAGONAL_PRISM),
                            ),
                            3,
                        ),
                        MultipleChoice(
                            (
                                GroupClaim(2, (0, 1, 2)),
                                GroupClaim(1, (0, 1, 2)),
                                GroupClaim(0, (0, 1, 2)),
                                GroupClaim(3, (1, 2)),
                            ),
                            frozenset({3}),
                        ),
                    ),
                    Question(
                        GroupsQuestionData(
                            "Carla",
                            (Trait.FACES_5, Trait.VERTICES_6, Trait.MORE_VERTICES),
                            3,
                            (0, 1, 2),
                            _objects(ROLL, HAT, ORANGE, RIDGE_TENT),
                            0,
                        ),
                        MultipleChoice(
                            (
                                GroupClaim(2, (2,)),
                                GroupClaim(1, (2,)),
                                GroupClaim(0, (2,)),
                                GroupClaim(3, (0, 1, 2)),
                            ),
                            frozenset({3}),
                        ),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Sorting Shapes and Solids",
                "label": "Sheet A",
                "name_line": False,
            },
            "sorting_figures-sheet-a.pdf",
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=cut&drawn=solids",
            [],
            422,
            refused(
                "drawn: Shapes in a cut figure needs Flat shapes ticked under Figures shown. "
                "Tick one, or untick Shapes in a cut figure."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=objects&drawn=flat",
            [],
            422,
            refused(
                "drawn: Classify real objects needs Real objects ticked under Figures shown. "
                "Tick one, or untick Classify real objects."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=flat_or_solid&drawn=flat",
            [],
            422,
            refused(
                "drawn: Two- or three-dimensional needs both Flat shapes and Solids ticked under "
                "Figures shown. Tick them, or untick Two- or three-dimensional."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=which_fits&drawn=objects",
            [],
            422,
            refused(
                "drawn: Fit two sets, or not a prism needs Solids ticked under Figures shown. "
                "Tick one, or untick Fit two sets, or not a prism."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=count_parts&drawn=objects",
            [],
            422,
            refused(
                "drawn: Count faces, edges, and vertices needs Flat shapes or Solids ticked under "
                "Figures shown. Tick one, or untick Count faces, edges, and vertices."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?self_check_tiles=true&multiple_choice=true",
            [],
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=lists&question_types=statements"
            "&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Group the figures and True statements about a group have no "
                "single answer for a tile. Tick another question type, or untick Self-check tile "
                "answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=lists&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Group the figures has no single answer for a tile. Tick another "
                "question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            # the names of objects' shapes, 7
            "/api/worksheets/sorting_figures.pdf?question_types=name&drawn=objects"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 7 without repeated answers for that choice of question types "
                "and figures shown. Lower problems to 7."
            ),
            None,
            None,
        ),
        (
            # the counts of a polygon's sides, 3 to 8
            "/api/worksheets/sorting_figures.pdf?question_types=count_parts&drawn=flat"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of question types "
                "and figures shown. Lower problems to 6."
            ),
            None,
            None,
        ),
        (
            # the counts of a cut figure's sections with some number of sides that a tile can
            # hold: 0 to 3
            "/api/worksheets/sorting_figures.pdf?question_types=cut&self_check_tiles=true"
            "&problems=12",
            [],
            422,
            refused(
                "problems: at most 4 without repeated answers for that choice of question types "
                "and figures shown. Lower problems to 4."
            ),
            None,
            None,
        ),
        (
            # the sets of groups a flat figure can be put into, 7
            "/api/worksheets/sorting_figures.pdf?question_types=groups&drawn=flat"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 7 without repeated answers for that choice of question types "
                "and figures shown. Lower problems to 7."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/sorting_figures.pdf?question_types=circles",
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'name', 'lists', 'how_many', 'statements', "
                        "'which_fits', 'objects', 'count_parts', 'flat_or_solid', 'table', "
                        "'checks', 'sorting_rule', 'sort', 'cut' or 'groups'",
                        "ctx": {
                            "expected": "'name', 'lists', 'how_many', 'statements', "
                            "'which_fits', 'objects', 'count_parts', 'flat_or_solid', 'table', "
                            "'checks', 'sorting_rule', 'sort', 'cut' or 'groups'"
                        },
                    },
                ],
            },
            None,
            None,
        ),
        (
            # a query string can't hold an empty list: an empty value is one entry, no kind
            "/api/worksheets/sorting_figures.pdf?drawn=",
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "drawn", 0],
                        "msg": "Input should be 'flat', 'solids' or 'objects'",
                        "ctx": {"expected": "'flat', 'solids' or 'objects'"},
                    },
                ],
            },
            None,
            None,
        ),
    ],
)
def test_sorting_figures_pdf(
    url: str,
    randrange_drawn: list[int],
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A request receives the PDF for its options, or the error identifying the invalid option.

    - A rejected request is compared with Ninja's JSON error, and has no PDF headers.
    - A PDF is compared on its filename, its cache header and the text the renderer draws for
      ``pdf_data``.
    """
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randrange_returns(monkeypatch, randrange_drawn)
    conventional_slot_of_returns(monkeypatch, REAL_CASE_SLOTS)

    response = client.get(url)

    assert response.status_code == status
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if not expected_json else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json:
        assert response.json() == expected_json
    else:
        assert pdf_text(response.content) == pdf_text(
            render_sorting_figures(
                questions=pdf_data["questions"],
                slot_of=pdf_data["slot_of"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
                word_list=pdf_data["word_list"],
            )
        )
