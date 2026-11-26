"""
Tests for the wording of equivalent fractions questions: each question in each form, the lines
of work under it, its labels, the answer key, its choices as written, and its tile answer.
"""

import pytest

from core.drawn_objects import DrawnObject
from core.equivalent_fractions.data import (
    ALL_OF_THESE,
    Claim,
    EquivalentFractionsQuestionData,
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
from core.equivalent_fractions.representation import (
    answer_line,
    choice_pieces,
    equivalent_fractions_tile_question,
    labels,
    noun,
    question,
    solution,
    tile_answer,
    work,
)
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES
from core.fraction_models.area_models import (
    AreaModel,
    Circle,
    FractionWall,
    Grid,
    RadialPartition,
    RegularPolygon,
    Strip,
    equal_sizes,
)
from core.fraction_models.number_lines import FractionLine, LengthUnit, LinePoint, Mark, TickLabels
from core.fraction_models.object_groups import ObjectGroup
from core.fraction_models.pictures import Picture
from core.self_check_tiles import TileQuestion
from core.written_numbers import FractionBlank, Pieces, UnreducedFraction

POSTER, PIZZA = len(WHOLE_STORIES) - 1, len(WHOLE_STORIES) - 2
WALK, FROG = len(DISTANCE_STORIES) - 1, len(DISTANCE_STORIES) - 8
CIRCLE_WORDS = "Circle the words that make the sentence true."
HEXAGON = RegularPolygon(6, on_corner=True)


def _f(numerator: int, denominator: int) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator)


def _strip(parts: int, shaded: int = 0) -> AreaModel:
    """Return a strip of ``parts`` equal parts, the first ``shaded`` of them shaded."""
    return AreaModel(Strip(equal_sizes(parts)), frozenset(range(shaded)))


def _circle(parts: int, shaded: int = 0) -> AreaModel:
    """Return a circle of ``parts`` equal parts, the first ``shaded`` of them shaded."""
    return AreaModel(RadialPartition(Circle(), equal_sizes(parts)), frozenset(range(shaded)))


def _grid(rows: int, columns: int, shaded: int = 0) -> AreaModel:
    """Return a grid, its first ``shaded`` squares shaded."""
    return AreaModel(Grid(rows, columns), frozenset(range(shaded)))


def _counters(count: int, per_row: int, shaded: int = 0) -> ObjectGroup:
    """Return a group of counters, its first ``shaded`` shaded."""
    return ObjectGroup(DrawnObject.COUNTER, count, per_row, frozenset(range(shaded)))


def _hexagon(shaded: int, kept: int = 6) -> AreaModel:
    """Return a hexagon of 6 triangles, or a piece of one keeping its first ``kept``."""
    return AreaModel(
        RadialPartition(HEXAGON, equal_sizes(6)),
        frozenset(range(shaded)),
        frozenset(range(kept, 6)),
    )


def _point(parts: int, tick: int, letter: str | None = None) -> FractionLine:
    """Return a number line with one point."""
    return FractionLine(parts, points=(LinePoint(tick, letter),))


STAR_LINE = FractionLine(4, labels=TickLabels.EVERY_TICK, points=(LinePoint(3, mark=Mark.STAR),))
REASONS = (Reason.SAME_AMOUNT, Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS)
STRIPS = (_strip(4, 3), _strip(8, 6))
LINES = (_point(4, 3, "A"), _point(8, 6, "B"))


def _explain(
    kind: ExplainKind,
    fractions: tuple[UnreducedFraction, UnreducedFraction],
    pictures: tuple[Picture, ...],
    answer: Statement | PointChoice | SizeChoice,
    story: int | None = None,
    unit: LengthUnit | None = None,
    claim: Claim | None = None,
    offered: tuple[Reason, ...] = REASONS,
) -> ExplainQuestionData:
    """Return an explain question's data, Ana and Ben's in a story."""
    names = None if story is None else ("Ana", "Ben")
    return ExplainQuestionData(
        kind, fractions, pictures, story, names, unit, claim, offered, answer
    )


