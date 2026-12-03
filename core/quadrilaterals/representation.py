"""
What a quadrilaterals question shows: its question, the labels under its figures and sets, a
groups question's table, statements to judge and names to circle, its written choices, the
answer key's entry, the word list a written name question uses, and on a self-check tiles sheet,
its tile question.
"""

from collections.abc import Sequence
from typing import assert_never

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.cut_figures.representation import (
    cut_question_text,
    cut_solution,
    piece_names_text,
    sections_text,
)
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figure_groups.representation import (
    claim_text,
    groups_labels,
    groups_list,
    groups_question_text,
    groups_solution,
)
from core.figures.attributes import FigureName, figure_name
from core.figures.flat import CutFigure, DotGrid, ShownFigure
from core.quadrilaterals.data import (
    BEST_NAMES,
    FIVE_NAMES,
    AllNamedQuestionData,
    BestNameQuestionData,
    CountClue,
    DrawnChoiceQuestionData,
    DrawQuestionData,
    FindForm,
    FindQuestionData,
    GroupNameQuestionData,
    NotNamedQuestionData,
    QuadrilateralsQuestionData,
    QuestionType,
    Reason,
    RiddleQuestionData,
    Statement,
    StatementKind,
    StatementsQuestionData,
    WhyQuestionData,
)
from core.self_check_tiles import TileQuestion

QUADRILATERALS_NAME = "Quadrilaterals"
QUESTION_TYPE_NAMES = {
    QuestionType.FIND: "Find the quadrilaterals",
    QuestionType.BEST_NAME: "Best name for a shape",
    QuestionType.GROUP_NAME: "Best word for a group",
    QuestionType.NOT_NAMED: "Figures none of the names fit",
    QuestionType.ALL_NAMED: "Set the names all fit",
    QuestionType.CUT: "Quadrilaterals in a cut figure",
    QuestionType.GROUPS: "Groups by attributes",
    QuestionType.DRAW: "Draw a quadrilateral",
    QuestionType.CLUES: "Riddles and statements",
}
FIGURE_LETTERS = ("V", "W", "X", "Y", "Z")  # under a row of five figures
SET_LETTERS = ("W", "X", "Y", "Z")  # a written question's sets
WORD_LIST = tuple(name.value for name in BEST_NAMES)  # for writing a name question's answer
# The five names, as a question lists them: "a rhombus, parallelogram, …, or square"
NAMES_LISTED = f"a {', '.join(name.value for name in FIVE_NAMES[:-1])}, or {FIVE_NAMES[-1].value}"

_TWO_CHOICES = (
    "Which figures are quadrilaterals? Circle the TWO correct answers.",
    "Which two figures are quadrilaterals? Circle the TWO correct answers.",
)
_TWO_WRITTEN = (
    "Circle the TWO figures that are quadrilaterals.",
    "Two of these figures are quadrilaterals. Circle them.",
)
_EVERY_CHOICES = (
    "A group of figures is shown. Which figures are quadrilaterals?",
    "Which of these figures are quadrilaterals?",
)
_EVERY_WRITTEN = (
    "Circle every figure that is a quadrilateral.",
    "Circle all the quadrilaterals in this group of figures.",
)
_HOW_MANY = (
    "How many of these figures are quadrilaterals?",
    "How many quadrilaterals are shown?",
    "A group of figures is shown. How many of the figures are quadrilaterals?",
)
_BEST_NAME = (
    "Which name best describes this shape?",
    "What is the best name for this shape?",
    "Which word best describes the shape shown?",
)
_BEST_NAME_WRITTEN = ("Write the name that best describes this shape.", *_BEST_NAME[1:])
_GROUP_NAME = (
    "A group of figures is shown. Which word best describes all the figures in the group?",
    "Which name best describes every figure shown?",
    "Which word best describes all of these figures?",
)
_GROUP_NAME_WRITTEN = (
    "A group of figures is shown. Write the word that best describes all the figures in the group.",
    *_GROUP_NAME[1:],
)
_NOT_NAMED_CHOICES = (
    f"A group of figures is shown. Which of these figures do not appear to be {NAMES_LISTED}?",
    f"Which figures do not appear to be {NAMES_LISTED}?",
)
_NOT_NAMED_WRITTEN = (
    f"Circle the figures that do not appear to be {NAMES_LISTED}.",
    f"Circle each figure that does not appear to be {NAMES_LISTED}.",
)
_ALL_NAMED_CHOICES = (
    f"In which set do all the figures appear to be either {NAMES_LISTED}?",
    f"Which set has only figures that appear to be {NAMES_LISTED}?",
)
_ALL_NAMED_WRITTEN = (
    f"Circle the set in which all the figures appear to be either {NAMES_LISTED}.",
    f"Circle the set that has only figures that appear to be {NAMES_LISTED}.",
)


