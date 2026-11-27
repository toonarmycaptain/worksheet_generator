"""
Flat figures, as plain functions over a canvas: polygons, regular polygons and curved shapes,
alone or in a row, figures cut into numbered sections, and dot grids, each drawn from its
description in ``core.figures`` and turned as its pose says.

A figure is measured in lattice steps and drawn at a scale in points per step, so figures in a
row keep their sizes against each other. Curved edges are drawn as many short straight lines. A
box or a row can hold solids too, drawn by ``solids``, and real objects, drawn by
``real_objects``.
"""

from collections.abc import Sequence
from math import atan2, cos, degrees, pi, radians, sin

from reportlab.lib.colors import white
from reportlab.pdfgen.canvas import Canvas

from core.figures.flat import (
    Curve,
    CurvedShape,
    CutFigure,
    DotGrid,
    LatticePolygon,
    RegularPolygon,
    ShownFigure,
    regular_corners,
)
from core.figures.lattice import on_page
from core.figures.real_objects import ShownObject
from core.figures.solid_views import ShownSolid
from render.pdf.graphics.common import OUTLINE_COLOUR, Point, draw_polygon
from render.pdf.graphics.real_objects import draw_real_object, real_object_size
from render.pdf.graphics.solids import draw_solid, solid_size
from render.pdf.page import FONT

FIGURE_LINE_WIDTH = 1.2
CURVE_POINTS = 96  # the straight lines round a curved shape's whole edge
MOST_STEP = 18  # the most points a lattice step is drawn, so a small figure isn't drawn huge
SECTION_NUMBER_SIZE = 11
ROW_LABEL_SIZE = 11  # a label under a figure in a row, "Figure V"
ROW_LABEL_ROOM = 18  # from the bottom of a figure's room down to the bottom of its label
ROW_GAP = 16  # between two figures' shares of a row
DOT_RADIUS = 1.8
DOT_GRID_LINE_WIDTH = 1.5

OVAL_HEIGHT = 0.6  # as a share of its width
BEAN_HEIGHT = 0.7  # as a share of its width, the highest of its points
# A bean's edge passes through these, across and up a box 1 wide, in order round it, the dent
# in its top
BEAN_POINTS = (
    (0.02, 0.38),
    (0.12, 0.1),
    (0.42, 0.0),
    (0.78, 0.06),
    (0.98, 0.3),
    (0.92, 0.6),
    (0.7, 0.7),
    (0.5, 0.56),
    (0.3, 0.68),
    (0.1, 0.64),
)
CRESCENT_INNER_CENTRE = 0.35  # the inner curve's centre, right of the outer's, in outer radii
CRESCENT_INNER_RADIUS = 0.9  # in outer radii
ARC_BAND_INNER_RADIUS = 0.55  # in outer radii


def figure_size(shown: ShownFigure | ShownSolid | ShownObject, step: float) -> tuple[float, float]:
    """Return how wide and high ``shown``, a flat figure, a solid or a real object, is drawn,
    in its pose, at ``step`` points per lattice step."""
    if isinstance(shown, ShownSolid):
        return solid_size(shown, step)
    if isinstance(shown, ShownObject):
        return real_object_size(shown, step)
    (left, bottom), (right, top) = _box(_outlines(shown)[0])
    return (right - left) * step, (top - bottom) * step


def draw_figure(
    pdf: Canvas,
    x: float,
    top: float,
    shown: ShownFigure | ShownSolid | ShownObject,
    step: float,
) -> None:
    """
    Draw ``shown``, a flat figure, a solid or a real object, in its pose, with the top-left
    corner of the box round it at (``x``, ``top``), at ``step`` points per lattice step: a cut
    figure's sections each with its number in its middle.
    """
    if isinstance(shown, ShownSolid):
        draw_solid(pdf, x, top, shown, step)
        return
    if isinstance(shown, ShownObject):
        draw_real_object(pdf, x, top, shown, step)
        return
    outlines = _outlines(shown)
    (left, _), (_, upper) = _box(outlines[0])

    def placed(point: Point) -> Point:
        return x + (point[0] - left) * step, top - (upper - point[1]) * step

    pdf.saveState()
    pdf.setLineWidth(FIGURE_LINE_WIDTH)
    pdf.setLineJoin(1)
    pdf.setStrokeColor(OUTLINE_COLOUR)
    pdf.setFillColor(white)
    for outline in outlines:
        draw_polygon(pdf, [placed(point) for point in outline])
    if isinstance(shown.figure, CutFigure):
        pdf.setFillColor("black")
        pdf.setFont(FONT, SECTION_NUMBER_SIZE)
        for number, section in enumerate(outlines[1:], start=1):
            middle_x, middle_y = placed(_middle(section))
            pdf.drawCentredString(middle_x, middle_y - SECTION_NUMBER_SIZE * 0.35, str(number))
    pdf.restoreState()


