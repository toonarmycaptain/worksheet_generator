"""
What a sorting figures question shows: its question, the labels under its figures, its groups'
boxes, a set's rules, statements to judge and names to circle, the blanks of a list to fill in,
tables of objects' groups, its written choices, the answer key's entry, the word list a written
name question uses, and on a self-check tiles sheet, its tile question.
"""

from collections.abc import Iterable, Sequence
from typing import assert_never

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.cut_figures.representation import (
    cut_question_text,
    cut_solution,
    piece_names_text,
    sections_text,
)
from core.drawn_objects import OBJECT_NAMES, DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figure_groups.representation import (
    claim_text,
    groups_labels,
    groups_list,
    groups_question_text,
    groups_solution,
)
from core.figures.attributes import FigureName
from core.figures.flat import ShownFigure
from core.figures.real_objects import ShownObject
from core.figures.solid_views import ShownSolid
from core.figures.solids import SolidKind, SolidName, solid_name
from core.figures.trait_words import COUNT_WORDS, PART_WORDS, rule_words
from core.figures.traits import Name, Shown, Trait
from core.self_check_tiles import TileQuestion
from core.sorting_figures.data import (
    FLAT_NAMES,
    OBJECT_SOLID_NAMES,
    SOLID_NAMES,
    BothSetsQuestionData,
    ChecksQuestionData,
    Classification,
    CountPartsQuestionData,
    DimensionsForm,
    DimensionsQuestionData,
    Drawn,
    Group,
    GroupList,
    GroupStatement,
    Heading,
    HowManyQuestionData,
    Item,
    ListsQuestionData,
    NameQuestionData,
    NotKindQuestionData,
    ObjectsQuestionData,
    QuestionType,
    RuleForm,
    SortForm,
    SortingFiguresQuestionData,
    SortingRuleQuestionData,
    SortQuestionData,
    StatementsForm,
    StatementsQuestionData,
    TableQuestionData,
)

# A table's box: text, a check mark (``CHECK_MARK``), or nothing
type Cell = str | bool | None

SORTING_FIGURES_NAME = "Sorting Shapes and Solids"
QUESTION_TYPE_NAMES = {
    QuestionType.NAME: "Name the figure",
    QuestionType.LISTS: "Group the figures",
    QuestionType.HOW_MANY: "Count figures with an attribute",
    QuestionType.STATEMENTS: "True statements about a group",
    QuestionType.WHICH_FITS: "Fit two sets, or not a prism",
    QuestionType.OBJECTS: "Classify real objects",
    QuestionType.COUNT_PARTS: "Count faces, edges, and vertices",
    QuestionType.FLAT_OR_SOLID: "Two- or three-dimensional",
    QuestionType.TABLE: "Sort into a 2\N{MULTIPLICATION SIGN}2 table",
    QuestionType.CHECKS: "Tick attributes in a table",
    QuestionType.SORTING_RULE: "Find the sorting rule",
    QuestionType.SORT: "Sort the figures",
    QuestionType.CUT: "Shapes in a cut figure",
    QuestionType.GROUPS: "Groups by attributes",
}
CHECK_MARK = True  # a checks table's checked box, which render draws as a check mark
SET_LETTERS = ("A", "B")
DRAWN_NAMES = {Drawn.FLAT: "Flat shapes", Drawn.SOLIDS: "Solids", Drawn.OBJECTS: "Real objects"}
FIGURE_LETTERS = ("V", "W", "X", "Y", "Z")  # under a row of five figures
GROUP_LETTERS = ("X", "Y")
TRUE_FALSE = ("True", "False")
CLASSIFICATION_TITLE = "Classifications"
CLASSIFICATION_HEADINGS = ("Group", "Object")
OBJECTS_HEADINGS = ("Object", "Group")  # a written objects question's table
# The words a written objects question's groups are written in, every kind an object can be
OBJECT_GROUP_WORDS = tuple(
    kind.value for kind in (SolidKind.PRISM, SolidKind.CYLINDER, SolidKind.CONE, SolidKind.SPHERE)
)

# An object's label where its own name would say its shape
_OBJECT_LABELS = {
    DrawnObject.NUMBER_CUBE: "dice",
    DrawnObject.ICE_CREAM_CONE: "ice cream",
    # the ancient Egyptian word for a pyramid: "pyramid" would give the shape away
    DrawnObject.STONE_PYRAMID: "stone mer",
}

