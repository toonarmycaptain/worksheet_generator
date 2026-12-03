"""
Random generation of groups questions: three rules, no two picking out the same figures, and a
figure that always fits the answer's groups' rules and never the others', known by its name or
shown; as multiple choice, a true statement about the groups it could be put into and false ones
about other figures, each claiming as many groups as an answer might, so a statement's count of
groups says nothing.

A figure known by its name is judged by ``named_fit``, one shown by ``holds``. A sheet picks a
shown subject and the figures beside it from its own pools, and passes them in.
"""

import random
from collections.abc import Mapping, Sequence
from functools import cache
from itertools import combinations

from core.figure_groups.data import GROUP_ANSWERS, GROUPS, GroupClaim, GroupsQuestionData
from core.figures.traits import Fit, Name, Shown, Trait, holds, named_fit
from core.names import NAMES
from core.question import MultipleChoice, multiple_choice

# A question's ``wording`` is drawn below this, a multiple of every count of wordings a question
# has, 2, so each wording comes up as often as the others
WORDINGS = 6
CHOICE_FIGURES = 4  # a multiple-choice question's statements, each about one figure
# The groups a false statement about a shown figure claims, by the count it has: one more, or
# with all three, one fewer
CLAIM_SIZE = {0: 1, 1: 2, 2: 3, 3: 2}
_FITS = {True: Fit.ALWAYS, False: Fit.NEVER, None: Fit.SOMETIMES}


def drawn_fit(trait: Trait, shown: Shown) -> Fit:
    """Return whether ``shown`` has ``trait``: always or never, or sometimes when ``holds`` says
    it could be argued either way."""
    return _FITS[holds(trait, shown)]


def fitted(fits: Sequence[Fit]) -> tuple[int, ...] | None:
    """Return the positions of the rules a figure always fits, as ``fits`` gives them, or
    ``None`` when it fits any only sometimes."""
    if Fit.SOMETIMES in fits:
        return None
    return tuple(index for index, each in enumerate(fits) if each is Fit.ALWAYS)


@cache
def rule_sets(rules: tuple[Trait, ...], names: tuple[Name, ...]) -> tuple[tuple[Trait, ...], ...]:
    """
    Return every set of ``GROUPS`` of ``rules`` in which no two pick out the same figures among
    those called ``names``, so no group is another's twin, as "has exactly 4 sides" and "is a
    quadrilateral" are, and no two name the same count of sides, one of them by its vertices.
    """

    def picks(rule: Trait) -> tuple[Fit, ...]:
        return tuple(named_fit(name, rule) for name in names)

    return tuple(
        chosen
        for chosen in combinations(rules, GROUPS)
        if len({picks(rule) for rule in chosen}) == GROUPS
    )


def subjects[Key](
    size: int,
    sets: Sequence[tuple[Trait, ...]],
    kinds: Sequence[tuple[Key, Mapping[Trait, Fit]]],
) -> tuple[tuple[Key, tuple[Trait, ...]], ...]:
    """Return every kind of figure a question with ``size`` groups for an answer can be about,
    with a set of rules from ``sets`` of which it always fits ``size`` and never the rest: each
    of ``kinds`` is a key, such as a name, with how it fits each rule."""
    return tuple(
        (key, chosen)
        for chosen in sets
        for key, fits in kinds
        if (found := fitted([fits[rule] for rule in chosen])) is not None and len(found) == size
    )


@cache
def named_subjects(
    size: int, rules: tuple[Trait, ...], names: tuple[Name, ...]
) -> tuple[tuple[Name, tuple[Trait, ...]], ...]:
    """Return every name of ``names`` a question with ``size`` groups for an answer can be
    about, with a set of ``rules`` as ``rule_sets`` gives them, of which every figure of that
    name has ``size`` and none the rest."""
    kinds = [(name, {rule: named_fit(name, rule) for rule in rules}) for name in names]
    return subjects(size, rule_sets(rules, names), kinds)


