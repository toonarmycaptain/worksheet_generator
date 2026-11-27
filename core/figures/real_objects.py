"""
Real objects shaped like solids, for questions about the solid each is shaped like: a can is a
cylinder, a cereal box a rectangular prism. An object is its solid, its body, in one of the
positions it's found in, drawn opaque: no hidden lines, details marked on its faces only where
they're seen, and parts that stand out from it, such as a straw or a handle, drawn in front of
it or behind it.

The drum, the toy block and the balls are shaped like solids too. They keep the pictures other
sheets draw, each in one position, so they have no body here.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import pairwise
from math import cos, dist, hypot, pi, radians, sin, sqrt

from core.drawn_objects import OBJECT_NAMES, DrawnObject
from core.figures.flat import LatticePolygon
from core.figures.lattice import Lattice
from core.figures.solid_views import (
    CURVE_STRIPS,
    Point,
    Point3,
    Projection,
    Rest,
    ShownSolid,
    SolidFace,
    SolidPlacement,
    SolidPose,
    solid_faces,
    solid_placement,
    view_paths,
)
from core.figures.solids import Cone, Cylinder, Prism, Pyramid, Solid, SolidName, Sphere

_SAME = 1e-9  # how near two points are to count as one


class PathStyle(StrEnum):
    """How a path drawing part of an object is drawn. Values are stable identifiers for the API
    and storage."""

    BODY = "body"  # the body's outline, filled and not outlined, to hide what's behind it
    EDGE = "edge"  # a seen edge of the body, a curved surface's outline, or a wick
    DETAIL = "detail"  # a thinner line marked on a face
    PART = "part"  # a part standing out from the body, filled and outlined
    DARK = "dark"  # a small mark filled dark, such as a number cube's dot


@dataclass(frozen=True)
class ObjectPath:
    """A path drawing part of an object: through ``points``, across and up in lattice steps,
    back to the first if ``closed``, drawn as ``style`` says."""

    points: tuple[Point, ...]
    style: PathStyle
    closed: bool = False


def _box(across: int, deep: int, high: int) -> Prism:
    """Return a box ``across`` by ``deep`` standing ``high``."""
    return Prism(LatticePolygon(((0, 0), (across, 0), (across, deep), (0, deep))), high)


_BRICK = _box(6, 3, 2)
_CAN = Cylinder(4, 5)
_CANDLE = Cylinder(2, 6)
_CEREAL_BOX = _box(4, 2, 6)
_CHOCOLATE_BOX = Prism(LatticePolygon(((3, 0), (3, 3), (0, 3)), Lattice.TRIANGLE), 6)
_ERASER = _box(4, 2, 1)
_GLOBE = Sphere(4)
_ICE_CREAM_CONE = Cone(3, 5)
_JUICE_BOX = _box(3, 2, 4)
_MARBLE = Sphere(2)
_NUMBER_CUBE = _box(3, 3, 3)
_ORANGE = Sphere(3)
_PAPER_TOWEL_ROLL = Cylinder(4, 7)
_PARTY_HAT = Cone(3, 5)
_RIDGE_TENT = Prism(LatticePolygon(((0, 3), (2, 0), (4, 3))), 5)
_STONE_PYRAMID = Pyramid(LatticePolygon(((0, 0), (4, 0), (4, 4), (0, 4))), 3)
_TOOLBOX = _box(6, 3, 3)

# Each object's solid, measured in lattice steps, standing on its base round its middle
OBJECT_BODIES: dict[DrawnObject, Solid] = {
    DrawnObject.BRICK: _BRICK,
    DrawnObject.CAN: _CAN,
    DrawnObject.CANDLE: _CANDLE,
    DrawnObject.CEREAL_BOX: _CEREAL_BOX,
    DrawnObject.CHOCOLATE_BOX: _CHOCOLATE_BOX,
    DrawnObject.ERASER: _ERASER,
    DrawnObject.GLOBE: _GLOBE,
    DrawnObject.ICE_CREAM_CONE: _ICE_CREAM_CONE,
    DrawnObject.JUICE_BOX: _JUICE_BOX,
    DrawnObject.MARBLE: _MARBLE,
    DrawnObject.NUMBER_CUBE: _NUMBER_CUBE,
    DrawnObject.ORANGE: _ORANGE,
    DrawnObject.PAPER_TOWEL_ROLL: _PAPER_TOWEL_ROLL,
    DrawnObject.PARTY_HAT: _PARTY_HAT,
    DrawnObject.RIDGE_TENT: _RIDGE_TENT,
    DrawnObject.STONE_PYRAMID: _STONE_PYRAMID,
    DrawnObject.TOOLBOX: _TOOLBOX,
}

# The solid each object is shaped like, those drawn by their own pictures too
OBJECT_SOLIDS: dict[DrawnObject, SolidName] = {
    DrawnObject.BALL: SolidName.SPHERE,
    DrawnObject.BASEBALL: SolidName.SPHERE,
    DrawnObject.BASKETBALL: SolidName.SPHERE,
    DrawnObject.BLOCK: SolidName.CUBE,
    DrawnObject.BRICK: SolidName.RECTANGULAR_PRISM,
    DrawnObject.CAN: SolidName.CYLINDER,
    DrawnObject.CANDLE: SolidName.CYLINDER,
    DrawnObject.CEREAL_BOX: SolidName.RECTANGULAR_PRISM,
    DrawnObject.CHOCOLATE_BOX: SolidName.TRIANGULAR_PRISM,
    DrawnObject.DRUM: SolidName.CYLINDER,
    DrawnObject.ERASER: SolidName.RECTANGULAR_PRISM,
    DrawnObject.FOOTBALL: SolidName.SPHERE,
    DrawnObject.GLOBE: SolidName.SPHERE,
    DrawnObject.ICE_CREAM_CONE: SolidName.CONE,
    DrawnObject.JUICE_BOX: SolidName.RECTANGULAR_PRISM,
    DrawnObject.MARBLE: SolidName.SPHERE,
    DrawnObject.NUMBER_CUBE: SolidName.CUBE,
    DrawnObject.ORANGE: SolidName.SPHERE,
    DrawnObject.PAPER_TOWEL_ROLL: SolidName.CYLINDER,
    DrawnObject.PARTY_HAT: SolidName.CONE,
    DrawnObject.RIDGE_TENT: SolidName.TRIANGULAR_PRISM,
    DrawnObject.STONE_PYRAMID: SolidName.SQUARE_PYRAMID,
    DrawnObject.TOOLBOX: SolidName.RECTANGULAR_PRISM,
}


def _side_facing(body: Prism, normal: Point3) -> int:
    """Return the place, counting round ``body``'s base from 0, of its side face pointing
    ``normal`` out."""
    return next(
        place
        for place, face in enumerate(solid_faces(body)[2:])
        if dist(face.normal, normal) < _SAME
    )


# Degrees an object is turned, standing or lying, each drawn clearly: no face edge-on, no
# corner by an edge it isn't on
SPINS = (30, 60, 120, 150)
BRICK_SPINS = (15, 30, 150, 165)
TENT_SPINS = (45, 60, 120, 135)
PYRAMID_SPINS = (30, 60)
LYING_SPINS = (40, 140)  # degrees a lying cylinder is turned: neither end edge-on
_FRONT = (0.0, -1.0, 0.0)  # the direction a box's front points, standing, towards the viewer
_FLAT_ON = SolidPose(projection=Projection.FLAT_ON)
_TENT_FLOOR = _side_facing(_RIDGE_TENT, _FRONT)  # the side face the tent stands on
_BRICK_EDGE = _side_facing(_BRICK, _FRONT)  # a long narrow face, as a brick lies in a wall
_CEREAL_BOX_FRONT = _side_facing(_CEREAL_BOX, _FRONT)  # a large face


def _turned(
    rest: Rest = Rest.STANDING, side: int = 0, spins: tuple[int, ...] = SPINS
) -> tuple[SolidPose, ...]:
    """Return the poses resting on ``rest``, on side face ``side`` if lying, turned each of
    ``spins``."""
    return tuple(SolidPose(rest, side, spin) for spin in spins)


def _lying_cylinder() -> tuple[SolidPose, ...]:
    """Return a cylinder's poses standing and lying."""
    return SolidPose(), *(SolidPose(Rest.LYING, 0, spin) for spin in LYING_SPINS)


