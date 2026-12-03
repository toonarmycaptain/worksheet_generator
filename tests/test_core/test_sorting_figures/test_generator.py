"""
Tests for the sorting figures question generator.

Scripted tests replace these functions, as each case says:

- ``random.choice`` returns the last item, or the case's picks.
- ``random.shuffle`` reverses the list, so the figures or choices asked about come last.
- ``random.sample`` takes the first items, in order, or the case's picks.
- ``random.randrange`` returns the case's numbers.
- ``random_solid_pose`` returns the standing pose, so a solid's drawing is no part of a case.

``test_questions_meet_the_rules`` and the tiles tests run the generator for real and check every
question against the rules it promises.
"""

from collections import Counter
from typing import Literal

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, Sections, cut_of, piece_names
from core.drawn_objects import DrawnObject
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.cuts import sections_with
from core.figures.flat import Pose, ShownFigure
from core.figures.real_objects import OBJECT_POSES, ShownObject
from core.figures.shapes import figures_named
from core.figures.solid_shapes import solids_named
from core.figures.solid_views import ShownSolid, SolidPose
from core.figures.solids import Solid, SolidKind, SolidName, solid_attributes
from core.figures.traits import (
    Fit,
    Part,
    Shown,
    Trait,
    holds,
    is_solid,
    name_fit,
    named_fit,
    shown_name,
    solid_of,
)
from core.question import FreeResponse, MultipleChoice
from core.sorting_figures import generator
from core.sorting_figures.data import (
    BothSetsQuestionData,
    ChecksQuestionData,
    Classification,
    CountPartsQuestionData,
    DimensionsForm,
    DimensionsQuestionData,
    Drawn,
    GroupCount,
    GroupList,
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
    SortingFiguresQuestion,
    SortingFiguresQuestionData,
    SortingRuleQuestionData,
    SortQuestionData,
    StatementsForm,
    StatementsQuestionData,
    TableQuestionData,
)
from core.sorting_figures.generator import (
    CUT_TILE_COUNTS,
    HOW_MANY_COUNTS,
    MIXED,
    _box,
    _box_traits,
    _claim_names,
    _count_parts_for,
    _counts_beside,
    _cut,
    _cut_tile_question,
    _cut_tile_sides,
    _gap,
    _group_answers,
    _how_many_kinds,
    _item_forms,
    _key_of,
    _mixes,
    _name_fits,
    _overlap_choices,
    _paired_lists,
    _set_pairs,
    _Settings,
    _sort_kinds,
    _table_pairs,
    _venn_pairs,
    _wrong_checks,
    _wrong_classifications,
    _wrong_names,
    _wrong_part_counts,
    _wrong_tables,
    both_sets_question,
    can_make,
    checks_question,
    count_possible_answers,
    generate_sorting_figures_questions,
    groups_question,
    not_kind_question,
    objects_question,
    part_count,
    shown_group,
    solid_parts,
    sort_question,
    sorting_rule_question,
    table_question,
)
from tests.helpers import (
    LAST,
    choice_returns,
    choose_last,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
    sample_returns,
)

(
    NAME,
    LISTS,
    HOW_MANY,
    STATEMENTS,
    WHICH_FITS,
    OBJECTS,
    COUNT_PARTS,
    FLAT_OR_SOLID,
    TABLE,
    CHECKS,
    SORTING_RULE,
    SORT,
    CUT,
    GROUPS,
) = QuestionType
FLAT, SOLIDS, REAL = Drawn
STANDING = SolidPose()


def _solid(name: SolidName) -> ShownSolid:
    """Return the first solid called ``name``, standing."""
    return ShownSolid(solids_named(name)[0], STANDING)


def _last(name: SolidName) -> ShownSolid:
    """Return the last solid called ``name``, standing: ``random_solid`` under ``choose_last``."""
    return ShownSolid(solids_named(name)[-1], STANDING)


def _object(kind: DrawnObject) -> ShownObject:
    """Return ``kind`` in its last position, as ``choose_last`` picks it."""
    return ShownObject(kind, OBJECT_POSES[kind][-1])


