"""
Tests for the real objects shaped like solids: their solids and positions, the paths that draw
them, and the line-drawing helpers behind those paths.
"""

from itertools import groupby

import pytest

from core.drawn_objects import DrawnObject
from core.figures.flat import LatticePolygon
from core.figures.real_objects import (
    OBJECT_BODIES,
    OBJECT_POSES,
    OBJECT_SOLIDS,
    ObjectPath,
    PathStyle,
    ShownObject,
    _band,
    _hull,
    _section,
    _seen,
    object_paths,
)
from core.figures.solid_views import (
    Point3,
    Projection,
    Rest,
    ShownSolid,
    SolidFace,
    SolidPose,
    is_clear_view,
    solid_faces,
    solid_placement,
)
from core.figures.solids import Prism, Pyramid, SolidName, Sphere, solid_name

SQUARE = LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2)))
CUBE = Prism(SQUARE, 2)

type _Runs = list[tuple[PathStyle, int]]


def _runs(paths: tuple[ObjectPath, ...]) -> _Runs:
    """Return the styles of ``paths`` in order, each with how many paths in a row have it."""
    return [(style, len(list(run))) for style, run in groupby(path.style for path in paths)]


def _rounded(points: list[Point3]) -> list[Point3]:
    """Return ``points`` to 2 decimal places."""
    return [(round(x, 2), round(y, 2), round(z, 2)) for x, y, z in points]


def test_every_object_shaped_like_a_solid_has_its_positions() -> None:
    """Each object shaped like a solid has the positions it's found in, and each with a body is
    one of them."""
    assert list(OBJECT_POSES) == list(OBJECT_SOLIDS)
    assert set(OBJECT_BODIES) <= set(OBJECT_SOLIDS)


@pytest.mark.parametrize(
    ("kind", "name"),
    [
        (DrawnObject.BRICK, SolidName.RECTANGULAR_PRISM),
        (DrawnObject.CAN, SolidName.CYLINDER),
        (DrawnObject.CANDLE, SolidName.CYLINDER),
        (DrawnObject.CEREAL_BOX, SolidName.RECTANGULAR_PRISM),
        (DrawnObject.CHOCOLATE_BOX, SolidName.TRIANGULAR_PRISM),
        (DrawnObject.ERASER, SolidName.RECTANGULAR_PRISM),
        (DrawnObject.GLOBE, SolidName.SPHERE),
        (DrawnObject.ICE_CREAM_CONE, SolidName.CONE),
        (DrawnObject.JUICE_BOX, SolidName.RECTANGULAR_PRISM),
        (DrawnObject.MARBLE, SolidName.SPHERE),
        (DrawnObject.NUMBER_CUBE, SolidName.CUBE),
        (DrawnObject.ORANGE, SolidName.SPHERE),
        (DrawnObject.PAPER_TOWEL_ROLL, SolidName.CYLINDER),
        (DrawnObject.PARTY_HAT, SolidName.CONE),
        (DrawnObject.RIDGE_TENT, SolidName.TRIANGULAR_PRISM),
        (DrawnObject.STONE_PYRAMID, SolidName.SQUARE_PYRAMID),
        (DrawnObject.TOOLBOX, SolidName.RECTANGULAR_PRISM),
    ],
)
def test_bodies_are_the_solids_named(kind: DrawnObject, name: SolidName) -> None:
    """An object's body is the solid it's said to be shaped like, and every position it's found
    in draws that body clearly."""
    body = OBJECT_BODIES[kind]
    assert (solid_name(body), OBJECT_SOLIDS[kind]) == (name, name)
    assert [pose for pose in OBJECT_POSES[kind] if not is_clear_view(ShownSolid(body, pose))] == []


