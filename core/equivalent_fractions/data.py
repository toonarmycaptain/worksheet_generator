"""
Data for equivalent fractions questions: showing a fraction equivalent to one given, finding the
two equivalent models of four, finding an equivalent fraction, the two fractions one picture
shows, and explaining whether two fractions are equivalent.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.fraction_models.area_models import FractionWall
from core.fraction_models.number_lines import LengthUnit
from core.fraction_models.pictures import Picture
from core.question import FreeResponse, MultipleChoice, Question, QuestionData
from core.written_numbers import UnreducedFraction

ALL_OF_THESE, NONE_OF_THESE = "All of these", "None of these"  # a last choice
ALL_OF_THEM, NONE_OF_THEM = "all of them", "none of them"  # the answers to "which of these are"


class QuestionType(StrEnum):
    """A kind of equivalent fractions question. Values are stable identifiers for the API and
    storage."""

    SHOW = "show"  # shade, mark or choose a picture of a fraction equivalent to one given
    MODELS = "models"  # find the two equivalent models of four
    FIND = "find"  # find a fraction equivalent to one given
    TWO = "two"  # the two fractions one picture shows
    EXPLAIN = "explain"  # whether two fractions are equivalent, and why


class ShowForm(StrEnum):
    """How a show question is asked. Values are stable identifiers for the API and storage."""

    CUT = "cut"  # written: the whole comes cut into the answer's parts, to shade or mark
    NAMED = "named"  # written: divide the whole into the parts named, then shade or mark
    OPEN = "open"  # written: divide the whole into any other number of parts, then shade
    CHOOSE = "choose"  # multiple choice, or a tiles bank: choose the picture


class FindForm(StrEnum):
    """How a find question is asked. Values are stable identifiers for the API and storage."""

    BOX = "box"  # written, or on tiles: 2/4 = □/8, or 2/4 = 4/□
    WHICH = "which"  # multiple choice: which fraction is equivalent
    LIST = "list"  # multiple choice: which list shows only equivalent fractions
    EVERY = "every"  # circle every equivalent fraction, or choose with "All" or "None of these"


class TwoForm(StrEnum):
    """How a two fractions question is asked. Values are stable identifiers for the API and
    storage."""

    BLANKS = "blanks"  # written: "Point P shows ___/4 and ___/8."
    TOP = "top"  # written or on tiles: "Point P shows 1/4 and ___/8."
    BOTTOM = "bottom"  # written or on tiles: "Point P shows 1/4 and 2/___."
    ASK = "ask"  # written or on tiles: "What fraction in eighths can it also represent?"
    READ = "read"  # written or on tiles: "Write the fraction in eighths that point P shows."
    PAIRS = "pairs"  # multiple choice: which two fractions, the choices pairs
    SELECT = "select"  # multiple choice: choose the two fractions, of five
    EVERY = "every"  # multiple choice: which fraction, the last choice "All" or "None of these"


class ExplainKind(StrEnum):
    """What an explain question shows. Values are stable identifiers for the API and storage."""

    PAIR = "pair"  # two pictures, a fraction each
    POINT = "point"  # one point on a number line, which two fractions can name
    SAME_SIZE = "same_size"  # two shaded wholes drawn to scale: is the same amount shaded?
    STORY = "story"  # two people's fractions of the same size whole, or distances
    CLAIM = "claim"  # a story, and a person's claim about it


class Reason(StrEnum):
    """
    A reason a statement about two fractions gives, true or not. Pictured, it's about the
    models or the points; in a story, about the fractions. Values are stable identifiers for the
    API and storage.
    """

    SAME_AMOUNT = "same_amount"  # the same amount of each whole, or the same distance from 0
    DIFFERENT_AMOUNT = "different_amount"  # different amounts, or different distances from 0
    SHADED_COUNTS = "shaded_counts"  # "A has 3 parts shaded and B has 6", read as different
    PART_COUNTS = "part_counts"  # "A has 4 parts and B has 8", read as different
    SAME_SHADED = "same_shaded"  # "both have 3 parts shaded", read as the same
    SAME_SIDE = "same_side"  # "both are closer to 1 than to 0": true, but no reason
    MORE_SHADED = "more_shaded"  # "B has more parts shaded": true, but no reason
    SAME_PARTS = "same_parts"  # "both have 6 equal parts", for two fractions of one point


class SizeReason(StrEnum):
    """A reason a statement about two wholes drawn to scale gives, true or not. Values are stable
    identifiers for the API and storage."""

    SAME_SIZE = "same_size"  # the shapes are the same size, each with the same fraction shaded
    DIFFERENT_SIZES = "different_sizes"  # the shapes are different sizes, so the shading is too
    SAME_AMOUNT = "same_amount"  # the shaded parts are the same size, the fractions not equivalent
    SAME_FRACTION = "same_fraction"  # both show 1/2: true, but no reason
    NOT_EQUIVALENT = "not_equivalent"  # the fractions aren't equivalent, so the amounts differ
    LOOK_DIFFERENT = "look_different"  # the shapes look different
    MORE_PARTS = "more_parts"  # one has more parts, so its fraction is greater


class Claim(StrEnum):
    """What a person claims about two fractions in a story. Values are stable identifiers for the
    API and storage."""

    SAME = "same"  # the same amount, because the fractions are equivalent: right when they are
    MORE_TOP = "more_top"  # the claimant has more, because their numerator is bigger
    SAME_TOP = "same_top"  # the same amount, because the numerators are the same
    DIFFERENT = "different"  # not the same, because the fractions aren't equivalent


@dataclass(frozen=True)
class Statement:
    """A statement that two fractions are ``equivalent`` or not, with ``reason``, true or
    not: "They are equivalent, because the points are the same distance from 0"."""

    equivalent: bool
    reason: Reason


@dataclass(frozen=True)
class PointChoice:
    """Two fractions a point can name, with ``reason``, true or not: "3/6 and 1/2, because both
    are halfway between 0 and 1"."""

    fractions: tuple[UnreducedFraction, UnreducedFraction]
    reason: Reason


