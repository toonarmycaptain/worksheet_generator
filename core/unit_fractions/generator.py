"""
Random generation of unit fractions questions: what fraction one equal part is, whether a claim
about one shaded part is right, which statement about models or people's pieces is true, sums of
unit fractions, and equal shares of identical figures, written, as multiple choice, or with
distinct answers for a self-check tiles sheet.

Every question is built directly from the forms, pictures and denominators that fit the sheet's
settings, so a question is never drawn again for failing to fit.
"""

import random
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from core.drawn_objects import DrawnObject
from core.fraction_models.answers import answer_capacity, pick_answer, pick_distinct_answers
from core.names import NAMES, NameDealer
from core.unit_fractions.data import (
    ClaimKind,
    OnePartForm,
    Representation,
    SharesForm,
    StatementForm,
    SumForm,
    UnitFractionsQuestion,
)
from core.unit_fractions.data import QuestionType as Type
from core.unit_fractions.figures import MOST_PARTS, FigureKind, figure_kinds, ways
from core.unit_fractions.pictures import can_cut_unequally, can_pair, can_show
from core.unit_fractions.questions import (
    SHARED_LOOKS,
    cannot_question,
    claim_question,
    compare_question,
    divide_part_question,
    divide_question,
    fraction,
    fraction_sum_question,
    models_statement,
    one_part_question,
    pair_question,
    parts_question,
    people_cuts,
    people_statement,
    picture_sum_question,
    shares_statement_question,
    statement_ways,
    story_question,
    total_question,
)
from core.unit_fractions.stories import SUM_STORIES
from core.written_numbers import FractionStyle, UnreducedFraction

# The denominators a sheet starts with: fifths and sevenths among them, since a whole cut into any
# number of equal parts shows a unit fraction
DEFAULT_DENOMINATORS = "2-8"
# The kinds of question a self-check tiles sheet can ask: the rest have no single answer
TILE_TYPES = (Type.ONE_PART, Type.SUM, Type.EQUAL_SHARES)
# The representations that draw a picture: all but No picture
PICTURED = (
    Representation.STRIP,
    Representation.GRID,
    Representation.CIRCLE,
    Representation.OTHER_SHAPE,
    Representation.GROUP,
)
SUM_MOST_PARTS = 12  # a wrong sum adds one term for every part, written out
WHOLE_SHARE = 0.1  # of sums, those of a whole, such as 4/4, while there are others
SEAT_SHARE = 1 / 3  # of sums pictured with a group, those of seats with children in some
# The one part forms that ask about a picture's parts; divide, written only, has a figure drawn
PART_FORMS = (OnePartForm.SHADED, OnePartForm.EACH, OnePartForm.TOLD)
HALVED_PARTS = (2, 4, 8)  # the parts a circle to divide can have: halves, halved again

# The forms an equal shares question can take, written and as multiple choice; a tiles sheet
# asks only what fraction each part is
WRITTEN_SHARES = (
    SharesForm.DIVIDE,
    SharesForm.PARTS,
    SharesForm.STATEMENT,
    SharesForm.CANNOT,
    SharesForm.COMPARE,
)
CHOICE_SHARES = (
    SharesForm.PAIR,
    SharesForm.PARTS,
    SharesForm.STATEMENT,
    SharesForm.CANNOT,
    SharesForm.COMPARE,
)


@dataclass(frozen=True)
class _Settings:
    """A sheet's ticked representations and denominators, and how it's answered."""

    reps: tuple[Representation, ...]
    denominators: tuple[int, ...]
    choices: bool
    tiles: bool


