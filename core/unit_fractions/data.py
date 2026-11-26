"""
Data for unit fractions questions: what fraction one equal part is, whether a claim about one
shaded part is right, which statement about models or people's pieces is true, sums of unit
fractions, and equal shares of two identical figures cut different ways.
"""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import AreaModel
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice, Question, QuestionData
from core.written_numbers import FractionStyle, UnreducedFraction

# A last choice: right when every other choice is, or when none is. A compare question ends in
# "None of these", which is never right there.
ALL_OF_THESE, NONE_OF_THESE = "All of these", "None of these"
# A cannot question's last choices, said outright, since "None of these" would be a double
# negative there: right when none of the figures is the odd one, or when all of them are
ALL_CAN, NONE_CAN = "All of them can", "None of them can"

# A picture of one fraction: a whole cut into parts, or a group of objects, some of them shaded
type Picture = AreaModel | ObjectGroup


class QuestionType(StrEnum):
    """A kind of unit fractions question. Values are stable identifiers for the API and
    storage."""

    ONE_PART = "one_part"  # what fraction one of a whole's equal parts, or one of a group, is
    CLAIM = "claim"  # whether a person's claim about one shaded part is right, and why
    STATEMENT = "statement"  # which statement about two models, or people's pieces, is true
    SUM = "sum"  # a fraction as a sum of unit fractions, or a sum as a fraction
    EQUAL_SHARES = "equal_shares"  # equal parts of two identical figures cut different ways


class Representation(StrEnum):
    """The pictures a question's fractions are shown with. Values are stable identifiers for the
    API and storage."""

    STRIP = "strip"
    GRID = "grid"  # a rectangle cut into rows and columns
    CIRCLE = "circle"  # cut from its centre, or across
    OTHER_SHAPE = "other_shape"  # see ``core.fraction_models.splits``
    GROUP = "group"  # of objects
    NONE = "none"  # the fractions alone, or a story


class OnePartForm(StrEnum):
    """How a one part question is asked. Values are stable identifiers for the API and
    storage."""

    SHADED = "shaded"  # one part, or one object, is shaded: what fraction is shaded
    EACH = "each"  # the whole is cut into equal parts: what fraction is each part
    TOLD = "told"  # the number of equal parts is said: what fraction is one part
    DIVIDE = "divide"  # written: divide a figure, drawn uncut, so that each part is the fraction


@dataclass(frozen=True)
class OnePartQuestionData(QuestionData[UnreducedFraction]):
    """
    Shows ``picture``, a whole cut into equal parts or a group of objects, and asks in ``form``
    what fraction of it one part or one object is: ``answer``, 1 over its parts. Divide shows a
    figure uncut instead, and asks the student to divide it so that each part is ``answer``;
    ``ways`` are ways to, described for the answer key.
    """

    picture: Picture
    form: OnePartForm
    answer: UnreducedFraction
    ways: tuple[str, ...] = ()


class ClaimKind(StrEnum):
    """What a claim about one shaded part gets right or wrong. Values are stable identifiers for
    the API and storage."""

    RIGHT = "right"  # 1 of b equal parts shaded, claimed to be 1/b
    UNSHADED = "unshaded"  # 1 of b equal parts shaded, claimed to be 1/(b - 1): the unshaded
    # parts counted as the bottom number
    UNEQUAL = "unequal"  # 1 of b unequal parts shaded, claimed to be 1/b


class ClaimForm(StrEnum):
    """How a claim is worded. Values are stable identifiers for the API and storage."""

    MODEL = "model"  # the person draws the model, and claims it represents the fraction
    PART = "part"  # the person claims the shaded part represents the fraction of the whole
    SAYS = "says"  # the person says the fraction of the whole is shaded


class Reason(StrEnum):
    """A reason a statement about a claim gives, true or not. Values are stable identifiers for
    the API and storage."""

    EQUAL_PARTS = "equal_parts"  # 1 of the b equal parts is shaded
    UNEQUAL_PARTS = "unequal_parts"  # the parts are not all the same size
    UNSHADED = "unshaded"  # b - 1 parts are not shaded
    PART_COUNT = "part_count"  # there are b parts, and 1 is shaded


@dataclass(frozen=True)
class Verdict:
    """A statement that a claim is ``correct`` or not, because of ``reason``, true or not."""

    correct: bool
    reason: Reason


@dataclass(frozen=True)
class ClaimQuestionData(QuestionData[Verdict]):
    """
    Shows ``picture``, with 1 part or 1 object shaded, and ``name``'s claim, worded in ``form``,
    that it shows ``claim``, which ``kind`` says is right or wrong. ``answer`` is the right
    verdict and its reason. Written, the student circles correct or incorrect and one of
    ``offered``, the right reason and a wrong one, in the order shown.
    """

    picture: Picture
    name: str
    claim: UnreducedFraction
    kind: ClaimKind
    form: ClaimForm
    offered: tuple[Reason, Reason]
    answer: Verdict


