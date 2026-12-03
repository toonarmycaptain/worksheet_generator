"""
Random generation of quadrilaterals questions: which figures are quadrilaterals, the best name
for one shape or a group, which figures appear to be none of the five names, which set has only
figures that do, the quadrilaterals among a cut figure's sections, which groups a figure could
be put into, drawing a quadrilateral none of the five names fits, and riddles, reasons and
statements, written, as multiple choice, or with distinct answers for a self-check tiles sheet.

Every figure is picked from the pools in ``core.figures.shapes`` by its name or its sides, never
drawn again for failing to fit, and no figure is shown twice in a question. Figures are turned
and mirrored at random, or with ``turned`` False each stands on a side. Cut figures are cut as
``core.figures.cuts`` steers, and take a hand-drawn figure when a cut misses its count.
"""

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache

from core.cut_figures.data import CutForm, CutQuestionData, cut_of
from core.cut_figures.generator import (
    PIECE_PAIRS,
    TRIANGLES_NAMES,
    TRIANGLES_SHARE,
    WHICH_COUNTS,
    cut_question,
    piece_name_choices,
    section_choices,
)
from core.figure_groups.data import (
    FLAT_GROUP_NAMES,
    FLAT_GROUP_RULES,
    GROUP_ANSWERS,
    GroupsQuestionData,
)
from core.figure_groups.generator import (
    CLAIM_SIZE,
    claim_sizes,
    drawn_fit,
    groups_choices,
    named_subjects,
    question_about,
    rule_sets,
    subjects,
)
from core.figures.attributes import FigureName, figure_name
from core.figures.cuts import QUADRILATERAL
from core.figures.flat import (
    CutFigure,
    DotGrid,
    Figure,
    LatticePolygon,
    ShownFigure,
)
from core.figures.shapes import (
    CURVED_SHAPES,
    MOST_SIDES,
    figures_named,
    polygons_with_sides,
    random_curved_shape,
    random_polygon,
    random_pose,
    resting_pose,
)
from core.figures.traits import Fit, Trait, named_fit
from core.names import NAMES
from core.quadrilaterals.data import (
    BEST_NAMES,
    FIVE_NAMES,
    WORDINGS,
    AllNamedQuestionData,
    BestNameQuestionData,
    ClueForm,
    CountClue,
    DrawnChoiceQuestionData,
    DrawQuestionData,
    FindForm,
    FindQuestionData,
    GroupNameQuestionData,
    NotNamedQuestionData,
    Option,
    QuadrilateralsQuestion,
    QuadrilateralsQuestionData,
    Reason,
    RiddleQuestionData,
    Statement,
    StatementKind,
    StatementsQuestionData,
    WhyQuestionData,
)
from core.quadrilaterals.data import QuestionType as Type
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice

ROW_FIGURES = 5  # in a find question's row, and a not named question's
HOW_MANY_FIGURES = 8
GROUP_FIGURES = 3
SET_FIGURES = 4
SETS = 4
# Of a not named question's figures, how many none of the five names fit, two as often as one
# or three, so the right list of figures is no more often the shortest than another
NOT_NAMED_COUNTS = (1, 2, 2, 3)
DENTED_SHARE = 0.25  # of quadrilaterals none of the five names fit, those with a dent
DEFAULT_MOST_SIDES = 8  # a figure that isn't a quadrilateral has at most this many sides
WRONG_OPTIONS = 3  # beside the right choice, when one choice is right


def _by_rows(shown: int) -> tuple[int, ...]:
    """Return every count from 0 to ``shown``, each as often as the rows of four counts from 0
    to ``shown`` that hold it, as ``_counts_beside`` chooses them: so with choices beside it,
    each count in a row is as likely right."""
    return tuple(
        count
        for count in range(shown + 1)
        for _ in range(min(count, shown - WRONG_OPTIONS) - max(count - WRONG_OPTIONS, 0) + 1)
    )


# The quadrilaterals among a how many question's eight: 0 and 8 once, 3 to 5 four times
HOW_MANY_COUNTS = _by_rows(HOW_MANY_FIGURES)
# The kinds of question a self-check tiles sheet can ask, each with one answer to write: a find
# or a cut figure question asks how many
TILE_TYPES = (Type.FIND, Type.BEST_NAME, Type.GROUP_NAME, Type.CUT, Type.GROUPS)
NAME_TYPES = (Type.BEST_NAME, Type.GROUP_NAME)  # whose answers are names, drawn from one pool
CURVED = 0  # in place of a count of sides, a curved shape

