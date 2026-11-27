"""
How a solid is drawn: the position it's in, turned and seen from a little above or with its
front face flat on, and the lines that show it, each drawn solid where it's seen and dashed
where it's hidden.

A solid is worked out as flat faces in three dimensions, a curved surface as many narrow strips.
An edge is hidden when every face along it faces away from the viewer. A fold between two strips
of a curved surface isn't an edge: it's drawn only where one strip faces the viewer and the
other away, at the curved surface's outline. A sphere is its outline and its equator, the circle
round its middle, the equator dashed behind.

Lines are measured across and up in lattice steps, as a flat figure's corners are on the page.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from math import atan2, cos, dist, pi, radians, sin, sqrt

from core.figures.flat import LatticePolygon, RegularPolygon, regular_corners
from core.figures.lattice import on_page
from core.figures.solids import (
    Base,
    Cone,
    Cylinder,
    Prism,
    Pyramid,
    Solid,
    SolidName,
    Sphere,
    solid_name,
)

ELEVATION = 20  # degrees a viewer looks down on a solid seen turned, unless its pose says
DEPTH_SHARE = 0.5  # a solid seen flat on: how long a line going back is drawn, of its length
DEPTH_ANGLE = 45  # degrees up from across that a line going back is drawn, seen flat on
CURVE_STRIPS = 96  # the narrow flat strips a curved surface is worked out as
# The shortest a solid's upright is drawn, as a share of its length, to be clear: a solid seen
# flat on has its lines going back drawn half as long
SHORTEST_UPRIGHT = 0.45
EDGE_ON = 10  # degrees: the least a flat face is turned from edge-on to the viewer, to be clear
# The least for a side face of a prism or pyramid whose base has MANY_SIDES or more: a thin face
# by the outline is how such a solid looks
MANY_SIDES = 5
MANY_SIDED_EDGE_ON = 3
# The least distance as drawn from a vertex to an edge it isn't on, to be clear, as a share of
# the drawing's width or height, whichever is smaller
NEAREST_EDGE = 0.06
_AWAY = 1e-9  # how far a face can face the viewer and still count as facing away: edge-on

type Point = tuple[float, float]
type Point3 = tuple[float, float, float]
type _Matrix = tuple[Point3, Point3, Point3]
type _Polyhedral = Prism | Pyramid | Cylinder | Cone  # worked out as flat faces: not a sphere


class Projection(StrEnum):
    """How a solid is seen. Values are stable identifiers for the API and storage."""

    TURNED = "turned"  # from a little above and in front, after it's turned
    FLAT_ON = "flat on"  # its front face at its true shape, lines going back slanting up right


class Rest(StrEnum):
    """What a solid rests on. Values are stable identifiers for the API and storage."""

    STANDING = "standing"  # on its base, or a sphere on the table
    LYING = "lying"  # on a side face, or a cylinder or cone on its curved surface
    UPSIDE_DOWN = "upside down"  # a pyramid or cone on its tip


@dataclass(frozen=True)
class SolidPose:
    """
    How a solid is placed and seen: resting on ``rest``, on its side face ``side``, counting
    round its base from 0, when it's lying; then turned ``spin`` degrees anticlockwise about
    the upright, seen from above; then leant ``lean`` degrees to the right, or to the left when
    it's negative; and seen as ``projection`` says, looking down ``elevation`` degrees when
    it's seen turned. Seen flat on, a solid is turned only in quarter turns and never leant, so
    its front face shows its true shape.

    Raises ``ValueError`` for a negative side, a spin outside 0 to 359, a lean past 45 degrees
    either way, an elevation outside 1 to 89, or a solid seen flat on that's leant or not
    turned in quarter turns.
    """

    rest: Rest = Rest.STANDING
    side: int = 0
    spin: int = 0
    lean: int = 0
    projection: Projection = Projection.TURNED
    elevation: int = ELEVATION

    def __post_init__(self) -> None:
        if (
            self.side < 0
            or not 0 <= self.spin < 360
            or abs(self.lean) > 45
            or not 0 < self.elevation < 90
        ):
            raise ValueError(
                f"A pose's side isn't negative, its spin is 0 to 359, its lean at most 45 "
                f"either way and its elevation 1 to 89, not {self.side}, {self.spin}, "
                f"{self.lean} and {self.elevation}."
            )
        if self.projection is Projection.FLAT_ON and (self.spin % 90 or self.lean):
            raise ValueError(
                f"A solid seen flat on turns in quarter turns and doesn't lean, not {self.spin} "
                f"and {self.lean}."
            )


@dataclass(frozen=True)
class ShownSolid:
    """
    A solid, ``solid``, placed and seen as ``pose`` says. Only a pyramid or cone stands upside
    down, only a prism or pyramid lies on a side face other than the first, or is seen flat on,
    and a sphere only stands.

    Raises ``ValueError`` for a pose the solid can't take.
    """

    solid: Solid
    pose: SolidPose = SolidPose()

    def __post_init__(self) -> None:
        solid, pose = self.solid, self.pose
        polyhedron = isinstance(solid, Prism | Pyramid)
        sides = solid.base.sides if isinstance(solid, Prism | Pyramid) else 1
        if (
            (pose.rest is Rest.UPSIDE_DOWN and not isinstance(solid, Pyramid | Cone))
            or (isinstance(solid, Sphere) and pose.rest is not Rest.STANDING)
            or pose.side >= sides
            or (pose.projection is Projection.FLAT_ON and not polyhedron)
        ):
            raise ValueError(f"A {type(solid).__name__.lower()} can't take the pose {pose}.")


@dataclass(frozen=True)
class ViewPath:
    """
    A line drawn through ``points`` in order, measured across and up in lattice steps, back to
    the first if ``closed``, dashed if ``hidden``.
    """

    points: tuple[Point, ...]
    hidden: bool
    closed: bool = False


@dataclass(frozen=True)
class SolidFace:
    """
    A flat face of a solid, or a strip of a curved surface, with the solid standing on its base
    round its middle: ``corners`` in three dimensions, in order anticlockwise seen from outside,
    and ``normal``, the direction it points out, one long.
    """

    corners: tuple[Point3, ...]
    normal: Point3


@dataclass(frozen=True)
class SolidPlacement:
    """
    Where a solid's points are drawn, and how much its surfaces face the viewer, when it's
    placed and seen as ``pose`` says: ``turn`` takes a point measured with the solid standing on
    its base round its middle, or with a sphere's middle at (0, 0, 0), to where the pose puts it.
    """

    turn: _Matrix
    pose: SolidPose

    def drawn(self, point: Point3) -> Point:
        """Return where ``point``, measured with the solid standing, is drawn, across and up in
        lattice steps."""
        return _projected(_applied(self.turn, point), self.pose)

    def facing(self, normal: Point3) -> float:
        """Return how much a surface pointing ``normal`` out, with the solid standing, faces the
        viewer: 1 straight at them, 0 edge-on, less than 0 away."""
        return _dot(_applied(self.turn, normal), _towards_viewer(self.pose))


@dataclass(frozen=True)
class _Mesh:
    """
    A solid as flat faces: ``points`` in three dimensions, ``faces`` each by its points' places
    in ``points`` in order anticlockwise seen from outside, ``flat`` saying which faces are a
    solid's faces rather than strips of a curved surface, ``edges`` by their ends' places, with
    whether each is an edge or a fold, in order so neighbouring edges join, and ``vertices``,
    the points that are the solid's vertices.
    """

    points: list[Point3]
    faces: list[tuple[int, ...]]
    flat: list[bool]
    edges: list[tuple[int, int, bool]]  # start, end, and whether it's an edge, not a fold
    vertices: list[int]


def view_paths(shown: ShownSolid) -> tuple[ViewPath, ...]:
    """Return the lines that draw ``shown``: its edges and its curved surfaces' outlines, solid
    where they're seen and dashed where they're hidden."""
    solid = shown.solid
    if isinstance(solid, Sphere):
        return _sphere_paths(solid.diameter / 2, shown.pose)
    mesh = _placed_mesh(solid, shown.pose)
    facing = _facing(mesh, shown.pose)
    beside = _faces_beside(mesh)
    flat = [_projected(point, shown.pose) for point in mesh.points]
    paths: list[tuple[list[int], bool]] = []
    # where the edges going on from one another began, and the place in ``paths`` of their
    # first line, so a loop of them that comes back there joins its last line to its first
    loop_start, loop_first, previous_end = -1, 0, -1
    for start, end, edge in mesh.edges:
        if start != previous_end:
            loop_start, loop_first = start, len(paths)
        previous_end = end
        seen = [facing[face] > _AWAY for face in beside[frozenset((start, end))]]
        if edge:
            hidden = not any(seen)
        elif any(seen) and not all(seen):
            hidden = False
        else:
            continue
        if paths and paths[-1][0][-1] == start and paths[-1][1] == hidden:
            paths[-1][0].append(end)
        else:
            paths.append(([start, end], hidden))
        if (
            end == loop_start
            and len(paths) - loop_first > 1
            and paths[loop_first][0][0] == loop_start
            and paths[loop_first][1] == hidden
        ):
            last, _ = paths.pop()
            paths[loop_first] = (last + paths[loop_first][0][1:], hidden)
    return tuple(
        ViewPath(
            tuple(flat[place] for place in (places[:-1] if places[0] == places[-1] else places)),
            hidden,
            places[0] == places[-1],
        )
        for places, hidden in paths
    )


def is_clear_view(shown: ShownSolid) -> bool:
    """
    Whether ``shown`` is drawn clearly: its upright, from its base's middle to its top's or its
    tip, not pointing nearly at the viewer, so drawn shorter than ``SHORTEST_UPRIGHT`` of its
    length; no flat face nearly edge-on to the viewer, though a side face of a solid whose base
    has ``MANY_SIDES`` or more can come nearer; no vertex drawn on or near an edge it
    isn't on, as when a hidden edge lies behind a seen one; and, seen flat on, a prism that
    isn't rectangular showing a base at its true shape, since its other faces are drawn askew.
    """
    solid, projection = shown.solid, shown.pose.projection
    if isinstance(solid, Sphere):
        return True
    standing = _mesh(solid)
    upright_x, upright_y = _projected(
        _applied(_placement(solid, shown.pose, standing), (0.0, 0.0, 1.0)), shown.pose
    )
    if sqrt(upright_x**2 + upright_y**2) < SHORTEST_UPRIGHT:
        return False
    mesh = _placed_mesh(solid, shown.pose)
    facing = _facing(mesh, shown.pose)
    first_side = 2 if isinstance(solid, Prism | Cylinder) else 1
    many_sided = isinstance(solid, Prism | Pyramid) and solid.base.sides >= MANY_SIDES
    if any(
        flat
        and abs(towards)
        < sin(radians(MANY_SIDED_EDGE_ON if many_sided and place >= first_side else EDGE_ON))
        for place, (flat, towards) in enumerate(zip(mesh.flat, facing, strict=True))
    ):
        return False
    if (
        projection is Projection.FLAT_ON
        and isinstance(solid, Prism)
        and solid_name(solid) not in (SolidName.CUBE, SolidName.RECTANGULAR_PRISM)
        and not any(
            _dot(_normal([mesh.points[place] for place in face]), (0.0, -1.0, 0.0)) > 1 - 1e-9
            for face in mesh.faces[:2]
        )
    ):
        return False
    flat_points = [_projected(point, shown.pose) for point in mesh.points]
    xs, ys = [x for x, _ in flat_points], [y for _, y in flat_points]
    nearest = NEAREST_EDGE * min(max(xs) - min(xs), max(ys) - min(ys))
    beside = _faces_beside(mesh)
    # a face has no dents, so drawn it has none either: a vertex can't look as if it's on
    # another edge of a face it's on
    faces_at = {
        vertex: {place for place, face in enumerate(mesh.faces) if vertex in face}
        for vertex in mesh.vertices
    }
    return not any(
        _distance_to_edge(flat_points[vertex], flat_points[start], flat_points[end]) < nearest
        for vertex in mesh.vertices
        for start, end, edge in mesh.edges
        if edge and not faces_at[vertex] & set(beside[frozenset((start, end))])
    )


def solid_placement(shown: ShownSolid) -> SolidPlacement:
    """Return where ``shown``'s points are drawn and how much its surfaces face the viewer."""
    solid = shown.solid
    if isinstance(solid, Sphere):
        return SolidPlacement(_IDENTITY, shown.pose)
    return SolidPlacement(_placement(solid, shown.pose, _mesh(solid)), shown.pose)