class StatementForm(StrEnum):
    """What a statement question shows. Values are stable identifiers for the API and storage."""

    MODELS = "models"  # two models of the same whole, one cut into equal parts and one not
    PEOPLE = "people"  # three people's pieces of the same food, each cut a different way


class ModelClaim(StrEnum):
    """A statement about two models, each with 1 of the same number of parts shaded, one cut into
    equal parts and one not. Values are stable identifiers for the API and storage."""

    UNEQUAL_NOT = "unequal_not"  # the unequal model's part isn't 1/b: its parts differ (true)
    EQUAL_IS = "equal_is"  # the equal model's part is 1/b: its parts are equal (true)
    BOTH_SAME = "both_same"  # the shaded parts differ in size, but each is 1/b
    EQUAL_MISCOUNT = "equal_miscount"  # the equal model's part is 1/(b - 1)
    COUNT_ONLY = "count_only"  # the unequal model has b parts, so 1/b of it is shaded
    EQUAL_NOT = "equal_not"  # the equal model's part isn't 1/b: its parts differ


class PieceClaim(StrEnum):
    """A statement about the piece one person ate. Values are stable identifiers for the API and
    storage."""

    EQUAL = "equal"  # 1/n: 1 of n equal pieces (true)
    LEFT_OVER = "left_over"  # 1/(n - 1): 1 piece eaten and n - 1 left over
    FLIPPED = "flipped"  # (n - 1)/1: 1 piece eaten and n - 1 left over
    LARGEST = "largest"  # 1/k: the largest of k pieces, which aren't equal


@dataclass(frozen=True)
class Statement:
    """A statement ``claim`` about the model or the person at position ``subject``."""

    claim: ModelClaim | PieceClaim
    subject: int


@dataclass(frozen=True)
class StatementQuestionData(QuestionData[Statement]):
    """
    Shows ``pictures``, labelled ``labels``, each with 1 part shaded, and asks which statement
    about them is true: ``answer``, the one the question is built around; as multiple choice,
    the other choices may be true too, before "All of these". In ``form``:

    - two or three models of the same whole, the letters labelling them, cut into the same number
      of parts, at least one equal and one not;
    - three people's food drawn as ``look``, the people's names labelling them: two cut into
      equal pieces and one into unequal pieces, the largest eaten.

    Written, the student circles words in a sentence about each picture. Its fractions are
    written in ``style``.
    """

    form: StatementForm
    pictures: tuple[AreaModel, ...]
    labels: tuple[str, ...]
    look: DrawnObject | None
    style: FractionStyle
    answer: Statement


class SumForm(StrEnum):
    """How a sums question is asked. Values are stable identifiers for the API and storage."""

    PICTURE = "picture"  # a picture's shaded fraction, as a sum of unit fractions
    FRACTION = "fraction"  # a fraction, written, as a sum of unit fractions
    TOTAL = "total"  # a sum of unit fractions, as a fraction
    STORY = "story"  # a unit fraction each time, some number of times: the equation, or total


@dataclass(frozen=True)
class UnitSum:
    """``count`` terms of ``term`` added: 1/4 + 1/4 + 1/4. Wrong choices add other fractions."""

    term: UnreducedFraction
    count: int


@dataclass(frozen=True)
class Equation:
    """An addition equation: ``terms`` = ``total``, true or not."""

    terms: UnitSum
    total: UnreducedFraction


@dataclass(frozen=True)
class SumQuestionData(QuestionData[UnitSum | UnreducedFraction | Equation]):
    """
    Composes or decomposes ``fraction``, in ``form``:

    - shown as ``picture``, shaded, or written alone: ``answer`` is it as a sum of unit fractions;
    - written as a sum of unit fractions: ``answer`` is the fraction;
    - the bank's ``story`` about ``name``: ``answer`` is the addition equation of its unit
      fractions, or on a self-check tiles sheet, the fraction.
    """

    form: SumForm
    fraction: UnreducedFraction
    picture: Picture | None
    story: int | None
    name: str | None
    answer: UnitSum | UnreducedFraction | Equation


class SharesForm(StrEnum):
    """How an equal shares question is asked. Values are stable identifiers for the API and
    storage."""

    PAIR = "pair"  # multiple choice: which pair could be two identical figures, equally shaded
    DIVIDE = "divide"  # written: divide the second figure a different way, and shade as much
    PARTS = "parts"  # what fraction of its figure each part of two figures, cut differently, is
    STATEMENT = "statement"  # which statement about two figures' parts is true
    CANNOT = "cannot"  # which figure can't be another with the same fraction shaded
    COMPARE = "compare"  # how two figures' shaded parts compare


