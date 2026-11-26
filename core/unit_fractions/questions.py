"""
Making each kind of unit fractions question from its numbers, with its wrong choices for
multiple choice: the usual mistakes, such as the unshaded parts counted as the bottom number,
unequal parts read as a unit fraction, and the bottom numbers added.
"""

import random
from collections.abc import Sequence
from fractions import Fraction
from itertools import combinations

from core.drawn_objects import DrawnObject
from core.fraction_models.answers import wrong_fractions
from core.fraction_models.area_models import (
    AreaModel,
    Circle,
    CutShape,
    RadialPartition,
    RegularPolygon,
    Split,
    Strip,
    equal_sizes,
    uneven_sizes,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.unit_fractions.data import (
    ALL_CAN,
    ALL_OF_THESE,
    NONE_CAN,
    NONE_OF_THESE,
    ClaimForm,
    ClaimKind,
    ClaimQuestion,
    ClaimQuestionData,
    Comparison,
    Equation,
    Figures,
    ModelClaim,
    OnePartForm,
    OnePartQuestion,
    OnePartQuestionData,
    PairFlaw,
    PartsClaim,
    Picture,
    PieceClaim,
    Reason,
    Representation,
    SharesForm,
    SharesQuestion,
    SharesQuestionData,
    Statement,
    StatementForm,
    StatementQuestion,
    StatementQuestionData,
    SumForm,
    SumQuestion,
    SumQuestionData,
    UnitSum,
    Verdict,
)
from core.unit_fractions.figures import (
    FIGURE_NAMES,
    FigureKind,
    Way,
    piece_of_hexagon,
    uncut,
    unequal,
    ways,
)
from core.unit_fractions.pictures import (
    cut_lines,
    picture,
    same_whole_models,
    scattered,
    unequal_split,
)
from core.written_numbers import FractionStyle, UnreducedFraction

ON_TOP_SHARE = 0.25  # see ``wrong_fractions``: the answer as often on top as any choice
EVERY_SHARE = 0.1  # of multiple-choice questions, those ending in "All of these" or "None of these"
EVERY_RIGHT_SHARE = 0.5  # of those, the ones it answers
UNEQUAL_NOT_SHARE = 2 / 3  # of models statements, those whose true one is about unequal parts
THREE_MODELS_SHARE = 1 / 3  # of models statements, those of three models, not two
# Letters that label two models, or three, none of them a choice's letter
MODEL_LETTERS = (("R", "T"), ("M", "N"), ("P", "Q"), ("J", "K"), ("X", "Y"))
MODEL_TRIOS = (("R", "S", "T"), ("M", "N", "P"), ("J", "K", "L"), ("X", "Y", "Z"))
# The statements about a models statement's unequal model; the rest are about an equal one
UNEQUAL_CLAIMS = (ModelClaim.UNEQUAL_NOT, ModelClaim.BOTH_SAME, ModelClaim.COUNT_ONLY)
FIGURE_LETTERS = ("M", "N")  # under two figures compared
SMALLER = Fraction(2, 3)  # the size of the smaller of two figures that aren't the same size
OTHER_COUNT_SHARE = 1 / 3  # of cannot questions, those whose odd figure is cut equally
SAME_SIZE_SHARE = 0.5  # of compare questions, those of identical figures, the same fraction shaded
SIZES_SHARE = 0.25  # of compare questions, those of figures of different sizes
# The food each representation draws for a people statement, and how it can be cut into equal
# pieces from its centre: a pizza any way, a sandwich into triangles
SHARED_LOOKS = {
    Representation.CIRCLE: DrawnObject.PIZZA,
    Representation.OTHER_SHAPE: DrawnObject.SANDWICH,
}
SANDWICH_CUTS = (2, 4, 8)
PIZZA_MOST_PIECES = 12
UNEQUAL_PIECES = (2, 3)  # the pieces of a food cut unequally, the largest eaten


def fraction(numerator: int, denominator: int, style: FractionStyle) -> UnreducedFraction:
    """Return numerator/denominator written in ``style``."""
    return UnreducedFraction(numerator, denominator, style)


def part_not_unit(split: Split) -> int:
    """
    Return a part of ``split``, which has unequal parts, to shade, chosen at random among those
    whose size isn't 1 over the parts: with 5 unequal parts, the middle one can be exactly 1/5
    of the whole, which would make a claim of 1/5 true by area. A circle's slices across have no
    stated sizes; none of 3 or more is a unit fraction of it.
    """
    if not isinstance(split, Strip | RadialPartition | CutShape):
        return random.randrange(split.parts)
    unit = Fraction(1, split.parts)
    return random.choice([index for index, size in enumerate(split.sizes) if size != unit])


def with_every[Option](
    right: Option,
    wrong: Sequence[Option],
    more_right: Sequence[Option] = (),
    last: tuple[str, str] = (ALL_OF_THESE, NONE_OF_THESE),
) -> MultipleChoice[Option | str]:
    """
    Return ``right`` and ``wrong``, three of them, as choices, shuffled. ``EVERY_SHARE`` of the
    time, three choices come first and a last one follows: the second of ``last``, "None of
    these", or with two more right choices in ``more_right``, half the time the first, "All of
    these". The last answers the question ``EVERY_RIGHT_SHARE`` of the time, three of ``wrong``
    before "None of these", or ``right`` and two of ``more_right`` before "All of these";
    otherwise ``right`` is the only right choice, beside two of ``wrong`` at random.
    """
    if random.random() >= EVERY_SHARE:
        return multiple_choice((right,), tuple(wrong))
    all_last = len(more_right) >= 2 and random.random() < 0.5
    every = last[0] if all_last else last[1]
    if random.random() < EVERY_RIGHT_SHARE:
        shown = [right, *more_right[:2]] if all_last else list(wrong[:3])
        random.shuffle(shown)
        return MultipleChoice((*shown, every), frozenset({len(shown)}))
    shuffled = multiple_choice((right,), tuple(random.sample(list(wrong), 2)))
    return MultipleChoice((*shuffled.options, every), shuffled.correct_indexes)


# --- one part


def one_part_question(
    rep: Representation, parts: int, form: OnePartForm, style: FractionStyle, choices: bool
) -> OnePartQuestion:
    """
    Make a one part question of ``parts`` parts in ``rep``, asked in ``form``, 1 part shaded
    when it asks what's shaded. Its wrong choices are three of: the fraction flipped (7/1), one
    part fewer, the unshaded parts counted (1/6), or one more (1/8), the lines that cut the
    whole counted instead of its parts, and the rest of the whole (6/7); then the whole (7/7),
    which repeats the bottom number, if they run short.
    """
    shaded = scattered(parts, 1) if form is OnePartForm.SHADED else frozenset()
    shown = picture(rep, parts, shaded)
    answer = fraction(1, parts, style)
    data = OnePartQuestionData(shown, form, answer)
    if not choices:
        return Question(data, FreeResponse())
    near = parts - 1 if parts >= 3 and random.random() < 0.5 else parts + 1
    rest = [(parts, 1), (1, near)]
    lines = cut_lines(shown.split) if isinstance(shown, AreaModel) else None
    if lines is not None and lines >= 2 and lines not in (parts - 1, parts, parts + 1):
        rest.append((1, lines))
    if parts >= 3:  # 1/2 is its own rest
        rest.append((parts - 1, parts))
    if len(rest) < 3:  # the whole repeats the bottom number, so it's only a filler
        rest.append((parts, parts))
    wrong = wrong_fractions(answer, [], rest, ON_TOP_SHARE)
    return Question(data, with_every(answer, wrong))


def divide_part_question(kind: FigureKind, parts: int, style: FractionStyle) -> OnePartQuestion:
    """Make a written one part question showing a figure of ``kind`` uncut, to divide so that
    each part is 1 over ``parts`` of it, which ``ways`` allows; the key describes the ways."""
    described = tuple(each.description for each in ways(kind, parts))
    data = OnePartQuestionData(
        AreaModel(uncut(kind)), OnePartForm.DIVIDE, fraction(1, parts, style), described
    )
    return Question(data, FreeResponse())


# --- claims


def claim_question(
    rep: Representation,
    parts: int,
    kind: ClaimKind,
    name: str,
    style: FractionStyle,
    choices: bool,
) -> ClaimQuestion:
    """
    Make a claim question: ``name`` claims a picture in ``rep`` of ``parts`` parts, 1 shaded,
    shows a unit fraction, rightly or not, as ``kind`` says. The two reasons offered are the
    right one and a wrong one: for equal parts, the unshaded parts counted, or (not for a group)
    the parts called unequal; for unequal parts, the parts counted alone, or the unshaded parts.
    As multiple choice, the choices are correct and incorrect with each reason.
    """
    shown: Picture
    if kind is ClaimKind.UNEQUAL:
        split = unequal_split(rep, parts)
        shown = AreaModel(split, frozenset({part_not_unit(split)}))
    else:
        shown = picture(rep, parts, scattered(parts, 1))
    claimed = parts - 1 if kind is ClaimKind.UNSHADED else parts
    right = Verdict(
        kind is ClaimKind.RIGHT,
        Reason.UNEQUAL_PARTS if kind is ClaimKind.UNEQUAL else Reason.EQUAL_PARTS,
    )
    if kind is ClaimKind.UNEQUAL:
        wrong_reason = random.choice((Reason.PART_COUNT, Reason.UNSHADED))
    elif rep is Representation.GROUP:
        wrong_reason = Reason.UNSHADED
    else:
        wrong_reason = random.choice((Reason.UNSHADED, Reason.UNEQUAL_PARTS))
    offered = (right.reason, wrong_reason)
    if random.random() < 0.5:
        offered = (wrong_reason, right.reason)
    form = random.choice(list(ClaimForm))
    claim = fraction(1, claimed, style)
    data = ClaimQuestionData(shown, name, claim, kind, form, offered, right)
    if not choices:
        return Question(data, FreeResponse())
    wrong = tuple(
        verdict
        for verdict in (Verdict(correct, reason) for correct in (True, False) for reason in offered)
        if verdict != right
    )
    return Question(data, with_every(right, wrong))


# --- statements


def models_statement(
    rep: Representation, parts: int, style: FractionStyle, choices: bool
) -> StatementQuestion:
    """
    Make a statement question about models of the same whole in ``rep``, each of ``parts``
    parts with 1 shaded, in a random order: one cut equally and one not, and
    ``THREE_MODELS_SHARE`` of the time a third, equal or not at even chance. The true statement
    is about an unequal model, that its shaded part can't be written as a unit fraction,
    ``UNEQUAL_NOT_SHARE`` of the time, else about an equal one, that its is one. The false ones
    are three of: an unequal model and an equal one show it, though their shaded parts differ;
    an equal model's shows one part fewer (the unshaded parts counted); an unequal model shows
    it, since it has that many parts; an equal model's can't be written so. Each is about a
    model of its kind chosen at random. With three models, "All of these" can follow the true
    statement about each (see ``with_every``).
    """
    count = 3 if random.random() < THREE_MODELS_SHARE else 2
    equal = 2 if count == 3 and random.random() < 0.5 else 1
    equal_cuts, unequal_cuts = same_whole_models(rep, parts, equal, count - equal)
    shaded = random.sample(range(parts), equal)  # the same cut twice has different parts shaded
    models = [
        AreaModel(cut, frozenset({part})) for cut, part in zip(equal_cuts, shaded, strict=True)
    ]
    models += [AreaModel(cut, frozenset({part_not_unit(cut)})) for cut in unequal_cuts]
    random.shuffle(models)
    equal_at = [index for index, model in enumerate(models) if model.split.equal_parts]
    unequal_at = [index for index, model in enumerate(models) if not model.split.equal_parts]
    subjects = {
        claim: random.choice(unequal_at if claim in UNEQUAL_CLAIMS else equal_at)
        for claim in ModelClaim
    }
    true_claim = (
        ModelClaim.UNEQUAL_NOT if random.random() < UNEQUAL_NOT_SHARE else ModelClaim.EQUAL_IS
    )
    answer = Statement(true_claim, subjects[true_claim])
    letters = random.choice(MODEL_TRIOS) if count == 3 else random.choice(MODEL_LETTERS)
    data = StatementQuestionData(StatementForm.MODELS, tuple(models), letters, None, style, answer)
    if not choices:
        return Question(data, FreeResponse())
    false = [ModelClaim.BOTH_SAME, ModelClaim.COUNT_ONLY, ModelClaim.EQUAL_NOT]
    if parts >= 3:
        false.append(ModelClaim.EQUAL_MISCOUNT)
    wrong = [Statement(claim, subjects[claim]) for claim in random.sample(false, 3)]
    more_true = [
        Statement(ModelClaim.UNEQUAL_NOT if index in unequal_at else ModelClaim.EQUAL_IS, index)
        for index in range(count)
        if index != answer.subject
    ]
    return Question(data, with_every(answer, wrong, more_true))


def people_cuts(rep: Representation, denominators: Sequence[int]) -> tuple[list[int], list[int]]:
    """Return the equal pieces a people statement's food in ``rep`` can be cut into from
    ``denominators``: for the person the true statement is about, and for one whose statements
    count the pieces left over, which needs 3 or more."""
    if rep is Representation.CIRCLE:
        cuts = [each for each in denominators if each <= PIZZA_MOST_PIECES]
    else:
        cuts = [each for each in denominators if each in SANDWICH_CUTS]
    return cuts, [each for each in cuts if each >= 3]


def people_statement(
    rep: Representation,
    denominators: Sequence[int],
    names: Sequence[str],
    style: FractionStyle,
    choices: bool,
) -> StatementQuestion:
    """
    Make a statement question about three people's pieces of the same food, a pizza for circles
    or a sandwich for other shapes, each cut from its centre: two into equal pieces from
    ``denominators``, which ``people_cuts`` allows, and one into 2 or 3 unequal pieces, the
    largest eaten; one piece of each is shaded. The true statement is that the first ate 1 over
    their pieces. The false ones: the second ate 1 over the pieces left over, or the pieces left
    over over 1 (or half the time the first, when they have 3 pieces or more), and the third ate
    1 over their pieces.
    """
    look = SHARED_LOOKS[rep]
    outline = Circle() if rep is Representation.CIRCLE else RegularPolygon(4)
    cuts, left_over_cuts = people_cuts(rep, denominators)
    first, second = random.choice(cuts), random.choice(left_over_cuts)
    sizes = uneven_sizes(random.choice(UNEQUAL_PIECES))
    sizes = tuple(random.sample(sizes, len(sizes)))
    unequal_cut = RadialPartition(outline, sizes)
    largest = max(range(len(sizes)), key=lambda index: sizes[index])
    people = [
        AreaModel(RadialPartition(outline, equal_sizes(first)), scattered(first, 1), look=look),
        AreaModel(RadialPartition(outline, equal_sizes(second)), scattered(second, 1), look=look),
        AreaModel(unequal_cut, frozenset({largest}), look=look),
    ]
    order = random.sample(range(3), 3)  # where each person stands
    pictures = tuple(people[index] for index in order)
    at = {person: order.index(person) for person in range(3)}
    answer = Statement(PieceClaim.EQUAL, at[0])
    data = StatementQuestionData(
        StatementForm.PEOPLE, pictures, tuple(names[:3]), look, style, answer
    )
    if not choices:
        return Question(data, FreeResponse())
    flipped = at[0] if first >= 3 and random.random() < 0.5 else at[1]
    wrong = (
        Statement(PieceClaim.LEFT_OVER, at[1]),
        Statement(PieceClaim.FLIPPED, flipped),
        Statement(PieceClaim.LARGEST, at[2]),
    )
    return Question(data, with_every(answer, wrong))


# --- sums


def unit_sum(fraction_: UnreducedFraction) -> UnitSum:
    """Return ``fraction_`` as a sum of its unit fractions: 3/4 is 1/4 + 1/4 + 1/4."""
    parts = fraction_.denominator
    return UnitSum(fraction(1, parts, fraction_.style), fraction_.numerator)


def wrong_sums(fraction_: UnreducedFraction) -> tuple[UnitSum, ...]:
    """
    Return three wrong sums for ``fraction_``, a/b, chosen at random from: a unit fraction for
    every part (b terms of 1/b), the top number as the unit (a terms of 1/a), the fraction
    itself b times, the fraction flipped a times (a/1), and the unshaded parts (b - a terms of
    1/b); and for a whole, one term short. If those run short, a terms of 1/(b + 1) fill in.
    """
    count, parts, style = fraction_.numerator, fraction_.denominator, fraction_.style
    right = unit_sum(fraction_)
    found = [
        UnitSum(fraction(1, parts, style), parts),
        UnitSum(fraction(1, count, style), count),
        UnitSum(fraction(count, parts, style), parts),
        UnitSum(fraction(count, 1, style), count),
    ]
    if parts - count >= 2:
        found.append(UnitSum(fraction(1, parts, style), parts - count))
    if count == parts and parts >= 3:
        found.append(UnitSum(fraction(1, parts, style), parts - 1))
    unique = list(dict.fromkeys(each for each in found if each != right))
    chosen = random.sample(unique, min(3, len(unique)))
    if len(chosen) < 3:
        chosen.append(UnitSum(fraction(1, parts + 1, style), count))
    return tuple(chosen)


def picture_sum_question(
    rep: Representation,
    fraction_: UnreducedFraction,
    choices: bool,
    kind: DrawnObject | None = None,
) -> SumQuestion:
    """Make a sums question asking for the fraction of a picture in ``rep`` that's shaded,
    ``fraction_``, its parts shaded at random, a group of ``kind``, as a sum of unit fractions."""
    parts = fraction_.denominator
    shown = picture(rep, parts, scattered(parts, fraction_.numerator), kind)
    answer = unit_sum(fraction_)
    data = SumQuestionData(SumForm.PICTURE, fraction_, shown, None, None, answer)
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, with_every(answer, wrong_sums(fraction_)))