@dataclass(frozen=True)
class SizeChoice:
    """A statement that two wholes drawn to scale have the ``same`` amount shaded or not, with
    ``reason``, true or not."""

    same: bool
    reason: SizeReason


@dataclass(frozen=True)
class ShowQuestionData(QuestionData[UnreducedFraction]):
    """
    Asks for a picture of a fraction equivalent to ``given``, which is written, or shown as
    ``given_picture``. Asked in ``form``: the student shades or marks ``blank``, which comes cut
    into ``answer``'s parts or is to be divided, or chooses a picture; ``answer`` is the fraction
    the right picture shows. Divided freely, ``answer`` is one way, and ``others`` the other ways
    with up to 12 parts. ``picture`` is the right picture to choose, as multiple choice, or the
    one a tiles bank shows.
    """

    given: UnreducedFraction
    given_picture: Picture | None
    form: ShowForm
    blank: Picture | None
    picture: Picture | None
    others: tuple[UnreducedFraction, ...]
    answer: UnreducedFraction


@dataclass(frozen=True)
class ModelsQuestionData(QuestionData[tuple[int, int]]):
    """
    Shows ``fractions``, four, as ``pictures`` lettered W, X, Y and Z, or written alone with no
    pictures. Two of them are equivalent, at the positions ``answer``. Written, the student
    circles them; as multiple choice, the choices are pairs of positions.
    """

    fractions: tuple[UnreducedFraction, ...]
    pictures: tuple[Picture, ...]
    answer: tuple[int, int]


