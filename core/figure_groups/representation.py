"""
Everything a groups question shows: its story and what it asks, the table of groups with their
rules, statements about the groups figures could be put into, the figures' labels, and its
answer, written, as a choice, or on a tile.
"""

from collections.abc import Sequence

from core.figure_groups.data import GROUPS, GroupClaim, GroupsQuestionData
from core.figures.real_objects import ShownObject
from core.figures.trait_words import rule_words
from core.figures.traits import Name, Trait

GROUPS_HEADINGS = ("Group", "Attribute")
FIGURE_LETTERS = ("W", "X", "Y", "Z")  # under a multiple-choice question's figures

_STORY = (
    "{person} put figures into groups based on certain attributes. Sometimes {person} put "
    "figures into more than one group.",
    "{person} sorted figures into groups by their attributes. Some figures went into more "
    "than one group.",
)
_CHOICES = ("Which statement is true?", "Which statement about the groups is true?")
_SHOWN_CHOICES = (
    "Which statement about the {things} is true?",
    "Which statement about the {things} shown is true?",
)
_WRITTEN = (
    "Write the number of every group {subject} could be put into.",
    "Which groups could {subject} be put into? Write the number of each one.",
)
_CONGRUENT_RULES = ("Has all sides congruent", "Has all sides of equal length")


def groups_question_text(data: GroupsQuestionData, choices: bool) -> str:
    """Return a groups question, worded for lettered choices with ``choices``: its story, then
    what it asks, of objects when the figures shown are objects."""
    story = _STORY[data.wording % len(_STORY)].format(person=data.person)
    thing = "object" if shows_objects(data) else "figure"
    if choices:
        wordings = _SHOWN_CHOICES if data.figures else _CHOICES
        return f"{story} {wordings[data.wording % len(wordings)].format(things=f'{thing}s')}"
    subject = _a(data.subject) if not isinstance(data.subject, int) else f"this {thing}"
    asked = _WRITTEN[data.wording % len(_WRITTEN)].format(subject=subject)
    return f"{story} {asked}"


def groups_table(data: GroupsQuestionData) -> tuple[str, tuple[tuple[str, str], ...]]:
    """Return a groups question's table: its title, and each group's number and rule, said of
    objects when the figures shown are objects."""
    rows = tuple(
        (str(index + 1), rule_text(rule, data.wording, shows_objects(data)))
        for index, rule in enumerate(data.rules)
    )
    return f"{data.person}'s Figures", rows


def shows_objects(data: GroupsQuestionData) -> bool:
    """Return whether a groups question's figures shown are real objects."""
    return bool(data.figures) and all(isinstance(each, ShownObject) for each in data.figures)


def rule_text(rule: Trait, wording: int = 0, objects: bool = False) -> str:
    """Return a rule as a groups table gives it, "Has exactly 4 sides", its congruent sides
    worded by ``wording``; with ``objects``, said of an object, "Is shaped like a prism"."""
    if rule is Trait.EQUAL_SIDES:
        return _CONGRUENT_RULES[wording % len(_CONGRUENT_RULES)]
    text = rule_words(rule, objects=objects)
    return text[0].upper() + text[1:]


def groups_labels(data: GroupsQuestionData) -> tuple[str, ...]:
    """Return the labels under a question's figures, "Figure W" to "Figure Z", when it shows
    more than one; else none."""
    if len(data.figures) < 2:
        return ()
    return tuple(f"Figure {letter}" for letter in FIGURE_LETTERS[: len(data.figures)])


def claim_text(claim: GroupClaim, names: Sequence[str] = ()) -> str:
    """Return a statement about the groups a figure could be put into: "A square could be put
    into all the groups.", "Figure X could be put into Groups 1 and 3 only."; a shown figure
    called by its place in ``names`` when given, "The can could be put into Group 2 only."."""
    if isinstance(claim.subject, int) and names:
        subject = f"The {names[claim.subject]}"
    elif isinstance(claim.subject, int):
        subject = f"Figure {FIGURE_LETTERS[claim.subject]}"
    else:
        subject = _a(claim.subject).capitalize()
    if len(claim.groups) == GROUPS:
        return f"{subject} could be put into all the groups."
    return f"{subject} could be put into {groups_list(claim.groups)} only."


def groups_solution(data: GroupsQuestionData, choices: bool, names: Sequence[str] = ()) -> str:
    """Return a groups question's answer: the true statement with ``choices``, its shown
    figures called by ``names`` when given, else its groups, as a tile gives them too."""
    if choices:
        return claim_text(GroupClaim(data.subject, data.answer), names)
    return groups_list(data.answer)


def groups_list(groups: Sequence[int]) -> str:
    """Return groups by their numbers: "Group 2", "Groups 1 and 3", or "Groups 1, 2, and 3"."""
    numbers = [str(index + 1) for index in groups]
    if len(numbers) == 1:
        return f"Group {numbers[0]}"
    if len(numbers) == 2:
        return f"Groups {numbers[0]} and {numbers[1]}"
    return f"Groups {', '.join(numbers[:-1])}, and {numbers[-1]}"


def _a(name: Name) -> str:
    """Return a name with "a" or "an" before it: "a square", "an octagonal prism"."""
    return f"an {name.value}" if name.value[0] in "aeiou" else f"a {name.value}"