def fraction_sum_question(fraction_: UnreducedFraction, choices: bool) -> SumQuestion:
    """Make a sums question asking for ``fraction_``, written, as a sum of unit fractions."""
    answer = unit_sum(fraction_)
    data = SumQuestionData(SumForm.FRACTION, fraction_, None, None, None, answer)
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, with_every(answer, wrong_sums(fraction_)))


def total_question(fraction_: UnreducedFraction, choices: bool) -> SumQuestion:
    """Make a sums question asking for the fraction ``fraction_``'s unit fractions add up to.
    Its wrong choices: the bottom numbers added too (3/12), one term alone (1/4), the fraction
    flipped (4/3), or the terms and the bottom number added (3/7)."""
    count, parts = fraction_.numerator, fraction_.denominator
    data = SumQuestionData(SumForm.TOTAL, fraction_, None, None, None, fraction_)
    if not choices:
        return Question(data, FreeResponse())
    rest = [(count, count * parts), (1, parts), (parts, count), (count, count + parts)]
    return Question(data, with_every(fraction_, wrong_fractions(fraction_, [], rest, ON_TOP_SHARE)))


def story_question(
    fraction_: UnreducedFraction, story: int, name: str, choices: bool, tiles: bool = False
) -> SumQuestion:
    """
    Make a sums question telling the bank's ``story`` of ``fraction_``'s unit fraction taken its
    numerator's number of times, about ``name``. Its answer is the addition equation, or on a
    self-check tiles sheet, the fraction. As multiple choice, the choices are the right unit
    fraction or a wrong one, with the right total or the bottom numbers added: the wrong unit is
    1 over the times and the bottom number added (3 days of 1/4: 1/7), or half the time when it
    differs, 1 over the times.
    """
    count, parts, style = fraction_.numerator, fraction_.denominator, fraction_.style
    equation = Equation(unit_sum(fraction_), fraction_)
    answer: Equation | UnreducedFraction = fraction_ if tiles else equation
    data = SumQuestionData(SumForm.STORY, fraction_, None, story, name, answer)
    if not choices:
        return Question(data, FreeResponse())
    wrong_unit = count + parts
    if count != parts and random.random() < 0.5:
        wrong_unit = count
    options = [
        Equation(UnitSum(fraction(1, unit, style), count), fraction(count, total, style))
        for unit in (parts, wrong_unit)
        for total in (unit, count * unit)
    ]
    return Question(data, with_every(equation, options[1:]))


