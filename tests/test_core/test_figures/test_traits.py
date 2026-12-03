"""
Tests for whether a shown figure, solid or object has an attribute, or could be argued either
way; what a figure is called; the solid an object is shaped like; and how a trait fits every
figure or solid of a name.
"""

import pytest

from core.drawn_objects import DrawnObject
from core.figures.attributes import FigureName
from core.figures.flat import Curve, CurvedShape, Pose, ShownFigure
from core.figures.real_objects import OBJECT_BODIES, OBJECT_POSES, ShownObject
from core.figures.shapes import CURVED_SHAPES, figures_named
from core.figures.solid_shapes import solids_named
from core.figures.solid_views import ShownSolid, SolidPose
from core.figures.solids import Solid, SolidName
from core.figures.traits import (
    Fit,
    Shown,
    Trait,
    holds,
    is_solid,
    name_fit,
    named_fit,
    shown_name,
    solid_holds,
    solid_of,
)


def _curved(curve: Curve) -> CurvedShape:
    """Return the first curved shape of ``curve``."""
    return next(each for each in CURVED_SHAPES if each.curve is curve)


def _solid(name: SolidName) -> Solid:
    """Return the first solid called ``name``."""
    return solids_named(name)[0]


SQUARE = ShownFigure(figures_named(FigureName.SQUARE)[0], Pose(0, False))
RECTANGLE = ShownFigure(figures_named(FigureName.RECTANGLE)[0], Pose(0, False))
RHOMBUS = ShownFigure(figures_named(FigureName.RHOMBUS)[0], Pose(0, False))
TRAPEZOID = ShownFigure(figures_named(FigureName.TRAPEZOID)[0], Pose(0, False))
TRIANGLE = ShownFigure(figures_named(FigureName.TRIANGLE)[0], Pose(0, False))
CIRCLE = ShownFigure(_curved(Curve.CIRCLE), Pose(0, False))
OVAL = ShownFigure(_curved(Curve.OVAL), Pose(0, False))
BEAN = ShownFigure(_curved(Curve.BEAN), Pose(0, False))
HALF_CIRCLE = ShownFigure(_curved(Curve.HALF_CIRCLE), Pose(0, False))
CRESCENT = ShownFigure(_curved(Curve.CRESCENT), Pose(0, False))
ARC_BAND = ShownFigure(_curved(Curve.ARC_BAND), Pose(0, False))
CUBE = ShownSolid(_solid(SolidName.CUBE), SolidPose())
CAN = ShownObject(DrawnObject.CAN, OBJECT_POSES[DrawnObject.CAN][0])
NUMBER_CUBE = ShownObject(DrawnObject.NUMBER_CUBE, OBJECT_POSES[DrawnObject.NUMBER_CUBE][0])
BALL = ShownObject(DrawnObject.BALL, OBJECT_POSES[DrawnObject.BALL][0])


