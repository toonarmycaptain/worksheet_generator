"""
Tests for the solids' drawings: lines seen drawn solid, hidden ones dashed and thinner.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/solids_pdf_expecteds.txt``. To regenerate sections after an intended change,
uncomment the ``write_section`` lines in the test and run it.
"""

from io import BytesIO

import pytest
from reportlab.pdfgen.canvas import Canvas

from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.solid_views import Projection, Rest, ShownSolid, SolidPose
from core.figures.solids import Cone, Cylinder, Prism, Pyramid, Sphere
from render.pdf.graphics.solids import draw_solid, solid_size
from tests.helpers import GOLDENS, pdf_text, read_sections

EXPECTED = GOLDENS / "solids_pdf_expecteds.txt"
CUBE = Prism(LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2))), 2)


@pytest.mark.parametrize(
    ("case_name", "shown", "step"),
    [
        ("cube_flat_on", ShownSolid(CUBE, SolidPose(projection=Projection.FLAT_ON)), 30),
        (
            "hexagonal_prism_lying",
            ShownSolid(Prism(RegularPolygon(6, 3), 4), SolidPose(Rest.LYING, 1, 30)),
            20,
        ),
        (
            "square_pyramid_upside_down",
            ShownSolid(
                Pyramid(LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2))), 3),
                SolidPose(Rest.UPSIDE_DOWN, spin=30),
            ),
            25,
        ),
        ("cone_lying", ShownSolid(Cone(2, 3), SolidPose(Rest.LYING, 0, 60)), 25),
        ("sphere", ShownSolid(Sphere(3)), 20),
    ],
)
def test_draw_solid(case_name: str, shown: ShownSolid, step: float) -> None:
    """Each drawing matches its golden."""
    out = BytesIO()
    pdf = Canvas(out)
    draw_solid(pdf, 50, 700, shown, step)
    pdf.save()
    actual = pdf_text(out.getvalue())
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("shown", "step", "size"),
    [
        # 2 across, and half of 2 going back at 45 degrees
        (ShownSolid(CUBE, SolidPose(projection=Projection.FLAT_ON)), 10, (27.07, 27.07)),
        (ShownSolid(Sphere(2)), 10, (19.99, 19.99)),
        # 3 tall, seen from 20 degrees up, and its circles' depth
        (ShownSolid(Cylinder(2, 3)), 1, (2.0, 3.5)),
        (ShownSolid(Cone(2, 3), SolidPose(Rest.UPSIDE_DOWN)), 10, (19.99, 31.61)),
    ],
)
def test_solid_size(shown: ShownSolid, step: float, size: tuple[float, float]) -> None:
    """A solid's size is the box round its lines, at the scale given."""
    assert solid_size(shown, step) == pytest.approx(size, abs=0.01)