def draw_figure_in_box(
    pdf: Canvas,
    x: float,
    top: float,
    shown: ShownFigure | ShownSolid | ShownObject,
    width: float,
    height: float,
) -> None:
    """Draw ``shown``, a flat figure, a solid or a real object, as large as fits in a box
    ``width`` by ``height`` with its top-left corner at (``x``, ``top``), in its middle."""
    unit_width, unit_height = figure_size(shown, 1)
    step = min(width / unit_width, height / unit_height)
    drawn_width, drawn_height = unit_width * step, unit_height * step
    draw_figure(pdf, x + (width - drawn_width) / 2, top - (height - drawn_height) / 2, shown, step)


def row_height(height: float, labelled: bool) -> float:
    """Return how high ``draw_figures_in_a_row`` draws figures ``height`` high, with or without
    labels under them."""
    return height + (ROW_LABEL_ROOM if labelled else 0)


def draw_figures_in_a_row(
    pdf: Canvas,
    x: float,
    top: float,
    width: float,
    height: float,
    figures: Sequence[ShownFigure | ShownSolid | ShownObject],
    labels: Sequence[str] | None = None,
) -> None:
    """
    Draw ``figures``, flat figures, solids or real objects, side by side, with the top-left
    corner at (``x``, ``top``), ``width`` wide and ``row_height(height, labels is not None)``
    high: each in the middle of an equal share of the width, ``height`` high, with a gap
    between, and its label, if any, centred under its share. Every figure is drawn at the same
    scale, as large as lets each fit its share, up to ``MOST_STEP`` points a step, so a larger
    figure looks larger.
    """
    count = len(figures)
    share = (width - (count - 1) * ROW_GAP) / count
    sizes = [figure_size(shown, 1) for shown in figures]
    step = min(
        MOST_STEP,
        *(share / unit_width for unit_width, _ in sizes),
        *(height / unit_height for _, unit_height in sizes),
    )
    for index, (shown, (unit_width, unit_height)) in enumerate(zip(figures, sizes, strict=True)):
        left = x + index * (share + ROW_GAP)
        drawn_width, drawn_height = unit_width * step, unit_height * step
        draw_figure(
            pdf, left + (share - drawn_width) / 2, top - (height - drawn_height) / 2, shown, step
        )
        if labels is not None:
            pdf.saveState()
            pdf.setFillColor("black")
            pdf.setFont(FONT, ROW_LABEL_SIZE)
            pdf.drawCentredString(
                left + share / 2, top - height - ROW_LABEL_ROOM + 4, labels[index]
            )
            pdf.restoreState()


def dot_grid_size(grid: DotGrid, spacing: float) -> tuple[float, float]:
    """Return how wide and high ``draw_dot_grid`` draws ``grid``, its dots ``spacing`` points
    apart, from the first dot's middle to the last's."""
    return (grid.columns - 1) * spacing, (grid.rows - 1) * spacing


def draw_dot_grid(pdf: Canvas, x: float, top: float, grid: DotGrid, spacing: float) -> None:
    """Draw ``grid`` with its top-left dot's middle at (``x``, ``top``), its dots ``spacing``
    points apart, and its drawn polygon, if any, through its dots."""
    pdf.saveState()
    pdf.setFillColor(OUTLINE_COLOUR)
    for column in range(grid.columns):
        for row in range(grid.rows):
            pdf.circle(x + column * spacing, top - row * spacing, DOT_RADIUS, stroke=0, fill=1)
    if grid.drawn is not None:
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(DOT_GRID_LINE_WIDTH)
        pdf.setLineJoin(1)
        corners = [
            (x + float(across) * spacing, top - float(down) * spacing)
            for across, down in grid.drawn.corners
        ]
        path = pdf.beginPath()
        path.moveTo(*corners[0])
        for corner in corners[1:]:
            path.lineTo(*corner)
        path.close()
        pdf.drawPath(path, stroke=1, fill=0)
    pdf.restoreState()


def _outlines(shown: ShownFigure) -> list[list[Point]]:
    """
    Return the closed outlines ``shown`` is drawn as, in its pose, in lattice steps across and
    up: the figure's edge, then a cut figure's sections in order.
    """
    figure, pose = shown.figure, shown.pose
    match figure:
        case CutFigure():
            lattice = figure.outline.lattice
            unposed = [
                [_upwards(on_page(corner, lattice)) for corner in corners]
                for corners in (figure.outline.corners, *figure.sections)
            ]
        case LatticePolygon():
            unposed = [[_upwards(on_page(corner, figure.lattice)) for corner in figure.corners]]
        case RegularPolygon():
            unposed = [regular_corners(figure)]
        case CurvedShape():
            unposed = [_curved_shape(figure)]
    turn = radians(pose.turn)
    return [
        [
            (
                (-x if pose.mirrored else x) * cos(turn) - y * sin(turn),
                (-x if pose.mirrored else x) * sin(turn) + y * cos(turn),
            )
            for x, y in outline
        ]
        for outline in unposed
    ]


