"""
Data for odd and even questions: pictures of objects to count and pair, base-ten blocks, rows and
lists of numbers, statements about a number, a missing digit, and stories about pairing up.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.drawn_objects import DrawnObject
from core.odd_even.contexts import NumberedStory, PairStory
from core.question import FreeResponse, MultipleChoice, Question, QuestionData


class QuestionType(StrEnum):
    """
    A kind of question on an odd and even sheet. Values are stable identifiers for the API and
    storage.
    """

    PAIR_UP = "pair_up"  # a loose group of objects to loop in pairs, count, and call even or odd
    IN_PAIRS = "in_pairs"  # objects in two rows to count and call even or odd
    DRAW = "draw"  # draw a number of objects in pairs, and say whether it is even or odd
    BLOCKS = "blocks"  # a number shown as base-ten blocks to write and call even or odd
    WHICH_PICTURE = "which_picture"  # which of four pictures shows an even, or odd, count
    ROW = "row"  # a row of numbers, each to circle even or odd under
    STATEMENT = "statement"  # whether a number is even or odd, and why
    WHICH_NUMBER = "which_number"  # which numbers are even, or odd
    WHICH_LIST = "which_list"  # which numbers on objects in a picture are even, or odd
    MISSING_DIGIT = "missing_digit"  # a ones digit that makes a number even, or odd
    STORY = "story"  # whether a group in a story pairs up with none left over


class Parity(StrEnum):
    """Whether a whole number is even or odd. Values are stable identifiers, and the words."""

    EVEN = "even"
    ODD = "odd"


def parity(number: int) -> Parity:
    """Return whether ``number`` is even or odd; 0 is even."""
    return Parity.ODD if number % 2 else Parity.EVEN


class Wording(StrEnum):
    """How a statement words its fact. Values are stable identifiers."""

    PARITY = "parity"  # "the digit in the ones place is odd", for a digit only
    DIVISIBLE = "divisible"  # "is divisible by 2", "is not divisible by 2"
    DIVIDED = "divided"  # "can be divided by 2 evenly", "cannot be divided by 2 evenly"


@dataclass(frozen=True)
class Statement:
    """
    A claim that a number is ``says``, even or odd, with a reason: "It is odd because it is not
    divisible by 2."

    The reason is about the digit in ``place``, 0 for the ones place, 1 for the tens and so on,
    or with ``place`` ``None``, the number itself. It says whether that is divisible by
    ``divisor``: ``divisible``. A digit's reason is only ever about 2, worded with ``Wording``'s
    ``PARITY`` or ``DIVISIBLE``; the number's never with ``PARITY``.
    """

    says: Parity
    place: int | None
    divisor: int
    divisible: bool
    wording: Wording


@dataclass(frozen=True)
class ParityAnswer:
    """An answer to a pairs story: yes or no, ``yes``, because the number is ``parity``."""

    yes: bool
    parity: Parity


@dataclass(frozen=True)
class PairsAnswer:
    """
    An answer to a pairs story: yes or no, ``yes``, as the group makes ``pairs`` pairs with
    ``left_over`` left over.
    """

    yes: bool
    pairs: int
    left_over: int


@dataclass(frozen=True)
class CountPictureQuestionData(QuestionData[tuple[int, Parity]]):
    """
    A picture of ``count`` objects of one ``kind``, loose to loop in pairs, or with ``paired``,
    in two rows, so an odd count has one left over. The student writes the count and circles
    even or odd: ``answer``.
    """

    kind: DrawnObject
    count: int
    paired: bool
    answer: tuple[int, Parity]


@dataclass(frozen=True)
class DrawQuestionData(QuestionData[Parity]):
    """Asks the student to draw ``count`` objects of ``kind`` in pairs, and say whether
    ``count`` is even or odd: ``answer``."""

    kind: DrawnObject
    count: int
    answer: Parity


@dataclass(frozen=True)
class BlocksQuestionData(QuestionData[tuple[int, Parity]]):
    """``number`` shown as base-ten blocks; the student writes it and circles even or odd:
    ``answer``."""

    number: int
    answer: tuple[int, Parity]


@dataclass(frozen=True)
class WhichPictureQuestionData(QuestionData[tuple[int, ...]]):
    """
    Pictures of ``counts`` objects of one ``kind``, each loose or with ``paired``, in two rows.
    The student finds those showing an ``asked`` count, even or odd: ``answer`` holds their
    positions in ``counts``, ascending. A multiple-choice question's options are ``counts``, in
    that order, with exactly one right.
    """

    kind: DrawnObject
    counts: tuple[int, ...]
    paired: bool
    asked: Parity
    answer: tuple[int, ...]


@dataclass(frozen=True)
class RowQuestionData(QuestionData[tuple[Parity, ...]]):
    """A row of ``numbers``, the student circling even or odd under each: ``answer``, in
    order."""

    numbers: tuple[int, ...]
    answer: tuple[Parity, ...]


@dataclass(frozen=True)
class StatementQuestionData(QuestionData[Parity]):
    """
    Asks whether ``number`` is even or odd, ``answer``, and how the student knows. A
    multiple-choice question's options are ``Statement``s, exactly one of them true.
    """

    number: int
    answer: Parity


@dataclass(frozen=True)
class WhichNumberQuestionData(QuestionData[tuple[int, ...]]):
    """
    Asks which of ``numbers`` are ``asked``, even or odd: ``answer``, in the order of
    ``numbers``. A multiple-choice question's options are ``numbers``, in that order, with
    exactly one right.
    """

    numbers: tuple[int, ...]
    asked: Parity
    answer: tuple[int, ...]


@dataclass(frozen=True)
class WhichListQuestionData(QuestionData[tuple[int, ...]]):
    """
    A picture of objects with ``numbers`` on them, under ``story``, whose person is ``name``.
    The student finds the numbers that are ``asked``, even or odd: ``answer``, ascending. A
    multiple-choice question's options are lists of the numbers, each ascending.
    """

    story: NumberedStory
    name: str
    numbers: tuple[int, ...]
    asked: Parity
    answer: tuple[int, ...]


@dataclass(frozen=True)
class MissingDigitQuestionData(QuestionData[tuple[int, ...]]):
    """
    A number whose digits are ``prefix``'s and then a missing ones digit: the student finds a
    digit that makes it ``asked``, even or odd. ``answer`` holds every such digit, ascending. A
    multiple-choice question's options are digits, exactly one of them right.
    """

    prefix: int
    asked: Parity
    answer: tuple[int, ...]


@dataclass(frozen=True)
class StoryQuestionData(QuestionData[bool]):
    """
    A group of ``number`` in ``story``, whose person is ``name``, pairs up. The question asks
    whether every one has a partner, or with ``left_over``, whether any is left without one:
    ``answer``.
    """

    story: PairStory
    name: str
    number: int
    left_over: bool
    answer: bool


# Each kind of question as presented. Counting, drawing and a row are the same either way: the
# student writes a count, if any, and circles even or odd.
type CountPictureQuestion = Question[CountPictureQuestionData, FreeResponse]
type DrawQuestion = Question[DrawQuestionData, FreeResponse]
type BlocksQuestion = Question[BlocksQuestionData, FreeResponse]
type WhichPictureQuestion = Question[WhichPictureQuestionData, FreeResponse | MultipleChoice[int]]
type RowQuestion = Question[RowQuestionData, FreeResponse]
type StatementQuestion = Question[StatementQuestionData, FreeResponse | MultipleChoice[Statement]]
type WhichNumberQuestion = Question[WhichNumberQuestionData, FreeResponse | MultipleChoice[int]]
type WhichListQuestion = Question[
    WhichListQuestionData, FreeResponse | MultipleChoice[tuple[int, ...]]
]
type MissingDigitQuestion = Question[MissingDigitQuestionData, FreeResponse | MultipleChoice[int]]
type StoryQuestion = Question[
    StoryQuestionData,
    FreeResponse | MultipleChoice[ParityAnswer] | MultipleChoice[PairsAnswer],
]

# Any question on an odd and even sheet
type OddEvenQuestion = (
    CountPictureQuestion
    | DrawQuestion
    | BlocksQuestion
    | WhichPictureQuestion
    | RowQuestion
    | StatementQuestion
    | WhichNumberQuestion
    | WhichListQuestion
    | MissingDigitQuestion
    | StoryQuestion
)
