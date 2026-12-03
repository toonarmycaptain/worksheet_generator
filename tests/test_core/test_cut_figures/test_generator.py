"""
Tests for the cut figure question generator.

The scripted tests replace these functions, unless a case says otherwise:

- ``random.choice`` returns the last item: 7 sections, the last count aimed at, the last
  hand-drawn figure that fits, and a quarter turn of 270 degrees.
- ``random.shuffle`` reverses the list, so lists of sections are taken from the last, and a
  multiple-choice question's correct option is last.
- ``random.sample`` takes the first items, in order, so a hand-drawn figure keeps its numbering.
- ``random.random`` always returns 0.99: no hand-drawn figure stands in by chance, and a turned
  figure isn't mirrored.
- ``random.randrange`` returns the case's numbers: the wording.

``random_cut`` and ``random_puzzle`` are replaced by stand-ins that return the case's figures,
or ``_cut_figure`` and ``_how_many_cut`` by stand-ins that record what they're asked for.
"""

from collections.abc import Collection, Mapping

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, Sections
from core.cut_figures.generator import (
    _cut_figure,
    _fits,
    _how_many_cut,
    cut_question,
    how_many_aims,
    section_choices,
)
from core.figures.attributes import FigureName
from core.figures.cuts import SQUARE_PUZZLE, TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX
from core.figures.flat import CutFigure, Pose, ShownFigure
from core.question import MultipleChoice
from tests.data import RECTANGLE_SQUARE_CUT, SIX_SQUARE
from tests.helpers import (
    choice_returns,
    choose_last,
    random_always_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
)

SQUARE = FigureName.SQUARE
RECTANGLE = FigureName.RECTANGLE
PARALLELOGRAM = FigureName.PARALLELOGRAM
TRAPEZOID = FigureName.TRAPEZOID

# more puzzles of the 6 by 6 square: two rectangles and two triangles
TWO_RECTANGLES_CUT = CutFigure(
    SIX_SQUARE,
    (
        ((0, 0), (2, 0), (2, 6), (0, 6)),
        ((2, 0), (6, 0), (6, 2), (2, 2)),
        ((2, 2), (6, 2), (6, 6)),
        ((2, 2), (6, 6), (2, 6)),
    ),
)
# a square, a parallelogram and three triangles
SQUARE_PARALLELOGRAM_CUT = CutFigure(
    SIX_SQUARE,
    (
        ((0, 0), (3, 0), (3, 3), (0, 3)),
        ((0, 3), (3, 3), (6, 6), (3, 6)),
        ((0, 3), (3, 6), (0, 6)),
        ((3, 0), (6, 0), (3, 3)),
        ((6, 0), (6, 6), (3, 3)),
    ),
)
TWO_TRIANGLES_CUT = CutFigure(SIX_SQUARE, (((0, 0), (6, 0), (6, 6)), ((0, 0), (6, 6), (0, 6))))


def _script(monkeypatch: pytest.MonkeyPatch, drawn: list[int]) -> None:
    """Script ``random`` as the module docstring describes, ``randrange`` returning ``drawn``."""
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randrange_returns(monkeypatch, drawn)


