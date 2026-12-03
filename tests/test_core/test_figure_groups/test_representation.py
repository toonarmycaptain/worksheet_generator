"""
Tests for what a groups question shows: its question, its table of groups, its figures' labels,
its statements to choose from, and its answer.
"""

import pytest

from core.drawn_objects import DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figure_groups.representation import (
    claim_text,
    groups_labels,
    groups_list,
    groups_question_text,
    groups_solution,
    groups_table,
    rule_text,
    shows_objects,
)
from core.figures.attributes import FigureName
from core.figures.flat import RegularPolygon, ShownFigure
from core.figures.real_objects import OBJECT_POSES, ShownObject
from core.figures.solids import SolidName
from core.figures.traits import Name, Shown, Trait

SQUARE = ShownFigure(RegularPolygon(4))
TRIANGLE = ShownFigure(RegularPolygon(3))
CAN = ShownObject(DrawnObject.CAN, OBJECT_POSES[DrawnObject.CAN][0])
GLOBE = ShownObject(DrawnObject.GLOBE, OBJECT_POSES[DrawnObject.GLOBE][0])
FLAT_RULES = (Trait.SIDES_4, Trait.EQUAL_SIDES, Trait.POLYGON)
SOLID_RULES = (Trait.PRISM, Trait.PYRAMID, Trait.CURVED_SURFACE)
STORY = (
    "Ana put figures into groups based on certain attributes. Sometimes Ana put figures into "
    "more than one group."
)
OTHER_STORY = (
    "Ana sorted figures into groups by their attributes. Some figures went into more than one "
    "group."
)


@pytest.mark.parametrize(
    ("subject", "figures", "wording", "choices", "expected"),
    [
        (
            FigureName.SQUARE,
            (),
            0,
            False,
            f"{STORY} Write the number of every group a square could be put into.",
        ),
        (
            SolidName.OCTAGONAL_PRISM,
            (),
            1,
            False,
            f"{OTHER_STORY} Which groups could an octagonal prism be put into? "
            "Write the number of each one.",
        ),
        # a shown subject is the only figure, a figure or an object
        (
            0,
            (SQUARE,),
            0,
            False,
            f"{STORY} Write the number of every group this figure could be put into.",
        ),
        (
            0,
            (CAN,),
            1,
            False,
            f"{OTHER_STORY} Which groups could this object be put into? "
            "Write the number of each one.",
        ),
        # the wordings repeat past the last
        (
            FigureName.SQUARE,
            (),
            2,
            False,
            f"{STORY} Write the number of every group a square could be put into.",
        ),
        (FigureName.SQUARE, (), 0, True, f"{STORY} Which statement is true?"),
        (
            FigureName.SQUARE,
            (),
            1,
            True,
            f"{OTHER_STORY} Which statement about the groups is true?",
        ),
        (
            1,
            (SQUARE, TRIANGLE),
            0,
            True,
            f"{STORY} Which statement about the figures is true?",
        ),
        (
            1,
            (CAN, GLOBE),
            1,
            True,
            f"{OTHER_STORY} Which statement about the objects shown is true?",
        ),
        # figures and objects together are figures
        (
            1,
            (SQUARE, CAN),
            0,
            True,
            f"{STORY} Which statement about the figures is true?",
        ),
    ],
)
def test_groups_question_text(
    subject: Name | int,
    figures: tuple[Shown, ...],
    wording: int,
    choices: bool,
    expected: str,
) -> None:
    """A groups question tells its story, then asks about a named figure, the figure or object
    shown, or for the true statement about the groups, the figures or the objects."""
    data = GroupsQuestionData("Ana", FLAT_RULES, subject, (0,), figures, wording)
    assert groups_question_text(data, choices) == expected


@pytest.mark.parametrize(
    ("rules", "figures", "wording", "expected"),
    [
        (
            FLAT_RULES,
            (),
            0,
            (
                ("1", "Has exactly 4 sides"),
                ("2", "Has all sides congruent"),
                ("3", "Is a polygon"),
            ),
        ),
        (
            FLAT_RULES,
            (SQUARE,),
            1,
            (
                ("1", "Has exactly 4 sides"),
                ("2", "Has all sides of equal length"),
                ("3", "Is a polygon"),
            ),
        ),
        (
            SOLID_RULES,
            (),
            0,
            (("1", "Is a prism"), ("2", "Is a pyramid"), ("3", "Has a curved surface")),
        ),
        # rules said of objects when every figure shown is one
        (
            SOLID_RULES,
            (CAN, GLOBE),
            0,
            (
                ("1", "Is shaped like a prism"),
                ("2", "Is shaped like a pyramid"),
                ("3", "Has a curved surface"),
            ),
        ),
    ],
)
def test_groups_table(
    rules: tuple[Trait, ...],
    figures: tuple[Shown, ...],
    wording: int,
    expected: tuple[tuple[str, str], ...],
) -> None:
    """A groups table is titled with the person's figures and numbers each group's rule."""
    data = GroupsQuestionData("Ana", rules, 0, (0,), figures, wording)
    assert groups_table(data) == ("Ana's Figures", expected)