@dataclass(frozen=True)
class FindQuestionData(QuestionData[tuple[UnreducedFraction, ...]]):
    """
    Asks for a fraction equivalent to ``given``, in ``form``:

    - a box to fill: ``answer`` is the fraction, with its numerator missing, or with
      ``missing_numerator`` false, its denominator;
    - which fraction is equivalent: ``answer`` is the right choice;
    - which list holds only equivalent fractions: ``answer`` is the right list;
    - every one of ``fractions`` that's equivalent: ``answer`` is those, in order, perhaps none.

    ``pictures`` show ``given`` and a whole or a line divided into the answer's parts, one above
    the other, or with the denominator missing, ``given`` alone; or ``wall`` is shown, or
    neither.
    """

    given: UnreducedFraction
    form: FindForm
    missing_numerator: bool
    fractions: tuple[UnreducedFraction, ...]
    pictures: tuple[Picture, ...]
    wall: FractionWall | None
    answer: tuple[UnreducedFraction, ...]


@dataclass(frozen=True)
class TwoQuestionData(QuestionData[tuple[UnreducedFraction, UnreducedFraction]]):
    """
    Shows ``picture``, a point on a number line lettered ``letter``, or a whole or a group
    shaded, and asks for two fractions it shows: ``answer``, the fraction its parts show, then
    one equivalent to it in other parts, the larger parts its shading makes when it's a whole or
    a group. Asked in ``form``; a one-blank form gives the first and asks for the second.
    """

    picture: Picture
    letter: str | None
    form: TwoForm
    answer: tuple[UnreducedFraction, UnreducedFraction]


@dataclass(frozen=True)
class ExplainQuestionData(QuestionData[Statement | PointChoice | SizeChoice]):
    """
    Asks whether ``fractions`` are equivalent, and why, showing ``kind``:

    - two ``pictures``, a fraction each, the same shape and size; or for same-size wholes, two
      drawn to scale, rectangles of equal squares, or a hexagon of 6 triangles and a piece of
      one, which keeps the whole's size;
    - one point, on ``pictures``' one number line, at the first fraction;
    - a story, of ``names`` with a whole the same size or a distance in ``unit``, the bank's
      ``story`` of its kind, with the person ``claim`` claiming something about them, or no
      claim.

    ``answer`` is the right statement: whether they're equivalent, the two fractions for one
    point, or whether the same amount is shaded, with the right reason. Written, the student
    circles one of ``offered``, the reasons in the order shown; same-size wholes offer none.
    """

    kind: ExplainKind
    fractions: tuple[UnreducedFraction, UnreducedFraction]
    pictures: tuple[Picture, ...]
    story: int | None
    names: tuple[str, str] | None
    unit: LengthUnit | None
    claim: Claim | None
    offered: tuple[Reason, ...]
    answer: Statement | PointChoice | SizeChoice


# Each kind of question as presented. A show question's choices are pictures; a models
# question's pairs of positions; a find question's fractions, lists, or fractions and a word; a
# two fractions question's pairs, fractions, or fractions and a word; an explain question's
# statements.
type ShowQuestion = Question[ShowQuestionData, FreeResponse | MultipleChoice[Picture]]
type ModelsQuestion = Question[ModelsQuestionData, FreeResponse | MultipleChoice[tuple[int, int]]]
type FindQuestion = Question[
    FindQuestionData,
    FreeResponse
    | MultipleChoice[UnreducedFraction | str]
    | MultipleChoice[tuple[UnreducedFraction, ...]],
]
type TwoQuestion = Question[
    TwoQuestionData,
    FreeResponse
    | MultipleChoice[tuple[UnreducedFraction, UnreducedFraction]]
    | MultipleChoice[UnreducedFraction | str],
]
type ExplainQuestion = Question[
    ExplainQuestionData,
    FreeResponse
    | MultipleChoice[Statement]
    | MultipleChoice[PointChoice]
    | MultipleChoice[SizeChoice],
]

type EquivalentFractionsQuestionData = (
    ShowQuestionData | ModelsQuestionData | FindQuestionData | TwoQuestionData | ExplainQuestionData
)
# Any question on an equivalent fractions sheet
type EquivalentFractionsQuestion = (
    ShowQuestion | ModelsQuestion | FindQuestion | TwoQuestion | ExplainQuestion
)