@pytest.mark.parametrize(
    ("trait", "shown", "expected"),
    [
        (Trait.POLYGON, SQUARE, True),
        (Trait.POLYGON, CIRCLE, False),
        (Trait.QUADRILATERAL, SQUARE, True),
        (Trait.QUADRILATERAL, TRIANGLE, False),
        (Trait.QUADRILATERAL, CIRCLE, False),
        (Trait.PARALLELOGRAM, RHOMBUS, True),
        (Trait.PARALLELOGRAM, TRAPEZOID, False),
        (Trait.EQUAL_SIDES, SQUARE, True),
        (Trait.EQUAL_SIDES, RECTANGLE, False),
        # a curved shape has one side at most, or sides of different lengths
        (Trait.EQUAL_SIDES, CIRCLE, False),
        (Trait.EQUAL_SIDES, HALF_CIRCLE, False),
        (Trait.MORE_SIDES, TRIANGLE, False),
        (Trait.MORE_SIDES, SQUARE, True),
        (Trait.MORE_SIDES, CIRCLE, False),
        (Trait.NO_VERTICES, CIRCLE, True),
        (Trait.NO_VERTICES, OVAL, True),
        (Trait.NO_VERTICES, BEAN, True),
        (Trait.NO_VERTICES, SQUARE, False),
        # where a curve meets a straight side, or another curve, could be called a vertex
        (Trait.NO_VERTICES, HALF_CIRCLE, None),
        (Trait.NO_VERTICES, CRESCENT, None),
        # a solid's attribute, said of a flat figure
        (Trait.PRISM, SQUARE, False),
        (Trait.CURVED_SURFACE, CIRCLE, False),
        # a solid, and objects, which have their solid's attributes
        (Trait.PRISM, CUBE, True),
        (Trait.POLYGON, CUBE, False),
        (Trait.CYLINDER, CAN, True),
        (Trait.RECTANGULAR_PRISM, NUMBER_CUBE, None),
        (Trait.CURVED_SURFACE, BALL, True),
        # counts of a flat figure's sides and vertices
        (Trait.SIDES_4, SQUARE, True),
        (Trait.SIDES_3, SQUARE, False),
        (Trait.MORE_THAN_4_SIDES, SQUARE, False),
        (Trait.VERTICES_3, TRIANGLE, True),
        (Trait.VERTICES_4, TRIANGLE, False),
        # a curved shape's counts, however its curves are counted: a circle 0 or 1 sides, a half
        # circle 0 or 2 vertices, an arc band 2 or 4 sides and 0 or 4 vertices
        (Trait.VERTICES_3, CIRCLE, False),
        (Trait.SIDES_3, CIRCLE, False),
        (Trait.MORE_SIDES, CIRCLE, False),
        (Trait.VERTICES_3, HALF_CIRCLE, False),
        (Trait.SIDES_3, ARC_BAND, False),
        (Trait.MORE_THAN_4_SIDES, ARC_BAND, False),
        (Trait.SIDES_4, ARC_BAND, None),
        (Trait.MORE_SIDES, ARC_BAND, None),
        (Trait.VERTICES_4, ARC_BAND, None),
        # a flat figure has no faces, edges or polygon base
        (Trait.FACES_4, SQUARE, False),
        (Trait.EDGES_6, TRIANGLE, False),
        (Trait.POLYGON_BASE, SQUARE, False),
        # an object's counts are its solid's
        (Trait.FACES_6, NUMBER_CUBE, True),
        (Trait.VERTICES_8, NUMBER_CUBE, True),
    ],
)
def test_holds(trait: Trait, shown: Shown, expected: bool | None) -> None:
    """Whether a shown figure, solid or object has ``trait``, or ``None`` when it could be argued
    either way."""
    assert holds(trait, shown) is expected