_NAME_CHOICES = (
    "Which name best describes this figure?",
    "What is the best name for this figure?",
    "Which word best describes the figure shown?",
)
_NAME_WRITTEN = ("Write the name that best describes this figure.", *_NAME_CHOICES[1:])
_OBJECT_NAME_CHOICES = (
    "Which name best describes the shape of this {object}?",
    "What is the best name for the shape of the {object}?",
    "Which figure has the same shape as the {object}?",
)
_OBJECT_NAME_WRITTEN = (
    "Write the name that best describes the shape of this {object}.",
    *_OBJECT_NAME_CHOICES[1:],
)
_LISTS_CHOICES = (
    "The {things} shown can be sorted into groups. Which list shows a correct way to group "
    "the {things}?",
    "The {things} shown can be sorted into groups. Which of these shows a correct way to group "
    "these {things}?",
)
_LISTS_WRITTEN = (
    "The {things} shown can be sorted into groups. Write how many {things} belong in each group.",
    "Sort these {things} into groups. Write the number in each group. Some groups may have 0.",
)
_HOW_MANY = (
    "How many of the {things} {trait}?",
    "{count} {things} are shown. How many of them {trait}?",
    "How many of these {things} {trait}?",
)
_STATEMENTS_CHOICES = (
    "A group of {things} is shown. Which statement appears to be true about all the {things} "
    "in the group?",
    "Which statement is true about every one of these {things}?",
)
_TWO_CHOICES = (
    "A group of {things} is shown. Which statements appear to be true about the group of "
    "{things}? Circle the TWO correct answers.",
    "Which TWO statements are true about all of these {things}? Circle the TWO correct answers.",
)
_GROUPS_CHOICES = (
    "Some {things} are sorted into two groups. Which statement about the {things} is true?",
    "The {things} shown are sorted into Group X and Group Y. Which statement is true?",
)
_STATEMENTS_WRITTEN = (
    "A group of {things} is shown. Circle True or False for each statement.",
    "Is each statement about these {things} true or false? Circle one.",
)
_GROUPS_WRITTEN = (
    "Some {things} are sorted into two groups. Circle True or False for each statement.",
    "The {things} shown are sorted into Group X and Group Y. Is each statement true or false? "
    "Circle one.",
)
_BOTH_CHOICES = (
    "{person} sorts three-dimensional figures into two sets as described. Which figure can "
    "{person} sort into both Set 1 and Set 2?",
    "{person} puts three-dimensional figures into two sets by their attributes. Which figure "
    "could {person} put into both sets?",
)
_BOTH_WRITTEN = (
    "{person} sorts three-dimensional figures into two sets as described. Circle the figure "
    "{person} can sort into both Set 1 and Set 2.",
    "{person} puts three-dimensional figures into two sets by their attributes. Circle the "
    "figure {person} could put into both sets.",
)
_NOT_CHOICES = (
    "Which figure is NOT a {kind}?",
    "Which figure CANNOT be classified as a {kind}?",
)
_NOT_WRITTEN = (
    "Circle the figure that is NOT a {kind}.",
    "One of these figures CANNOT be classified as a {kind}. Circle it.",
)
_OBJECTS_CHOICES = (
    "The objects shown can be classified into groups based on their shape. Which table best "
    "represents the classifications for these objects?",
    "These objects can be sorted into groups by their shape. Which table shows a correct way "
    "to sort them?",
)
_OBJECTS_WRITTEN = (
    "The objects shown can be classified into groups based on their shape. Write the group each "
    "object belongs in: {words}.",
    "Sort these objects into groups by their shape. Write each object's group: {words}.",
)
_COUNT_PARTS = (
    "How many {part} does this figure have?",
    "How many {part} does this {name} have?",
    "This figure is {a_name}. How many {part} does it have?",
)
_DIMENSIONS_CHOICES = (
    "Which figures are {dimensions}?",
    "A group of figures is shown. Which of the figures are {dimensions}?",
)
_DIMENSIONS_WRITTEN = (
    "Circle the figures that are {dimensions}.",
    "Circle every figure in the group that is {dimensions}.",
)
_DIMENSIONS_HOW_MANY = (
    "How many of these figures are {dimensions}?",
    "A group of figures is shown. How many of the figures are {dimensions}?",
)
_TABLE_CHOICES = (
    "Sort the {things} into groups by their attributes. Which table shows each {thing} in the "
    "correct box?",
    "Which table sorts the {things} correctly by their attributes?",
)
_TABLE_WRITTEN = (
    "Sort the {things} into groups by their attributes. Write each {item} in the correct box.",
    "Write each {item} in the box of the table where it belongs.",
)
_TABLE_SPARE = " Not every {item} is used."
_CHECKS_CHOICES = (
    "A table shows the attributes of some {things}, with a check mark for each attribute "
    "{a_thing} has. Which table is correct?",
    "Which table correctly shows the attributes of each {thing} with a check mark?",
)
_CHECKS_WRITTEN = (
    "Put a check mark in each box where the {thing} has the attribute.",
    "Complete the table. Put a check mark for each attribute the {thing} has.",
)
_RULE_CHOICES = (
    "The {things} in Set A have an attribute that the {things} in Set B do not have. Which is "
    "the best description of it?",
    "The {things} are sorted into two sets. Which describes all the {things} in Set A and none "
    "of the {things} in Set B?",
)
_RULE_WRITTEN = (
    "The {things} in Set A have an attribute that the {things} in Set B do not have. Circle the "
    "words that complete the sentence.",
    "The {things} are sorted into two sets. Circle the words that complete the sentence.",
)
_RULES_WRITTEN = (
    "Some {things} are sorted into two groups. Circle the words that complete each sentence.",
    "How were the {things} sorted? Circle the words that complete each sentence.",
)
_RULE_SENTENCE = "Only the {things} in {group}"
_BOXES_CHOICES = (
    "Which {things} {trait}?",
    "The {things} are sorted into two groups. Which {things} {trait}?",
)
_BOXES_WRITTEN = (
    "Sort the {things}. Write each {item} in the correct box.",
    "Write the {item} of each {thing} in the box where it belongs.",
)
_VENN_CHOICES = (
    "The {things} are sorted into the Venn diagram. Which {things} belong where the circles "
    "overlap?",
    "Which {things} belong in both circles of the Venn diagram?",
)
_VENN_WRITTEN = (
    "Sort the {things} into the Venn diagram. Write each {item} where it belongs. Anything that "
    "fits neither circle goes outside them.",
    "Write the {item} of each {thing} in the Venn diagram. Some go outside both circles.",
)
_OWN_WRITTEN = (
    "Sort the {things} into two groups by an attribute. Write the rule for each group and the "
    "{item}s of its {things}.",
    "Choose an attribute and sort the {things} into two groups by it. Write each group's rule "
    "and the {item}s of its {things}.",
)
_OWN_LABELS = ("Group 1", "Group 2")
_VENN_PLACES = ("outside both circles", "{first} only", "{second} only", "both")