# --- equal shares


def two_ways(kind: FigureKind, parts: int) -> tuple[Way, Way]:
    """Return two different ways of cutting a figure of ``kind``, which has two or more, into
    ``parts`` equal parts: parts of different shapes when it can."""
    found = list(ways(kind, parts))
    first = random.choice(found)
    others = [each for each in found if each is not first]
    different = [each for each in others if each.part != first.part]
    return first, random.choice(different or others)


def _shaded_once(split: Split) -> AreaModel:
    """Return ``split`` with one of its parts shaded at random."""
    return AreaModel(split, scattered(split.parts, 1))


def _figure_name(kind: FigureKind) -> str:
    """Return what a figure of ``kind`` is called."""
    return FIGURE_NAMES[kind][0]


def _shares_data(
    form: SharesForm,
    figure: str,
    name: str,
    parts: int,
    answer: (
        UnreducedFraction
        | tuple[Figures, ...]
        | PartsClaim
        | Comparison
        | tuple[int, ...]
        | tuple[str, ...]
    ),
    *,
    pictures: tuple[AreaModel, ...] = (),
    sizes: tuple[Fraction, ...] = (),
    shaded: tuple[UnreducedFraction, ...] = (),
    part_names: tuple[str, ...] = (),
    candidates: tuple[AreaModel, ...] = (),
    style: FractionStyle = FractionStyle.STACKED,
) -> SharesQuestionData:
    """Return an equal shares question's data, the fields its form doesn't use empty."""
    return SharesQuestionData(
        form, figure, name, parts, pictures, sizes, shaded, part_names, candidates, style, answer
    )


