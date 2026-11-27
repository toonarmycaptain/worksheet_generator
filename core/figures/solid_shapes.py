"""
Random solids for questions to show, by name, and random poses that draw them clearly.

Each pick is one choice from a pool built once, every solid in it drawn clearly by some pose.
Prisms and pyramids stand on triangles, squares, rectangles or regular polygons of 5 to 8 sides;
cylinders, cones and spheres come in a few sizes. A solid's candidate poses are grouped by
position: standing, tilted, lying, upside down, and standing or lying seen flat on; a prism or
pyramid seen turned is seen from either of two heights. A pick chooses a position with a clear
pose first, so every position a solid can take is as likely, then tries that position's poses in
a random order until one is clear, so only a few are worked out.
"""

import random
from functools import cache
from itertools import product

from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.lattice import Lattice
from core.figures.solid_views import Projection, Rest, ShownSolid, SolidPose, is_clear_view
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

TRIANGLE_BASES = (
    LatticePolygon(((2, 0), (2, 2), (0, 2)), Lattice.TRIANGLE),  # equal sides
    LatticePolygon(((3, 0), (3, 3), (0, 3)), Lattice.TRIANGLE),
    LatticePolygon(((0, 0), (2, 0), (0, 2))),  # a right angle, two equal sides
    LatticePolygon(((0, 0), (3, 0), (0, 2))),  # a right angle
    LatticePolygon(((0, 2), (2, 0), (4, 2))),  # two equal sides, wide
    LatticePolygon(((0, 3), (1, 0), (2, 3))),  # two equal sides, narrow
)
SQUARE_SIDES = (2, 3)
RECTANGLE_SIDES = ((1, 2), (1, 3), (2, 3), (2, 4), (3, 4))  # across and down a base
REGULAR_SIDES = (5, 6, 7, 8)
SIZES = (2, 3, 4)  # regular bases' sizes, and cylinders', cones' and spheres' diameters
HEIGHTS = (2, 3, 4, 5)  # prisms', pyramids', cylinders' and cones' heights
SPINS = tuple(range(0, 360, 15))  # a turned pose's spins, in degrees
QUARTER_SPINS = (0, 90, 180, 270)  # a flat-on pose's
TILT = 20  # degrees a tilted solid leans, either way
# Degrees a viewer looks down on a prism or pyramid seen turned: from higher, the back edges of
# some don't lie behind the front ones
ELEVATIONS = (20, 30)


def random_solid(name: SolidName) -> Solid:
    """Return a random solid called ``name``."""
    return random.choice(solids_named(name))


def random_solid_pose(solid: Solid) -> SolidPose:
    """Return a random clear pose for ``solid``: a random position it can take, then the first
    clear pose of that position's in a random order, as likely as any of its other clear ones."""
    group = random.choice(positions(solid))
    return next(
        pose for pose in random.sample(group, len(group)) if is_clear_view(ShownSolid(solid, pose))
    )


@cache
def solids_named(name: SolidName) -> tuple[Solid, ...]:
    """Return every solid in the pools called ``name`` that some pose draws clearly."""
    return tuple(solid for solid in _all_solids() if solid_name(solid) is name and positions(solid))


@cache
def positions(solid: Solid) -> tuple[tuple[SolidPose, ...], ...]:
    """Return the poses to try for ``solid``, grouped by position, leaving out any position
    whose poses draw it clearly in none."""
    return tuple(
        tuple(group)
        for group in _candidate_poses(solid)
        if any(is_clear_view(ShownSolid(solid, pose)) for pose in group)
    )


def clear_poses(solid: Solid) -> tuple[tuple[SolidPose, ...], ...]:
    """Return every pose that draws ``solid`` clearly, grouped by position, leaving out any
    position with none. It works out every candidate, so it's for checking, not picking."""
    return tuple(
        tuple(pose for pose in group if is_clear_view(ShownSolid(solid, pose)))
        for group in positions(solid)
    )


def _bases() -> list[Base]:
    """Return every base a prism or pyramid in the pools stands on."""
    return [
        *TRIANGLE_BASES,
        *(LatticePolygon(((0, 0), (side, 0), (side, side), (0, side))) for side in SQUARE_SIDES),
        *(
            LatticePolygon(((0, 0), (across, 0), (across, down), (0, down)))
            for across, down in RECTANGLE_SIDES
        ),
        *(RegularPolygon(sides, size) for sides, size in product(REGULAR_SIDES, SIZES)),
    ]


@cache
def _all_solids() -> tuple[Solid, ...]:
    """Return every solid in the pools: a prism on a square as tall as it's wide is a cube."""
    bases = _bases()
    return (
        *(Prism(base, height) for base, height in product(bases, HEIGHTS)),
        *(Pyramid(base, height) for base, height in product(bases, HEIGHTS)),
        *(Cylinder(diameter, height) for diameter, height in product(SIZES, HEIGHTS)),
        *(Cone(diameter, height) for diameter, height in product(SIZES, HEIGHTS)),
        *(Sphere(diameter) for diameter in SIZES),
    )


def _candidate_poses(solid: Solid) -> list[list[SolidPose]]:
    """Return the poses to try for ``solid``, grouped by position."""
    match solid:
        case Prism() | Pyramid():
            sides = range(solid.base.sides)
            turned = list(product(SPINS, ELEVATIONS))
            groups = [
                [
                    SolidPose(Rest.STANDING, 0, spin, elevation=elevation)
                    for spin, elevation in turned
                ],
                [
                    SolidPose(Rest.STANDING, 0, spin, lean, elevation=elevation)
                    for spin, elevation in turned
                    for lean in (-TILT, TILT)
                ],
                [
                    SolidPose(Rest.LYING, side, spin, elevation=elevation)
                    for side in sides
                    for spin, elevation in turned
                ],
                [
                    SolidPose(Rest.STANDING, 0, spin, 0, Projection.FLAT_ON)
                    for spin in QUARTER_SPINS
                ],
            ]
            if isinstance(solid, Prism):
                groups.append(
                    [
                        SolidPose(Rest.LYING, side, spin, 0, Projection.FLAT_ON)
                        for side in sides
                        for spin in QUARTER_SPINS
                    ]
                )
            return groups
        case Cylinder():
            lying = [SolidPose(Rest.LYING, 0, spin) for spin in SPINS]
            return [[SolidPose()], [SolidPose(lean=lean) for lean in (-TILT, TILT)], lying]
        case Cone():
            return [
                [SolidPose()],
                [SolidPose(Rest.UPSIDE_DOWN)],
                [SolidPose(lean=lean) for lean in (-TILT, TILT)],
                [SolidPose(Rest.LYING, 0, spin) for spin in SPINS],
            ]
        case Sphere():
            return [[SolidPose()]]