# The rules a groups question's table is drawn from
GROUP_RULES = FLAT_GROUP_RULES
# The figures a groups question is about
GROUP_NAMES = FLAT_GROUP_NAMES

DRAW_GRID = DotGrid(6, 6)
# The answer key's example of a quadrilateral none of the five names fits: a kite with unequal
# sides, two of its corners right angles
DRAW_EXAMPLE = LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1)))
DRAWN_CHOICES = 4
NOT_QUADRILATERALS = (
    FigureName.TRIANGLE,
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.OCTAGON,
)
# The best names that may have sides not all congruent, so fit a riddle saying so
UNEQUAL_NAMES = (
    FigureName.RECTANGLE,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.QUADRILATERAL,
)
EQUAL_NAMES = (FigureName.SQUARE, FigureName.RHOMBUS)  # always with all sides congruent
WRONG_REASONS = (
    Reason.POLYGON,
    Reason.CONGRUENT,
    Reason.THREE_SIDES,
    Reason.FIVE_SIDED_POLYGON,
    Reason.FIVE_VERTICES,
)
# Each right reason's wrong twin, worded as it is with another count
REASON_TWINS = {
    Reason.FOUR_SIDES: Reason.THREE_SIDES,
    Reason.FOUR_SIDED_POLYGON: Reason.FIVE_SIDED_POLYGON,
}
STATEMENTS = 4
TRUE_COUNTS = (1, 2, 2, 3)  # of a written statements question's, as not named counts
# The quadrilaterals among a cut figure's sections, but for a how many question's off tiles
CUT_QUADRILATERALS = WHICH_COUNTS[QUADRILATERAL]


@dataclass(frozen=True)
class _Settings:
    """A sheet's figure settings: whether figures are turned, the most sides one that isn't a
    quadrilateral has, and whether questions have lettered choices."""

    turned: bool
    most_sides: int
    choices: bool