@pytest.mark.parametrize(
    ("kind", "pose", "message"),
    [
        (DrawnObject.APPLE, SolidPose(), "The apple isn't shaped like a solid."),
        (
            DrawnObject.ERASER,
            SolidPose(spin=45),
            "The eraser isn't found in the pose SolidPose(rest=<Rest.STANDING: 'standing'>, "
            "side=0, spin=45, lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
        (
            DrawnObject.DRUM,
            SolidPose(Rest.LYING),
            "The drum isn't found in the pose SolidPose(rest=<Rest.LYING: 'lying'>, side=0, "
            "spin=0, lean=0, projection=<Projection.TURNED: 'turned'>, elevation=20).",
        ),
    ],
)
def test_shown_object_errors(kind: DrawnObject, pose: SolidPose, message: str) -> None:
    """An object not shaped like a solid, or in a position it isn't found in, is refused."""
    with pytest.raises(ValueError) as error:
        ShownObject(kind, pose)
    assert str(error.value) == message


def test_object_paths_errors() -> None:
    """An object drawn by its own picture has no body to draw paths from."""
    with pytest.raises(ValueError) as error:
        object_paths(ShownObject(DrawnObject.DRUM))
    assert str(error.value) == "The drum is drawn by its own picture."


@pytest.mark.parametrize(
    ("shown", "runs"),
    [
        # standing, the holes in its top seen
        (
            ShownObject(DrawnObject.BRICK, SolidPose(spin=15)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 3)],
        ),
        # lying on a long narrow face, its top turned towards the viewer: the holes still seen
        (
            ShownObject(DrawnObject.BRICK, SolidPose(Rest.LYING, 0, 30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 3)],
        ),
        (
            ShownObject(DrawnObject.CAN),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 4), (PathStyle.DETAIL, 5)],
        ),
        # lying, its top's rim and tab seen, its bottom hidden
        (
            ShownObject(DrawnObject.CAN, SolidPose(Rest.LYING, 0, 40)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 4), (PathStyle.DETAIL, 5)],
        ),
        # the wick is an edge, drawn after the drips, the flame a part in front
        (
            ShownObject(DrawnObject.CANDLE),
            [
                (PathStyle.BODY, 1),
                (PathStyle.EDGE, 4),
                (PathStyle.DETAIL, 1),
                (PathStyle.EDGE, 1),
                (PathStyle.PART, 1),
            ],
        ),
        (
            ShownObject(DrawnObject.CEREAL_BOX, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 6)],
        ),
        (
            ShownObject(DrawnObject.CEREAL_BOX, SolidPose(projection=Projection.FLAT_ON)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 6)],
        ),
        (
            ShownObject(DrawnObject.CHOCOLATE_BOX, SolidPose(Rest.LYING, 0, 30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 4), (PathStyle.DETAIL, 2)],
        ),
        (
            ShownObject(DrawnObject.ERASER, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 3)],
        ),
        # its foot, stem and arm behind it
        (
            ShownObject(DrawnObject.GLOBE),
            [
                (PathStyle.PART, 2),
                (PathStyle.DARK, 1),
                (PathStyle.BODY, 1),
                (PathStyle.EDGE, 1),
                (PathStyle.DETAIL, 6),
            ],
        ),
        (
            ShownObject(DrawnObject.ICE_CREAM_CONE, SolidPose(Rest.UPSIDE_DOWN)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 3), (PathStyle.DETAIL, 14)],
        ),
        (
            ShownObject(DrawnObject.JUICE_BOX, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 2), (PathStyle.PART, 1)],
        ),
        (
            ShownObject(DrawnObject.MARBLE),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 1), (PathStyle.DARK, 1), (PathStyle.DETAIL, 1)],
        ),
        # standing turned: 1, 2 and 3 seen, six dots in all
        (
            ShownObject(DrawnObject.NUMBER_CUBE, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DARK, 7)],
        ),
        # flat on: its front, 2, its top, 1, and its right, 3
        (
            ShownObject(DrawnObject.NUMBER_CUBE, SolidPose(projection=Projection.FLAT_ON)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DARK, 6)],
        ),
        (
            ShownObject(DrawnObject.ORANGE),
            [
                (PathStyle.BODY, 1),
                (PathStyle.EDGE, 1),
                (PathStyle.DARK, 10),
                (PathStyle.EDGE, 1),
                (PathStyle.PART, 1),
                (PathStyle.DETAIL, 1),
            ],
        ),
        (
            ShownObject(DrawnObject.PAPER_TOWEL_ROLL),
            [
                (PathStyle.BODY, 1),
                (PathStyle.EDGE, 4),
                (PathStyle.DETAIL, 1),
                (PathStyle.DARK, 1),
                (PathStyle.DETAIL, 1),
            ],
        ),
        (
            ShownObject(DrawnObject.PARTY_HAT),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 3), (PathStyle.DETAIL, 10), (PathStyle.PART, 1)],
        ),
        (
            ShownObject(DrawnObject.RIDGE_TENT, SolidPose(Rest.LYING, 2, 45)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 4), (PathStyle.DARK, 1), (PathStyle.DETAIL, 1)],
        ),
        (
            ShownObject(DrawnObject.STONE_PYRAMID, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 4), (PathStyle.DETAIL, 24)],
        ),
        (
            ShownObject(DrawnObject.TOOLBOX, SolidPose(spin=30)),
            [(PathStyle.BODY, 1), (PathStyle.EDGE, 5), (PathStyle.DETAIL, 2), (PathStyle.PART, 1)],
        ),
    ],
)
def test_object_paths(shown: ShownObject, runs: _Runs) -> None:
    """An object is drawn in order: parts behind it, its body filled, its seen edges, then the
    details on its seen faces and the parts in front."""
    assert _runs(object_paths(shown)) == runs


