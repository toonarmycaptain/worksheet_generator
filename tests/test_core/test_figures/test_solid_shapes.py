"""Tests for the pools of random solids and their random clear poses."""

import pytest

from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.solid_shapes import (
    clear_poses,
    positions,
    random_solid,
    random_solid_pose,
    solids_named,
)
from core.figures.solid_views import Rest, SolidPose
from core.figures.solids import Cone, Cylinder, Prism, Pyramid, Solid, SolidName, Sphere, solid_name
from tests.helpers import LAST, choice_indexes, choice_returns, sample_first

CUBE = Prism(LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2))), 2)


@pytest.mark.parametrize(
    ("name", "count"),
    [
        (SolidName.CUBE, 2),
        (SolidName.TRIANGULAR_PRISM, 24),
        (SolidName.RECTANGULAR_PRISM, 26),
        (SolidName.PENTAGONAL_PRISM, 12),
        (SolidName.HEXAGONAL_PRISM, 12),
        (SolidName.HEPTAGONAL_PRISM, 12),
        (SolidName.OCTAGONAL_PRISM, 12),
        (SolidName.TRIANGULAR_PYRAMID, 24),
        (SolidName.SQUARE_PYRAMID, 8),
        (SolidName.RECTANGULAR_PYRAMID, 20),
        (SolidName.PENTAGONAL_PYRAMID, 12),
        (SolidName.HEXAGONAL_PYRAMID, 12),
        (SolidName.HEPTAGONAL_PYRAMID, 12),
        (SolidName.OCTAGONAL_PYRAMID, 12),
        (SolidName.CYLINDER, 12),
        (SolidName.CONE, 12),
        (SolidName.SPHERE, 3),
    ],
)
def test_solids_named(name: SolidName, count: int) -> None:
    """Each pool holds every solid with its name that some pose draws clearly."""
    pool = solids_named(name)
    assert len(pool) == count
    assert all(solid_name(solid) is name and positions(solid) for solid in pool)


@pytest.mark.parametrize(
    ("solid", "sizes", "clear_sizes"),
    [
        (Sphere(2), [1], [1]),
        # standing, upside down, tilted, lying at 24 spins
        (Cone(2, 3), [1, 1, 2, 24], [1, 1, 2, 17]),
        # standing, tilted, lying at 24 spins
        (Cylinder(2, 3), [1, 2, 24], [1, 2, 16]),
        # standing, tilted and lying seen turned, from 2 heights at 24 spins; standing and lying
        # seen flat on at 4 spins
        (CUBE, [48, 96, 192, 4, 16], [32, 64, 112, 4, 16]),
        # standing and lying seen turned; tilted and flat on, none clear, left out
        (Pyramid(RegularPolygon(8, 4), 2), [48, 384], [24, 104]),
    ],
)
def test_positions_and_clear_poses(solid: Solid, sizes: list[int], clear_sizes: list[int]) -> None:
    """A solid's poses are grouped by position, keeping each position some pose draws
    clearly."""
    assert [len(group) for group in positions(solid)] == sizes
    assert [len(group) for group in clear_poses(solid)] == clear_sizes


def test_random_solid(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random solid is one choice from the pool with its name."""
    offered = choice_returns(monkeypatch, [LAST])
    assert random_solid(SolidName.CUBE) == solids_named(SolidName.CUBE)[-1]
    assert offered == [solids_named(SolidName.CUBE)]


def test_random_solid_pose(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random pose is a random position, then the first of its poses, in a random order, that
    draws the solid clearly: lying at spins 0 and 15, a cylinder points nearly at the viewer."""
    offered = choice_indexes(monkeypatch, [2])
    sample_first(monkeypatch)
    assert random_solid_pose(Cylinder(2, 3)) == SolidPose(Rest.LYING, 0, 30)
    assert offered == [positions(Cylinder(2, 3))]