def _stand_solids(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make ``random_solid_pose`` return the standing pose."""
    monkeypatch.setattr(generator, "random_solid_pose", lambda solid: STANDING)


SQUARE = ShownFigure(figures_named(FigureName.SQUARE)[0], Pose(0, False))
CUBE = _solid(SolidName.CUBE)
CONE = _solid(SolidName.CONE)
CYLINDER = _solid(SolidName.CYLINDER)
SPHERE = _solid(SolidName.SPHERE)
HEPTAGONAL_PYRAMID = _solid(SolidName.HEPTAGONAL_PYRAMID)
OCTAGONAL_PRISM = _solid(SolidName.OCTAGONAL_PRISM)


# --- what can be made, and refusals


@pytest.mark.parametrize(
    ("question_type", "drawn", "expected"),
    [
        (NAME, (REAL,), True),
        (LISTS, (FLAT,), True),
        (WHICH_FITS, (SOLIDS,), True),
        (WHICH_FITS, (FLAT, REAL), False),
        (OBJECTS, (REAL,), True),
        (OBJECTS, (FLAT, SOLIDS), False),
        (COUNT_PARTS, (FLAT,), True),
        (COUNT_PARTS, (REAL,), False),
        # flat figures and solids both
        (FLAT_OR_SOLID, (FLAT, SOLIDS), True),
        (FLAT_OR_SOLID, (FLAT, REAL), False),
        (FLAT_OR_SOLID, (SOLIDS,), False),
        # tables, sorting rules and sorting show any kind of figure
        (TABLE, (REAL,), True),
        (CHECKS, (FLAT,), True),
        (SORTING_RULE, (SOLIDS,), True),
        (SORT, (REAL,), True),
        # cut figures are flat only; groups take any kind
        (CUT, (FLAT,), True),
        (CUT, (SOLIDS, REAL), False),
        (GROUPS, (REAL,), True),
        (GROUPS, (SOLIDS,), True),
    ],
)
def test_can_make(question_type: QuestionType, drawn: tuple[Drawn, ...], expected: bool) -> None:
    """Whether a question of ``question_type`` can be made showing only ``drawn``."""
    assert can_make(question_type, drawn) is expected


@pytest.mark.parametrize(
    ("question_types", "drawn", "options", "message"),
    [
        ((), (FLAT,), {}, "A question type is needed."),
        (
            (NAME, OBJECTS, FLAT_OR_SOLID),
            (FLAT,),
            {},
            "These types can't be made from what's drawn: objects, flat_or_solid.",
        ),
        (
            (NAME,),
            (FLAT,),
            {"multiple_choice": True, "distinct_answers": True},
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            (LISTS, STATEMENTS),
            (FLAT,),
            {"distinct_answers": True},
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            (TABLE, CHECKS, SORTING_RULE, SORT),
            (FLAT, SOLIDS, REAL),
            {"distinct_answers": True},
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            (NAME,),
            (REAL,),
            {"distinct_answers": True},
            "These types have 7 different answers, not 12.",
        ),
    ],
)
def test_generate_sorting_figures_questions_errors(
    question_types: tuple[QuestionType, ...],
    drawn: tuple[Drawn, ...],
    options: dict[str, bool],
    message: str,
) -> None:
    """Refusals: no type, a type the figures shown can't make, tiles with choices or with no
    type that has one answer, and more tiles than distinct answers."""
    with pytest.raises(ValueError) as error:
        generate_sorting_figures_questions(12, question_types, drawn, **options)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("question_types", "drawn", "expected"),
    [
        ((NAME,), (FLAT,), 13),
        ((NAME,), (SOLIDS,), 15),
        ((NAME,), (REAL,), 7),
        # a name shared by solids and objects counts once
        ((NAME,), (SOLIDS, REAL), 15),
        ((NAME,), (FLAT, SOLIDS, REAL), 28),
        ((HOW_MANY,), (REAL,), 9),
        ((FLAT_OR_SOLID,), (FLAT, SOLIDS), 9),
        # flat or solid can't be made: none
        ((FLAT_OR_SOLID,), (FLAT,), 0),
        ((COUNT_PARTS,), (FLAT,), 6),
        # solids' counts: 0 to 10, 12, 14, 15, 16, 18, 21, 24
        ((COUNT_PARTS,), (SOLIDS,), 17),
        ((COUNT_PARTS,), (REAL,), 0),
        # counts shared among the counting types count once
        ((HOW_MANY, COUNT_PARTS, FLAT_OR_SOLID), (FLAT, SOLIDS), 18),
        ((NAME, LISTS, STATEMENTS), (REAL,), 7),
        # cut figures' counts: 0 to 3
        ((CUT,), (FLAT,), 4),
        ((CUT,), (SOLIDS,), 0),
        # cut figures and count parts share 3
        ((CUT, COUNT_PARTS), (FLAT,), 9),
        # one, two or all three groups
        ((GROUPS,), (FLAT,), 7),
        ((GROUPS,), (REAL,), 7),
        ((GROUPS,), (FLAT, SOLIDS), 7),
        # 28 names, 18 counts and 7 groups
        (tuple(QuestionType), (FLAT, SOLIDS, REAL), 53),
        ((LISTS, OBJECTS), (FLAT, SOLIDS, REAL), 0),
        ((TABLE, CHECKS, SORTING_RULE, SORT), (FLAT, SOLIDS, REAL), 0),
    ],
)
def test_count_possible_answers(
    question_types: tuple[QuestionType, ...], drawn: tuple[Drawn, ...], expected: int
) -> None:
    """The most distinct answers a tiles sheet of ``question_types`` showing ``drawn`` can
    have."""
    assert count_possible_answers(question_types, drawn) == expected


# --- the rules every question keeps


def _item(shown: Shown) -> object:
    """Return what a shown figure is a drawing of: a figure, a solid or an object."""
    match shown:
        case ShownFigure():
            return shown.figure
        case ShownSolid():
            return shown.solid
        case ShownObject():
            return shown.kind


def _right_option(data: SortingFiguresQuestionData) -> object:
    """Return the choice a question's answer is, for every question with one right choice."""
    match data:
        case HowManyQuestionData():
            return len(data.answer)
        case DimensionsQuestionData() if data.form is DimensionsForm.HOW_MANY:
            return len(data.answer)
        case NotKindQuestionData():
            return data.answer
        case SortingRuleQuestionData():
            return data.answer[0]
        case SortQuestionData() if data.form is SortForm.VENN:
            return tuple(index for index, place in enumerate(data.answer) if place == 3)
        case SortQuestionData():
            return tuple(index for index, place in enumerate(data.answer) if place)
        case CutQuestionData() if data.form is CutForm.WHICH:
            return Sections(data.answer)
        case CutQuestionData() if data.form is CutForm.HOW_MANY:
            return len(data.answer)
        case CutQuestionData():
            return piece_names(data)
        case GroupsQuestionData():
            return GroupClaim(data.subject, data.answer)
        case _:
            return data.answer


def _group_fits(data: GroupsQuestionData, subject: object) -> tuple[bool | None, ...]:
    """Whether a groups question's figure has each of its rules: a shown figure, by its
    position, as ``holds`` says; a name when every figure of that name has it or none does, else
    ``None``."""
    if isinstance(subject, int):
        return tuple(holds(rule, data.figures[subject]) for rule in data.rules)
    assert isinstance(subject, FigureName | SolidName)
    return tuple(
        {Fit.ALWAYS: True, Fit.NEVER: False}.get(named_fit(subject, rule)) for rule in data.rules
    )


def _claim_truth(data: GroupsQuestionData, claim: GroupClaim) -> bool | None:
    """Whether a statement that a figure could be put into its groups only is true: false when
    a rule its figure has or lacks beyond argument disagrees, true when every rule agrees, else
    ``None``."""
    fits = _group_fits(data, claim.subject)
    claimed = [index in claim.groups for index in range(len(data.rules))]
    pairs = zip(fits, claimed, strict=True)
    if any(fit is not None and fit is not wanted for fit, wanted in pairs):
        return False
    return None if None in fits else True


def _has(trait: Trait, item: Item) -> bool | None:
    """Whether a table's item has ``trait``: a shown figure as ``holds`` says, a name when every
    figure of that name has it or none does, else ``None``."""
    if isinstance(item, FigureName | SolidName):
        return {Fit.ALWAYS: True, Fit.NEVER: False}.get(name_fit(item, trait))
    return holds(trait, item)


def _broken_table(data: TableQuestionData) -> bool:
    """Whether a table's items repeat, any is arguable under any heading, one isn't in its box's
    two headings and out of the others, or one is left over that isn't out of both headings of
    the rows or of the columns."""
    headings = (*data.rows, *data.columns)
    boxed = [data.items[index] for index in data.answer]
    if None in {_has(heading.trait, item) for heading in headings for item in data.items}:
        return True

    def fits(heading: Heading, item: Item) -> bool:
        return _has(heading.trait, item) is heading.has

    def out(split: tuple[Heading, Heading], item: Item) -> bool:
        return all(_has(heading.trait, item) is (not heading.has) for heading in split)

    in_boxes = all(
        fits(data.rows[row], item)
        and not fits(data.rows[1 - row], item)
        and fits(data.columns[column], item)
        and not fits(data.columns[1 - column], item)
        for (row, column), item in zip(((0, 0), (0, 1), (1, 0), (1, 1)), boxed, strict=True)
    )
    spare = [item for item in data.items if item not in boxed]
    return (
        not in_boxes
        or len(set(data.items)) != len(data.items)
        or len(spare) > 1
        or any(not out(data.rows, item) and not out(data.columns, item) for item in spare)
    )


def _broken_rule(data: SortingRuleQuestionData) -> bool:
    """Whether a sorting rule's groups aren't two and three figures (two and two for two rules),
    its lists repeat a phrase, share one, aren't four (three) long, use a phrase arguable of
    some figure, or have other than the answer as the one phrase that sorts the groups."""
    first, second = data.groups
    sizes, phrases = ((2, 3), 4) if data.form is RuleForm.ONE else ((2, 2), 3)
    ways = [(first, second), (second, first)][: len(data.answer)]
    shown = (*first, *second)
    if (len(first), len(second)) != sizes or (
        len(data.options) == 2 and set(data.options[0]) & set(data.options[1])
    ):
        return True
    for (having, lacking), right, options in zip(ways, data.answer, data.options, strict=True):
        sorting = [
            trait
            for trait in options
            if all(holds(trait, each) is True for each in having)
            and all(holds(trait, each) is False for each in lacking)
        ]
        arguable = any(holds(trait, each) is None for trait in options for each in shown)
        if sorting != [right] or len(set(options)) != phrases or arguable:
            return True
    return False


def _broken_sort(data: SortQuestionData) -> bool:
    """Whether a sort question doesn't show six figures, any is arguable or out of its place, a
    Venn diagram has an empty place, or two boxes have other than two to four with the trait."""
    values = [[holds(trait, each) for trait in data.traits] for each in data.figures]
    if any(None in each for each in values) or len(data.figures) != 6:
        return True
    places = tuple(sum(1 << index for index, value in enumerate(each) if value) for each in values)
    if data.form is SortForm.VENN:
        return places != data.answer or set(places) != {0, 1, 2, 3}
    return places != data.answer or len(data.traits) != 1 or not 2 <= places.count(1) <= 4


def _broken_answer(data: SortingFiguresQuestionData) -> bool:
    """Whether a question's answer disagrees with its figures, or a figure on its answer's path
    could be argued about."""
    match data:
        case NameQuestionData():
            return shown_name(data.shown) is not data.answer
        case ListsQuestionData():
            found = Counter(shown_group(each) for each in data.figures)
            groups = [each.group for each in data.answer.counts]
            return (
                found != {each.group: each.count for each in data.answer.counts}
                or not set(groups) <= set(data.groups)
                or len(data.groups) - len(groups) > 1
            )
        case HowManyQuestionData():
            values = [holds(data.trait, each) for each in data.figures]
            return None in values or data.answer != tuple(
                index for index, value in enumerate(values) if value
            )
        case StatementsQuestionData():
            for index, statement in enumerate(data.statements):
                values = {
                    holds(statement.trait, each) for each in data.groups[statement.group or 0]
                }
                if None in values or (values == {True}) != (index in data.answer):
                    return True
            return False
        case BothSetsQuestionData():
            ways = {tuple(name_fit(name, rule) for rule in data.rules) for name in data.names}
            return name_fit(data.answer, data.rules[0]) is not Fit.ALWAYS or ways != {
                (Fit.ALWAYS, Fit.ALWAYS),
                (Fit.ALWAYS, Fit.NEVER),
                (Fit.NEVER, Fit.ALWAYS),
                (Fit.NEVER, Fit.NEVER),
            }
        case NotKindQuestionData():
            kinds = [
                solid_attributes(each.solid).kind if isinstance(each, ShownSolid) else None
                for each in data.figures
            ]
            cube = SolidName.CUBE in [shown_name(each) for each in data.figures]
            return (
                kinds[data.answer] is data.kind
                or kinds.count(data.kind) != len(kinds) - 1
                or (data.kind is SolidKind.PRISM and not cube)
            )
        case ObjectsQuestionData():
            placed = sorted(index for _, positions in data.answer.rows for index in positions)
            return placed != list(range(len(data.objects))) or any(
                solid_attributes(solid_of(data.objects[index])).kind is not word
                for word, positions in data.answer.rows
                for index in positions
            )
        case CountPartsQuestionData():
            return part_count(data.shown, data.part) != data.answer
        case DimensionsQuestionData():
            return data.answer != tuple(
                index for index, each in enumerate(data.figures) if is_solid(each) is data.solid
            )
        case TableQuestionData():
            return _broken_table(data)
        case ChecksQuestionData():
            found = tuple(tuple(_has(trait, each) for each in data.items) for trait in data.traits)
            return (
                found != data.answer
                or len(set(data.items)) != len(data.items)
                or len(data.items) != 3
                or any(set(row) != {True, False} for row in data.answer)
                or len(set(zip(*data.answer, strict=True))) != len(data.items)
            )
        case SortingRuleQuestionData():
            return _broken_rule(data)
        case SortQuestionData():
            return _broken_sort(data)
        case CutQuestionData():
            # a puzzle's pieces are named only when they're quadrilaterals
            names = data.form is CutForm.NAMES
            return data.answer != sections_with(cut_of(data), data.sides) or (
                names and data.sides != 4
            )
        case GroupsQuestionData():
            fits = _group_fits(data, data.subject)
            return (
                None in fits
                or len(set(data.rules)) != 3
                or data.answer != tuple(index for index, fit in enumerate(fits) if fit)
            )


def _broken_choices(data: SortingFiguresQuestionData, response: MultipleChoice[object]) -> bool:
    """Whether a question's choices repeat, number other than four (five choosing two), or mark
    other than the answer right; or, for lists, a wrong list counts other than every figure."""
    options = response.options
    if len(set(options)) != len(options):
        return True
    if isinstance(data, StatementsQuestionData):
        size = 5 if data.form is StatementsForm.TWO else 4
        return len(options) != size or response.correct_indexes != set(data.answer)
    if len(options) != 4 or len(response.correct_indexes) != 1:
        return True
    (right,) = response.correct_indexes
    if isinstance(data, NotKindQuestionData):
        return right != data.answer
    if isinstance(data, SortingRuleQuestionData) and options != data.options[0]:
        return True
    if isinstance(data, ListsQuestionData):
        totals = {
            sum(each.count for each in option.counts) if isinstance(option, GroupList) else None
            for option in options
        }
        if totals != {len(data.figures)}:
            return True
    if isinstance(data, GroupsQuestionData) and any(
        not isinstance(option, GroupClaim) or _claim_truth(data, option) is not (index == right)
        for index, option in enumerate(options)
    ):
        return True
    return options[right] != _right_option(data)


def _broken(question: SortingFiguresQuestion) -> bool:
    """Whether a question breaks a rule: a figure shown twice, an answer its figures disagree
    with, or choices that aren't four distinct ones with the answer marked right."""
    data = question.data
    shown = [*getattr(data, "figures", ()), *getattr(data, "objects", ())]
    if isinstance(data, StatementsQuestionData | SortingRuleQuestionData):
        shown = [each for group in data.groups for each in group]
    if len({_item(each) for each in shown}) != len(shown) or _broken_answer(data):
        return True
    response = question.response
    return isinstance(response, MultipleChoice) and _broken_choices(data, response)


@pytest.mark.parametrize(
    ("question_types", "drawn", "turned", "choices"),
    [
        ((NAME,), (FLAT, SOLIDS, REAL), True, False),
        ((NAME,), (FLAT, SOLIDS, REAL), True, True),
        ((LISTS,), (FLAT, SOLIDS, REAL), True, False),
        ((LISTS,), (FLAT, SOLIDS, REAL), True, True),
        ((LISTS,), (FLAT,), False, True),
        ((LISTS,), (SOLIDS,), True, True),
        ((LISTS,), (REAL,), True, True),
        ((HOW_MANY,), (FLAT, SOLIDS, REAL), True, False),
        ((HOW_MANY,), (FLAT, SOLIDS, REAL), True, True),
        ((STATEMENTS,), (FLAT, SOLIDS, REAL), True, False),
        ((STATEMENTS,), (FLAT, SOLIDS, REAL), True, True),
        ((STATEMENTS,), (REAL,), True, True),
        ((WHICH_FITS,), (SOLIDS,), True, False),
        ((WHICH_FITS,), (SOLIDS,), True, True),
        ((OBJECTS,), (REAL,), True, False),
        ((OBJECTS,), (REAL,), True, True),
        ((COUNT_PARTS,), (FLAT, SOLIDS), True, False),
        ((COUNT_PARTS,), (FLAT, SOLIDS), False, True),
        ((FLAT_OR_SOLID,), (FLAT, SOLIDS), True, False),
        ((FLAT_OR_SOLID,), (FLAT, SOLIDS), True, True),
        ((TABLE,), (FLAT, SOLIDS, REAL), True, False),
        ((TABLE,), (FLAT, SOLIDS, REAL), True, True),
        ((TABLE,), (REAL,), True, True),
        ((CHECKS,), (FLAT, SOLIDS, REAL), True, False),
        ((CHECKS,), (FLAT, SOLIDS, REAL), True, True),
        ((CHECKS,), (FLAT,), False, False),
        ((SORTING_RULE,), (FLAT, SOLIDS, REAL), True, False),
        ((SORTING_RULE,), (FLAT, SOLIDS, REAL), True, True),
        ((SORTING_RULE,), (REAL,), True, False),
        ((SORT,), (FLAT, SOLIDS, REAL), True, False),
        ((SORT,), (FLAT, SOLIDS, REAL), True, True),
        ((SORT,), (REAL,), True, False),
        ((CUT,), (FLAT,), True, False),
        ((CUT,), (FLAT,), False, True),
        ((GROUPS,), (FLAT,), True, False),
        ((GROUPS,), (FLAT,), True, True),
        ((GROUPS,), (SOLIDS,), True, False),
        ((GROUPS,), (SOLIDS,), True, True),
        ((GROUPS,), (REAL,), True, False),
        ((GROUPS,), (REAL,), True, True),
        # flat figures and solids mixed in one question
        ((CHECKS, SORTING_RULE, SORT), (FLAT, SOLIDS), True, False),
        ((CHECKS, SORTING_RULE, SORT), (FLAT, SOLIDS), True, True),
        ((GROUPS,), (FLAT, SOLIDS), True, False),
        ((GROUPS,), (FLAT, SOLIDS), True, True),
        (tuple(QuestionType), (FLAT, SOLIDS, REAL), False, True),
    ],
)
def test_questions_meet_the_rules(
    question_types: tuple[QuestionType, ...],
    drawn: tuple[Drawn, ...],
    turned: bool,
    choices: bool,
) -> None:
    """
    Three real sheets of 16 questions each: every answer agrees with the figures shown, as
    each type promises; no figure is shown twice in a question, nor one an answer could be
    argued about; written questions are free response; and choices are four distinct ones,
    five when two statements are right, with exactly the answer marked right.
    """
    broken = []
    for _ in range(3):
        for question in generate_sorting_figures_questions(
            16, question_types, drawn, turned=turned, multiple_choice=choices
        ):
            if _broken(question) or (not choices and question.response != FreeResponse()):
                broken.append(question)
    assert broken == []


@pytest.mark.parametrize(
    ("question_types", "drawn", "count", "expected"),
    [
        # every flat figure's name once
        (
            (NAME,),
            (FLAT,),
            13,
            [
                "circle",
                "heptagon",
                "hexagon",
                "octagon",
                "oval",
                "parallelogram",
                "pentagon",
                "quadrilateral",
                "rectangle",
                "rhombus",
                "square",
                "trapezoid",
                "triangle",
            ],
        ),
        # every name an object's shape has once
        (
            (NAME,),
            (REAL,),
            7,
            [
                "cone",
                "cube",
                "cylinder",
                "rectangular prism",
                "sphere",
                "square pyramid",
                "triangular prism",
            ],
        ),
        # each trait a flat how many question asks once
        (
            (HOW_MANY,),
            (FLAT,),
            5,
            ["more_sides", "no_vertices", "parallelogram", "polygon", "quadrilateral"],
        ),
        # each form of a statements question about solids once; flat figures have no pairs
        ((STATEMENTS,), (SOLIDS,), 3, ["all", "groups", "two"]),
        ((STATEMENTS,), (FLAT,), 4, ["all", "all", "two", "two"]),
        # both sets, then not a prism and not a pyramid in turn
        ((WHICH_FITS,), (SOLIDS,), 4, ["both", "both", "prism", "pyramid"]),
        # each kind of figure in turn
        (
            (LISTS,),
            (FLAT, SOLIDS, REAL),
            6,
            ["flat", "flat", "objects", "objects", "solids", "solids"],
        ),
        # how many and which, each of three- and two-dimensional, each pairing once
        (
            (FLAT_OR_SOLID,),
            (FLAT, SOLIDS),
            4,
            ["how_many 2D", "how_many 3D", "which 2D", "which 3D"],
        ),
        # a flat figure's sides and vertices in turn
        ((COUNT_PARTS,), (FLAT,), 4, ["sides", "sides", "vertices", "vertices"]),
        # each kind of figure in turn; solids named and drawn in turn, flat figures and objects
        # always drawn
        (
            (TABLE,),
            (FLAT, SOLIDS, REAL),
            6,
            [
                "table flat drawn",
                "table flat drawn",
                "table named",
                "table objects drawn",
                "table objects drawn",
                "table solids drawn",
            ],
        ),
        (
            (CHECKS,),
            (SOLIDS,),
            4,
            ["checks named", "checks named", "checks solids drawn", "checks solids drawn"],
        ),
        # written, one rule and two in turn
        ((SORTING_RULE,), (REAL,), 4, ["one", "one", "two", "two"]),
        # written, two boxes, a Venn diagram and a rule of one's own in turn
        ((SORT,), (REAL,), 3, ["boxes", "own", "venn"]),
    ],
)
def test_a_sheet_takes_what_its_type_has_used_least(
    question_types: tuple[QuestionType, ...],
    drawn: tuple[Drawn, ...],
    count: int,
    expected: list[str],
) -> None:
    """A real sheet takes each name, trait, form, kind of figure or part its type has used least
    so far: listed, sorted, each as often as the others."""
    taken = []
    for question in generate_sorting_figures_questions(count, question_types, drawn):
        match question.data:
            case NameQuestionData() as data:
                taken.append(data.answer.value)
            case HowManyQuestionData() as data:
                taken.append(data.trait.value)
            case StatementsQuestionData() as data:
                taken.append(data.form.value)
            case BothSetsQuestionData():
                taken.append("both")
            case NotKindQuestionData() as data:
                taken.append(data.kind.value)
            case ListsQuestionData() as data:
                taken.append(_kind_of(data.figures[0]))
            case DimensionsQuestionData() as data:
                taken.append(f"{data.form.value} {'3D' if data.solid else '2D'}")
            case CountPartsQuestionData() as data:
                taken.append(data.part.value)
            case TableQuestionData() | ChecksQuestionData() as data:
                asked = "table" if isinstance(data, TableQuestionData) else "checks"
                first = data.items[0]
                if isinstance(first, FigureName | SolidName):
                    taken.append(f"{asked} named")
                else:
                    taken.append(f"{asked} {_kind_of(first)} drawn")
            case SortingRuleQuestionData() | SortQuestionData() as data:
                taken.append(data.form.value)
    assert sorted(taken) == expected


def _kind_of(shown: Shown) -> str:
    """Return the kind of figure ``shown`` is: flat, a solid or an object."""
    return {ShownFigure: "flat", ShownSolid: "solids", ShownObject: "objects"}[type(shown)]


# --- tiles


@pytest.mark.parametrize(
    ("question_types", "drawn", "count", "expected"),
    [
        # the names run out first, then counts give their places to names
        (
            (NAME, COUNT_PARTS),
            (FLAT,),
            19,
            {
                "triangle",
                "square",
                "rectangle",
                "rhombus",
                "parallelogram",
                "trapezoid",
                "quadrilateral",
                "pentagon",
                "hexagon",
                "heptagon",
                "octagon",
                "circle",
                "oval",
                3,
                4,
                5,
                6,
                7,
                8,
            },
        ),
        # how many and flat or solid share the counts 0 to 8
        ((HOW_MANY, FLAT_OR_SOLID), (FLAT, SOLIDS), 9, {0, 1, 2, 3, 4, 5, 6, 7, 8}),
        ((HOW_MANY,), (REAL,), 9, {0, 1, 2, 3, 4, 5, 6, 7, 8}),
        (
            (COUNT_PARTS,),
            (SOLIDS,),
            17,
            {0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 18, 21, 24},
        ),
        ((CUT,), (FLAT,), 4, {0, 1, 2, 3}),
        # cut figures take 0 to 3, count parts 3 to 8: 3 once
        ((CUT, COUNT_PARTS), (FLAT,), 9, {0, 1, 2, 3, 4, 5, 6, 7, 8}),
        ((GROUPS,), (FLAT,), 7, {(0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2)}),
        ((GROUPS,), (REAL,), 7, {(0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2)}),
        # a type with no single answer is left out
        (
            (NAME, LISTS, OBJECTS),
            (REAL,),
            7,
            {
                "cube",
                "triangular prism",
                "rectangular prism",
                "square pyramid",
                "cylinder",
                "cone",
                "sphere",
            },
        ),
    ],
)
def test_tiles_sheet_uses_each_answer_once(
    question_types: tuple[QuestionType, ...],
    drawn: tuple[Drawn, ...],
    count: int,
    expected: set[object],
) -> None:
    """A real tiles sheet asking for every answer its types have gets each once, written, every
    question meeting the rules."""
    questions = generate_sorting_figures_questions(
        count, question_types, drawn, distinct_answers=True
    )
    answers = []
    for question in questions:
        data = question.data
        assert not _broken(question) and question.response == FreeResponse()
        match data:
            case HowManyQuestionData() | DimensionsQuestionData():
                answers.append(len(data.answer))
            case CutQuestionData(form=CutForm.HOW_MANY):
                answers.append(len(data.answer))
            case NameQuestionData() | CountPartsQuestionData() | GroupsQuestionData():
                answers.append(data.answer)
    assert (len(answers), set(answers)) == (count, expected)


def test_tiles_sheet_of_every_type_has_distinct_answers() -> None:
    """A real tiles sheet of every type and kind of figure, 53 questions, has 53 different
    answers, every flat or solid question and every cut figure question asking how many."""
    questions = generate_sorting_figures_questions(
        53, tuple(QuestionType), tuple(Drawn), distinct_answers=True
    )
    answers: set[object] = set()
    for question in questions:
        match question.data:
            case DimensionsQuestionData(form=DimensionsForm.HOW_MANY) | HowManyQuestionData():
                answers.add(len(question.data.answer))
            case CutQuestionData(form=CutForm.HOW_MANY):
                answers.add(len(question.data.answer))
            case NameQuestionData() | CountPartsQuestionData() | GroupsQuestionData():
                answers.add(question.data.answer)
    assert len(answers) == 53


# --- the figures' groups and parts


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        (SQUARE, FigureName.QUADRILATERAL),
        (ShownFigure(figures_named(FigureName.HEPTAGON)[0], Pose(0, False)), FigureName.HEPTAGON),
        (CUBE, SolidKind.PRISM),
        (HEPTAGONAL_PYRAMID, SolidKind.PYRAMID),
        (CONE, SolidKind.CONE),
        (ShownObject(DrawnObject.BALL, OBJECT_POSES[DrawnObject.BALL][0]), SolidKind.SPHERE),
    ],
)
def test_shown_group(shown: Shown, expected: object) -> None:
    """The group a list counts a figure in: a polygon by its sides, a solid by its kind."""
    assert shown_group(shown) is expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (SolidName.CUBE, (Part.FACES, Part.EDGES, Part.VERTICES, Part.BASES)),
        (SolidName.HEPTAGONAL_PYRAMID, (Part.FACES, Part.EDGES, Part.VERTICES, Part.BASES)),
        # a curved solid's surfaces, never its faces or edges
        (
            SolidName.CYLINDER,
            (Part.FLAT_SURFACES, Part.CURVED_SURFACES, Part.VERTICES, Part.BASES),
        ),
        (SolidName.CONE, (Part.FLAT_SURFACES, Part.CURVED_SURFACES, Part.VERTICES, Part.BASES)),
        (SolidName.SPHERE, (Part.FLAT_SURFACES, Part.CURVED_SURFACES, Part.VERTICES)),
    ],
)
def test_solid_parts(name: SolidName, expected: tuple[Part, ...]) -> None:
    """The parts of a solid a question may ask it to count."""
    assert solid_parts(solids_named(name)[0]) == expected


