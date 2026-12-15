"""
Tests for the coordinate grid drawing, on its own: the four-quadrant grid, the first-quadrant
grid with its titles, and what is plotted on them, among them the segments and rays with open or
closed ends that the domain and range sheet will plot, and points between gridlines.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/coordinate_plane_pdf_expecteds.txt``. To regenerate sections after an intended
change, uncomment the ``write_section`` lines in ``test_pdf_draws_the_expected_text`` or
``test_first_quadrant_pdf_draws_the_expected_text`` and run it.
"""

import re
from collections.abc import Callable
from io import BytesIO

import pytest
from reportlab.pdfgen.canvas import Canvas

from render.pdf.graphics.coordinate_plane import (
    Plane,
    draw_coordinate_plane,
    draw_first_quadrant,
    draw_line,
    draw_point,
    draw_ray,
    draw_segment,
    plane_height,
)
from tests.helpers import GOLDENS, pdf_text, read_sections

EXPECTED = GOLDENS / "coordinate_plane_pdf_expecteds.txt"


def _segments_and_rays(pdf: Canvas, plane: Plane) -> None:
    """A segment closed at both ends, one open at its end, a ray from an open end, and one from
    a closed end."""
    draw_segment(pdf, plane, (-4, -3), (-1, 2))
    draw_segment(pdf, plane, (0, -4), (3, -4), end_closed=False)
    draw_ray(pdf, plane, (1, 1), (2, 3), closed=False)
    draw_ray(pdf, plane, (-2, 4), (-4, 4))


def _line_and_points(pdf: Canvas, plane: Plane) -> None:
    """A line across the grid, and two points on it, one labelled."""
    draw_line(pdf, plane, 1, 2, 2)
    draw_point(pdf, plane, (2, 0), "(2, 0)", (1, 2))
    draw_point(pdf, plane, (-2, 2))


def _half_unit_points(pdf: Canvas, plane: Plane) -> None:
    """Three points of y = x + 1.5, each between two gridlines up the y-axis."""
    draw_point(pdf, plane, (0, 1.5))
    draw_point(pdf, plane, (1, 2.5))
    draw_point(pdf, plane, (2, 3.5))


def _line_and_points_through_origin(pdf: Canvas, plane: Plane) -> None:
    """The line y = 6x from the origin to the grid's top, and three points on it."""
    draw_line(pdf, plane, 6, -1, 0)
    draw_point(pdf, plane, (1, 6))
    draw_point(pdf, plane, (2, 12))
    draw_point(pdf, plane, (3, 18))


def _nothing(pdf: Canvas, plane: Plane) -> None:
    """A blank grid, for the student to plot on."""


@pytest.mark.parametrize(
    ("case_name", "largest_x", "largest_y", "step", "plot"),
    [
        ("segments_and_rays", 5, 5, 1, _segments_and_rays),
        ("line_and_points", 5, 3, 1, _line_and_points),
        # every second number fits at 20, counting by 2
        ("counting_by_2", 20, 10, 2, _line_and_points),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    largest_x: int,
    largest_y: int,
    step: int,
    plot: Callable[[Canvas, Plane], None],
) -> None:
    """The decoded PDF matches this case's section of ``coordinate_plane_pdf_expecteds.txt``."""
    out = BytesIO()
    pdf = Canvas(out)
    plane = draw_coordinate_plane(pdf, 100, 700, 200, largest_x, largest_y, step)
    plot(pdf, plane)
    pdf.save()

    actual = pdf_text(out.getvalue())

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("width", "largest_x", "largest_y", "height"),
    [(200, 10, 10, 200), (200, 10, 5, 100), (200, 20, 6, 60)],
)
def test_plane_height(width: float, largest_x: int, largest_y: int, height: float) -> None:
    """One square per unit both ways, so the height follows the y-range."""
    assert plane_height(width, largest_x, largest_y) == height


