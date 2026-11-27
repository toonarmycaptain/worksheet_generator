"""
Solids: prisms and pyramids on a polygon base, cylinders, cones and spheres, their names and
their attributes: faces, edges, vertices, bases, and flat and curved surfaces.

A prism or pyramid is described standing upright on its base, a polygon with no dents measured
in lattice steps as a flat figure is, and every prism stands straight up from its base, every
pyramid's tip above its base's middle. ``solid_views`` turns a solid and works out how it's
drawn.
"""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from math import cos, isclose, pi

from core.figures.attributes import FigureName, figure_name
from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.lattice import squared_length

type Base = LatticePolygon | RegularPolygon


class SolidKind(StrEnum):
    """The family a solid belongs to: a cube is a prism. Values are stable identifiers for the
    API and storage, and the words a question uses."""

    PRISM = "prism"
    PYRAMID = "pyramid"
    CYLINDER = "cylinder"
    CONE = "cone"
    SPHERE = "sphere"


class SolidName(StrEnum):
    """
    What a solid is called: a prism or pyramid by its base, a square-based prism a cube when
    its edges are all the same length and a rectangular prism otherwise, a square-based pyramid
    a square pyramid. Values are stable identifiers for the API and storage, and the words a
    question uses.
    """

    CUBE = "cube"
    TRIANGULAR_PRISM = "triangular prism"
    RECTANGULAR_PRISM = "rectangular prism"
    PENTAGONAL_PRISM = "pentagonal prism"
    HEXAGONAL_PRISM = "hexagonal prism"
    HEPTAGONAL_PRISM = "heptagonal prism"
    OCTAGONAL_PRISM = "octagonal prism"
    TRIANGULAR_PYRAMID = "triangular pyramid"
    SQUARE_PYRAMID = "square pyramid"
    RECTANGULAR_PYRAMID = "rectangular pyramid"
    PENTAGONAL_PYRAMID = "pentagonal pyramid"
    HEXAGONAL_PYRAMID = "hexagonal pyramid"
    HEPTAGONAL_PYRAMID = "heptagonal pyramid"
    OCTAGONAL_PYRAMID = "octagonal pyramid"
    CYLINDER = "cylinder"
    CONE = "cone"
    SPHERE = "sphere"


# A prism's or pyramid's name from how many sides its base has, when that isn't 4
_PRISM_NAMES = {
    3: SolidName.TRIANGULAR_PRISM,
    5: SolidName.PENTAGONAL_PRISM,
    6: SolidName.HEXAGONAL_PRISM,
    7: SolidName.HEPTAGONAL_PRISM,
    8: SolidName.OCTAGONAL_PRISM,
}
_PYRAMID_NAMES = {
    3: SolidName.TRIANGULAR_PYRAMID,
    5: SolidName.PENTAGONAL_PYRAMID,
    6: SolidName.HEXAGONAL_PYRAMID,
    7: SolidName.HEPTAGONAL_PYRAMID,
    8: SolidName.OCTAGONAL_PYRAMID,
}


def _check_base(base: Base, height: int, solid: str) -> None:
    """Raise ``ValueError`` for a base with a dent or a height that isn't positive."""
    if isinstance(base, LatticePolygon) and base.dents:
        raise ValueError(f"A {solid}'s base has no dents, unlike {base.corners}.")
    if height < 1:
        raise ValueError(f"A {solid}'s height is positive, not {height}.")


@dataclass(frozen=True)
class Prism:
    """
    A prism standing on one of its two bases, ``base``, the other ``height`` lattice steps
    straight above it.

    Raises ``ValueError`` for a base with a dent or a height that isn't positive.
    """

    base: Base
    height: int

    def __post_init__(self) -> None:
        _check_base(self.base, self.height, "prism")


@dataclass(frozen=True)
class Pyramid:
    """
    A pyramid standing on its base, ``base``, its tip ``height`` lattice steps above the base's
    middle.

    Raises ``ValueError`` for a base with a dent or a height that isn't positive.
    """

    base: Base
    height: int

    def __post_init__(self) -> None:
        _check_base(self.base, self.height, "pyramid")


def _check_round(diameter: int, height: int, solid: str) -> None:
    """Raise ``ValueError`` for a diameter or height that isn't positive."""
    if diameter < 1 or height < 1:
        raise ValueError(
            f"A {solid}'s diameter and height are positive, not {diameter} and {height}."
        )


@dataclass(frozen=True)
class Cylinder:
    """
    A cylinder standing on one of its circular bases, ``diameter`` lattice steps across, the
    other ``height`` steps straight above it.

    Raises ``ValueError`` for a diameter or height that isn't positive.
    """

    diameter: int
    height: int

    def __post_init__(self) -> None:
        _check_round(self.diameter, self.height, "cylinder")


@dataclass(frozen=True)
class Cone:
    """
    A cone standing on its circular base, ``diameter`` lattice steps across, its tip ``height``
    steps above the base's middle.

    Raises ``ValueError`` for a diameter or height that isn't positive.
    """

    diameter: int
    height: int

    def __post_init__(self) -> None:
        _check_round(self.diameter, self.height, "cone")


