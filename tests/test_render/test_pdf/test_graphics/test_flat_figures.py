"""
Tests for the flat figures' drawings: figures alone, in a box and in a row, solids and real
objects among them, cut figures with their numbers, and dot grids.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/flat_figures_pdf_expecteds.txt``. To regenerate sections after an intended change,
uncomment the ``write_section`` lines in the test and run it.
"""

from collections.abc import Callable
from io import BytesIO

import pytest
from reportlab.pdfgen.canvas import Canvas

from core.drawn_objects import DrawnObject
from core.figures.cuts import TRIANGLE_IN_SEVEN
from core.figures.flat import (
    Curve,
    CurvedShape,
    DotGrid,
    LatticePolygon,
    Pose,
    RegularPolygon,
    ShownFigure,
)
from core.figures.lattice import Lattice
from core.figures.real_objects import ShownObject
from core.figures.solid_views import Rest, ShownSolid, SolidPose
from core.figures.solids import Cylinder, Prism, Sphere
from render.pdf.graphics.flat_figures import (
    ROW_LABEL_ROOM,
    dot_grid_size,
    draw_dot_grid,
    draw_figure,
    draw_figure_in_box,
    draw_figures_in_a_row,
    figure_size,
    row_height,
)
from tests.helpers import GOLDENS, pdf_text, read_sections

EXPECTED = GOLDENS / "flat_figures_pdf_expecteds.txt"
L_SHAPE = LatticePolygon(((0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (0, 2)))
HEXAGON = LatticePolygon(((1, 0), (2, 0), (2, 1), (1, 2), (0, 2), (0, 1)), Lattice.TRIANGLE)
KITE = LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1)))
SQUARE = LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2)))


def _drawn(draw: Callable[[Canvas], None]) -> str:
    """Return the decoded PDF of one page with ``draw`` drawn on it."""
    out = BytesIO()
    pdf = Canvas(out)
    draw(pdf)
    pdf.save()
    return pdf_text(out.getvalue())


@pytest.mark.parametrize(
    ("case_name", "draw"),
    [
        (
            "l_shape_mirrored_and_turned",
            lambda pdf: draw_figure(pdf, 50, 700, ShownFigure(L_SHAPE, Pose(90, True)), 20),
        ),
        (
            "triangle_lattice_hexagon_in_a_box",
            lambda pdf: draw_figure_in_box(pdf, 50, 700, ShownFigure(HEXAGON), 120, 80),
        ),
        (
            "regular_pentagon_turned_in_a_box",
            lambda pdf: draw_figure_in_box(
                pdf, 50, 700, ShownFigure(RegularPolygon(5), Pose(180)), 100, 100
            ),
        ),
        (
            "curved_shapes_in_a_labelled_row",
            lambda pdf: draw_figures_in_a_row(
                pdf,
                50,
                700,
                476,
                60,
                [ShownFigure(CurvedShape(curve)) for curve in Curve],
                [curve.value for curve in Curve],
            ),
        ),
        # small figures, drawn no larger than 18 points a step, sizes kept against each other
        (
            "small_figures_in_a_row",
            lambda pdf: draw_figures_in_a_row(
                pdf,
                50,
                700,
                300,
                100,
                [ShownFigure(L_SHAPE), ShownFigure(RegularPolygon(8, 2), Pose(45))],
            ),
        ),
        (
            "triangle_in_seven_mirrored",
            lambda pdf: draw_figure_in_box(
                pdf, 50, 700, ShownFigure(TRIANGLE_IN_SEVEN, Pose(0, True)), 200, 160
            ),
        ),
        (
            "cube_drawn_as_a_figure",
            lambda pdf: draw_figure(
                pdf, 50, 700, ShownSolid(Prism(SQUARE, 2), SolidPose(spin=30)), 20
            ),
        ),
        (
            "cylinder_lying_in_a_box",
            lambda pdf: draw_figure_in_box(
                pdf, 50, 700, ShownSolid(Cylinder(2, 4), SolidPose(Rest.LYING, 0, 60)), 120, 80
            ),
        ),
        # a cube beside a square with the same sides is as wide as it
        (
            "solids_and_figures_in_a_row",
            lambda pdf: draw_figures_in_a_row(
                pdf,
                50,
                700,
                476,
                80,
                [
                    ShownFigure(SQUARE),
                    ShownSolid(Prism(SQUARE, 2), SolidPose(spin=30)),
                    ShownFigure(CurvedShape(Curve.CIRCLE, 2)),
                    ShownSolid(Sphere(2)),
                ],
                ["square", "cube", "circle", "sphere"],
            ),
        ),
        (
            "can_drawn_as_a_figure",
            lambda pdf: draw_figure(pdf, 50, 700, ShownObject(DrawnObject.CAN), 20),
        ),
        # a can beside a cylinder its size, and a drum, drawn by its own picture
        (
            "objects_and_solids_in_a_row",
            lambda pdf: draw_figures_in_a_row(
                pdf,
                50,
                700,
                476,
                80,
                [
                    ShownObject(DrawnObject.CAN),
                    ShownSolid(Cylinder(4, 5)),
                    ShownObject(DrawnObject.DRUM),
                ],
                ["can", "cylinder", "drum"],
            ),
        ),
        ("dot_grid", lambda pdf: draw_dot_grid(pdf, 50, 700, DotGrid(3, 2), 20)),
        ("dot_grid_with_a_kite", lambda pdf: draw_dot_grid(pdf, 50, 700, DotGrid(drawn=KITE), 20)),
    ],
)
def test_drawings(case_name: str, draw: Callable[[Canvas], None]) -> None:
    """Each drawing matches its golden."""
    actual = _drawn(draw)
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("shown", "step", "size"),
    [
        (ShownFigure(L_SHAPE), 10, (20, 20)),
        (ShownFigure(LatticePolygon(((0, 0), (3, 0), (3, 1), (0, 1))), Pose(90)), 10, (10, 30)),
        (ShownFigure(CurvedShape(Curve.OVAL, 2)), 10, (20, 12)),
        (ShownFigure(CurvedShape(Curve.HALF_CIRCLE, 4)), 1, (4, 2)),
        (ShownSolid(Sphere(2)), 10, (19.99, 19.99)),
        (ShownObject(DrawnObject.DRUM), 10, (50, 50)),
    ],
)
def test_figure_size(
    shown: ShownFigure | ShownSolid | ShownObject, step: float, size: tuple[float, float]
) -> None:
    """A figure's size is its box in its pose, at the scale given."""
    assert figure_size(shown, step) == pytest.approx(size, abs=0.01)


@pytest.mark.parametrize(("labelled", "height"), [(False, 60), (True, 60 + ROW_LABEL_ROOM)])
def test_row_height(labelled: bool, height: float) -> None:
    """A row's labels go under its figures."""
    assert row_height(60, labelled) == height


def test_dot_grid_size() -> None:
    """A dot grid is measured from its first dot's middle to its last's."""
    assert dot_grid_size(DotGrid(6, 4), 20) == (100, 60)