def pair_question(
    right_kinds: Sequence[FigureKind],
    kinds: Sequence[FigureKind],
    parts: int,
    name: str,
    style: FractionStyle,
) -> SharesQuestion:
    """
    Make a multiple-choice question asking which pair of figures could be two identical figures
    with equal amounts shaded, or with 1 over ``parts`` shaded in each, worded either way at
    random. The right pair is a figure of one of ``right_kinds`` cut two ways into ``parts``
    equal parts, 1 shaded in each. Each wrong pair, of any of ``kinds`` that can be cut into
    ``parts``, breaks one condition: different sizes; one cut into unequal parts; 2 parts shaded
    beside 1; or, with hexagons among ``kinds``, a hexagon beside 4 of its 6 triangles, 1
    triangle shaded in each. "All of these" or "None of these" can follow three pairs (see
    ``with_every``); "All of these" needs two more right pairs, each cut another two ways.
    """
    kind = random.choice(right_kinds)
    first, second = two_ways(kind, parts)
    right = Figures((_shaded_once(first.split), _shaded_once(second.split)))
    flaws = [PairFlaw.SIZES, PairFlaw.UNEQUAL, PairFlaw.AMOUNT]
    if FigureKind.HEXAGON in kinds:
        flaws.append(PairFlaw.PIECE)
    cut_kinds = [each for each in kinds if ways(each, parts)]
    wrong = [_flawed_pair(flaw, cut_kinds, parts) for flaw in random.sample(flaws, 3)]
    others = [
        (one, other)
        for each in right_kinds
        for one, other in combinations(ways(each, parts), 2)
        if (one, other) not in ((first, second), (second, first))
    ]
    more_right = []
    for one, other in random.sample(others, min(2, len(others))):
        pair = (_shaded_once(one.split), _shaded_once(other.split))
        more_right.append(Figures(pair if random.random() < 0.5 else (pair[1], pair[0])))
    shaded = () if random.random() < 0.5 else (fraction(1, parts, style),)  # () for equal areas
    response = with_every(right, wrong, more_right)
    answer = tuple(
        option for option in response.options if isinstance(option, Figures) and option.flaw is None
    )
    data = _shares_data(SharesForm.PAIR, "figure", name, parts, answer, shaded=shaded, style=style)
    return Question(data, response)


