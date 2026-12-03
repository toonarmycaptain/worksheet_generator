"""
Tests for how a figure fits the rules of a table of groups, the sets of rules drawn, the
questions made, and the statements to choose from.

Scripted tests replace these functions, as each case says:

- ``random.choice`` returns the last item, or the case's picks.
- ``random.shuffle`` reverses the list.
- ``random.random`` returns the case's numbers.
- ``random.randrange`` returns the case's numbers.
"""

import pytest

from core.figure_groups.data import (
    FLAT_GROUP_NAMES,
    FLAT_GROUP_RULES,
    GroupClaim,
    GroupsQuestionData,
)
from core.figure_groups.generator import (
    claim_fits,
    claim_sizes,
    drawn_fit,
    fitted,
    groups_choices,
    named_subjects,
    question_about,
    rule_sets,
    subject_fits,
    subjects,
    wrong_claim,
)
from core.figures.attributes import FigureName
from core.figures.flat import Curve, CurvedShape, RegularPolygon, ShownFigure
from core.figures.shapes import figures_named
from core.figures.solids import SolidName
from core.figures.traits import Fit, Name, Trait
from core.question import MultipleChoice
from tests.helpers import (
    LAST,
    choice_returns,
    choose_last,
    random_always_returns,
    randrange_returns,
    reverse_shuffle,
)

TRIANGLE = ShownFigure(RegularPolygon(3))
SQUARE = ShownFigure(RegularPolygon(4))
RECTANGLE = ShownFigure(figures_named(FigureName.RECTANGLE)[0])
CIRCLE = ShownFigure(CurvedShape(Curve.CIRCLE, 4))


@pytest.mark.parametrize(
    ("trait", "shown", "expected"),
    [
        (Trait.EQUAL_SIDES, ShownFigure(RegularPolygon(3)), Fit.ALWAYS),
        (Trait.EQUAL_SIDES, ShownFigure(figures_named(FigureName.RECTANGLE)[0]), Fit.NEVER),
        # a curved shape never has all sides congruent
        (Trait.EQUAL_SIDES, ShownFigure(CurvedShape(Curve.CIRCLE, 4)), Fit.NEVER),
        (Trait.SIDES_6, ShownFigure(RegularPolygon(6)), Fit.ALWAYS),
        (Trait.SIDES_6, ShownFigure(RegularPolygon(5)), Fit.NEVER),
        (Trait.VERTICES_3, ShownFigure(RegularPolygon(3)), Fit.ALWAYS),
    ],
)
def test_drawn_fit(trait: Trait, shown: ShownFigure, expected: Fit) -> None:
    """A drawn figure always or never fits a rule."""
    assert drawn_fit(trait, shown) is expected


@pytest.mark.parametrize(
    ("fits", "expected"),
    [
        ((Fit.ALWAYS, Fit.ALWAYS, Fit.NEVER), (0, 1)),
        ((Fit.NEVER, Fit.ALWAYS, Fit.ALWAYS), (1, 2)),
        ((Fit.NEVER, Fit.NEVER, Fit.NEVER), ()),
        ((Fit.ALWAYS, Fit.ALWAYS, Fit.ALWAYS), (0, 1, 2)),
        # a figure that fits a rule only sometimes has no answer
        ((Fit.ALWAYS, Fit.SOMETIMES, Fit.ALWAYS), None),
    ],
)
def test_fitted(fits: tuple[Fit, ...], expected: tuple[int, ...] | None) -> None:
    """The positions of the rules a figure always fits, or ``None`` when it fits one only
    sometimes."""
    assert fitted(fits) == expected