class PairFlaw(StrEnum):
    """How a pair of figures fails to be two identical figures with equal amounts shaded. Values
    are stable identifiers for the API and storage."""

    SIZES = "sizes"  # cut and shaded alike, but different sizes
    UNEQUAL = "unequal"  # identical, but one cut into unequal parts
    AMOUNT = "amount"  # identical and cut equally, but not shaded as asked
    PIECE = "piece"  # a hexagon beside 4 of its 6 triangles, the shaded triangles alike


@dataclass(frozen=True)
class Figures:
    """Two figures side by side, ``models``, each drawn at its share of full size in ``sizes``,
    and how they fail to fit the question, or ``None`` when they fit."""

    models: tuple[AreaModel, AreaModel]
    sizes: tuple[Fraction, Fraction] = (Fraction(1), Fraction(1))
    flaw: PairFlaw | None = None


class PartsClaim(StrEnum):
    """A statement about each part of two identical figures cut into equal parts of two shapes.
    Values are stable identifiers for the API and storage."""

    SAME = "same"  # each part of both is 1/b of a figure (true)
    DOUBLED = "doubled"  # each part is 1/(2b), the parts of both figures counted
    FIRST_LARGER = "first_larger"  # each part of the first kind is larger
    SECOND_LARGER = "second_larger"  # each part of the second kind is larger


class Comparison(StrEnum):
    """How one figure's shaded part compares with another's. Values are stable identifiers for
    the API and storage."""

    GREATER = "greater"
    LESS = "less"
    EQUAL = "equal"


@dataclass(frozen=True)
class SharesQuestionData(
    QuestionData[
        UnreducedFraction
        | tuple[Figures, ...]
        | PartsClaim
        | Comparison
        | tuple[int, ...]
        | tuple[str, ...]
    ]
):
    """
    A question about equal parts of figures called ``figure``, drawn by ``name``, cut into
    ``parts`` equal parts, in ``form``:

    - a pair: no pictures; the choices are pairs of figures, and ``answer`` the right pairs
      among them: one, or none or all three before "None of these" or "All of these";
      ``shaded`` is the fraction each is to have shaded, or empty for equal areas;
    - divide: ``pictures`` are a figure cut and 1 part shaded, and the same figure uncut;
      ``answer`` is other ways to cut it, described;
    - parts: ``pictures`` are two identical figures cut different ways, 1 part of each shaded;
      ``answer`` is 1 over ``parts``;
    - a statement: the same pictures, the two kinds of part called ``part_names``; ``answer`` is
      the true statement;
    - cannot: ``pictures`` are the figure with 1 part shaded, and ``candidates`` four more, all
      showing the same fraction but one, or as multiple choice, three before "All of them can"
      or "None of them can"; ``answer`` is the positions of those that don't
      show it;
    - compare: ``pictures`` are two figures drawn at ``sizes``, with ``shaded`` shaded;
      ``answer`` is how the first's shaded part compares with the second's.

    Its fractions are written in ``style``.
    """

    form: SharesForm
    figure: str
    name: str
    parts: int
    pictures: tuple[AreaModel, ...]
    sizes: tuple[Fraction, ...]
    shaded: tuple[UnreducedFraction, ...]
    part_names: tuple[str, ...]
    candidates: tuple[AreaModel, ...]
    style: FractionStyle
    answer: (
        UnreducedFraction
        | tuple[Figures, ...]
        | PartsClaim
        | Comparison
        | tuple[int, ...]
        | tuple[str, ...]
    )


# Each kind of question as presented. A one part question's choices are fractions; a claim's
# verdicts; a statement question's statements; a sums question's sums, fractions or equations;
# an equal shares question's pairs of figures, fractions, statements, figures or comparisons.
# Any of them may end in "All of these" or "None of these".
type OnePartQuestion = Question[
    OnePartQuestionData, FreeResponse | MultipleChoice[UnreducedFraction | str]
]
type ClaimQuestion = Question[ClaimQuestionData, FreeResponse | MultipleChoice[Verdict | str]]
type StatementQuestion = Question[
    StatementQuestionData, FreeResponse | MultipleChoice[Statement | str]
]
type SumQuestion = Question[
    SumQuestionData,
    FreeResponse
    | MultipleChoice[UnitSum | str]
    | MultipleChoice[UnreducedFraction | str]
    | MultipleChoice[Equation | str],
]
type SharesQuestion = Question[
    SharesQuestionData,
    FreeResponse
    | MultipleChoice[Figures | str]
    | MultipleChoice[UnreducedFraction | str]
    | MultipleChoice[PartsClaim | str]
    | MultipleChoice[AreaModel | str]
    | MultipleChoice[Comparison | str],
]

type UnitFractionsQuestionData = (
    OnePartQuestionData
    | ClaimQuestionData
    | StatementQuestionData
    | SumQuestionData
    | SharesQuestionData
)
# Any question on a unit fractions sheet
type UnitFractionsQuestion = (
    OnePartQuestion | ClaimQuestion | StatementQuestion | SumQuestion | SharesQuestion
)