# What all the figures, or how many of them, are or have: "are polygons"
_TRAITS = {
    Trait.POLYGON: "are polygons",
    Trait.QUADRILATERAL: "are quadrilaterals",
    Trait.PARALLELOGRAM: "are parallelograms",
    Trait.EQUAL_SIDES: "have equal side lengths",
    Trait.MORE_SIDES: "are polygons with more than 3 sides",
    Trait.NO_VERTICES: "have no vertices",
    Trait.PRISM: "are prisms",
    Trait.PYRAMID: "are pyramids",
    Trait.CYLINDER: "are cylinders",
    Trait.CONE: "are cones",
    Trait.RECTANGULAR_PRISM: "are rectangular prisms",
    Trait.TRIANGULAR_FACE: "have at least one triangular face",
    Trait.RECTANGULAR_FACE: "have at least one rectangular face",
    Trait.TRIANGULAR_BASE: "have at least one triangular base",
    Trait.CIRCULAR_BASE: "have at least one circular base",
    Trait.TWO_BASES: "have exactly 2 bases",
    Trait.ONE_BASE: "have exactly 1 base",
    Trait.MORE_FACES: "have more than 5 faces",
    Trait.CURVED_SURFACE: "have a curved surface",
    Trait.POLYGON_BASE: "have at least one polygon base",
}
# Said of objects, which are shaped like solids, not solids
_OBJECT_TRAITS = {
    Trait.PRISM: "are shaped like prisms",
    Trait.PYRAMID: "are shaped like pyramids",
    Trait.CYLINDER: "are shaped like cylinders",
    Trait.CONE: "are shaped like cones",
    Trait.RECTANGULAR_PRISM: "are shaped like rectangular prisms",
}
_TRAITS |= {trait: f"have {words}" for trait, words in COUNT_WORDS.items()}
_PLURALS: dict[Group | SolidName, str] = {FigureName.RHOMBUS: "rhombuses"}
_DIMENSIONS = {True: "three-dimensional", False: "two-dimensional"}
# The five quadrilaterals' names, as the answer key lists them for one that's none of them
_FIVE = "a square, rectangle, rhombus, parallelogram, or trapezoid"


def object_label(kind: DrawnObject) -> str:
    """Return the label under an object: its name, or a word for it that doesn't say its
    shape, "dice" for a number cube."""
    return _OBJECT_LABELS.get(kind) or OBJECT_NAMES[kind][0]


def question(data: SortingFiguresQuestionData, choices: bool, tiles: bool = False) -> str:
    """Return the question, worded for lettered choices with ``choices``, for a self-check tiles
    sheet with ``tiles``, else for a written answer. Its figures, groups, sets' rules, statements,
    names to circle or blanks come after it."""
    asked = choices or tiles
    wordings: tuple[str, ...]
    match data:
        case NameQuestionData() if isinstance(data.shown, ShownObject):
            wordings = _OBJECT_NAME_CHOICES if asked else _OBJECT_NAME_WRITTEN
            return _pick(wordings, data.wording).format(object=object_label(data.shown.kind))
        case NameQuestionData():
            wordings = _NAME_CHOICES if asked else _NAME_WRITTEN
        case ListsQuestionData():
            wordings = _LISTS_CHOICES if choices else _LISTS_WRITTEN
            return _pick(wordings, data.wording).format(things=_things(data.figures))
        case HowManyQuestionData():
            return _pick(_HOW_MANY, data.wording).format(
                things=_things(data.figures),
                count=len(data.figures),
                trait=trait_text(data.trait, _objects(data.figures)),
            )
        case StatementsQuestionData():
            return _statements_question(data, choices)
        case BothSetsQuestionData():
            wordings = _BOTH_CHOICES if choices else _BOTH_WRITTEN
            return _pick(wordings, data.wording).format(person=data.person)
        case NotKindQuestionData():
            wordings = _NOT_CHOICES if choices else _NOT_WRITTEN
            return _pick(wordings, data.wording).format(kind=data.kind.value)
        case ObjectsQuestionData():
            wordings = _OBJECTS_CHOICES if choices else _OBJECTS_WRITTEN
            return _pick(wordings, data.wording).format(words=_listed(OBJECT_GROUP_WORDS, "or"))
        case CountPartsQuestionData():
            return _count_parts_question(data)
        case DimensionsQuestionData():
            if data.form is DimensionsForm.HOW_MANY:
                wordings = _DIMENSIONS_HOW_MANY
            else:
                wordings = _DIMENSIONS_CHOICES if choices else _DIMENSIONS_WRITTEN
            return _pick(wordings, data.wording).format(dimensions=_DIMENSIONS[data.solid])
        case TableQuestionData() | ChecksQuestionData() | SortingRuleQuestionData():
            return _table_question(data, choices)
        case SortQuestionData():
            return _sort_question(data, choices)
        case CutQuestionData():
            return cut_question_text(data, choices)
        case GroupsQuestionData():
            return groups_question_text(data, choices)
        case _:
            assert_never(data)
    return _pick(wordings, data.wording)