def solid_faces(solid: Prism | Pyramid | Cylinder | Cone) -> tuple[SolidFace, ...]:
    """Return ``solid``'s faces standing on its base round its middle: the bottom face first,
    then a prism's or cylinder's top, then its sides in order round its base, a curved surface
    as its strips."""
    mesh = _mesh(solid)
    faces = [tuple(mesh.points[place] for place in face) for face in mesh.faces]
    return tuple(SolidFace(corners, _normal(corners)) for corners in faces)


def _placed_mesh(solid: _Polyhedral, pose: SolidPose) -> _Mesh:
    """Return ``solid`` as flat faces, placed as ``pose`` says, before it's seen."""
    mesh = _mesh(solid)
    turned = _placement(solid, pose, mesh)
    return _Mesh(
        [_applied(turned, point) for point in mesh.points],
        mesh.faces,
        mesh.flat,
        mesh.edges,
        mesh.vertices,
    )


def _placement(solid: _Polyhedral, pose: SolidPose, mesh: _Mesh) -> _Matrix:
    """Return the turn that places ``solid``, as ``mesh`` standing, as ``pose`` says."""
    match pose.rest:
        case Rest.STANDING:
            rested = _IDENTITY
        case Rest.UPSIDE_DOWN:
            rested = ((1, 0, 0), (0, -1, 0), (0, 0, -1))
        case Rest.LYING:
            # past the bottom face, and a prism's or cylinder's top
            first_side = 2 if isinstance(solid, Prism | Cylinder) else 1
            lying_on = mesh.faces[first_side + pose.side]
            down = _turning(_normal([mesh.points[place] for place in lying_on]), (0, 0, -1))
            # then turned about the upright so its own upright points towards the viewer
            upright_x, upright_y, _ = _applied(down, (0.0, 0.0, 1.0))
            heading = atan2(upright_y, upright_x) + pi / 2
            facing_front = (
                (cos(heading), sin(heading), 0.0),
                (-sin(heading), cos(heading), 0.0),
                (0.0, 0.0, 1.0),
            )
            rested = _times(facing_front, down)
    spin, lean = radians(pose.spin), radians(pose.lean)
    spun = ((cos(spin), -sin(spin), 0), (sin(spin), cos(spin), 0), (0, 0, 1))
    leant = ((cos(lean), 0, sin(lean)), (0, 1, 0), (-sin(lean), 0, cos(lean)))
    return _times(leant, _times(spun, rested))