@pytest.mark.parametrize(
    ("rules", "expected"),
    [
        ((Trait.EQUAL_SIDES, Trait.SIDES_3, Trait.POLYGON), True),
        ((Trait.SIDES_4, Trait.VERTICES_5, Trait.MORE_THAN_4_SIDES), True),
        ((Trait.MORE_SIDES, Trait.MORE_THAN_4_SIDES, Trait.POLYGON), True),
        # exactly 4 sides picks out the same figures as being a quadrilateral
        ((Trait.SIDES_4, Trait.POLYGON, Trait.QUADRILATERAL), False),
        ((Trait.VERTICES_4, Trait.MORE_SIDES, Trait.QUADRILATERAL), False),
        # the same count of sides, once by its vertices
        ((Trait.SIDES_3, Trait.VERTICES_3, Trait.POLYGON), False),
        ((Trait.EQUAL_SIDES, Trait.SIDES_6, Trait.VERTICES_6), False),
    ],
)
def test_rule_sets_leave_out_twins(rules: tuple[Trait, ...], expected: bool) -> None:
    """A set of the flat figures' rules is drawn only if no two pick out the same figures."""
    assert (rules in rule_sets(FLAT_GROUP_RULES, FLAT_GROUP_NAMES)) is expected


def test_rule_sets_count() -> None:
    """
    Of the 13 flat figures' rules, 8 kinds pick out different figures: exactly 3, 4, 5 and 6
    sides (each with its count of vertices, and 4 with being a quadrilateral), all sides
    congruent, more than 3, more than 4 sides, and being a polygon; their sizes 2, 3, 2, 2, 1, 1,
    1, 1 make 222 sets of three different kinds.
    """
    assert len(rule_sets(FLAT_GROUP_RULES, FLAT_GROUP_NAMES)) == 222


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        (
            2,
            (
                ("square", (Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3)),
                ("triangle", (Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3)),
            ),
        ),
        (3, (("square", (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.POLYGON)),)),
        # the triangle fits all sides congruent only sometimes
        (1, ()),
    ],
)
def test_subjects(size: int, expected: tuple[tuple[str, tuple[Trait, ...]], ...]) -> None:
    """Each kind of figure with a set of rules of which it always fits ``size`` and never the
    rest, sets in order, then kinds; a set it fits any rule of only sometimes is left out."""
    sets = (
        (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.POLYGON),
        (Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3),
    )
    kinds = (
        (
            "square",
            {
                Trait.EQUAL_SIDES: Fit.ALWAYS,
                Trait.SIDES_4: Fit.ALWAYS,
                Trait.POLYGON: Fit.ALWAYS,
                Trait.SIDES_3: Fit.NEVER,
            },
        ),
        (
            "triangle",
            {
                Trait.EQUAL_SIDES: Fit.SOMETIMES,
                Trait.SIDES_4: Fit.NEVER,
                Trait.POLYGON: Fit.ALWAYS,
                Trait.SIDES_3: Fit.ALWAYS,
            },
        ),
    )
    assert subjects(size, sets, kinds) == expected


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        (
            2,
            (
                (FigureName.SQUARE, (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.SIDES_3)),
                (FigureName.SQUARE, (Trait.EQUAL_SIDES, Trait.POLYGON, Trait.SIDES_3)),
                (FigureName.SQUARE, (Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3)),
                (FigureName.TRIANGLE, (Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3)),
            ),
        ),
        (3, ((FigureName.SQUARE, (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.POLYGON)),)),
        (1, ()),
    ],
)
def test_named_subjects(size: int, expected: tuple[tuple[Name, tuple[Trait, ...]], ...]) -> None:
    """Every name with a set of the rules, all four sets of three picking out different
    figures between a square and a triangle, of which every figure of that name has ``size``
    and none the rest: a triangle has all sides congruent only sometimes."""
    rules = (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.POLYGON, Trait.SIDES_3)
    names = (FigureName.SQUARE, FigureName.TRIANGLE)
    assert named_subjects(size, rules, names) == expected