def generate_quadrilaterals_questions(
    count: int,
    question_types: Sequence[Type],
    *,
    turned: bool = True,
    most_sides: int = DEFAULT_MOST_SIDES,
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[QuadrilateralsQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled.

    Each question takes the form or the answer its type has used least so far, so a sheet varies:
    a find question asks for two quadrilaterals, every one, or how many; a name question's
    answer is each of the six best names in turn; a cut figure question asks which sections,
    how many, or a puzzle's names, aimed at each pair of names in turn, or ``TRIANGLES_SHARE``
    of the time at a square and a parallelogram among triangles; a groups question's
    answer is each set of groups in turn, about a named figure or a drawn one; a clues question
    is a riddle, a reason or statements.
    Figures that aren't quadrilaterals are triangles, polygons of 5 to ``most_sides`` sides and
    curved shapes. With ``turned``, each figure is turned and mirrored at random, a cut figure a
    quarter turn; without, each stands on a side. Written, each asks for its answer, or for a
    drawing; with ``multiple_choice``, it has lettered choices whose wrong ones are the usual
    mistakes.

    With ``distinct_answers``, as the self-check tiles case needs, no two answers are the same:
    find and cut figure questions ask how many, and names, counts and sets of groups are each
    used once. Types with no single answer are left out, and a type that runs out of answers
    gives its place to the next.

    Raises ``ValueError`` if ``question_types`` is empty, if ``most_sides`` isn't 3 to 12, if
    both ``multiple_choice`` and ``distinct_answers`` are given, if ``distinct_answers`` is given
    with none of ``TILE_TYPES``, or if it asks for more than ``count_possible_answers``.
    """
    if not question_types:
        raise ValueError("A question type is needed.")
    if not 3 <= most_sides <= MOST_SIDES:
        raise ValueError(f"A figure has 3 to {MOST_SIDES} sides at most, not {most_sides}.")
    if multiple_choice and distinct_answers:
        raise ValueError("Multiple-choice questions have no answers to keep distinct.")
    settings = _Settings(turned, most_sides, multiple_choice)
    if distinct_answers:
        return _tiles_sheet(count, question_types, settings)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    used: Counter[object] = Counter()
    questions = []
    for question_type in types:
        data = _question(question_type, settings, used)
        response = _response(data) if multiple_choice else FreeResponse()
        questions.append(Question(data, response))
    return questions


def count_possible_answers(question_types: Sequence[Type]) -> int:
    """Return the most questions of ``question_types`` a self-check tiles sheet can have with
    distinct answers: the six best names, for name questions, the counts, for find ones, or
    those a cut figure has, and the sets of groups, for groups ones."""
    names = len(BEST_NAMES) if any(each in NAME_TYPES for each in question_types) else 0
    if Type.FIND in question_types:
        counts = len(set(HOW_MANY_COUNTS))
    else:
        counts = len(CUT_QUADRILATERALS) if Type.CUT in question_types else 0
    groups = len(GROUP_ANSWERS) if Type.GROUPS in question_types else 0
    return names + counts + groups


def _least_used[Kind](kinds: Sequence[Kind], used: Counter[object], key: object) -> Kind:
    """Return one of ``kinds`` used least so far under ``key``, at random among those, and count
    it."""
    fewest = min(used[key, kind] for kind in kinds)
    kind = random.choice([each for each in kinds if used[key, each] == fewest])
    used[key, kind] += 1
    return kind


def _question(
    question_type: Type, settings: _Settings, used: Counter[object]
) -> QuadrilateralsQuestionData:
    """Return a question of ``question_type``, its form or answer the one used least so far."""
    match question_type:
        case Type.FIND:
            return find_question(_least_used(tuple(FindForm), used, question_type), settings)
        case Type.BEST_NAME:
            return best_name_question(_least_used(BEST_NAMES, used, question_type), settings)
        case Type.GROUP_NAME:
            return group_name_question(_least_used(BEST_NAMES, used, question_type), settings)
        case Type.NOT_NAMED:
            return not_named_question(settings)
        case Type.ALL_NAMED:
            return all_named_question(settings)
        case Type.CUT:
            cut_form = _least_used(tuple(CutForm), used, question_type)
            if cut_form is CutForm.NAMES and random.random() < TRIANGLES_SHARE:
                return cut_question(
                    cut_form,
                    settings.turned,
                    counts=(2,),
                    names=TRIANGLES_NAMES,
                    only_triangles=True,
                )
            if cut_form is CutForm.NAMES:
                names = _least_used(PIECE_PAIRS, used, (question_type, cut_form))
                return cut_question(cut_form, settings.turned, names=names)
            return cut_question(cut_form, settings.turned)
        case Type.GROUPS:
            groups = _least_used(GROUP_ANSWERS, used, question_type)
            drawn = _least_used((False, True), used, (question_type, "drawn"))
            return groups_question(groups, drawn, settings)
        case Type.DRAW:
            return drawn_choice_question(settings) if settings.choices else draw_question()
        case Type.CLUES:
            form = _least_used(tuple(ClueForm), used, question_type)
            return clue_question(form, settings, used)


# --- figures


def _shown(figure: Figure, settings: _Settings) -> ShownFigure:
    """Return ``figure`` turned at random, or standing on a side unless ``settings.turned``."""
    return ShownFigure(figure, random_pose() if settings.turned else resting_pose(figure))


def _quadrilateral(name: FigureName, taken: set[Figure]) -> Figure:
    """
    Return a random quadrilateral whose best name is ``name``, not one of ``taken``, and add it
    there. One that none of the five names fits has a dent ``DENTED_SHARE`` of the time, such as
    a dart.
    """
    pool = figures_named(name)
    if name is FigureName.QUADRILATERAL:
        dented = random.random() < DENTED_SHARE
        pool = tuple(each for each in pool if _dented(each) == dented)
    figure = random.choice([each for each in pool if each not in taken])
    taken.add(figure)
    return figure


def _dented(figure: Figure | CutFigure) -> bool:
    """Whether ``figure`` is a polygon with a dent."""
    return isinstance(figure, LatticePolygon) and figure.dents > 0


def _not_quadrilateral(settings: _Settings, taken: set[Figure]) -> Figure:
    """
    Return a random figure that isn't a quadrilateral, not one of ``taken``, and add it there: a
    triangle, twice as often as any other kind, a polygon of 5 to ``settings.most_sides`` sides,
    or a curved shape, of the kinds with a figure left.
    """
    kinds = [
        sides
        for sides in (3, 3, *range(5, settings.most_sides + 1), CURVED)
        if any(
            each not in taken
            for each in (CURVED_SHAPES if sides == CURVED else polygons_with_sides(sides))
        )
    ]
    sides = random.choice(kinds)
    figure = random_curved_shape(taken) if sides == CURVED else random_polygon(sides, taken=taken)
    taken.add(figure)
    return figure


def _placed[Item](
    first: Sequence[Item], rest: Sequence[Item]
) -> tuple[tuple[Item, ...], tuple[int, ...]]:
    """Return ``first`` and ``rest`` shuffled together, and the positions ``first`` landed in,
    in order."""
    tagged = [(item, True) for item in first] + [(item, False) for item in rest]
    random.shuffle(tagged)
    return (
        tuple(item for item, _ in tagged),
        tuple(index for index, (_, mark) in enumerate(tagged) if mark),
    )


# --- questions


def find_question(
    form: FindForm, settings: _Settings, quadrilaterals: int | None = None
) -> FindQuestionData:
    """
    Return a find question in ``form``: five figures, two of them quadrilaterals, or one to
    four for every one; or eight, ``quadrilaterals`` of them, or a count from
    ``HOW_MANY_COUNTS``, for how many. The quadrilaterals' best names are the six, shuffled,
    dealt in turn.
    """
    if form is FindForm.HOW_MANY:
        shown = HOW_MANY_FIGURES
        wanted = random.choice(HOW_MANY_COUNTS) if quadrilaterals is None else quadrilaterals
    else:
        shown = ROW_FIGURES
        wanted = 2 if form is FindForm.TWO else random.randint(1, ROW_FIGURES - 1)
    taken: set[Figure] = set()
    dealt = random.sample(BEST_NAMES, len(BEST_NAMES))  # dealt in turn: no name more than twice
    found = [_quadrilateral(dealt[index % len(dealt)], taken) for index in range(wanted)]
    others = [_not_quadrilateral(settings, taken) for _ in range(shown - wanted)]
    figures, answer = _placed(
        [_shown(each, settings) for each in found], [_shown(each, settings) for each in others]
    )
    return FindQuestionData(figures, form, answer, random.randrange(WORDINGS))


def best_name_question(name: FigureName, settings: _Settings) -> BestNameQuestionData:
    """Return a best name question whose answer is ``name``, one of the six best names."""
    figure = _shown(_quadrilateral(name, set()), settings)
    return BestNameQuestionData(figure, name, random.randrange(WORDINGS))


def group_name_question(name: FigureName, settings: _Settings) -> GroupNameQuestionData:
    """
    Return a group name question whose answer is ``name``: three figures it's the best name of,
    or for "quadrilateral", three with different best names, a trapezoid or a quadrilateral none
    of the five fits among them, so no narrower name fits them all.
    """
    if name is FigureName.QUADRILATERAL:
        odd = random.choice((FigureName.TRAPEZOID, FigureName.QUADRILATERAL))
        rest = random.sample([each for each in BEST_NAMES if each is not odd], GROUP_FIGURES - 1)
        names = random.sample([odd, *rest], GROUP_FIGURES)
    else:
        names = [name] * GROUP_FIGURES
    taken: set[Figure] = set()
    figures = tuple(_shown(_quadrilateral(each, taken), settings) for each in names)
    return GroupNameQuestionData(figures, name, random.randrange(WORDINGS))


def not_named_question(settings: _Settings) -> NotNamedQuestionData:
    """Return a not named question: five quadrilaterals, one to three of them none of the five
    names, the rest a trapezoid and others with different names from the five."""
    unnamed = random.choice(NOT_NAMED_COUNTS)
    others = [each for each in FIVE_NAMES if each is not FigureName.TRAPEZOID]
    names = [FigureName.TRAPEZOID, *random.sample(others, ROW_FIGURES - unnamed - 1)]
    taken: set[Figure] = set()
    figures, answer = _placed(
        [_shown(_quadrilateral(FigureName.QUADRILATERAL, taken), settings) for _ in range(unnamed)],
        [_shown(_quadrilateral(each, taken), settings) for each in names],
    )
    return NotNamedQuestionData(figures, answer, random.randrange(WORDINGS))


def all_named_question(settings: _Settings) -> AllNamedQuestionData:
    """
    Return an all named question: four sets of four quadrilaterals with different names from the
    five. In every set but one, one of them is swapped for a quadrilateral none of the five
    fits, with a dent in one set.
    """
    taken: set[Figure] = set()
    right = [
        _shown(_quadrilateral(each, taken), settings)
        for each in random.sample(FIVE_NAMES, SET_FIGURES)
    ]
    wrong = []
    for dented in random.sample([True] + [False] * (SETS - 2), SETS - 1):
        named = [
            _shown(_quadrilateral(each, taken), settings)
            for each in random.sample(FIVE_NAMES, SET_FIGURES - 1)
        ]
        odd = _shown(_odd_quadrilateral(dented, taken), settings)
        named.insert(random.randrange(SET_FIGURES), odd)
        wrong.append(tuple(named))
    sets, (answer,) = _placed([tuple(right)], wrong)
    return AllNamedQuestionData(sets, answer, random.randrange(WORDINGS))


def _odd_quadrilateral(dented: bool, taken: set[Figure]) -> Figure:
    """Return a random quadrilateral none of the five names fits, with a dent or without, not one
    of ``taken``, and add it there."""
    pool = [
        each
        for each in figures_named(FigureName.QUADRILATERAL)
        if _dented(each) == dented and each not in taken
    ]
    figure = random.choice(pool)
    taken.add(figure)
    return figure


# --- cut figures


# --- groups


def groups_question(
    groups: tuple[int, ...], drawn: bool, settings: _Settings
) -> GroupsQuestionData:
    """
    Return a groups question whose answer is ``groups``: three of ``GROUP_RULES`` with no two
    alike, and a figure that always fits those groups' rules and never the others', known by
    its name, or with ``drawn``, shown. As multiple choice, three other figures, each with a
    different name, come with false statements, each wrong about a group the figure always or
    never fits and claiming a count of groups from ``claim_sizes``: so each fits the rules
    beyond argument, having the count of them ``CLAIM_SIZE`` says claims that many, where a
    figure of a name not yet shown can.
    """
    if not drawn:
        name, rules = random.choice(named_subjects(len(groups), GROUP_RULES, GROUP_NAMES))
        return question_about(groups, rules, [named_fit(name, rule) for rule in rules], name)
    (name, pattern), rules = random.choice(_drawn_subjects(len(groups)))
    fits = [pattern[GROUP_RULES.index(rule)] for rule in rules]
    taken: set[Figure] = set()
    subject = _group_figure(name, pattern, taken)
    if not settings.choices:
        return question_about(groups, rules, fits, 0, (_shown(subject, settings),))
    others = []
    left = [each for each in GROUP_NAMES if each is not name]
    for size in claim_sizes():
        kinds = [
            (each, held)
            for each, held in _drawn_kinds()
            if each in left and _claims(held, rules, size)
        ]
        other = random.choice(sorted({each for each, _ in kinds}, key=GROUP_NAMES.index) or left)
        patterns = [held for each, held in kinds if each is other]
        others.append(_group_figure(other, random.choice(patterns) if patterns else None, taken))
        left.remove(other)
    figures, (position,) = _placed(
        [_shown(subject, settings)], [_shown(each, settings) for each in others]
    )
    return question_about(groups, rules, fits, position, figures)


@cache
def _drawn_subjects(
    size: int,
) -> tuple[tuple[tuple[FigureName, tuple[Fit, ...]], tuple[Trait, ...]], ...]:
    """Return every kind of drawn figure a groups question with ``size`` groups for an answer
    can be about, with a set of rules of which it always fits ``size`` and never the rest: a
    kind is a name with how its figures fit each of ``GROUP_RULES``."""
    kinds = [(kind, dict(zip(GROUP_RULES, kind[1], strict=True))) for kind in _drawn_kinds()]
    return subjects(size, rule_sets(GROUP_RULES, GROUP_NAMES), kinds)


@cache
def _drawn_kinds() -> tuple[tuple[FigureName, tuple[Fit, ...]], ...]:
    """Return each name a drawn figure in a groups question can have, with how it fits each of
    ``GROUP_RULES``, for every kind the pools hold."""
    return tuple(
        sorted(
            {(name, _pattern(each)) for name in GROUP_NAMES for each in figures_named(name)},
            key=lambda kind: (GROUP_NAMES.index(kind[0]), [each.value for each in kind[1]]),
        )
    )


def _pattern(figure: Figure) -> tuple[Fit, ...]:
    """Return how ``figure`` fits each of ``GROUP_RULES``."""
    return tuple(drawn_fit(rule, ShownFigure(figure)) for rule in GROUP_RULES)


def _claims(pattern: tuple[Fit, ...], rules: Sequence[Trait], size: int) -> bool:
    """Whether a figure fitting ``GROUP_RULES`` as ``pattern`` says is beyond argument on each of
    ``rules`` and has as many of them as a false statement claiming ``size`` groups is made of,
    as ``CLAIM_SIZE`` gives it."""
    fits = [pattern[GROUP_RULES.index(rule)] for rule in rules]
    return Fit.SOMETIMES not in fits and CLAIM_SIZE[fits.count(Fit.ALWAYS)] == size


def _group_figure(name: FigureName, pattern: tuple[Fit, ...] | None, taken: set[Figure]) -> Figure:
    """Return a random figure called ``name``, fitting ``GROUP_RULES`` as ``pattern`` says
    unless ``None``, not one of ``taken``, and add it there."""
    pool = [
        each
        for each in figures_named(name)
        if each not in taken and (pattern is None or _pattern(each) == pattern)
    ]
    figure = random.choice(pool)
    taken.add(figure)
    return figure


# --- drawing


def draw_question() -> DrawQuestionData:
    """Return a drawing question, the answer key's example a kite with unequal sides."""
    return DrawQuestionData(DRAW_GRID, DRAW_EXAMPLE, random.randrange(WORDINGS))


def drawn_choice_question(settings: _Settings) -> DrawnChoiceQuestionData:
    """Return a drawing question as multiple choice: four quadrilaterals, one none of the five
    names fits, the others a trapezoid, the figure most often missed, and two of the five."""
    taken: set[Figure] = set()
    odd = _shown(_quadrilateral(FigureName.QUADRILATERAL, taken), settings)
    others = [each for each in FIVE_NAMES if each is not FigureName.TRAPEZOID]
    names = [FigureName.TRAPEZOID, *random.sample(others, DRAWN_CHOICES - 2)]
    named = [_shown(_quadrilateral(each, taken), settings) for each in names]
    figures, (answer,) = _placed([odd], named)
    return DrawnChoiceQuestionData(
        random.choice(NAMES), figures, answer, random.randrange(WORDINGS)
    )


# --- clues


def clue_question(
    form: ClueForm, settings: _Settings, used: Counter[object]
) -> RiddleQuestionData | WhyQuestionData | StatementsQuestionData:
    """Return a clues question in ``form``, its riddle's clue about sides or the shape a reason
    is about the one used least so far."""
    match form:
        case ClueForm.RIDDLE:
            return riddle_question(_least_used((None, True, False), used, (form, "congruent")))
        case ClueForm.WHY:
            name = _least_used(FIVE_NAMES, used, form)
            reason = random.choice((Reason.FOUR_SIDES, Reason.FOUR_SIDED_POLYGON))
            return WhyQuestionData(name, reason, random.randrange(WORDINGS))
        case ClueForm.STATEMENTS:
            return statements_question(settings.choices)


def riddle_question(congruent: bool | None) -> RiddleQuestionData:
    """
    Return a riddle about a shape with 4 sides, its sides all congruent, not all, or not told by
    ``congruent``, with four names to choose from, only one of which fits: shapes without 4
    sides, and for sides not all congruent, a square and a rhombus.
    """
    if congruent is None:
        right, wrong = random.choice(BEST_NAMES), random.sample(NOT_QUADRILATERALS, 3)
    elif congruent:
        right, wrong = random.choice(EQUAL_NAMES), random.sample(NOT_QUADRILATERALS, 3)
    else:
        right = random.choice(UNEQUAL_NAMES)
        wrong = [*EQUAL_NAMES, random.choice(NOT_QUADRILATERALS)]
    names = tuple(random.sample([right, *wrong], len(wrong) + 1))
    count = random.choice(tuple(CountClue))
    return RiddleQuestionData(count, congruent, names, right, random.randrange(WORDINGS))


def statements_question(choices: bool) -> StatementsQuestionData:
    """
    Return four statements about the five names, each of a different kind among the true ones
    and among the false ones: as multiple choice, one true; written, one to three, two as often
    as one or three.
    """
    true_count = 1 if choices else random.choice(TRUE_COUNTS)
    every = [Statement(kind, name) for kind in StatementKind for name in FIVE_NAMES]
    statements = []
    for truth, count in ((True, true_count), (False, STATEMENTS - true_count)):
        pool = [each for each in every if each.true is truth]
        kinds = random.sample(sorted({each.kind for each in pool}), count)
        statements += [
            random.choice([each for each in pool if each.kind is kind]) for kind in kinds
        ]
    random.shuffle(statements)
    answer = tuple(index for index, each in enumerate(statements) if each.true)
    return StatementsQuestionData(tuple(statements), answer, random.randrange(WORDINGS))


# --- choices


def _response(data: QuadrilateralsQuestionData) -> MultipleChoice[Option]:
    """Return lettered choices for ``data``: the figures or sets themselves, counts, names or
    lists of figures, the wrong ones the usual mistakes."""
    match data:
        case FindQuestionData() if data.form is FindForm.TWO:
            return MultipleChoice(tuple(range(len(data.figures))), frozenset(data.answer))
        case FindQuestionData() if data.form is FindForm.EVERY:
            missed = [each for each in data.answer if len(data.answer) > 1]
            added = [
                index
                for index in range(len(data.figures))
                if index not in data.answer and len(data.answer) < len(data.figures) - 1
            ]
            return _paired_lists(data.answer, len(data.figures), missed, added)
        case FindQuestionData():
            return multiple_choice((len(data.answer),), _wrong_counts(data))
        case BestNameQuestionData():
            others = [each for each in BEST_NAMES if each is not data.answer]
            return multiple_choice((data.answer,), tuple(random.sample(others, WRONG_OPTIONS)))
        case GroupNameQuestionData():
            return multiple_choice((data.answer,), _wrong_group_names(data))
        case NotNamedQuestionData():
            return _not_named_choices(data)
        case AllNamedQuestionData():
            return MultipleChoice(tuple(range(len(data.sets))), frozenset({data.answer}))
        case CutQuestionData() if data.form is CutForm.WHICH:
            return section_choices(data)
        case CutQuestionData() if data.form is CutForm.HOW_MANY:
            sections = len(cut_of(data).sections)
            return multiple_choice((len(data.answer),), _counts_beside(len(data.answer), sections))
        case CutQuestionData():
            return piece_name_choices(data)
        case GroupsQuestionData():
            return groups_choices(data, GROUP_NAMES)
        case DrawnChoiceQuestionData():
            return MultipleChoice(tuple(range(len(data.figures))), frozenset({data.answer}))
        case DrawQuestionData():
            raise ValueError("A drawing question has no choices: choosing a drawing is its own.")
        case RiddleQuestionData():
            return MultipleChoice(data.names, frozenset({data.names.index(data.answer)}))
        case WhyQuestionData():
            return multiple_choice((data.answer,), _wrong_reasons(data))
        case StatementsQuestionData():
            return MultipleChoice(data.statements, frozenset(data.answer))


def _paired_lists(
    answer: tuple[int, ...], figures: int, missed: Sequence[int], added: Sequence[int]
) -> MultipleChoice[Option]:
    """
    Return four lists of figures to choose from: ``answer``, a near miss, and the figures
    missing from each, so every figure is in two lists and how often a figure comes up says
    nothing. The near miss leaves out one of ``missed`` or adds one of ``added``, whichever has
    any, either with even chance when both do.
    """
    ways = [(index, False) for index in missed] + [(index, True) for index in added]
    index, adds = random.choice(ways)
    near = tuple(sorted({*answer, index} if adds else set(answer) - {index}))

    def rest(chosen: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(each for each in range(figures) if each not in chosen)

    return multiple_choice((answer,), (rest(answer), near, rest(near)))


def _wrong_counts(data: FindQuestionData) -> tuple[int, ...]:
    """Return three wrong counts for a how many question, as ``_counts_beside`` does."""
    return _counts_beside(len(data.answer), len(data.figures))


def _counts_beside(right: int, shown: int) -> tuple[int, ...]:
    """
    Return three wrong counts beside ``right``: with it, four counts in a row from 0 to
    ``shown``, any row that holds it as likely. With a right count as likely as the rows that
    hold it (``HOW_MANY_COUNTS``), each count in a row is as likely right, so neither its place
    nor an end of the row, 0 or ``shown``, says anything.
    """
    lowest = max(right - WRONG_OPTIONS, 0)
    lowest += random.randrange(min(right, shown - WRONG_OPTIONS) - lowest + 1)
    return tuple(count for count in range(lowest, lowest + WRONG_OPTIONS + 1) if count != right)


def _wrong_reasons(data: WhyQuestionData) -> tuple[Reason, ...]:
    """Return three wrong reasons a shape is a quadrilateral: one true but not why, its sides all
    congruent for a square or a rhombus, else its being a polygon; the right reason's twin, worded
    as it is with another count, so the right one isn't the longest; and one other."""
    true = Reason.CONGRUENT if data.name in EQUAL_NAMES else Reason.POLYGON
    twin = REASON_TWINS[data.answer]
    rest = [each for each in WRONG_REASONS if each not in (true, twin)]
    return (true, twin, random.choice(rest))


def _wrong_group_names(data: GroupNameQuestionData) -> tuple[FigureName, ...]:
    """Return three wrong names for a group: for a mixed group, the figures' own names first,
    each true of one of them, then other names at random."""
    own = [
        name
        for shown in data.figures
        if (name := _name(shown)) is not None and name is not data.answer
    ]
    others = [each for each in BEST_NAMES if each is not data.answer and each not in own]
    random.shuffle(own)
    random.shuffle(others)
    return tuple([*dict.fromkeys(own), *others][:WRONG_OPTIONS])


def _not_named_choices(data: NotNamedQuestionData) -> MultipleChoice[Option]:
    """Return lists of figures for a not named question: the near miss adds the trapezoid, the
    figure most often missed, or, with two or three to find, half the time leaves one out."""
    trapezoids = [
        index
        for index, shown in enumerate(data.figures)
        if index not in data.answer and _name(shown) is FigureName.TRAPEZOID
    ]
    missed = list(data.answer) if len(data.answer) > 1 and random.random() < 0.5 else []
    return _paired_lists(data.answer, len(data.figures), missed, [] if missed else trapezoids)


def _name(shown: ShownFigure) -> FigureName | None:
    """Return the name of the figure ``shown``, or ``None`` for a cut figure, which has none."""
    return None if isinstance(shown.figure, CutFigure) else figure_name(shown.figure)


# --- tiles


def _tiles_sheet(
    count: int, question_types: Sequence[Type], settings: _Settings
) -> list[QuadrilateralsQuestion]:
    """
    Make the questions of a self-check tiles sheet, as ``generate_quadrilaterals_questions``
    describes for ``distinct_answers``: the slots shared in turn among the ticked types that
    have one answer, each taking an answer not yet used, or the next type's when its own have
    run out.
    """
    types = [each for each in question_types if each in TILE_TYPES]
    if not types:
        raise ValueError("A self-check tiles sheet asks none of these types: none has one answer.")
    possible = count_possible_answers(types)
    if count > possible:
        raise ValueError(f"These types have {possible} different answers, not {count}.")
    names = list(BEST_NAMES)
    # a cut figure has 2 or 3 quadrilaterals, among the counts a find question can have
    counts = sorted(set(HOW_MANY_COUNTS) if Type.FIND in types else CUT_QUADRILATERALS)
    groups = list(GROUP_ANSWERS)
    random.shuffle(names)
    random.shuffle(counts)
    random.shuffle(groups)
    questions: list[QuadrilateralsQuestion] = []
    for slot in range(count):
        start = slot % len(types)
        for question_type in (*types[start:], *types[:start]):
            if question_type is Type.FIND and counts:
                data: QuadrilateralsQuestionData = find_question(
                    FindForm.HOW_MANY, settings, counts.pop()
                )
                break
            cut_counts = [each for each in counts if each in CUT_QUADRILATERALS]
            if question_type is Type.CUT and cut_counts:
                counts.remove(cut_counts[-1])
                data = cut_question(CutForm.HOW_MANY, settings.turned, counts=(cut_counts[-1],))
                break
            if question_type is Type.GROUPS and groups:
                data = groups_question(groups.pop(), random.random() < 0.5, settings)
                break
            if question_type in NAME_TYPES and names:
                build = (
                    best_name_question if question_type is Type.BEST_NAME else group_name_question
                )
                data = build(names.pop(), settings)
                break
        questions.append(Question(data, FreeResponse()))
    random.shuffle(questions)
    return questions