def _mesh(solid: _Polyhedral) -> _Mesh:
    """Return ``solid`` standing on its base as flat faces, its base round its middle on the
    table, the bottom face first, then a prism's or cylinder's top, then its sides in order."""
    match solid:
        case Prism() | Cylinder():
            base = (
                _base_points(solid.base)
                if isinstance(solid, Prism)
                else _circle(solid.diameter / 2)
            )
            count, height = len(base), solid.height
            points = [(x, y, 0.0) for x, y in base] + [(x, y, float(height)) for x, y in base]
            sides = [
                (index, (index + 1) % count, count + (index + 1) % count, count + index)
                for index in range(count)
            ]
            ring = [(index, (index + 1) % count, True) for index in range(count)]
            top_ring = [(count + start, count + end, True) for start, end, _ in ring]
            uprights = [(index, count + index, isinstance(solid, Prism)) for index in range(count)]
            return _Mesh(
                points,
                [tuple(reversed(range(count))), tuple(range(count, 2 * count)), *sides],
                [True, True, *[isinstance(solid, Prism)] * count],
                ring + top_ring + uprights,
                list(range(2 * count)) if isinstance(solid, Prism) else [],
            )
        case Pyramid() | Cone():
            base = (
                _base_points(solid.base)
                if isinstance(solid, Pyramid)
                else _circle(solid.diameter / 2)
            )
            count = len(base)
            points = [(x, y, 0.0) for x, y in base] + [(0.0, 0.0, float(solid.height))]
            slopes = [(index, (index + 1) % count, count) for index in range(count)]
            ring = [(index, (index + 1) % count, True) for index in range(count)]
            slants = [(index, count, isinstance(solid, Pyramid)) for index in range(count)]
            return _Mesh(
                points,
                [tuple(reversed(range(count))), *slopes],
                [True, *[isinstance(solid, Pyramid)] * count],
                ring + slants,
                list(range(count + 1)) if isinstance(solid, Pyramid) else [count],
            )


