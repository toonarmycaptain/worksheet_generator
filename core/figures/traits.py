"""
Attributes a shown figure, solid or real object has or not, and whether one has a given
attribute: true, false, or one that could be argued about, which a question never asks of it. A
real object has its solid's attributes. Of a name, a trait fits every figure or solid of that
name, none, or some.

A question about a figure known only by its name rests only on the traits it always or never
fits, so its answer doesn't depend on which figure of that name a student pictures.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, StrEnum
from functools import cache

from core.drawn_objects import DrawnObject
from core.figures.attributes import FigureName, attributes, figure_name
from core.figures.flat import Curve, CurvedShape, CutFigure, ShownFigure
from core.figures.real_objects import OBJECT_BODIES, OBJECT_SOLIDS, ShownObject
from core.figures.shapes import figures_named
from core.figures.solid_shapes import solids_named
from core.figures.solid_views import ShownSolid
from core.figures.solids import Solid, SolidKind, SolidName, solid_attributes, solid_name

type Shown = ShownFigure | ShownSolid | ShownObject
type Name = FigureName | SolidName


class Fit(Enum):
    """Whether a figure fits a trait: always, never, or only some figures of its name do."""

    ALWAYS = "always"
    NEVER = "never"
    SOMETIMES = "sometimes"


class Trait(StrEnum):
    """
    An attribute a figure has or not, said of one figure in a set's rule and of every figure
    in a group in a statement. Values are stable identifiers for the API and storage.
    """

    POLYGON = "polygon"
    QUADRILATERAL = "quadrilateral"
    PARALLELOGRAM = "parallelogram"
    EQUAL_SIDES = "equal_sides"
    MORE_SIDES = "more_sides"  # a polygon with more than 3 sides
    NO_VERTICES = "no_vertices"
    PRISM = "prism"
    PYRAMID = "pyramid"
    CYLINDER = "cylinder"
    CONE = "cone"
    RECTANGULAR_PRISM = "rectangular_prism"
    TRIANGULAR_FACE = "triangular_face"
    RECTANGULAR_FACE = "rectangular_face"  # a square face counts
    TRIANGULAR_BASE = "triangular_base"
    CIRCULAR_BASE = "circular_base"
    TWO_BASES = "two_bases"
    ONE_BASE = "one_base"
    MORE_FACES = "more_faces"  # more than 5 faces
    CURVED_SURFACE = "curved_surface"
    POLYGON_BASE = "polygon_base"  # a prism's or a pyramid's
    # Counts of parts, as ``COUNT_TRAITS`` gives them: a figure's sides, a figure's or a solid's
    # vertices, a solid's faces and edges
    SIDES_3 = "sides_3"
    SIDES_4 = "sides_4"
    SIDES_5 = "sides_5"
    SIDES_6 = "sides_6"
    MORE_THAN_4_SIDES = "more_than_4_sides"
    VERTICES_3 = "vertices_3"
    VERTICES_4 = "vertices_4"
    VERTICES_5 = "vertices_5"
    VERTICES_6 = "vertices_6"
    VERTICES_8 = "vertices_8"
    MORE_VERTICES = "more_vertices"  # more than 5
    FACES_4 = "faces_4"
    FACES_5 = "faces_5"
    FACES_6 = "faces_6"
    EDGES_6 = "edges_6"
    EDGES_8 = "edges_8"
    EDGES_9 = "edges_9"
    EDGES_12 = "edges_12"
    MORE_EDGES = "more_edges"  # more than 8


class Part(StrEnum):
    """A figure's part to count. Values are stable identifiers for the API and storage."""

    SIDES = "sides"
    VERTICES = "vertices"
    FACES = "faces"
    EDGES = "edges"
    BASES = "bases"
    FLAT_SURFACES = "flat_surfaces"
    CURVED_SURFACES = "curved_surfaces"


@dataclass(frozen=True)
class PartCount:
    """A count trait's meaning: exactly ``count`` of ``part``, or with ``more`` more than that."""

    part: Part
    count: int
    more: bool = False


