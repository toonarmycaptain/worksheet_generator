"""Question data, the ways a student responds, and questions pairing the two."""

import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

BLANK = "\N{WHITE SQUARE}"  # in a question's text, where an empty square is drawn to write in
CIRCLE = "\N{WHITE CIRCLE}"  # in a question's text, where an empty circle is drawn to write in
# A last choice: right when every other choice is, or when none is
ALL_OF_THESE, NONE_OF_THESE = "All of these", "None of these"
EVERY_SHARE = 0.1  # of multiple-choice questions, those ending in "All of these" or "None of these"
EVERY_RIGHT_SHARE = 0.5  # of those, the ones it answers


class QuestionData[Answer]:
    """
    Base class for question data.

    Each question type subclasses it with a frozen dataclass that defines the question and its
    correct answer, which is determined by the question itself. ``Answer`` is the answer's type:
    ``int`` for an arithmetic question, or a tuple of counts for a question with several blanks.
    Type-agnostic code, such as ``Question``, depends only on the attributes declared here.

    Deliberately not a dataclass: dataclass inheritance would place ``answer`` first in every
    subclass's fields, and so first among its ``__init__`` parameters. A bare annotation
    declares the attribute without creating a field, leaving each subclass to position it.
    """

    answer: Answer


@dataclass(frozen=True)
class FreeResponse:
    """The student writes the answer, which is the question data's ``answer``."""


@dataclass(frozen=True)
class MultipleChoice[Option]:
    """
    The student chooses from ``options``. ``correct_indexes`` holds the positions of the correct
    options, so a question can have several.

    An option's type is independent of the answer's. It is a number for an arithmetic question,
    but it can be a diagram, such as a number line, which is correct without being equal to the
    answer. So the correct options are stored rather than found by comparison with the answer.
    """

    options: tuple[Option, ...]
    correct_indexes: frozenset[int]


def multiple_choice[Option](
    correct_options: tuple[Option, ...], wrong_options: tuple[Option, ...]
) -> MultipleChoice[Option]:
    """Shuffle the correct and wrong options together, recording where the correct ones land."""
    tagged = [(option, True) for option in correct_options]
    tagged += [(option, False) for option in wrong_options]
    random.shuffle(tagged)
    return MultipleChoice(
        options=tuple(option for option, _ in tagged),
        correct_indexes=frozenset(index for index, (_, correct) in enumerate(tagged) if correct),
    )


def with_every[Option](
    right: Option,
    wrong: Sequence[Option],
    more_right: Sequence[Option] = (),
    last: tuple[str, str] = (ALL_OF_THESE, NONE_OF_THESE),
    kept: Sequence[Option] = (),
    beside_all: Sequence[Option] = (),
) -> MultipleChoice[Option | str]:
    """
    Return ``right`` and ``wrong`` as choices, shuffled. ``EVERY_SHARE`` of the time, as many
    choices as ``wrong`` holds come first and a last one follows: the second of ``last``, "None
    of these", or with enough more right choices in ``more_right``, half the time the first,
    "All of these". The last answers the question ``EVERY_RIGHT_SHARE`` of the time, all of
    ``wrong`` before "None of these", or ``right`` and the first of ``more_right`` before "All of
    these"; otherwise ``right`` is the only right choice, beside all of ``wrong`` but one, drawn
    at random but for ``kept``, fewer of ``wrong`` than that, which always stay: a wrong choice
    that stops a shortcut, such as a table sharing a row with the answer's. So a question has as
    many choices either way. With fewer than two in ``wrong`` there is no last choice, since it
    would stand beside one choice or none.

    Beside a wrong "All of these", the wrong choices are drawn from ``beside_all`` instead, when
    it holds enough: wrong choices that look like ``more_right``, which ``wrong`` need not hold,
    so that how the choices look doesn't say whether "All of these" is right.
    """
    if len(wrong) < 2 or random.random() >= EVERY_SHARE:
        return multiple_choice((right,), tuple(wrong))
    others = len(wrong) - 1  # the choices beside the right one when the last is wrong
    all_last = len(more_right) >= others and random.random() < 0.5
    every = last[0] if all_last else last[1]
    if random.random() < EVERY_RIGHT_SHARE:
        shown = [right, *more_right[:others]] if all_last else list(wrong)
        random.shuffle(shown)
        return MultipleChoice((*shown, every), frozenset({len(shown)}))
    if all_last and len(beside_all) >= others:
        beside = tuple(random.sample(beside_all, others))
    else:
        left = [option for option in wrong if option not in kept]
        beside = (*kept, *random.sample(left, others - len(kept)))
    shuffled = multiple_choice((right,), beside)
    return MultipleChoice((*shuffled.options, every), shuffled.correct_indexes)


@dataclass(frozen=True)
class Question[Data: QuestionData[Any], Response]:
    """
    A question's data paired with the way the student responds to it, such as ``FreeResponse``
    or ``MultipleChoice``.

    The response is not part of the data because it is a presentation choice: the same data can
    be multiple choice with different wrong answers, or free response.

    Generic such that ``data``'s type comes from whatever ``QuestionData`` subclass the
    ``Question`` is composed with, and ``response``'s type from the response it is given.
    """

    data: Data
    response: Response