# The positions each object is found in, the first the one other sheets draw it in
OBJECT_POSES: dict[DrawnObject, tuple[SolidPose, ...]] = {
    DrawnObject.BALL: (SolidPose(),),
    DrawnObject.BASEBALL: (SolidPose(),),
    DrawnObject.BASKETBALL: (SolidPose(),),
    DrawnObject.BLOCK: (SolidPose(),),
    DrawnObject.BRICK: (
        *_turned(spins=BRICK_SPINS),
        _FLAT_ON,
        *_turned(Rest.LYING, _BRICK_EDGE),
    ),
    DrawnObject.CAN: _lying_cylinder(),
    DrawnObject.CANDLE: (SolidPose(),),
    DrawnObject.CEREAL_BOX: (*_turned(), _FLAT_ON, *_turned(Rest.LYING, _CEREAL_BOX_FRONT)),
    DrawnObject.CHOCOLATE_BOX: _turned(Rest.LYING),
    DrawnObject.DRUM: (SolidPose(),),
    DrawnObject.ERASER: (*_turned(), _FLAT_ON),
    DrawnObject.FOOTBALL: (SolidPose(),),
    DrawnObject.GLOBE: (SolidPose(),),
    DrawnObject.ICE_CREAM_CONE: tuple(
        SolidPose(Rest.UPSIDE_DOWN, lean=lean) for lean in (0, -20, 20)
    ),
    DrawnObject.JUICE_BOX: (*_turned(), _FLAT_ON),
    DrawnObject.MARBLE: (SolidPose(),),
    DrawnObject.NUMBER_CUBE: (
        *_turned(),
        *(SolidPose(spin=spin, projection=Projection.FLAT_ON) for spin in (0, 90, 180, 270)),
    ),
    DrawnObject.ORANGE: (SolidPose(),),
    DrawnObject.PAPER_TOWEL_ROLL: _lying_cylinder(),
    DrawnObject.PARTY_HAT: (SolidPose(),),
    DrawnObject.RIDGE_TENT: _turned(Rest.LYING, _TENT_FLOOR, TENT_SPINS),
    DrawnObject.STONE_PYRAMID: _turned(spins=PYRAMID_SPINS),
    DrawnObject.TOOLBOX: (*_turned(), _FLAT_ON),
}