def _table_question(
    data: TableQuestionData | ChecksQuestionData | SortingRuleQuestionData, choices: bool
) -> str:
    """Return a 2-by-2 table, checks or sorting rule question, for choices or written."""
    shown = (
        [each for group in data.groups for each in group]
        if isinstance(data, SortingRuleQuestionData)
        else [each for each in data.items if not isinstance(each, FigureName | SolidName)]
    )
    things, thing = _things(shown), _things(shown)[:-1]
    match data:
        case TableQuestionData():
            if choices:
                return _pick(_TABLE_CHOICES, data.wording).format(things=things, thing=thing)
            item = _item_word(data.items)
            text = _pick(_TABLE_WRITTEN, data.wording)
            if len(data.items) > len(data.answer):
                text += _TABLE_SPARE
            return text.format(things=things, thing=thing, item=item)
        case ChecksQuestionData():
            wordings = _CHECKS_CHOICES if choices else _CHECKS_WRITTEN
            return _pick(wordings, data.wording).format(
                things=things, thing=thing, a_thing=_a(thing)
            )
        case SortingRuleQuestionData():
            if choices:
                wordings = _RULE_CHOICES
            else:
                wordings = _RULE_WRITTEN if data.form is RuleForm.ONE else _RULES_WRITTEN
            return _pick(wordings, data.wording).format(things=things)


def _sort_question(data: SortQuestionData, choices: bool) -> str:
    """Return a sort question, by its form, for choices or written."""
    things, thing = _things(data.figures), _things(data.figures)[:-1]
    item = _item_word(data.figures)
    if data.form is SortForm.VENN:
        wordings = _VENN_CHOICES if choices else _VENN_WRITTEN
    elif data.form is SortForm.OWN:
        wordings = _OWN_WRITTEN
    else:
        wordings = _BOXES_CHOICES if choices else _BOXES_WRITTEN
    trait = trait_text(data.traits[0], _objects(data.figures))
    return _pick(wordings, data.wording).format(things=things, thing=thing, item=item, trait=trait)


def _statements_question(data: StatementsQuestionData, choices: bool) -> str:
    """Return a statements question, by its form, for choices or for circling True or False."""
    if not choices:
        written = _GROUPS_WRITTEN if data.form is StatementsForm.GROUPS else _STATEMENTS_WRITTEN
        wordings = written
    else:
        wordings = {
            StatementsForm.ALL: _STATEMENTS_CHOICES,
            StatementsForm.TWO: _TWO_CHOICES,
            StatementsForm.GROUPS: _GROUPS_CHOICES,
        }[data.form]
    shown = [each for group in data.groups for each in group]
    return _pick(wordings, data.wording).format(things=_things(shown))


def _count_parts_question(data: CountPartsQuestionData) -> str:
    """Return a count parts question: a solid may be called by its name, a flat figure never,
    since its name says how many sides it has."""
    part = PART_WORDS[data.part][1]
    if isinstance(data.shown, ShownFigure):
        return _COUNT_PARTS[0].format(part=part)
    name = _named(data.shown)
    text = _pick(_COUNT_PARTS, data.wording)
    return text.format(part=part, name=name.value, a_name=_a(name.value))


def trait_text(trait: Trait, objects: bool = False) -> str:
    """Return what figures with ``trait`` are or have, "are polygons", or with ``objects``, what
    objects are shaped like, "are shaped like prisms"."""
    return (_OBJECT_TRAITS.get(trait) if objects else None) or _TRAITS[trait]


def statement_text(statement: GroupStatement, objects: bool = False) -> str:
    """Return a statement about every figure in a group, or in Group X or Group Y: "All the
    figures are polygons.", "All the objects in Group Y have a curved surface."."""
    things = "objects" if objects else "figures"
    where = "" if statement.group is None else f" in Group {GROUP_LETTERS[statement.group]}"
    return f"All the {things}{where} {trait_text(statement.trait, objects)}."


def rule_text(trait: Trait) -> str:
    """Return a set's rule, said of one figure: "has at least 1 triangular base"."""
    return rule_words(trait)


def set_rules(data: SortingFiguresQuestionData) -> tuple[str, ...]:
    """Return a both sets question's sets with their rules, a line each: "Set 1: has at least 1
    triangular base"; none for any other."""
    if not isinstance(data, BothSetsQuestionData):
        return ()
    return tuple(f"Set {index + 1}: {rule_text(rule)}" for index, rule in enumerate(data.rules))


def figures(data: SortingFiguresQuestionData) -> tuple[Shown, ...]:
    """Return the figures a question shows in a row, in order: none for a statements question in
    the groups form, which shows its groups in boxes (see ``groups``), or a both sets question."""
    match data:
        case NameQuestionData() | CountPartsQuestionData():
            return (data.shown,)
        case CutQuestionData():
            return (data.figure,)
        case GroupsQuestionData():
            return data.figures
        case ListsQuestionData() | HowManyQuestionData() | NotKindQuestionData():
            return data.figures
        case DimensionsQuestionData():
            return data.figures
        case ObjectsQuestionData():
            return data.objects
        case StatementsQuestionData() if data.form is not StatementsForm.GROUPS:
            return data.groups[0]
        case StatementsQuestionData() | BothSetsQuestionData() | SortingRuleQuestionData():
            return ()
        case TableQuestionData() | ChecksQuestionData():
            return tuple(
                each for each in data.items if not isinstance(each, FigureName | SolidName)
            )
        case SortQuestionData():
            return data.figures
        case _:
            assert_never(data)