def _base_points(base: Base) -> list[Point]:
    """Return ``base``'s corners across and up, round its middle, in order anticlockwise."""
    match base:
        case LatticePolygon():
            points = [on_page(corner, base.lattice) for corner in base.corners]
            points = [(x, -y) for x, y in points]  # measured down, so turn it up
        case RegularPolygon():
            points = regular_corners(base)
    twice_area = middle_x = middle_y = 0.0
    for (x, y), (next_x, next_y) in zip(points, (*points[1:], points[0]), strict=True):
        step = x * next_y - next_x * y
        twice_area += step
        middle_x += (x + next_x) * step
        middle_y += (y + next_y) * step
    middle_x, middle_y = middle_x / (3 * twice_area), middle_y / (3 * twice_area)
    centred = [(x - middle_x, y - middle_y) for x, y in points]
    return centred if twice_area > 0 else centred[::-1]


def _circle(radius: float) -> list[Point]:
    """Return ``CURVE_STRIPS`` points round a circle of ``radius`` about (0, 0), anticlockwise
    from in front of its middle, so a cylinder or cone lies on its front."""
    return [
        (
            radius * cos(radians(-90 + 360 * (index + 0.5) / CURVE_STRIPS)),
            radius * sin(radians(-90 + 360 * (index + 0.5) / CURVE_STRIPS)),
        )
        for index in range(CURVE_STRIPS)
    ]