def _upwards(point: Point) -> Point:
    """Return a point measured across and down as across and up."""
    return point[0], -point[1]


def _box(points: Sequence[Point]) -> tuple[Point, Point]:
    """Return the bottom-left and top-right corners of the box round ``points``."""
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return (min(xs), min(ys)), (max(xs), max(ys))


def _middle(points: Sequence[Point]) -> Point:
    """Return the middle of the area inside ``points``, a polygon with no dents."""
    twice_area = middle_x = middle_y = 0.0
    for (x, y), (next_x, next_y) in zip(points, (*points[1:], points[0]), strict=True):
        step = x * next_y - next_x * y
        twice_area += step
        middle_x += (x + next_x) * step
        middle_y += (y + next_y) * step
    return middle_x / (3 * twice_area), middle_y / (3 * twice_area)


def _arc(centre: Point, radius: float, start: float, end: float, count: int) -> list[Point]:
    """Return ``count`` points along a circle's edge from angle ``start`` to ``end``, in
    degrees anticlockwise from 3 o'clock, both ends included."""
    return [
        (
            centre[0] + radius * cos(radians(start + (end - start) * index / (count - 1))),
            centre[1] + radius * sin(radians(start + (end - start) * index / (count - 1))),
        )
        for index in range(count)
    ]


def _curved_shape(shape: CurvedShape) -> list[Point]:
    """Return points round a curved shape's edge, close enough together to look curved, as wide
    as its size: a crescent as high as it, the circle its outer curve is part of that wide."""
    radius, count = shape.size / 2, CURVE_POINTS
    match shape.curve:
        case Curve.CIRCLE | Curve.OVAL:
            squash = OVAL_HEIGHT if shape.curve is Curve.OVAL else 1
            return [
                (
                    radius * cos(2 * pi * index / count),
                    squash * radius * sin(2 * pi * index / count),
                )
                for index in range(count)
            ]
        case Curve.HALF_CIRCLE:
            return _arc((0, 0), radius, 0, 180, count)
        case Curve.ARC_BAND:
            inner = ARC_BAND_INNER_RADIUS * radius
            return [
                *_arc((0, 0), radius, 0, 180, count // 2),
                *_arc((0, 0), inner, 180, 0, count // 2),
            ]
        case Curve.CRESCENT:
            return _crescent(radius)
        case Curve.BEAN:
            return [
                (shape.size * (x - 0.5), shape.size * (y - BEAN_HEIGHT / 2))
                for x, y in _smooth(BEAN_POINTS, count)
            ]


def _crescent(radius: float) -> list[Point]:
    """Return points round a crescent opening to the right, ``radius`` the outer curve's: the
    outer curve from its top point round the left to its bottom one, then the inner curve
    back."""
    offset, inner = CRESCENT_INNER_CENTRE * radius, CRESCENT_INNER_RADIUS * radius
    # where the curves meet: across from the outer curve's centre, then up or down
    meet_x = (radius**2 - inner**2 + offset**2) / (2 * offset)
    meet_y = (radius**2 - meet_x**2) ** 0.5
    outer_angle = _degrees(meet_x, meet_y)
    inner_angle = _degrees(meet_x - offset, meet_y)
    count = CURVE_POINTS // 2
    return [
        *_arc((0, 0), radius, outer_angle, 360 - outer_angle, count),
        *_arc((offset, 0), inner, 360 - inner_angle, inner_angle, count)[1:-1],
    ]


def _degrees(x: float, y: float) -> float:
    """Return the direction of (``x``, ``y``) from (0, 0), in degrees anticlockwise from 3
    o'clock, 0 to 360."""
    return degrees(atan2(y, x)) % 360


def _smooth(points: Sequence[Point], count: int) -> list[Point]:
    """Return about ``count`` points along a smooth closed curve through ``points``, in order:
    each stretch between two of them bends towards the points either side."""
    total = len(points)
    per_stretch = max(1, count // total)
    curve = []
    for index in range(total):
        before, start = points[index - 1], points[index]
        end, after = points[(index + 1) % total], points[(index + 2) % total]
        for step in range(per_stretch):
            t = step / per_stretch
            curve.append(
                (
                    _bend(before[0], start[0], end[0], after[0], t),
                    _bend(before[1], start[1], end[1], after[1], t),
                )
            )
    return curve


def _bend(before: float, start: float, end: float, after: float, t: float) -> float:
    """Return how far along one axis a smooth curve is, ``t`` of the way from ``start`` to
    ``end``, bending towards ``before`` and ``after``."""
    return 0.5 * (
        2 * start
        + (end - before) * t
        + (2 * before - 5 * start + 4 * end - after) * t**2
        + (3 * start - before - 3 * end + after) * t**3
    )