@dataclass(frozen=True)
class ShownObject:
    """
    A real object, ``kind``, shaped like a solid, in ``pose``, one of the positions
    ``OBJECT_POSES`` lists for it.

    Raises ``ValueError`` for an object not shaped like a solid, or a position it isn't found in.
    """

    kind: DrawnObject
    pose: SolidPose = field(default_factory=SolidPose)

    def __post_init__(self) -> None:
        if self.kind not in OBJECT_POSES:
            raise ValueError(f"The {OBJECT_NAMES[self.kind][0]} isn't shaped like a solid.")
        if self.pose not in OBJECT_POSES[self.kind]:
            raise ValueError(
                f"The {OBJECT_NAMES[self.kind][0]} isn't found in the pose {self.pose}."
            )


def object_paths(shown: ShownObject) -> tuple[ObjectPath, ...]:
    """
    Return the paths that draw ``shown``, in the order they're drawn: parts behind its body, its
    body's outline and seen edges, then the details on its faces and the parts in front.

    Raises ``ValueError`` for an object drawn by its own picture, which has no body.
    """
    body = OBJECT_BODIES.get(shown.kind)
    if body is None:
        raise ValueError(f"The {OBJECT_NAMES[shown.kind][0]} is drawn by its own picture.")
    place = solid_placement(ShownSolid(body, shown.pose))
    behind, over = _DETAILS[shown.kind](place)
    return *behind, *_body_paths(body, shown.pose), *over


def _body_paths(body: Solid, pose: SolidPose) -> list[ObjectPath]:
    """Return the paths that draw ``body`` in ``pose`` opaque: its outline filled, then its seen
    edges and curved surfaces' outlines."""
    if isinstance(body, Sphere):
        radius = body.diameter / 2
        circle = tuple(
            (
                radius * cos(2 * pi * index / CURVE_STRIPS),
                radius * sin(2 * pi * index / CURVE_STRIPS),
            )
            for index in range(CURVE_STRIPS)
        )
        return [ObjectPath(circle, PathStyle.BODY, True), ObjectPath(circle, PathStyle.EDGE, True)]
    paths = view_paths(ShownSolid(body, pose))
    outline = _hull([point for path in paths for point in path.points])
    return [
        ObjectPath(outline, PathStyle.BODY, True),
        *(
            ObjectPath(path.points, PathStyle.EDGE, path.closed)
            for path in paths
            if not path.hidden
        ),
    ]


type _Details = tuple[list[ObjectPath], list[ObjectPath]]  # parts behind, and what's drawn over


def _brick(place: SolidPlacement) -> _Details:
    """Three holes through the brick, top to bottom."""
    marks = [
        path
        for x in (-1.8, 0.0, 1.8)
        for z, up in ((2.0, 1.0), (0.0, -1.0))
        for path in _flat(place, _disc((x, 0.0, z), (0.0, 0.0, up), 0.5), (0.0, 0.0, up))
    ]
    return [], marks


def _can(place: SolidPlacement) -> _Details:
    """A rim inside each end, a ring round the side by each end, and a pull tab on top."""
    radius, height = _CAN.diameter / 2, _CAN.height
    up, down = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)
    marks = [
        *_flat(place, _disc((0.0, 0.0, height), up, radius - 0.3), up),
        *_flat(place, _disc((0.0, 0.0, 0.0), down, radius - 0.3), down),
        *_ring(place, _CAN, height - 0.4),
        *_ring(place, _CAN, 0.35),
        *_flat(place, _disc((0.0, radius - 0.85, height), up, 0.3), up),
        *_flat(place, _disc((0.0, radius - 0.85, height), up, 0.12), up),
    ]
    return [], marks


def _candle(place: SolidPlacement) -> _Details:
    """Wax dripping down from the top, a wick and a flame."""
    radius, height = _CANDLE.diameter / 2, _CANDLE.height
    angles = [radians(angle) for angle in range(0, 360, 4)]
    drips = [
        (
            radius * cos(angle),
            radius * sin(angle),
            height - 0.35 - 1.1 * max(0.0, sin(3 * angle + 0.6)) ** 6,
        )
        for angle in angles
    ]
    normals = [(cos(angle), sin(angle), 0.0) for angle in angles]
    wick = (place.drawn((0.0, 0.0, height)), place.drawn((0.0, 0.0, height + 0.45)))
    flame_x, flame_y = place.drawn((0.0, 0.0, height + 0.3))
    flame = _teardrop((flame_x, flame_y + 0.6), 0.32, 0.6)
    return [], [
        *_on_surface(place, drips, normals, closed=True),
        ObjectPath(wick, PathStyle.EDGE),
        ObjectPath(flame, PathStyle.PART, True),
    ]


