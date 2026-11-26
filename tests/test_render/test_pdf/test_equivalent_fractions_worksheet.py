"""
Tests for the equivalent fractions worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built with its response, written out from
a real sheet's questions so every form and picture appears.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/equivalent_fractions_worksheet_pdf_expecteds.txt``. The text includes every question
with its fractions in their styles and boxes to fill, the pictures in a row or one above the
other (strips, grids, circles, groups, number lines, the fraction wall, wholes drawn to scale
beside a scale), the letters under a models question's pictures, the circles and lines to write
in, two column problems side by side and wide ones alone, the lettered choices in rows and
wrapped, the lettered pictures, the answer lines, the answer bank, the pattern, the answer key
and the page breaks. To regenerate sections after an intended change, uncomment the
``write_section`` lines in ``test_pdf_draws_the_expected_text`` and run it (``-k`` selects
cases).
"""

from collections.abc import Sequence

import pytest

from core.drawn_objects import DrawnObject
from core.equivalent_fractions.data import (
    Claim,
    EquivalentFractionsQuestion,
    ExplainKind,
    ExplainQuestionData,
    FindForm,
    FindQuestionData,
    ModelsQuestionData,
    PointChoice,
    Reason,
    ShowForm,
    ShowQuestionData,
    SizeChoice,
    SizeReason,
    Statement,
    TwoForm,
    TwoQuestionData,
)
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES
from core.fraction_models.area_models import (
    AreaModel,
    Circle,
    ConcaveOctagon,
    FractionWall,
    Grid,
    RadialPartition,
    RegularPolygon,
    Strip,
    equal_sizes,
)
from core.fraction_models.number_lines import FractionLine, LengthUnit, LinePoint, TickLabels
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice, Question
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.helpers import GOLDENS, pdf_text, read_sections, render_equivalent_fractions

EXPECTED = GOLDENS / "equivalent_fractions_worksheet_pdf_expecteds.txt"
STACKED, SLASH, SLANTED = FractionStyle


def _f(numerator: int, denominator: int, style: FractionStyle = STACKED) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