@dataclass(frozen=True)
class Sphere:
    """
    A sphere ``diameter`` lattice steps across.

    Raises ``ValueError`` for a diameter that isn't positive.
    """

    diameter: int

    def __post_init__(self) -> None:
        if self.diameter < 1:
            raise ValueError(f"A sphere's diameter is positive, not {self.diameter}.")


type Solid = Prism | Pyramid | Cylinder | Cone | Sphere


@dataclass(frozen=True)
class SolidAttributes:
    """
    A solid's attributes. ``faces`` and ``edges`` are a prism's or pyramid's counts, ``None``
    for a solid with a curved surface, whose faces and edges different books count differently;
    every solid's ``flat_surfaces`` and ``curved_surfaces`` are counted instead. ``vertices``
    counts a cone's tip. ``bases`` are a prism's or cylinder's 2, a pyramid's or cone's 1 and a
    sphere's 0, and ``base_shape`` names them: a circle for a cylinder or cone, ``None`` for a
    sphere. ``face_shapes`` names every flat surface, the bases first, each by its most
    particular name: a prism's side face as tall as it's wide is a square.
    """

    kind: SolidKind
    faces: int | None
    edges: int | None
    vertices: int
    flat_surfaces: int
    curved_surfaces: int
    bases: int
    base_shape: FigureName | None
    face_shapes: tuple[FigureName, ...]


def solid_attributes(solid: Solid) -> SolidAttributes:
    """Return ``solid``'s attributes."""
    match solid:
        case Prism():
            sides, base = solid.base.sides, _base_name(solid.base)
            sides_shapes = tuple(
                FigureName.SQUARE if _equal(length, solid.height**2) else FigureName.RECTANGLE
                for length in _squared_side_lengths(solid.base)
            )
            return SolidAttributes(
                SolidKind.PRISM,
                sides + 2,
                3 * sides,
                2 * sides,
                sides + 2,
                0,
                2,
                base,
                (base, base, *sides_shapes),
            )
        case Pyramid():
            sides, base = solid.base.sides, _base_name(solid.base)
            return SolidAttributes(
                SolidKind.PYRAMID,
                sides + 1,
                2 * sides,
                sides + 1,
                sides + 1,
                0,
                1,
                base,
                (base, *(FigureName.TRIANGLE,) * sides),
            )
        case Cylinder():
            circles = (FigureName.CIRCLE, FigureName.CIRCLE)
            return SolidAttributes(
                SolidKind.CYLINDER, None, None, 0, 2, 1, 2, FigureName.CIRCLE, circles
            )
        case Cone():
            return SolidAttributes(
                SolidKind.CONE, None, None, 1, 1, 1, 1, FigureName.CIRCLE, (FigureName.CIRCLE,)
            )
        case Sphere():
            return SolidAttributes(SolidKind.SPHERE, None, None, 0, 0, 1, 0, None, ())


def solid_name(solid: Solid) -> SolidName | None:
    """Return what ``solid`` is called, or ``None`` for a prism or pyramid whose base gives it
    no name here: a quadrilateral that's neither a square nor a rectangle, or a polygon of more
    than 8 sides."""
    match solid:
        case Prism():
            base = _base_name(solid.base)
            if base is FigureName.SQUARE and all(
                _equal(length, solid.height**2) for length in _squared_side_lengths(solid.base)
            ):
                return SolidName.CUBE
            if base in (FigureName.SQUARE, FigureName.RECTANGLE):
                return SolidName.RECTANGULAR_PRISM
            return _PRISM_NAMES.get(solid.base.sides)
        case Pyramid():
            base = _base_name(solid.base)
            if base is FigureName.SQUARE:
                return SolidName.SQUARE_PYRAMID
            if base is FigureName.RECTANGLE:
                return SolidName.RECTANGULAR_PYRAMID
            return _PYRAMID_NAMES.get(solid.base.sides)
        case Cylinder():
            return SolidName.CYLINDER
        case Cone():
            return SolidName.CONE
        case Sphere():
            return SolidName.SPHERE


def _base_name(base: Base) -> FigureName:
    """Return a base's name: a polygon always has one."""
    name = figure_name(base)
    assert name is not None  # only a curved shape has no name
    return name


def _squared_side_lengths(base: Base) -> list[Fraction | float]:
    """Return the square of each side's length of ``base``, in order round it from its first
    corner, in lattice steps: exact for a polygon on a lattice."""
    match base:
        case LatticePolygon():
            corners = base.corners
            return [
                squared_length(start, end, base.lattice)
                for start, end in zip(corners, (*corners[1:], corners[0]), strict=True)
            ]
        case RegularPolygon():
            # a chord across the circle through the corners, a sides-th of the way round it
            radius = base.size / 2
            return [2 * radius**2 * (1 - cos(2 * pi / base.sides))] * base.sides


def _equal(first: Fraction | float, second: Fraction | float) -> bool:
    """Whether two lengths are equal: exactly, or as near as floating point gets for a regular
    polygon's."""
    return first == second or isclose(first, second, rel_tol=1e-9)