@pytest.mark.parametrize(
    (
        "form",
        "turned",
        "sides",
        "counts",
        "names",
        "only_triangles",
        "other_sides",
        "made",
        "expected",
        "calls",
    ),
    [
        (
            # a quarter turn, the last, not mirrored
            CutForm.WHICH,
            True,
            4,
            (2, 3),
            (),
            False,
            None,
            (TRIANGLE_IN_SEVEN, 4),
            CutQuestionData(
                ShownFigure(TRIANGLE_IN_SEVEN, Pose(270, False)), CutForm.WHICH, (4, 5), 3
            ),
            [(False, 4, (2, 3), (), False, {})],
        ),
        (
            CutForm.HOW_MANY,
            False,
            4,
            (3,),
            (),
            False,
            None,
            (TRIANGLE_IN_SIX, 4),
            CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.HOW_MANY, (2, 3, 4), 3),
            [(False, 4, (3,), (), False, {})],
        ),
        (
            # a puzzle
            CutForm.NAMES,
            False,
            4,
            (2,),
            (SQUARE, PARALLELOGRAM),
            True,
            None,
            (SQUARE_PUZZLE, 4),
            CutQuestionData(ShownFigure(SQUARE_PUZZLE), CutForm.NAMES, (4, 6), 3),
            [(True, 4, (2,), (SQUARE, PARALLELOGRAM), True, {})],
        ),
        (
            # triangles, no counts given: 2 or 3 of them
            CutForm.WHICH,
            False,
            3,
            None,
            (),
            False,
            None,
            (TRIANGLE_IN_SEVEN, 3),
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (0, 2, 6), 3, 3),
            [(False, 3, (2, 3), (), False, {})],
        ),
        (
            # a hexagon, no counts given: 1 of them
            CutForm.WHICH,
            False,
            6,
            None,
            (),
            False,
            None,
            (TRIANGLE_IN_SEVEN, 6),
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (1,), 3, 6),
            [(False, 6, (1,), (), False, {})],
        ),
        (
            # a cut that missed asks about the other sides it was kept for: a pentagon
            CutForm.WHICH,
            False,
            4,
            None,
            (),
            False,
            {5: (1, 2)},
            (TRIANGLE_IN_SEVEN, 5),
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (3,), 3, 5),
            [(False, 4, (2, 3), (), False, {5: (1, 2)})],
        ),
    ],
)
def test_cut_question(
    form: CutForm,
    turned: bool,
    sides: int,
    counts: tuple[int, ...] | None,
    names: tuple[FigureName, ...],
    only_triangles: bool,
    other_sides: dict[int, tuple[int, ...]] | None,
    made: tuple[CutFigure, int],
    expected: CutQuestionData,
    calls: list[tuple[object, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A cut figure question shows the figure ``_cut_figure`` gives, a puzzle for a names
    question, turned a quarter turn when figures turn, its answer the sections with the sides
    ``_cut_figure`` says it's asked about; counts not given are ``WHICH_COUNTS``' for its sides.

    - ``random.choice`` returns the last turn, and ``random.random`` 0.99: not mirrored.
    - ``_cut_figure`` records what it's asked for and returns the case's figure and sides.
    """
    recorded = []

    def stand_in(*args: object) -> tuple[CutFigure, int]:
        recorded.append(args)
        return made

    _script(monkeypatch, [3])
    monkeypatch.setattr("core.cut_figures.generator._cut_figure", stand_in)
    question = cut_question(form, turned, sides, counts, names, only_triangles, other_sides)
    assert (question, recorded) == (expected, calls)


@pytest.mark.parametrize(
    ("sides", "expected"),
    [
        (4, CutQuestionData(ShownFigure(TWO_TRIANGLES_CUT), CutForm.HOW_MANY, (), 3)),
        (3, CutQuestionData(ShownFigure(TWO_TRIANGLES_CUT), CutForm.HOW_MANY, (0, 1), 3, 3)),
    ],
)
def test_how_many_cut_question_takes_any_count(
    sides: int, expected: CutQuestionData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A how many question given no counts shows the figure ``_how_many_cut`` gives for its sides,
    whatever its count of them, here none or two.

    - ``random.randrange`` returns 3: the wording.
    - ``_how_many_cut`` records the sides it's asked for and returns two triangles.
    """
    recorded = []

    def stand_in(asked: int) -> CutFigure:
        recorded.append(asked)
        return TWO_TRIANGLES_CUT

    _script(monkeypatch, [3])
    monkeypatch.setattr("core.cut_figures.generator._how_many_cut", stand_in)
    assert (cut_question(CutForm.HOW_MANY, False, sides), recorded) == (expected, [sides])


@pytest.mark.parametrize(
    ("sides", "picks", "chance", "made", "expected", "calls"),
    [
        (
            # 3 aimed at among 6 sections: the hand-drawn figure with 3, 0.15 of the time
            4,
            [6, 3, TRIANGLE_IN_SIX],
            0.1,
            [],
            TRIANGLE_IN_SIX,
            [],
        ),
        (
            # no hand-drawn figure has 0, so a figure is cut, steered at 0
            4,
            [5, 0],
            0.1,
            [TWO_TRIANGLES_CUT],
            TWO_TRIANGLES_CUT,
            [((5, (0,)), {"sides": 4})],
        ),
        (
            # a cut that misses the count is cut again
            4,
            [7, 3],
            0.99,
            [TWO_RECTANGLES_CUT, TRIANGLE_IN_SIX],
            TRIANGLE_IN_SIX,
            [((7, (3,)), {"sides": 4})] * 2,
        ),
        (
            # six misses: the last is kept
            4,
            [7, 3],
            0.99,
            [TWO_RECTANGLES_CUT] * 5 + [TWO_TRIANGLES_CUT],
            TWO_TRIANGLES_CUT,
            [((7, (3,)), {"sides": 4})] * 6,
        ),
        (
            # a miss, then sections too small to cut again: the miss is kept
            4,
            [7, 3],
            0.99,
            [TWO_RECTANGLES_CUT] + [ValueError()] * 5,
            TWO_RECTANGLES_CUT,
            [((7, (3,)), {"sides": 4})] * 6,
        ),
        (
            # sections too small to cut again every time: a hand-drawn figure
            4,
            [7, 7, TRIANGLE_IN_SEVEN],
            0.99,
            [ValueError()] * 6,
            TRIANGLE_IN_SEVEN,
            [((7, (7,)), {"sides": 4})] * 6,
        ),
        (
            # triangles, steered at 2
            3,
            [5, 2],
            0.99,
            [TWO_TRIANGLES_CUT],
            TWO_TRIANGLES_CUT,
            [((5, (2,)), {"sides": 3})],
        ),
        (
            # both hand-drawn figures have a hexagon
            6,
            [7, 1, TRIANGLE_IN_SEVEN],
            0.1,
            [],
            TRIANGLE_IN_SEVEN,
            [],
        ),
    ],
)
def test_how_many_cut(
    sides: int,
    picks: list[object],
    chance: float,
    made: list[CutFigure | ValueError],
    expected: CutFigure,
    calls: list[tuple[object, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A how many question's figure is hand-drawn when one has the count aimed at, else cut up to
    six times until a cut has the count, the last cut kept whatever its count, or hand-drawn
    when every cut fails.

    - ``random.choice`` returns the case's picks: the sections, the count aimed at, and the
      hand-drawn figure.
    - ``random.random`` always returns the case's chance: under 0.15, a hand-drawn figure.
    - ``random.sample`` keeps a hand-drawn figure's sections in order.
    - ``random_cut`` records its arguments and returns the case's figures in turn, or raises its
      errors.
    """
    left = iter(made)
    recorded = []

    def cut(*args: object, **kwargs: object) -> CutFigure:
        recorded.append((args, kwargs))
        each = next(left)
        if isinstance(each, ValueError):
            raise each
        return each

    _script(monkeypatch, [])
    choice_returns(monkeypatch, picks)
    random_always_returns(monkeypatch, chance)
    monkeypatch.setattr("core.cut_figures.generator.random_cut", cut)
    assert (_how_many_cut(sides), recorded) == (expected, calls)


@pytest.mark.parametrize(
    ("sides", "sections", "expected"),
    [
        (4, 5, (0, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 5)),
        (3, 7, (0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 6, 6, 7)),
        # pentagons: at most 2
        (5, 7, (0, 1, 1, 2, 2, 2)),
        # a hexagon: at most 1
        (6, 6, (0, 1, 1)),
    ],
)
def test_how_many_aims_take_each_count_as_often_as_the_rows_of_four_that_hold_it(
    sides: int, sections: int, expected: tuple[int, ...]
) -> None:
    """Each count from 0 to ``sections``, or to ``HOW_MANY_MOST`` for pentagons and hexagons,
    comes as often as the rows of four counts from 0 to ``sections`` holding it."""
    assert how_many_aims(sides, sections) == expected


@pytest.mark.parametrize(
    (
        "puzzle",
        "sides",
        "counts",
        "names",
        "only_triangles",
        "other_sides",
        "chance",
        "made",
        "expected",
        "calls",
    ),
    [
        (
            # the hand-drawn figure with 3, 0.15 of the time
            False,
            4,
            (3,),
            (),
            False,
            {},
            0.1,
            [],
            (TRIANGLE_IN_SIX, 4),
            [],
        ),
        (
            # the hand-drawn puzzle has no rectangle, so a puzzle is cut instead; aimed at 2, its
            # most pieces, 7
            True,
            4,
            (2,),
            (SQUARE, RECTANGLE),
            False,
            {},
            0.1,
            [RECTANGLE_SQUARE_CUT],
            (RECTANGLE_SQUARE_CUT, 4),
            [((7, (2,), (SQUARE, RECTANGLE), False), {})],
        ),
        (
            # a free cut with 2, steered to 3, the last count
            False,
            4,
            (2, 3),
            (),
            False,
            {},
            0.99,
            [TWO_RECTANGLES_CUT],
            (TWO_RECTANGLES_CUT, 4),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # sections too small to cut again: the last hand-drawn figure
            False,
            4,
            (2, 3),
            (),
            False,
            {},
            0.99,
            [ValueError()],
            (TRIANGLE_IN_SIX, 4),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # or with other sides to ask about: no cut to keep, so still the hand-drawn figure
            False,
            4,
            (2, 3),
            (),
            False,
            {3: (2, 3)},
            0.99,
            [ValueError()],
            (TRIANGLE_IN_SIX, 4),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # a cut that misses the count
            False,
            4,
            (2, 3),
            (),
            False,
            {},
            0.99,
            [TWO_TRIANGLES_CUT],
            (TRIANGLE_IN_SIX, 4),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # a cut that misses is kept, asking about triangles: it has 2 of them
            False,
            4,
            (2, 3),
            (),
            False,
            {3: (2, 3), 5: (1, 2)},
            0.99,
            [TWO_TRIANGLES_CUT],
            (TWO_TRIANGLES_CUT, 3),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # it has no pentagon or hexagon: the hand-drawn figure
            False,
            4,
            (2, 3),
            (),
            False,
            {5: (1, 2), 6: (1,)},
            0.99,
            [TWO_TRIANGLES_CUT],
            (TRIANGLE_IN_SIX, 4),
            [((7, (3,)), {"sides": 4})],
        ),
        (
            # triangles: a cut with 2 of them
            False,
            3,
            (2, 3),
            (),
            False,
            {},
            0.99,
            [TWO_RECTANGLES_CUT],
            (TWO_RECTANGLES_CUT, 3),
            [((7, (3,)), {"sides": 3})],
        ),
        (
            # a pentagon: only the triangle cut into 7 has one
            False,
            5,
            (1, 2),
            (),
            False,
            {},
            0.1,
            [],
            (TRIANGLE_IN_SEVEN, 5),
            [],
        ),
        (
            # the second puzzle has the names
            True,
            4,
            (2,),
            (SQUARE, RECTANGLE),
            False,
            {},
            0.99,
            [TWO_RECTANGLES_CUT, RECTANGLE_SQUARE_CUT],
            (RECTANGLE_SQUARE_CUT, 4),
            [((7, (2,), (SQUARE, RECTANGLE), False), {})] * 2,
        ),
        (
            # six puzzles with the count but not the names: the last
            True,
            4,
            (2, 3),
            (PARALLELOGRAM, TRAPEZOID),
            False,
            {},
            0.99,
            [RECTANGLE_SQUARE_CUT] * 5 + [TWO_RECTANGLES_CUT],
            (TWO_RECTANGLES_CUT, 4),
            [((7, (3,), (PARALLELOGRAM, TRAPEZOID), False), {})] * 6,
        ),
        (
            # six puzzles with too many pieces for their outline: the hand-drawn one
            True,
            4,
            (2, 3),
            (PARALLELOGRAM, TRAPEZOID),
            False,
            {},
            0.99,
            [ValueError()] * 6,
            (SQUARE_PUZZLE, 4),
            [((7, (3,), (PARALLELOGRAM, TRAPEZOID), False), {})] * 6,
        ),
        (
            # a square and a parallelogram among triangles, cut
            True,
            4,
            (2,),
            (SQUARE, PARALLELOGRAM),
            True,
            {},
            0.99,
            [SQUARE_PARALLELOGRAM_CUT],
            (SQUARE_PARALLELOGRAM_CUT, 4),
            [((7, (2,), (SQUARE, PARALLELOGRAM), True), {})],
        ),
        (
            # or six misses, though with the count: the hand-drawn one, which fits
            True,
            4,
            (2,),
            (SQUARE, PARALLELOGRAM),
            True,
            {},
            0.99,
            [RECTANGLE_SQUARE_CUT] * 6,
            (SQUARE_PUZZLE, 4),
            [((7, (2,), (SQUARE, PARALLELOGRAM), True), {})] * 6,
        ),
    ],
)
def test_cut_figure(
    puzzle: bool,
    sides: int,
    counts: Collection[int],
    names: tuple[FigureName, ...],
    only_triangles: bool,
    other_sides: Mapping[int, Collection[int]],
    chance: float,
    made: list[CutFigure | ValueError],
    expected: tuple[CutFigure, int],
    calls: list[tuple[object, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A cut figure is hand-drawn, cut, or hand-drawn when cutting misses: tried once for a count,
    up to six times for names; a free cut that misses is kept, asking about other sides, when
    it has a count wanted of them. It comes with the sides it's asked about.

    - ``random.choice`` returns the last item: the last hand-drawn figure that fits, the last
      count aimed at, 7 sections, and the last other sides.
    - ``random.random`` always returns the case's chance: under 0.15, a hand-drawn figure.
    - ``random.sample`` keeps a hand-drawn figure's sections in order.
    - ``random_cut`` and ``random_puzzle`` record their arguments and return the case's figures
      in turn, or raise its errors.
    """
    left = iter(made)
    recorded = []

    def cut(*args: object, **kwargs: object) -> CutFigure:
        recorded.append((args, kwargs))
        each = next(left)
        if isinstance(each, ValueError):
            raise each
        return each

    _script(monkeypatch, [])
    random_always_returns(monkeypatch, chance)
    monkeypatch.setattr("core.cut_figures.generator.random_cut", cut)
    monkeypatch.setattr("core.cut_figures.generator.random_puzzle", cut)
    figure = _cut_figure(puzzle, sides, counts, names, only_triangles, other_sides)
    assert (figure, recorded) == (expected, calls)


@pytest.mark.parametrize(
    ("cut", "names", "only_triangles", "expected"),
    [
        (TRIANGLE_IN_SEVEN, (), False, True),
        (TRIANGLE_IN_SEVEN, (SQUARE,), False, True),
        (TRIANGLE_IN_SIX, (SQUARE, TRAPEZOID), False, True),
        # its hexagon and pentagon aren't triangles
        (TRIANGLE_IN_SEVEN, (SQUARE,), True, False),
        (SQUARE_PUZZLE, (SQUARE, PARALLELOGRAM), True, True),
        (SQUARE_PARALLELOGRAM_CUT, (SQUARE, PARALLELOGRAM), True, True),
        (TWO_RECTANGLES_CUT, (RECTANGLE, RECTANGLE), False, True),
        # one rectangle of the two
        (RECTANGLE_SQUARE_CUT, (RECTANGLE, RECTANGLE), False, False),
        (RECTANGLE_SQUARE_CUT, (PARALLELOGRAM,), False, False),
    ],
)
def test_fits(
    cut: CutFigure, names: tuple[FigureName, ...], only_triangles: bool, expected: bool
) -> None:
    """A cut figure fits when its quadrilaterals include ``names``, as many of each, and with
    ``only_triangles``, its other sections are triangles."""
    assert _fits(cut, names, only_triangles) is expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            # sections 0, 2 and 6 are the triangles; no three quadrilaterals to list, so the
            # last list of all
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (0, 2, 6), 0, 3),
            MultipleChoice(
                (
                    Sections((4, 5, 6)),
                    Sections((1, 3, 5)),
                    Sections((1, 2, 6)),
                    Sections((0, 2, 6)),
                ),
                frozenset({3}),
            ),
        ),
        (
            # section 3 is the pentagon: the hexagon swapped in, then a quadrilateral, then a
            # triangle
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (3,), 0, 5),
            MultipleChoice(
                (Sections((6,)), Sections((5,)), Sections((1,)), Sections((3,))),
                frozenset({3}),
            ),
        ),
    ],
)
def test_section_choices_for_sides_other_than_four(
    data: CutQuestionData, expected: MultipleChoice[Sections], monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A which question's wrong lists are a right section swapped for the one with the most sides,
    a list with none right and the most sides, and one all triangles, or all quadrilaterals for
    a question about triangles, else the next list.

    - ``random.shuffle`` reverses the list: lists are taken from the last, and the right one is
      placed last.
    """
    reverse_shuffle(monkeypatch)
    assert section_choices(data) == expected
