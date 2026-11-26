"""
Building each kind of equivalent fractions question from its fractions: its pictures, its form,
and for multiple choice, its wrong choices, which are the usual mistakes.
"""

import random
from collections.abc import Callable, Sequence
from fractions import Fraction
from itertools import combinations
from math import gcd

from core.equivalent_fractions.data import (
    ALL_OF_THESE,
    NONE_OF_THESE,
    Claim,
    ExplainKind,
    ExplainQuestion,
    ExplainQuestionData,
    FindForm,
    FindQuestion,
    FindQuestionData,
    ModelsQuestion,
    ModelsQuestionData,
    PointChoice,
    Reason,
    ShowForm,
    ShowQuestion,
    ShowQuestionData,
    SizeChoice,
    SizeReason,
    Statement,
    TwoForm,
    TwoQuestion,
    TwoQuestionData,
)
from core.equivalent_fractions.pairs import (
    DIVIDE_MOST_PARTS,
    Pair,
    added,
    also_works,
    equivalents,
    fractions_from,
    is_whole,
    one_off,
    other_part,
    over_rest,
    same_top,
    styled,
    ticks_counted,
    top_doubled,
)
from core.equivalent_fractions.pictures import (
    AREA_REPRESENTATIONS,
    DIFFERENT_SIZES,
    PIECES,
    TRIANGLES,
    drawer,
    hexagon,
    larger_fits,
    larger_grid,
    larger_group,
    larger_layouts,
    line,
    sizes_for,
    squares,
    starred_line,
    to_scale,
)
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES, Story
from core.fraction_models.answers import WRONG_OPTIONS, wrong_fractions
from core.fraction_models.area_models import AreaModel, shaded_fraction
from core.fraction_models.number_lines import FractionLine, LinePoint
from core.fraction_models.pictures import (
    GROUP_KINDS,
    Picture,
    Representation,
    can_show,
    show,
    wall,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.written_numbers import FractionStyle, UnreducedFraction

PICTURED_GIVEN_SHARE = 1 / 3  # of show questions, those whose given fraction is a picture
MISSING_DENOMINATOR_SHARE = 1 / 3  # of box questions, those missing a denominator, not a numerator
EVERY_RIGHT_SHARE = 0.5  # of questions with "All of these" or "None of these", those it answers
SELECT_SHARE = 0.5  # of multiple-choice two fractions questions, those choosing two of five
# Of choices built from the answer's numbers, how often the answer is alone the one built from
# the numbers the choices repeat most (see ``wrong_fractions``)
ON_TOP_SHARE = 0.2
# Of models questions, how often the right pair holds the model the choices list most
MODELS_ON_TOP_SHARE = 0.5
POINT_LETTERS = ("P", "F", "U", "Z", "K", "R")  # a point's letter on a two fractions question
SELECT_WRONG = 3  # beside the two right fractions, when choosing two of five
EVERY_WRITTEN = 5  # fractions to circle from, written
EVERY_CHOSEN = 3  # fractions before "All of these" or "None of these"
LIST_LENGTH = 3  # the most fractions in a list to choose
FILL_MOST = 12  # the most parts of the fractions that fill in when the mistakes run short

type Fits = Callable[[int], bool]


def _any_parts(_: int) -> bool:
    """Allow any number of parts, where nothing is drawn."""
    return True


# --- show


def show_question(
    pair: Pair, rep: Representation, denominators: Sequence[int], choices: bool
) -> ShowQuestion:
    """
    Return a question asking for a picture of ``pair``'s second fraction, equivalent to its
    first, given: written, the given written or drawn ``PICTURED_GIVEN_SHARE`` of the time,
    and a whole to shade cut into the answer's parts, to divide into them, or to divide any
    other way, evenly; as multiple choice, four pictures in ``rep``.
    """
    given, answer = pair
    draw = drawer(rep, [given.denominator, answer.denominator])
    given_picture = None
    if random.random() < PICTURED_GIVEN_SHARE:
        given_picture = starred_line(given) if rep is Representation.LINE else draw.draw(given)
    if choices:
        wrong = show_wrong(given, answer, denominators, draw.fits)
        drawn, right, *wrong_pictures = draw.draw_all([given, answer, *wrong])
        if given_picture is not None and rep is not Representation.LINE:
            given_picture = drawn
        data = ShowQuestionData(given, given_picture, ShowForm.CHOOSE, None, right, (), answer)
        return Question(data, multiple_choice((right,), tuple(wrong_pictures)))
    forms = [ShowForm.CUT]
    if rep is not Representation.GROUP and answer.denominator <= DIVIDE_MOST_PARTS:
        forms.append(ShowForm.NAMED)
        if not is_whole(given):  # any whole divided any way and all shaded would do
            forms.append(ShowForm.OPEN)
    form = random.choice(forms)
    if form is ShowForm.CUT:
        blank = draw.divided(answer.denominator)
        if given_picture is not None and rep is Representation.GROUP:
            given_picture, blank = draw.draw_all([given, UnreducedFraction(0, answer.denominator)])
    else:
        blank = draw.uncut([answer.denominator])
    others = (
        also_works(given, besides=(given.denominator, answer.denominator))
        if form is ShowForm.OPEN
        else ()
    )
    data = ShowQuestionData(given, given_picture, form, blank, None, others, answer)
    return Question(data, FreeResponse())


def show_tile(
    given: UnreducedFraction, answer: UnreducedFraction, rep: Representation
) -> ShowQuestion:
    """Return a tiles question asking for the picture of ``answer``, in ``rep``, that shows a
    fraction equivalent to ``given``."""
    if rep is Representation.LINE:
        picture: Picture = line(answer, "dot")
    else:
        picture = drawer(rep, [answer.denominator]).draw(answer)
    data = ShowQuestionData(given, None, ShowForm.CHOOSE, None, picture, (), answer)
    return Question(data, FreeResponse())


def show_wrong(
    given: UnreducedFraction,
    answer: UnreducedFraction,
    denominators: Sequence[int],
    fits: Fits,
) -> tuple[UnreducedFraction, ...]:
    """Return three wrong fractions for a show question's pictures: one sharing no number with
    the given fraction, as the answer seldom does, then the given's top number kept, the given
    with one part off, and the answer's top number kept."""
    first = _unlike(given, answer, denominators, fits)
    mistakes = [
        *same_top(given, denominators),
        *one_off(given),
        *same_top(answer, denominators),
        *other_part(answer),
    ]
    return _wrong(answer, first, mistakes, fits, (given.denominator, answer.denominator))


def _unlike(
    given: UnreducedFraction,
    answer: UnreducedFraction,
    denominators: Sequence[int],
    fits: Fits,
) -> list[tuple[int, int]]:
    """
    Return the wrong fractions, as (numerator, denominator), that every set of choices starts
    with: one sharing no number with ``given``, as the answer seldom does, and one over the
    answer's denominator, so that neither marks the answer out. One fraction is both when it
    can be: the answer with one part off, or the part it leaves. Else the first is the answer's
    top number kept, or the same number added to the given's top and bottom.
    """
    numbers = {given.numerator, given.denominator}

    def usable(top: int, parts: int) -> bool:
        return (
            fits(parts)
            and 0 < top <= parts
            and Fraction(top, parts) != answer.value
            and (top, parts) != (answer.numerator, answer.denominator)
        )

    same_bottom = [each for each in [*one_off(answer), *other_part(answer)] if usable(*each)]
    both = [each for each in same_bottom if not set(each) & numbers]
    if both:
        return [random.choice(both)]
    others = [
        *same_top(answer, denominators),
        *(each for parts in denominators for each in added(given, parts)),
    ]
    unlike = [each for each in others if usable(*each) and not set(each) & numbers]
    first = [random.choice(unlike)] if unlike else []
    return first + same_bottom[:1]


def _wrong(
    answer: UnreducedFraction,
    first: Sequence[tuple[int, int]],
    mistakes: Sequence[tuple[int, int]],
    fits: Fits,
    fill_parts: Sequence[int],
) -> tuple[UnreducedFraction, ...]:
    """Return three wrong fractions, as ``wrong_fractions`` chooses them, from ``first`` and
    ``mistakes`` that ``fits`` allows, filled in over ``fill_parts`` when they run short."""
    first = [(top, parts) for top, parts in first if fits(parts)]
    rest = [(top, parts) for top, parts in mistakes if fits(parts)]
    found = fractions_from([*first, *rest], answer.style, besides=(answer.value,))
    if len(found) < WRONG_OPTIONS:
        rest += [(top, parts) for parts in fill_parts for top in range(1, parts + 1) if fits(parts)]
    return wrong_fractions(answer, first, rest, ON_TOP_SHARE)


# --- models


def models_question(
    pair: Pair, rep: Representation, denominators: Sequence[int], choices: bool
) -> ModelsQuestion:
    """
    Return a question showing four fractions, ``pair``'s two and two that aren't equivalent to
    them or each other, made by the usual mistakes, as pictures in ``rep``, or written with no
    picture: which two are equivalent. As multiple choice, the choices are four pairs, the wrong
    ones sharing a number where they can, the model the choices list most in the right pair
    ``MODELS_ON_TOP_SHARE`` of the time.
    """
    first, second = pair
    draw = (
        None if rep is Representation.NONE else drawer(rep, [first.denominator, second.denominator])
    )
    fits = _any_parts if draw is None else draw.fits
    candidates = [
        *same_top(first, denominators),
        *same_top(second, denominators),
        *one_off(first),
        *one_off(second),
        *other_part(first),
        *other_part(second),
    ]
    found = fractions_from(
        random.sample(candidates, len(candidates)), first.style, besides=(first.value,), fits=fits
    )
    fractions = [first, second, *found[:2]]
    random.shuffle(fractions)
    pictures = () if draw is None else draw.draw_all(fractions)
    right = (
        min(fractions.index(first), fractions.index(second)),
        max(fractions.index(first), fractions.index(second)),
    )
    data = ModelsQuestionData(tuple(fractions), pictures, right)
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((right,), _wrong_pairs(fractions, right)))


