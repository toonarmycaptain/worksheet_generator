"""Tests for the sorting figures question data: the names an object's shape can be called."""

from core.figures.solids import SolidName
from core.sorting_figures.data import OBJECT_SOLID_NAMES


def test_object_solid_names_are_the_solid_names_a_real_object_is_shaped_like_in_order() -> None:
    """``OBJECT_SOLID_NAMES`` holds every solid's name some object is shaped like, in the order
    of the solid names, and no pyramid but the square one."""
    assert OBJECT_SOLID_NAMES == (
        SolidName.CUBE,
        SolidName.TRIANGULAR_PRISM,
        SolidName.RECTANGULAR_PRISM,
        SolidName.SQUARE_PYRAMID,
        SolidName.CYLINDER,
        SolidName.CONE,
        SolidName.SPHERE,
    )