@pytest.mark.parametrize(
    ("shown", "part", "expected"),
    [
        (SQUARE, Part.SIDES, 4),
        (SQUARE, Part.VERTICES, 4),
        (CUBE, Part.FACES, 6),
        (CUBE, Part.EDGES, 12),
        (CUBE, Part.VERTICES, 8),
        (CUBE, Part.BASES, 2),
        (OCTAGONAL_PRISM, Part.EDGES, 24),
        (HEPTAGONAL_PYRAMID, Part.FACES, 8),
        (HEPTAGONAL_PYRAMID, Part.EDGES, 14),
        (HEPTAGONAL_PYRAMID, Part.BASES, 1),
        (CONE, Part.FLAT_SURFACES, 1),
        (CONE, Part.CURVED_SURFACES, 1),
        (CONE, Part.VERTICES, 1),
        (CYLINDER, Part.FLAT_SURFACES, 2),
        (CYLINDER, Part.VERTICES, 0),
        (CYLINDER, Part.BASES, 2),
        (SPHERE, Part.FLAT_SURFACES, 0),
        (SPHERE, Part.CURVED_SURFACES, 1),
    ],
)
def test_part_count(shown: ShownFigure | ShownSolid, part: Part, expected: int) -> None:
    """How many of ``part`` a shown polygon or solid has."""
    assert part_count(shown, part) == expected