def _wrong_pairs(
    fractions: Sequence[UnreducedFraction], right: tuple[int, int]
) -> tuple[tuple[int, int], ...]:
    """Return three wrong pairs of positions among ``fractions``: those that share a number
    where they can, balanced so that the right pair holds the model the four choices list most
    only ``MODELS_ON_TOP_SHARE`` of the time when it can be otherwise."""
    others = [pair for pair in combinations(range(len(fractions)), 2) if pair != right]

    def mistakes(chosen: Sequence[tuple[int, int]]) -> int:
        return sum(
            fractions[a].numerator == fractions[b].numerator
            or fractions[a].denominator == fractions[b].denominator
            for a, b in chosen
        )

    ways = list(combinations(others, WRONG_OPTIONS))
    most = max(mistakes(way) for way in ways)
    ways = [way for way in ways if mistakes(way) >= min(most, 2)]
    on_top = [way for way in ways if _top_model((right, *way)) in right]
    elsewhere = [way for way in ways if way not in on_top]
    if on_top and (not elsewhere or random.random() < MODELS_ON_TOP_SHARE):
        return random.choice(on_top)
    return random.choice(elsewhere)


def _top_model(pairs: Sequence[tuple[int, int]]) -> int | None:
    """Return the position listed in the most of ``pairs``, or ``None`` when two or more tie."""
    counts = [sum(index in pair for pair in pairs) for index in range(4)]
    return counts.index(max(counts)) if counts.count(max(counts)) == 1 else None