EQUIVALENT = Statement(True, Reason.SAME_AMOUNT)
NOT_EQUIVALENT = Statement(False, Reason.DIFFERENT_AMOUNT)


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "expected_question", "expected_work"),
    [
        # show: on tiles, find the picture in the bank
        (
            ShowQuestionData(_f(4, 6), None, ShowForm.CHOOSE, None, _strip(3, 2), (), _f(2, 3)),
            False,
            True,
            ("Find the picture that shows a fraction equivalent to ", _f(4, 6), "."),
            (),
        ),
        # choose the picture, the given fraction pictured or written
        (
            ShowQuestionData(
                _f(3, 4), _circle(4, 3), ShowForm.CHOOSE, None, _circle(8, 6), (), _f(6, 8)
            ),
            True,
            False,
            ("The first circle shows a fraction. Which circle shows an equivalent fraction?",),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), STAR_LINE, ShowForm.CHOOSE, None, _point(8, 6), (), _f(6, 8)
            ),
            True,
            False,
            (
                "The star on the first number line shows a fraction. Which number line shows an "
                "equivalent fraction?",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CHOOSE, None, _circle(8, 6), (), _f(6, 8)),
            True,
            False,
            ("Which circle shows a fraction equivalent to ", _f(3, 4), "?"),
            (),
        ),
        # the given pictured first, then a whole cut, named or open
        (
            ShowQuestionData(
                _f(3, 4), _counters(4, 4, 3), ShowForm.CUT, _counters(8, 4), None, (), _f(6, 8)
            ),
            False,
            False,
            (
                "The first group shows a fraction. Shade the second group to show an equivalent "
                "fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), _strip(4, 3), ShowForm.CUT, _strip(8), None, (), _f(6, 8)),
            False,
            False,
            (
                "The first strip shows a fraction. The second strip is cut into 8 equal parts. "
                "Shade it to show an equivalent fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), STAR_LINE, ShowForm.CUT, FractionLine(8), None, (), _f(6, 8)
            ),
            False,
            False,
            (
                "The star on the first number line shows a fraction. The second number line is "
                "divided into eighths. Mark and label on it to show an equivalent fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), _strip(4, 3), ShowForm.NAMED, _strip(1), None, (), _f(6, 8)),
            False,
            False,
            (
                "The first strip shows a fraction. Divide the second strip into 8 equal parts. "
                "Then shade it to show an equivalent fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), STAR_LINE, ShowForm.NAMED, FractionLine(1), None, (), _f(6, 8)
            ),
            False,
            False,
            (
                "The star on the first number line shows a fraction. Divide the second number line "
                "into eighths. Then mark and label on it to show an equivalent fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), _circle(4, 3), ShowForm.OPEN, _circle(1), None, (_f(9, 12),), _f(6, 8)
            ),
            False,
            False,
            (
                "The first circle shows a fraction. Divide the second circle into a different "
                "number of equal parts. Then shade it to show an equivalent fraction.",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), STAR_LINE, ShowForm.OPEN, FractionLine(1), None, (_f(9, 12),), _f(6, 8)
            ),
            False,
            False,
            (
                "The star on the first number line shows a fraction. Divide the second number line "
                "into a different number of equal parts. Then mark and label on it to show an "
                "equivalent fraction.",
            ),
            (),
        ),
        # the given written
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CUT, _counters(8, 4), None, (), _f(6, 8)),
            False,
            False,
            ("Shade the counters to show a fraction equivalent to ", _f(3, 4), "."),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CUT, FractionLine(8), None, (), _f(6, 8)),
            False,
            False,
            (
                "The number line is divided into eighths. Mark and label the fraction equivalent "
                "to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CUT, _grid(2, 4), None, (), _f(6, 8)),
            False,
            False,
            (
                "The rectangle is cut into 8 equal parts. Shade it to show a fraction equivalent "
                "to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.NAMED, _strip(1), None, (), _f(6, 8)),
            False,
            False,
            (
                "Divide the strip into 8 equal parts. Shade it to show a fraction equivalent to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.NAMED, FractionLine(1), None, (), _f(6, 8)),
            False,
            False,
            (
                "Divide the number line into eighths. Mark and label the fraction equivalent to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), None, ShowForm.OPEN, _circle(1), None, (_f(9, 12),), _f(6, 8)
            ),
            False,
            False,
            (
                "Divide the circle into a different number of equal parts. Shade it to show a "
                "fraction equivalent to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        (
            ShowQuestionData(
                _f(3, 4), None, ShowForm.OPEN, FractionLine(1), None, (_f(9, 12),), _f(6, 8)
            ),
            False,
            False,
            (
                "Divide the number line into a different number of equal parts. Mark and label a "
                "fraction equivalent to ",
                _f(3, 4),
                ".",
            ),
            (),
        ),
        # models: written alone, with fractions to circle
        (
            ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)),
            False,
            False,
            ("Circle the two fractions that are equivalent.",),
            ((_f(3, 4), "        ", _f(3, 8), "        ", _f(6, 8), "        ", _f(1, 4)),),
        ),
        (
            ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)),
            True,
            False,
            ("Which two fractions are equivalent?",),
            (),
        ),
        # pictured
        (
            ModelsQuestionData(
                (_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)),
                (_strip(4, 3), _strip(8, 3), _strip(8, 6), _strip(4, 1)),
                (0, 2),
            ),
            False,
            False,
            ("Circle the letters of the two models that show equivalent fractions.",),
            (),
        ),
        (
            ModelsQuestionData(
                (_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)),
                (_point(4, 3), _point(8, 3), _point(8, 6), _point(4, 1)),
                (0, 2),
            ),
            True,
            False,
            ("Which two number lines show equivalent fractions?",),
            (),
        ),
        # find: a box to fill, on tiles in the question, written under the pictures
        (
            FindQuestionData(_f(3, 4), FindForm.BOX, True, (), (), None, (_f(6, 8),)),
            False,
            True,
            ("Find the fraction that completes ", _f(3, 4), " = ", FractionBlank(None, 8), "."),
            (),
        ),
        (
            FindQuestionData(
                _f(3, 4), FindForm.BOX, True, (), (), FractionWall((1, 4, 8), False), (_f(6, 8),)
            ),
            False,
            False,
            ("Use the fraction strips. Write the missing number.",),
            ((_f(3, 4), " = ", FractionBlank(None, 8)),),
        ),
        # the denominator missing, the given fraction's picture alone
        (
            FindQuestionData(_f(3, 4), FindForm.BOX, False, (), (_strip(4, 3),), None, (_f(6, 8),)),
            False,
            False,
            ("Use the models. Write the missing number.",),
            ((_f(3, 4), " = ", FractionBlank(6, None)),),
        ),
        (
            FindQuestionData(
                _f(3, 4), FindForm.BOX, True, (), (_point(4, 3), FractionLine(8)), None, (_f(6, 8),)
            ),
            False,
            True,
            (
                "Use the number lines. Find the fraction that completes ",
                _f(3, 4),
                " = ",
                FractionBlank(None, 8),
                ".",
            ),
            (),
        ),
        # which fraction, which list, and which of these
        (
            FindQuestionData(
                _f(3, 4), FindForm.WHICH, True, (), (_circle(4, 3), _circle(8)), None, (_f(6, 8),)
            ),
            True,
            False,
            ("Use the models. Which fraction is equivalent to ", _f(3, 4), "?"),
            (),
        ),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.LIST,
                True,
                (),
                (),
                FractionWall((1, 2, 4, 6, 8), False),
                (_f(2, 4), _f(3, 6), _f(4, 8)),
            ),
            True,
            False,
            (
                "Use the fraction strips. Which list shows only fractions equivalent to ",
                _f(1, 2),
                "?",
            ),
            (),
        ),
        (
            FindQuestionData(
                _f(1, 2), FindForm.EVERY, True, (_f(2, 4), _f(1, 3), _f(4, 8)), (), None, ()
            ),
            False,
            True,
            (
                "Which of these are equivalent to ",
                _f(1, 2),
                ": ",
                _f(2, 4),
                ", ",
                _f(1, 3),
                ", ",
                _f(4, 8),
                "?",
            ),
            (),
        ),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.EVERY,
                True,
                (_f(2, 4), _f(1, 3), _f(2, 3)),
                (),
                None,
                (_f(2, 4),),
            ),
            True,
            False,
            ("Which fraction is equivalent to ", _f(1, 2), "?"),
            (),
        ),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.EVERY,
                True,
                (_f(2, 4), _f(1, 3), _f(4, 8), _f(2, 3), _f(3, 6)),
                (),
                None,
                (_f(2, 4), _f(4, 8), _f(3, 6)),
            ),
            False,
            False,
            ("Circle every fraction equivalent to ", _f(1, 2), "."),
            (
                (
                    _f(2, 4),
                    "        ",
                    _f(1, 3),
                    "        ",
                    _f(4, 8),
                    "        ",
                    _f(2, 3),
                    "        ",
                    _f(3, 6),
                ),
            ),
        ),
        # two fractions: each form, of a point and of a shaded whole or group
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.BLANKS, (_f(1, 4), _f(2, 8))),
            False,
            False,
            (
                "Point P can represent ",
                FractionBlank(None, 4),
                " and ",
                FractionBlank(None, 8),
                ".",
            ),
            (),
        ),
        (
            TwoQuestionData(_grid(2, 4, 2), None, TwoForm.BLANKS, (_f(2, 8), _f(1, 4))),
            False,
            False,
            (
                "The shaded part of the rectangle shows ",
                FractionBlank(None, 8),
                " and ",
                FractionBlank(None, 4),
                ".",
            ),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.TOP, (_f(1, 4), _f(2, 8))),
            False,
            True,
            ("Point P can represent ", _f(1, 4), " and ", FractionBlank(None, 8), "."),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.BOTTOM, (_f(1, 4), _f(2, 8))),
            False,
            False,
            ("Point P can represent ", _f(1, 4), " and ", FractionBlank(2, None), "."),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.ASK, (_f(1, 4), _f(2, 8))),
            False,
            False,
            (
                "Point P can represent ",
                _f(1, 4),
                ". What fraction in eighths can it also represent?",
            ),
            (),
        ),
        (
            TwoQuestionData(_grid(2, 4, 2), None, TwoForm.ASK, (_f(2, 8), _f(1, 4))),
            False,
            True,
            (
                "The shaded part of the rectangle shows ",
                _f(2, 8),
                ". What fraction in fourths does it also show?",
            ),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.READ, (_f(1, 4), _f(2, 8))),
            False,
            False,
            ("Write the fraction in eighths that point P can represent.",),
            (),
        ),
        (
            TwoQuestionData(_counters(8, 4, 2), None, TwoForm.READ, (_f(2, 8), _f(1, 4))),
            False,
            False,
            ("Write the fraction in fourths that the shaded part of the group shows.",),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.PAIRS, (_f(1, 4), _f(2, 8))),
            True,
            False,
            ("Which two fractions can point P represent?",),
            (),
        ),
        (
            TwoQuestionData(_strip(8, 2), None, TwoForm.PAIRS, (_f(2, 8), _f(1, 4))),
            True,
            False,
            ("Which two fractions does the shaded part of the strip show?",),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.SELECT, (_f(1, 4), _f(2, 8))),
            True,
            False,
            ("Which two fractions can point P represent? Choose two.",),
            (),
        ),
        (
            TwoQuestionData(_circle(8, 2), None, TwoForm.SELECT, (_f(2, 8), _f(1, 4))),
            True,
            False,
            ("Which two fractions does the shaded part of the circle show? Choose two.",),
            (),
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.EVERY, (_f(1, 4), _f(2, 8))),
            True,
            False,
            ("Which fraction can point P represent?",),
            (),
        ),
        (
            TwoQuestionData(_counters(8, 4, 2), None, TwoForm.EVERY, (_f(2, 8), _f(1, 4))),
            True,
            False,
            ("Which fraction does the shaded part of the group show?",),
            (),
        ),
        # explain: two points or two models, blanks and a sentence to circle words in
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            False,
            False,
            (
                "Write the fraction point A and point B show. Then circle the words that make the "
                "sentence true.",
            ),
            (
                ("A: ________        B: ________",),
                (
                    "The fractions ( are / are not ) equivalent, because ( the points are the same "
                    "distance from 0 / the points are different distances from 0 / the lines have "
                    "different numbers of parts ).",
                ),
            ),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            True,
            False,
            ("Which statement about points A and B is true?",),
            (),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(3, 4), _f(3, 8)), (_strip(4, 3), _strip(8, 3)), NOT_EQUIVALENT
            ),
            False,
            False,
            (
                "Write the fraction each model shows. Then circle the words that make the sentence "
                "true.",
            ),
            (
                ("A: ________        B: ________",),
                (
                    "The fractions ( are / are not ) equivalent, because ( the same amount of each "
                    "whole is shaded / different amounts of the wholes are shaded / the models "
                    "have different numbers of parts ).",
                ),
            ),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), STRIPS, EQUIVALENT),
            True,
            False,
            ("Which statement about the models is true?",),
            (),
        ),
        # one point
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
                offered=(Reason.SAME_PARTS, Reason.SAME_AMOUNT, Reason.SAME_SHADED),
            ),
            False,
            False,
            (
                "Write two fractions point K can represent. Then circle the words that make the "
                "sentence true.",
            ),
            (
                ("Point K can represent ________ or ________.",),
                (
                    "The two fractions are equal because they both ( have 4 equal parts / are "
                    "halfway between 0 and 1 / are 2 parts from 0 ).",
                ),
            ),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            True,
            False,
            ("Which two fractions can point K represent, and why?",),
            (),
        ),
        # wholes drawn to scale
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 2, 1), _grid(2, 2, 2)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            False,
            False,
            (
                "Shape A has ",
                _f(1, 2),
                " shaded. Shape B has ",
                _f(1, 2),
                " shaded. Is the same amount shaded? Circle the words that make the sentence true.",
            ),
            (("( Yes / No ). The shapes are ( the same size / different sizes ).",),),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 6), _f(1, 4)),
                (_hexagon(1), _hexagon(1, 4)),
                SizeChoice(True, SizeReason.SAME_AMOUNT),
                offered=(),
            ),
            True,
            False,
            (
                "Shape A has ",
                _f(1, 6),
                " shaded. Shape B has ",
                _f(1, 4),
                " shaded. Is the same amount shaded?",
            ),
            (),
        ),
        # stories of wholes and distances
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            False,
            False,
            (
                "Ana ate ",
                _f(1, 2),
                " of a pizza. Ben ate ",
                _f(2, 4),
                " of a pizza the same size. Did Ana and Ben eat the same amount? Circle the words "
                "that make the sentence true.",
            ),
            (
                (
                    "( They ate the same amount / They did not eat the same amount ), because ( ",
                    _f(1, 2),
                    " and ",
                    _f(2, 4),
                    " are the same part of a whole / ",
                    _f(1, 2),
                    " and ",
                    _f(2, 4),
                    " are different parts of a whole / the fractions have different denominators, "
                    "2 and 4 ).",
                ),
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(3, 4), _f(5, 8)),
                (_point(4, 3), _point(8, 5)),
                NOT_EQUIVALENT,
                WALK,
                LengthUnit.MILE,
            ),
            True,
            False,
            (
                "Ana walked ",
                _f(3, 4),
                " mile. Ben walked ",
                _f(5, 8),
                " mile. Did Ana and Ben walk the same distance?",
            ),
            (),
        ),
        # claims, right and wrong
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(1, 2), _f(2, 4)),
                (_grid(1, 2, 1), _grid(1, 4, 2)),
                EQUIVALENT,
                POSTER,
                claim=Claim.SAME,
            ),
            False,
            False,
            (
                "Ana colored ",
                _f(1, 2),
                " of a poster. Ben colored ",
                _f(2, 4),
                ' of a poster the same size. Ben says, "We colored the same amount, because ',
                _f(1, 2),
                " and ",
                _f(2, 4),
                ' are equivalent." Is Ben right? Circle the words that make the sentence true.',
            ),
            (
                (
                    "( Yes / No ), because ( ",
                    _f(1, 2),
                    " and ",
                    _f(2, 4),
                    " are the same part of a whole / ",
                    _f(1, 2),
                    " and ",
                    _f(2, 4),
                    " are different parts of a whole / the fractions have different denominators, "
                    "2 and 4 ).",
                ),
            ),
        ),
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(1, 2), _f(2, 4)),
                (_point(2, 1), _point(4, 2)),
                EQUIVALENT,
                FROG,
                LengthUnit.FOOT,
                Claim.MORE_TOP,
            ),
            True,
            False,
            (
                "Ana's frog jumped ",
                _f(1, 2),
                " foot. Ben's frog jumped ",
                _f(2, 4),
                ' foot. Ben says, "My frog jumped farther, because 2 is more than 1." Is Ben '
                "right?",
            ),
            (),
        ),
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(3, 4), _f(3, 8)),
                (_circle(4, 3), _circle(8, 3)),
                NOT_EQUIVALENT,
                PIZZA,
                claim=Claim.SAME_TOP,
            ),
            False,
            False,
            (
                "Ana ate ",
                _f(3, 4),
                " of a pizza. Ben ate ",
                _f(3, 8),
                ' of a pizza the same size. Ben says, "We ate the same amount, because both '
                'fractions have a numerator of 3." Is Ben right? Circle the words that make the '
                "sentence true.",
            ),
            (
                (
                    "( Yes / No ), because ( ",
                    _f(3, 4),
                    " and ",
                    _f(3, 8),
                    " are the same part of a whole / ",
                    _f(3, 4),
                    " and ",
                    _f(3, 8),
                    " are different parts of a whole / the fractions have different denominators, "
                    "4 and 8 ).",
                ),
            ),
        ),
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(3, 4), _f(5, 8)),
                (_point(4, 3), _point(8, 5)),
                NOT_EQUIVALENT,
                WALK,
                LengthUnit.KILOMETER,
                Claim.DIFFERENT,
            ),
            True,
            False,
            (
                "Ana walked ",
                _f(3, 4),
                " kilometer. Ben walked ",
                _f(5, 8),
                ' kilometer. Ben says, "We did not walk the same distance, because ',
                _f(3, 4),
                " and ",
                _f(5, 8),
                ' are not equivalent." Is Ben right?',
            ),
            (),
        ),
    ],
)
def test_question_and_work(
    data: EquivalentFractionsQuestionData,
    choices: bool,
    tiles: bool,
    expected_question: Pieces,
    expected_work: tuple[Pieces, ...],
) -> None:
    assert (question(data, choices, tiles), work(data, choices, tiles)) == (
        expected_question,
        expected_work,
    )


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # four models lettered W to Z, two A and B, a story's names
        (
            ModelsQuestionData(
                (_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)),
                (_strip(4, 3), _strip(8, 3), _strip(8, 6), _strip(4, 1)),
                (0, 2),
            ),
            ("W", "X", "Y", "Z"),
        ),
        (ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)), ()),
        (_explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), STRIPS, EQUIVALENT), ("A", "B")),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 2, 1), _grid(2, 2, 2)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
            ),
            ("A", "B"),
        ),
        # points on lines carry their own letters
        (_explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT), ()),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            ("Ana", "Ben"),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            (),
        ),
        (TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.READ, (_f(1, 4), _f(2, 8))), ()),
    ],
)
def test_labels(data: EquivalentFractionsQuestionData, expected: tuple[str, ...]) -> None:
    assert labels(data) == expected


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "expected"),
    [
        # only a two fractions question asked in words, written
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.ASK, (_f(1, 4), _f(2, 8))),
            False,
            False,
            True,
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.READ, (_f(1, 4), _f(2, 8))),
            False,
            False,
            True,
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.READ, (_f(1, 4), _f(2, 8))),
            False,
            True,
            False,
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.EVERY, (_f(1, 4), _f(2, 8))),
            True,
            False,
            False,
        ),
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.TOP, (_f(1, 4), _f(2, 8))),
            False,
            False,
            False,
        ),
        (
            FindQuestionData(_f(3, 4), FindForm.BOX, True, (), (), None, (_f(6, 8),)),
            False,
            False,
            False,
        ),
    ],
)
def test_answer_line(
    data: EquivalentFractionsQuestionData, choices: bool, tiles: bool, expected: bool
) -> None:
    assert answer_line(data, choices, tiles) is expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # show, with the other ways to divide the whole, if any
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CUT, _strip(8), None, (), _f(6, 8)),
            (_f(3, 4), " = ", _f(6, 8)),
        ),
        (
            ShowQuestionData(_f(3, 6), None, ShowForm.OPEN, _strip(1), None, (_f(1, 2),), _f(2, 4)),
            (_f(3, 6), " = ", _f(2, 4), " (", _f(1, 2), " also works)"),
        ),
        (
            ShowQuestionData(
                _f(3, 6),
                None,
                ShowForm.OPEN,
                _strip(1),
                None,
                (_f(1, 2), _f(4, 8), _f(6, 12)),
                _f(2, 4),
            ),
            (
                _f(3, 6),
                " = ",
                _f(2, 4),
                " (",
                _f(1, 2),
                ", ",
                _f(4, 8),
                " and ",
                _f(6, 12),
                " also work)",
            ),
        ),
        # models, pictured with their letters, or written
        (
            ModelsQuestionData(
                (_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)),
                (_strip(4, 3), _strip(8, 3), _strip(8, 6), _strip(4, 1)),
                (0, 2),
            ),
            ("W and Y: ", _f(3, 4), " = ", _f(6, 8)),
        ),
        (
            ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)),
            (_f(3, 4), " = ", _f(6, 8)),
        ),
        # find: a fraction, a list, and none, one or several of these
        (
            FindQuestionData(_f(3, 4), FindForm.BOX, True, (), (), None, (_f(6, 8),)),
            (_f(3, 4), " = ", _f(6, 8)),
        ),
        (
            FindQuestionData(
                _f(1, 2), FindForm.LIST, True, (), (), None, (_f(2, 4), _f(3, 6), _f(4, 8))
            ),
            (_f(2, 4), ", ", _f(3, 6), ", ", _f(4, 8), ": each is equivalent to ", _f(1, 2)),
        ),
        (
            FindQuestionData(
                _f(1, 2), FindForm.EVERY, True, (_f(1, 3), _f(2, 3), _f(3, 4)), (), None, ()
            ),
            ("none of them is equivalent to ", _f(1, 2)),
        ),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.EVERY,
                True,
                (_f(2, 4), _f(1, 3), _f(2, 3)),
                (),
                None,
                (_f(2, 4),),
            ),
            (_f(2, 4), " = ", _f(1, 2)),
        ),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.EVERY,
                True,
                (_f(2, 4), _f(1, 3), _f(4, 8)),
                (),
                None,
                (_f(2, 4), _f(4, 8)),
            ),
            (_f(2, 4), " and ", _f(4, 8), ": each is equivalent to ", _f(1, 2)),
        ),
        # two fractions
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.READ, (_f(1, 4), _f(2, 8))),
            (_f(1, 4), " = ", _f(2, 8)),
        ),
        # explain: a statement, a point's fractions, and wholes to scale
        (
            _explain(
                ExplainKind.PAIR, (_f(3, 4), _f(3, 8)), (_strip(4, 3), _strip(8, 3)), NOT_EQUIVALENT
            ),
            (
                _f(3, 4),
                " ≠ ",
                _f(3, 8),
                ". The fractions are not equivalent, because different amounts of the wholes are "
                "shaded.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            (
                _f(1, 2),
                " = ",
                _f(2, 4),
                ". They ate the same amount, because ",
                _f(1, 2),
                " and ",
                _f(2, 4),
                " are the same part of a whole.",
            ),
        ),
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(3, 4), _f(3, 8)),
                (_circle(4, 3), _circle(8, 3)),
                NOT_EQUIVALENT,
                PIZZA,
                claim=Claim.SAME_TOP,
            ),
            (
                _f(3, 4),
                " ≠ ",
                _f(3, 8),
                ". No, because ",
                _f(3, 4),
                " and ",
                _f(3, 8),
                " are different parts of a whole.",
            ),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            (_f(2, 4), " and ", _f(1, 2), ": both are halfway between 0 and 1"),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(3, 4), _f(6, 8)),
                (_point(4, 3, "K"),),
                PointChoice((_f(3, 4), _f(6, 8)), Reason.SAME_AMOUNT),
            ),
            (_f(3, 4), " and ", _f(6, 8), ": both are the same distance from 0"),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 2, 1), _grid(2, 2, 2)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            ("No: the shapes are different sizes (2 squares and 4 squares)",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(2, 4), _f(2, 4)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            ("Yes: both shapes are 4 squares, and the same fraction of each is shaded",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 6), _f(1, 4)),
                (_hexagon(1), _hexagon(1, 4)),
                SizeChoice(True, SizeReason.SAME_AMOUNT),
                offered=(),
            ),
            (
                "Yes: each has 1 triangle shaded, all the same size, though ",
                _f(1, 6),
                " ≠ ",
                _f(1, 4),
            ),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(2, 4), _f(2, 8)),
                (_grid(1, 4, 2), _grid(2, 4, 2)),
                SizeChoice(True, SizeReason.SAME_AMOUNT),
                offered=(),
            ),
            (
                "Yes: each has 2 squares shaded, all the same size, though ",
                _f(2, 4),
                " ≠ ",
                _f(2, 8),
            ),
        ),
    ],
)
def test_solution(data: EquivalentFractionsQuestionData, expected: Pieces) -> None:
    assert solution(data) == expected