@pytest.mark.parametrize(
    (
        "left",
        "bottom",
        "x_unit",
        "y_unit",
        "smallest_x",
        "largest_x",
        "smallest_y",
        "largest_y",
        "point",
        "position",
    ),
    [
        # four quadrants, square cells: the origin is the grid's middle
        (100, 500, 10, 10, -10, 10, -5, 5, (0, 0), (200, 550)),
        (100, 500, 10, 10, -10, 10, -5, 5, (-10, -5), (100, 500)),
        (100, 500, 10, 10, -10, 10, -5, 5, (10, 5), (300, 600)),
        # first quadrant, cells 20 wide and 6 high: the origin is the bottom-left corner
        (120, 480, 20, 6, 0, 9, 0, 30, (0, 0), (120, 480)),
        (120, 480, 20, 6, 0, 9, 0, 30, (9, 30), (300, 660)),
        # half units fall halfway between gridlines
        (120, 480, 20, 6, 0, 9, 0, 30, (1.5, 2.5), (150, 495)),
    ],
)
def test_plane_puts_points_on_the_page(
    left: float,
    bottom: float,
    x_unit: float,
    y_unit: float,
    smallest_x: float,
    largest_x: float,
    smallest_y: float,
    largest_y: float,
    point: tuple[float, float],
    position: tuple[float, float],
) -> None:
    """``Plane.at`` moves each unit ``x_unit`` right and ``y_unit`` up from the smallest x and y."""
    plane = Plane(left, bottom, x_unit, y_unit, smallest_x, largest_x, smallest_y, largest_y)
    assert plane.at(*point) == position


@pytest.mark.parametrize(
    (
        "x_unit",
        "y_unit",
        "smallest_x",
        "largest_x",
        "smallest_y",
        "largest_y",
        "width",
        "height",
    ),
    [(10, 10, -10, 10, -5, 5, 200, 100), (20, 6, 0, 9, 0, 30, 180, 180)],
)
def test_plane_width_and_height_are_each_range_times_its_unit(
    x_unit: float,
    y_unit: float,
    smallest_x: float,
    largest_x: float,
    smallest_y: float,
    largest_y: float,
    width: float,
    height: float,
) -> None:
    """``width`` and ``height`` are each axis's range times its own unit."""
    plane = Plane(100, 500, x_unit, y_unit, smallest_x, largest_x, smallest_y, largest_y)
    assert (plane.width, plane.height) == (width, height)


@pytest.mark.parametrize(
    ("case_name", "x_step", "x_lines", "y_step", "y_lines", "title", "x_title", "y_title", "plot"),
    [
        ("first_quadrant_half_units", 1, 10, 1, 10, None, None, None, _half_unit_points),
        # rectangular cells, 9 across and 5 up, every title
        (
            "first_quadrant_titles_unequal_counts",
            1,
            9,
            6,
            5,
            "Toys Built by Worker",
            "Hours Worked",
            "Toys Built",
            _line_and_points_through_origin,
        ),
        # axis titles without a graph title, both axes by 2
        ("first_quadrant_axis_titles_by_2", 2, 5, 2, 9, None, "Days", "Plants", _nothing),
        # numbers too close at every gridline go to every second or fifth; the title shrinks
        (
            "first_quadrant_thinned_numbers",
            6,
            20,
            5,
            30,
            "Number of Visitors to the City Museum Gift Shop Each Day",
            "Day",
            None,
            _nothing,
        ),
        ("first_quadrant_blank", 1, 12, 1, 12, None, None, None, _nothing),
    ],
)
def test_first_quadrant_pdf_draws_the_expected_text(
    case_name: str,
    x_step: int,
    x_lines: int,
    y_step: int,
    y_lines: int,
    title: str | None,
    x_title: str | None,
    y_title: str | None,
    plot: Callable[[Canvas, Plane], None],
) -> None:
    """
    The decoded PDF of a first-quadrant grid in a 220 by 220 box, with what ``plot`` draws on
    it, matches this case's section of ``coordinate_plane_pdf_expecteds.txt``.
    """
    out = BytesIO()
    pdf = Canvas(out)
    plane = draw_first_quadrant(
        pdf,
        100,
        700,
        220,
        220,
        x_step,
        x_lines,
        y_step,
        y_lines,
        title=title,
        x_title=x_title,
        y_title=y_title,
    )
    plot(pdf, plane)
    pdf.save()

    actual = pdf_text(out.getvalue())

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)