@pytest.mark.parametrize(
    ("count", "drawn", "expected"),
    [
        # the last way to have the count: a pyramid of 7 sides too
        (8, (SOLIDS,), (SolidName.HEPTAGONAL_PYRAMID, Part.VERTICES)),
        (24, (FLAT, SOLIDS), (SolidName.OCTAGONAL_PRISM, Part.EDGES)),
        (0, (FLAT, SOLIDS), (SolidName.SPHERE, Part.VERTICES)),
        (3, (FLAT, SOLIDS), (None, Part.VERTICES)),
        # no solid has 3 of anything, no polygon 9 sides, nothing 11
        (3, (SOLIDS,), None),
        (9, (FLAT,), None),
        (11, (FLAT, SOLIDS), None),
    ],
)
def test_count_parts_for(
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    drawn: tuple[Drawn, ...],
    expected: tuple[SolidName | None, Part] | None,
) -> None:
    """
    A count parts question whose answer is ``count``: the name of the solid shown, or ``None``
    for a polygon of that many sides, and the part asked; or ``None`` when none can have it.

    - ``random.choice`` returns the last item.
    - ``random_solid_pose`` returns the standing pose.
    """
    choose_last(monkeypatch)
    _stand_solids(monkeypatch)
    data = _count_parts_for(count, drawn, generator._Settings(frozenset(drawn), True, False))
    found = None
    if data is not None:
        name = shown_name(data.shown) if isinstance(data.shown, ShownSolid) else None
        # a polygon's sides, a solid's part: the count asked for
        found = (name, data.part, part_count(data.shown, data.part), data.answer)
    assert found == (None if expected is None else (*expected, count, count))


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (
            8,
            [
                (FLAT, Trait.MORE_SIDES),
                (FLAT, Trait.QUADRILATERAL),
                (FLAT, Trait.POLYGON),
                (FLAT, Trait.NO_VERTICES),
                (FLAT, Trait.PARALLELOGRAM),
                (REAL, Trait.PRISM),
                (REAL, Trait.NO_VERTICES),
                (REAL, Trait.CURVED_SURFACE),
                (REAL, Trait.RECTANGULAR_FACE),
            ],
        ),
    ],
)
def test_how_many_kinds_keeps_type_order_whatever_order_drawn_is_in(
    count: int, expected: list[tuple[Drawn, Trait]]
) -> None:
    """The kinds of figure and traits a how many question can have ``count`` figures with, flat
    first, though objects are given first: enough objects are prisms, have no vertices, a
    curved surface or a rectangular face, too few a triangular face or a circular base."""
    assert _how_many_kinds(count, (REAL, FLAT)) == expected


# --- which fits, objects


def test_both_sets_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A both sets question: the rules picked, a solid always fitting both, one only the first,
    one only the second, one neither, the right one last.

    - ``random.choice`` returns the case's picks.
    - ``random.shuffle`` reverses the list.
    - ``random.randrange`` returns 1.
    """
    choice_returns(
        monkeypatch,
        [
            (Trait.TRIANGULAR_FACE, Trait.PRISM),
            SolidName.TRIANGULAR_PRISM,
            SolidName.SQUARE_PYRAMID,
            SolidName.CUBE,
            SolidName.SPHERE,
            "Maria",
        ],
    )
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [1])
    assert both_sets_question() == BothSetsQuestionData(
        "Maria",
        (Trait.TRIANGULAR_FACE, Trait.PRISM),
        (SolidName.SPHERE, SolidName.CUBE, SolidName.SQUARE_PYRAMID, SolidName.TRIANGULAR_PRISM),
        SolidName.TRIANGULAR_PRISM,
        1,
    )


@pytest.mark.parametrize(
    ("pair", "expected"),
    [
        ((Trait.TRIANGULAR_FACE, Trait.PRISM), True),
        ((Trait.CURVED_SURFACE, Trait.TWO_BASES), True),
        # no solid is both
        ((Trait.PRISM, Trait.PYRAMID), False),
        # every solid with a circular base has a curved surface
        ((Trait.CIRCULAR_BASE, Trait.CURVED_SURFACE), False),
    ],
)
def test_set_pairs(pair: tuple[Trait, Trait], expected: bool) -> None:
    """Whether a pair of rules has a named solid always fitting both, only the first, only the
    second, and neither."""
    assert (pair in _set_pairs()) is expected


@pytest.mark.parametrize(
    ("kind", "samples", "expected_figures"),
    [
        # the first three prisms, a cube among them; the sphere, the last other kind
        (
            SolidKind.PRISM,
            [
                [SolidName.CUBE, SolidName.TRIANGULAR_PRISM, SolidName.RECTANGULAR_PRISM],
            ],
            (
                _last(SolidName.RECTANGULAR_PRISM),
                _last(SolidName.TRIANGULAR_PRISM),
                _last(SolidName.CUBE),
                _last(SolidName.SPHERE),
            ),
        ),
        # prisms without a cube: the first gives way to one
        (
            SolidKind.PRISM,
            [
                [SolidName.HEXAGONAL_PRISM, SolidName.PENTAGONAL_PRISM, SolidName.OCTAGONAL_PRISM],
            ],
            (
                _last(SolidName.OCTAGONAL_PRISM),
                _last(SolidName.PENTAGONAL_PRISM),
                _last(SolidName.CUBE),
                _last(SolidName.SPHERE),
            ),
        ),
        # pyramids of 3 to 6 sides only
        (
            SolidKind.PYRAMID,
            [
                [
                    SolidName.TRIANGULAR_PYRAMID,
                    SolidName.SQUARE_PYRAMID,
                    SolidName.HEXAGONAL_PYRAMID,
                ],
            ],
            (
                _last(SolidName.HEXAGONAL_PYRAMID),
                _last(SolidName.SQUARE_PYRAMID),
                _last(SolidName.TRIANGULAR_PYRAMID),
                _last(SolidName.SPHERE),
            ),
        ),
    ],
)
def test_not_kind_question(
    monkeypatch: pytest.MonkeyPatch,
    kind: SolidKind,
    samples: list[list[SolidName]],
    expected_figures: tuple[ShownSolid, ...],
) -> None:
    """
    A not a prism or pyramid question: three solids of ``kind``, each named differently, a cube
    among prisms, and one of another kind, last.

    - ``random.sample`` returns the case's picks.
    - ``random.choice`` returns the last item.
    - ``random.shuffle`` reverses the list.
    - ``random.randrange`` returns 0.
    - ``random_solid_pose`` returns the standing pose.
    """
    populations = sample_returns(monkeypatch, samples)
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [0])
    _stand_solids(monkeypatch)
    data = not_kind_question(kind)
    assert (data, len(populations[0])) == (
        NotKindQuestionData(expected_figures, kind, 3, 0),
        {SolidKind.PRISM: 7, SolidKind.PYRAMID: 5}[kind],
    )


def test_objects_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    An objects question: the first two objects of each of the first two groups, prisms and
    cylinders, in reverse, each group's positions in order.

    - ``random.sample`` takes the first items.
    - ``random.shuffle`` reverses the list.
    - ``random.choice`` returns the last item.
    - ``random.randrange`` returns 5.
    """
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    choose_last(monkeypatch)
    randrange_returns(monkeypatch, [5])
    assert objects_question() == ObjectsQuestionData(
        (
            _object(DrawnObject.CANDLE),
            _object(DrawnObject.CAN),
            _object(DrawnObject.BRICK),
            _object(DrawnObject.BLOCK),
        ),
        Classification(((SolidKind.PRISM, (2, 3)), (SolidKind.CYLINDER, (0, 1)))),
        5,
    )


# --- wrong choices


@pytest.mark.parametrize(
    ("answer", "pick", "expected"),
    [
        (
            SolidName.CUBE,
            FigureName.SQUARE,
            (SolidName.RECTANGULAR_PRISM, SolidName.SQUARE_PYRAMID, FigureName.SQUARE),
        ),
        # another solid's name in the third's place
        (
            SolidName.CUBE,
            LAST,
            (SolidName.RECTANGULAR_PRISM, SolidName.SQUARE_PYRAMID, SolidName.SPHERE),
        ),
        (
            FigureName.SQUARE,
            FigureName.OVAL,
            (FigureName.RECTANGLE, FigureName.RHOMBUS, FigureName.OVAL),
        ),
    ],
)
def test_wrong_names(
    monkeypatch: pytest.MonkeyPatch, answer: SolidName | FigureName, pick: object, expected: object
) -> None:
    """
    Three wrong names: the two nearest the answer, then its third nearest or another name of
    its kind of figure.

    - ``random.choice`` returns the case's pick.
    """
    choice_returns(monkeypatch, [pick])
    assert _wrong_names(answer) == expected