def _flawed_pair(flaw: PairFlaw, kinds: Sequence[FigureKind], parts: int) -> Figures:
    """Return a pair of figures of one of ``kinds``, cut into ``parts`` equal parts, that breaks
    the one condition ``flaw`` names, in a random order."""
    if flaw is PairFlaw.PIECE:
        split, removed = piece_of_hexagon()
        whole = AreaModel(split, frozenset({random.choice([0, 1, 2, 3])}))
        piece = AreaModel(split, frozenset({random.choice([0, 1, 2, 3])}), removed)
        return _either_order((whole, piece), (Fraction(1), Fraction(1)), flaw)
    kind = random.choice(kinds)
    found = ways(kind, parts)
    if flaw is PairFlaw.SIZES:
        way = random.choice(found)
        models = (_shaded_once(way.split), _shaded_once(random.choice(found).split))
        return _either_order(models, (Fraction(1), SMALLER), flaw)
    if flaw is PairFlaw.UNEQUAL:
        cut = unequal(kind, parts)
        lopsided = AreaModel(cut, frozenset({part_not_unit(cut)}))
        models = (_shaded_once(random.choice(found).split), lopsided)
        return _either_order(models, (Fraction(1), Fraction(1)), flaw)
    first, second = random.choice(found).split, random.choice(found).split
    models = (_shaded_once(first), AreaModel(second, scattered(parts, 2)))
    return _either_order(models, (Fraction(1), Fraction(1)), flaw)


