"""
What a cut figure question shows: its question, the answer key's entry, and its written choices,
sections by their numbers or names of pieces.
"""

from collections.abc import Sequence

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, cut_of, piece_names
from core.figures.attributes import POLYGON_NAMES, FigureName

_WHICH_CHOICES = (
    "A figure is divided into {sections} sections, as shown. Which {count} sections are {kinds}?",
    "Which {count} sections of this figure are {kinds}?",
)
_WHICH_WRITTEN = (
    "A figure is divided into {sections} sections, as shown. "
    "Write the numbers of the {count} sections that are {kinds}.",
    "Which {count} sections of this figure are {kinds}? Write their numbers.",
)
_ONE_CHOICES = (
    "A figure is divided into {sections} sections, as shown. Which section is {a_kind}?",
    "Which section of this figure is {a_kind}?",
)
_ONE_WRITTEN = (
    "A figure is divided into {sections} sections, as shown. "
    "Write the number of the section that is {a_kind}.",
    "Which section of this figure is {a_kind}? Write its number.",
)
_HOW_MANY = (
    "A figure is divided into {sections} sections, as shown. How many of the sections are {kinds}?",
    "How many sections of this figure are {kinds}?",
)
_NAMES_CHOICES = (
    "A puzzle has {sections} pieces, as shown. Which answer choice best describes the {count} "
    "quadrilaterals that are pieces of the puzzle?",
    "The {sections} pieces of a puzzle are shown. Which names best describe the {count} pieces "
    "that are quadrilaterals?",
)
_NAMES_WRITTEN = (
    "A puzzle has {sections} pieces, as shown. Write the name that best describes each of the "
    "{count} quadrilaterals that are pieces of the puzzle.",
    "The {sections} pieces of a puzzle are shown. Write the best name for each of the {count} "
    "pieces that are quadrilaterals.",
)
_PLURALS = {FigureName.RHOMBUS: "rhombuses"}


def cut_question_text(data: CutQuestionData, choices: bool) -> str:
    """Return a cut figure question, worded for lettered choices with ``choices``, else for a
    written answer or a self-check tile: a which question naming one section asks which is."""
    kind = POLYGON_NAMES[data.sides].value
    one = data.form is CutForm.WHICH and len(data.answer) == 1
    match data.form:
        case CutForm.WHICH if one:
            wordings = _ONE_CHOICES if choices else _ONE_WRITTEN
        case CutForm.WHICH:
            wordings = _WHICH_CHOICES if choices else _WHICH_WRITTEN
        case CutForm.HOW_MANY:
            wordings = _HOW_MANY
        case CutForm.NAMES:
            wordings = _NAMES_CHOICES if choices else _NAMES_WRITTEN
    text = wordings[data.wording % len(wordings)]
    return text.format(
        sections=len(cut_of(data).sections),
        count=len(data.answer),
        kinds=f"{kind}s",
        a_kind=_a(kind),
    )


def cut_solution(data: CutQuestionData) -> str:
    """Return a cut figure question's answer key entry: the sections, how many, or the pieces'
    names, with which sections they are."""
    if not data.answer:  # only a how many question's
        return f"0 (no section has {data.sides} sides)"
    listed = sections_text(data.answer)
    match data.form:
        case CutForm.WHICH if len(data.answer) == 1:
            return f"{listed} (it has {data.sides} sides)"
        case CutForm.WHICH:
            return f"{listed} (each has {data.sides} sides)"
        case CutForm.HOW_MANY:
            return f"{len(data.answer)} ({listed.lower()})"
        case CutForm.NAMES:
            names = piece_names_text(piece_names(data)).lower()
            pieces = listed.replace("Sections", "pieces")
            return f"{names} ({pieces})"


def sections_text(positions: Sequence[int]) -> str:
    """Return sections by their numbers: "Section 4", "Sections 5 and 6", or "Sections 1, 4, and
    6"."""
    numbers = _listed([str(index + 1) for index in positions])
    return f"Section {numbers}" if len(positions) == 1 else f"Sections {numbers}"


def piece_names_text(names: PieceNames) -> str:
    """Return names of pieces as a choice gives them: "Square and parallelogram", "Square and 2
    trapezoids", the same name counted."""
    counted = [
        f"{count} {_PLURALS.get(name, f'{name.value}s')}" if count > 1 else name.value
        for name in dict.fromkeys(names.names)
        if (count := names.names.count(name))
    ]
    text = _listed(counted)
    return text[0].upper() + text[1:]


def _listed(items: Sequence[str]) -> str:
    """Return ``items`` as a sentence lists them: "a", "a and b", or "a, b, and c"."""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _a(name: str) -> str:
    """Return a name with "a" or "an" before it: "a triangle", "an octagon"."""
    return f"an {name}" if name[0] in "aeiou" else f"a {name}"
