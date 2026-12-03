"""Tests for the words that say what one figure or object with or without an attribute is or has."""

import pytest

from core.figures.trait_words import rule_words
from core.figures.traits import Trait


@pytest.mark.parametrize(
    ("trait", "has", "objects", "expected"),
    [
        (Trait.PRISM, True, False, "is a prism"),
        (Trait.PRISM, False, False, "is not a prism"),
        (Trait.PRISM, True, True, "is shaped like a prism"),
        (Trait.PRISM, False, True, "is not shaped like a prism"),
        (Trait.PYRAMID, True, True, "is shaped like a pyramid"),
        (Trait.PYRAMID, False, True, "is not shaped like a pyramid"),
        # an object's other attributes are worded as a figure's
        (Trait.CURVED_SURFACE, True, True, "has a curved surface"),
        (Trait.CURVED_SURFACE, False, True, "has no curved surface"),
        (Trait.NO_VERTICES, True, False, "has no vertices"),
        (Trait.NO_VERTICES, False, False, "has vertices"),
        (Trait.TRIANGULAR_BASE, True, False, "has at least 1 triangular base"),
        (Trait.TRIANGULAR_BASE, False, False, "has no triangular base"),
        (Trait.EQUAL_SIDES, True, False, "has all sides congruent"),
        (Trait.EQUAL_SIDES, False, False, "does not have all sides congruent"),
        (Trait.MORE_SIDES, True, False, "has more than 3 sides"),
        (Trait.MORE_SIDES, False, False, "does not have more than 3 sides"),
        # counts of parts
        (Trait.SIDES_3, True, False, "has exactly 3 sides"),
        (Trait.SIDES_3, False, False, "does not have exactly 3 sides"),
        (Trait.MORE_THAN_4_SIDES, True, False, "has more than 4 sides"),
        (Trait.VERTICES_8, True, True, "has exactly 8 vertices"),
        (Trait.FACES_5, False, False, "does not have exactly 5 faces"),
        (Trait.MORE_EDGES, True, False, "has more than 8 edges"),
        (Trait.MORE_VERTICES, False, False, "does not have more than 5 vertices"),
    ],
)
def test_rule_words(trait: Trait, has: bool, objects: bool, expected: str) -> None:
    """One figure with or without an attribute is or has it in words, a prism or pyramid said of
    an object as its shape."""
    assert rule_words(trait, has, objects) == expected


def test_rule_words_defaults_to_a_figure_with_the_attribute() -> None:
    """Without ``has`` or ``objects``, the words say what a figure with the attribute is."""
    assert rule_words(Trait.PRISM) == "is a prism"