def _cereal_box(place: SolidPlacement) -> _Details:
    """On each large face, a panel with a bowl of cereal, and the line of the top flap."""
    marks = []
    for y in (-1.0, 1.0):
        normal = (0.0, y, 0.0)
        panel = [(-1.5, y, 1.2), (1.5, y, 1.2), (1.5, y, 4.6), (-1.5, y, 4.6)]
        bowl = [
            (-1.0 + index / 10, y, 2.6 - 0.8 * sqrt(max(0.0, 1 - (-1.0 + index / 10) ** 2)))
            for index in range(21)
        ]
        flakes = [_disc((x, y, 2.85), normal, 0.18) for x in (-0.5, 0.0, 0.5)]
        marks += _flat(place, panel, normal)
        marks += _flat(place, bowl, normal)
        for flake in flakes:
            marks += _flat(place, flake, normal)
        marks += _flat(place, [(-2.0, y, 5.5), (2.0, y, 5.5)], normal, closed=False)
    return [], marks


def _chocolate_box(place: SolidPlacement) -> _Details:
    """A label round its middle."""
    return [], [*_ring(place, _CHOCOLATE_BOX, 2.2), *_ring(place, _CHOCOLATE_BOX, 3.8)]


def _eraser(place: SolidPlacement) -> _Details:
    """A paper sleeve round most of it, with writing on top."""
    marks = [
        *_ring(place, _ERASER, -0.7, (1.0, 0.0, 0.0)),
        *_flat(place, [(0.0, -0.3, 1.0), (1.4, -0.3, 1.0)], (0.0, 0.0, 1.0), closed=False),
        *_flat(place, [(0.0, 0.3, 1.0), (1.0, 0.3, 1.0)], (0.0, 0.0, 1.0), closed=False),
    ]
    return [], marks


_GLOBE_TILT = radians(23)


def _globe(place: SolidPlacement) -> _Details:
    """
    Lines of latitude and longitude round a tilted axis; behind it, a dark arm from pole to pole
    round its right side and under it, a stem and a round foot.
    """
    radius = _GLOBE.diameter / 2
    axis = (sin(_GLOBE_TILT), 0.0, cos(_GLOBE_TILT))
    across = (cos(_GLOBE_TILT), 0.0, -sin(_GLOBE_TILT))
    towards = (0.0, -1.0, 0.0)
    marks = []
    for height in (0.0, radius * sin(radians(35)), -radius * sin(radians(35))):
        circle = _sphere_circle(radius, axis, across, towards, height)
        marks += _on_surface(place, circle, [_scaled(point, 1 / radius) for point in circle], True)
    for longitude in (0, 60, 120):
        side = _plus(
            _scaled(across, cos(radians(longitude))), _scaled(towards, sin(radians(longitude)))
        )
        circle = _sphere_circle(radius, side, axis, _cross(side, axis), 0.0)
        marks += _on_surface(place, circle, [_scaled(point, 1 / radius) for point in circle], True)
    arm_radius = radius + 0.35
    tilt = 90 - 23  # degrees up from across to the north pole
    arm = [
        _scaled(axis, radius),
        *(
            (arm_radius * cos(radians(angle)), 0.0, arm_radius * sin(radians(angle)))
            for angle in range(tilt, tilt - 181, -6)
        ),
        _scaled(axis, -radius),
    ]
    foot_height = -arm_radius - 0.7
    stem = [(0.0, 0.0, -arm_radius), (0.0, 0.0, foot_height)]
    foot = _disc((0.0, 0.0, foot_height), (0.0, 0.0, 1.0), 1.2, 48)
    behind = [
        ObjectPath(tuple(place.drawn(point) for point in foot), PathStyle.PART, True),
        ObjectPath(_band([place.drawn(point) for point in stem], 0.35), PathStyle.PART, True),
        ObjectPath(_band([place.drawn(point) for point in arm], 0.2), PathStyle.DARK, True),
    ]
    return behind, marks


def _ice_cream_cone(place: SolidPlacement) -> _Details:
    """An empty cone, open at the top, a band round its rim and a waffle grid below."""
    radius, height = _ICE_CREAM_CONE.diameter / 2, _ICE_CREAM_CONE.height
    down = (0.0, 0.0, -1.0)
    marks = [
        *_flat(place, _disc((0.0, 0.0, 0.0), down, radius - 0.2, 48), down),
        *_ring(place, _ICE_CREAM_CONE, 0.5),
    ]
    rim, last = 0.5, height - 0.4
    for start in range(0, 360, 40):
        for turn in (-70, 70):
            heights = [rim + (last - rim) * index / 20 for index in range(21)]
            angles = [radians(start + turn * (z - rim) / (last - rim)) for z in heights]
            points = [
                _cone_point(radius, height, angle, z)
                for angle, z in zip(angles, heights, strict=True)
            ]
            normals = [_cone_normal(radius, height, angle) for angle in angles]
            marks += _on_surface(place, points, normals)
    return [], marks