# --- find


def find_question(
    pair: Pair,
    rep: Representation,
    denominators: Sequence[int],
    choices: bool,
    missing_numerator: bool | None = None,
) -> FindQuestion:
    """
    Return a question asking for ``pair``'s second fraction, equivalent to its first, given:
    written, a box for its numerator, or ``MISSING_DENOMINATOR_SHARE`` of the time its
    denominator, unless ``missing_numerator`` says which; as multiple choice, which fraction. A
    wall, or the given fraction drawn above a whole or a line divided into the answer's parts,
    shows them, as ``rep`` says, or no picture; with the denominator missing, the given
    fraction's picture alone.
    """
    given, answer = pair
    pictures: tuple[Picture, ...] = ()
    shown_wall = None
    if rep is Representation.WALL:
        shown_wall = wall((given.denominator, answer.denominator), denominators)
    elif rep is not Representation.NONE:
        draw = drawer(rep, [given.denominator, answer.denominator])
        pictures = (draw.draw(given), draw.divided(answer.denominator))
    if not choices:
        missing_top = random.random() >= MISSING_DENOMINATOR_SHARE
        if missing_numerator is not None:
            missing_top = missing_numerator
        if not missing_top:  # a whole divided into the answer's parts would show the answer
            pictures = pictures[:1]
        data = FindQuestionData(
            given, FindForm.BOX, missing_top, (), pictures, shown_wall, (answer,)
        )
        return Question(data, FreeResponse())
    first = _unlike(given, answer, denominators, _any_parts)
    mistakes = [
        *same_top(given, denominators),
        *one_off(given),
        *(each for parts in denominators for each in added(given, parts)),
        *other_part(answer),
    ]
    wrong = _wrong(answer, first, mistakes, _any_parts, (answer.denominator, given.denominator))
    data = FindQuestionData(given, FindForm.WHICH, True, (), pictures, shown_wall, (answer,))
    return Question(data, multiple_choice((answer,), wrong))


def list_question(
    given: UnreducedFraction, rep: Representation, denominators: Sequence[int]
) -> FindQuestion:
    """
    Return a multiple-choice question asking which list holds only fractions equivalent to
    ``given``: up to three of its equivalents over ``denominators``, and three wrong lists, each
    with a fraction that isn't, of the usual mistakes: ``given``'s top number kept; each step
    adding the first's top number to top and bottom (2/4, 4/6, 6/8), or for a whole, which that
    leaves a whole, the right list with its last fraction one part short (2/2, 3/3, 3/4); one
    part short of a whole; and one part more in each of the right list's fractions (3/4, 4/6 for
    2/4, 3/6; 3/2, 4/3 for 2/2, 3/3). A wall shows them when ``rep`` is one.
    """
    found = equivalents(given, denominators)
    right = tuple(sorted(random.sample(found, min(LIST_LENGTH, len(found))), key=_bottom))
    size = len(right)
    style = given.style
    lists: list[tuple[UnreducedFraction, ...]] = []
    tops = fractions_from(same_top(given, denominators), style, besides=(given.value,))
    lists.append(tuple(sorted(tops[:size], key=_bottom)))
    if is_whole(given):
        last = right[-1]
        lists.append((*right[:-1], UnreducedFraction(last.numerator - 1, last.denominator, style)))
    else:
        start = right[0]
        steps = [
            (start.numerator * (step + 1), start.denominator + start.numerator * step)
            for step in range(size)
        ]
        lists.append(tuple(UnreducedFraction(top, parts, style) for top, parts in steps))
    short = [
        (parts - 1, parts)
        for parts in sorted(set(denominators))
        if Fraction(parts - 1, parts) != given.value and parts > 1
    ]
    lists.append(tuple(UnreducedFraction(top, parts, style) for top, parts in short[:size]))
    lists.append(
        tuple(UnreducedFraction(each.numerator + 1, each.denominator, style) for each in right)
    )
    wrong: list[tuple[UnreducedFraction, ...]] = []
    for each in lists:
        if (
            len(each) == size
            and each != right
            and each not in wrong
            and any(fraction.value != given.value for fraction in each)
        ):
            wrong.append(each)
    shown_wall = (
        wall({given.denominator, *(each.denominator for each in right)}, denominators)
        if rep is Representation.WALL
        else None
    )
    data = FindQuestionData(given, FindForm.LIST, True, (), (), shown_wall, right)
    return Question(data, multiple_choice((right,), tuple(wrong[:WRONG_OPTIONS])))


