"""
Random generation of cut figure questions: a figure cut into 5 to 7 numbered sections, asking
which sections have a number of sides or how many do, or a puzzle cut on a grid, asking what its
quadrilateral pieces are called; and their lettered choices, the wrong ones the usual mistakes.

A cut is steered at the count of sections wanted (``core.figures.cuts``); a hand-drawn figure
stands in some of the time, and when a cut misses. A how many question's choices are a sheet's
own counts in a row, so a sheet makes them.
"""

import random
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from functools import cache
from itertools import combinations

from core.cut_figures.data import (
    PIECE_NAMES,
    CutForm,
    CutQuestionData,
    PieceNames,
    Sections,
    cut_of,
    ordered,
    piece_names,
)
from core.figures.attributes import FigureName
from core.figures.cuts import (
    QUADRILATERAL,
    SQUARE_PUZZLE,
    TRIANGLE_IN_SEVEN,
    TRIANGLE_IN_SIX,
    random_cut,
    random_puzzle,
    renumbered,
    section_name,
    sections_with,
)
from core.figures.flat import CutFigure, Pose, ShownFigure, straightened
from core.question import MultipleChoice, multiple_choice

# A question's ``wording`` is drawn below this, a multiple of every count of wordings it has
WORDINGS = 6
WRONG_OPTIONS = 3  # beside the right choice
CUT_SECTIONS = (5, 6, 7)
# The sides of the sections a question can ask about: triangles to hexagons
CUT_SIDES = (3, 4, 5, 6)
# The sections with those sides a which question names, by their sides: as many as a cut is
# steered to nearly every time, a hexagon about 1 time in 5
WHICH_COUNTS = {3: (2, 3), 4: (2, 3), 5: (1, 2), 6: (1,)}
# The most sections with those sides a how many question's cut is steered at, where it isn't
# every count of sections: a figure cut into 5 to 7 rarely has more pentagons or hexagons
HOW_MANY_MOST = {5: 2, 6: 1}
HOW_MANY_TRIES = 6  # the most cuts for a how many question, to have the count aimed at
CUT_BANK_SHARE = 0.15  # of cut figures, those drawn by hand, when one has the count wanted
# A puzzle of triangles but for a square and a parallelogram, as the hand-drawn one: the share
# of names questions that show one, and its quadrilaterals' names
TRIANGLES_SHARE = 0.2
TRIANGLES_NAMES = (FigureName.SQUARE, FigureName.PARALLELOGRAM)
# The pairs of names the other puzzles' quadrilateral pieces are aimed at, each in turn: the
# best names a cut along grid lines and diagonals can make, a rhombus never
PIECE_PAIRS = tuple(
    pair
    for pair in combinations(
        (FigureName.SQUARE, FigureName.RECTANGLE, FigureName.PARALLELOGRAM, FigureName.TRAPEZOID),
        2,
    )
    if pair != TRIANGLES_NAMES
)
NAME_TRIES = 6  # the most puzzles cut for a names question, to have the names aimed at
QUARTER_TURNS = (0, 90, 180, 270)  # a turned cut figure's, so its grid lines stay level
# Names a quadrilateral piece is often mistaken for, nearest first
NEAR_NAMES = {
    FigureName.SQUARE: (FigureName.RHOMBUS, FigureName.RECTANGLE),
    FigureName.RECTANGLE: (FigureName.SQUARE, FigureName.PARALLELOGRAM),
    FigureName.RHOMBUS: (FigureName.SQUARE, FigureName.PARALLELOGRAM),
    FigureName.PARALLELOGRAM: (FigureName.TRAPEZOID, FigureName.RHOMBUS),
    FigureName.TRAPEZOID: (FigureName.PARALLELOGRAM, FigureName.QUADRILATERAL),
    FigureName.QUADRILATERAL: (FigureName.TRAPEZOID, FigureName.PARALLELOGRAM),
}