def _faces_beside(mesh: _Mesh) -> dict[frozenset[int], list[int]]:
    """Return the faces along each edge or fold of ``mesh``, by its ends."""
    beside: dict[frozenset[int], list[int]] = {}
    for place, face in enumerate(mesh.faces):
        for start, end in zip(face, (*face[1:], face[0]), strict=True):
            beside.setdefault(frozenset((start, end)), []).append(place)
    return beside


def _towards_viewer(pose: SolidPose) -> Point3:
    """Return the direction to the viewer of a solid in ``pose``, one long."""
    match pose.projection:
        case Projection.TURNED:
            return 0.0, -cos(radians(pose.elevation)), sin(radians(pose.elevation))
        case Projection.FLAT_ON:
            across = DEPTH_SHARE * cos(radians(DEPTH_ANGLE))
            up = DEPTH_SHARE * sin(radians(DEPTH_ANGLE))
            length = sqrt(across**2 + 1 + up**2)
            return across / length, -1 / length, up / length


def _projected(point: Point3, pose: SolidPose) -> Point:
    """Return where ``point`` is drawn, across and up, seen as ``pose`` says."""
    x, y, z = point
    match pose.projection:
        case Projection.TURNED:
            return x, y * sin(radians(pose.elevation)) + z * cos(radians(pose.elevation))
        case Projection.FLAT_ON:
            return (
                x + DEPTH_SHARE * y * cos(radians(DEPTH_ANGLE)),
                z + DEPTH_SHARE * y * sin(radians(DEPTH_ANGLE)),
            )


def _facing(mesh: _Mesh, pose: SolidPose) -> list[float]:
    """Return how much each face of ``mesh`` faces the viewer: 1 straight at them, 0 edge-on,
    less than 0 away."""
    towards = _towards_viewer(pose)
    return [_dot(_normal([mesh.points[place] for place in face]), towards) for face in mesh.faces]