_DRAW = (
    f"Draw a quadrilateral that does not appear to be {NAMES_LISTED}.",
    f"Use the dots to draw a quadrilateral that does not appear to be {NAMES_LISTED}.",
    f"On the dot grid, draw a figure with 4 sides that does not appear to be {NAMES_LISTED}.",
)
_DRAWN_CHOICE = (
    f"{{person}} drew a quadrilateral that does not appear to be {NAMES_LISTED}. "
    "Which figure could {person} have drawn?",
    f"{{person}} drew a figure with 4 sides that does not appear to be {NAMES_LISTED}. "
    "Which could be the figure {person} drew?",
)
_COUNT_CLUES = {
    CountClue.SIDES: "I have 4 sides.",
    CountClue.VERTICES: "I have 4 vertices.",
    CountClue.BOTH: "I have 4 sides and 4 vertices.",
    CountClue.POLYGON: "I am a polygon with 4 vertices.",
}
_CONGRUENT_CLUES = ("All my sides are congruent.", "All my sides have equal lengths.")
_UNEQUAL_CLUES = ("My sides are not all congruent.", "Not all my sides have equal lengths.")
_RIDDLE_CHOICES = ("Which shape could I be?", "What could I be?")
_RIDDLE_WRITTEN = ("Circle the shape I could be.", "Circle the name of a shape I could be.")
_WHY_CHOICES = (
    "Why is a {name} a quadrilateral?",
    "Which statement explains why a {name} is a quadrilateral?",
)
_WHY_WRITTEN = (
    "Explain why a {name} is a quadrilateral.",
    "Why is a {name} a quadrilateral? Explain.",
)
_STATEMENTS_CHOICES = ("Which statement is true?", "Which statement about quadrilaterals is true?")
_STATEMENTS_WRITTEN = (
    "Circle True or False for each statement.",
    "Is each statement true or false? Circle one.",
)
_STATEMENT_TEXTS = {
    StatementKind.IS_QUADRILATERAL: "Every {name} is a quadrilateral.",
    StatementKind.EVERY_QUADRILATERAL: "Every quadrilateral is a {name}.",
    StatementKind.NOT_EVERY_QUADRILATERAL: "Not every quadrilateral is a {name}.",
    StatementKind.FOUR_VERTICES: "Every {name} has 4 vertices.",
    StatementKind.FIVE_SIDES: "A {name} can have 5 sides.",
    StatementKind.CONGRUENT: "Every {name} has all sides congruent.",
    StatementKind.NOT_QUADRILATERAL: "A {name} is not a quadrilateral.",
}
_REASON_TEXTS = {
    Reason.FOUR_SIDES: "It has 4 sides and 4 vertices.",
    Reason.FOUR_SIDED_POLYGON: "It is a polygon with exactly 4 sides.",
    Reason.POLYGON: "It is a polygon.",
    Reason.CONGRUENT: "All its sides are congruent.",
    Reason.THREE_SIDES: "It has 3 sides and 3 vertices.",
    Reason.FIVE_SIDED_POLYGON: "It is a polygon with exactly 5 sides.",
    Reason.FIVE_VERTICES: "It has 5 vertices.",
}
TRUE_FALSE = ("True", "False")