@pytest.mark.parametrize(
    ("trait", "name", "expected"),
    [
        (Trait.PRISM, SolidName.CUBE, True),
        (Trait.PRISM, SolidName.SQUARE_PYRAMID, False),
        (Trait.PYRAMID, SolidName.SQUARE_PYRAMID, True),
        (Trait.PYRAMID, SolidName.CONE, False),
        (Trait.CYLINDER, SolidName.CYLINDER, True),
        (Trait.CONE, SolidName.CONE, True),
        (Trait.CONE, SolidName.CYLINDER, False),
        # grade 2 calls a cube a rectangular prism, later grades a special one: either way
        (Trait.RECTANGULAR_PRISM, SolidName.CUBE, None),
        (Trait.RECTANGULAR_PRISM, SolidName.RECTANGULAR_PRISM, True),
        (Trait.RECTANGULAR_PRISM, SolidName.TRIANGULAR_PRISM, False),
        (Trait.NO_VERTICES, SolidName.SPHERE, True),
        (Trait.NO_VERTICES, SolidName.CYLINDER, True),
        (Trait.NO_VERTICES, SolidName.CONE, False),
        (Trait.TRIANGULAR_FACE, SolidName.TRIANGULAR_PRISM, True),
        (Trait.TRIANGULAR_FACE, SolidName.SQUARE_PYRAMID, True),
        (Trait.TRIANGULAR_FACE, SolidName.CUBE, False),
        # a square face counts as a rectangular one
        (Trait.RECTANGULAR_FACE, SolidName.CUBE, True),
        (Trait.RECTANGULAR_FACE, SolidName.TRIANGULAR_PRISM, True),
        (Trait.RECTANGULAR_FACE, SolidName.TRIANGULAR_PYRAMID, False),
        (Trait.RECTANGULAR_FACE, SolidName.CYLINDER, False),
        (Trait.TRIANGULAR_BASE, SolidName.TRIANGULAR_PRISM, True),
        (Trait.TRIANGULAR_BASE, SolidName.SQUARE_PYRAMID, False),
        (Trait.CIRCULAR_BASE, SolidName.CONE, True),
        (Trait.CIRCULAR_BASE, SolidName.SPHERE, False),
        (Trait.TWO_BASES, SolidName.CYLINDER, True),
        (Trait.TWO_BASES, SolidName.CONE, False),
        (Trait.ONE_BASE, SolidName.CONE, True),
        (Trait.ONE_BASE, SolidName.SQUARE_PYRAMID, True),
        (Trait.ONE_BASE, SolidName.SPHERE, False),
        (Trait.MORE_FACES, SolidName.CUBE, True),
        (Trait.MORE_FACES, SolidName.SQUARE_PYRAMID, False),
        # false whichever way a curved solid's faces are counted
        (Trait.MORE_FACES, SolidName.CYLINDER, False),
        (Trait.MORE_FACES, SolidName.SPHERE, False),
        (Trait.CURVED_SURFACE, SolidName.SPHERE, True),
        (Trait.CURVED_SURFACE, SolidName.CUBE, False),
        # a flat figure's attribute, said of a solid
        (Trait.POLYGON, SolidName.CUBE, False),
        # sides belong to a solid's faces, so whether a solid has them could be argued about
        (Trait.EQUAL_SIDES, SolidName.CUBE, None),
        (Trait.SIDES_4, SolidName.CUBE, None),
        (Trait.POLYGON_BASE, SolidName.CUBE, True),
        (Trait.POLYGON_BASE, SolidName.SQUARE_PYRAMID, True),
        (Trait.POLYGON_BASE, SolidName.CONE, False),
        (Trait.POLYGON_BASE, SolidName.SPHERE, False),
        # counts of faces, edges and vertices
        (Trait.FACES_6, SolidName.CUBE, True),
        (Trait.FACES_5, SolidName.CUBE, False),
        (Trait.FACES_5, SolidName.SQUARE_PYRAMID, True),
        (Trait.FACES_4, SolidName.TRIANGULAR_PYRAMID, True),
        (Trait.EDGES_12, SolidName.CUBE, True),
        (Trait.EDGES_9, SolidName.TRIANGULAR_PRISM, True),
        (Trait.EDGES_8, SolidName.SQUARE_PYRAMID, True),
        (Trait.EDGES_6, SolidName.TRIANGULAR_PYRAMID, True),
        (Trait.MORE_EDGES, SolidName.TRIANGULAR_PRISM, True),
        (Trait.MORE_EDGES, SolidName.SQUARE_PYRAMID, False),
        (Trait.VERTICES_8, SolidName.CUBE, True),
        (Trait.VERTICES_6, SolidName.TRIANGULAR_PRISM, True),
        (Trait.VERTICES_5, SolidName.SQUARE_PYRAMID, True),
        (Trait.VERTICES_4, SolidName.TRIANGULAR_PYRAMID, True),
        (Trait.MORE_VERTICES, SolidName.TRIANGULAR_PRISM, True),
        (Trait.MORE_VERTICES, SolidName.SQUARE_PYRAMID, False),
        # a cone has 1 vertex, a sphere none
        (Trait.VERTICES_3, SolidName.CONE, False),
        (Trait.VERTICES_3, SolidName.SPHERE, False),
        # a curved solid's faces and edges, however its curved surface and edges are counted: a
        # cylinder 2 or 3 faces, a cone 0 or 1 edges
        (Trait.FACES_6, SolidName.CYLINDER, False),
        (Trait.MORE_FACES, SolidName.CYLINDER, False),
        (Trait.EDGES_8, SolidName.CONE, False),
        (Trait.FACES_4, SolidName.SPHERE, False),
    ],
)
def test_solid_holds(trait: Trait, name: SolidName, expected: bool | None) -> None:
    """Whether the first solid called ``name`` has ``trait``, or ``None`` for a cube being a
    rectangular prism, or for sides."""
    assert solid_holds(trait, solids_named(name)[0]) is expected