def _normal(points: Sequence[Point3]) -> Point3:
    """Return the direction a flat face points out, one long, from its corners in order
    anticlockwise seen from outside."""
    x = y = z = 0.0
    for (ax, ay, az), (bx, by, bz) in zip(points, (*points[1:], points[0]), strict=True):
        x += (ay - by) * (az + bz)
        y += (az - bz) * (ax + bx)
        z += (ax - bx) * (ay + by)
    length = sqrt(x * x + y * y + z * z)
    return x / length, y / length, z / length


def _sphere_paths(radius: float, pose: SolidPose) -> tuple[ViewPath, ...]:
    """Return the lines that draw a sphere of ``radius``: its outline, and its equator solid in
    front and dashed behind."""
    outline = tuple(_circle(radius))
    towards = _towards_viewer(pose)
    equator = [(x, y, 0.0) for x, y in _circle(radius)]
    runs: list[tuple[list[Point], bool]] = []
    for index, point in enumerate(equator):
        after = equator[(index + 1) % len(equator)]
        middle = ((point[0] + after[0]) / 2, (point[1] + after[1]) / 2, 0.0)
        hidden = _dot(middle, towards) <= 0
        start, end = _projected(point, pose), _projected(after, pose)
        if runs and runs[-1][1] == hidden:
            runs[-1][0].append(end)
        else:
            runs.append(([start, end], hidden))
    if len(runs) > 1 and runs[-1][1] == runs[0][1]:
        last, hidden = runs.pop()
        runs[0] = (last + runs[0][0][1:], hidden)
    return (
        ViewPath(outline, False, True),
        *(ViewPath(tuple(points), hidden) for points, hidden in runs),
    )


def _distance_to_edge(point: Point, start: Point, end: Point) -> float:
    """Return how far ``point`` is from the nearest point on the line from ``start`` to
    ``end``, which are apart: an edge drawn as a point lies along the line of sight, its faces
    edge-on, so the view isn't clear before its vertices are checked."""
    run, rise = end[0] - start[0], end[1] - start[1]
    length = run * run + rise * rise
    share = max(
        0.0, min(1.0, ((point[0] - start[0]) * run + (point[1] - start[1]) * rise) / length)
    )
    return dist(point, (start[0] + share * run, start[1] + share * rise))


_IDENTITY: _Matrix = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def _dot(first: Point3, second: Point3) -> float:
    return sum(a * b for a, b in zip(first, second, strict=True))


def _cross(first: Point3, second: Point3) -> Point3:
    (ax, ay, az), (bx, by, bz) = first, second
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx


def _applied(matrix: _Matrix, point: Point3) -> Point3:
    """Return ``point`` turned by ``matrix``."""
    x, y, z = (_dot(row, point) for row in matrix)
    return x, y, z


def _times(first: _Matrix, second: _Matrix) -> _Matrix:
    """Return the turn that's ``second`` and then ``first``."""
    columns = [(second[0][index], second[1][index], second[2][index]) for index in range(3)]
    return (
        _applied_row(first[0], columns),
        _applied_row(first[1], columns),
        _applied_row(first[2], columns),
    )


def _applied_row(row: Point3, columns: Sequence[Point3]) -> Point3:
    """Return one row of a product of turns: ``row`` times each of ``columns``."""
    return _dot(row, columns[0]), _dot(row, columns[1]), _dot(row, columns[2])


def _turning(start: Point3, end: Point3) -> _Matrix:
    """Return the turn that takes direction ``start`` to ``end``, both one long and not
    opposite, the shortest way round: a side face a solid lies on never faces straight up."""
    axis, cosine = _cross(start, end), _dot(start, end)
    x, y, z = axis
    factor = 1 / (1 + cosine)
    return (
        (1 - factor * (y * y + z * z), -z + factor * x * y, y + factor * x * z),
        (z + factor * x * y, 1 - factor * (x * x + z * z), -x + factor * y * z),
        (-y + factor * x * z, x + factor * y * z, 1 - factor * (x * x + y * y)),
    )