@pytest.mark.parametrize(
    ("right", "shown", "lowest", "expected"),
    [
        # 0 and 8 each in one row only
        (0, 8, 0, (1, 2, 3)),
        (8, 8, 0, (5, 6, 7)),
        (4, 8, 0, (1, 2, 3)),
        (4, 8, 3, (5, 6, 7)),
        (2, 8, 1, (1, 3, 4)),
        (6, 8, 2, (5, 7, 8)),
    ],
)
def test_counts_beside(
    monkeypatch: pytest.MonkeyPatch, right: int, shown: int, lowest: int, expected: tuple[int, ...]
) -> None:
    """
    Three wrong counts making a row of four from 0 to ``shown`` with the right one.

    - ``random.randrange`` returns ``lowest``: which of the rows holding ``right`` is taken,
      from the lowest.
    """
    randrange_returns(monkeypatch, [lowest])
    assert _counts_beside(right, shown) == expected


def test_how_many_counts_take_each_count_as_often_as_the_rows_of_four_that_hold_it() -> None:
    """Counts 0 to 8 among eight figures, each as often as the rows of four counts holding it:
    1, 2, 3, 4, 4, 4, 3, 2, 1."""
    assert Counter(HOW_MANY_COUNTS) == {0: 1, 1: 2, 2: 3, 3: 4, 4: 4, 5: 4, 6: 3, 7: 2, 8: 1}


@pytest.mark.parametrize(
    ("shown", "part", "answer", "below", "expected"),
    [
        # the other parts' counts 2, 8 and 12, shuffled in reverse: two at most, on their side
        (CUBE, Part.FACES, 6, 1, (5, 12, 8)),
        (CUBE, Part.FACES, 6, 0, (12, 8, 7)),
        (CUBE, Part.FACES, 6, 3, (2, 5, 4)),
        (CUBE, Part.EDGES, 12, 2, (8, 6, 13)),
        # no other part's count: the nearest
        (SQUARE, Part.SIDES, 4, 3, (3, 2, 1)),
        (SQUARE, Part.SIDES, 4, 0, (5, 6, 7)),
        # none below 0: the sphere's curved surface, 1, its other count
        (SPHERE, Part.VERTICES, 0, 0, (1, 2, 3)),
        (CONE, Part.CURVED_SURFACES, 1, 1, (0, 2, 3)),
    ],
)
def test_wrong_part_counts(
    monkeypatch: pytest.MonkeyPatch,
    shown: ShownFigure | ShownSolid,
    part: Part,
    answer: int,
    below: int,
    expected: tuple[int, ...],
) -> None:
    """
    Three wrong counts, smallest side first: the solid's other parts' counts on their sides,
    two at most, then the counts nearest the answer.

    - ``random.randrange`` returns ``below``: how many wrong counts are below the answer.
    - ``random.shuffle`` reverses the list.
    """
    randrange_returns(monkeypatch, [below])
    reverse_shuffle(monkeypatch)
    assert _wrong_part_counts(CountPartsQuestionData(shown, part, answer)) == expected


@pytest.mark.parametrize(
    ("answer", "pick", "expected"),
    [
        # one added: every figure in two lists
        (
            (0, 2),
            (3, True),
            MultipleChoice(((1, 4), (0, 2, 3), (1, 3, 4), (0, 2)), frozenset({3})),
        ),
        # one left out
        (
            (0, 2),
            (2, False),
            MultipleChoice(((1, 2, 3, 4), (0,), (1, 3, 4), (0, 2)), frozenset({3})),
        ),
    ],
)
def test_paired_lists(
    monkeypatch: pytest.MonkeyPatch,
    answer: tuple[int, ...],
    pick: tuple[int, bool],
    expected: MultipleChoice[object],
) -> None:
    """
    Four lists of five figures: the answer, a near miss, and the figures each leaves out.

    - ``random.choice`` returns the case's pick: the figure added or left out.
    - ``random.shuffle`` reverses the list, so the answer is last.
    """
    choice_returns(monkeypatch, [pick])
    reverse_shuffle(monkeypatch)
    assert _paired_lists(answer, 5) == expected


def test_paired_lists_never_leave_out_a_lone_figure(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With one figure in the answer, a near miss only adds one, so no list is empty.

    - ``random.choice`` returns the last item; the items offered are recorded.
    """
    offered = choice_returns(monkeypatch, [LAST])
    reverse_shuffle(monkeypatch)
    _paired_lists((1,), 5)
    assert offered == [[(0, True), (2, True), (3, True), (4, True)]]


def test_wrong_classifications(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Three wrong tables: an object swapped between the groups, that swap with the words swapped,
    and the right groups with the words swapped.

    - ``random.choice`` returns the case's picks: the eraser's position, 2, and the can's, 1.
    """
    choice_returns(monkeypatch, [2, 1])
    data = ObjectsQuestionData(
        (
            _object(DrawnObject.TOOLBOX),
            _object(DrawnObject.CAN),
            _object(DrawnObject.ERASER),
            _object(DrawnObject.CANDLE),
        ),
        Classification(((SolidKind.PRISM, (0, 2)), (SolidKind.CYLINDER, (1, 3)))),
    )
    assert _wrong_classifications(data) == (
        Classification(((SolidKind.PRISM, (0, 1)), (SolidKind.CYLINDER, (2, 3)))),
        Classification(((SolidKind.CYLINDER, (0, 1)), (SolidKind.PRISM, (2, 3)))),
        Classification(((SolidKind.CYLINDER, (0, 2)), (SolidKind.PRISM, (1, 3)))),
    )


def test_lists_answer_counts_each_group_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """A lists question's answer and its written groups follow the list order, flat figures by
    sides, then solids by kind; checked over real questions of every kind."""
    orders = []
    for drawn in (FLAT, SOLIDS, REAL):
        for _ in range(5):
            data = generator.lists_question(
                drawn, generator._Settings(frozenset(Drawn), True, False)
            )
            groups = [each.group for each in data.answer.counts]
            orders.append(groups == sorted(groups, key=generator.GROUP_ORDER.index))
    assert all(orders)


@pytest.mark.parametrize(
    ("kind", "key", "message"),
    [
        (FLAT, SolidName.CUBE, "No flat figure is called cube."),
        (REAL, FigureName.SQUARE, "No objects figure is called square."),
    ],
)
def test_pool_errors(kind: Drawn, key: SolidName | FigureName, message: str) -> None:
    """A pool asked for by a name its kind of figure has none of."""
    with pytest.raises(ValueError) as error:
        generator._pool(kind, key)
    assert str(error.value) == message


TRIANGLE_GROUP, QUADRILATERAL_GROUP, PENTAGON_GROUP = (
    FigureName.TRIANGLE,
    FigureName.QUADRILATERAL,
    FigureName.PENTAGON,
)
# 2 triangles and 3 quadrilaterals: a triangle counted as a pentagon; a triangle counted as a
# quadrilateral, or the reverse; the two groups counted as one
TWO_THREE = {TRIANGLE_GROUP: 2, QUADRILATERAL_GROUP: 3}
TWO_THREE_MISTAKES = (
    [((TRIANGLE_GROUP, PENTAGON_GROUP, False),)],
    [
        ((TRIANGLE_GROUP, QUADRILATERAL_GROUP, False),),
        ((QUADRILATERAL_GROUP, TRIANGLE_GROUP, False),),
    ],
    [((TRIANGLE_GROUP, QUADRILATERAL_GROUP, True),)],
    [],
    [],
)
FIVE_QUADRILATERALS = GroupList((GroupCount(QUADRILATERAL_GROUP, 5),))


def test_square_is_none_without_two_mistakes() -> None:
    """With one mistake among the kinds, no two make four different lists."""
    assert generator._square(TWO_THREE, ([TWO_THREE_MISTAKES[0][0]], [], [], [], []), set()) is None


@pytest.mark.parametrize(
    ("not_wrong", "expected"),
    [
        # a kind each, the last kind's first: the groups merged, then present, then absent
        (
            set(),
            (
                FIVE_QUADRILATERALS,
                GroupList((GroupCount(TRIANGLE_GROUP, 3), GroupCount(QUADRILATERAL_GROUP, 2))),
                GroupList(
                    (
                        GroupCount(TRIANGLE_GROUP, 1),
                        GroupCount(QUADRILATERAL_GROUP, 3),
                        GroupCount(PENTAGON_GROUP, 1),
                    )
                ),
            ),
        ),
        # a list that isn't wrong is never one: a kind gives a second list
        (
            {FIVE_QUADRILATERALS},
            (
                GroupList((GroupCount(TRIANGLE_GROUP, 3), GroupCount(QUADRILATERAL_GROUP, 2))),
                GroupList(
                    (
                        GroupCount(TRIANGLE_GROUP, 1),
                        GroupCount(QUADRILATERAL_GROUP, 3),
                        GroupCount(PENTAGON_GROUP, 1),
                    )
                ),
                GroupList((GroupCount(TRIANGLE_GROUP, 1), GroupCount(QUADRILATERAL_GROUP, 4))),
            ),
        ),
    ],
)
def test_one_mistake_each(
    monkeypatch: pytest.MonkeyPatch, not_wrong: set[GroupList], expected: tuple[GroupList, ...]
) -> None:
    """
    Three wrong lists, one mistake each, of different kinds while the kinds last, none of
    ``not_wrong``.

    - ``random.shuffle`` reverses the list: the kinds from the last, each kind's lists from its
      last.
    """
    reverse_shuffle(monkeypatch)
    kinds = [list(each) for each in TWO_THREE_MISTAKES]
    assert generator._one_mistake_each(TWO_THREE, kinds, not_wrong) == expected


# --- tables, checks, sorting rules, sorting

ALL_DRAWN = _Settings(frozenset(Drawn), turned=False, choices=False)
BASES = (Heading(Trait.ONE_BASE), Heading(Trait.TWO_BASES))
CURVED = (Heading(Trait.CURVED_SURFACE), Heading(Trait.CURVED_SURFACE, False))
TRIANGLES = (Heading(Trait.TRIANGULAR_FACE), Heading(Trait.TRIANGULAR_FACE, False))
VERTICES = (Heading(Trait.MORE_VERTICES), Heading(Trait.MORE_VERTICES, False))


@pytest.mark.parametrize(
    ("question_type", "drawn", "expected"),
    [
        (SORT, (FLAT, SOLIDS), (FLAT, SOLIDS, MIXED)),
        (SORTING_RULE, (FLAT, SOLIDS, REAL), (FLAT, SOLIDS, REAL, MIXED)),
        # mixed needs flat figures and solids
        (CHECKS, (FLAT, REAL), (FLAT, REAL)),
        (CHECKS, (SOLIDS,), (SOLIDS,)),
    ],
)
def test_sort_kinds(
    question_type: QuestionType, drawn: tuple[Drawn, ...], expected: tuple[object, ...]
) -> None:
    """The kinds of figure a checks, sorting rule or sort question can show: each ticked, in
    order, and flat figures and solids mixed when both are ticked."""
    settings = _Settings(frozenset(drawn), turned=False, choices=False)
    assert _sort_kinds(question_type, settings) == expected


@pytest.mark.parametrize(
    ("question_type", "kind", "expected"),
    [
        (TABLE, SOLIDS, (True, False)),
        (CHECKS, FLAT, (True, False)),
        (CHECKS, MIXED, (True, False)),
        # no pair of headings has a flat figure's name for each box
        (TABLE, FLAT, (False,)),
        # objects are always drawn
        (TABLE, REAL, (False,)),
        (CHECKS, REAL, (False,)),
    ],
)
def test_item_forms(
    question_type: QuestionType, kind: Drawn | Literal["mixed"], expected: tuple[bool, ...]
) -> None:
    """Whether a table or checks question about ``kind`` can give names (True) and figures
    shown (False)."""
    assert _item_forms(question_type, kind) == expected


@pytest.mark.parametrize(
    ("name", "wanted", "expected"),
    [
        (SolidName.CUBE, {Trait.PRISM: True, Trait.CURVED_SURFACE: False}, True),
        (SolidName.CONE, {Trait.PRISM: True}, False),
        # arguable for some cubes
        (SolidName.CUBE, {Trait.RECTANGULAR_PRISM: True}, False),
        (FigureName.TRIANGLE, {Trait.SIDES_3: True}, True),
        # known by its name, only a square or a rhombus surely has all sides congruent
        (FigureName.SQUARE, {Trait.EQUAL_SIDES: True}, True),
        (FigureName.RHOMBUS, {Trait.EQUAL_SIDES: True}, True),
        (FigureName.RECTANGLE, {Trait.EQUAL_SIDES: False}, False),
        (FigureName.TRIANGLE, {Trait.EQUAL_SIDES: False}, False),
        # had or not, but beyond argument
        (SolidName.SPHERE, {Trait.CURVED_SURFACE: None}, True),
        (SolidName.CUBE, {Trait.RECTANGULAR_PRISM: None}, False),
    ],
)
def test_name_fits(name: FigureName | SolidName, wanted: dict[Trait, bool], expected: bool) -> None:
    """Whether every figure called ``name`` has each wanted trait, or doesn't, as it says."""
    assert _name_fits(name, wanted) is expected


@pytest.mark.parametrize(
    ("rows", "columns", "row", "column", "expected"),
    [
        (
            BASES,
            CURVED,
            1,
            0,
            {Trait.TWO_BASES: True, Trait.ONE_BASE: False, Trait.CURVED_SURFACE: True},
        ),
        (
            BASES,
            CURVED,
            0,
            1,
            {Trait.ONE_BASE: True, Trait.TWO_BASES: False, Trait.CURVED_SURFACE: False},
        ),
    ],
)
def test_box(
    rows: tuple[Heading, Heading],
    columns: tuple[Heading, Heading],
    row: int,
    column: int,
    expected: dict[Trait, bool],
) -> None:
    """What an item in a box must be: its row's and column's headings, and not the other row's or
    column's when that names another trait."""
    assert _box(rows, columns, row, column) == expected


@pytest.mark.parametrize(
    ("split", "other", "expected"),
    [
        (
            BASES,
            CURVED,
            {Trait.ONE_BASE: False, Trait.TWO_BASES: False, Trait.CURVED_SURFACE: None},
        ),
        # every figure has a curved surface or not
        (CURVED, BASES, None),
    ],
)
def test_gap(
    split: tuple[Heading, Heading],
    other: tuple[Heading, Heading],
    expected: dict[Trait, bool | None] | None,
) -> None:
    """What an item fitting neither heading must be, beyond argument under the other headings
    (``None``: had or not), or ``None`` when every figure fits one of ``split``."""
    assert _gap(split, other) == expected


@pytest.mark.parametrize(
    ("kind", "named", "rows", "columns", "expected"),
    [
        (SOLIDS, True, BASES, CURVED, True),
        (SOLIDS, True, TRIANGLES, VERTICES, True),
        (SOLIDS, False, TRIANGLES, VERTICES, True),
        # nothing has 1 base and is a prism
        (
            SOLIDS,
            True,
            BASES,
            (Heading(Trait.PRISM), Heading(Trait.PYRAMID)),
            False,
        ),
        # rows and columns never share a trait
        (
            SOLIDS,
            False,
            (Heading(Trait.VERTICES_5), Heading(Trait.VERTICES_6)),
            (Heading(Trait.VERTICES_6), Heading(Trait.VERTICES_6, False)),
            False,
        ),
        # a drawn equilateral triangle has all sides congruent; the name triangle may not
        (
            FLAT,
            False,
            (Heading(Trait.SIDES_3), Heading(Trait.SIDES_4)),
            (Heading(Trait.EQUAL_SIDES), Heading(Trait.EQUAL_SIDES, False)),
            True,
        ),
        (
            FLAT,
            True,
            (Heading(Trait.SIDES_3), Heading(Trait.SIDES_4)),
            (Heading(Trait.EQUAL_SIDES), Heading(Trait.EQUAL_SIDES, False)),
            False,
        ),
    ],
)
def test_table_pairs(
    kind: Drawn,
    named: bool,
    rows: tuple[Heading, Heading],
    columns: tuple[Heading, Heading],
    expected: bool,
) -> None:
    """Whether a table of ``kind``'s names, if ``named``, or figures can have these rows and
    columns: an item for each box, and no trait in both."""
    assert ((rows, columns) in _table_pairs(kind, named)) is expected


@pytest.mark.parametrize(
    ("rows", "columns", "picks", "expected_items", "expected_answer"),
    [
        # rows leave out the sphere, which has no base: it is the item left over
        (
            BASES,
            CURVED,
            [
                (BASES, CURVED),
                {Trait.ONE_BASE: False, Trait.TWO_BASES: False, Trait.CURVED_SURFACE: None},
                SolidName.CONE,
                SolidName.SQUARE_PYRAMID,
                SolidName.CYLINDER,
                SolidName.CUBE,
                SolidName.SPHERE,
            ],
            (
                SolidName.SPHERE,
                SolidName.CUBE,
                SolidName.CYLINDER,
                SolidName.SQUARE_PYRAMID,
                SolidName.CONE,
            ),
            (4, 3, 2, 1),
        ),
        # every solid fits a box: no item left over
        (
            TRIANGLES,
            VERTICES,
            [
                (TRIANGLES, VERTICES),
                SolidName.TRIANGULAR_PRISM,
                SolidName.SQUARE_PYRAMID,
                SolidName.CUBE,
                SolidName.CONE,
            ],
            (SolidName.CONE, SolidName.CUBE, SolidName.SQUARE_PYRAMID, SolidName.TRIANGULAR_PRISM),
            (3, 2, 1, 0),
        ),
    ],
)
def test_table_question(
    monkeypatch: pytest.MonkeyPatch,
    rows: tuple[Heading, Heading],
    columns: tuple[Heading, Heading],
    picks: list[object],
    expected_items: tuple[SolidName, ...],
    expected_answer: tuple[int, ...],
) -> None:
    """
    A table of solids' names: a name for each box, row by row, and one fitting neither row when
    the rows leave some out, shuffled; the answer, each box's item's position.

    - ``random.choice`` returns the case's picks: the rows and columns, what the item left over
      must be, then a name for each box and the one left over.
    - ``random.shuffle`` reverses the list.
    - ``random.randrange`` returns 2.
    """
    choice_returns(monkeypatch, picks)
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [2])
    assert table_question(SOLIDS, True, ALL_DRAWN) == TableQuestionData(
        expected_items, rows, columns, expected_answer, 2
    )