COUNT_TRAITS = {
    Trait.SIDES_3: PartCount(Part.SIDES, 3),
    Trait.SIDES_4: PartCount(Part.SIDES, 4),
    Trait.SIDES_5: PartCount(Part.SIDES, 5),
    Trait.SIDES_6: PartCount(Part.SIDES, 6),
    Trait.MORE_SIDES: PartCount(Part.SIDES, 3, more=True),
    Trait.MORE_THAN_4_SIDES: PartCount(Part.SIDES, 4, more=True),
    Trait.VERTICES_3: PartCount(Part.VERTICES, 3),
    Trait.VERTICES_4: PartCount(Part.VERTICES, 4),
    Trait.VERTICES_5: PartCount(Part.VERTICES, 5),
    Trait.VERTICES_6: PartCount(Part.VERTICES, 6),
    Trait.VERTICES_8: PartCount(Part.VERTICES, 8),
    Trait.MORE_VERTICES: PartCount(Part.VERTICES, 5, more=True),
    Trait.FACES_4: PartCount(Part.FACES, 4),
    Trait.FACES_5: PartCount(Part.FACES, 5),
    Trait.FACES_6: PartCount(Part.FACES, 6),
    Trait.MORE_FACES: PartCount(Part.FACES, 5, more=True),
    Trait.EDGES_6: PartCount(Part.EDGES, 6),
    Trait.EDGES_8: PartCount(Part.EDGES, 8),
    Trait.EDGES_9: PartCount(Part.EDGES, 9),
    Trait.EDGES_12: PartCount(Part.EDGES, 12),
    Trait.MORE_EDGES: PartCount(Part.EDGES, 8, more=True),
}

# The counts a curved shape's sides and vertices could be given: its curves counted as sides or
# not, and where a curve meets a straight side or another curve counted as a vertex or not
_CURVED_COUNTS: dict[Curve, dict[Part, frozenset[int]]] = {
    Curve.CIRCLE: {Part.SIDES: frozenset({0, 1}), Part.VERTICES: frozenset({0})},
    Curve.OVAL: {Part.SIDES: frozenset({0, 1}), Part.VERTICES: frozenset({0})},
    Curve.BEAN: {Part.SIDES: frozenset({0, 1}), Part.VERTICES: frozenset({0})},
    Curve.HALF_CIRCLE: {Part.SIDES: frozenset({1, 2}), Part.VERTICES: frozenset({0, 2})},
    Curve.CRESCENT: {Part.SIDES: frozenset({0, 2}), Part.VERTICES: frozenset({0, 2})},
    Curve.ARC_BAND: {Part.SIDES: frozenset({2, 4}), Part.VERTICES: frozenset({0, 4})},
}
_PARALLELOGRAMS = frozenset(
    {FigureName.SQUARE, FigureName.RECTANGLE, FigureName.RHOMBUS, FigureName.PARALLELOGRAM}
)
_KIND_TRAITS = {
    Trait.PRISM: SolidKind.PRISM,
    Trait.PYRAMID: SolidKind.PYRAMID,
    Trait.CYLINDER: SolidKind.CYLINDER,
    Trait.CONE: SolidKind.CONE,
}
_RECTANGLES = frozenset({FigureName.RECTANGLE, FigureName.SQUARE})
# Names whose figures always have all sides congruent
ALWAYS_CONGRUENT = frozenset({FigureName.SQUARE, FigureName.RHOMBUS})


def is_solid(shown: Shown) -> bool:
    """Whether ``shown`` is a solid or an object shaped like one."""
    return isinstance(shown, ShownSolid | ShownObject)


def solid_of(shown: ShownSolid | ShownObject) -> Solid:
    """Return a shown solid, or the solid an object is shaped like: its body, or for an object
    drawn by its own picture, the first solid of its name in the pools."""
    if isinstance(shown, ShownSolid):
        return shown.solid
    return object_solid(shown.kind)


def object_solid(kind: DrawnObject) -> Solid:
    """Return the solid an object is shaped like: its body, or for an object drawn by its own
    picture, the first solid of its name in the pools."""
    return OBJECT_BODIES.get(kind) or solids_named(OBJECT_SOLIDS[kind])[0]


def shown_name(shown: Shown) -> Name | None:
    """Return the name of a shown figure, or of an object's shape: ``None`` for a curved shape
    with no name, such as a bean, or a solid the pools don't name."""
    if isinstance(shown, ShownObject):
        return OBJECT_SOLIDS[shown.kind]
    if isinstance(shown, ShownSolid):
        return solid_name(shown.solid)
    assert not isinstance(shown.figure, CutFigure)  # no sorting question shows a cut figure
    return figure_name(shown.figure)


def holds(trait: Trait, shown: Shown) -> bool | None:
    """
    Whether ``shown`` has ``trait``, or ``None`` when it could be argued either way: vertices of
    a curved shape whose curve meets a straight side, a count of a curved shape's parts that
    holds only as its curves are counted, a cube being a rectangular prism, sides of a solid. A
    curved shape never has all sides congruent, having one at most or sides of different
    lengths; a flat figure has no faces or edges, and a solid is not a polygon.
    """
    if is_solid(shown):
        assert isinstance(shown, ShownSolid | ShownObject)
        return solid_holds(trait, solid_of(shown))
    assert isinstance(shown, ShownFigure) and not isinstance(shown.figure, CutFigure)
    found = attributes(shown.figure)
    curved = isinstance(shown.figure, CurvedShape)
    match trait:
        case Trait.POLYGON:
            return found.polygon
        case Trait.QUADRILATERAL:
            return found.sides == 4
        case Trait.PARALLELOGRAM:
            return figure_name(shown.figure) in _PARALLELOGRAMS
        case Trait.EQUAL_SIDES:
            return not curved and found.congruent_sides
        case Trait.NO_VERTICES:
            return None if found.vertices is None else found.vertices == 0
        case _ if trait in COUNT_TRAITS:
            if isinstance(shown.figure, CurvedShape):
                return _count_holds(trait, _CURVED_COUNTS[shown.figure.curve])
            return _count_holds(trait, {Part.SIDES: found.sides, Part.VERTICES: found.vertices})
        case _:
            return False  # a solid's attribute