def groups(data: SortingFiguresQuestionData) -> tuple[tuple[Shown, ...], ...]:
    """Return the groups a question shows in boxes, one under another: a statements question's
    in the groups form, Group X then Group Y, or a sorting rule question's; none for any
    other."""
    if isinstance(data, StatementsQuestionData) and data.form is StatementsForm.GROUPS:
        return data.groups
    if isinstance(data, SortingRuleQuestionData):
        return data.groups
    return ()


def group_labels(data: SortingFiguresQuestionData) -> tuple[str, ...]:
    """Return the labels beside ``groups``' boxes, in order: Group X and Group Y, or for a
    sorting rule question Set A and Set B, or with two rules Group A and Group B."""
    if isinstance(data, SortingRuleQuestionData):
        return tuple(_rule_group(data, index) for index in range(len(data.groups)))
    return tuple(f"Group {letter}" for letter in GROUP_LETTERS[: len(groups(data))])


def _rule_group(data: SortingRuleQuestionData, index: int) -> str:
    """Return a sorting rule question's group's label: "Set A", or with two rules "Group A"."""
    word = "Set" if data.form is RuleForm.ONE else "Group"
    return f"{word} {SET_LETTERS[index]}"


def figure_letters(count: int) -> tuple[str, ...]:
    """Return the letters of ``count`` figures in a row, ending at Z: "V" to "Z" for five, so
    they never look like a choice's letter."""
    return tuple(chr(ord("Z") - count + 1 + index) for index in range(count))


def heading_text(heading: Heading, objects: bool = False) -> str:
    """Return a table's heading, a box's or a Venn diagram's label, said of one figure or with
    ``objects`` of one object: "Has no curved surface", "Is shaped like a prism"."""
    return _capitalized(rule_words(heading.trait, heading.has, objects))