@pytest.mark.parametrize(
    ("drawn", "expected_traits", "expected_answer"),
    [
        (0.99, (Trait.PRISM, Trait.PYRAMID), ((True, False, False), (False, True, False))),
        # the traits the other way round
        (0.0, (Trait.PYRAMID, Trait.PRISM), ((False, True, False), (True, False, False))),
    ],
)
def test_checks_question(
    monkeypatch: pytest.MonkeyPatch,
    drawn: float,
    expected_traits: tuple[Trait, Trait],
    expected_answer: tuple[tuple[bool, ...], ...],
) -> None:
    """
    A checks table of solids' names: a prism, a pyramid and neither, the traits in either order,
    the answer for each trait whether each item has it.

    - ``random.choice`` returns the case's picks: the traits and checks, then the names.
    - ``random.random`` returns ``drawn``: below 0.5 turns the traits round.
    - ``random.randrange`` returns 3.
    """
    choice_returns(
        monkeypatch,
        [
            ((Trait.PRISM, Trait.PYRAMID), ((True, False), (False, True), (False, False))),
            SolidName.CUBE,
            SolidName.SQUARE_PYRAMID,
            SolidName.SPHERE,
        ],
    )
    random_returns(monkeypatch, [drawn])
    randrange_returns(monkeypatch, [3])
    assert checks_question(SOLIDS, True, ALL_DRAWN) == ChecksQuestionData(
        (SolidName.CUBE, SolidName.SQUARE_PYRAMID, SolidName.SPHERE),
        expected_traits,
        expected_answer,
        3,
    )


@pytest.mark.parametrize(
    ("form", "picks", "expected"),
    [
        # Set A two triangular prisms; Set B two spheres and a pyramid, which has triangular
        # faces too. Wrong: true of all of A and some of B (5 faces), then true of some of B and
        # none of A
        (
            RuleForm.ONE,
            [(Trait.PRISM, Trait.TRIANGULAR_FACE), *[LAST] * 20],
            SortingRuleQuestionData(
                (
                    (_object(DrawnObject.RIDGE_TENT), _object(DrawnObject.CHOCOLATE_BOX)),
                    (
                        _object(DrawnObject.MARBLE),
                        _object(DrawnObject.ORANGE),
                        _object(DrawnObject.STONE_PYRAMID),
                    ),
                ),
                RuleForm.ONE,
                ((Trait.PYRAMID, Trait.FACES_5, Trait.VERTICES_5, Trait.PRISM),),
                (Trait.PRISM,),
                1,
            ),
        ),
        # Group A two rectangular prisms, Group B two spheres. The first rule's one wrong trait
        # true of B, then a flat figure's; the second's never one of the first's
        (
            RuleForm.TWO,
            [(Trait.PRISM, Trait.NO_VERTICES), *[LAST] * 16],
            SortingRuleQuestionData(
                (
                    (_object(DrawnObject.TOOLBOX), _object(DrawnObject.JUICE_BOX)),
                    (_object(DrawnObject.ORANGE), _object(DrawnObject.MARBLE)),
                ),
                RuleForm.TWO,
                (
                    (Trait.QUADRILATERAL, Trait.CURVED_SURFACE, Trait.PRISM),
                    (Trait.RECTANGULAR_FACE, Trait.MORE_VERTICES, Trait.NO_VERTICES),
                ),
                (Trait.PRISM, Trait.NO_VERTICES),
                1,
            ),
        ),
    ],
)
def test_sorting_rule_question(
    monkeypatch: pytest.MonkeyPatch,
    form: RuleForm,
    picks: list[object],
    expected: SortingRuleQuestionData,
) -> None:
    """
    A sorting rule question about objects: the groups, the phrases for each rule, the right one
    last, and the answer.

    - ``random.choice`` returns the case's picks: the traits, then the last item.
    - ``random.shuffle`` reverses the list.
    - ``random.randrange`` returns 1.
    """
    choice_returns(monkeypatch, picks)
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [1])
    assert sorting_rule_question(REAL, form, ALL_DRAWN) == expected