@pytest.mark.parametrize(
    ("groups", "fits", "subject", "figures", "expected"),
    [
        (
            (0, 2),
            (Fit.NEVER, Fit.ALWAYS, Fit.ALWAYS),
            FigureName.SQUARE,
            (),
            GroupsQuestionData(
                "Carla",
                (Trait.POLYGON, Trait.SIDES_3, Trait.SIDES_4),
                FigureName.SQUARE,
                (0, 2),
                (),
                5,
            ),
        ),
        # a rule fitted only sometimes goes with those never fitted
        (
            (1,),
            (Fit.SOMETIMES, Fit.ALWAYS, Fit.NEVER),
            0,
            (TRIANGLE,),
            GroupsQuestionData(
                "Carla",
                (Trait.SIDES_3, Trait.POLYGON, Trait.SIDES_4),
                0,
                (1,),
                (TRIANGLE,),
                5,
            ),
        ),
    ],
)
def test_question_about(
    monkeypatch: pytest.MonkeyPatch,
    groups: tuple[int, ...],
    fits: tuple[Fit, ...],
    subject: Name | int,
    figures: tuple[ShownFigure, ...],
    expected: GroupsQuestionData,
) -> None:
    """
    The rules the subject always fits fall at the answer's positions, the rest elsewhere, with
    a person and a wording.

    - ``random.shuffle`` reverses each list of rules, so they're placed from the first.
    - ``random.choice`` takes the last person.
    - ``random.randrange`` returns wording 5.
    """
    reverse_shuffle(monkeypatch)
    choose_last(monkeypatch)
    randrange_returns(monkeypatch, [5])
    rules = (Trait.SIDES_3, Trait.POLYGON, Trait.SIDES_4)
    assert question_about(groups, rules, fits, subject, figures) == expected


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        (FigureName.SQUARE, (Fit.ALWAYS, Fit.ALWAYS, Fit.ALWAYS)),
        (FigureName.TRIANGLE, (Fit.SOMETIMES, Fit.NEVER, Fit.ALWAYS)),
        # shown figures, by their positions
        (0, (Fit.ALWAYS, Fit.NEVER, Fit.ALWAYS)),
        (1, (Fit.NEVER, Fit.ALWAYS, Fit.ALWAYS)),
    ],
)
def test_subject_fits(subject: Name | int, expected: tuple[Fit, ...]) -> None:
    """A name fits each rule as every figure of it does; a shown figure as it's drawn."""
    data = GroupsQuestionData(
        "Carla",
        (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.POLYGON),
        FigureName.SQUARE,
        (0, 1, 2),
        (TRIANGLE, RECTANGLE),
    )
    assert subject_fits(data, subject) == expected