def question_about(
    groups: tuple[int, ...],
    rules: Sequence[Trait],
    fits: Sequence[Fit],
    subject: Name | int,
    figures: tuple[Shown, ...] = (),
) -> GroupsQuestionData:
    """
    Return a question about ``subject`` whose answer is ``groups``: ``rules`` placed so those
    ``fits`` says it always fits fall at ``groups``' positions, the rest elsewhere, each
    shuffled; a person and a wording at random. ``subject`` is a name, or the position among
    ``figures`` of the figure shown.
    """
    inside = [rule for rule, fit in zip(rules, fits, strict=True) if fit is Fit.ALWAYS]
    outside = [rule for rule, fit in zip(rules, fits, strict=True) if fit is not Fit.ALWAYS]
    random.shuffle(inside)
    random.shuffle(outside)
    placed = tuple(inside.pop() if index in groups else outside.pop() for index in range(GROUPS))
    person = random.choice(NAMES)
    return GroupsQuestionData(person, placed, subject, groups, figures, random.randrange(WORDINGS))


def subject_fits(data: GroupsQuestionData, subject: Name | int) -> tuple[Fit, ...]:
    """Return whether ``subject`` fits each of ``data``'s rules: a name as ``named_fit`` says,
    a shown figure, by its position, as ``drawn_fit`` does."""
    if isinstance(subject, int):
        return tuple(drawn_fit(rule, data.figures[subject]) for rule in data.rules)
    return tuple(named_fit(subject, rule) for rule in data.rules)


def claim_sizes() -> list[int]:
    """Return the counts of groups a question's false statements claim, one each, dealt as an
    answer's count is, one of ``GROUP_ANSWERS``, so all the groups only as often as answers."""
    return [len(random.choice(GROUP_ANSWERS)) for _ in range(CHOICE_FIGURES - 1)]


def claim_fits(fits: Sequence[Fit], size: int) -> bool:
    """Whether a false statement claiming ``size`` groups can be made of a figure fitting the
    rules as ``fits`` says, beyond argument on every rule: one group more or fewer than it has."""
    had = fits.count(Fit.ALWAYS)
    return Fit.SOMETIMES not in fits and size in (had - 1, had + 1)


def wrong_claim(
    data: GroupsQuestionData, subject: Name | int, size: int | None = None
) -> GroupClaim:
    """
    Return a false statement about the groups ``subject`` could be put into: the groups whose
    rules it always fits, with some it fits only sometimes, but wrong about one group whose rule
    it always or never fits, so it's false whichever figure of that name is pictured; claiming
    ``size`` groups when a group can be so chosen.

    Raises ``IndexError`` for a subject beyond argument on fewer than 2 rules, as the only one
    may be the only group claimed.
    """
    fits = subject_fits(data, subject)
    claimed = {
        index
        for index, each in enumerate(fits)
        if each is Fit.ALWAYS or (each is Fit.SOMETIMES and random.random() < 0.5)
    }
    flips = [
        index for index, each in enumerate(fits) if each is not Fit.SOMETIMES and claimed ^ {index}
    ]
    sized = [index for index in flips if len(claimed ^ {index}) == size]
    return GroupClaim(subject, tuple(sorted(claimed ^ {random.choice(sized or flips)})))


def groups_choices(data: GroupsQuestionData, names: Sequence[Name]) -> MultipleChoice[GroupClaim]:
    """
    Return statements for a question: the true one about its subject, and a false one about each
    other figure shown, claiming as many groups as ``CLAIM_SIZE`` gives for the count it has; or
    with none shown, about ``CHOICE_FIGURES - 1`` other names of ``names``, each beyond argument
    on 2 rules at least, so a false statement can be made of it, and each claiming a count of
    groups from ``claim_sizes``, a name that can claim it chosen where there is one. A sheet
    shows beside a shown subject figures picked so their counts give sizes ``claim_sizes`` dealt.
    """
    right = GroupClaim(data.subject, data.answer)
    if data.figures:
        others = [index for index in range(len(data.figures)) if index != data.subject]
        wrong = [
            wrong_claim(data, each, CLAIM_SIZE[subject_fits(data, each).count(Fit.ALWAYS)])
            for each in others
        ]
        return multiple_choice((right,), tuple(wrong))
    clear = [
        name
        for name in names
        if name is not data.subject
        and sum(each is not Fit.SOMETIMES for each in subject_fits(data, name)) >= 2
    ]
    random.shuffle(clear)
    claims: list[GroupClaim] = []
    for size in claim_sizes():
        left = [name for name in clear if name not in {each.subject for each in claims}]
        fitting = [name for name in left if claim_fits(subject_fits(data, name), size)]
        claims.append(wrong_claim(data, (fitting or left)[0], size))
    return multiple_choice((right,), tuple(claims))