def every_question(
    given: UnreducedFraction, denominators: Sequence[int], choices: bool
) -> FindQuestion:
    """
    Return a question asking which fractions are equivalent to ``given``: written, circle every
    one of five, at least one of them right; as multiple choice, three fractions and "All of
    these" or "None of these", which answers it ``EVERY_RIGHT_SHARE`` of the time. "All of these"
    needs three equivalents over ``denominators``.
    """
    found = equivalents(given, denominators)
    wrong = _every_wrong(given, denominators, found)
    if not choices:
        count = random.randint(1, min(len(found), EVERY_WRITTEN - 2))
        right = random.sample(found, count)
        fractions = [*right, *wrong[: EVERY_WRITTEN - count]]
        random.shuffle(fractions)
        answer = tuple(each for each in fractions if each.value == given.value)
        data = FindQuestionData(given, FindForm.EVERY, True, tuple(fractions), (), None, answer)
        return Question(data, FreeResponse())
    can_all = len(found) >= EVERY_CHOSEN
    last_right = random.random() < EVERY_RIGHT_SHARE
    all_last = can_all and random.random() < 0.5
    last = ALL_OF_THESE if all_last else NONE_OF_THESE
    if last_right:
        fractions = random.sample(found, EVERY_CHOSEN) if all_last else wrong[:EVERY_CHOSEN]
    else:
        fractions = [random.choice(found), *wrong[: EVERY_CHOSEN - 1]]
        random.shuffle(fractions)
    answer = tuple(each for each in fractions if each.value == given.value)
    data = FindQuestionData(given, FindForm.EVERY, True, tuple(fractions), (), None, answer)
    options: tuple[UnreducedFraction | str, ...] = (*fractions, last)
    correct = {len(fractions)} if last_right else {fractions.index(answer[0])}
    return Question(data, MultipleChoice(options, frozenset(correct)))


def every_tile(given: UnreducedFraction, denominators: Sequence[int], every: bool) -> FindQuestion:
    """Return a tiles question asking which of three fractions are equivalent to ``given``: with
    ``every``, three of its equivalents, answered "all of them"; else three that aren't,
    answered "none of them"."""
    found = equivalents(given, denominators)
    fractions = (
        random.sample(found, EVERY_CHOSEN)
        if every
        else _every_wrong(given, denominators, found)[:EVERY_CHOSEN]
    )
    answer = tuple(fractions) if every else ()
    data = FindQuestionData(given, FindForm.EVERY, True, tuple(fractions), (), None, answer)
    return Question(data, FreeResponse())


def _every_wrong(
    given: UnreducedFraction,
    denominators: Sequence[int],
    found: Sequence[UnreducedFraction],
) -> list[UnreducedFraction]:
    """Return fractions that aren't equivalent to ``given``, in a random order: its top number
    kept, one part off, the same number added to top and bottom, and its equivalents one part
    off, at least ``EVERY_WRITTEN``."""
    candidates = [
        *same_top(given, denominators),
        *one_off(given),
        *(each for parts in denominators for each in added(given, parts)),
        *(each for fraction in found for each in one_off(fraction)),
    ]
    wrong = fractions_from(candidates, given.style, besides=(given.value,))
    if len(wrong) < EVERY_WRITTEN:
        fill = [(top, parts) for parts in range(2, FILL_MOST + 1) for top in range(1, parts)]
        wrong += fractions_from(
            fill, given.style, besides=(given.value, *(each.value for each in wrong))
        )
    head = wrong[: EVERY_WRITTEN * 2]
    return random.sample(head, len(head))


# --- two fractions


def two_parts(rep: Representation, shown: UnreducedFraction, other: UnreducedFraction) -> bool:
    """Return whether ``rep`` can show ``shown`` as its parts and ``other`` as another reading:
    a number line in ``shown``'s parts; a grid or a group whose whole columns or rows show
    ``other``; or another area model in ``shown``'s parts, which must split evenly into
    ``other``'s, so that its shaded parts make whole parts of ``other``'s."""
    if rep is Representation.LINE:
        return larger_fits(rep, shown.denominator, other.denominator) and can_show(
            rep, [shown.denominator]
        )
    if shown.denominator <= other.denominator or shown.denominator % other.denominator:
        return False
    if rep in (Representation.GRID, Representation.GROUP):
        return larger_fits(rep, shown.denominator, other.denominator)
    return rep in AREA_REPRESENTATIONS and can_show(rep, [shown.denominator])


def two_picture(
    rep: Representation, shown: UnreducedFraction, other: UnreducedFraction, letter: str
) -> Picture:
    """Return the picture a two fractions question shows: a point lettered ``letter`` at
    ``shown`` on a number line in its parts, a grid or a group in whole columns or rows of
    ``other``, or another area model in ``shown``'s parts."""
    if rep is Representation.LINE:
        return FractionLine(shown.denominator, points=(LinePoint(shown.numerator, letter),))
    if rep in (Representation.GRID, Representation.GROUP):
        layout = random.choice(larger_layouts(shown.denominator, other.denominator))
        if rep is Representation.GRID:
            return larger_grid(shown, layout)
        return larger_group(shown, layout, random.choice(GROUP_KINDS))
    return drawer(rep, [shown.denominator]).draw(shown)


