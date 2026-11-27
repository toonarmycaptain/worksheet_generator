"""Tests for how solids are drawn: poses, the lines that draw them, and which poses are clear."""

from collections.abc import Callable
from typing import Any

import pytest

from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.solid_views import (
    Point3,
    Projection,
    Rest,
    ShownSolid,
    SolidPose,
    ViewPath,
    is_clear_view,
    solid_faces,
    solid_placement,
    view_paths,
)
from core.figures.solids import Cone, Cylinder, Prism, Pyramid, Sphere

SQUARE = LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2)))
RECTANGLE = LatticePolygon(((0, 0), (1, 0), (1, 2), (0, 2)))
RIGHT_TRIANGLE = LatticePolygon(((0, 0), (2, 0), (0, 2)))
RIGHT_TRIANGLE_CLOCKWISE = LatticePolygon(((0, 0), (0, 2), (2, 0)))
CUBE = Prism(SQUARE, 2)
HEXAGONAL_PRISM = Prism(RegularPolygon(6, 4), 3)

type _Rounded = list[tuple[tuple[tuple[float, float], ...], bool, bool]]


def _rounded(paths: tuple[ViewPath, ...]) -> _Rounded:
    """Return each path's points to 2 decimal places, whether it's hidden and whether it's
    closed."""
    return [
        (tuple((round(x, 2), round(y, 2)) for x, y in path.points), path.hidden, path.closed)
        for path in paths
    ]