def question(data: QuadrilateralsQuestionData, choices: bool, tiles: bool = False) -> str:
    """Return the question, worded for lettered choices with ``choices``, for a self-check tiles
    sheet with ``tiles``, else for a written answer. Its table, figures, sets, statements or
    names to circle come after it."""
    asked = choices or tiles
    wordings: tuple[str, ...]
    match data:
        case CutQuestionData():
            return cut_question_text(data, choices)
        case GroupsQuestionData():
            return groups_question_text(data, choices)
        case DrawnChoiceQuestionData():
            text = _DRAWN_CHOICE[data.wording % len(_DRAWN_CHOICE)]
            return text.format(person=data.person)
        case RiddleQuestionData():
            return _riddle(data, choices)
        case WhyQuestionData():
            wordings = _WHY_CHOICES if choices else _WHY_WRITTEN
            return wordings[data.wording % len(wordings)].format(name=data.name.value)
        case FindQuestionData():
            wordings = {
                FindForm.TWO: _TWO_CHOICES if choices else _TWO_WRITTEN,
                FindForm.EVERY: _EVERY_CHOICES if choices else _EVERY_WRITTEN,
                FindForm.HOW_MANY: _HOW_MANY,
            }[data.form]
        case BestNameQuestionData():
            wordings = _BEST_NAME if asked else _BEST_NAME_WRITTEN
        case GroupNameQuestionData():
            wordings = _GROUP_NAME if asked else _GROUP_NAME_WRITTEN
        case NotNamedQuestionData():
            wordings = _NOT_NAMED_CHOICES if choices else _NOT_NAMED_WRITTEN
        case AllNamedQuestionData():
            wordings = _ALL_NAMED_CHOICES if choices else _ALL_NAMED_WRITTEN
        case DrawQuestionData():
            wordings = _DRAW
        case StatementsQuestionData():
            wordings = _STATEMENTS_CHOICES if choices else _STATEMENTS_WRITTEN
        case _:
            assert_never(data)
    return wordings[data.wording % len(wordings)]


def _riddle(data: RiddleQuestionData, choices: bool) -> str:
    """Return a riddle: its clues, then what it asks."""
    clues = [_COUNT_CLUES[data.count]]
    if data.congruent is not None:
        texts = _CONGRUENT_CLUES if data.congruent else _UNEQUAL_CLUES
        clues.append(texts[data.wording % len(texts)])
    wordings = _RIDDLE_CHOICES if choices else _RIDDLE_WRITTEN
    return " ".join([*clues, wordings[data.wording % len(wordings)]])