def cut_question(
    form: CutForm,
    turned: bool,
    sides: int = QUADRILATERAL,
    counts: Collection[int] | None = None,
    names: Collection[FigureName] = (),
    only_triangles: bool = False,
    other_sides: Mapping[int, Collection[int]] | None = None,
) -> CutQuestionData:
    """
    Return a cut figure question in ``form`` about sections with ``sides`` sides: a figure cut
    into 5 to 7 sections, one of ``counts`` of them with those sides, ``WHICH_COUNTS`` if not
    given; a puzzle cut on a grid for a names question, aimed at quadrilaterals called ``names``
    among them and with ``only_triangles``, every other piece a triangle. A how many question
    without ``counts`` takes any count, as ``_how_many_cut`` steers it.

    With ``other_sides``, other sides to ask about with the counts of each wanted: a cut that
    misses ``counts`` asks about one of those it has a count wanted of, rather than showing a
    hand-drawn figure. With ``turned``, the figure is given a quarter turn and mirrored at
    random.
    """
    if form is CutForm.HOW_MANY and counts is None:
        cut = _how_many_cut(sides)
    else:
        wanted = WHICH_COUNTS[sides] if counts is None else counts
        cut, sides = _cut_figure(
            form is CutForm.NAMES, sides, wanted, names, only_triangles, other_sides or {}
        )
    pose = Pose(random.choice(QUARTER_TURNS), random.random() < 0.5) if turned else Pose()
    shown = ShownFigure(cut, pose)
    return CutQuestionData(
        shown, form, sections_with(cut, sides), random.randrange(WORDINGS), sides
    )


def _cut_figure(
    puzzle: bool,
    sides: int,
    counts: Collection[int],
    names: Collection[FigureName],
    only_triangles: bool,
    other_sides: Mapping[int, Collection[int]],
) -> tuple[CutFigure, int]:
    """
    Return a figure cut at random, a puzzle with ``puzzle``, with one of ``counts`` sections
    that have ``sides`` sides, aimed at quadrilaterals called ``names`` among them and with
    ``only_triangles``, every other section a triangle; and the sides it's asked about. A
    hand-drawn figure, renumbered, ``CUT_BANK_SHARE`` of the time when one fits that aim, or
    when a cut misses the count or leaves no section that can be cut again; but a cut that
    misses is kept, asking about other sides, when it has one of ``other_sides``' counts of
    them. Every count wanted is one a hand-drawn figure has.

    With ``names``, up to ``NAME_TRIES`` puzzles are cut, the first that fits the aim kept,
    else the last with the count, its names whatever resulted; with ``only_triangles``, else a
    hand-drawn figure that fits, which ``names`` must allow.
    """
    hand_drawn = (SQUARE_PUZZLE,) if puzzle else (TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX)
    bank = [each for each in hand_drawn if len(sections_with(each, sides)) in counts]
    aimed = [each for each in bank if _fits(each, names, only_triangles)]
    if aimed and random.random() < CUT_BANK_SHARE:
        return renumbered(random.choice(aimed)), sides
    # steered to one count, so each comes up about as often, but any wanted is kept
    aim = (random.choice(sorted(counts)),)
    counted = missed = None
    for _ in range(NAME_TRIES if names else 1):  # a fixed number of tries, so it always ends
        sections = random.choice(CUT_SECTIONS)
        try:
            cut = (
                random_puzzle(sections, aim, names, only_triangles)
                if puzzle
                else random_cut(sections, aim, sides=sides)
            )
        except ValueError:  # its sections grew too small to cut into so many: a miss
            continue
        if len(sections_with(cut, sides)) in counts:
            if _fits(cut, names, only_triangles):
                return cut, sides
            counted = cut
        missed = cut
    if only_triangles:
        return renumbered(random.choice(aimed)), sides
    if counted is not None:
        return counted, sides
    if missed is not None:
        asked = [
            other
            for other, wanted in other_sides.items()
            if len(sections_with(missed, other)) in wanted
        ]
        if asked:
            return missed, random.choice(asked)
    return renumbered(random.choice(bank)), sides


def _how_many_cut(sides: int) -> CutFigure:
    """
    Return a figure cut at random into 5 to 7 sections, steered at a count of sections with
    ``sides`` sides drawn from ``how_many_aims``, so with choices beside it each count in a row
    is as likely right. A miss is cut again, up to ``HOW_MANY_TRIES`` cuts, so a count steering
    rarely reaches, one hexagon, isn't mostly 0; then the last cut is kept, whatever its count.
    A hand-drawn figure, renumbered, ``CUT_BANK_SHARE`` of the time when one has the count aimed
    at, or when no cut leaves a section that can be cut again.
    """
    sections = random.choice(CUT_SECTIONS)
    aim = random.choice(how_many_aims(sides, sections))
    hand_drawn = (TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX)
    bank = [each for each in hand_drawn if len(sections_with(each, sides)) == aim]
    if bank and random.random() < CUT_BANK_SHARE:
        return renumbered(random.choice(bank))
    cut = None
    for _ in range(HOW_MANY_TRIES):  # a fixed number of tries, so it always ends
        try:
            cut = random_cut(sections, (aim,), sides=sides)
        except ValueError:  # its sections grew too small to cut into so many
            continue
        if len(sections_with(cut, sides)) == aim:
            return cut
    return cut if cut is not None else renumbered(random.choice(hand_drawn))