def _juice_box(place: SolidPlacement) -> _Details:
    """A round label on each large face, the folds of the top at the ends, and a straw."""
    marks = []
    for y in (-1.0, 1.0):
        marks += _flat(place, _disc((0.0, y, 1.8), (0.0, y, 0.0), 0.8), (0.0, y, 0.0))
    for x in (-1.5, 1.5):
        fold = [(x, -1.0, 4.0), (x, 0.0, 3.4), (x, 1.0, 4.0)]
        marks += _flat(place, fold, (x, 0.0, 0.0), closed=False)
    straw = [place.drawn(point) for point in ((0.6, 0.3, 4.0), (0.6, 0.3, 5.0), (1.0, 0.3, 5.4))]
    return [], [*marks, ObjectPath(_band(straw, 0.2), PathStyle.PART, True)]


def _marble(place: SolidPlacement) -> _Details:
    """A dark twisted swirl through its middle, and a shine near its top left."""
    radius = _MARBLE.diameter / 2
    middle_x, middle_y = place.drawn((0.0, 0.0, 0.0))
    upper, lower = [], []
    for index in range(21):
        share = -1 + index / 10
        x = middle_x + 0.65 * radius * share
        y = middle_y + 0.3 * radius * sin(pi * share / 2)
        thickness = 0.14 * radius * (1 - share**2)
        upper.append((x, y + thickness))
        lower.append((x, y - thickness))
    shine = [
        (
            middle_x + 0.7 * radius * cos(radians(angle)),
            middle_y + 0.7 * radius * sin(radians(angle)),
        )
        for angle in range(110, 151, 5)
    ]
    return [], [
        ObjectPath((*upper, *reversed(lower)), PathStyle.DARK, True),
        ObjectPath(tuple(shine), PathStyle.DETAIL),
    ]