def statements(data: QuadrilateralsQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the statements a written statements question has the student circle True or
    False beside; none for any other, or as multiple choice, where they're the choices."""
    if choices or not isinstance(data, StatementsQuestionData):
        return ()
    return tuple(statement_text(each) for each in data.statements)


def words_to_circle(data: QuadrilateralsQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the names a written riddle has the student circle one of; none for any other."""
    if choices or not isinstance(data, RiddleQuestionData):
        return ()
    return tuple(name.value for name in data.names)


def dot_grid(data: QuadrilateralsQuestionData) -> DotGrid | None:
    """Return the dot grid a drawing question has the student draw on, or ``None``."""
    return data.grid if isinstance(data, DrawQuestionData) else None


def statement_text(statement: Statement) -> str:
    """Return a statement about one of the five names."""
    return _STATEMENT_TEXTS[statement.kind].format(name=statement.name.value)


def figures(data: QuadrilateralsQuestionData) -> tuple[ShownFigure, ...]:
    """Return the figures a question shows in a row, in order: none for an all named question,
    which shows sets (see ``sets``)."""
    match data:
        case (
            FindQuestionData()
            | GroupNameQuestionData()
            | NotNamedQuestionData()
            | DrawnChoiceQuestionData()
        ):
            return data.figures
        case GroupsQuestionData():
            flat = tuple(each for each in data.figures if isinstance(each, ShownFigure))
            assert len(flat) == len(data.figures)  # this sheet's groups show only flat figures
            return flat
        case BestNameQuestionData() | CutQuestionData():
            return (data.figure,)
        case (
            AllNamedQuestionData()
            | DrawQuestionData()
            | RiddleQuestionData()
            | WhyQuestionData()
            | StatementsQuestionData()
        ):
            return ()
        case _:
            assert_never(data)


def figures_are_choices(data: QuadrilateralsQuestionData, choices: bool) -> bool:
    """Return whether a question's figures are its lettered choices: a find question asking for
    two, as multiple choice, or a drawing to choose."""
    if isinstance(data, DrawnChoiceQuestionData):
        return True
    return choices and isinstance(data, FindQuestionData) and data.form is FindForm.TWO


def labels(data: QuadrilateralsQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the labels under a question's figures, in order: their letters, which choices and
    the answer key name, unless the figures are the choices, lettered as choices are; or none."""
    match data:
        case FindQuestionData() if data.form is not FindForm.HOW_MANY and not figures_are_choices(
            data, choices
        ):
            return tuple(f"Figure {letter}" for letter in FIGURE_LETTERS)
        case NotNamedQuestionData():
            return tuple(f"Figure {letter}" for letter in FIGURE_LETTERS)
        case GroupsQuestionData():
            return groups_labels(data)
        case _:
            return ()


def set_labels(data: AllNamedQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the labels of an all named question's sets, in order: as multiple choice, none,
    since they're lettered as choices are."""
    return () if choices else tuple(f"Set {letter}" for letter in SET_LETTERS)


def answer_line(data: QuadrilateralsQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a written question's answer goes on a line after its figures: a count,
    names, section or group numbers to write. The rest are answered by circling, drawing or
    explaining."""
    if choices or tiles:
        return False
    match data:
        case FindQuestionData():
            return data.form is FindForm.HOW_MANY
        case BestNameQuestionData() | GroupNameQuestionData() | CutQuestionData():
            return True
        case GroupsQuestionData():
            return True
        case _:
            return False


def explained(data: QuadrilateralsQuestionData, choices: bool) -> bool:
    """Return whether a written question's answer is a sentence to write, on lines the page's
    width: why a shape is a quadrilateral."""
    return not choices and isinstance(data, WhyQuestionData)


def uses_word_list(data: QuadrilateralsQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a question's answer is a name to write, which ``WORD_LIST`` holds."""
    if choices or tiles:
        return False
    if isinstance(data, CutQuestionData):
        return data.form is CutForm.NAMES
    return isinstance(data, BestNameQuestionData | GroupNameQuestionData)


def solution(data: QuadrilateralsQuestionData, choices: bool = False) -> str:
    """Return the answer key's entry: the answer, and why. With ``choices``, the key's correct
    letters come before it, so a question whose figures are its choices gives only why."""
    match data:
        case FindQuestionData() if data.form is FindForm.HOW_MANY and not data.answer:
            return "0 (no figure has 4 sides)"
        case FindQuestionData() if data.form is FindForm.HOW_MANY:
            return f"{len(data.answer)} (the figures with 4 sides)"
        case FindQuestionData() if figures_are_choices(data, choices):
            return "Each has 4 sides."
        case FindQuestionData():
            verb = "has" if len(data.answer) == 1 else "have"
            return f"{_figure_list(data.answer)} {verb} 4 sides."
        case BestNameQuestionData():
            return _best_name(data.answer)
        case GroupNameQuestionData() if data.answer is FigureName.QUADRILATERAL:
            names = _listed([_described(shown) for shown in data.figures])
            return f"quadrilateral: they are {names}"
        case GroupNameQuestionData():
            return data.answer.value
        case NotNamedQuestionData():
            named = ", ".join(
                f"{FIGURE_LETTERS[index]} {_described(shown, article=False)}"
                for index, shown in enumerate(data.figures)
                if index not in data.answer
            )
            return f"{_figure_list(data.answer)} ({named})"
        case AllNamedQuestionData():
            names = ", ".join(_described(shown, article=False) for shown in data.sets[data.answer])
            return f"({names})" if choices else f"Set {SET_LETTERS[data.answer]} ({names})"
        case CutQuestionData():
            return cut_solution(data)
        case GroupsQuestionData():
            return groups_solution(data, choices)
        case DrawQuestionData():
            return "Answers vary. For example:"
        case DrawnChoiceQuestionData():
            others = _listed(
                [
                    _described(shown)
                    for index, shown in enumerate(data.figures)
                    if index != data.answer
                ]
            )
            return f"The others are {others}."
        case RiddleQuestionData():
            return data.answer.value
        case WhyQuestionData():
            return _REASON_TEXTS[data.answer]
        case StatementsQuestionData() if choices:
            (index,) = data.answer
            return statement_text(data.statements[index])
        case StatementsQuestionData():
            return ", ".join(
                f"{index + 1} {TRUE_FALSE[0] if index in data.answer else TRUE_FALSE[1]}"
                for index in range(len(data.statements))
            )
        case _:
            assert_never(data)


def choice_text(option: object) -> str | None:
    """Return a written choice: a count, a name, a list of figures or of sections, names of
    pieces, a statement or a reason; or ``None`` for a figure or a set to choose, drawn."""
    match option:
        case FigureName():
            return option.value.capitalize()
        case tuple():
            return _figure_list(option)
        case Sections():
            return sections_text(option.positions)
        case PieceNames():
            return piece_names_text(option)
        case GroupClaim():
            return claim_text(option)
        case Reason():
            return _REASON_TEXTS[option]
        case Statement():
            return statement_text(option)
        case int() if not isinstance(option, bool):
            return str(option)
        case _:
            return None


def choices_are_drawn(data: QuadrilateralsQuestionData, choices: bool) -> bool:
    """Return whether a multiple-choice question's choices are drawn: figures or sets."""
    return figures_are_choices(data, choices) or (
        choices and isinstance(data, AllNamedQuestionData)
    )


# --- tiles


def tile_answer(data: QuadrilateralsQuestionData) -> str:
    """Return the answer as a tiles bank shows it: a count or a name."""
    match data:
        case FindQuestionData() if data.form is FindForm.HOW_MANY:
            return str(len(data.answer))
        case BestNameQuestionData() | GroupNameQuestionData():
            return data.answer.value
        case CutQuestionData() if data.form is CutForm.HOW_MANY:
            return str(len(data.answer))
        case GroupsQuestionData():
            return groups_list(data.answer)
        case _:
            raise ValueError(f"{type(data).__name__} has no single answer for a tile.")


def quadrilaterals_tile_question(data: QuadrilateralsQuestionData) -> TileQuestion:
    """Convert a question's data to a ``TileQuestion``: the prompt is the question, the answer a
    count or a name, and the solution the answer key's entry."""
    return TileQuestion(
        prompt=question(data, choices=False, tiles=True),
        answer=tile_answer(data),
        solution=solution(data),
    )


# --- wording


def _figure_list(positions: Sequence[int]) -> str:
    """Return figures' letters as a choice lists them: "Figure Y only", "Figures W and Y", or
    "Figures V, X, and Z"."""
    letters = [FIGURE_LETTERS[index] for index in positions]
    if len(letters) == 1:
        return f"Figure {letters[0]} only"
    if len(letters) == 2:
        return f"Figures {letters[0]} and {letters[1]}"
    return f"Figures {', '.join(letters[:-1])}, and {letters[-1]}"


def _best_name(name: FigureName) -> str:
    """Return a best name as the answer key gives it, saying why for "quadrilateral"."""
    if name is FigureName.QUADRILATERAL:
        return f"quadrilateral (it does not appear to be {NAMES_LISTED})"
    return name.value


def _described(shown: ShownFigure, article: bool = True) -> str:
    """Return a quadrilateral's best name, "another quadrilateral" when it has none of the five,
    with "a" before it if ``article``: none of the five starts with a vowel."""
    name = None if isinstance(shown.figure, CutFigure) else figure_name(shown.figure)
    if name is None or name is FigureName.QUADRILATERAL:
        return "another quadrilateral" if article else "quadrilateral"
    return f"a {name.value}" if article else name.value


def _listed(items: Sequence[str]) -> str:
    """Return ``items`` as a sentence lists them: "a", "a and b", or "a, b, and c"."""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _a(name: FigureName) -> str:
    """Return a name with "a" or "an" before it: "a square", "an octagon"."""
    return f"an {name.value}" if name.value[0] in "aeiou" else f"a {name.value}"
