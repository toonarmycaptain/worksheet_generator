"""
Solids, as plain functions over a canvas, each drawn from the lines ``core.figures.solid_views``
works out for it: solid where they're seen, dashed where they're hidden.

A solid is measured in lattice steps and drawn at a scale in points per step, as a flat figure
is, so a cube beside a square with the same sides is as wide as it.
"""

from collections.abc import Sequence

from reportlab.pdfgen.canvas import Canvas

from core.figures.solid_views import ShownSolid, ViewPath, view_paths
from render.pdf.graphics.common import OUTLINE_COLOUR, Point

SOLID_LINE_WIDTH = 1.2
HIDDEN_LINE_WIDTH = 0.9
HIDDEN_DASH = (3, 2.5)  # points drawn, then left out, along a hidden line


def solid_size(shown: ShownSolid, step: float) -> tuple[float, float]:
    """Return how wide and high ``shown`` is drawn, at ``step`` points per lattice step."""
    (left, bottom), (right, top) = _box(view_paths(shown))
    return (right - left) * step, (top - bottom) * step


def draw_solid(pdf: Canvas, x: float, top: float, shown: ShownSolid, step: float) -> None:
    """Draw ``shown``, with the top-left corner of the box round it at (``x``, ``top``), at
    ``step`` points per lattice step: hidden lines dashed and thinner, under the seen ones."""
    paths = view_paths(shown)
    (left, _), (_, upper) = _box(paths)

    def placed(point: Point) -> Point:
        return x + (point[0] - left) * step, top - (upper - point[1]) * step

    pdf.saveState()
    pdf.setLineJoin(1)
    pdf.setLineCap(1)
    pdf.setStrokeColor(OUTLINE_COLOUR)
    for hidden in (True, False):
        if hidden:
            pdf.setLineWidth(HIDDEN_LINE_WIDTH)
            pdf.setDash(*HIDDEN_DASH)
        else:
            pdf.setLineWidth(SOLID_LINE_WIDTH)
            pdf.setDash()
        for view_path in paths:
            if view_path.hidden is hidden:
                _stroke(pdf, [placed(point) for point in view_path.points], view_path.closed)
    pdf.restoreState()


def _stroke(pdf: Canvas, points: Sequence[Point], closed: bool) -> None:
    """Draw the line through ``points``, back to the first if ``closed``."""
    path = pdf.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    if closed:
        path.close()
    pdf.drawPath(path, stroke=1, fill=0)


def _box(paths: Sequence[ViewPath]) -> tuple[Point, Point]:
    """Return the bottom-left and top-right corners of the box round ``paths``."""
    xs = [x for view_path in paths for x, _ in view_path.points]
    ys = [y for view_path in paths for _, y in view_path.points]
    return (min(xs), min(ys)), (max(xs), max(ys))