# Where a number cube's dots are on a face, across and up from its middle, in quarters of its side
_DOTS = {
    1: ((0, 0),),
    2: ((-1, -1), (1, 1)),
    3: ((-1, -1), (0, 0), (1, 1)),
    4: ((-1, -1), (1, -1), (-1, 1), (1, 1)),
    5: ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)),
    6: ((-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)),
}
# Each face of a number cube by its dots: its middle, its normal, and its across and up
# directions; opposite faces add up to 7
_CUBE_FACES: tuple[tuple[int, Point3, Point3, Point3], ...] = (
    (1, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    (6, (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    (2, (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    (5, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    (3, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    (4, (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
)


def _number_cube(place: SolidPlacement) -> _Details:
    """One to six dark dots on its faces."""
    half = _NUMBER_CUBE.height / 2
    marks = []
    for dots, normal, across, up in _CUBE_FACES:
        middle = _plus((0.0, 0.0, half), _scaled(normal, half))
        for dot_across, dot_up in _DOTS[dots]:
            centre = _plus(
                middle,
                _plus(_scaled(across, 0.55 * half * dot_across), _scaled(up, 0.55 * half * dot_up)),
            )
            marks += _flat(place, _disc(centre, normal, 0.16 * half), normal, PathStyle.DARK)
    return [], marks


# Where an orange's pores are, by their direction from its middle: degrees round, and up
_PORES = (
    (-100, 10),
    (-60, 30),
    (-80, -25),
    (-120, -10),
    (-45, -5),
    (-140, 25),
    (-75, 55),
    (-110, 45),
    (-55, -40),
    (-130, -35),
)


def _orange(place: SolidPlacement) -> _Details:
    """Small pores in its peel, a stem on top and a leaf."""
    radius = _ORANGE.diameter / 2
    marks = []
    for around, up in _PORES:
        normal = (
            cos(radians(up)) * cos(radians(around)),
            cos(radians(up)) * sin(radians(around)),
            sin(radians(up)),
        )
        marks += _flat(
            place, _disc(_scaled(normal, radius), normal, 0.05, 8), normal, PathStyle.DARK
        )
    stem = (place.drawn((0.0, 0.0, radius)), place.drawn((0.0, 0.0, radius + 0.3)))
    leaf, vein = _leaf(stem[1], 1.0, 0.32, 25)
    return [], [
        *marks,
        ObjectPath(stem, PathStyle.EDGE),
        ObjectPath(leaf, PathStyle.PART, True),
        ObjectPath(vein, PathStyle.DETAIL),
    ]


def _paper_towel_roll(place: SolidPlacement) -> _Details:
    """The cardboard tube through it, seen at each end, and the loose end of the paper."""
    radius, height = _PAPER_TOWEL_ROLL.diameter / 2, _PAPER_TOWEL_ROLL.height
    marks = []
    for z, up in ((float(height), 1.0), (0.0, -1.0)):
        normal = (0.0, 0.0, up)
        marks += _flat(place, _disc((0.0, 0.0, z), normal, 0.7), normal)
        marks += _flat(place, _disc((0.0, 0.0, z), normal, 0.55), normal, PathStyle.DARK)
    angle = radians(-115)
    seam = [(radius * cos(angle), radius * sin(angle), height * index / 10) for index in range(11)]
    marks += _on_surface(place, seam, [(cos(angle), sin(angle), 0.0)] * len(seam))
    return [], marks


def _party_hat(place: SolidPlacement) -> _Details:
    """Dots round it, smaller near the point, and a pompom on the point."""
    radius, height = _PARTY_HAT.diameter / 2, _PARTY_HAT.height
    marks = []
    for z, step, offset, size in ((0.9, 45, 0, 0.2), (2.4, 60, 22, 0.15), (3.7, 90, 10, 0.09)):
        for around in range(offset, 360 + offset, step):
            angle = radians(around)
            normal = _cone_normal(radius, height, angle)
            centre = _cone_point(radius, height, angle, z)
            marks += _flat(place, _disc(centre, normal, size, 16), normal)
    tip_x, tip_y = place.drawn((0.0, 0.0, float(height)))
    return [], [*marks, ObjectPath(_pompom((tip_x, tip_y + 0.25), 0.38), PathStyle.PART, True)]


def _ridge_tent(place: SolidPlacement) -> _Details:
    """A dark doorway at each end, with the seam above it."""
    height = _RIDGE_TENT.height
    corners = sorted(solid_faces(_RIDGE_TENT)[0].corners, key=lambda corner: corner[1])
    left, right, top = corners[0], corners[1], corners[2]
    middle = _scaled(_plus(left, right), 0.5)
    sideways = _plus(right, _scaled(left, -1))
    doorway_top = _plus(middle, _scaled(_plus(top, _scaled(middle, -1)), 0.6))
    marks = []
    for z, up in ((0.0, -1.0), (float(height), 1.0)):
        lift = (0.0, 0.0, z)
        door = [
            _plus(_plus(middle, _scaled(sideways, -0.2)), lift),
            _plus(_plus(middle, _scaled(sideways, 0.2)), lift),
            _plus(doorway_top, lift),
        ]
        normal = (0.0, 0.0, up)
        marks += _flat(place, door, normal, PathStyle.DARK)
        marks += _flat(place, [_plus(doorway_top, lift), _plus(top, lift)], normal, closed=False)
    return [], marks


def _stone_pyramid(place: SolidPlacement) -> _Details:
    """Rows of stone blocks: a line round it at each row, and the joins between blocks."""
    height = _STONE_PYRAMID.height
    rows = 5
    marks = [
        path for row in range(1, rows) for path in _ring(place, _STONE_PYRAMID, height * row / rows)
    ]
    for face in solid_faces(_STONE_PYRAMID)[1:]:
        start, end, tip = face.corners
        for row in range(rows - 1):
            joins = (1 / 3, 2 / 3) if row % 2 == 0 else (1 / 6, 1 / 2, 5 / 6)
            for along in joins:
                ends = [
                    _plus(
                        _scaled(
                            _plus(start, _scaled(_plus(end, _scaled(start, -1)), along)), 1 - up
                        ),
                        _scaled(tip, up),
                    )
                    for up in (row / rows, (row + 1) / rows)
                ]
                marks += _flat(place, ends, face.normal, closed=False)
    return [], marks


def _toolbox(place: SolidPlacement) -> _Details:
    """The line of its lid, a latch at the front, and a handle on top."""
    front = (0.0, -1.0, 0.0)
    latch = [(-0.35, -1.5, 1.8), (0.35, -1.5, 1.8), (0.35, -1.5, 2.6), (-0.35, -1.5, 2.6)]
    handle = [
        place.drawn(point)
        for point in ((-1.4, 0.0, 3.0), (-1.4, 0.0, 3.55), (1.4, 0.0, 3.55), (1.4, 0.0, 3.0))
    ]
    return [], [
        *_ring(place, _TOOLBOX, 2.2),
        *_flat(place, latch, front),
        ObjectPath(_band(handle, 0.3), PathStyle.PART, True),
    ]


_DETAILS: dict[DrawnObject, Callable[[SolidPlacement], _Details]] = {
    DrawnObject.BRICK: _brick,
    DrawnObject.CAN: _can,
    DrawnObject.CANDLE: _candle,
    DrawnObject.CEREAL_BOX: _cereal_box,
    DrawnObject.CHOCOLATE_BOX: _chocolate_box,
    DrawnObject.ERASER: _eraser,
    DrawnObject.GLOBE: _globe,
    DrawnObject.ICE_CREAM_CONE: _ice_cream_cone,
    DrawnObject.JUICE_BOX: _juice_box,
    DrawnObject.MARBLE: _marble,
    DrawnObject.NUMBER_CUBE: _number_cube,
    DrawnObject.ORANGE: _orange,
    DrawnObject.PAPER_TOWEL_ROLL: _paper_towel_roll,
    DrawnObject.PARTY_HAT: _party_hat,
    DrawnObject.RIDGE_TENT: _ridge_tent,
    DrawnObject.STONE_PYRAMID: _stone_pyramid,
    DrawnObject.TOOLBOX: _toolbox,
}


def _seen(
    place: SolidPlacement,
    points: Sequence[Point3],
    normals: Sequence[Point3],
    style: PathStyle,
    closed: bool,
) -> list[ObjectPath]:
    """
    Return the seen stretches of the line through ``points``, back to the first if ``closed``,
    drawn as ``style`` says: each stretch, from a point to the next, on a surface pointing the
    matching one of ``normals`` out, is seen when that surface faces the viewer.
    """
    count = len(points)
    drawn = [place.drawn(point) for point in points]
    seen = [place.facing(normal) > 0 for normal in normals]
    if closed and all(seen):
        return [ObjectPath(tuple(drawn), style, True)]
    runs: list[list[Point]] = []
    for index, stretch_seen in enumerate(seen):
        if not stretch_seen:
            continue
        end = drawn[(index + 1) % count]
        if index > 0 and seen[index - 1]:
            runs[-1].append(end)
        else:
            runs.append([drawn[index], end])
    if closed and len(runs) > 1 and seen[0] and seen[-1]:
        last = runs.pop()
        runs[0] = last + runs[0][1:]
    return [ObjectPath(tuple(run), style) for run in runs]


def _flat(
    place: SolidPlacement,
    points: Sequence[Point3],
    normal: Point3,
    style: PathStyle = PathStyle.DETAIL,
    closed: bool = True,
) -> list[ObjectPath]:
    """Return the line through ``points`` on a flat face pointing ``normal`` out, back to the
    first if ``closed``, if the face is seen: drawn as ``style`` says."""
    stretches = len(points) if closed else len(points) - 1
    return _seen(place, points, [normal] * stretches, style, closed)


def _on_surface(
    place: SolidPlacement,
    points: Sequence[Point3],
    normals: Sequence[Point3],
    closed: bool = False,
) -> list[ObjectPath]:
    """Return the seen stretches of a detail line through ``points`` on a curved surface,
    pointing the matching one of ``normals`` out at each, back to the first if ``closed``."""
    count = len(points)
    stretches = range(count if closed else count - 1)
    return _seen(
        place,
        points,
        [_plus(normals[index], normals[(index + 1) % count]) for index in stretches],
        PathStyle.DETAIL,
        closed,
    )


def _ring(
    place: SolidPlacement,
    body: Prism | Pyramid | Cylinder | Cone,
    offset: float,
    across: Point3 = (0.0, 0.0, 1.0),
) -> list[ObjectPath]:
    """Return the seen stretches of the detail line round ``body`` where the plane of the points
    p with ``across`` · p = ``offset`` cuts it: across it at that height, unless ``across``
    says."""
    points, normals = _section(solid_faces(body), across, offset)
    return _seen(place, points, normals, PathStyle.DETAIL, True)


def _section(
    faces: Sequence[SolidFace], across: Point3, offset: float
) -> tuple[list[Point3], list[Point3]]:
    """
    Return the loop where the plane of the points p with ``across`` · p = ``offset`` cuts the
    convex solid of ``faces``, through no corner: its points in order, and the normal of the
    face each stretch from one to the next is on.
    """
    pieces: list[tuple[Point3, Point3, Point3]] = []
    for face in faces:
        cuts = []
        for start, end in zip(face.corners, (*face.corners[1:], face.corners[0]), strict=True):
            before, after = _dot(across, start) - offset, _dot(across, end) - offset
            if (before < 0) != (after < 0):
                share = before / (before - after)
                cuts.append(_plus(start, _scaled(_plus(end, _scaled(start, -1)), share)))
        if len(cuts) == 2:
            pieces.append((cuts[0], cuts[1], face.normal))
    first, second, normal = pieces.pop(0)
    points, normals = [first, second], [normal]
    while pieces:
        place = next(
            index
            for index, (start, end, _) in enumerate(pieces)
            if dist(start, points[-1]) < _SAME or dist(end, points[-1]) < _SAME
        )
        start, end, normal = pieces.pop(place)
        points.append(end if dist(start, points[-1]) < _SAME else start)
        normals.append(normal)
    return points[:-1], normals


def _disc(centre: Point3, normal: Point3, radius: float, count: int = 24) -> list[Point3]:
    """Return ``count`` points round a circle of ``radius`` about ``centre``, on the flat
    surface there pointing ``normal`` out."""
    first = _unit(_cross(normal, (0.0, 0.0, 1.0) if abs(normal[2]) < 0.9 else (1.0, 0.0, 0.0)))
    second = _cross(normal, first)
    return [
        _plus(
            centre,
            _plus(
                _scaled(first, radius * cos(2 * pi * index / count)),
                _scaled(second, radius * sin(2 * pi * index / count)),
            ),
        )
        for index in range(count)
    ]


def _sphere_circle(
    radius: float, axis: Point3, first: Point3, second: Point3, height: float
) -> list[Point3]:
    """Return points round the circle on a sphere of ``radius`` about (0, 0, 0) at ``height``
    along ``axis``, which ``first`` and ``second``, one long, are square to."""
    across = sqrt(radius**2 - height**2)
    return [
        _plus(
            _scaled(axis, height),
            _plus(
                _scaled(first, across * cos(2 * pi * index / CURVE_STRIPS)),
                _scaled(second, across * sin(2 * pi * index / CURVE_STRIPS)),
            ),
        )
        for index in range(CURVE_STRIPS)
    ]


def _cone_point(radius: float, height: float, angle: float, z: float) -> Point3:
    """Return the point on the curved surface of a cone ``radius`` round and ``height`` high,
    ``angle`` round from across and ``z`` up."""
    across = radius * (1 - z / height)
    return across * cos(angle), across * sin(angle), z


def _cone_normal(radius: float, height: float, angle: float) -> Point3:
    """Return the direction a cone's curved surface points out ``angle`` round from across."""
    return _unit((height * cos(angle), height * sin(angle), radius))


def _band(line: Sequence[Point], width: float) -> tuple[Point, ...]:
    """Return the outline of a band ``width`` wide along ``line``, its corners mitred."""
    half = width / 2
    normals = []
    for (x, y), (next_x, next_y) in pairwise(line):
        length = hypot(next_x - x, next_y - y)
        normals.append((-(next_y - y) / length, (next_x - x) / length))
    left, right = [], []
    for index, (x, y) in enumerate(line):
        before = normals[max(index - 1, 0)]
        after = normals[min(index, len(normals) - 1)]
        mitre_x, mitre_y = before[0] + after[0], before[1] + after[1]
        length = hypot(mitre_x, mitre_y)
        mitre_x, mitre_y = mitre_x / length, mitre_y / length
        reach = half / (mitre_x * after[0] + mitre_y * after[1])
        left.append((x + mitre_x * reach, y + mitre_y * reach))
        right.append((x - mitre_x * reach, y - mitre_y * reach))
    return *left, *reversed(right)


def _teardrop(middle: Point, width: float, height: float) -> tuple[Point, ...]:
    """Return a flame's outline about ``middle``, ``width`` wide and ``height`` high, its point
    up."""
    middle_x, middle_y = middle
    return tuple(
        (
            middle_x + width * sin(angle) * sin(angle / 2),
            middle_y + height * cos(angle),
        )
        for angle in (2 * pi * index / 48 for index in range(48))
    )


def _pompom(middle: Point, radius: float) -> tuple[Point, ...]:
    """Return a fluffy circle's outline of ``radius`` about ``middle``, scalloped."""
    middle_x, middle_y = middle
    return tuple(
        (
            middle_x + radius * (1 + 0.12 * cos(9 * angle)) * cos(angle),
            middle_y + radius * (1 + 0.12 * cos(9 * angle)) * sin(angle),
        )
        for angle in (2 * pi * index / 72 for index in range(72))
    )


def _leaf(
    stalk: Point, length: float, width: float, angle: float
) -> tuple[tuple[Point, ...], tuple[Point, ...]]:
    """Return a leaf's outline from ``stalk``, ``length`` long and ``width`` wide, pointing
    ``angle`` degrees up from across to the right, and its vein down its middle."""
    stalk_x, stalk_y = stalk
    along, square = (
        (cos(radians(angle)), sin(radians(angle))),
        (-sin(radians(angle)), cos(radians(angle))),
    )

    def at(distance: float, off: float) -> Point:
        return (
            stalk_x + along[0] * distance + square[0] * off,
            stalk_y + along[1] * distance + square[1] * off,
        )

    shares = [index / 16 for index in range(17)]
    upper = [at(length * share, width / 2 * sin(pi * share)) for share in shares]
    lower = [at(length * share, -width / 2 * sin(pi * share)) for share in shares[1:-1]]
    return (*upper, *reversed(lower)), (at(0, 0), at(length * 0.8, 0))


def _hull(points: Sequence[Point]) -> tuple[Point, ...]:
    """Return the corners of the smallest convex outline round ``points``, anticlockwise."""
    ordered = sorted(set(points))

    def half(run: Sequence[Point]) -> list[Point]:
        kept: list[Point] = []
        for point in run:
            while len(kept) > 1 and _turn(kept[-2], kept[-1], point) <= 0:
                kept.pop()
            kept.append(point)
        return kept

    lower, upper = half(ordered), half(ordered[::-1])
    return *lower[:-1], *upper[:-1]


def _turn(origin: Point, first: Point, second: Point) -> float:
    """Return how far ``second`` turns left of the line from ``origin`` through ``first``."""
    return (first[0] - origin[0]) * (second[1] - origin[1]) - (first[1] - origin[1]) * (
        second[0] - origin[0]
    )


def _dot(first: Point3, second: Point3) -> float:
    return first[0] * second[0] + first[1] * second[1] + first[2] * second[2]


def _cross(first: Point3, second: Point3) -> Point3:
    (ax, ay, az), (bx, by, bz) = first, second
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx


def _plus(first: Point3, second: Point3) -> Point3:
    return first[0] + second[0], first[1] + second[1], first[2] + second[2]


def _scaled(point: Point3, factor: float) -> Point3:
    return point[0] * factor, point[1] * factor, point[2] * factor


def _unit(point: Point3) -> Point3:
    return _scaled(point, 1 / sqrt(_dot(point, point)))
