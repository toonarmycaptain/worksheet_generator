"""
Tests for the real objects' drawings: bodies filled white with their edges, details thinner,
parts filled and outlined, dark marks filled, and the objects drawn by their own pictures.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/real_objects_pdf_expecteds.txt``. To regenerate sections after an intended change,
uncomment the ``write_section`` lines in the test and run it.
"""

from io import BytesIO

import pytest
from reportlab.pdfgen.canvas import Canvas

from core.drawn_objects import DrawnObject
from core.figures.real_objects import ShownObject
from core.figures.solid_views import Projection, Rest, SolidPose
from render.pdf.graphics.real_objects import draw_real_object, real_object_size
from tests.helpers import GOLDENS, pdf_text, read_sections

EXPECTED = GOLDENS / "real_objects_pdf_expecteds.txt"


@pytest.mark.parametrize(
    ("case_name", "shown", "step"),
    [
        (
            "cereal_box_lying",
            ShownObject(DrawnObject.CEREAL_BOX, SolidPose(Rest.LYING, 0, 30)),
            15,
        ),
        # its foot, stem and dark arm behind it
        ("globe", ShownObject(DrawnObject.GLOBE), 15),
        (
            "number_cube_flat_on",
            ShownObject(DrawnObject.NUMBER_CUBE, SolidPose(spin=90, projection=Projection.FLAT_ON)),
            20,
        ),
        ("juice_box", ShownObject(DrawnObject.JUICE_BOX, SolidPose(spin=120)), 15),
        (
            "ice_cream_cone_leaning",
            ShownObject(DrawnObject.ICE_CREAM_CONE, SolidPose(Rest.UPSIDE_DOWN, lean=20)),
            15,
        ),
        # drawn by its own picture, in a square
        ("drum", ShownObject(DrawnObject.DRUM), 10),
    ],
)
def test_draw_real_object(case_name: str, shown: ShownObject, step: float) -> None:
    """Each drawing matches its golden."""
    out = BytesIO()
    pdf = Canvas(out)
    draw_real_object(pdf, 50, 700, shown, step)
    pdf.save()
    actual = pdf_text(out.getvalue())
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("shown", "step", "size"),
    [
        # drawn by its own picture: 5 steps square
        (ShownObject(DrawnObject.DRUM), 10, (50, 50)),
        (ShownObject(DrawnObject.MARBLE), 10, (20, 20)),
        # its straw makes it taller
        (ShownObject(DrawnObject.JUICE_BOX, SolidPose(spin=30)), 10, (35.98, 59.48)),
        (ShownObject(DrawnObject.CAN, SolidPose(Rest.LYING, 0, 40)), 10, (62.76, 51.7)),
    ],
)
def test_real_object_size(shown: ShownObject, step: float, size: tuple[float, float]) -> None:
    """An object's size is the box round its paths, parts too, at the scale given."""
    assert real_object_size(shown, step) == pytest.approx(size, abs=0.01)