def two_question(
    shown: UnreducedFraction,
    other: UnreducedFraction,
    rep: Representation,
    denominators: Sequence[int],
    choices: bool,
    every: bool,
) -> TwoQuestion:
    """
    Return a question showing ``shown`` in ``rep``, asking for it and ``other``: written, in one
    of the written forms, evenly; as multiple choice, which pair, or ``SELECT_SHARE`` of the
    time, which two of five, or with ``every``, which one, the last choice "All of these" or
    "None of these".
    """
    letter = random.choice(POINT_LETTERS) if rep is Representation.LINE else None
    picture = two_picture(rep, shown, other, letter or "")
    answer = (shown, other)
    if not choices:
        form = random.choice(
            (TwoForm.BLANKS, TwoForm.TOP, TwoForm.BOTTOM, TwoForm.ASK, TwoForm.READ)
        )
        return Question(TwoQuestionData(picture, letter, form, answer), FreeResponse())
    if every:
        return _two_every(picture, letter, answer, denominators, rep)
    if random.random() < SELECT_SHARE:
        singles = _two_singles(shown, other, denominators, rep)
        equal = _equal_wrong(shown, other)
        if equal is None:
            wrong = singles[:SELECT_WRONG]
        else:
            rest = [each for each in singles if each.value != equal[0].value]
            wrong = [*equal, *rest[: SELECT_WRONG - 2]]
        data = TwoQuestionData(picture, letter, TwoForm.SELECT, answer)
        options = [shown, other, *wrong]
        random.shuffle(options)
        correct = frozenset(index for index, each in enumerate(options) if each in answer)
        return Question(data, MultipleChoice(tuple(options), correct))
    data = TwoQuestionData(picture, letter, TwoForm.PAIRS, answer)
    right = _ordered(shown, other)
    return Question(data, multiple_choice((right,), _two_wrong_pairs(shown, other, rep)))


def two_tile(
    shown: UnreducedFraction,
    other: UnreducedFraction,
    rep: Representation,
    numerator_shown: bool | None = None,
) -> TwoQuestion:
    """Return a tiles question showing ``shown`` in ``rep`` and asking for ``other``, in one of
    the one-blank forms, evenly: those that show its numerator (2/□), with ``numerator_shown``,
    or with it false, those that show or name its denominator (□/8, "in eighths")."""
    letter = random.choice(POINT_LETTERS) if rep is Representation.LINE else None
    picture = two_picture(rep, shown, other, letter or "")
    forms: tuple[TwoForm, ...] = (TwoForm.TOP, TwoForm.BOTTOM, TwoForm.ASK, TwoForm.READ)
    if numerator_shown is not None:
        forms = (TwoForm.BOTTOM,) if numerator_shown else (TwoForm.TOP, TwoForm.ASK, TwoForm.READ)
    form = random.choice(forms)
    return Question(TwoQuestionData(picture, letter, form, (shown, other)), FreeResponse())


def _ordered(
    first: UnreducedFraction, second: UnreducedFraction
) -> tuple[UnreducedFraction, UnreducedFraction]:
    """Return two fractions smaller denominator first, as a choice lists them."""
    return (first, second) if first.denominator <= second.denominator else (second, first)


def _two_wrong_pairs(
    shown: UnreducedFraction, other: UnreducedFraction, rep: Representation
) -> tuple[tuple[UnreducedFraction, UnreducedFraction], ...]:
    """Return three wrong pairs of the usual mistakes: the coarser fraction's top number kept
    over the finer's bottom, the part left, the shaded parts over the rest, coarse or fine, the
    coarser's top number doubled, and on a number line, ticks counted."""
    style = shown.style
    coarse, fine = _ordered(shown, other)

    def made(top: int, parts: int) -> UnreducedFraction | None:
        return UnreducedFraction(top, parts, style) if top >= 1 and parts >= 1 else None

    candidates: list[tuple[UnreducedFraction | None, UnreducedFraction | None]] = [
        (coarse, made(coarse.numerator, fine.denominator)),
        *((coarse, made(top, parts)) for top, parts in other_part(coarse)),
        *(
            (made(top, parts), made(top * 2, parts * 2))
            for top, parts in _below_one(over_rest(coarse))
        ),
        *((made(top, parts), fine) for top, parts in _below_one(over_rest(fine))),
        *((coarse, made(top, parts)) for top, parts in top_doubled(coarse)),
    ]
    candidates += [(coarse, made(top, parts)) for top, parts in one_off(fine)]
    candidates += [(made(top, parts), fine) for top, parts in one_off(coarse)]
    value = shown.value
    found: list[tuple[UnreducedFraction, UnreducedFraction]] = []
    equal = _equal_wrong(shown, other)
    if equal is not None:
        found.append(equal)
    for first, second in random.sample(candidates, len(candidates)):
        if first is None or second is None or first == second:
            continue
        pair = _ordered(first, second)
        if (first.value != value or second.value != value) and pair not in found:
            found.append(pair)
    return tuple(found[:WRONG_OPTIONS])