@pytest.mark.parametrize(
    ("data", "option", "expected"),
    [
        # a fraction, a word, a picture (drawn, not written)
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CHOOSE, None, _circle(8, 6), (), _f(6, 8)),
            _f(6, 8),
            (_f(6, 8),),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CHOOSE, None, _circle(8, 6), (), _f(6, 8)),
            ALL_OF_THESE,
            ("All of these",),
        ),
        (
            ShowQuestionData(_f(3, 4), None, ShowForm.CHOOSE, None, _circle(8, 6), (), _f(6, 8)),
            _circle(8, 6),
            None,
        ),
        # a pair of models by their letters, or of fractions written alone
        (
            ModelsQuestionData(
                (_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)),
                (_strip(4, 3), _strip(8, 3), _strip(8, 6), _strip(4, 1)),
                (0, 2),
            ),
            (0, 2),
            ("W and Y",),
        ),
        (
            ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)),
            (0, 2),
            (_f(3, 4), " and ", _f(6, 8)),
        ),
        # two fractions, and a list
        (
            TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.PAIRS, (_f(1, 4), _f(2, 8))),
            (_f(1, 4), _f(2, 8)),
            (_f(1, 4), " and ", _f(2, 8)),
        ),
        (
            FindQuestionData(
                _f(1, 2), FindForm.LIST, True, (), (), None, (_f(2, 4), _f(3, 6), _f(4, 8))
            ),
            (_f(2, 4), _f(3, 6), _f(4, 8)),
            (_f(2, 4), ", ", _f(3, 6), ", ", _f(4, 8)),
        ),
        # statements about two points, every reason
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(True, Reason.SAME_AMOUNT),
            ("The fractions are equivalent, because the points are the same distance from 0.",),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(False, Reason.DIFFERENT_AMOUNT),
            (
                "The fractions are not equivalent, because the points are different distances from "
                "0.",
            ),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(False, Reason.SHADED_COUNTS),
            (
                "The fractions are not equivalent, because point A is 3 parts from 0 and point B "
                "is 6 parts from 0.",
            ),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(False, Reason.PART_COUNTS),
            (
                "The fractions are not equivalent, because line A has 4 parts and line B has 8 "
                "parts.",
            ),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(True, Reason.SAME_SHADED),
            ("The fractions are equivalent, because both points are 3 parts from 0.",),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(True, Reason.SAME_SIDE),
            ("The fractions are equivalent, because both points are closer to 1 than to 0.",),
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), LINES, EQUIVALENT),
            Statement(True, Reason.MORE_SHADED),
            ("The fractions are equivalent, because point B is more parts from 0.",),
        ),
        # about two models, every reason; below half, model B with more shaded
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(True, Reason.SAME_AMOUNT),
            ("The fractions are equivalent, because the same amount of each whole is shaded.",),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(False, Reason.DIFFERENT_AMOUNT),
            (
                "The fractions are not equivalent, because different amounts of the wholes are "
                "shaded.",
            ),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(False, Reason.SHADED_COUNTS),
            (
                "The fractions are not equivalent, because model A has 1 part shaded and model B "
                "has 2 parts shaded.",
            ),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(False, Reason.PART_COUNTS),
            (
                "The fractions are not equivalent, because model A has 4 parts and model B has 8 "
                "parts.",
            ),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(True, Reason.SAME_SHADED),
            ("The fractions are equivalent, because both models have 1 part shaded.",),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(True, Reason.SAME_SIDE),
            ("The fractions are equivalent, because both models are less than half shaded.",),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(True, Reason.MORE_SHADED),
            ("The fractions are equivalent, because model B has more parts shaded.",),
        ),
        (
            _explain(
                ExplainKind.PAIR, (_f(1, 4), _f(2, 8)), (_strip(4, 1), _strip(8, 2)), EQUIVALENT
            ),
            Statement(True, Reason.SAME_PARTS),
            ("The fractions are equivalent, because both have 4 equal parts.",),
        ),
        # about a story's fractions, every reason
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(True, Reason.SAME_AMOUNT),
            (
                "They ate the same amount, because ",
                _f(1, 4),
                " and ",
                _f(2, 8),
                " are the same part of a whole.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(False, Reason.DIFFERENT_AMOUNT),
            (
                "They did not eat the same amount, because ",
                _f(1, 4),
                " and ",
                _f(2, 8),
                " are different parts of a whole.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(False, Reason.SHADED_COUNTS),
            (
                "They did not eat the same amount, because ",
                _f(2, 8),
                " has 2 parts and ",
                _f(1, 4),
                " has only 1.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(False, Reason.PART_COUNTS),
            (
                "They did not eat the same amount, because the fractions have different "
                "denominators, 4 and 8.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(True, Reason.SAME_SHADED),
            ("They ate the same amount, because both fractions have a numerator of 1.",),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(True, Reason.SAME_SIDE),
            ("They ate the same amount, because both fractions are less than ", _f(1, 2), "."),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(True, Reason.MORE_SHADED),
            (
                "They ate the same amount, because ",
                _f(2, 8),
                " has more parts than ",
                _f(1, 4),
                ".",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(1, 4), _f(2, 8)),
                (_circle(4, 1), _circle(8, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            Statement(True, Reason.SAME_PARTS),
            ("They ate the same amount, because both have 4 equal parts.",),
        ),
        # distances, above half
        (
            _explain(
                ExplainKind.STORY,
                (_f(3, 4), _f(6, 8)),
                (_point(4, 3), _point(8, 6)),
                EQUIVALENT,
                WALK,
                LengthUnit.MILE,
            ),
            Statement(True, Reason.SAME_AMOUNT),
            (
                "They walked the same distance, because ",
                _f(3, 4),
                " and ",
                _f(6, 8),
                " are the same distance from 0.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(3, 4), _f(6, 8)),
                (_point(4, 3), _point(8, 6)),
                EQUIVALENT,
                WALK,
                LengthUnit.MILE,
            ),
            Statement(False, Reason.DIFFERENT_AMOUNT),
            (
                "They did not walk the same distance, because ",
                _f(3, 4),
                " and ",
                _f(6, 8),
                " are different distances from 0.",
            ),
        ),
        (
            _explain(
                ExplainKind.STORY,
                (_f(3, 4), _f(6, 8)),
                (_point(4, 3), _point(8, 6)),
                EQUIVALENT,
                WALK,
                LengthUnit.MILE,
            ),
            Statement(True, Reason.SAME_SIDE),
            ("They walked the same distance, because both fractions are more than ", _f(1, 2), "."),
        ),
        # a claim that they're the same answered yes or no
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
                claim=Claim.MORE_TOP,
            ),
            Statement(True, Reason.SAME_AMOUNT),
            ("No, because ", _f(1, 2), " and ", _f(2, 4), " are the same part of a whole."),
        ),
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
                claim=Claim.MORE_TOP,
            ),
            Statement(False, Reason.PART_COUNTS),
            ("Yes, because the fractions have different denominators, 2 and 4.",),
        ),
        # a point's two fractions, every reason
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            (_f(2, 4), " and ", _f(1, 2), ", because both are halfway between 0 and 1"),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            PointChoice((_f(2, 4), _f(3, 4)), Reason.SAME_AMOUNT),
            (_f(2, 4), " and ", _f(3, 4), ", because both are the same distance from 0"),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            PointChoice((_f(3, 4), _f(2, 4)), Reason.SAME_PARTS),
            (_f(3, 4), " and ", _f(2, 4), ", because both have 4 equal parts"),
        ),
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            PointChoice((_f(2, 4), _f(2, 6)), Reason.SAME_SHADED),
            (_f(2, 4), " and ", _f(2, 6), ", because both are 2 parts from 0"),
        ),
        # wholes to scale, every reason, the same fraction or two
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            SizeChoice(True, SizeReason.SAME_SIZE),
            ("Yes. The shapes are the same size, with the same fraction shaded.",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            SizeChoice(False, SizeReason.DIFFERENT_SIZES),
            ("No. The shapes are different sizes, so the shaded parts are too.",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            SizeChoice(True, SizeReason.SAME_FRACTION),
            ("Yes. Any two shapes with ", _f(1, 2), " shaded have the same amount of shading."),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(2, 4)),
                (_grid(1, 2, 1), _grid(2, 4, 4)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            SizeChoice(True, SizeReason.SAME_FRACTION),
            (
                "Yes. ",
                _f(1, 2),
                " and ",
                _f(2, 4),
                " are equivalent, so the shaded parts are the same.",
            ),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            SizeChoice(True, SizeReason.SAME_AMOUNT),
            ("Yes. The shaded parts are the same size, but the fractions differ.",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(2, 4)),
                (_grid(1, 2, 1), _grid(2, 4, 4)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            SizeChoice(False, SizeReason.NOT_EQUIVALENT),
            (
                "No. ",
                _f(1, 2),
                " and ",
                _f(2, 4),
                " are not equivalent, so different amounts are shaded.",
            ),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(1, 2)),
                (_grid(1, 4, 2), _grid(2, 2, 2)),
                SizeChoice(True, SizeReason.SAME_SIZE),
                offered=(),
            ),
            SizeChoice(False, SizeReason.LOOK_DIFFERENT),
            ("No. The shapes look different, so the shaded parts can't be the same size.",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(1, 2), _f(2, 4)),
                (_grid(1, 2, 1), _grid(2, 4, 4)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            SizeChoice(False, SizeReason.MORE_PARTS),
            ("No. Shape B has more parts, so its fraction is greater.",),
        ),
        (
            _explain(
                ExplainKind.SAME_SIZE,
                (_f(2, 4), _f(1, 2)),
                (_grid(2, 4, 4), _grid(1, 2, 1)),
                SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                offered=(),
            ),
            SizeChoice(False, SizeReason.MORE_PARTS),
            ("No. Shape A has more parts, so its fraction is greater.",),
        ),
    ],
)
def test_choice_pieces(
    data: EquivalentFractionsQuestionData, option: object, expected: Pieces | None
) -> None:
    assert choice_pieces(data, option) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # a show question's picture, a fraction found or read, or a word
        (
            ShowQuestionData(_f(4, 6), None, ShowForm.CHOOSE, None, _strip(3, 2), (), _f(2, 3)),
            _strip(3, 2),
        ),
        (FindQuestionData(_f(3, 4), FindForm.BOX, True, (), (), None, (_f(6, 8),)), (_f(6, 8),)),
        (
            FindQuestionData(
                _f(1, 2),
                FindForm.EVERY,
                True,
                (_f(2, 4), _f(3, 6), _f(4, 8)),
                (),
                None,
                (_f(2, 4), _f(3, 6), _f(4, 8)),
            ),
            ("all of them",),
        ),
        (
            FindQuestionData(
                _f(1, 2), FindForm.EVERY, True, (_f(1, 4), _f(2, 6), _f(3, 8)), (), None, ()
            ),
            ("none of them",),
        ),
        (TwoQuestionData(_point(4, 1, "P"), "P", TwoForm.TOP, (_f(1, 4), _f(2, 8))), (_f(2, 8),)),
    ],
)
def test_tile_answer(data: EquivalentFractionsQuestionData, expected: Pieces | Picture) -> None:
    assert tile_answer(data) == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (
            ModelsQuestionData((_f(3, 4), _f(3, 8), _f(6, 8), _f(1, 4)), (), (0, 2)),
            "A ModelsQuestionData has no single answer for a tile.",
        ),
        (
            _explain(ExplainKind.PAIR, (_f(3, 4), _f(6, 8)), STRIPS, EQUIVALENT),
            "A ExplainQuestionData has no single answer for a tile.",
        ),
    ],
)
def test_tile_answer_errors(data: EquivalentFractionsQuestionData, message: str) -> None:
    with pytest.raises(ValueError) as error:
        tile_answer(data)
    assert str(error.value) == message