@pytest.mark.parametrize(
    ("form", "picks", "drawn", "expected"),
    [
        # two of six objects have the trait, last after shuffling
        (
            SortForm.BOXES,
            [Trait.PRISM, 2, *[LAST] * 24],
            [],
            SortQuestionData(
                (
                    _object(DrawnObject.ORANGE),
                    _object(DrawnObject.MARBLE),
                    _object(DrawnObject.GLOBE),
                    _object(DrawnObject.FOOTBALL),
                    _object(DrawnObject.TOOLBOX),
                    _object(DrawnObject.JUICE_BOX),
                ),
                SortForm.BOXES,
                (Trait.PRISM,),
                (0, 0, 0, 0, 1, 1),
                1,
            ),
        ),
        # rooms 13, 7, 1, 2: a second object in the overlap, and the extra in a place with room
        # to spare, prism only
        (
            SortForm.VENN,
            [(Trait.PRISM, Trait.TRIANGULAR_FACE), *[LAST] * 25],
            [0.99, 0.0],
            SortQuestionData(
                (
                    _object(DrawnObject.TOOLBOX),
                    _object(DrawnObject.RIDGE_TENT),
                    _object(DrawnObject.CHOCOLATE_BOX),
                    _object(DrawnObject.STONE_PYRAMID),
                    _object(DrawnObject.JUICE_BOX),
                    _object(DrawnObject.ORANGE),
                ),
                SortForm.VENN,
                (Trait.PRISM, Trait.TRIANGULAR_FACE),
                (1, 3, 3, 2, 1, 0),
                1,
            ),
        ),
        # the traits the other way round, their rooms with them: a cone in circular base only, a
        # sphere in no vertices only
        (
            SortForm.VENN,
            [(Trait.NO_VERTICES, Trait.CIRCULAR_BASE), *[LAST] * 25],
            [0.0, 0.0],
            SortQuestionData(
                (
                    _object(DrawnObject.ORANGE),
                    _object(DrawnObject.PAPER_TOWEL_ROLL),
                    _object(DrawnObject.DRUM),
                    _object(DrawnObject.MARBLE),
                    _object(DrawnObject.PARTY_HAT),
                    _object(DrawnObject.STONE_PYRAMID),
                ),
                SortForm.VENN,
                (Trait.CIRCULAR_BASE, Trait.NO_VERTICES),
                (2, 3, 3, 2, 1, 0),
                1,
            ),
        ),
    ],
)
def test_sort_question(
    monkeypatch: pytest.MonkeyPatch,
    form: SortForm,
    picks: list[object],
    drawn: list[float],
    expected: SortQuestionData,
) -> None:
    """
    A sort question about six objects: each one's place, 1 for the first trait plus 2 for the
    second, shuffled.

    - ``random.choice`` returns the case's picks: the trait or traits, how many have the trait,
      then the last item.
    - ``random.random`` returns ``drawn``: below 0.5 turns a Venn diagram's traits round, then
      puts a second object in the overlap.
    - ``random.shuffle`` reverses the list.
    - ``random.randrange`` returns 1.
    """
    choice_returns(monkeypatch, picks)
    random_returns(monkeypatch, drawn)
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [1])
    assert sort_question(REAL, form, ALL_DRAWN) == expected


@pytest.mark.parametrize(
    ("kind", "pair", "expected"),
    [
        (REAL, (Trait.PRISM, Trait.TRIANGULAR_FACE), True),
        (MIXED, (Trait.POLYGON, Trait.VERTICES_4), True),
        # no object is a prism with a curved surface
        (REAL, (Trait.PRISM, Trait.CURVED_SURFACE), False),
        (SOLIDS, (Trait.PRISM, Trait.PYRAMID), False),
    ],
)
def test_venn_pairs(
    kind: Drawn | Literal["mixed"], pair: tuple[Trait, Trait], expected: bool
) -> None:
    """Whether a Venn diagram of ``kind``'s figures can have ``pair``: a figure for each of its
    four places."""
    assert (pair in _venn_pairs(kind)) is expected


@pytest.mark.parametrize(
    ("kind", "trait", "expected"),
    [
        (REAL, Trait.PRISM, True),
        (FLAT, Trait.QUADRILATERAL, True),
        # too few objects have a triangular face for four in a box
        (REAL, Trait.TRIANGULAR_FACE, False),
    ],
)
def test_box_traits(kind: Drawn, trait: Trait, expected: bool) -> None:
    """Whether two boxes of ``kind``'s figures can be sorted by ``trait``: four with it and four
    without."""
    assert (trait in _box_traits(kind)) is expected


@pytest.mark.parametrize(
    ("items", "pick", "expected", "offered"),
    [
        # an item left over: two swaps, two placings of it, or one of each; never two placings
        (
            5,
            ((0, 1), 2),
            ((1, 0, 2, 3), (0, 1, 4, 3), (1, 0, 4, 3)),
            22,
        ),
        # none left over: two swaps
        (
            4,
            ((0, 1), (0, 2)),
            ((1, 0, 2, 3), (2, 1, 0, 3), (2, 0, 1, 3)),
            6,
        ),
    ],
)
def test_wrong_tables(
    monkeypatch: pytest.MonkeyPatch,
    items: int,
    pick: tuple[object, object],
    expected: tuple[tuple[int, ...], ...],
    offered: int,
) -> None:
    """
    Three wrong tables: two mistakes, two items swapped within a row or a column or the item
    left over put in a box, and both together; and how many pairs of mistakes were offered.

    - ``random.choice`` returns the case's pick: the two mistakes.
    """
    pairs = choice_returns(monkeypatch, [pick])
    names = (SolidName.CUBE, SolidName.CONE, SolidName.CYLINDER, SolidName.SPHERE, SolidName.CUBE)
    data = TableQuestionData(names[:items], BASES, CURVED, (0, 1, 2, 3))
    assert (_wrong_tables(data), len(pairs[0])) == (expected, offered)


@pytest.mark.parametrize(
    ("picks", "expected"),
    [
        # one box, and the whole second row the wrong way round
        (
            [frozenset({(0, 0)}), frozenset({(1, 0), (1, 1), (1, 2)})],
            (
                ((False, False, False), (False, True, False)),
                ((True, False, False), (True, False, True)),
                ((False, False, False), (True, False, True)),
            ),
        ),
        # two boxes
        (
            [frozenset({(0, 1)}), frozenset({(1, 2)})],
            (
                ((True, True, False), (False, True, False)),
                ((True, False, False), (False, True, True)),
                ((True, True, False), (False, True, True)),
            ),
        ),
        # both rows the wrong way round
        (
            [frozenset({(0, 0), (0, 1), (0, 2)}), frozenset({(1, 0), (1, 1), (1, 2)})],
            (
                ((False, True, True), (False, True, False)),
                ((True, False, False), (True, False, True)),
                ((False, True, True), (True, False, True)),
            ),
        ),
    ],
)
def test_wrong_checks(
    monkeypatch: pytest.MonkeyPatch,
    picks: list[frozenset[tuple[int, int]]],
    expected: tuple[tuple[tuple[bool, ...], ...], ...],
) -> None:
    """
    Three wrong checks tables: two mistakes, a box checked wrongly or a row the wrong way round,
    and both together.

    - ``random.sample`` returns the case's picks: the two mistakes.
    """
    sample_returns(monkeypatch, [picks])
    assert _wrong_checks(((True, False, False), (False, True, False))) == expected


@pytest.mark.parametrize(
    ("answer", "pick", "expected"),
    [
        # one object in the overlap: one put in, and a swap
        (
            (3, 1, 2, 0, 1, 0),
            (((), (1,)), ((0,), (2,))),
            MultipleChoice(((1, 2), (2,), (0, 1), (0,)), frozenset({3})),
        ),
        # two: one left out, and a swap
        (
            (3, 3, 1, 2, 0, 0),
            (((0,), ()), ((1,), (2,))),
            MultipleChoice(((2,), (0, 2), (1,), (0, 1)), frozenset({3})),
        ),
    ],
)
def test_overlap_choices(
    monkeypatch: pytest.MonkeyPatch,
    answer: tuple[int, ...],
    pick: object,
    expected: MultipleChoice[object],
) -> None:
    """
    Four lists of the figures in a Venn diagram's overlap: the right one, two mistakes, and both
    together.

    - ``random.choice`` returns the case's pick: the two mistakes, each the figures taken out and
      those put in.
    - ``random.shuffle`` reverses the list, so the right list is last.
    """
    choice_returns(monkeypatch, [pick])
    reverse_shuffle(monkeypatch)
    assert _overlap_choices(answer) == expected