def _equal_wrong(
    shown: UnreducedFraction, other: UnreducedFraction
) -> tuple[UnreducedFraction, UnreducedFraction] | None:
    """
    Return two fractions equivalent to each other but not to ``shown``, made from it by a usual
    mistake and doubled, or ``None``: its parts over the rest (1/3 and 2/6 for a point at 1/4),
    the part it leaves (3/4 and 6/8), or one part off (2/4 and 4/8). Without one, the right
    pair would often be the only pair of equivalent fractions, found without the picture.
    """
    coarse = min(shown, other, key=_bottom)
    candidates = [
        *_below_one(over_rest(coarse)),
        *other_part(coarse),
        *one_off(coarse),
    ]
    found = [
        _ordered(
            UnreducedFraction(top, parts, shown.style),
            UnreducedFraction(top * 2, parts * 2, shown.style),
        )
        for top, parts in candidates
        if 0 < top < parts and Fraction(top, parts) != shown.value
    ]
    return random.choice(found) if found else None


def _two_singles(
    shown: UnreducedFraction,
    other: UnreducedFraction,
    denominators: Sequence[int],
    rep: Representation,
) -> list[UnreducedFraction]:
    """Return fractions a picture of ``shown`` doesn't show, of the usual mistakes, in a random
    order: top numbers kept, one part off, the part left, the shaded parts over the rest, and on
    a number line, ticks counted."""
    candidates = [
        *same_top(shown, denominators),
        *same_top(other, denominators),
        *one_off(shown),
        *one_off(other),
        *other_part(shown),
        *over_rest(shown),
        *top_doubled(min(shown, other, key=_bottom)),
    ]
    if rep is Representation.LINE:
        candidates += ticks_counted(shown)
    return fractions_from(
        random.sample(_below_one(candidates), len(_below_one(candidates))),
        shown.style,
        besides=(shown.value,),
    )