@pytest.mark.parametrize(
    ("make", "arguments", "message"),
    [
        (
            SolidPose,
            (Rest.STANDING, -1),
            "A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 either way "
            "and its elevation 1 to 89, not -1, 0, 0 and 20.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 360),
            "A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 either way "
            "and its elevation 1 to 89, not 0, 360, 0 and 20.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 0, -46),
            "A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 either way "
            "and its elevation 1 to 89, not 0, 0, -46 and 20.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 0, 0, Projection.TURNED, 0),
            "A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 either way "
            "and its elevation 1 to 89, not 0, 0, 0 and 0.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 0, 0, Projection.TURNED, 90),
            "A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 either way "
            "and its elevation 1 to 89, not 0, 0, 0 and 90.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 45, 0, Projection.FLAT_ON),
            "A solid seen flat on turns in quarter turns and doesn't lean, not 45 and 0.",
        ),
        (
            SolidPose,
            (Rest.STANDING, 0, 90, 20, Projection.FLAT_ON),
            "A solid seen flat on turns in quarter turns and doesn't lean, not 90 and 20.",
        ),
        (
            ShownSolid,
            (CUBE, SolidPose(Rest.UPSIDE_DOWN)),
            "A prism can't take the pose SolidPose(rest=<Rest.UPSIDE_DOWN: 'upside down'>, "
            "side=0, spin=0, lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
        (
            ShownSolid,
            (CUBE, SolidPose(Rest.LYING, 4)),
            "A prism can't take the pose SolidPose(rest=<Rest.LYING: 'lying'>, side=4, spin=0, "
            "lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
        (
            ShownSolid,
            (Cylinder(2, 3), SolidPose(Rest.LYING, 1)),
            "A cylinder can't take the pose SolidPose(rest=<Rest.LYING: 'lying'>, side=1, spin=0, "
            "lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
        (
            ShownSolid,
            (Cylinder(2, 3), SolidPose(projection=Projection.FLAT_ON)),
            "A cylinder can't take the pose SolidPose(rest=<Rest.STANDING: 'standing'>, side=0, "
            "spin=0, lean=0, projection=<Projection.FLAT_ON: 'flat on'>, elevation=20).",
        ),
        (
            ShownSolid,
            (Sphere(2), SolidPose(Rest.LYING)),
            "A sphere can't take the pose SolidPose(rest=<Rest.LYING: 'lying'>, side=0, spin=0, "
            "lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
    ],
)
def test_invalid_poses(make: Callable[..., Any], arguments: tuple[Any, ...], message: str) -> None:
    """A pose that can't be taken, or a solid that can't take it, is refused, saying why."""
    with pytest.raises(ValueError) as error:
        make(*arguments)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        # its front face at its true shape, the lines going back slanting up right
        (
            ShownSolid(CUBE, SolidPose(projection=Projection.FLAT_ON)),
            [
                (((-1.35, -0.35), (0.65, -0.35), (1.35, 0.35)), False, False),
                (((1.35, 0.35), (-0.65, 0.35), (-1.35, -0.35)), True, False),
                (((-1.35, 1.65), (0.65, 1.65), (1.35, 2.35), (-0.65, 2.35)), False, True),
                (((-1.35, -0.35), (-1.35, 1.65)), False, False),
                (((0.65, -0.35), (0.65, 1.65)), False, False),
                (((1.35, 0.35), (1.35, 2.35)), False, False),
                (((-0.65, 0.35), (-0.65, 2.35)), True, False),
            ],
        ),
        (
            ShownSolid(Pyramid(RIGHT_TRIANGLE, 3), SolidPose(spin=30)),
            [
                (((-0.91, 0.08), (0.09, -0.51), (0.82, 0.43)), False, False),
                (((0.82, 0.43), (-0.91, 0.08)), True, False),
                (((0.09, -0.51), (0.0, 2.82)), False, False),
                (((0.82, 0.43), (0.0, 2.82)), False, False),
                (((-0.91, 0.08), (0.0, 2.82)), False, False),
            ],
        ),
        # the same lines, from corners listed the other way round
        (
            ShownSolid(Pyramid(RIGHT_TRIANGLE_CLOCKWISE, 3), SolidPose(spin=30)),
            [
                (((-0.91, 0.08), (0.09, -0.51), (0.82, 0.43)), False, False),
                (((0.82, 0.43), (-0.91, 0.08)), True, False),
                (((-0.91, 0.08), (0.0, 2.82)), False, False),
                (((0.09, -0.51), (0.0, 2.82)), False, False),
                (((0.82, 0.43), (0.0, 2.82)), False, False),
            ],
        ),
        (
            ShownSolid(Pyramid(SQUARE, 3), SolidPose(Rest.UPSIDE_DOWN, spin=30)),
            [
                (
                    (
                        (-1.37, 0.13),
                        (0.37, 0.47),
                        (1.37, -0.13),
                        (-0.37, -0.47),
                        (-1.37, 0.13),
                        (0.0, -2.82),
                    ),
                    False,
                    False,
                ),
                (((0.37, 0.47), (0.0, -2.82)), True, False),
                (((1.37, -0.13), (0.0, -2.82)), False, False),
                (((-0.37, -0.47), (0.0, -2.82)), False, False),
            ],
        ),
        # lying on its second side face, a 2 by 3 rectangle, seen from 30 degrees up
        (
            ShownSolid(Prism(RECTANGLE, 3), SolidPose(Rest.LYING, 1, 30, elevation=30)),
            [
                (((0.87, 0.68), (-0.87, 0.18), (-0.87, -0.68)), False, False),
                (((-0.87, -0.68), (0.87, -0.18), (0.87, 0.68)), True, False),
                (((0.63, -1.12), (0.63, -1.98), (2.37, -1.48), (2.37, -0.62)), False, True),
                (((-0.87, 0.18), (0.63, -1.12)), False, False),
                (((-0.87, -0.68), (0.63, -1.98)), False, False),
                (((0.87, -0.18), (2.37, -1.48)), True, False),
                (((0.87, 0.68), (2.37, -0.62)), False, False),
            ],
        ),
        (
            ShownSolid(CUBE, SolidPose(spin=30, lean=20)),
            [
                (((-1.28, 0.56), (-0.34, -0.35), (1.28, -0.56)), False, False),
                (((1.28, -0.56), (0.34, 0.35), (-1.28, 0.56)), True, False),
                (((0.34, 1.42), (1.97, 1.2), (1.03, 2.12), (-0.6, 2.33)), False, True),
                (((-0.34, -0.35), (0.34, 1.42)), False, False),
                (((1.28, -0.56), (1.97, 1.2)), False, False),
                (((0.34, 0.35), (1.03, 2.12)), True, False),
                (((-1.28, 0.56), (-0.6, 2.33)), False, False),
            ],
        ),
    ],
)
def test_view_paths(shown: ShownSolid, expected: _Rounded) -> None:
    """A prism's or pyramid's edges, joined where they meet, dashed where every face along one
    faces away."""
    assert _rounded(view_paths(shown)) == expected


@pytest.mark.parametrize(
    ("shown", "paths"),
    [
        # the bottom circle in front and behind, the top circle, the two sides of the outline
        (
            ShownSolid(Cylinder(2, 3)),
            [(48, False, False), (50, True, False), (96, False, True)] + [(2, False, False)] * 2,
        ),
        (
            ShownSolid(Cylinder(2, 3), SolidPose(Rest.LYING, 0, 60)),
            [(49, True, False), (49, False, False), (96, False, True)] + [(2, False, False)] * 2,
        ),
        (
            ShownSolid(Cone(2, 3)),
            [(52, False, False), (46, True, False)] + [(2, False, False)] * 2,
        ),
        # its base faces the viewer, all of it seen
        (
            ShownSolid(Cone(2, 3), SolidPose(Rest.UPSIDE_DOWN)),
            [(96, False, True)] + [(2, False, False)] * 2,
        ),
        (
            ShownSolid(Cone(2, 3), SolidPose(Rest.LYING, 0, 60)),
            [(46, True, False), (52, False, False)] + [(2, False, False)] * 2,
        ),
        # its outline, then its equator in front and behind
        (ShownSolid(Sphere(2)), [(96, False, True), (49, False, False), (49, True, False)]),
    ],
)
def test_curved_view_paths(shown: ShownSolid, paths: list[tuple[int, bool, bool]]) -> None:
    """A curved solid's circles, as many points, and its curved surface's outline only, not
    the folds between its strips."""
    assert [(len(path.points), path.hidden, path.closed) for path in view_paths(shown)] == paths


@pytest.mark.parametrize(
    ("shown", "clear"),
    [
        (ShownSolid(Sphere(2)), True),
        (ShownSolid(Cone(2, 3)), True),
        (ShownSolid(CUBE, SolidPose(spin=30)), True),
        (ShownSolid(CUBE), False),  # its side faces edge-on
        (ShownSolid(CUBE, SolidPose(spin=5, elevation=30)), False),  # 5 degrees from edge-on
        # a side face 5 degrees from edge-on, but an octagon has many sides
        (ShownSolid(Prism(RegularPolygon(8, 4), 3), SolidPose(spin=5, elevation=30)), True),
        (ShownSolid(Prism(RegularPolygon(8, 4), 3), SolidPose(elevation=30)), False),
        (ShownSolid(CUBE, SolidPose(spin=45)), False),  # back vertices on the front edge
        (ShownSolid(Prism(RECTANGLE, 3), SolidPose(Rest.LYING, 1, 30)), True),
        # pointing at the viewer, its upright drawn short
        (ShownSolid(Prism(RECTANGLE, 3), SolidPose(Rest.LYING, 1, 0)), False),
        (ShownSolid(Cylinder(2, 3), SolidPose(Rest.LYING, 0, 30)), True),
        (ShownSolid(Cylinder(2, 3), SolidPose(Rest.LYING, 0, 15)), False),
        (ShownSolid(CUBE, SolidPose(projection=Projection.FLAT_ON)), True),
        # seen flat on, a hexagonal prism shows a hexagon at its true shape, or isn't clear
        (
            ShownSolid(HEXAGONAL_PRISM, SolidPose(Rest.LYING, 0, projection=Projection.FLAT_ON)),
            True,
        ),
        (
            ShownSolid(
                HEXAGONAL_PRISM, SolidPose(Rest.LYING, 0, 90, projection=Projection.FLAT_ON)
            ),
            False,
        ),
        (ShownSolid(HEXAGONAL_PRISM, SolidPose(projection=Projection.FLAT_ON)), False),
    ],
)
def test_is_clear_view(shown: ShownSolid, clear: bool) -> None:
    """A solid is drawn clearly when no face is nearly edge-on, no vertex nearly on an edge,
    and it doesn't point nearly at the viewer."""
    assert is_clear_view(shown) is clear


@pytest.mark.parametrize(
    ("shown", "point", "normal", "drawn", "facing"),
    [
        # a sphere isn't turned: its top drawn up, seen from 20 degrees above
        (ShownSolid(Sphere(2)), (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), (0.0, 0.94), 0.34),
        # the front top right corner, and the front face
        (
            ShownSolid(CUBE, SolidPose(projection=Projection.FLAT_ON)),
            (1.0, -1.0, 2.0),
            (0.0, -1.0, 0.0),
            (0.65, 1.65),
            0.89,
        ),
        # lying on its front, its top turned towards the viewer, then turned 30 degrees
        (
            ShownSolid(CUBE, SolidPose(Rest.LYING, 0, 30)),
            (1.0, -1.0, 2.0),
            (0.0, 0.0, 1.0),
            (1.87, -1.36),
            0.81,
        ),
    ],
)
def test_solid_placement(
    shown: ShownSolid,
    point: Point3,
    normal: Point3,
    drawn: tuple[float, float],
    facing: float,
) -> None:
    """A point measured with the solid standing is drawn where its pose puts it, and a surface
    faces the viewer as much as its pose turns it to."""
    place = solid_placement(shown)
    x, y = place.drawn(point)
    assert ((round(x, 2), round(y, 2)), round(place.facing(normal), 2)) == (drawn, facing)


@pytest.mark.parametrize(
    ("solid", "faces"),
    [
        # its base round its middle: the bottom, then each side up to its tip
        (
            Pyramid(RIGHT_TRIANGLE, 3),
            [
                (
                    ((-0.67, 0.67, 0.0), (1.33, 0.67, 0.0), (-0.67, -1.33, 0.0)),
                    (0.0, 0.0, -1.0),
                ),
                (((-0.67, -1.33, 0.0), (1.33, 0.67, 0.0), (0.0, 0.0, 3.0)), (0.7, -0.7, 0.16)),
                (((1.33, 0.67, 0.0), (-0.67, 0.67, 0.0), (0.0, 0.0, 3.0)), (0.0, 0.98, 0.22)),
                (((-0.67, 0.67, 0.0), (-0.67, -1.33, 0.0), (0.0, 0.0, 3.0)), (-0.98, 0.0, 0.22)),
            ],
        ),
        (
            CUBE,
            [
                (
                    ((-1.0, 1.0, 0.0), (1.0, 1.0, 0.0), (1.0, -1.0, 0.0), (-1.0, -1.0, 0.0)),
                    (0.0, 0.0, -1.0),
                ),
                (
                    ((-1.0, -1.0, 2.0), (1.0, -1.0, 2.0), (1.0, 1.0, 2.0), (-1.0, 1.0, 2.0)),
                    (0.0, 0.0, 1.0),
                ),
                (
                    ((-1.0, -1.0, 0.0), (1.0, -1.0, 0.0), (1.0, -1.0, 2.0), (-1.0, -1.0, 2.0)),
                    (0.0, -1.0, 0.0),
                ),
                (
                    ((1.0, -1.0, 0.0), (1.0, 1.0, 0.0), (1.0, 1.0, 2.0), (1.0, -1.0, 2.0)),
                    (1.0, 0.0, 0.0),
                ),
                (
                    ((1.0, 1.0, 0.0), (-1.0, 1.0, 0.0), (-1.0, 1.0, 2.0), (1.0, 1.0, 2.0)),
                    (0.0, 1.0, 0.0),
                ),
                (
                    ((-1.0, 1.0, 0.0), (-1.0, -1.0, 0.0), (-1.0, -1.0, 2.0), (-1.0, 1.0, 2.0)),
                    (-1.0, 0.0, 0.0),
                ),
            ],
        ),
    ],
)
def test_solid_faces(
    solid: Prism | Pyramid, faces: list[tuple[tuple[Point3, ...], Point3]]
) -> None:
    """A solid's faces, each with its corners anticlockwise seen from outside and the direction
    it points out."""
    assert [
        (
            tuple((round(x, 2), round(y, 2), round(z, 2)) for x, y, z in face.corners),
            tuple(round(value, 2) for value in face.normal),
        )
        for face in solid_faces(solid)
    ] == faces


@pytest.mark.parametrize(
    ("solid", "count"),
    [
        # the bottom, the top, and the strips of its curved surface
        (Cylinder(2, 3), 98),
        (Cone(2, 3), 97),
    ],
)
def test_curved_solid_faces(solid: Cylinder | Cone, count: int) -> None:
    """A curved surface is worked out as many narrow flat strips."""
    assert len(solid_faces(solid)) == count