def test_equivalent_fractions_tile_question() -> None:
    """A tile's prompt is the tiles question inline, its answer as the bank shows it, and its
    solution the key's entry inline."""
    data = FindQuestionData(_f(3, 4), FindForm.BOX, True, (), (), None, (_f(6, 8),))
    assert equivalent_fractions_tile_question(data) == TileQuestion(
        prompt="Find the fraction that completes 3/4 = \N{WHITE SQUARE}/8.",
        answer=(_f(6, 8),),
        solution="3/4 = 6/8",
    )


@pytest.mark.parametrize(
    ("picture", "plural", "expected"),
    [
        (FractionLine(4), False, "number line"),
        (FractionLine(4), True, "number lines"),
        (_counters(4, 4), False, "group"),
        (_strip(4), False, "strip"),
        (_grid(2, 2), True, "rectangles"),
        (_circle(4), False, "circle"),
        (_hexagon(0), False, "hexagon"),
    ],
)
def test_noun(picture: Picture, plural: bool, expected: str) -> None:
    assert noun(picture, plural) == expected


@pytest.mark.parametrize(
    ("data", "option", "message"),
    [
        # a claim question without its claim
        (
            _explain(
                ExplainKind.CLAIM,
                (_f(1, 2), _f(2, 4)),
                (_circle(2, 1), _circle(4, 2)),
                EQUIVALENT,
                PIZZA,
            ),
            None,
            "A claim question needs a claim.",
        ),
        # a point's two fractions with a reason that doesn't name one point
        (
            _explain(
                ExplainKind.POINT,
                (_f(2, 4), _f(1, 2)),
                (_point(4, 2, "K"),),
                PointChoice((_f(2, 4), _f(1, 2)), Reason.SAME_AMOUNT),
            ),
            PointChoice((_f(2, 4), _f(1, 2)), Reason.MORE_SHADED),
            "Two fractions of one point aren't explained by more_shaded.",
        ),
    ],
)
def test_wording_errors(
    data: ExplainQuestionData, option: PointChoice | None, message: str
) -> None:
    """A question that can't be worded raises rather than writing something wrong."""
    with pytest.raises(ValueError) as error:
        question(data, False) if option is None else choice_pieces(data, option)
    assert str(error.value) == message