def _either_order(
    models: tuple[AreaModel, AreaModel], sizes: tuple[Fraction, Fraction], flaw: PairFlaw
) -> Figures:
    """Return ``models`` at ``sizes`` as a pair, in their order or the other, at random."""
    if random.random() < 0.5:
        return Figures((models[1], models[0]), (sizes[1], sizes[0]), flaw)
    return Figures(models, sizes, flaw)


def divide_question(
    kind: FigureKind, parts: int, name: str, style: FractionStyle
) -> SharesQuestion:
    """Make a written question showing a figure of ``kind`` cut one way into ``parts`` equal
    parts, 1 shaded, beside the same figure uncut, to divide another way and shade as much; its
    answer is the other ways, described."""
    found = ways(kind, parts)
    shown = random.choice(found)
    others = tuple(each.description for each in found if each is not shown)
    pictures = (_shaded_once(shown.split), AreaModel(uncut(kind)))
    return Question(
        _shares_data(
            SharesForm.DIVIDE,
            _figure_name(kind),
            name,
            parts,
            others,
            pictures=pictures,
            style=style,
        ),
        FreeResponse(),
    )


def parts_question(
    kind: FigureKind, parts: int, name: str, style: FractionStyle, choices: bool
) -> SharesQuestion:
    """Make a question showing two identical figures of ``kind`` cut two ways into ``parts``
    equal parts, 1 shaded in each, asking what fraction of its figure each shaded part is. Its
    wrong choices: the parts of both figures counted (1/8 for fourths), both shaded parts over
    one figure's (2/4), the fraction flipped, and the unshaded parts counted."""
    first, second = two_ways(kind, parts)
    pictures = (_shaded_once(first.split), _shaded_once(second.split))
    answer = fraction(1, parts, style)
    data = _shares_data(
        SharesForm.PARTS,
        _figure_name(kind),
        name,
        parts,
        answer,
        pictures=pictures,
        style=style,
    )
    if not choices:
        return Question(data, FreeResponse())
    rest = [(1, 2 * parts), (2, parts), (parts, 1)]
    if parts >= 3:
        rest.append((1, parts - 1))
    return Question(data, with_every(answer, wrong_fractions(answer, [], rest, ON_TOP_SHARE)))


