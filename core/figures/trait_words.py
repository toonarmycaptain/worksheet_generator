"""
Words for a figure's attributes, said of one figure or object, as a set's rule, a table's
heading or a group's attribute says them: "has exactly 3 sides", "is not a prism", "is shaped
like a pyramid"; and the parts a figure has counted.
"""

from core.figures.traits import COUNT_TRAITS, Part, Trait

# A part's name, one and more than one
PART_WORDS = {
    Part.SIDES: ("side", "sides"),
    Part.VERTICES: ("vertex", "vertices"),
    Part.FACES: ("face", "faces"),
    Part.EDGES: ("edge", "edges"),
    Part.BASES: ("base", "bases"),
    Part.FLAT_SURFACES: ("flat surface", "flat surfaces"),
    Part.CURVED_SURFACES: ("curved surface", "curved surfaces"),
}
# Said of one figure: "has at least 1 triangular base"
_RULES = {
    Trait.PRISM: "is a prism",
    Trait.PYRAMID: "is a pyramid",
    Trait.NO_VERTICES: "has no vertices",
    Trait.TRIANGULAR_FACE: "has at least 1 triangular face",
    Trait.RECTANGULAR_FACE: "has at least 1 rectangular face",
    Trait.TRIANGULAR_BASE: "has at least 1 triangular base",
    Trait.CIRCULAR_BASE: "has at least 1 circular base",
    Trait.TWO_BASES: "has exactly 2 bases",
    Trait.ONE_BASE: "has exactly 1 base",
    Trait.MORE_FACES: "has more than 5 faces",
    Trait.CURVED_SURFACE: "has a curved surface",
    Trait.POLYGON: "is a polygon",
    Trait.QUADRILATERAL: "is a quadrilateral",
    Trait.PARALLELOGRAM: "is a parallelogram",
    Trait.EQUAL_SIDES: "has all sides congruent",
    Trait.MORE_SIDES: "has more than 3 sides",
    Trait.POLYGON_BASE: "has at least 1 polygon base",
}
# Said of one figure without the trait: "has no curved surface"
_NOT_RULES = {
    Trait.POLYGON: "is not a polygon",
    Trait.QUADRILATERAL: "is not a quadrilateral",
    Trait.PARALLELOGRAM: "is not a parallelogram",
    Trait.EQUAL_SIDES: "does not have all sides congruent",
    Trait.MORE_SIDES: "does not have more than 3 sides",
    Trait.NO_VERTICES: "has vertices",
    Trait.PRISM: "is not a prism",
    Trait.PYRAMID: "is not a pyramid",
    Trait.TRIANGULAR_FACE: "has no triangular face",
    Trait.RECTANGULAR_FACE: "has no rectangular face",
    Trait.TRIANGULAR_BASE: "has no triangular base",
    Trait.CIRCULAR_BASE: "has no circular base",
    Trait.TWO_BASES: "does not have exactly 2 bases",
    Trait.ONE_BASE: "does not have exactly 1 base",
    Trait.MORE_FACES: "does not have more than 5 faces",
    Trait.CURVED_SURFACE: "has no curved surface",
    Trait.POLYGON_BASE: "has no polygon base",
}
# Said of an object, which is shaped like a solid, not one
_OBJECT_RULES = {
    (Trait.PRISM, True): "is shaped like a prism",
    (Trait.PYRAMID, True): "is shaped like a pyramid",
    (Trait.PRISM, False): "is not shaped like a prism",
    (Trait.PYRAMID, False): "is not shaped like a pyramid",
}
# Count traits not worded above: "exactly 3 sides", "more than 8 edges"
COUNT_WORDS = {
    trait: f"{'more than' if meant.more else 'exactly'} {meant.count} {PART_WORDS[meant.part][1]}"
    for trait, meant in COUNT_TRAITS.items()
    if trait not in _RULES
}
_RULES |= {trait: f"has {words}" for trait, words in COUNT_WORDS.items()}
_NOT_RULES |= {trait: f"does not have {words}" for trait, words in COUNT_WORDS.items()}


def rule_words(trait: Trait, has: bool = True, objects: bool = False) -> str:
    """Return what one figure with ``trait`` is or has, "has at least 1 triangular base", or with
    ``has`` False, one without it, "is not a prism"; with ``objects``, said of an object where
    that differs, "is shaped like a prism"."""
    if objects and (trait, has) in _OBJECT_RULES:
        return _OBJECT_RULES[trait, has]
    return _RULES[trait] if has else _NOT_RULES[trait]