@pytest.mark.parametrize(
    ("figures", "expected"),
    [
        ((), False),
        ((SQUARE,), False),
        ((CAN,), True),
        ((CAN, GLOBE), True),
        ((CAN, SQUARE), False),
    ],
)
def test_shows_objects(figures: tuple[Shown, ...], expected: bool) -> None:
    """A groups question shows objects only when it shows figures and every one is an object."""
    data = GroupsQuestionData("Ana", SOLID_RULES, 0, (0,), figures)
    assert shows_objects(data) is expected


@pytest.mark.parametrize(
    ("rule", "wording", "objects", "expected"),
    [
        (Trait.EQUAL_SIDES, 0, False, "Has all sides congruent"),
        (Trait.EQUAL_SIDES, 1, False, "Has all sides of equal length"),
        (Trait.EQUAL_SIDES, 2, False, "Has all sides congruent"),
        (Trait.EQUAL_SIDES, 1, True, "Has all sides of equal length"),
        (Trait.PRISM, 0, False, "Is a prism"),
        (Trait.PRISM, 0, True, "Is shaped like a prism"),
        (Trait.PYRAMID, 1, True, "Is shaped like a pyramid"),
        (Trait.CURVED_SURFACE, 0, True, "Has a curved surface"),
        (Trait.SIDES_3, 0, False, "Has exactly 3 sides"),
        (Trait.MORE_THAN_4_SIDES, 0, False, "Has more than 4 sides"),
        (Trait.VERTICES_6, 0, False, "Has exactly 6 vertices"),
        (Trait.MORE_EDGES, 0, True, "Has more than 8 edges"),
    ],
)
def test_rule_text(rule: Trait, wording: int, objects: bool, expected: str) -> None:
    """A rule is capitalised, its congruent sides worded by the wording, and a prism or pyramid
    rule said of an object as its shape."""
    assert rule_text(rule, wording, objects) == expected


def test_rule_text_defaults_to_the_first_wording_said_of_figures() -> None:
    """Without a wording or ``objects``, congruent sides take the first wording."""
    assert rule_text(Trait.EQUAL_SIDES) == "Has all sides congruent"


@pytest.mark.parametrize(
    ("figures", "expected"),
    [
        ((), ()),
        ((SQUARE,), ()),
        ((SQUARE, TRIANGLE), ("Figure W", "Figure X")),
        ((SQUARE, TRIANGLE, CAN, GLOBE), ("Figure W", "Figure X", "Figure Y", "Figure Z")),
    ],
)
def test_groups_labels(figures: tuple[Shown, ...], expected: tuple[str, ...]) -> None:
    """Figures are lettered W to Z when there are two or more; one figure has no label."""
    data = GroupsQuestionData("Ana", FLAT_RULES, 0, (0,), figures)
    assert groups_labels(data) == expected


@pytest.mark.parametrize(
    ("subject", "groups", "names", "expected"),
    [
        (FigureName.SQUARE, (0, 1, 2), (), "A square could be put into all the groups."),
        (
            SolidName.OCTAGONAL_PRISM,
            (1,),
            (),
            "An octagonal prism could be put into Group 2 only.",
        ),
        (1, (0, 2), (), "Figure X could be put into Groups 1 and 3 only."),
        (3, (0, 1), (), "Figure Z could be put into Groups 1 and 2 only."),
        (0, (1,), ("can", "globe"), "The can could be put into Group 2 only."),
        (1, (0, 1, 2), ("can", "globe"), "The globe could be put into all the groups."),
        # names call only shown figures
        (FigureName.TRIANGLE, (2,), ("can",), "A triangle could be put into Group 3 only."),
    ],
)
def test_claim_text(
    subject: Name | int, groups: tuple[int, ...], names: tuple[str, ...], expected: str
) -> None:
    """A statement names its figure, by name, letter or the shown figure's name, and says its
    groups only, or all the groups."""
    assert claim_text(GroupClaim(subject, groups), names) == expected


@pytest.mark.parametrize(
    ("subject", "answer", "figures", "choices", "names", "expected"),
    [
        (FigureName.SQUARE, (0, 2), (), False, (), "Groups 1 and 3"),
        (0, (1,), (CAN,), False, ("can",), "Group 2"),
        (
            FigureName.SQUARE,
            (1,),
            (),
            True,
            (),
            "A square could be put into Group 2 only.",
        ),
        (
            2,
            (0, 1, 2),
            (SQUARE, TRIANGLE, SQUARE, TRIANGLE),
            True,
            (),
            "Figure Y could be put into all the groups.",
        ),
        (
            1,
            (0, 1),
            (CAN, GLOBE),
            True,
            ("can", "globe"),
            "The globe could be put into Groups 1 and 2 only.",
        ),
    ],
)
def test_groups_solution(
    subject: Name | int,
    answer: tuple[int, ...],
    figures: tuple[Shown, ...],
    choices: bool,
    names: tuple[str, ...],
    expected: str,
) -> None:
    """A groups question's answer is the true statement as a choice, else its groups listed."""
    data = GroupsQuestionData("Ana", FLAT_RULES, subject, answer, figures)
    assert groups_solution(data, choices, names) == expected


@pytest.mark.parametrize(
    ("groups", "expected"),
    [
        ((1,), "Group 2"),
        ((0, 2), "Groups 1 and 3"),
        ((0, 1, 2), "Groups 1, 2, and 3"),
    ],
)
def test_groups_list(groups: tuple[int, ...], expected: str) -> None:
    """Groups are listed by number, one, two joined by "and", or three with commas."""
    assert groups_list(groups) == expected