def statement_ways(kind: FigureKind, parts: int) -> list[tuple[Way, Way]]:
    """Return the pairs of ways of cutting a figure of ``kind`` into ``parts`` equal parts, each
    all of one shape, the two named differently: triangular and rectangular."""
    found = [each for each in ways(kind, parts) if each.part is not None]
    return [(first, second) for first in found for second in found if first.part != second.part]


def shares_statement_question(
    kind: FigureKind, parts: int, name: str, style: FractionStyle, choices: bool
) -> SharesQuestion:
    """
    Make a question showing two identical figures of ``kind``, cut into ``parts`` equal parts of
    two different shapes, which ``statement_ways`` allows, asking which statement about the
    parts is true: each part of both is 1 over ``parts`` of a figure. As multiple choice, the
    false ones: each is 1 over twice the parts, both figures' parts counted; and each part of
    one shape is larger than each of the other, either way.
    """
    first, second = random.choice(statement_ways(kind, parts))
    pictures = (AreaModel(first.split), AreaModel(second.split))
    assert first.part is not None and second.part is not None
    data = _shares_data(
        SharesForm.STATEMENT,
        _figure_name(kind),
        name,
        parts,
        PartsClaim.SAME,
        pictures=pictures,
        part_names=(first.part, second.part),
        style=style,
    )
    if not choices:
        return Question(data, FreeResponse())
    wrong = (PartsClaim.DOUBLED, PartsClaim.FIRST_LARGER, PartsClaim.SECOND_LARGER)
    return Question(data, with_every(PartsClaim.SAME, wrong))


def _unequally_cut(kind: FigureKind, parts: int) -> AreaModel:
    """Return a figure of ``kind`` cut into ``parts`` unequal parts, one shaded that isn't 1 over
    ``parts`` of it."""
    cut = unequal(kind, parts)
    return AreaModel(cut, frozenset({part_not_unit(cut)}))