def _below_one(candidates: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Return the candidates short of a whole, as (numerator, denominator): a mistake like 2/1
    for 2/3, reading 2 shaded over 1 not, is too far off to tempt."""
    return [(top, parts) for top, parts in candidates if top < parts]


def _two_every(
    picture: Picture,
    letter: str | None,
    answer: tuple[UnreducedFraction, UnreducedFraction],
    denominators: Sequence[int],
    rep: Representation,
) -> TwoQuestion:
    """Return a multiple-choice question asking which one fraction the picture shows: three
    fractions and "All of these", needing three it shows besides the one its parts show, or
    "None of these", which answers it ``EVERY_RIGHT_SHARE`` of the time."""
    shown, other = answer
    found = [each for each in equivalents(shown, denominators) if each != shown]
    wrong = _two_singles(shown, other, denominators, rep)
    last_right = random.random() < EVERY_RIGHT_SHARE
    all_last = len(found) >= EVERY_CHOSEN and random.random() < 0.5
    last = ALL_OF_THESE if all_last else NONE_OF_THESE
    if last_right:
        fractions = random.sample(found, EVERY_CHOSEN) if all_last else wrong[:EVERY_CHOSEN]
        correct = frozenset({EVERY_CHOSEN})
    else:
        fractions = [other, *wrong[: EVERY_CHOSEN - 1]]
        random.shuffle(fractions)
        correct = frozenset({fractions.index(other)})
    data = TwoQuestionData(picture, letter, TwoForm.EVERY, answer)
    options: tuple[UnreducedFraction | str, ...] = (*fractions, last)
    return Question(data, MultipleChoice(options, correct))


# --- explain


def statements(
    fractions: tuple[UnreducedFraction, UnreducedFraction], equivalent: bool
) -> tuple[Statement, tuple[Statement, ...]]:
    """
    Return the right statement about ``fractions``, which are ``equivalent`` or not, and three
    wrong ones: two each way, one of the right way with a reason that's no reason, such as "both
    are closer to 1 than to 0", and two the wrong way, with the usual mistakes.
    """
    first, second = fractions
    side = _same_side(first.value, second.value)
    if equivalent:
        right = Statement(True, Reason.SAME_AMOUNT)
        no_reason = Reason.SAME_SIDE if side else Reason.MORE_SHADED
        wrong = (
            Statement(True, no_reason),
            Statement(False, Reason.SHADED_COUNTS),
            Statement(False, Reason.PART_COUNTS),
        )
        return right, wrong
    right = Statement(False, Reason.DIFFERENT_AMOUNT)
    seeming = [Reason.SAME_AMOUNT]
    if first.numerator == second.numerator:
        seeming.append(Reason.SAME_SHADED)
    if side:
        seeming.append(Reason.SAME_SIDE)
    if len(seeming) < 2:
        seeming.append(Reason.MORE_SHADED)
    chosen = random.sample(seeming, 2)
    return right, (
        Statement(False, Reason.PART_COUNTS),
        *(Statement(True, each) for each in chosen),
    )


def _same_side(first: Fraction, second: Fraction) -> bool:
    """Return whether two values are both more than half, or both less."""
    half = Fraction(1, 2)
    return (first > half and second > half) or (first < half and second < half)


def offered() -> tuple[Reason, ...]:
    """Return the reasons a written explain question offers to circle, in a random order: the
    right one, its opposite, and the mistake of counting parts."""
    reasons = [Reason.SAME_AMOUNT, Reason.DIFFERENT_AMOUNT, Reason.PART_COUNTS]
    random.shuffle(reasons)
    return tuple(reasons)


def not_equivalent(pair: Pair, same_top_only: bool = False) -> Pair:
    """
    Return two fractions that aren't equivalent, made from ``pair``, two equivalent fractions in
    order of denominator, by a usual mistake, in a random order: only the bottom number changed
    (3/4 and 3/8), the second with one part off (3/4 and 5/8), or the same number added to top
    and bottom (1/2 and 2/3). With ``same_top_only``, only the bottom number changed. Each keeps
    the second's denominator, so whatever shows ``pair`` shows them too.
    """
    first, second = pair
    style = first.style
    candidates = [(first.numerator, second.denominator)]
    if not same_top_only:
        candidates += [*one_off(second), *added(first, second.denominator)]
    found = [UnreducedFraction(top, parts, style) for top, parts in candidates]
    made = (first, random.choice(found))
    return made if random.random() < 0.5 else (made[1], made[0])


def explain_pair_question(
    fractions: Pair, equivalent: bool, rep: Representation, choices: bool
) -> ExplainQuestion:
    """Return a question showing ``fractions`` in ``rep``, one picture each, as points lettered
    A and B on number lines: are they equivalent, and why?"""
    first, second = fractions
    if rep is Representation.LINE:
        pictures: tuple[Picture, ...] = (
            line(first, "dot", letter="A"),
            line(second, "dot", letter="B"),
        )
    else:
        pictures = drawer(rep, [first.denominator, second.denominator]).draw_all(fractions)
    right, wrong = statements(fractions, equivalent)
    data = ExplainQuestionData(
        ExplainKind.PAIR, fractions, pictures, None, None, None, None, offered(), right
    )
    return _explained(data, right, wrong, choices)


def point_question(
    fractions: Pair, letter: str, denominators: Sequence[int], choices: bool
) -> ExplainQuestion:
    """
    Return a question showing a point lettered ``letter`` at the first of ``fractions``, on a
    number line in its parts: which two fractions can it represent, and why? As multiple choice,
    the wrong choices pair the point's fraction with one keeping its top number ("both are 3
    parts from 0"), with one part off ("both have 6 equal parts"), and the equivalent with the
    point one part off ("both are the same distance from 0").
    """
    shown, other = fractions
    style = shown.style
    picture = FractionLine(shown.denominator, points=(LinePoint(shown.numerator, letter),))
    right = PointChoice((shown, other), Reason.SAME_AMOUNT)
    tops = fractions_from(same_top(shown, denominators), style, besides=(shown.value,))
    top = tops[0] if tops else UnreducedFraction(shown.numerator, shown.denominator + 1, style)
    near = fractions_from(one_off(shown), style, besides=(shown.value,))[0]
    wrong = (
        PointChoice((shown, top), Reason.SAME_SHADED),
        PointChoice(_ordered_by_top(near, shown), Reason.SAME_PARTS),
        PointChoice((near, other), Reason.SAME_AMOUNT),
    )
    reasons = [Reason.SAME_AMOUNT, Reason.SAME_PARTS, Reason.SAME_SHADED]
    random.shuffle(reasons)
    data = ExplainQuestionData(
        ExplainKind.POINT, fractions, (picture,), None, None, None, None, tuple(reasons), right
    )
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((right,), wrong))


def _ordered_by_top(first: UnreducedFraction, second: UnreducedFraction) -> Pair:
    """Return two fractions of one denominator, the greater top number first."""
    return (first, second) if first.numerator >= second.numerator else (second, first)


def same_size_question(
    same: bool,
    reps: Sequence[Representation],
    denominators: Sequence[int],
    style: FractionStyle,
    choices: bool,
) -> ExplainQuestion:
    """
    Return a question showing two wholes drawn to scale, each with a fraction shaded: is the
    same amount shaded? Rectangles of equal squares come with Strips or Grids among ``reps``,
    a hexagon of 6 triangles and a piece of one with Other shapes, evenly when both are ticked.

    With ``same``, the same amount is shaded, in two ways, evenly: the same fraction of wholes
    the same size (the same rectangle turned, or another shape with as many squares), or as many
    squares or triangles of wholes of different sizes, whose fractions aren't equivalent (1/6 of
    a hexagon and 1/4 of a piece of 4 triangles). Else equivalent fractions of wholes of
    different sizes. A fraction of a rectangle has a denominator of 2, 3 or 4, one among
    ``denominators`` if any is.
    """
    drawings = []
    if any(rep in reps for rep in (Representation.STRIP, Representation.GRID)):
        drawings.append("squares")
    if Representation.OTHER_SHAPE in reps:
        drawings.append("hexagon")
    same_whole = same and "squares" in drawings and random.random() < 0.5
    drawing = "squares" if same_whole else random.choice(drawings)
    if drawing == "hexagon":
        pictures = _hexagon_pair(same)
    elif same and not same_whole:
        first_size, second_size = random.choice(DIFFERENT_SIZES)
        least = min(columns * rows for columns, rows in (first_size, second_size))
        count = random.randint(1, least - 1)
        pictures = (squares(*first_size, count), squares(*second_size, count))
    else:
        pictures = _rectangle_pair(same, denominators)
    if random.random() < 0.5:
        pictures = (pictures[1], pictures[0])
    fractions = (
        styled(shaded_fraction(pictures[0]), style),
        styled(shaded_fraction(pictures[1]), style),
    )
    if same_whole:
        right = SizeChoice(True, SizeReason.SAME_SIZE)
        wrong = (
            SizeChoice(True, SizeReason.SAME_FRACTION),
            SizeChoice(False, SizeReason.LOOK_DIFFERENT),
            SizeChoice(False, SizeReason.DIFFERENT_SIZES),
        )
    elif same:
        right = SizeChoice(True, SizeReason.SAME_AMOUNT)
        wrong = (
            SizeChoice(True, SizeReason.SAME_FRACTION),
            SizeChoice(False, SizeReason.NOT_EQUIVALENT),
            SizeChoice(False, SizeReason.MORE_PARTS),
        )
    else:
        right = SizeChoice(False, SizeReason.DIFFERENT_SIZES)
        wrong = (
            SizeChoice(True, SizeReason.SAME_FRACTION),
            SizeChoice(True, SizeReason.SAME_SIZE),
            SizeChoice(False, SizeReason.MORE_PARTS),
        )
    data = ExplainQuestionData(
        ExplainKind.SAME_SIZE, fractions, pictures, None, None, None, None, (), right
    )
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((right,), wrong))


def _rectangle_pair(same: bool, denominators: Sequence[int]) -> tuple[AreaModel, AreaModel]:
    """Return two rectangles of equal squares with the same fraction shaded: the same size,
    turned or reshaped, with ``same``, else different sizes. The fraction's denominator is one
    of 2, 3 and 4 that's among ``denominators``, if any."""
    bottoms = [each for each in (2, 3, 4) if each in denominators] or [2, 4]
    sizes = sizes_for(same, bottoms) or sizes_for(same, [2])
    first_size, second_size = random.choice(sizes)
    fitting = [
        bottom
        for bottom in bottoms
        if all((columns * rows) % bottom == 0 for columns, rows in (first_size, second_size))
    ] or [2]
    bottom = random.choice(fitting)
    value = UnreducedFraction(
        random.choice([top for top in range(1, bottom) if gcd(top, bottom) == 1]), bottom
    )
    return to_scale(*first_size, value), to_scale(*second_size, value)