@cache
def how_many_aims(sides: int, sections: int) -> tuple[int, ...]:
    """
    Return the counts a how many question about sections with ``sides`` sides is steered at,
    of ``sections``: every count from 0 to ``sections``, up to ``HOW_MANY_MOST``, each as often
    as the rows of four counts from 0 to ``sections`` that hold it, as a sheet's choices of
    counts in a row are chosen.
    """
    most = HOW_MANY_MOST.get(sides, sections)
    return tuple(
        count
        for count in range(min(sections, most) + 1)
        for _ in range(min(count, sections - WRONG_OPTIONS) - max(count - WRONG_OPTIONS, 0) + 1)
    )


def _fits(cut: CutFigure, names: Collection[FigureName], only_triangles: bool) -> bool:
    """Whether ``cut`` has quadrilateral sections called ``names`` among its own, and with
    ``only_triangles``, every other section a triangle."""
    found = Counter(section_name(cut, index) for index in sections_with(cut, QUADRILATERAL))
    return not Counter(names) - found and (
        not only_triangles or all(len(straightened(each)) <= 4 for each in cut.sections)
    )


# --- choices


def section_choices(data: CutQuestionData) -> MultipleChoice[Sections]:
    """
    Return lists of sections for a which question, each as long as the answer: one with a
    right section swapped for the one with the most sides there is, one with none of them and
    the most sides, and one all of another kind, triangles, or quadrilaterals for a question
    about triangles: the usual mistakes, or any others when there aren't such lists.
    """
    cut = cut_of(data)
    sides = [len(straightened(section)) for section in cut.sections]
    lists = [
        each for each in combinations(range(len(sides)), len(data.answer)) if each != data.answer
    ]
    random.shuffle(lists)

    def right(chosen: tuple[int, ...]) -> int:
        return sum(index in data.answer for index in chosen)

    def most_sides(chosen: tuple[int, ...]) -> int:
        return max(sides[index] for index in chosen if index not in data.answer)

    swapped = sorted(
        (each for each in lists if right(each) == len(data.answer) - 1),
        key=lambda each: -most_sides(each),
    )
    none = sorted(
        (each for each in lists if right(each) == 0),
        key=lambda each: -sum(sides[index] for index in each),
    )
    other = 3 if data.sides != 3 else QUADRILATERAL
    alike = [each for each in none if all(sides[index] == other for index in each)]
    wrong: list[tuple[int, ...]] = []
    # every figure has at least 5 sections, so at least 4 lists beside the answer to fill from
    for group in (swapped, none, alike, lists, lists, lists):
        if len(wrong) == WRONG_OPTIONS:
            break
        if (pick := next((each for each in group if each not in wrong), None)) is not None:
            wrong.append(pick)
    return multiple_choice((Sections(data.answer),), tuple(Sections(each) for each in wrong))


def piece_name_choices(data: CutQuestionData) -> MultipleChoice[PieceNames]:
    """
    Return names for a puzzle's quadrilateral pieces: the right ones; one quadrilateral called a
    triangle, or another piece's name, so a piece that isn't one is counted; another called by a
    near name, with every piece of its name, so a name two pieces share isn't in three choices;
    and the first both called by a near name and with the other piece counted.
    """
    cut = cut_of(data)
    names = list(piece_names(data).names)
    random.shuffle(names)
    others = [
        section_name(cut, index) for index in range(len(cut.sections)) if index not in data.answer
    ]
    counted = FigureName.TRIANGLE if FigureName.TRIANGLE in others else random.choice(others)
    first, second = 0, 1
    right = ordered(names)
    wrong: list[PieceNames] = []

    def changed(changes: dict[int, FigureName]) -> list[FigureName]:
        return [changes.get(index, name) for index, name in enumerate(names)]

    def near(indexes: Sequence[int], rest: dict[int, FigureName]) -> PieceNames:
        # pieces at ``indexes`` share a name; of the five other best names, at most two make a
        # choice already taken
        name = names[indexes[0]]
        return next(
            choice
            for candidate in (*NEAR_NAMES[name], *PIECE_NAMES)
            if candidate is not name
            and (choice := ordered(changed({**rest, **dict.fromkeys(indexes, candidate)}))) != right
            and choice not in wrong
        )

    wrong.append(ordered(changed({first: counted})))
    wrong.append(near([index for index, name in enumerate(names) if name is names[second]], {}))
    wrong.append(near([first], {second: counted}))
    return multiple_choice((right,), tuple(wrong))
