"""
Random generation of equivalent fractions questions: showing a fraction equivalent to one given,
finding the two equivalent models of four, finding an equivalent fraction, the two fractions one
picture shows, and explaining whether two fractions are equivalent, written, as multiple
choice, or with distinct answers for a self-check tiles sheet.

Every question's fractions are chosen directly from the pairs that fit the sheet's settings, so
a question is never drawn again for failing to fit.
"""

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from core.equivalent_fractions.data import (
    Claim,
    EquivalentFractionsQuestion,
    ExplainQuestion,
    FindQuestion,
)
from core.equivalent_fractions.data import QuestionType as Type
from core.equivalent_fractions.pairs import (
    WHOLE_SHARE,
    Pair,
    Pool,
    equivalents,
    is_whole,
    make_pool,
    pick_pair,
    styled,
)
from core.equivalent_fractions.pictures import AREA_REPRESENTATIONS, PICTURED, can_draw
from core.equivalent_fractions.questions import (
    EVERY_CHOSEN,
    POINT_LETTERS,
    claims_for,
    every_question,
    every_tile,
    explain_pair_question,
    find_question,
    list_question,
    models_question,
    not_equivalent,
    point_question,
    same_size_question,
    show_question,
    show_tile,
    story_question,
    story_ways,
    two_parts,
    two_question,
    two_tile,
)
from core.fraction_models.answers import answer_capacity, pick_distinct_answers
from core.fraction_models.area_models import BANK_PICTURE_PARTS
from core.fraction_models.pictures import Representation, can_show
from core.names import NAMES, NameDealer
from core.written_numbers import FractionStyle, UnreducedFraction

# The kinds of question a self-check tiles sheet can ask: the rest have no single answer
TILE_TYPES = (Type.SHOW, Type.FIND, Type.TWO)
BANK_LINE_PARTS = 8  # the most parts of a number line small enough for a tiles answer bank
EVERY_SHARE = 0.1  # of find questions with no picture, and multiple-choice two fractions ones
LIST_SHARE = 0.2  # of multiple-choice find questions, those choosing a list, when one can be made
# Of tiles sheets with Find or Two fractions ticked, those with a pair of "Which of these are
# equivalent" questions, one answered "all of them" and one "none of them"
EVERY_PAIR_SHARE = 0.5
SAME_SIZE_SHARE = 0.2  # of explain questions, those about wholes drawn to scale
STORY_SHARE = 1 / 3  # of explain questions, stories, half of them with a person's claim
CLAIM_SHARE = 0.5  # of stories, those with a claim
POINT_SHARE = 1 / 3  # of explain questions showing pictures, those of one point, when they can
NOT_EQUIVALENT_SHARE = 0.5  # of explain questions of two pictures or a story, those not equal
# The representations each type can show its fractions with
TYPE_REPRESENTATIONS = {
    Type.SHOW: PICTURED,
    Type.MODELS: (*AREA_REPRESENTATIONS, Representation.LINE, Representation.NONE),
    Type.FIND: (
        *AREA_REPRESENTATIONS,
        Representation.LINE,
        Representation.WALL,
        Representation.NONE,
    ),
    Type.TWO: PICTURED,
    Type.EXPLAIN: (*AREA_REPRESENTATIONS, Representation.LINE),
}
# Wholes drawn to scale are rectangles of squares, or a hexagon and a piece of one
SIZE_REPRESENTATIONS = (Representation.STRIP, Representation.GRID, Representation.OTHER_SHAPE)


@dataclass(frozen=True)
class _Settings:
    """A sheet's ticked representations and denominators, and the pairs drawn from them."""

    reps: tuple[Representation, ...]
    denominators: tuple[int, ...]
    pool: Pool