@pytest.mark.parametrize(
    ("normals", "closed", "expected"),
    [
        # every stretch seen: the whole loop
        (
            [(0.0, -1.0, 0.0)] * 4,
            True,
            [(((1.0, 0.0), (0.0, 0.34), (-1.0, 0.0), (0.0, -0.34)), True)],
        ),
        # the hidden stretch is the second: the loop's last stretches join its first
        (
            [(0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, -1.0, 0.0)],
            True,
            [(((-1.0, 0.0), (0.0, -0.34), (1.0, 0.0), (0.0, 0.34)), False)],
        ),
        # seen stretches apart: each on its own, open
        (
            [(0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)],
            True,
            [(((0.0, 0.34), (-1.0, 0.0)), False), (((0.0, -0.34), (1.0, 0.0)), False)],
        ),
        # an open line doesn't go back to its first point
        (
            [(0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)],
            False,
            [(((1.0, 0.0), (0.0, 0.34)), False), (((-1.0, 0.0), (0.0, -0.34)), False)],
        ),
    ],
)
def test_seen(
    normals: list[Point3],
    closed: bool,
    expected: list[tuple[tuple[tuple[float, float], ...], bool]],
) -> None:
    """A line on a surface is drawn where the surface faces the viewer, from 20 degrees up."""
    place = solid_placement(ShownSolid(Sphere(2)))
    points = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0)]
    paths = _seen(place, points, normals, PathStyle.DETAIL, closed)
    assert [
        (tuple((round(x, 2), round(y, 2)) for x, y in path.points), path.closed) for path in paths
    ] == expected
    assert {path.style for path in paths} == {PathStyle.DETAIL}


@pytest.mark.parametrize(
    ("faces", "across", "offset", "points", "normals"),
    [
        # across a cube halfway up: a square, round its sides
        (
            solid_faces(CUBE),
            (0.0, 0.0, 1.0),
            1.0,
            [(1.0, -1.0, 1.0), (-1.0, -1.0, 1.0), (-1.0, 1.0, 1.0), (1.0, 1.0, 1.0)],
            [(0.0, -1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)],
        ),
        # up through a square pyramid: across its base, up its front, along its right side
        # where the plane meets it, and down its back
        (
            solid_faces(Pyramid(SQUARE, 2)),
            (1.0, 0.0, 0.0),
            0.5,
            [(0.5, 1.0, 0.0), (0.5, -1.0, 0.0), (0.5, -0.5, 1.0), (0.5, 0.5, 1.0)],
            [(0.0, 0.0, -1.0), (0.0, -0.89, 0.45), (0.89, 0.0, 0.45), (0.0, 0.89, 0.45)],
        ),
    ],
)
def test_section(
    faces: tuple[SolidFace, ...],
    across: Point3,
    offset: float,
    points: list[Point3],
    normals: list[Point3],
) -> None:
    """A plane cuts a solid in a loop of points, each stretch on the face it crosses."""
    loop, crossed = _section(faces, across, offset)
    assert (_rounded(loop), _rounded(crossed)) == (points, normals)


@pytest.mark.parametrize(
    ("line", "width", "outline"),
    [
        # a corner mitred: its outside corner as far out as the band's straight sides
        (
            [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0)],
            1.0,
            ((0.0, 0.5), (1.5, 0.5), (1.5, 2.0), (2.5, 2.0), (2.5, -0.5), (0.0, -0.5)),
        ),
        ([(0.0, 0.0), (0.0, 3.0)], 0.4, ((-0.2, 0.0), (-0.2, 3.0), (0.2, 3.0), (0.2, 0.0))),
    ],
)
def test_band(
    line: list[tuple[float, float]], width: float, outline: tuple[tuple[float, float], ...]
) -> None:
    """A band round a line is its left side along the line, then its right side back."""
    assert tuple((round(x, 2), round(y, 2)) for x, y in _band(line, width)) == outline


@pytest.mark.parametrize(
    ("points", "corners"),
    [
        # a point inside, one along a side and one twice are left out
        (
            [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (1.0, 1.0), (2.0, 2.0), (0.0, 2.0), (2.0, 2.0)],
            ((0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)),
        ),
        ([(3.0, 1.0), (0.0, 0.0), (1.0, 2.0)], ((0.0, 0.0), (3.0, 1.0), (1.0, 2.0))),
    ],
)
def test_hull(points: list[tuple[float, float]], corners: tuple[tuple[float, float], ...]) -> None:
    """A convex outline round points is its corners, anticlockwise from the lowest leftmost."""
    assert _hull(points) == corners