def item_words(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the names a written 2-by-2 table question gives to write in its boxes, in a box
    of their own; none for any other, or when its items are figures shown."""
    if choices or not isinstance(data, TableQuestionData):
        return ()
    return tuple(
        _capitalized(each.value) for each in data.items if isinstance(each, FigureName | SolidName)
    )


def grid(data: SortingFiguresQuestionData, option: object = None) -> tuple[tuple[Cell, ...], ...]:
    """
    Return a 2-by-2 table or checks question's table, row by row, its first row and column
    headings: filled in as ``option``, a choice or the answer, or with ``option`` ``None``
    left blank to fill in. A box holds an item's name, letter or object's label, ``CHECK_MARK``
    for a check mark, or ``None`` when empty. Any other question has none.
    """
    match data:
        case TableQuestionData():
            objects = _objects([each for each in data.items if isinstance(each, ShownObject)])
            boxes = option if isinstance(option, tuple) else None
            header: tuple[Cell, ...] = ("", *(heading_text(each, objects) for each in data.columns))
            rows = tuple(
                (
                    heading_text(heading, objects),
                    *(
                        None if boxes is None else _item_text(data, boxes[row * 2 + column])
                        for column in range(2)
                    ),
                )
                for row, heading in enumerate(data.rows)
            )
            return (header, *rows)
        case ChecksQuestionData():
            objects = _objects([each for each in data.items if isinstance(each, ShownObject)])
            marks = option if isinstance(option, tuple) else None
            header = ("", *(_item_text(data, index) for index in range(len(data.items))))
            return (
                header,
                *(
                    (
                        heading_text(Heading(trait), objects),
                        *(
                            CHECK_MARK if marks is not None and marks[row][column] else None
                            for column in range(len(data.items))
                        ),
                    )
                    for row, trait in enumerate(data.traits)
                ),
            )
        case _:
            return ()


def choices_are_grids(data: SortingFiguresQuestionData, choices: bool) -> bool:
    """Return whether a multiple-choice question's choices are tables drawn by ``grid``."""
    return choices and isinstance(data, TableQuestionData | ChecksQuestionData)


def rule_sentences(
    data: SortingFiguresQuestionData, choices: bool
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Return a written sorting rule question's sentences, each its start and the phrases to
    circle one of to end it: "Only the figures in Set A", "have no vertices"; none for any
    other, or as multiple choice."""
    if choices or not isinstance(data, SortingRuleQuestionData):
        return ()
    shown = [each for group in data.groups for each in group]
    objects = _objects(shown)
    return tuple(
        (
            _RULE_SENTENCE.format(things=_things(shown), group=_rule_group(data, index)),
            tuple(trait_text(trait, objects) for trait in options),
        )
        for index, options in enumerate(data.options)
    )


def sort_boxes(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the labels of a written sort question's two boxes to write in: figures with the
    trait and without it, or for a rule of the student's own, Group 1 and Group 2, each box
    with a line for its rule (see ``own_rule``); none for any other."""
    if choices or not isinstance(data, SortQuestionData) or data.form is SortForm.VENN:
        return ()
    if data.form is SortForm.OWN:
        return _OWN_LABELS
    objects = _objects(data.figures)
    trait = data.traits[0]
    return (heading_text(Heading(trait), objects), heading_text(Heading(trait, False), objects))


def own_rule(data: SortingFiguresQuestionData) -> bool:
    """Return whether a sort question's boxes each have a line to write the group's rule on."""
    return isinstance(data, SortQuestionData) and data.form is SortForm.OWN


def venn_labels(data: SortingFiguresQuestionData) -> tuple[str, ...]:
    """Return a sort question's Venn diagram's circles' labels, in order; none for any other."""
    if not isinstance(data, SortQuestionData) or data.form is not SortForm.VENN:
        return ()
    objects = _objects(data.figures)
    return tuple(heading_text(Heading(trait), objects) for trait in data.traits)


def _item_word(items: Sequence[Item]) -> str:
    """Return what a student writes for an item: a "name", or an object's or a figure's
    "letter"."""
    if items and isinstance(items[0], FigureName | SolidName | ShownObject):
        return "name"
    return "letter"


def _item_text(data: TableQuestionData | ChecksQuestionData, index: int) -> str:
    """Return how a table shows its item at ``index``: its name, an object's label, or a
    figure's letter."""
    item = data.items[index]
    if isinstance(item, FigureName | SolidName):
        return _capitalized(item.value)
    if isinstance(item, ShownObject):
        return _capitalized(object_label(item.kind))
    return figure_letters(len(data.items))[index]


def _shown_list(shown: Sequence[Shown], positions: Sequence[int]) -> str:
    """Return figures shown in a row as a choice or the key lists them: their letters,
    "Figures W and Y", or objects' labels, "Can and globe"; "none" for no figure."""
    if not positions:
        return "none"
    objects = [shown[index] for index in positions]
    if all(isinstance(each, ShownObject) for each in objects):
        labels = [object_label(each.kind) for each in objects if isinstance(each, ShownObject)]
        return _capitalized(_listed(labels, "and"))
    return _figure_list(positions, len(shown))


def figures_are_choices(data: SortingFiguresQuestionData, choices: bool) -> bool:
    """Return whether a question's figures are its lettered choices: a not a prism or pyramid
    question, as multiple choice."""
    return choices and isinstance(data, NotKindQuestionData)


def labels(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """
    Return the labels under a question's figures, in order: the letters of the figures a flat or
    solid question, a table, a sort or a groups question asks about, which choices and the answer
    key name; each object's name; or none, as when the figures are the choices, lettered as
    choices are.
    """
    shown = figures(data)
    if isinstance(data, DimensionsQuestionData) and data.form is DimensionsForm.WHICH:
        return tuple(f"Figure {letter}" for letter in FIGURE_LETTERS[: len(shown)])
    if isinstance(data, GroupsQuestionData) and not _objects(shown):
        return groups_labels(data)
    lettered = isinstance(data, TableQuestionData | ChecksQuestionData | SortQuestionData)
    if lettered and not _objects(shown):
        return tuple(f"Figure {letter}" for letter in figure_letters(len(shown)))
    if figures_are_choices(data, choices):
        return ()
    return _object_names(shown)


def statements(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the statements a written statements question has the student circle True or
    False beside; none for any other, or as multiple choice, where they're the choices."""
    if choices or not isinstance(data, StatementsQuestionData):
        return ()
    objects = _objects([each for group in data.groups for each in group])
    return tuple(statement_text(each, objects) for each in data.statements)


def words_to_circle(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the names a written both sets question has the student circle one of; none for
    any other."""
    if choices or not isinstance(data, BothSetsQuestionData):
        return ()
    return tuple(_capitalized(name.value) for name in data.names)


def list_blanks(data: SortingFiguresQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the groups a written lists question has the student write a count beside, each
    as it follows its blank, "triangles"; none for any other."""
    if choices or not isinstance(data, ListsQuestionData):
        return ()
    return tuple(_plural(group) for group in data.groups)


def objects_table(data: SortingFiguresQuestionData, choices: bool) -> tuple[tuple[str, str], ...]:
    """Return the rows of the table a written objects question has the student fill in, each
    object's name and a blank for its group; none for any other."""
    if choices or not isinstance(data, ObjectsQuestionData):
        return ()
    return tuple((_capitalized(object_label(each.kind)), "") for each in data.objects)


def classification_rows(
    classification: Classification, data: ObjectsQuestionData
) -> tuple[tuple[str, str], ...]:
    """Return a table of objects' groups as a choice shows it: each group's word, "Prism", and
    its objects' names, "Eraser, Toolbox"."""
    return tuple(
        (
            _capitalized(word.value),
            ", ".join(_capitalized(object_label(data.objects[index].kind)) for index in positions),
        )
        for word, positions in classification.rows
    )


def choices_are_tables(data: SortingFiguresQuestionData, choices: bool) -> bool:
    """Return whether a multiple-choice question's choices are tables of objects' groups."""
    return choices and isinstance(data, ObjectsQuestionData)


def answer_line(data: SortingFiguresQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a written question's answer goes on a line after its figures: a name or a
    count to write, a cut figure's sections or pieces' names, or groups' numbers. The rest are
    answered by circling, or in blanks or a table."""
    if choices or tiles:
        return False
    match data:
        case NameQuestionData() | HowManyQuestionData() | CountPartsQuestionData():
            return True
        case CutQuestionData() | GroupsQuestionData():
            return True
        case DimensionsQuestionData():
            return data.form is DimensionsForm.HOW_MANY
        case _:
            return False


def uses_word_list(data: SortingFiguresQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a question's answer is a name to write, which ``word_list`` holds: a
    name question's, or a cut figure question's about a puzzle's pieces."""
    if choices or tiles:
        return False
    if isinstance(data, CutQuestionData):
        return data.form is CutForm.NAMES
    return isinstance(data, NameQuestionData)


def word_list(questions: Iterable[SortingFiguresQuestionData]) -> tuple[str, ...]:
    """
    Return the names a sheet's written name questions are answered from: every flat figure's,
    if one shows a flat figure or names a puzzle's pieces; every solid's, if one shows a solid,
    else every object's shape's, if one shows an object.
    """
    asked = list(questions)
    shown = [each.shown for each in asked if isinstance(each, NameQuestionData)]
    names: list[Name] = []
    if any(isinstance(each, CutQuestionData) for each in asked) or any(
        isinstance(each, ShownFigure) for each in shown
    ):
        names += FLAT_NAMES
    if any(isinstance(each, ShownSolid) for each in shown):
        names += SOLID_NAMES
    elif any(isinstance(each, ShownObject) for each in shown):
        names += OBJECT_SOLID_NAMES
    return tuple(name.value for name in names)


def solution(data: SortingFiguresQuestionData, choices: bool = False) -> str:
    """Return the answer key's entry: the answer, and why. With ``choices``, the key's correct
    letters come before it, so a question whose figures are its choices gives only why."""
    match data:
        case NameQuestionData() if data.answer is FigureName.QUADRILATERAL:
            return f"quadrilateral (it does not appear to be {_FIVE})"
        case NameQuestionData():
            return data.answer.value
        case ListsQuestionData() if choices:
            return group_list_text(data.answer)
        case ListsQuestionData():
            counts = {each.group: each.count for each in data.answer.counts}
            return ", ".join(_counted(group, counts.get(group, 0)) for group in data.groups)
        case HowManyQuestionData():
            return str(len(data.answer))
        case StatementsQuestionData() if choices:
            objects = _objects([each for group in data.groups for each in group])
            return " ".join(statement_text(data.statements[each], objects) for each in data.answer)
        case StatementsQuestionData():
            return ", ".join(
                f"{index + 1} {TRUE_FALSE[0] if index in data.answer else TRUE_FALSE[1]}"
                for index in range(len(data.statements))
            )
        case BothSetsQuestionData():
            first, second = (rule_text(rule) for rule in data.rules)
            return f"{data.answer.value} (it {first} and {second})"
        case NotKindQuestionData():
            return _not_kind_solution(data)
        case ObjectsQuestionData():
            return "; ".join(
                f"{word}: {objects}" for word, objects in classification_rows(data.answer, data)
            )
        case CountPartsQuestionData():
            return _count_parts_solution(data)
        case DimensionsQuestionData() if data.form is DimensionsForm.HOW_MANY:
            return str(len(data.answer))
        case DimensionsQuestionData():
            kind = "solids" if data.solid else "flat figures"
            return f"{_figure_list(data.answer)} (the {kind})"
        case TableQuestionData():
            return _table_solution(data)
        case ChecksQuestionData():
            objects = _objects(figures(data))
            return "; ".join(
                f"{heading_text(Heading(trait), objects)}: "
                + (", ".join(_item_text(data, index) for index, mark in enumerate(row) if mark))
                for trait, row in zip(data.traits, data.answer, strict=True)
            )
        case SortingRuleQuestionData():
            return _rule_solution(data)
        case SortQuestionData():
            return _sort_solution(data)
        case CutQuestionData():
            return cut_solution(data)
        case GroupsQuestionData():
            return groups_solution(data, choices, _object_names(data.figures))
        case _:
            assert_never(data)


def _table_solution(data: TableQuestionData) -> str:
    """Return a 2-by-2 table question's answer key entry: each box's headings and item, and
    the item left over."""
    objects = _objects(figures(data))
    boxes = [
        f"{heading_text(row, objects)}, {heading_text(column, objects).lower()}: "
        f"{_item_text(data, data.answer[index * 2 + place])}"
        for index, row in enumerate(data.rows)
        for place, column in enumerate(data.columns)
    ]
    spare = [
        _item_text(data, index) for index in range(len(data.items)) if index not in data.answer
    ]
    if spare:
        boxes.append(f"not used: {spare[0]}")
    return "; ".join(boxes)


def _rule_solution(data: SortingRuleQuestionData) -> str:
    """Return a sorting rule question's answer key entry: each rule, as its sentence ends."""
    shown = [each for group in data.groups for each in group]
    objects = _objects(shown)
    return "; ".join(
        f"{_RULE_SENTENCE.format(things=_things(shown), group=_rule_group(data, index))} "
        f"{trait_text(trait, objects)}"
        for index, trait in enumerate(data.answer)
    )


def _sort_solution(data: SortQuestionData) -> str:
    """Return a sort question's answer key entry: each box's or each place's figures, or for a
    rule of the student's own, an example."""
    objects = _objects(data.figures)

    def placed(place: int) -> str:
        return _shown_list(data.figures, [i for i, each in enumerate(data.answer) if each == place])

    if data.form is SortForm.VENN:
        first, second = (heading_text(Heading(each), objects).lower() for each in data.traits)
        return "; ".join(
            f"{_VENN_PLACES[place].format(first=first, second=second)}: {placed(place)}"
            for place in (1, 3, 2, 0)
        )
    trait = data.traits[0]
    text = (
        f"{heading_text(Heading(trait), objects)}: {placed(1)}; "
        f"{heading_text(Heading(trait, False), objects).lower()}: {placed(0)}"
    )
    return f"Answers vary. For example: {text}" if data.form is SortForm.OWN else text


def _not_kind_solution(data: NotKindQuestionData) -> str:
    """Return a not a prism or pyramid question's answer key entry: what the figure is, and that
    the others are of the kind, a cube too."""
    odd = data.figures[data.answer]
    assert isinstance(odd, ShownSolid)  # a not a prism or pyramid question shows solids
    kind = data.kind.value
    text = f"the {_named(odd).value}; the others are {kind}s"
    cube = any(
        isinstance(each, ShownSolid) and solid_name(each.solid) is SolidName.CUBE
        for each in data.figures
    )
    return f"{text} (a cube is a prism)" if cube and data.kind is SolidKind.PRISM else text


def _count_parts_solution(data: CountPartsQuestionData) -> str:
    """Return a count parts question's answer key entry: the count, and the figure's name."""
    singular, plural = PART_WORDS[data.part]
    if isinstance(data.shown, ShownFigure):
        return str(data.answer)
    name = _named(data.shown).value
    part = singular if data.answer == 1 else plural
    return f"{data.answer} ({_a(name)} has {data.answer} {part})"


def choice_text(option: object, data: SortingFiguresQuestionData) -> str | None:
    """Return a written choice of ``data``'s: a name, a list of groups, a count, a statement, a
    list of figures, a cut figure's sections or a puzzle's pieces' names; or ``None`` for a
    figure or a table to choose, drawn."""
    match option:
        case Sections():
            return sections_text(option.positions)
        case PieceNames():
            return piece_names_text(option)
        case GroupClaim():
            assert isinstance(data, GroupsQuestionData)  # only its choices are statements of groups
            return claim_text(option, _object_names(data.figures))
        case FigureName() | SolidName():
            return _capitalized(option.value)
        case GroupList():
            return group_list_text(option)
        case GroupStatement():
            assert isinstance(data, StatementsQuestionData)  # only its choices are statements
            objects = _objects([each for group in data.groups for each in group])
            return statement_text(option, objects)
        case Trait():
            assert isinstance(data, SortingRuleQuestionData)  # only its choices are traits
            objects = _objects([each for group in data.groups for each in group])
            return f"They {trait_text(option, objects)}."
        case tuple() if choices_are_grids(data, True):
            return None
        case tuple() if isinstance(data, SortQuestionData):
            return _shown_list(data.figures, option)
        case tuple():
            return _figure_list(option)
        case int() if not isinstance(option, bool) and not figures_are_choices(data, True):
            return str(option)
        case _:
            return None


def group_list_text(answer: GroupList) -> str:
    """Return a way of grouping figures, as a choice gives it: "1 triangle, 3 quadrilaterals,
    and 1 pentagon"."""
    return _listed([_counted(each.group, each.count) for each in answer.counts], "and")


# --- tiles


def tile_answer(data: SortingFiguresQuestionData) -> str:
    """Return the answer as a tiles bank shows it: a name or a count."""
    match data:
        case NameQuestionData():
            return data.answer.value
        case HowManyQuestionData() | DimensionsQuestionData():
            return str(len(data.answer))
        case CountPartsQuestionData():
            return str(data.answer)
        case CutQuestionData() if data.form is CutForm.HOW_MANY:
            return str(len(data.answer))
        case GroupsQuestionData():
            return groups_list(data.answer)
        case _:
            raise ValueError(f"{type(data).__name__} has no single answer for a tile.")


def sorting_figures_tile_question(data: SortingFiguresQuestionData) -> TileQuestion:
    """Convert a question's data to a ``TileQuestion``: the prompt is the question, the answer a
    name or a count, and the solution the answer key's entry."""
    return TileQuestion(
        prompt=question(data, choices=False, tiles=True),
        answer=tile_answer(data),
        solution=solution(data),
    )


# --- wording


def _object_names(shown: Sequence[Shown]) -> tuple[str, ...]:
    """Return the labels of ``shown``, when they are objects; else none."""
    if not _objects(shown):
        return ()
    return tuple(object_label(each.kind) for each in shown if isinstance(each, ShownObject))


def _named(shown: ShownSolid) -> SolidName:
    """Return a shown solid's name: every solid a question shows has one."""
    name = solid_name(shown.solid)
    assert name is not None  # the pools' solids are all named
    return name


def _pick(wordings: Sequence[str], wording: int) -> str:
    """Return the wording numbered ``wording``, counting round ``wordings``."""
    return wordings[wording % len(wordings)]


def _objects(shown: Sequence[Shown]) -> bool:
    """Return whether ``shown`` are objects, never mixed with figures."""
    return bool(shown) and isinstance(shown[0], ShownObject)


def _things(shown: Sequence[Shown]) -> str:
    """Return what a question calls what it shows: "objects", or "figures"."""
    return "objects" if _objects(shown) else "figures"


def _plural(group: Group | SolidName) -> str:
    """Return a group's word for more than one: "triangles", "rhombuses"."""
    return _PLURALS.get(group, f"{group.value}s")


def _counted(group: Group | SolidName, count: int) -> str:
    """Return a count of a group's figures: "1 triangle", "3 quadrilaterals", "0 cones"."""
    return f"{count} {group.value if count == 1 else _plural(group)}"


def _figure_list(positions: Sequence[int], count: int = len(FIGURE_LETTERS)) -> str:
    """Return the letters of figures in a row of ``count`` as a choice lists them: "Figure Y
    only", "Figures W and Y", or "Figures V, X, and Z"."""
    letters = [figure_letters(count)[index] for index in positions]
    if len(letters) == 1:
        return f"Figure {letters[0]} only"
    return f"Figures {_listed(letters, 'and')}"


def _listed(items: Sequence[str], joiner: str) -> str:
    """Return ``items`` as a sentence lists them: "a", "a and b", or "a, b, and c"."""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} {joiner} {items[1]}"
    return f"{', '.join(items[:-1])}, {joiner} {items[-1]}"


def _capitalized(text: str) -> str:
    """Return ``text`` with its first letter a capital: "Triangular prism"."""
    return text[0].upper() + text[1:]


def _a(name: str) -> str:
    """Return a name with "a" or "an" before it: "a cube", "an octagonal prism"."""
    return f"an {name}" if name[0] in "aeiou" else f"a {name}"