def generate_equivalent_fractions_questions(
    count: int,
    question_types: Sequence[Type],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    *,
    styles: Sequence[FractionStyle] = (FractionStyle.STACKED,),
    multiple_choice: bool = False,
    distinct_answers: bool = False,
) -> list[EquivalentFractionsQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled, each
    with fractions written in one of ``styles``.

    Each question's fractions are a pair of equivalent fractions over ``denominators``, their
    value drawn first, each with even chance, a pair of wholes such as 4/4 and 8/8 one time in
    10, or a pair made from one by a usual mistake when a question needs two that aren't
    equivalent. Each is shown in one of ``representations`` that can show it, as its type allows.
    Written, each asks for its answer; with ``multiple_choice``, it has lettered choices whose
    wrong ones are the usual mistakes. A pair isn't repeated on the sheet while there are others.

    With ``distinct_answers``, as the self-check tiles case needs, no two answers are the same
    fraction as written, and no picture's value is another answer's. Show, find and two
    fractions are asked; the rest, having no single answer, are left out. A type that runs out
    of answers gives its place to the next. With Find or Two fractions and No picture ticked, a
    pair of "Which of these are equivalent" questions, answered "all of them" and "none of
    them", comes on half the sheets, and on any that needs it to fill.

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
    settings = _Settings(tuple(representations), tuple(denominators), make_pool(denominators))
    names = NameDealer(NAMES)
    if distinct_answers:
        possible = count_possible_answers(question_types, representations, denominators)
        if count > possible:
            raise ValueError(f"At most {possible} different answers, not {count}.")
        return _tiles_sheet(count, question_types, settings, styles)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    used: set[frozenset[UnreducedFraction]] = set()
    return [
        _question(each, settings, random.choice(styles), names, used, multiple_choice)
        for each in types
    ]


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
    settings: every type, when no two denominators make a pair short of a whole; else a type
    none of whose representations is ticked and shows a pair.

    With ``distinct_answers``, the types that aren't asked on a tiles sheet are left out, not
    unaskable; show needs a picture small enough for the answer bank.
    """
    pool = make_pool(denominators, sample=False)
    settings = _Settings(tuple(representations), tuple(denominators), pool)
    if not pool.proper:
        return list(question_types)
    if distinct_answers:
        answers = _tile_answers(settings)
        return [each for each in question_types if each in TILE_TYPES and not answers[each]]
    return [each for each in question_types if not _askable(each, settings)]


def count_possible_answers(
    question_types: Sequence[Type],
    representations: Sequence[Representation],
    denominators: Sequence[int],
) -> int:
    """
    Return the most questions ``distinct_answers`` allows for ``question_types``: the different
    answers they can have, as written, where a show question's picture counts once for each
    value, in place of the written answers with that value, and two for the "all of them" and
    "none of them" pair when it can be asked.
    """
    kinds = [each for each in question_types if each in TILE_TYPES]
    settings = _Settings(
        tuple(representations), tuple(denominators), make_pool(denominators, sample=False)
    )
    answers = _tile_answers(settings)
    fitting = [each for each in kinds if answers[each]]
    capacity = answer_capacity(fitting, answers, {Type.SHOW})
    return capacity + (2 if _every_pair_possible(kinds, settings) else 0)


# --- which pairs each type can show


def _rep_pairs(question_type: Type, rep: Representation, settings: _Settings) -> list[Pair]:
    """Return the pairs a question of ``question_type`` can show in ``rep``, in at least one
    order."""
    return [pair for pair in settings.pool.pairs if _orders(question_type, rep, pair)]


def _orders(question_type: Type, rep: Representation, pair: Pair) -> list[Pair]:
    """Return the orders a question of ``question_type`` can show ``pair`` in ``rep``: the given
    fraction then the answer, or the fraction a picture's parts show then the other."""
    first, second = pair
    parts = [first.denominator, second.denominator]
    both = [pair, (second, first)]
    match question_type:
        case Type.SHOW | Type.EXPLAIN:
            return both if can_draw(rep, parts) else []
        case Type.MODELS:
            return both if rep is Representation.NONE or can_draw(rep, parts) else []
        case Type.FIND:
            if rep is Representation.NONE or (rep is Representation.WALL and can_show(rep, parts)):
                return both
            return both if can_draw(rep, parts) else []
        case _:
            return [order for order in both if two_parts(rep, order[0], order[1])]


@lru_cache(maxsize=64)
def _rep_table(
    question_type: Type, reps: tuple[Representation, ...], pool: Pool
) -> tuple[tuple[Representation, tuple[Pair, ...]], ...]:
    """Each ticked representation ``question_type`` allows, with the pairs it shows, worked out
    once for each sheet's settings; those that show none are left out."""
    settings = _Settings(reps, (), pool)
    found = []
    for rep in reps:
        if rep in TYPE_REPRESENTATIONS[question_type]:
            pairs = tuple(_rep_pairs(question_type, rep, settings))
            if pairs:
                found.append((rep, pairs))
    return tuple(found)


def _askable(question_type: Type, settings: _Settings) -> bool:
    """Return whether a question of ``question_type`` can be made with ``settings``."""
    return bool(_rep_table(question_type, settings.reps, settings.pool))


def _choose(
    question_type: Type,
    settings: _Settings,
    style: FractionStyle,
    used: set[frozenset[UnreducedFraction]],
) -> tuple[Representation, Pair]:
    """Return a representation, with even chance among those that show a pair, and a pair it
    shows, in an order it allows, chosen at random."""
    table = _rep_table(question_type, settings.reps, settings.pool)
    rep, pairs = random.choice(table)
    pair = pick_pair(pairs, style, used)
    return rep, random.choice(_orders(question_type, rep, pair))


# --- making the questions


def _question(
    question_type: Type,
    settings: _Settings,
    style: FractionStyle,
    names: NameDealer,
    used: set[frozenset[UnreducedFraction]],
    choices: bool,
) -> EquivalentFractionsQuestion:
    """Make a question of ``question_type``, its fractions written in ``style``."""
    denominators = settings.denominators
    match question_type:
        case Type.SHOW:
            rep, pair = _choose(question_type, settings, style, used)
            return show_question(pair, rep, denominators, choices)
        case Type.MODELS:
            rep, pair = _choose(question_type, settings, style, used)
            return models_question(pair, rep, denominators, choices)
        case Type.FIND:
            if choices and random.random() < LIST_SHARE:
                listed = _list_question(settings, style, used)
                if listed is not None:
                    return listed
            rep, pair = _choose(question_type, settings, style, used)
            if Representation.NONE in settings.reps and random.random() < EVERY_SHARE:
                return every_question(pair[0], denominators, choices)
            return find_question(pair, rep, denominators, choices)
        case Type.TWO:
            rep, (shown, other) = _choose(question_type, settings, style, used)
            every = choices and random.random() < EVERY_SHARE
            return two_question(shown, other, rep, denominators, choices, every)
        case _:
            return _explain(settings, style, names, used, choices)


def _list_question(
    settings: _Settings, style: FractionStyle, used: set[frozenset[UnreducedFraction]]
) -> FindQuestion | None:
    """Make a question choosing the list of fractions equivalent to one with two or more
    equivalents over the sheet's denominators, shown with a wall or no picture, whichever is
    ticked, evenly; or ``None`` if neither is, or no fraction has two."""
    reps = [rep for rep in (Representation.WALL, Representation.NONE) if rep in settings.reps]
    pairs = [
        pair
        for pair in settings.pool.pairs
        if len(equivalents(pair[0], settings.denominators)) >= 2
    ]
    if not reps or not pairs:
        return None
    given = random.choice(pick_pair(pairs, style, used))
    return list_question(given, random.choice(reps), settings.denominators)


def _explain(
    settings: _Settings,
    style: FractionStyle,
    names: NameDealer,
    used: set[frozenset[UnreducedFraction]],
    choices: bool,
) -> ExplainQuestion:
    """
    Make an explain question: wholes drawn to scale ``SAME_SIZE_SHARE`` of the time when strips
    or grids are ticked, a story ``STORY_SHARE`` of the time when one can be told, else two
    pictures, or ``POINT_SHARE`` of the time one point; the fractions of two pictures or a story
    not equivalent ``NOT_EQUIVALENT_SHARE`` of the time.
    """
    reps = settings.reps
    drawn = random.random()
    if drawn < SAME_SIZE_SHARE and any(rep in reps for rep in SIZE_REPRESENTATIONS):
        return same_size_question(
            random.random() < 0.5, reps, settings.denominators, style, choices
        )
    table = _rep_table(Type.EXPLAIN, reps, settings.pool)
    equivalent = random.random() >= NOT_EQUIVALENT_SHARE
    if drawn < SAME_SIZE_SHARE + STORY_SHARE:
        story = _story(settings, style, names, used, equivalent, choices)
        if story is not None:
            return story
    lines = [pairs for rep, pairs in table if rep is Representation.LINE]
    if lines and random.random() < POINT_SHARE:
        pair = pick_pair(lines[0], style, used)
        letter = random.choice(POINT_LETTERS)
        return point_question(
            random.choice([pair, pair[::-1]]), letter, settings.denominators, choices
        )
    rep, pairs = random.choice(table)
    pair = pick_pair(pairs, style, used)
    if not equivalent:
        return explain_pair_question(not_equivalent(pair), False, rep, choices)
    return explain_pair_question(random.choice([pair, pair[::-1]]), True, rep, choices)


def _story(
    settings: _Settings,
    style: FractionStyle,
    names: NameDealer,
    used: set[frozenset[UnreducedFraction]],
    equivalent: bool,
    choices: bool,
) -> ExplainQuestion | None:
    """Make a story question, with a claim ``CLAIM_SHARE`` of the time, of a pair some story
    can tell, wholes or distances with even chance when both can; or ``None`` if none can."""
    pairs = [pair for pair in settings.pool.pairs if story_ways(settings.reps, pair)]
    if not pairs:
        return None
    pair = pick_pair(pairs, style, used)
    ways = story_ways(settings.reps, pair)
    kinds = sorted({distance for _, _, distance in ways})
    distance = random.choice(kinds)
    way = random.choice([each for each in ways if each[2] is distance])
    claim: Claim | None = None
    if random.random() < CLAIM_SHARE:
        claim = random.choice(claims_for(equivalent))
    if equivalent:
        fractions = random.choice([pair, pair[::-1]])
    else:
        fractions = not_equivalent(pair, same_top_only=claim is Claim.SAME_TOP)
    if claim is Claim.MORE_TOP and fractions[0].numerator > fractions[1].numerator:
        fractions = (fractions[1], fractions[0])
    first, second = names.take(2)
    return story_question(fractions, equivalent, way, (first, second), claim, choices)


# --- a self-check tiles sheet


@dataclass(frozen=True)
class _TileWay:
    """A way to ask a tiles question: ``rep`` and its pair, in order."""

    rep: Representation
    pair: Pair


def _tile_ways(settings: _Settings) -> dict[Type, list[_TileWay]]:
    """Return every way each tiles type can be asked: show with its answer's picture small
    enough for the bank, find written in a box, and two fractions."""
    found: dict[Type, list[_TileWay]] = {each: [] for each in TILE_TYPES}
    for question_type in TILE_TYPES:
        for rep, pairs in _rep_table(question_type, settings.reps, settings.pool):
            for pair in pairs:
                for order in _orders(question_type, rep, pair):
                    if question_type is Type.SHOW and not _bank_fits(rep, order[1]):
                        continue
                    found[question_type].append(_TileWay(rep, order))
    return found


def _bank_fits(rep: Representation, answer: UnreducedFraction) -> bool:
    """Return whether a picture of ``answer`` in ``rep`` is small enough for the answer bank."""
    if rep is Representation.LINE:
        return answer.denominator <= BANK_LINE_PARTS
    return answer.denominator <= BANK_PICTURE_PARTS


def _tile_answers(settings: _Settings) -> dict[Type, set[UnreducedFraction]]:
    """Return the answers each tiles type can have: the fraction found, the second of two, and
    the fraction a show question's picture shows."""
    return {kind: {way.pair[1] for way in ways} for kind, ways in _tile_ways(settings).items()}


def _every_pair_possible(kinds: Sequence[Type], settings: _Settings) -> bool:
    """Return whether a tiles sheet of ``kinds`` can ask the "all of them" and "none of them"
    pair: with Find or Two fractions ticked, and No picture, since it shows none, a fraction
    with three equivalents."""
    if not any(each in kinds for each in (Type.FIND, Type.TWO)):
        return False
    if Representation.NONE not in settings.reps:
        return False
    return bool(_every_targets(settings))


def _every_targets(settings: _Settings) -> list[UnreducedFraction]:
    """Return the fractions with ``EVERY_CHOSEN`` equivalents over the sheet's denominators."""
    fractions = {fraction for pair in settings.pool.pairs for fraction in pair}
    return sorted(
        (
            each
            for each in fractions
            if len(equivalents(each, settings.denominators)) >= EVERY_CHOSEN
        ),
        key=lambda each: (each.denominator, each.numerator),
    )


def _number_shown(bottoms: int, tops: int) -> bool | None:
    """
    Return which of a written tile answer's numbers its question shows, so that more than one
    tile has it: its numerator (2/□) when only it is shared, its denominator (□/8) when only that
    is, or ``None`` to choose as usual. With only one eighths tile, "2/4 = □/8" would be
    answered by the denominator alone. ``bottoms`` and ``tops`` count the bank's written answers
    with its denominator and with its numerator, itself included.
    """
    if bottoms > 1 and tops > 1:
        return None
    if tops > 1:
        return True
    if bottoms > 1:
        return False
    return None


def _tiles_sheet(
    count: int,
    question_types: Sequence[Type],
    settings: _Settings,
    styles: Sequence[FractionStyle],
) -> list[EquivalentFractionsQuestion]:
    """Make a tiles sheet: distinct answers, each type's share of the questions, a type that runs
    out giving its place to the next, and the "all" and "none" pair when it comes."""
    ways = _tile_ways(settings)
    answers = {kind: {way.pair[1] for way in each} for kind, each in ways.items()}
    kinds = [each for each in question_types if each in TILE_TYPES and answers[each]]
    capacity = answer_capacity(kinds, answers, {Type.SHOW})
    pair_possible = _every_pair_possible(kinds, settings)
    with_pair = (
        pair_possible and count >= 2 and (count > capacity or random.random() < EVERY_PAIR_SHARE)
    )
    slots_count = count - 2 if with_pair else count
    slots = [kinds[index % len(kinds)] for index in range(slots_count)]
    random.shuffle(slots)
    picked = pick_distinct_answers(slots, kinds, answers, {Type.SHOW}, WHOLE_SHARE)
    written = [answer for kind, answer in picked if kind is not Type.SHOW]
    bottoms = Counter(each.denominator for each in written)
    tops = Counter(each.numerator for each in written)
    questions: list[EquivalentFractionsQuestion] = []
    for kind, answer in picked:
        style = random.choice(styles)
        way = random.choice([each for each in ways[kind] if each.pair[1] == answer])
        given, wanted = (styled(each, style) for each in way.pair)
        numerator_shown = _number_shown(bottoms[answer.denominator], tops[answer.numerator])
        match kind:
            case Type.SHOW:
                questions.append(show_tile(given, wanted, way.rep))
            case Type.FIND:
                missing_top = None if numerator_shown is None else not numerator_shown
                questions.append(
                    find_question(
                        (given, wanted), way.rep, settings.denominators, False, missing_top
                    )
                )
            case _:
                questions.append(two_tile(given, wanted, way.rep, numerator_shown))
    if with_pair:
        targets = _every_targets(settings)
        proper = [each for each in targets if not is_whole(each)] or targets
        every_given = styled(random.choice(proper), random.choice(styles))
        others = [
            each
            for pair in settings.pool.proper
            for each in pair
            if each.value != every_given.value
        ]
        none_given = styled(random.choice(others or [every_given]), random.choice(styles))
        questions.append(every_tile(every_given, settings.denominators, every=True))
        questions.append(every_tile(none_given, settings.denominators, every=False))
    random.shuffle(questions)
    return questions