def test_overlap_of_two_offers_one_left_out_with_a_swap_of_the_other(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With two figures in the overlap, the pairs of mistakes offered each leave one out and swap
    the other for a figure in one circle only, so the right list is among the longest as often
    as the shortest.

    - ``random.choice`` returns the last item; the items offered are recorded.
    """
    offered = choice_returns(monkeypatch, [LAST])
    reverse_shuffle(monkeypatch)
    _overlap_choices((3, 3, 1, 2, 0, 0))
    assert offered == [
        [
            (((0,), ()), ((1,), (2,))),
            (((0,), ()), ((1,), (3,))),
            (((1,), ()), ((0,), (2,))),
            (((1,), ()), ((0,), (3,))),
        ]
    ]


TURNED_CHOICES = _Settings(frozenset({FLAT}), turned=True, choices=True)
TURNED_WRITTEN = _Settings(frozenset({FLAT}), turned=True, choices=False)

# A cut figure question's call, as the stand-in records it: form, turned, sides, counts, names,
# only triangles, other sides
type _CutCall = tuple[
    CutForm, bool, int, tuple[int, ...] | None, tuple[FigureName, ...], bool, dict[int, object]
]


def _record_cut_question(monkeypatch: pytest.MonkeyPatch) -> list[_CutCall]:
    """Replace the generator's ``cut_question`` with a stand-in that records each call, its
    arguments in order with their defaults, and return the calls."""
    calls: list[_CutCall] = []

    def cut_question(
        form: CutForm,
        turned: bool,
        sides: int = 4,
        counts: tuple[int, ...] | None = None,
        names: tuple[FigureName, ...] = (),
        only_triangles: bool = False,
        other_sides: dict[int, object] | None = None,
    ) -> None:
        calls.append((form, turned, sides, counts, tuple(names), only_triangles, other_sides or {}))

    monkeypatch.setattr(generator, "cut_question", cut_question)
    return calls


@pytest.mark.parametrize(
    ("used", "settings", "drawn", "expected"),
    [
        # names first, as the last form; 0.0 makes it the puzzle of triangles
        (
            Counter(),
            TURNED_CHOICES,
            [0.0],
            (
                CutForm.NAMES,
                True,
                4,
                (2,),
                (FigureName.SQUARE, FigureName.PARALLELOGRAM),
                True,
                {},
            ),
        ),
        # names aimed at the last pair of names
        (
            Counter(),
            TURNED_CHOICES,
            [0.99],
            (
                CutForm.NAMES,
                True,
                4,
                None,
                (FigureName.PARALLELOGRAM, FigureName.TRAPEZOID),
                False,
                {},
            ),
        ),
        # how many with choices: quadrilaterals, the last of triangles and quadrilaterals
        (
            Counter({(CUT, CutForm.NAMES): 1}),
            TURNED_CHOICES,
            [],
            (CutForm.HOW_MANY, True, 4, None, (), False, {}),
        ),
        # how many written: hexagons, the last of every number of sides
        (
            Counter({(CUT, CutForm.NAMES): 1}),
            TURNED_WRITTEN,
            [],
            (CutForm.HOW_MANY, True, 6, None, (), False, {}),
        ),
        # which: hexagons, a cut that misses asking about the other sides
        (
            Counter({(CUT, CutForm.NAMES): 1, (CUT, CutForm.HOW_MANY): 1}),
            TURNED_CHOICES,
            [],
            (CutForm.WHICH, True, 6, None, (), False, {3: (2, 3), 4: (2, 3), 5: (1, 2)}),
        ),
    ],
)
def test_cut_asks_the_least_used_form_with_its_sides_names_or_puzzle(
    monkeypatch: pytest.MonkeyPatch,
    used: Counter[object],
    settings: _Settings,
    drawn: list[float],
    expected: _CutCall,
) -> None:
    """
    A cut figure question is asked in the form used least, with the sides, names or puzzle that
    form takes, and the sheet's turning passed on.

    - ``cut_question`` records its call.
    - ``random.choice`` returns the last item.
    - ``random.random`` returns ``drawn``: below 0.2 makes a names question the puzzle of
      triangles.
    """
    calls = _record_cut_question(monkeypatch)
    choose_last(monkeypatch)
    random_returns(monkeypatch, drawn)
    _cut(settings, used)
    assert calls == [expected]


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, (5,)),
        (1, (5, 6)),
        (2, (3, 4)),
        (3, (3, 4)),
        (4, ()),
    ],
)
def test_cut_tile_sides_are_those_a_hand_drawn_figure_has_that_count_of(
    count: int, expected: tuple[int, ...]
) -> None:
    """The sides a tiles sheet's how many cut figure question may ask about with ``count`` for
    an answer are those one of the hand-drawn triangle figures has ``count`` sections with."""
    assert _cut_tile_sides(count) == expected


def test_cut_tile_counts_are_zero_to_three() -> None:
    """A tiles sheet's how many cut figure answers are 0 to 3, the counts the hand-drawn
    figures have."""
    assert CUT_TILE_COUNTS == (0, 1, 2, 3)


def test_cut_tile_question_aims_every_sides_at_the_count(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A tiles sheet's how many cut figure question for an answer of 1 asks about hexagons, the
    last of pentagons and hexagons, a cut that misses asking about the other sides with 1.

    - ``cut_question`` records its call.
    - ``random.choice`` returns the last item.
    """
    calls = _record_cut_question(monkeypatch)
    choose_last(monkeypatch)
    _cut_tile_question(1, TURNED_WRITTEN)
    assert calls == [(CutForm.HOW_MANY, True, 6, (1,), (), False, {3: (1,), 4: (1,), 5: (1,)})]


@pytest.mark.parametrize(
    ("rules", "expected"),
    [
        # a polygon is only flat, a prism only solid
        ((Trait.POLYGON, Trait.PRISM, Trait.NO_VERTICES), True),
        # a triangle has 3 vertices: none only a solid can have
        ((Trait.POLYGON, Trait.QUADRILATERAL, Trait.VERTICES_3), False),
        # none only a flat figure can have
        ((Trait.PRISM, Trait.PYRAMID, Trait.CURVED_SURFACE), False),
    ],
)
def test_mixes_needs_a_rule_only_flat_figures_have_and_one_only_solids_have(
    rules: tuple[Trait, ...], expected: bool
) -> None:
    """Rules are about flat figures and solids both when one only flat figures can have and one
    only solids can are among them."""
    assert _mixes(rules) == expected


@pytest.mark.parametrize(
    ("rules", "subject", "expected"),
    [
        (
            (Trait.POLYGON, Trait.PRISM, Trait.NO_VERTICES),
            FigureName.SQUARE,
            (FigureName.CIRCLE, SolidName.SPHERE),
        ),
        ((Trait.PRISM, Trait.PYRAMID, Trait.CURVED_SURFACE), SolidName.CUBE, (SolidName.CONE,)),
        (
            (Trait.EQUAL_SIDES, Trait.SIDES_3, Trait.SIDES_4),
            FigureName.SQUARE,
            (FigureName.OCTAGON,),
        ),
    ],
)
def test_claim_names_follow_the_rules_when_mixed_else_the_subject(
    monkeypatch: pytest.MonkeyPatch,
    rules: tuple[Trait, Trait, Trait],
    subject: FigureName | SolidName,
    expected: tuple[FigureName | SolidName, ...],
) -> None:
    """
    A named groups question's other statements are about mixed names when its rules are about
    flat figures and solids both, else solids' or flat figures' names as its subject is.

    - ``_GROUP_NAMES`` holds stand-in names: an octagon for flat figures, a cone for solids, a
      circle and a sphere mixed.
    """
    monkeypatch.setitem(generator._GROUP_NAMES, FLAT, (FigureName.OCTAGON,))
    monkeypatch.setitem(generator._GROUP_NAMES, SOLIDS, (SolidName.CONE,))
    monkeypatch.setitem(generator._GROUP_NAMES, MIXED, (FigureName.CIRCLE, SolidName.SPHERE))
    data = GroupsQuestionData("Maria", rules, subject, (0,))
    assert _claim_names(data) == expected


ALL_GROUPS = ((0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2))


@pytest.mark.parametrize(
    ("kind", "drawn", "expected"),
    [
        (FLAT, False, ALL_GROUPS),
        (FLAT, True, ALL_GROUPS),
        (REAL, True, ALL_GROUPS),
        # an object is never named
        (REAL, False, ()),
    ],
)
def test_group_answers_are_those_some_figure_can_have(
    kind: Drawn, drawn: bool, expected: tuple[tuple[int, ...], ...]
) -> None:
    """A groups question's possible answers are the groups some figure of the kind, shown or
    named, can be put into."""
    assert _group_answers(kind, drawn) == expected


@pytest.mark.parametrize(
    ("kind", "item", "expected"),
    [
        (REAL, DrawnObject.CAN, SolidName.CYLINDER),
        (SOLIDS, solids_named(SolidName.CUBE)[0], SolidName.CUBE),
    ],
)
def test_key_of_finds_the_pool_holding_an_item(
    kind: Drawn, item: DrawnObject | Solid, expected: SolidName
) -> None:
    """An item's key is the name of the pool of its kind that holds it."""
    assert _key_of(kind, item) == expected


OBJECT_RULES = (Trait.NO_VERTICES, Trait.PRISM, Trait.PYRAMID)


@pytest.mark.parametrize(
    ("kind", "groups", "drawn", "settings", "picks", "members", "expected_wanted", "expected"),
    [
        # a named square, its two groups first
        (
            FLAT,
            (0, 1),
            False,
            ALL_DRAWN,
            [(FigureName.SQUARE, (Trait.EQUAL_SIDES, Trait.SIDES_3, Trait.SIDES_4)), "Maria"],
            [],
            [],
            GroupsQuestionData(
                "Maria",
                (Trait.EQUAL_SIDES, Trait.SIDES_4, Trait.SIDES_3),
                FigureName.SQUARE,
                (0, 1),
                (),
                3,
            ),
        ),
        # a shown ball, written: no vertices in the middle group
        (
            REAL,
            (1,),
            True,
            ALL_DRAWN,
            [(OBJECT_RULES, (Trait.NO_VERTICES,)), "Maria"],
            [DrawnObject.BALL],
            [{Trait.NO_VERTICES: True, Trait.PRISM: False, Trait.PYRAMID: False}],
            GroupsQuestionData(
                "Maria",
                (Trait.PRISM, Trait.NO_VERTICES, Trait.PYRAMID),
                0,
                (1,),
                (_object(DrawnObject.BALL),),
                3,
            ),
        ),
        # with choices: claims of 1, 2 and 3 groups; 1 from a figure in none, 2 from one in
        # the pyramid group only, as no object is in all three; 3 from two groups, which no
        # object is in, so any object
        (
            REAL,
            (1,),
            True,
            _Settings(frozenset(Drawn), turned=False, choices=True),
            [(OBJECT_RULES, (Trait.NO_VERTICES,)), (0,), (0, 1), (0, 1, 2), "Maria"],
            [DrawnObject.BALL, DrawnObject.PARTY_HAT, DrawnObject.STONE_PYRAMID, DrawnObject.CAN],
            [
                {Trait.NO_VERTICES: True, Trait.PRISM: False, Trait.PYRAMID: False},
                {Trait.NO_VERTICES: False, Trait.PRISM: False, Trait.PYRAMID: False},
                {Trait.NO_VERTICES: False, Trait.PRISM: False, Trait.PYRAMID: True},
                {Trait.NO_VERTICES: None, Trait.PRISM: None, Trait.PYRAMID: None},
            ],
            GroupsQuestionData(
                "Maria",
                (Trait.PRISM, Trait.NO_VERTICES, Trait.PYRAMID),
                3,
                (1,),
                (
                    _object(DrawnObject.CAN),
                    _object(DrawnObject.STONE_PYRAMID),
                    _object(DrawnObject.PARTY_HAT),
                    _object(DrawnObject.BALL),
                ),
                3,
            ),
        ),
    ],
)
def test_groups_question(
    monkeypatch: pytest.MonkeyPatch,
    kind: Drawn,
    groups: tuple[int, ...],
    drawn: bool,
    settings: _Settings,
    picks: list[object],
    members: list[DrawnObject],
    expected_wanted: list[dict[Trait, bool | None]],
    expected: GroupsQuestionData,
) -> None:
    """
    A groups question puts its subject's groups at the answer's positions; as multiple choice,
    each other figure is asked to lack or have the rules so its false statement can claim the
    dealt count of groups, any figure when none can.

    - ``random.choice`` returns the case's picks: the subject and its rules, each claim's
      groups, the person.
    - ``random.shuffle`` reverses the list, so the subject comes last.
    - ``random.randrange`` returns 3, the wording.
    - ``_member`` records what it's asked for, adds the case's next object to the figures taken
      and returns it in its last position.
    """
    choice_returns(monkeypatch, picks)
    reverse_shuffle(monkeypatch)
    randrange_returns(monkeypatch, [3])
    wanted: list[dict[Trait, bool | None]] = []
    objects = iter(members)

    def member(
        kind: object,
        settings: object,
        taken: set[object],
        asked: dict[Trait, bool | None] | None = None,
        group: object = None,
    ) -> ShownObject:
        wanted.append(dict(asked or {}))
        item = next(objects)
        taken.add(item)
        return _object(item)

    monkeypatch.setattr(generator, "_member", member)
    assert groups_question(kind, groups, drawn, settings) == expected
    assert wanted == expected_wanted
