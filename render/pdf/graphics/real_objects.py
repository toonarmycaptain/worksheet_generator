"""
Real objects shaped like solids, drawn from the paths ``core.figures.real_objects`` works out
for them, measured in lattice steps and drawn at a scale in points per step, as a solid is. An
object drawn by its own picture, such as the drum, takes a square ``FIXED_PICTURE_STEPS`` steps
wide.
"""

from collections.abc import Sequence

from reportlab.pdfgen.canvas import Canvas

from core.figures.real_objects import OBJECT_BODIES, ObjectPath, ShownObject, object_paths
from render.pdf.graphics.common import Point
from render.pdf.graphics.objects import draw_object, draw_object_paths
from render.pdf.graphics.solids import SOLID_LINE_WIDTH

FIXED_PICTURE_STEPS = 5


def real_object_size(shown: ShownObject, step: float) -> tuple[float, float]:
    """Return how wide and high ``shown`` is drawn, at ``step`` points per lattice step."""
    if shown.kind not in OBJECT_BODIES:
        return FIXED_PICTURE_STEPS * step, FIXED_PICTURE_STEPS * step
    (left, bottom), (right, top) = _box(object_paths(shown))
    return (right - left) * step, (top - bottom) * step


def draw_real_object(pdf: Canvas, x: float, top: float, shown: ShownObject, step: float) -> None:
    """Draw ``shown``, with the top-left corner of the box round it at (``x``, ``top``), at
    ``step`` points per lattice step, its edges as wide as a solid's."""
    if shown.kind not in OBJECT_BODIES:
        draw_object(pdf, shown.kind, x, top, FIXED_PICTURE_STEPS * step)
        return
    paths = object_paths(shown)
    (left, _), (_, upper) = _box(paths)

    def placed(point: Point) -> Point:
        return x + (point[0] - left) * step, top - (upper - point[1]) * step

    draw_object_paths(pdf, paths, placed, SOLID_LINE_WIDTH)


def _box(paths: Sequence[ObjectPath]) -> tuple[Point, Point]:
    """Return the bottom-left and top-right corners of the box round ``paths``."""
    xs = [x for path in paths for x, _ in path.points]
    ys = [y for path in paths for _, y in path.points]
    return (min(xs), min(ys)), (max(xs), max(ys))