def _hexagon_pair(same: bool) -> tuple[AreaModel, AreaModel]:
    """
    Return a hexagon of 6 triangles and a piece of one, of 2, 3 or 4 triangles, at the whole's
    size: with ``same``, as many triangles shaded in each, so the same amount but fractions that
    aren't equivalent (1/6 and 1/4); else equivalent fractions, so different amounts (3/6 and
    2/4).
    """
    if same:
        kept, count = random.choice([(kept, count) for kept in PIECES for count in range(1, kept)])
        return hexagon(count), hexagon(count, kept)
    kept, count = random.choice(
        [
            (kept, count)
            for kept in PIECES
            for count in range(1, kept)
            if (TRIANGLES * count) % kept == 0
        ]
    )
    return hexagon(TRIANGLES * count // kept), hexagon(count, kept)


def story_ways(reps: Sequence[Representation], pair: Pair) -> list[tuple[int, Story, bool]]:
    """Return the stories that can tell ``pair``, as (position in its bank, story, distance):
    wholes whose representation is ticked and shows both, and distances when number lines are
    ticked and show both."""
    parts = [each.denominator for each in pair]
    found: list[tuple[int, Story, bool]] = [
        (index, story, False)
        for index, story in enumerate(WHOLE_STORIES)
        if story.representation is not None
        and story.representation in reps
        and can_show(story.representation, parts)
    ]
    if Representation.LINE in reps and can_show(Representation.LINE, parts):
        found += [(index, story, True) for index, story in enumerate(DISTANCE_STORIES)]
    return found


def story_question(
    fractions: Pair,
    equivalent: bool,
    way: tuple[int, Story, bool],
    names: tuple[str, str],
    claim: Claim | None,
    choices: bool,
) -> ExplainQuestion:
    """
    Return a story of ``names`` with ``fractions`` of wholes the same size, or distances, told as
    ``way``, drawn as its wholes or two number lines, asking whether they're the same, or with
    ``claim``, whether the second person's claim is right.
    """
    index, story, distance = way
    unit = random.choice(story.units) if distance else None
    if distance:
        pictures = show(Representation.LINE, fractions, unit=unit)
    else:
        assert story.representation is not None
        pictures = show(story.representation, fractions, look=story.look)
    right, wrong = statements(fractions, equivalent)
    kind = ExplainKind.STORY if claim is None else ExplainKind.CLAIM
    data = ExplainQuestionData(
        kind, fractions, pictures, index, names, unit, claim, offered(), right
    )
    return _explained(data, right, wrong, choices)


def _explained(
    data: ExplainQuestionData, right: Statement, wrong: tuple[Statement, ...], choices: bool
) -> ExplainQuestion:
    """Return an explain question, written or with its statements to choose from."""
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((right,), wrong))


def claims_for(equivalent: bool) -> list[Claim]:
    """Return the claims a person can make about two fractions, ``equivalent`` or not: the right
    one, and the usual mistake."""
    if equivalent:
        return [Claim.SAME, Claim.MORE_TOP]
    return [Claim.DIFFERENT, Claim.SAME_TOP]


def _bottom(fraction: UnreducedFraction) -> int:
    """Return a fraction's denominator, to sort by."""
    return fraction.denominator