# A written sheet: a group, a strip with the given pictured, a circle and a line to show a
# fraction on; models to circle, pictured and alone; boxes to fill, beside a wall, alone and
# under lines; fractions to circle; two fractions for a line, a group, a grid, a circle and a
# strip, in each blank form; explanations of two strips, a point, wholes to scale (squares, and a
# hexagon and its piece), a distance story, a claim on chocolate bars and a pizza story
WRITTEN: list[EquivalentFractionsQuestion] = [
    Question(
        ShowQuestionData(
            _f(6, 8, SLASH),
            None,
            ShowForm.CUT,
            ObjectGroup(DrawnObject.LEAF, 4, 4),
            None,
            (),
            _f(3, 4, SLASH),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(6, 8, SLASH),
            AreaModel(Strip(equal_sizes(8)), frozenset(range(6))),
            ShowForm.NAMED,
            AreaModel(Strip(equal_sizes(1))),
            None,
            (),
            _f(3, 4, SLASH),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(2, 6),
            None,
            ShowForm.OPEN,
            AreaModel(RadialPartition(Circle(), equal_sizes(1))),
            None,
            (_f(3, 9), _f(4, 12)),
            _f(1, 3),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(4, 4, SLANTED), None, ShowForm.CUT, FractionLine(6), None, (), _f(6, 6, SLANTED)
        ),
        FreeResponse(),
    ),
    Question(
        ModelsQuestionData(
            (_f(3, 4, SLANTED), _f(3, 8, SLANTED), _f(1, 4, SLANTED), _f(6, 8, SLANTED)),
            (
                AreaModel(Grid(2, 2), frozenset(range(3))),
                AreaModel(Grid(2, 4), frozenset(range(3))),
                AreaModel(Grid(2, 2), frozenset(range(1))),
                AreaModel(Grid(2, 4), frozenset(range(6))),
            ),
            (0, 3),
        ),
        FreeResponse(),
    ),
    Question(
        ModelsQuestionData((_f(4, 4), _f(3, 3), _f(3, 4), _f(4, 6)), (), (0, 1)), FreeResponse()
    ),
    Question(
        FindQuestionData(
            _f(2, 3),
            FindForm.BOX,
            True,
            (),
            (),
            FractionWall((1, 2, 3, 4, 6, 8), False),
            (_f(4, 6),),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(_f(1, 3, SLASH), FindForm.BOX, False, (), (), None, (_f(2, 6, SLASH),)),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(2, 6),
            FindForm.BOX,
            True,
            (),
            (FractionLine(6, 1, TickLabels.WHOLES, None, (), 0, None, 2), FractionLine(3)),
            None,
            (_f(1, 3),),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(1, 2, SLANTED),
            FindForm.EVERY,
            True,
            (
                _f(1, 4, SLANTED),
                _f(3, 8, SLANTED),
                _f(4, 8, SLANTED),
                _f(2, 4, SLANTED),
                _f(3, 6, SLANTED),
            ),
            (),
            None,
            (_f(4, 8, SLANTED), _f(2, 4, SLANTED), _f(3, 6, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            FractionLine(4, 1, TickLabels.WHOLES, None, (LinePoint(4, "K"),)),
            "K",
            TwoForm.BLANKS,
            (_f(4, 4, SLANTED), _f(8, 8, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            ObjectGroup(DrawnObject.BANANA, 8, 2, frozenset(range(4))),
            None,
            TwoForm.TOP,
            (_f(4, 8, SLANTED), _f(2, 4, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            AreaModel(Grid(4, 2), frozenset(range(2))),
            None,
            TwoForm.BOTTOM,
            (_f(2, 8, SLANTED), _f(1, 4, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            AreaModel(RadialPartition(RegularPolygon(4), equal_sizes(8)), frozenset(range(2))),
            None,
            TwoForm.ASK,
            (_f(2, 8), _f(1, 4)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            AreaModel(Strip(equal_sizes(8)), frozenset(range(2))),
            None,
            TwoForm.READ,
            (_f(2, 8, SLANTED), _f(1, 4, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.PAIR,
            (_f(7, 8), _f(1, 2)),
            (
                AreaModel(Strip(equal_sizes(8)), frozenset(range(7))),
                AreaModel(Strip(equal_sizes(2)), frozenset(range(1))),
            ),
            None,
            None,
            None,
            None,
            (Reason.PART_COUNTS, Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT),
            Statement(False, Reason.DIFFERENT_AMOUNT),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.POINT,
            (_f(3, 6), _f(1, 2)),
            (FractionLine(6, 1, TickLabels.WHOLES, None, (LinePoint(3, "P"),)),),
            None,
            None,
            None,
            None,
            (Reason.SAME_AMOUNT, Reason.SAME_PARTS, Reason.SAME_SHADED),
            PointChoice((_f(3, 6), _f(1, 2)), Reason.SAME_AMOUNT),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.SAME_SIZE,
            (_f(1, 6, SLANTED), _f(1, 3, SLANTED)),
            (
                AreaModel(Grid(2, 3), frozenset(range(1))),
                AreaModel(Grid(1, 3), frozenset(range(1))),
            ),
            None,
            None,
            None,
            None,
            (),
            SizeChoice(True, SizeReason.SAME_AMOUNT),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.SAME_SIZE,
            (_f(1, 3, SLANTED), _f(2, 6, SLANTED)),
            (
                AreaModel(
                    RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                    frozenset(range(1)),
                    frozenset({3, 4, 5}),
                ),
                AreaModel(
                    RadialPartition(RegularPolygon(6, True), equal_sizes(6)), frozenset(range(2))
                ),
            ),
            None,
            None,
            None,
            None,
            (),
            SizeChoice(False, SizeReason.DIFFERENT_SIZES),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.STORY,
            (_f(2, 8, SLANTED), _f(1, 4, SLANTED)),
            (
                FractionLine(8, 1, TickLabels.WHOLES, LengthUnit.METER, (LinePoint(2),)),
                FractionLine(4, 1, TickLabels.WHOLES, LengthUnit.METER, (LinePoint(1),)),
            ),
            len(DISTANCE_STORIES) - 7,
            ("Palmer", "Ravi"),
            LengthUnit.METER,
            None,
            (Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT, Reason.PART_COUNTS),
            Statement(True, Reason.SAME_AMOUNT),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.CLAIM,
            (_f(3, 4, SLASH), _f(6, 8, SLASH)),
            (
                AreaModel(Grid(2, 2), frozenset(range(3)), frozenset(), DrawnObject.CHOCOLATE_BAR),
                AreaModel(Grid(2, 4), frozenset(range(6)), frozenset(), DrawnObject.CHOCOLATE_BAR),
            ),
            len(WHOLE_STORIES) - 4,
            ("Ravi", "Jonah"),
            None,
            Claim.MORE_TOP,
            (Reason.SAME_AMOUNT, Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS),
            Statement(True, Reason.SAME_AMOUNT),
        ),
        FreeResponse(),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.STORY,
            (_f(3, 8), _f(3, 3)),
            (
                AreaModel(
                    RadialPartition(Circle(), equal_sizes(8)),
                    frozenset(range(3)),
                    frozenset(),
                    DrawnObject.PIZZA,
                ),
                AreaModel(
                    RadialPartition(Circle(), equal_sizes(3)),
                    frozenset(range(3)),
                    frozenset(),
                    DrawnObject.PIZZA,
                ),
            ),
            len(WHOLE_STORIES) - 2,
            ("Elly", "Jamal"),
            None,
            None,
            (Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS, Reason.SAME_AMOUNT),
            Statement(False, Reason.DIFFERENT_AMOUNT),
        ),
        FreeResponse(),
    ),
]

# The same kinds with choices, in black and white: pictures to choose, pairs of letters,
# fractions, lists, "All of these" and "None of these", pairs of fractions, five to choose two
# from, and statements
CHOICES: list[EquivalentFractionsQuestion] = [
    Question(
        ShowQuestionData(
            _f(2, 4, SLANTED),
            AreaModel(Grid(2, 2), frozenset(range(2))),
            ShowForm.CHOOSE,
            None,
            AreaModel(Grid(2, 4), frozenset(range(4))),
            (),
            _f(4, 8, SLANTED),
        ),
        MultipleChoice(
            (
                AreaModel(Grid(2, 4), frozenset(range(2))),
                AreaModel(Grid(2, 4), frozenset(range(3))),
                AreaModel(Grid(2, 4), frozenset(range(4))),
                AreaModel(Grid(2, 3), frozenset(range(4))),
            ),
            frozenset({2}),
        ),
    ),
    Question(
        ShowQuestionData(
            _f(6, 8),
            None,
            ShowForm.CHOOSE,
            None,
            ObjectGroup(DrawnObject.CUPCAKE, 4, 4, frozenset(range(3))),
            (),
            _f(3, 4),
        ),
        MultipleChoice(
            (
                ObjectGroup(DrawnObject.CUPCAKE, 4, 4, frozenset(range(2))),
                ObjectGroup(DrawnObject.CUPCAKE, 4, 4, frozenset(range(3))),
                ObjectGroup(DrawnObject.CUPCAKE, 8, 4, frozenset(range(5))),
                ObjectGroup(DrawnObject.CUPCAKE, 8, 4, frozenset(range(7))),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        ShowQuestionData(
            _f(6, 8, SLANTED),
            None,
            ShowForm.CHOOSE,
            None,
            FractionLine(4, 1, TickLabels.WHOLES, None, (LinePoint(3),)),
            (),
            _f(3, 4, SLANTED),
        ),
        MultipleChoice(
            (
                FractionLine(8, 1, TickLabels.WHOLES, None, (LinePoint(3),)),
                FractionLine(4, 1, TickLabels.WHOLES, None, (LinePoint(3),)),
                FractionLine(4, 1, TickLabels.WHOLES, None, (LinePoint(4),)),
                FractionLine(6, 1, TickLabels.WHOLES, None, (LinePoint(3),)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        ModelsQuestionData(
            (_f(6, 8, SLASH), _f(1, 4, SLASH), _f(1, 8, SLASH), _f(2, 8, SLASH)),
            (
                AreaModel(RadialPartition(Circle(), equal_sizes(8)), frozenset(range(6))),
                AreaModel(RadialPartition(Circle(), equal_sizes(4)), frozenset(range(1))),
                AreaModel(RadialPartition(Circle(), equal_sizes(8)), frozenset(range(1))),
                AreaModel(RadialPartition(Circle(), equal_sizes(8)), frozenset(range(2))),
            ),
            (1, 3),
        ),
        MultipleChoice(((2, 3), (1, 2), (1, 3), (0, 1)), frozenset({2})),
    ),
    Question(
        ModelsQuestionData(
            (_f(2, 8, SLASH), _f(6, 8, SLASH), _f(6, 6, SLASH), _f(3, 4, SLASH)), (), (1, 3)
        ),
        MultipleChoice(((1, 2), (1, 3), (2, 3), (0, 1)), frozenset({1})),
    ),
    Question(
        FindQuestionData(
            _f(1, 2),
            FindForm.WHICH,
            True,
            (),
            (
                AreaModel(Strip(equal_sizes(2)), frozenset(range(1))),
                AreaModel(Strip(equal_sizes(8))),
            ),
            None,
            (_f(4, 8),),
        ),
        MultipleChoice((_f(5, 6), _f(4, 8), _f(1, 4), _f(3, 8)), frozenset({1})),
    ),
    Question(
        FindQuestionData(
            _f(4, 8),
            FindForm.LIST,
            True,
            (),
            (),
            FractionWall((1, 2, 3, 4, 6, 8), False),
            (_f(1, 2), _f(2, 4), _f(3, 6)),
        ),
        MultipleChoice(
            (
                (_f(2, 2), _f(3, 4), _f(4, 6)),
                (_f(1, 2), _f(2, 4), _f(3, 6)),
                (_f(2, 3), _f(3, 4), _f(5, 6)),
                (_f(1, 2), _f(2, 3), _f(3, 4)),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        FindQuestionData(
            _f(1, 3, SLANTED),
            FindForm.EVERY,
            True,
            (_f(6, 8, SLANTED), _f(1, 8, SLANTED), _f(2, 3, SLANTED)),
            (),
            None,
            (),
        ),
        MultipleChoice(
            (_f(6, 8, SLANTED), _f(1, 8, SLANTED), _f(2, 3, SLANTED), "None of these"),
            frozenset({3}),
        ),
    ),
    Question(
        FindQuestionData(
            _f(2, 4, SLASH),
            FindForm.EVERY,
            True,
            (_f(4, 8, SLASH), _f(3, 4, SLASH), _f(2, 3, SLASH)),
            (),
            None,
            (_f(4, 8, SLASH),),
        ),
        MultipleChoice(
            (_f(4, 8, SLASH), _f(3, 4, SLASH), _f(2, 3, SLASH), "None of these"),
            frozenset(range(1)),
        ),
    ),
    Question(
        TwoQuestionData(
            FractionLine(6, 1, TickLabels.WHOLES, None, (LinePoint(6, "Z"),)),
            "Z",
            TwoForm.PAIRS,
            (_f(6, 6, SLANTED), _f(8, 8, SLANTED)),
        ),
        MultipleChoice(
            (
                (_f(6, 6, SLANTED), _f(8, 8, SLANTED)),
                (_f(5, 6, SLANTED), _f(10, 12, SLANTED)),
                (_f(6, 6, SLANTED), _f(7, 8, SLANTED)),
                (_f(5, 6, SLANTED), _f(8, 8, SLANTED)),
            ),
            frozenset(range(1)),
        ),
    ),
    Question(
        TwoQuestionData(
            ObjectGroup(DrawnObject.TURTLE, 6, 2, frozenset(range(2))),
            None,
            TwoForm.SELECT,
            (_f(2, 6, SLANTED), _f(1, 3, SLANTED)),
        ),
        MultipleChoice(
            (
                _f(1, 2, SLANTED),
                _f(1, 3, SLANTED),
                _f(2, 3, SLANTED),
                _f(2, 6, SLANTED),
                _f(2, 4, SLANTED),
            ),
            frozenset({1, 3}),
        ),
    ),
    Question(
        TwoQuestionData(
            AreaModel(Grid(2, 4), frozenset({0, 4})), None, TwoForm.EVERY, (_f(2, 8), _f(1, 4))
        ),
        MultipleChoice((_f(1, 4), _f(2, 6), _f(3, 8), "None of these"), frozenset(range(1))),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.PAIR,
            (_f(2, 8, SLASH), _f(1, 4, SLASH)),
            (
                AreaModel(RadialPartition(RegularPolygon(4), equal_sizes(8)), frozenset(range(2))),
                AreaModel(RadialPartition(RegularPolygon(4), equal_sizes(4)), frozenset(range(1))),
            ),
            None,
            None,
            None,
            None,
            (Reason.PART_COUNTS, Reason.SAME_AMOUNT, Reason.DIFFERENT_AMOUNT),
            Statement(True, Reason.SAME_AMOUNT),
        ),
        MultipleChoice(
            (
                Statement(False, Reason.SHADED_COUNTS),
                Statement(True, Reason.SAME_AMOUNT),
                Statement(False, Reason.PART_COUNTS),
                Statement(True, Reason.SAME_SIDE),
            ),
            frozenset({1}),
        ),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.POINT,
            (_f(2, 6), _f(1, 3)),
            (FractionLine(6, 1, TickLabels.WHOLES, None, (LinePoint(2, "Z"),)),),
            None,
            None,
            None,
            None,
            (Reason.SAME_SHADED, Reason.SAME_PARTS, Reason.SAME_AMOUNT),
            PointChoice((_f(2, 6), _f(1, 3)), Reason.SAME_AMOUNT),
        ),
        MultipleChoice(
            (
                PointChoice((_f(2, 6), _f(1, 3)), Reason.SAME_AMOUNT),
                PointChoice((_f(3, 6), _f(1, 3)), Reason.SAME_AMOUNT),
                PointChoice((_f(2, 6), _f(2, 2)), Reason.SAME_SHADED),
                PointChoice((_f(3, 6), _f(2, 6)), Reason.SAME_PARTS),
            ),
            frozenset(range(1)),
        ),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.SAME_SIZE,
            (_f(3, 4, SLASH), _f(3, 6, SLASH)),
            (
                AreaModel(
                    RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                    frozenset(range(3)),
                    frozenset({4, 5}),
                ),
                AreaModel(
                    RadialPartition(RegularPolygon(6, True), equal_sizes(6)), frozenset(range(3))
                ),
            ),
            None,
            None,
            None,
            None,
            (),
            SizeChoice(True, SizeReason.SAME_AMOUNT),
        ),
        MultipleChoice(
            (
                SizeChoice(False, SizeReason.MORE_PARTS),
                SizeChoice(True, SizeReason.SAME_FRACTION),
                SizeChoice(False, SizeReason.NOT_EQUIVALENT),
                SizeChoice(True, SizeReason.SAME_AMOUNT),
            ),
            frozenset({3}),
        ),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.CLAIM,
            (_f(1, 2, SLASH), _f(1, 6, SLASH)),
            (
                FractionLine(2, 1, TickLabels.WHOLES, LengthUnit.KILOMETER, (), 1),
                FractionLine(6, 1, TickLabels.WHOLES, LengthUnit.KILOMETER, (), 1),
            ),
            len(DISTANCE_STORIES) - 4,
            ("Maria", "Noah"),
            LengthUnit.KILOMETER,
            Claim.SAME_TOP,
            (Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS, Reason.SAME_AMOUNT),
            Statement(False, Reason.DIFFERENT_AMOUNT),
        ),
        MultipleChoice(
            (
                Statement(False, Reason.DIFFERENT_AMOUNT),
                Statement(True, Reason.SAME_SHADED),
                Statement(False, Reason.PART_COUNTS),
                Statement(True, Reason.SAME_AMOUNT),
            ),
            frozenset(range(1)),
        ),
    ),
    Question(
        ExplainQuestionData(
            ExplainKind.STORY,
            (_f(5, 8, SLANTED), _f(1, 4, SLANTED)),
            (
                AreaModel(Grid(2, 4), frozenset(range(5))),
                AreaModel(Grid(2, 2), frozenset(range(1))),
            ),
            len(WHOLE_STORIES) - 8,
            ("Chen", "Sofia"),
            None,
            None,
            (Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT, Reason.PART_COUNTS),
            Statement(False, Reason.DIFFERENT_AMOUNT),
        ),
        MultipleChoice(
            (
                Statement(False, Reason.PART_COUNTS),
                Statement(False, Reason.DIFFERENT_AMOUNT),
                Statement(True, Reason.MORE_SHADED),
                Statement(True, Reason.SAME_AMOUNT),
            ),
            frozenset({1}),
        ),
    ),
]

# A real tiles sheet: pictures to find in the bank, boxes to fill, two fractions for one picture,
# and the "all of them" and "none of them" pair
TILES: list[EquivalentFractionsQuestion] = [
    Question(
        TwoQuestionData(
            FractionLine(6, 1, TickLabels.WHOLES, None, (LinePoint(2, "R"),)),
            "R",
            TwoForm.TOP,
            (_f(2, 6), _f(1, 3)),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(6, 6, SLASH),
            FindForm.BOX,
            False,
            (),
            (AreaModel(Grid(2, 3), frozenset(range(6))),),
            None,
            (_f(8, 8, SLASH),),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(8, 8, SLASH),
            FindForm.BOX,
            False,
            (),
            (AreaModel(Strip(equal_sizes(8)), frozenset(range(8))),),
            None,
            (_f(2, 2, SLASH),),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(6, 8),
            None,
            ShowForm.CHOOSE,
            None,
            AreaModel(RadialPartition(Circle(), equal_sizes(4)), frozenset(range(3))),
            (),
            _f(3, 4),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(4, 4, SLASH),
            FindForm.BOX,
            True,
            (),
            (
                AreaModel(Strip(equal_sizes(4)), frozenset(range(4))),
                AreaModel(Strip(equal_sizes(6))),
            ),
            None,
            (_f(6, 6, SLASH),),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(2, 4, SLANTED),
            None,
            ShowForm.CHOOSE,
            None,
            AreaModel(RadialPartition(ConcaveOctagon(), equal_sizes(8)), frozenset(range(4))),
            (),
            _f(4, 8, SLANTED),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            FractionLine(3, 1, TickLabels.WHOLES, None, (LinePoint(1, "P"),)),
            "P",
            TwoForm.BOTTOM,
            (_f(1, 3, SLANTED), _f(2, 6, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        TwoQuestionData(
            AreaModel(Strip(equal_sizes(8)), frozenset(range(8))),
            None,
            TwoForm.READ,
            (_f(8, 8), _f(4, 4)),
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(1, 4),
            None,
            ShowForm.CHOOSE,
            None,
            AreaModel(Grid(2, 4), frozenset(range(2))),
            (),
            _f(2, 8),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(3, 6, SLANTED),
            FindForm.EVERY,
            True,
            (_f(2, 4, SLANTED), _f(4, 8, SLANTED), _f(1, 2, SLANTED)),
            (),
            None,
            (_f(2, 4, SLANTED), _f(4, 8, SLANTED), _f(1, 2, SLANTED)),
        ),
        FreeResponse(),
    ),
    Question(
        FindQuestionData(
            _f(6, 8), FindForm.EVERY, True, (_f(7, 8), _f(2, 4), _f(1, 3)), (), None, ()
        ),
        FreeResponse(),
    ),
    Question(
        ShowQuestionData(
            _f(4, 6, SLASH),
            None,
            ShowForm.CHOOSE,
            None,
            AreaModel(Strip(equal_sizes(3)), frozenset(range(2))),
            (),
            _f(2, 3, SLASH),
        ),
        FreeResponse(),
    ),
]


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key", "black_and_white", "title", "label"),
    [
        ("written", WRITTEN, None, True, False, "Equivalent Fractions", "Sheet A"),
        ("choices_black_and_white", CHOICES, None, True, True, "Equivalent Fractions", "Sheet A"),
        (
            "tiles",
            TILES,
            (0, 1, 6, 7, 2, 3, 8, 9, 4, 5, 10, 11),
            True,
            False,
            "Equivalent Fractions",
            "Sheet A",
        ),
        ("other_title_and_label", WRITTEN[:2], None, False, False, "Equivalent", "Day 2"),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[EquivalentFractionsQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
    black_and_white: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``equivalent_fractions_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, its pictures or wall, the work under them,
    its lettered choices or pictures, its answer line, the rows of problems and their page
    breaks, the answer bank and pattern, the answer key with each problem's fractions in their
    style, the shading's colour, and the title and label.
    """
    actual = pdf_text(
        render_equivalent_fractions(
            questions, slot_of, answer_key, title, label, black_and_white=black_and_white
        )
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)