def solid_holds(trait: Trait, solid: Solid) -> bool | None:
    """Whether ``solid`` has ``trait``, or ``None`` for a cube being a rectangular prism, for its
    sides, which a solid doesn't have but whose faces do, or for a count of a curved solid's faces
    or edges that holds only as its curved surface and edges are counted."""
    found = solid_attributes(solid)
    match trait:
        case Trait.PRISM | Trait.PYRAMID | Trait.CYLINDER | Trait.CONE:
            return found.kind is _KIND_TRAITS[trait]
        case Trait.RECTANGULAR_PRISM:
            name = solid_name(solid)
            return None if name is SolidName.CUBE else name is SolidName.RECTANGULAR_PRISM
        case Trait.NO_VERTICES:
            return found.vertices == 0
        case Trait.TRIANGULAR_FACE:
            return FigureName.TRIANGLE in found.face_shapes
        case Trait.RECTANGULAR_FACE:
            return any(each in _RECTANGLES for each in found.face_shapes)
        case Trait.TRIANGULAR_BASE:
            return found.base_shape is FigureName.TRIANGLE
        case Trait.CIRCULAR_BASE:
            return found.base_shape is FigureName.CIRCLE
        case Trait.TWO_BASES:
            return found.bases == 2
        case Trait.ONE_BASE:
            return found.bases == 1
        case Trait.MORE_FACES:
            return found.faces is not None and found.faces > 5
        case Trait.CURVED_SURFACE:
            return found.curved_surfaces > 0
        case Trait.POLYGON_BASE:
            return found.kind in (SolidKind.PRISM, SolidKind.PYRAMID)
        case Trait.EQUAL_SIDES:
            return None
        case _ if trait in COUNT_TRAITS:
            # a curved surface counted as a face or not; a curved edge as an edge or not
            flat = found.flat_surfaces
            faces = frozenset({flat, flat + found.curved_surfaces})
            counts: dict[Part, int | frozenset[int] | None] = {
                Part.SIDES: None,
                Part.VERTICES: found.vertices,
                Part.FACES: faces if found.faces is None else found.faces,
                Part.EDGES: frozenset({0, flat}) if found.edges is None else found.edges,
            }
            return _count_holds(trait, counts)
        case _:
            return False  # a flat figure's attribute


def _count_holds(trait: Trait, counts: Mapping[Part, int | frozenset[int] | None]) -> bool | None:
    """
    Whether a figure with ``counts`` of its parts has count trait ``trait``. A part's count is
    a number, the numbers it could be given when how to count it could be argued, or ``None``
    when it can't be counted, as a solid's sides. Returns false for a part it has none of, as a
    flat figure has no faces, and ``None`` for one it can't count or whose numbers disagree.
    """
    meant = COUNT_TRAITS[trait]
    if meant.part not in counts:
        return False
    found = counts[meant.part]
    if found is None:
        return None
    possible = found if isinstance(found, frozenset) else frozenset({found})
    answers = {count > meant.count if meant.more else count == meant.count for count in possible}
    return answers.pop() if len(answers) == 1 else None


@cache
def name_fit(name: Name, trait: Trait) -> Fit:
    """Return whether every figure or solid in the pools called ``name`` has ``trait``, none
    does, or some do; one that could be argued about counts as some."""
    if isinstance(name, SolidName):
        found = {solid_holds(trait, solid) for solid in solids_named(name)}
    else:
        found = {holds(trait, ShownFigure(figure)) for figure in figures_named(name)}
    if found == {True}:
        return Fit.ALWAYS
    if found == {False}:
        return Fit.NEVER
    return Fit.SOMETIMES


def named_fit(name: Name, trait: Trait) -> Fit:
    """
    Return whether a figure known only by its name, ``name``, has ``trait``: as ``name_fit``
    says, but only a square or a rhombus surely has all sides congruent, since a reader may
    picture a rectangle that is a square, and books differ on whether a rhombus is a trapezoid.
    """
    if trait is Trait.EQUAL_SIDES and name not in ALWAYS_CONGRUENT:
        return Fit.SOMETIMES
    return name_fit(name, trait)