def cannot_question(
    kind: FigureKind,
    parts: int,
    other_parts: Sequence[int],
    name: str,
    style: FractionStyle,
    choices: bool,
) -> SharesQuestion:
    """
    Make a question showing a figure of ``kind`` cut into ``parts`` equal parts, 1 shaded, and
    four more, asking which CANNOT be another with the same fraction shaded. Three are cut other
    ways, the ways not shown first, each with 1 part shaded; the odd one is cut into unequal
    parts that look as if they might be equal, or ``OTHER_COUNT_SHARE`` of the time when one of
    ``other_parts`` cuts it, into that many equal parts. As multiple choice, now and then three
    figures come before "All of them can" or "None of them can" (see ``with_every``); the
    second needs two more odd figures, each cut into one of ``other_parts`` a way not yet used,
    or when the first odd one isn't, into unequal parts.
    """
    found = list(ways(kind, parts))
    shown = random.choice(found)
    others = random.sample([each for each in found if each is not shown], len(found) - 1)
    while len(others) < 3:
        others.append(random.choice(found))
    alike = [_shaded_once(each.split) for each in others[:3]]
    if other_parts and random.random() < OTHER_COUNT_SHARE:
        odd = _shaded_once(random.choice(ways(kind, random.choice(other_parts))).split)
    else:
        odd = _unequally_cut(kind, parts)
    response: FreeResponse | MultipleChoice[AreaModel | str] = FreeResponse()
    if choices:
        pool = [
            _shaded_once(each.split)
            for count in other_parts
            for each in ways(kind, count)
            if each.split != odd.split
        ]
        if odd.split.equal_parts:
            pool.append(_unequally_cut(kind, parts))
        more_odd = random.sample(pool, min(2, len(pool)))
        response = with_every(odd, alike, more_odd, (NONE_CAN, ALL_CAN))
        candidates = [option for option in response.options if isinstance(option, AreaModel)]
    else:
        candidates = [*alike, odd]
        random.shuffle(candidates)
    odd_at = tuple(
        index
        for index, each in enumerate(candidates)
        if not (each.split.equal_parts and each.parts == parts)
    )
    data = _shares_data(
        SharesForm.CANNOT,
        _figure_name(kind),
        name,
        parts,
        odd_at,
        pictures=(_shaded_once(shown.split),),
        candidates=tuple(candidates),
        style=style,
    )
    return Question(data, response)


def compare_question(
    kind: FigureKind,
    parts: int,
    other_parts: Sequence[int],
    name: str,
    style: FractionStyle,
    choices: bool,
) -> SharesQuestion:
    """
    Make a question showing two figures of ``kind``, each cut into equal parts with 1 shaded,
    asking how the first's shaded part compares with the second's: identical figures with the
    same fraction shaded ``SAME_SIZE_SHARE`` of the time, cut two ways when they can be; figures
    of different sizes ``SIZES_SHARE`` of the time; else, when one of ``other_parts`` cuts the
    figure, identical figures with different unit fractions shaded. As multiple choice, the
    choices are greater, less, equal, and "None of these".
    """
    drawn = random.random()
    first_parts = second_parts = parts
    sizes = (Fraction(1), Fraction(1))
    if drawn >= SAME_SIZE_SHARE + SIZES_SHARE and other_parts:
        second_parts = random.choice(other_parts)
        if random.random() < 0.5:
            first_parts, second_parts = second_parts, first_parts
    elif drawn >= SAME_SIZE_SHARE:
        sizes = (Fraction(1), SMALLER) if random.random() < 0.5 else (SMALLER, Fraction(1))
    if first_parts == second_parts and len(ways(kind, parts)) >= 2:
        first, second = (each.split for each in two_ways(kind, parts))
    else:
        first = random.choice(ways(kind, first_parts)).split
        second = random.choice(ways(kind, second_parts)).split
    pictures = (_shaded_once(first), _shaded_once(second))
    first_size = sizes[0] / first_parts
    second_size = sizes[1] / second_parts
    if first_size > second_size:
        answer = Comparison.GREATER
    elif first_size < second_size:
        answer = Comparison.LESS
    else:
        answer = Comparison.EQUAL
    data = _shares_data(
        SharesForm.COMPARE,
        _figure_name(kind),
        name,
        parts,
        answer,
        pictures=pictures,
        sizes=sizes,
        shaded=(fraction(1, first_parts, style), fraction(1, second_parts, style)),
        style=style,
    )
    if not choices:
        return Question(data, FreeResponse())
    options: tuple[Comparison | str, ...] = (*Comparison, NONE_OF_THESE)
    return Question(
        data,
        MultipleChoice(options, frozenset({options.index(answer)})),
    )