@pytest.mark.parametrize(
    ("x_lines", "texts"),
    [
        (10, "x y 1 2 3 4 5 6 7 8 9 10 1 2 0"),
        (30, "x y 2 4 6 8 10 12 14 16 18 20 22 24 26 28 30 1 2 0"),
        (60, "x y 5 10 15 20 25 30 35 40 45 50 55 60 1 2 0"),
        # every tenth is still too close, and stays the last resort
        (
            200,
            "x y 10 20 30 40 50 60 70 80 90 100 110 120 130 140 150 160 170 180 190 200 1 2 0",
        ),
    ],
)
def test_first_quadrant_numbers_every_gridline_or_every_second_fifth_or_tenth(
    x_lines: int, texts: str
) -> None:
    """
    In a 220 by 220 box with y by 1 to 2, the text drawn, in order (the axis letters, the
    x-axis's numbers, the y-axis's, then the corner's 0), numbers the x-axis at the first
    interval whose numbers don't touch.
    """
    out = BytesIO()
    pdf = Canvas(out)
    draw_first_quadrant(pdf, 100, 700, 220, 220, 1, x_lines, 1, 2)
    pdf.save()

    assert " ".join(re.findall(r"\(([^()]*)\) Tj", pdf_text(out.getvalue()))) == texts


@pytest.mark.parametrize(
    ("a", "b", "c"),
    [
        (0, 1, 12),  # y = 12, above the grid
        (1, 0, -3),  # x = -3, left of it
        (1, 1, -5),  # x + y = -5, below and left of the corner
    ],
)
def test_draw_line_draws_nothing_when_the_line_misses_the_grid(a: int, b: int, c: int) -> None:
    """On a 0 to 10 grid both ways, the PDF has no page content: no line, no arrowheads."""
    out = BytesIO()
    pdf = Canvas(out)
    draw_line(pdf, Plane(100, 500, 20, 20, 0, 10, 0, 10), a, b, c)
    pdf.save()

    assert pdf_text(out.getvalue()) == "title: untitled\nmedia boxes: "


@pytest.mark.parametrize(
    ("x_step", "x_lines", "y_step", "y_lines", "largest_x", "largest_y"),
    [(1, 10, 1, 10, 10, 10), (1, 9, 6, 5, 9, 30), (2, 5, 2, 9, 10, 18)],
)
def test_first_quadrant_runs_from_0_to_the_step_times_the_gridlines_on_each_axis(
    x_step: int, x_lines: int, y_step: int, y_lines: int, largest_x: int, largest_y: int
) -> None:
    """The returned ``Plane`` starts both axes at 0 and ends each at its step times its lines."""
    plane = draw_first_quadrant(
        Canvas(BytesIO()), 100, 700, 220, 220, x_step, x_lines, y_step, y_lines
    )
    assert (plane.smallest_x, plane.largest_x, plane.smallest_y, plane.largest_y) == (
        0,
        largest_x,
        0,
        largest_y,
    )


@pytest.mark.parametrize(
    ("x_step", "x_lines", "y_step", "y_lines", "title", "right", "top"),
    [
        # the box's right edge, 320, less the x-axis's overhang, the gap and half the letter x
        (1, 10, 1, 10, None, 305, 692),
        (1, 9, 6, 5, None, 305, 692),
        (6, 20, 5, 30, None, 305, 692),
        # a title takes its size, its descent and a gap off the top
        (1, 9, 6, 5, "Toys Built by Worker", 305, 675.5),
    ],
)
def test_first_quadrant_grid_ends_at_the_same_right_and_top_whatever_it_counts(
    x_step: int,
    x_lines: int,
    y_step: int,
    y_lines: int,
    title: str | None,
    right: float,
    top: float,
) -> None:
    """
    In a box from (100, 700) 220 wide, the grid's right edge and top, page positions, depend on
    the box and the title only, so equal boxes give equal grids whatever the axes count.
    """
    plane = draw_first_quadrant(
        Canvas(BytesIO()), 100, 700, 220, 220, x_step, x_lines, y_step, y_lines, title=title
    )
    assert plane.at(plane.largest_x, plane.largest_y) == pytest.approx((right, top))