def generate_unit_fractions_questions(
    count: int,
    question_types: Sequence[Type],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    *,
    styles: Sequence[FractionStyle] = (FractionStyle.STACKED,),
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[UnitFractionsQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled, each
    with fractions written in one of ``styles``.

    Each question takes one of the forms its type can take with these settings, each form with
    even chance, then a denominator from ``denominators`` that the form's picture, one of
    ``representations``, can show, the denominators least used by its type first. Written, each
    asks for its answer; with ``multiple_choice``, it has lettered choices whose wrong ones are
    the usual mistakes.

    With ``distinct_answers``, as the self-check tiles case needs, no two answers are the same
    fraction as written. One part, sums (with No picture ticked) and what fraction each part of
    two figures is are asked; the rest, having no single answer, are left out. A type that runs
    out of answers gives its place to the next.

    Raises ``ValueError`` if ``question_types``, ``representations``, ``denominators`` or
    ``styles`` is empty, if both ``multiple_choice`` and ``distinct_answers`` are given, if
    ``distinct_answers`` is given with none of the types a tiles sheet asks, if a type has no
    possible question (see ``unaskable_types``), or if ``distinct_answers`` asks for more than
    ``count_possible_answers``.
    """
    if not (question_types and representations and denominators and styles):
        raise ValueError("A question type, a representation, a denominator and a style are needed.")
    if multiple_choice and distinct_answers:
        raise ValueError("Multiple-choice questions have no answers to keep distinct.")
    if distinct_answers and not any(each in TILE_TYPES for each in question_types):
        raise ValueError("A self-check tiles sheet asks none of these types: none has one answer.")
    stuck = unaskable_types(
        question_types,
        representations,
        denominators,
        multiple_choice=multiple_choice,
        distinct_answers=distinct_answers,
    )
    if stuck:
        raise ValueError(f"No question of type {', '.join(stuck)} fits these settings.")
    settings = _Settings(
        tuple(representations), tuple(denominators), multiple_choice, distinct_answers
    )
    names = NameDealer(NAMES)
    if distinct_answers:
        possible = count_possible_answers(question_types, representations, denominators)
        if count > possible:
            raise ValueError(f"At most {possible} different answers, not {count}.")
        return _tiles_sheet(count, question_types, settings, styles, names)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    used: Counter[tuple[Type, int]] = Counter()
    return [_question(each, settings, random.choice(styles), names, used) for each in types]


def unaskable_types(
    question_types: Sequence[Type],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    *,
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[Type]:
    """
    Return the types among ``question_types`` that no question can be made of with these
    settings: those none of whose forms has a ticked representation that shows one of
    ``denominators``.

    With ``distinct_answers``, the types that aren't asked on a tiles sheet are left out, not
    unaskable; sums need No picture, and equal shares a figure that can be cut two ways.
    """
    settings = _Settings(
        tuple(representations), tuple(denominators), multiple_choice, distinct_answers
    )
    if distinct_answers:
        answers = _tile_answers(settings)
        return [each for each in question_types if each in TILE_TYPES and not answers[each]]
    return [each for each in question_types if not _forms(each, settings)]


def count_possible_answers(
    question_types: Sequence[Type],
    representations: Sequence[Representation],
    denominators: Sequence[int],
) -> int:
    """Return the most questions ``distinct_answers`` allows for ``question_types``: the
    different answers they can have, as written."""
    settings = _Settings(tuple(representations), tuple(denominators), False, True)
    answers = _tile_answers(settings)
    kinds = [each for each in question_types if each in TILE_TYPES and answers[each]]
    return answer_capacity(kinds, answers, set())


# --- what each type can show


def _pictured(settings: _Settings) -> list[Representation]:
    """Return the ticked representations that draw a picture."""
    return [rep for rep in settings.reps if rep in PICTURED]


def _sum_parts(settings: _Settings) -> list[int]:
    """Return the denominators a sum is written out with: up to ``SUM_MOST_PARTS``."""
    return [each for each in settings.denominators if each <= SUM_MOST_PARTS]


def _share_parts(settings: _Settings) -> list[int]:
    """Return the denominators a figure is cut into: up to ``MOST_PARTS``."""
    return [each for each in settings.denominators if each <= MOST_PARTS]


# A form a question can take, and its ways: what it's shown with, by the denominator it uses
type _Form = OnePartForm | ClaimKind | StatementForm | SumForm | SharesForm
type _Ways = dict[int, list[Representation | FigureKind]]


def _forms(question_type: Type, settings: _Settings) -> dict[_Form, _Ways]:
    """Return the forms a question of ``question_type`` can take with ``settings``, each with
    its ways by denominator; forms with none are left out."""
    found: dict[_Form, _Ways]
    match question_type:
        case Type.ONE_PART:
            found = {form: _one_part_ways(settings) for form in PART_FORMS}
            if not (settings.choices or settings.tiles):
                found[OnePartForm.DIVIDE] = _divide_ways(settings)
        case Type.CLAIM:
            found = {kind: _claim_ways(kind, settings) for kind in ClaimKind}
        case Type.STATEMENT:
            found = {
                StatementForm.MODELS: _models_ways(settings),
                StatementForm.PEOPLE: _people_ways(settings),
            }
        case Type.SUM:
            found = _sum_forms(settings)
        case _:
            found = _shares_forms(settings)
    return {form: each for form, each in found.items() if each}


def _one_part_ways(settings: _Settings) -> _Ways:
    """Return the representations that show a whole of each denominator's equal parts."""
    found: _Ways = {}
    for parts in settings.denominators:
        reps = [rep for rep in _pictured(settings) if can_show(rep, parts)]
        if reps:
            found[parts] = list(reps)
    return found


def _divide_ways(settings: _Settings) -> _Ways:
    """Return the kinds of figure a student can divide into each denominator's equal parts: those
    the ticked representations draw, which ``ways`` cuts so, and a circle only into
    ``HALVED_PARTS``."""
    kinds = figure_kinds(settings.reps)
    found: _Ways = {}
    for parts in _share_parts(settings):
        fitting = [
            kind
            for kind in kinds
            if ways(kind, parts) and (kind is not FigureKind.CIRCLE or parts in HALVED_PARTS)
        ]
        if fitting:
            found[parts] = list(fitting)
    return found


def _claim_ways(kind: ClaimKind, settings: _Settings) -> _Ways:
    """Return the representations a claim of ``kind`` can show for each denominator: equal parts
    in any picture, 3 or more for the unshaded parts to be miscounted, and unequal parts in an
    area model."""
    found: _Ways = {}
    for parts in settings.denominators:
        match kind:
            case ClaimKind.RIGHT:
                reps = [rep for rep in _pictured(settings) if can_show(rep, parts)]
            case ClaimKind.UNSHADED:
                reps = [rep for rep in _pictured(settings) if can_show(rep, parts) and parts >= 3]
            case _:
                reps = [rep for rep in settings.reps if can_cut_unequally(rep, parts)]
        if reps:
            found[parts] = list(reps)
    return found


def _models_ways(settings: _Settings) -> _Ways:
    """Return the representations that show two models of each denominator's parts, one cut
    equally and one not."""
    found: _Ways = {}
    for parts in settings.denominators:
        reps = [rep for rep in settings.reps if can_pair(rep, parts)]
        if reps:
            found[parts] = list(reps)
    return found


def _people_ways(settings: _Settings) -> _Ways:
    """Return the representations whose food can be cut for a people statement, under the
    denominator 0, since its two equal cuts are drawn from the sheet's."""
    reps = [
        rep
        for rep in settings.reps
        if rep in SHARED_LOOKS and all(people_cuts(rep, settings.denominators))
    ]
    return {0: list(reps)} if reps else {}


def _sum_forms(settings: _Settings) -> dict[_Form, _Ways]:
    """Return each sums form's ways: a picture in any representation that shows the denominator,
    and the rest with No picture ticked."""
    pictured: _Ways = {}
    for parts in _sum_parts(settings):
        reps = [rep for rep in _pictured(settings) if can_show(rep, parts)]
        if reps:
            pictured[parts] = list(reps)
    unpictured: _Ways = {}
    if Representation.NONE in settings.reps:
        unpictured = {parts: [Representation.NONE] for parts in _sum_parts(settings)}
    return {
        SumForm.PICTURE: pictured,
        SumForm.FRACTION: unpictured,
        SumForm.TOTAL: unpictured,
        SumForm.STORY: unpictured,
    }


def _shares_forms(settings: _Settings) -> dict[_Form, _Ways]:
    """Return each equal shares form's ways: the kinds of figure that can take it, by the
    number of parts; a tiles sheet asks only what fraction each part is."""
    kinds = figure_kinds(settings.reps)
    if settings.tiles:
        forms: Sequence[SharesForm] = (SharesForm.PARTS,)
    elif settings.choices:
        forms = CHOICE_SHARES
    else:
        forms = WRITTEN_SHARES
    found: dict[_Form, _Ways] = {}
    for form in forms:
        by_parts: _Ways = {}
        for parts in _share_parts(settings):
            fitting = [kind for kind in kinds if _shares_fit(form, kind, parts)]
            if fitting:
                by_parts[parts] = list(fitting)
        found[form] = by_parts
    return found


def _shares_fit(form: SharesForm, kind: FigureKind, parts: int) -> bool:
    """Return whether a figure of ``kind`` cut into ``parts`` can show ``form``: cut two ways
    for most, in parts of two named shapes for a statement, three ways for cannot, and any way
    for compare."""
    count = len(ways(kind, parts))
    match form:
        case SharesForm.STATEMENT:
            return bool(statement_ways(kind, parts))
        case SharesForm.CANNOT:
            return count >= 3
        case SharesForm.COMPARE:
            return count >= 1
        case _:
            return count >= 2


def _pick_parts(question_type: Type, by_parts: _Ways, used: Counter[tuple[Type, int]]) -> int:
    """Return a denominator from ``by_parts``, chosen at random among those ``question_type``
    has used least on the sheet, and count it."""
    fewest = min(used[question_type, parts] for parts in by_parts)
    parts = random.choice([each for each in by_parts if used[question_type, each] == fewest])
    used[question_type, parts] += 1
    return parts


# --- making the questions


def _question(
    question_type: Type,
    settings: _Settings,
    style: FractionStyle,
    names: NameDealer,
    used: Counter[tuple[Type, int]],
) -> UnitFractionsQuestion:
    """Make a question of ``question_type``, its fractions written in ``style``: a form with
    even chance among those it can take, then a denominator and a picture for it."""
    forms = _forms(question_type, settings)
    form = random.choice(list(forms))
    by_parts = forms[form]
    choices = settings.choices
    match question_type:
        case Type.ONE_PART:
            assert isinstance(form, OnePartForm)
            parts = _pick_parts(question_type, by_parts, used)
            shown = random.choice(by_parts[parts])
            if isinstance(shown, FigureKind):
                return divide_part_question(shown, parts, style)
            return one_part_question(shown, parts, form, style, choices)
        case Type.CLAIM:
            assert isinstance(form, ClaimKind)
            parts = _pick_parts(question_type, by_parts, used)
            rep = random.choice(by_parts[parts])
            assert isinstance(rep, Representation)
            return claim_question(rep, parts, form, names.take(1)[0], style, choices)
        case Type.STATEMENT if form is StatementForm.PEOPLE:
            rep = random.choice(by_parts[0])
            assert isinstance(rep, Representation)
            return people_statement(rep, settings.denominators, names.take(3), style, choices)
        case Type.STATEMENT:
            parts = _pick_parts(question_type, by_parts, used)
            rep = random.choice(by_parts[parts])
            assert isinstance(rep, Representation)
            return models_statement(rep, parts, style, choices)
        case Type.SUM:
            assert isinstance(form, SumForm)
            return _sum_question(form, by_parts, style, names, choices)
        case _:
            assert isinstance(form, SharesForm)
            parts = _pick_parts(question_type, by_parts, used)
            kind = random.choice(by_parts[parts])
            assert isinstance(kind, FigureKind)
            return _shares_question(form, kind, parts, settings, style, names)


def _sum_question(
    form: SumForm,
    by_parts: _Ways,
    style: FractionStyle,
    names: NameDealer,
    choices: bool,
) -> UnitFractionsQuestion:
    """Make a sums question in ``form``: a fraction of 2 or more unit fractions drawn as
    ``pick_answer`` draws them, a whole ``WHOLE_SHARE`` of the time; a group of seats
    ``SEAT_SHARE`` of the time a group is drawn."""
    possible = [
        fraction(count, parts, style) for parts in by_parts for count in range(2, parts + 1)
    ]
    chosen = pick_answer(possible, WHOLE_SHARE)
    match form:
        case SumForm.PICTURE:
            rep = random.choice(by_parts[chosen.denominator])
            assert isinstance(rep, Representation)
            seats = rep is Representation.GROUP and random.random() < SEAT_SHARE
            kind = DrawnObject.SEAT if seats else None
            return picture_sum_question(rep, chosen, choices, kind)
        case SumForm.FRACTION:
            return fraction_sum_question(chosen, choices)
        case SumForm.TOTAL:
            return total_question(chosen, choices)
        case _:
            story = random.randrange(len(SUM_STORIES))
            return story_question(chosen, story, names.take(1)[0], choices)


def _shares_question(
    form: SharesForm,
    kind: FigureKind,
    parts: int,
    settings: _Settings,
    style: FractionStyle,
    names: NameDealer,
) -> UnitFractionsQuestion:
    """Make an equal shares question in ``form`` about a figure of ``kind`` cut into ``parts``
    equal parts."""
    name = names.take(1)[0]
    choices = settings.choices
    others = [each for each in _share_parts(settings) if each != parts and ways(kind, each)]
    match form:
        case SharesForm.PAIR:
            kinds = figure_kinds(settings.reps)
            right_kinds = [each for each in kinds if _shares_fit(form, each, parts)]
            return pair_question(right_kinds, kinds, parts, name, style)
        case SharesForm.DIVIDE:
            return divide_question(kind, parts, name, style)
        case SharesForm.PARTS:
            return parts_question(kind, parts, name, style, choices)
        case SharesForm.STATEMENT:
            return shares_statement_question(kind, parts, name, style, choices)
        case SharesForm.CANNOT:
            return cannot_question(kind, parts, others, name, style, choices)
        case _:
            return compare_question(kind, parts, others, name, style, choices)


# --- a self-check tiles sheet


def _tile_answers(settings: _Settings) -> dict[Type, set[UnreducedFraction]]:
    """Return the answers each tiles type can have: a unit fraction for one part and for each
    part of two figures, and a fraction of 2 or more unit fractions for a sum written alone or
    in a story."""
    one_parts = {UnreducedFraction(1, parts) for parts in _one_part_ways(settings)}
    sums: set[UnreducedFraction] = set()
    if Representation.NONE in settings.reps:
        sums = {
            UnreducedFraction(count, parts)
            for parts in _sum_parts(settings)
            for count in range(2, parts + 1)
        }
    tiles = _Settings(settings.reps, settings.denominators, False, True)
    shares = _shares_forms(tiles).get(SharesForm.PARTS, {})
    return {
        Type.ONE_PART: one_parts,
        Type.SUM: sums,
        Type.EQUAL_SHARES: {UnreducedFraction(1, parts) for parts in shares},
    }


def _tiles_sheet(
    count: int,
    question_types: Sequence[Type],
    settings: _Settings,
    styles: Sequence[FractionStyle],
    names: NameDealer,
) -> list[UnitFractionsQuestion]:
    """
    Make a tiles sheet: distinct answers, each type's share of the questions, a type that runs
    out giving its place to the next, then shuffled. Sums' answers come in groups sharing a
    denominator (see ``_grouped_sums``); one part and equal shares share the unit fractions. A
    sum is written alone or told as a story, at even chance.
    """
    answers = _tile_answers(settings)
    kinds = [each for each in question_types if each in TILE_TYPES and answers[each]]
    unit_kinds = [each for each in kinds if each is not Type.SUM]
    slots = [kinds[index % len(kinds)] for index in range(count)]
    unit_room = answer_capacity(unit_kinds, answers, set()) if unit_kinds else 0
    sums = max(slots.count(Type.SUM), count - unit_room)  # units that run out make room
    sums = min(sums, len(answers[Type.SUM]))  # and sums that run out give theirs to units
    unit_slots = [each for each in slots if each is not Type.SUM][: count - sums]
    while len(unit_slots) < count - sums:
        unit_slots.append(unit_kinds[len(unit_slots) % len(unit_kinds)])
    random.shuffle(unit_slots)
    picked = [(Type.SUM, each) for each in _grouped_sums(sums, answers[Type.SUM])]
    picked += pick_distinct_answers(unit_slots, unit_kinds, answers, set(), WHOLE_SHARE)
    random.shuffle(picked)
    one_parts = _one_part_ways(settings)
    shares = _shares_forms(settings).get(SharesForm.PARTS, {})
    questions: list[UnitFractionsQuestion] = []
    for kind, answer in picked:
        style = random.choice(styles)
        parts = answer.denominator
        match kind:
            case Type.ONE_PART:
                rep = random.choice(one_parts[parts])
                assert isinstance(rep, Representation)
                form = random.choice(PART_FORMS)
                questions.append(one_part_question(rep, parts, form, style, False))
            case Type.SUM:
                written = fraction(answer.numerator, parts, style)
                if random.random() < 0.5:
                    questions.append(total_question(written, False))
                else:
                    story = random.randrange(len(SUM_STORIES))
                    name = names.take(1)[0]
                    questions.append(story_question(written, story, name, False, tiles=True))
            case _:
                figure = random.choice(shares[parts])
                assert isinstance(figure, FigureKind)
                name = names.take(1)[0]
                questions.append(parts_question(figure, parts, name, style, False))
    return questions


def _grouped_sums(count: int, possible: set[UnreducedFraction]) -> list[UnreducedFraction]:
    """
    Return ``count`` different fractions from ``possible``, in groups of two, or of three for an
    odd count, that share a denominator, so that no sum's answer is the only fraction in the
    bank over its denominator with a top number above 1, which could be found from the unit
    fraction without counting the terms. Each group's denominator is drawn with even chance
    among those with room for it, those not yet used first, and a whole, such as 4/4, only
    ``WHOLE_SHARE`` of the time while the denominator has others. Once no denominator has room,
    the rest are drawn as ``pick_answer`` draws them.
    """
    left: dict[int, list[UnreducedFraction]] = defaultdict(list)
    for each in sorted(possible, key=lambda each: (each.denominator, each.numerator)):
        left[each.denominator].append(each)
    sizes = [2] * (count // 2)
    if count % 2:
        sizes = [*sizes[:-1], 3] if sizes else [1]
    chosen: list[UnreducedFraction] = []
    used: set[int] = set()
    for size in sizes:
        roomy = [parts for parts in sorted(left) if len(left[parts]) >= size]
        if not roomy:
            break
        parts = random.choice([each for each in roomy if each not in used] or roomy)
        used.add(parts)
        for _ in range(size):
            proper = [each for each in left[parts] if each.numerator != each.denominator]
            wholes = [each for each in left[parts] if each.numerator == each.denominator]
            whole = bool(wholes) and (not proper or random.random() < WHOLE_SHARE)
            drawn = random.choice(wholes if whole else proper)
            left[parts].remove(drawn)
            chosen.append(drawn)
    rest = [each for parts in sorted(left) for each in left[parts]]
    while len(chosen) < count:
        drawn = pick_answer(rest, WHOLE_SHARE)
        rest.remove(drawn)
        chosen.append(drawn)
    return chosen