def test_claim_sizes(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Three counts of groups, each an answer's.

    - ``random.choice`` picks one group, two, then all three.
    """
    choice_returns(monkeypatch, [(0,), (1, 2), (0, 1, 2)])
    assert claim_sizes() == [1, 2, 3]


@pytest.mark.parametrize(
    ("fits", "size", "expected"),
    [
        ((Fit.ALWAYS, Fit.NEVER, Fit.NEVER), 0, True),
        ((Fit.ALWAYS, Fit.NEVER, Fit.NEVER), 2, True),
        ((Fit.ALWAYS, Fit.NEVER, Fit.NEVER), 1, False),
        ((Fit.ALWAYS, Fit.NEVER, Fit.NEVER), 3, False),
        ((Fit.ALWAYS, Fit.ALWAYS, Fit.ALWAYS), 2, True),
        ((Fit.NEVER, Fit.NEVER, Fit.NEVER), 1, True),
        # a rule fitted only sometimes
        ((Fit.ALWAYS, Fit.SOMETIMES, Fit.NEVER), 2, False),
    ],
)
def test_claim_fits(fits: tuple[Fit, ...], size: int, expected: bool) -> None:
    """A false statement claims one group more or fewer than a figure beyond argument has."""
    assert claim_fits(fits, size) is expected


@pytest.mark.parametrize(
    ("subject", "size", "expected"),
    [
        # a square has groups 1 and 3
        (FigureName.SQUARE, 3, GroupClaim(FigureName.SQUARE, (0, 1, 2))),
        (FigureName.SQUARE, 1, GroupClaim(FigureName.SQUARE, (0,))),
        # no flip gives two groups, nor does one asked for: the last flip
        (FigureName.SQUARE, 2, GroupClaim(FigureName.SQUARE, (0,))),
        (FigureName.SQUARE, None, GroupClaim(FigureName.SQUARE, (0,))),
        # a triangle fits all sides congruent only sometimes: left out, never flipped
        (FigureName.TRIANGLE, 1, GroupClaim(FigureName.TRIANGLE, (1,))),
        # a shown figure, by its position: the rectangle has group 3 only
        (1, 2, GroupClaim(1, (1, 2))),
    ],
)
def test_wrong_claim(
    monkeypatch: pytest.MonkeyPatch, subject: Name | int, size: int | None, expected: GroupClaim
) -> None:
    """
    A false statement about the subject's groups: one rule it fits beyond argument flipped,
    claiming ``size`` groups where a flip can.

    - ``random.random`` always returns 0.99, so no rule fitted only sometimes is claimed.
    - ``random.choice`` takes the last flip.
    """
    random_always_returns(monkeypatch, 0.99)
    choose_last(monkeypatch)
    data = GroupsQuestionData(
        "Carla",
        (Trait.EQUAL_SIDES, Trait.SIDES_3, Trait.POLYGON),
        FigureName.SQUARE,
        (0, 2),
        (TRIANGLE, RECTANGLE),
    )
    assert wrong_claim(data, subject, size) == expected


@pytest.mark.parametrize(
    ("subject", "message"),
    [
        # a cube's faces have 3 or 4 sides only sometimes, and the one group left can't go
        (SolidName.CUBE, "Cannot choose from an empty sequence"),
    ],
)
def test_wrong_claim_errors(
    monkeypatch: pytest.MonkeyPatch, subject: Name | int, message: str
) -> None:
    """
    A subject beyond argument on one rule only, which it fits, has no false statement.

    - ``random.random`` always returns 0.99, so no rule fitted only sometimes is claimed.
    """
    random_always_returns(monkeypatch, 0.99)
    data = GroupsQuestionData("Carla", (Trait.SIDES_3, Trait.SIDES_4, Trait.PRISM), subject, (2,))
    with pytest.raises(IndexError) as error:
        wrong_claim(data, subject)
    assert str(error.value) == message


def test_groups_choices_about_figures_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The true statement about the subject, the triangle, and a false one about each other
    figure shown, claiming one group more than it has, or two of the square's three.

    - ``random.random`` always returns 0.99.
    - ``random.choice`` takes the last flip.
    - ``random.shuffle`` reverses the statements, so the true one comes last.
    """
    random_always_returns(monkeypatch, 0.99)
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    data = GroupsQuestionData(
        "Carla",
        (Trait.EQUAL_SIDES, Trait.SIDES_3, Trait.MORE_SIDES),
        0,
        (0, 1),
        (TRIANGLE, SQUARE, RECTANGLE, CIRCLE),
    )
    expected = MultipleChoice(
        (
            GroupClaim(3, (2,)),
            GroupClaim(2, (1, 2)),
            GroupClaim(1, (0, 1, 2)),
            GroupClaim(0, (0, 1)),
        ),
        frozenset({3}),
    )
    assert groups_choices(data, ()) == expected


def test_groups_choices_about_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The true statement about the subject, and false ones about other names beyond argument on
    two rules at least, each the first name left that can claim the count dealt, or the first
    left when none can: the circle, which has no groups, can't claim two.

    - ``random.shuffle`` reverses the names, then the statements, so the true one comes last.
    - ``random.choice`` deals one group, two, then three, then takes each last flip.
    - ``random.random`` always returns 0.99.
    """
    reverse_shuffle(monkeypatch)
    choice_returns(monkeypatch, [(0,), (0, 1), (0, 1, 2), LAST, LAST, LAST])
    random_always_returns(monkeypatch, 0.99)
    data = GroupsQuestionData(
        "Carla", (Trait.SIDES_3, Trait.POLYGON, Trait.MORE_SIDES), FigureName.TRIANGLE, (0, 1)
    )
    names = (
        FigureName.TRIANGLE,
        FigureName.SQUARE,
        FigureName.RECTANGLE,
        FigureName.CIRCLE,
        FigureName.HEXAGON,
    )
    expected = MultipleChoice(
        (
            GroupClaim(FigureName.RECTANGLE, (0, 1, 2)),
            GroupClaim(FigureName.CIRCLE, (2,)),
            GroupClaim(FigureName.HEXAGON, (1,)),
            GroupClaim(FigureName.TRIANGLE, (0, 1)),
        ),
        frozenset({3}),
    )
    assert groups_choices(data, names) == expected