@pytest.mark.parametrize(
    ("name", "trait", "expected"),
    [
        (SolidName.CUBE, Trait.PRISM, Fit.ALWAYS),
        (SolidName.CONE, Trait.PRISM, Fit.NEVER),
        (SolidName.HEXAGONAL_PYRAMID, Trait.MORE_FACES, Fit.ALWAYS),
        (SolidName.PENTAGONAL_PYRAMID, Trait.MORE_FACES, Fit.ALWAYS),
        (SolidName.SQUARE_PYRAMID, Trait.MORE_FACES, Fit.NEVER),
        # one that could be argued about counts as some
        (SolidName.CUBE, Trait.RECTANGULAR_PRISM, Fit.SOMETIMES),
        # flat figures' names
        (FigureName.SQUARE, Trait.EQUAL_SIDES, Fit.ALWAYS),
        (FigureName.RECTANGLE, Trait.EQUAL_SIDES, Fit.NEVER),
        (FigureName.TRIANGLE, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        (FigureName.TRIANGLE, Trait.SIDES_3, Fit.ALWAYS),
        (FigureName.PENTAGON, Trait.MORE_THAN_4_SIDES, Fit.ALWAYS),
        (FigureName.HEXAGON, Trait.QUADRILATERAL, Fit.NEVER),
        (FigureName.CIRCLE, Trait.NO_VERTICES, Fit.ALWAYS),
        (FigureName.OVAL, Trait.VERTICES_3, Fit.NEVER),
        # a circle has 0 or 1 sides
        (FigureName.CIRCLE, Trait.SIDES_3, Fit.NEVER),
        (FigureName.CIRCLE, Trait.EQUAL_SIDES, Fit.NEVER),
    ],
)
def test_name_fit(name: SolidName | FigureName, trait: Trait, expected: Fit) -> None:
    """Whether every figure or solid called ``name`` has ``trait``, none does, or some do."""
    assert name_fit(name, trait) is expected


@pytest.mark.parametrize(
    ("name", "trait", "expected"),
    [
        # only a square and a rhombus surely have all sides congruent
        (FigureName.SQUARE, Trait.EQUAL_SIDES, Fit.ALWAYS),
        (FigureName.RHOMBUS, Trait.EQUAL_SIDES, Fit.ALWAYS),
        (FigureName.TRIANGLE, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        (FigureName.TRAPEZOID, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        # a reader may picture a rectangle that is a square
        (FigureName.RECTANGLE, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        (FigureName.CIRCLE, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        (FigureName.OVAL, Trait.EQUAL_SIDES, Fit.SOMETIMES),
        # any other trait, as name_fit says
        (FigureName.HEXAGON, Trait.SIDES_6, Fit.ALWAYS),
        (FigureName.PENTAGON, Trait.SIDES_6, Fit.NEVER),
        (FigureName.QUADRILATERAL, Trait.VERTICES_4, Fit.ALWAYS),
        (FigureName.CIRCLE, Trait.VERTICES_3, Fit.NEVER),
        (FigureName.SQUARE, Trait.MORE_THAN_4_SIDES, Fit.NEVER),
        (FigureName.PENTAGON, Trait.MORE_THAN_4_SIDES, Fit.ALWAYS),
        (FigureName.OCTAGON, Trait.MORE_SIDES, Fit.ALWAYS),
        (FigureName.CIRCLE, Trait.MORE_SIDES, Fit.NEVER),
        (FigureName.TRIANGLE, Trait.POLYGON, Fit.ALWAYS),
        (FigureName.OVAL, Trait.POLYGON, Fit.NEVER),
        (FigureName.SQUARE, Trait.QUADRILATERAL, Fit.ALWAYS),
        (FigureName.HEPTAGON, Trait.QUADRILATERAL, Fit.NEVER),
    ],
)
def test_named_fit(name: FigureName, trait: Trait, expected: Fit) -> None:
    """Whether a figure known only by its name has ``trait``: as ``name_fit`` says, but all sides
    congruent only sometimes for any name but a square's or a rhombus's."""
    assert named_fit(name, trait) is expected


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        (SQUARE, FigureName.SQUARE),
        (CIRCLE, FigureName.CIRCLE),
        # a curved shape with no name
        (BEAN, None),
        (CUBE, SolidName.CUBE),
        # an object, by its shape
        (CAN, SolidName.CYLINDER),
        (NUMBER_CUBE, SolidName.CUBE),
    ],
)
def test_shown_name(shown: Shown, expected: FigureName | SolidName | None) -> None:
    """The name of a shown figure or solid, or of an object's shape."""
    assert shown_name(shown) is expected


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        (CUBE, _solid(SolidName.CUBE)),
        # an object drawn on its solid: that solid
        (CAN, OBJECT_BODIES[DrawnObject.CAN]),
        # an object drawn by its own picture: the first solid of its shape's name
        (BALL, _solid(SolidName.SPHERE)),
    ],
)
def test_solid_of(shown: ShownSolid | ShownObject, expected: Solid) -> None:
    """The solid shown, or the solid an object is shaped like."""
    assert solid_of(shown) == expected


@pytest.mark.parametrize(
    ("shown", "expected"), [(SQUARE, False), (CIRCLE, False), (CUBE, True), (CAN, True)]
)
def test_is_solid(shown: Shown, expected: bool) -> None:
    """Whether ``shown`` is a solid or an object shaped like one."""
    assert is_solid(shown) is expected
