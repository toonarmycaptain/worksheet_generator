"""
What a unit fractions question shows: its question as written maths, the labels under its
pictures, the sentences it has the student circle words in, its choices as written maths, the
answer key's entry, and on a self-check tiles sheet, its tile question.
"""

from typing import assert_never

from core.drawn_objects import OBJECT_NAMES, DrawnObject
from core.fraction_models.object_groups import ObjectGroup
from core.naming_fractions.representation import whole_name
from core.self_check_tiles import TileQuestion
from core.unit_fractions.data import (
    ClaimForm,
    ClaimKind,
    ClaimQuestionData,
    Comparison,
    Equation,
    Figures,
    ModelClaim,
    OnePartForm,
    OnePartQuestionData,
    PartsClaim,
    Picture,
    PieceClaim,
    QuestionType,
    Reason,
    Representation,
    SharesForm,
    SharesQuestionData,
    Statement,
    StatementForm,
    StatementQuestionData,
    SumForm,
    SumQuestionData,
    UnitFractionsQuestionData,
    UnitSum,
    Verdict,
)
from core.unit_fractions.stories import DAYS, SUM_STORIES, SumStory
from core.written_numbers import Piece, Pieces, UnreducedFraction, inline, merge_pieces

UNIT_FRACTIONS_NAME = "Unit Fractions"
QUESTION_TYPE_NAMES = {
    QuestionType.ONE_PART: "Name one part",
    QuestionType.CLAIM: "Check a claim",
    QuestionType.STATEMENT: "Choose the true statement",
    QuestionType.SUM: "Sums of unit fractions",
    QuestionType.EQUAL_SHARES: "Equal shares of shapes",
}
REPRESENTATION_NAMES = {
    Representation.STRIP: "Strips",
    Representation.GRID: "Grids",
    Representation.CIRCLE: "Circles",
    Representation.OTHER_SHAPE: "Other shapes",
    Representation.GROUP: "Groups of objects",
    Representation.NONE: "No picture",
}
CANDIDATE_LETTERS = ("W", "X", "Y", "Z")  # under a written cannot question's four figures
CHOICE_LETTERS = ("A", "B", "C", "D")  # a multiple-choice question's, as the key names them
DAYS_LISTED = 5  # a story lists its days, rather than counting them, up to this many
# Numbers a sentence starts with, written as words
NUMBER_WORDS = (
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
)
CIRCLE_WORDS = "Circle the words that make the sentence true."
CIRCLE_EACH = "Circle the words that make each sentence true."


def question(data: UnitFractionsQuestionData, choices: bool, tiles: bool = False) -> Pieces:
    """
    Return the question as written maths, worded for lettered choices with ``choices``, for a
    self-check tiles sheet with ``tiles``, else for a written answer. Pictures and the sentences
    under them (see ``work``) come after it.
    """
    match data:
        case OnePartQuestionData():
            return _one_part_question(data)
        case ClaimQuestionData():
            return _claim_question(data, choices)
        case StatementQuestionData():
            return (_statement_question(data, choices),)
        case SumQuestionData():
            return _sum_question(data, choices, tiles)
        case SharesQuestionData():
            return _shares_question(data, choices)
        case _:
            assert_never(data)


def labels(data: UnitFractionsQuestionData) -> tuple[str, ...]:
    """Return the labels under a question's pictures, in order: models' letters, people's names,
    or figures' letters; or none."""
    match data:
        case StatementQuestionData() if data.form is StatementForm.MODELS:
            return tuple(f"Model {letter}" for letter in data.labels)
        case StatementQuestionData():
            return data.labels
        case SharesQuestionData() if data.form is SharesForm.COMPARE:
            return ("Figure M", "Figure N")
        case _:
            return ()


def work(data: UnitFractionsQuestionData, choices: bool, tiles: bool = False) -> tuple[Pieces, ...]:
    """Return the sentences a written question has the student circle words in under its
    pictures, if any."""
    if choices or tiles:
        return ()
    match data:
        case ClaimQuestionData():
            offered = merge_pieces((" / ".join(_reason(data, each) for each in data.offered),))
            return (
                merge_pieces(
                    (f"{data.name}'s claim is ( correct / incorrect ), because ( ", *offered, " ).")
                ),
            )
        case StatementQuestionData() if data.form is StatementForm.MODELS:
            return tuple(_model_sentence(data, index) for index in range(len(data.pictures)))
        case StatementQuestionData():
            return tuple(_person_sentence(data, index) for index in range(len(data.pictures)))
        case SharesQuestionData() if data.form is SharesForm.STATEMENT:
            return (_parts_sentence(data),)
        case SharesQuestionData() if data.form is SharesForm.COMPARE:
            return (
                (
                    "The area of the shaded part of Figure M is ( greater than / less than / "
                    "equal to ) the area of the shaded part of Figure N.",
                ),
            )
        case _:
            return ()


def answer_line(data: UnitFractionsQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a written question's answer goes on a line after everything else: a
    fraction or a sum to write."""
    if choices or tiles:
        return False
    match data:
        case OnePartQuestionData():
            return data.form is not OnePartForm.DIVIDE
        case SumQuestionData():
            return True
        case SharesQuestionData():
            return data.form is SharesForm.PARTS
        case _:
            return False


def solution(data: UnitFractionsQuestionData, choices: bool = False) -> Pieces:
    """Return the answer key's entry: the answer, and why, its fractions written as the question
    writes them. A written cannot question's names its figure's letter; with ``choices``, the
    key's correct letter does."""
    match data:
        case OnePartQuestionData() if data.form is OnePartForm.DIVIDE:
            parts = data.answer.denominator
            return (f"{parts} equal parts, for example: {'; '.join(data.ways[:3])}.",)
        case OnePartQuestionData():
            return (data.answer, f" (1 of {_counted(data.picture)})")
        case ClaimQuestionData():
            return merge_pieces(_verdict(data, data.answer, start=False))
        case StatementQuestionData():
            return _statement_solution(data)
        case SumQuestionData():
            return _sum_solution(data)
        case SharesQuestionData():
            return _shares_solution(data, choices)
        case _:
            assert_never(data)


def choice_pieces(data: UnitFractionsQuestionData, option: object) -> Pieces | None:
    """Return a written choice as written maths, or ``None`` for a picture or a pair of figures
    to choose."""
    match option:
        case UnreducedFraction():
            return (option,)
        case Verdict() if isinstance(data, ClaimQuestionData):
            return merge_pieces(_verdict(data, option, start=True))
        case Statement() if isinstance(data, StatementQuestionData):
            return _statement(data, option)
        case UnitSum():
            return _sum_pieces(option)
        case Equation():
            return (*_sum_pieces(option.terms), " = ", option.total)
        case PartsClaim() if isinstance(data, SharesQuestionData):
            return _parts_claim(data, option)
        case Comparison():
            return (_comparison(option),)
        case str():
            return (option,)
        case _:
            return None


# --- tiles


def tile_answer(data: UnitFractionsQuestionData) -> Pieces:
    """Return the answer as a tiles bank shows it: the fraction."""
    match data:
        case OnePartQuestionData():
            return (data.answer,)
        case SumQuestionData() if isinstance(data.answer, UnreducedFraction):
            return (data.answer,)
        case SharesQuestionData() if isinstance(data.answer, UnreducedFraction):
            return (data.answer,)
        case _:
            raise ValueError(f"A {type(data).__name__} has no single fraction for a tile.")


def unit_fractions_tile_question(data: UnitFractionsQuestionData) -> TileQuestion[Pieces]:
    """
    Convert a question's data to a ``TileQuestion``: the prompt is the question, written inline,
    the answer the fraction, and the solution the answer key's entry, inline.
    """
    return TileQuestion(
        prompt=inline(question(data, choices=False, tiles=True)),
        answer=tile_answer(data),
        solution=inline(solution(data)),
    )


# --- wording


def _noun(picture: Picture) -> str:
    """Return what a picture's whole is called: "strip", "circle", a polygon's name, or for a
    group, "group of balls"."""
    if isinstance(picture, ObjectGroup):
        return f"group of {OBJECT_NAMES[picture.kind][1]}"
    return whole_name(picture.split)


def _counted(picture: Picture) -> str:
    """Return a picture's parts, counted: "7 equal parts", "6 balls"."""
    if isinstance(picture, ObjectGroup):
        singular, plural = OBJECT_NAMES[picture.kind]
        return f"{picture.count} {singular if picture.count == 1 else plural}"
    return f"{picture.parts} equal parts"


def _one_part_question(data: OnePartQuestionData) -> Pieces:
    """Return a one part question, in its form."""
    picture = data.picture
    if isinstance(picture, ObjectGroup):
        singular, plural = OBJECT_NAMES[picture.kind]
        match data.form:
            case OnePartForm.SHADED:
                return (f"What fraction of the group of {plural} is shaded?",)
            case OnePartForm.EACH:
                return (f"What fraction of the group of {plural} is each {singular}?",)
            case _:
                return (
                    f"There are {picture.count} {plural} in the group. What fraction of the group "
                    f"is one {singular}?",
                )
    whole = whole_name(picture.split)
    match data.form:
        case OnePartForm.SHADED:
            return (
                f"The {whole} is cut into equal parts. What fraction of the {whole} is shaded?",
            )
        case OnePartForm.EACH:
            return (
                f"The {whole} is cut into equal parts. What fraction of the {whole} is each part?",
            )
        case OnePartForm.TOLD:
            return (
                f"This {whole} is cut into {picture.parts} equal parts. What fraction of the "
                f"{whole} is one part?",
            )
        case OnePartForm.DIVIDE:
            return (f"Divide the {whole} so that each part is ", data.answer, " of it.")
        case _:
            assert_never(data.form)


# --- claims


def _claim_question(data: ClaimQuestionData, choices: bool) -> Pieces:
    """Return a claim question: the claim, in its form, then what's asked."""
    name, claim, picture = data.name, data.claim, data.picture
    group = isinstance(picture, ObjectGroup)
    singular = OBJECT_NAMES[picture.kind][0] if isinstance(picture, ObjectGroup) else ""
    whole = _noun(picture)
    match data.form:
        case ClaimForm.MODEL:
            said: Pieces = (
                f"{name} draws the model shown. {name} claims that the model represents ",
                claim,
                ".",
            )
        case ClaimForm.PART if group:
            said = (
                f"{name} claims that the shaded {singular} represents ",
                claim,
                " of the group.",
            )
        case ClaimForm.PART:
            said = (
                f"{name} claims that the shaded part represents ",
                claim,
                f" of the whole {whole}.",
            )
        case ClaimForm.SAYS if group:
            said = (f"{name} says that the shaded {singular} is ", claim, " of the group.")
        case _:
            said = (f"{name} says that ", claim, f" of the {whole} is shaded.")
    asked = (
        f" Which statement about {name}'s claim is true?"
        if choices
        else f" Is {name}'s claim correct? {CIRCLE_WORDS}"
    )
    return merge_pieces((*said, asked))


def _reason(data: ClaimQuestionData, reason: Reason) -> str:
    """Return a reason about a claim's picture."""
    picture = data.picture
    parts = picture.count if isinstance(picture, ObjectGroup) else picture.parts
    left = parts - 1
    if isinstance(picture, ObjectGroup):
        singular, plural = OBJECT_NAMES[picture.kind]
        match reason:
            case Reason.UNSHADED:
                if left == 1:
                    return f"1 {singular} is not shaded"
                return f"{left} {plural} are not shaded"
            case _:
                return f"1 of the {parts} {plural} is shaded"
    match reason:
        case Reason.EQUAL_PARTS:
            return f"1 of the {parts} equal parts is shaded"
        case Reason.UNEQUAL_PARTS:
            return f"the {parts} parts are not all the same size"
        case Reason.UNSHADED:
            return f"{left} part is not shaded" if left == 1 else f"{left} parts are not shaded"
        case Reason.PART_COUNT:
            return f"the model has {parts} parts and 1 is shaded"
        case _:
            assert_never(reason)


def _verdict(data: ClaimQuestionData, verdict: Verdict, start: bool) -> Pieces:
    """Return a verdict as its choice writes it, "Jill's claim is correct, because …", or as
    the answer key does, "Correct, because …", with what the picture shows when the claim is
    wrong but its parts are equal."""
    word = "correct" if verdict.correct else "incorrect"
    head = f"{data.name}'s claim is {word}, because " if start else f"{word.capitalize()}, because "
    pieces: list[Piece] = [head, _reason(data, verdict.reason)]
    if not start and data.kind is ClaimKind.UNSHADED:
        parts = data.claim.denominator + 1
        pieces += [": it shows ", UnreducedFraction(1, parts, data.claim.style)]
    pieces.append(".")
    return tuple(pieces)


# --- statements


def _statement_question(data: StatementQuestionData, choices: bool) -> str:
    """Return a statement question: what's shown, then what's asked."""
    if data.form is StatementForm.MODELS:
        *rest, last = data.labels
        listed = f"{rest[0]} and {last}" if len(rest) == 1 else f"{', '.join(rest)}, and {last}"
        shown = f"Models {listed} are shown."
        return f"{shown} Which statement is true?" if choices else f"{shown} {CIRCLE_EACH}"
    food = _food(data)
    shown = (
        f"Three friends cut three {_food(data, plural=True)} into pieces. The shaded parts show "
        "the pieces the friends ate."
    )
    if choices:
        return f"{shown} Which statement describes the fraction of a {food} one of the friends ate?"
    return f"{shown} {CIRCLE_EACH}"


def _food(data: StatementQuestionData, plural: bool = False) -> str:
    """Return the food a people statement is about: "pizza", or "pizzas"."""
    return OBJECT_NAMES[data.look or DrawnObject.PIZZA][1 if plural else 0]


def _parts_of(data: StatementQuestionData, index: int) -> int:
    """Return how many parts the picture at ``index`` has."""
    return data.pictures[index].parts


def _unit(data: StatementQuestionData | SharesQuestionData, parts: int) -> UnreducedFraction:
    """Return 1 over ``parts``, written in the question's style."""
    return UnreducedFraction(1, parts, data.style)


def _statement(data: StatementQuestionData, statement: Statement) -> Pieces:
    """Return a statement as its choice writes it."""
    subject = statement.subject
    parts = _parts_of(data, subject)
    unit = _unit(data, parts)
    if data.form is StatementForm.MODELS:
        model = f"Model {data.labels[subject]}"
        match statement.claim:
            case ModelClaim.UNEQUAL_NOT | ModelClaim.EQUAL_NOT:
                # the true statement sometimes takes a longer wording, so that it isn't always
                # shorter than the false ones
                whose = f" of {model}" if _wordy(statement, parts) else ""
                return (
                    f"The shaded part of {model} cannot be written as the fraction ",
                    unit,
                    f", because the parts{whose} are not all the same size.",
                )
            case ModelClaim.EQUAL_IS:
                return (
                    f"The shaded part of {model} is ",
                    unit,
                    ", because the parts are all the same size.",
                )
            case ModelClaim.BOTH_SAME:
                # about the unequal model and the first equal one, named in order
                partner = next(
                    index for index, each in enumerate(data.pictures) if each.split.equal_parts
                )
                first, second = (data.labels[index] for index in sorted((subject, partner)))
                return (
                    f"The shaded parts of Model {first} and Model {second} are different sizes, "
                    "but each model shows the same fraction of the whole.",
                )
            case ModelClaim.EQUAL_MISCOUNT:
                return (
                    f"The shaded part of {model} is ",
                    _unit(data, parts - 1),
                    ", because the parts are all the same size.",
                )
            case ModelClaim.COUNT_ONLY:
                return (
                    f"The total number of parts in {model} is {parts}, so ",
                    unit,
                    f" of {model} is shaded.",
                )
            case _:
                raise ValueError(f"A models statement doesn't say {statement.claim}.")
    name, food = data.labels[subject], _food(data)
    left = parts - 1
    match statement.claim:
        case PieceClaim.EQUAL if _wordy(statement, parts):
            return (
                f"{name} ate ",
                unit,
                f" of a {food}, because {name}'s {food} was cut into {parts} equal-size pieces "
                f"and {name} ate 1 of them.",
            )
        case PieceClaim.EQUAL:
            return (
                f"{name} ate ",
                unit,
                f" of a {food}, because {name} ate 1 of {parts} equal-size pieces.",
            )
        case PieceClaim.LEFT_OVER:
            return (
                f"{name} ate ",
                _unit(data, left),
                f" of a {food}, because {name} ate 1 piece and had {left} equal-size pieces left "
                "over.",
            )
        case PieceClaim.FLIPPED:
            return (
                f"{name} ate ",
                UnreducedFraction(left, 1, unit.style),
                f" of a {food}, because {name} ate 1 piece and had {left} pieces left over.",
            )
        case PieceClaim.LARGEST:
            return (
                f"{name} ate ",
                unit,
                f" of a {food}, because {name} ate the largest of the {parts} pieces.",
            )
        case _:
            raise ValueError(f"A people statement doesn't say {statement.claim}.")


def _wordy(statement: Statement, parts: int) -> bool:
    """Return whether a true statement takes its longer wording: about a third of the time, by
    its parts and where its picture is, so that the true statement is the longest choice about
    as often as any choice is, and the wording is fixed for a question."""
    true_claim = statement.claim in (ModelClaim.UNEQUAL_NOT, PieceClaim.EQUAL)
    return true_claim and (parts + statement.subject) % 3 == 0


def _ordered(right: Piece, wrong: Piece, parts: int) -> Pieces:
    """Return a right and a wrong option to circle, "( 1/4 / 1/3 )", the right one first for an
    even ``parts``, so that its place varies but is fixed for a question."""
    first, second = (right, wrong) if parts % 2 == 0 else (wrong, right)
    return ("( ", first, " / ", second, " )")


def _model_sentence(data: StatementQuestionData, index: int) -> Pieces:
    """Return the sentence to circle words in about the model at ``index``."""
    parts = _parts_of(data, index)
    return (
        f"The shaded part of Model {data.labels[index]} ( can / cannot ) be written as ",
        _unit(data, parts),
        ", because its parts ( are / are not ) all the same size.",
    )


def _person_sentence(data: StatementQuestionData, index: int) -> Pieces:
    """Return the sentence to circle words in about the person at ``index``: which fraction an
    equal piece is, or whether an unequal one is a unit fraction."""
    name, food, picture = data.labels[index], _food(data), data.pictures[index]
    parts = picture.parts
    if not picture.split.equal_parts:
        return (
            f"{name}'s piece ( is / is not ) ",
            _unit(data, parts),
            f" of a {food}, because the pieces ( are / are not ) all the same size.",
        )
    options = _ordered(_unit(data, parts), _unit(data, parts - 1), parts)
    return merge_pieces((f"{name} ate ", *options, f" of a {food}."))


def _statement_solution(data: StatementQuestionData) -> Pieces:
    """Return a statement question's key: what each model's or person's shaded part is."""
    pieces: list[Piece] = []
    for index, picture in enumerate(data.pictures):
        if index:
            pieces.append(" ")
        label = labels(data)[index]
        unit = _unit(data, picture.parts)
        if picture.split.equal_parts:
            pieces += [f"{label}: ", unit, f" (1 of {picture.parts} equal parts)."]
        else:
            pieces += [f"{label}: not ", unit, " (the parts are not all the same size)."]
    return merge_pieces(pieces)


# --- sums


def _sum_pieces(terms: UnitSum) -> Pieces:
    """Return a sum written out: 1/4 + 1/4 + 1/4."""
    pieces: list[Piece] = []
    for index in range(terms.count):
        if index:
            pieces.append(" + ")
        pieces.append(terms.term)
    return tuple(pieces)


def _sum_question(data: SumQuestionData, choices: bool, tiles: bool) -> Pieces:
    """Return a sums question, in its form."""
    match data.form:
        case SumForm.PICTURE:
            return (_picture_sum_question(data, choices),)
        case SumForm.FRACTION:
            if choices:
                return ("Which sum of unit fractions is equal to ", data.fraction, "?")
            return ("Write ", data.fraction, " as a sum of unit fractions.")
        case SumForm.TOTAL:
            return merge_pieces(
                ("What fraction is equal to ", *_sum_pieces(_unit_sum(data.fraction)), "?")
            )
        case SumForm.STORY:
            return _story_question(data, choices, tiles)
        case _:
            assert_never(data.form)


def _unit_sum(fraction: UnreducedFraction) -> UnitSum:
    """Return ``fraction`` as a sum of its unit fractions."""
    return UnitSum(UnreducedFraction(1, fraction.denominator, fraction.style), fraction.numerator)


def _picture_sum_question(data: SumQuestionData, choices: bool) -> str:
    """Return a question asking for a picture's shaded fraction as a sum."""
    picture = data.picture
    assert picture is not None
    if isinstance(picture, ObjectGroup) and picture.kind is DrawnObject.SEAT:
        shown = (
            f"The picture shows {picture.count} seats in a movie theater. Children are sitting in "
            "some of the seats. "
        )
        part = "the fraction of the seats that have children sitting in them"
    elif isinstance(picture, ObjectGroup):
        shown = ""
        part = f"the fraction of the {OBJECT_NAMES[picture.kind][1]} that are shaded"
    else:
        shown = ""
        part = f"the fraction of the {whole_name(picture.split)} that is shaded"
    if choices:
        return f"{shown}Which expression represents {part}?"
    return f"{shown}Write {part} as a sum of unit fractions."


def _capitalised(text: str) -> str:
    """Return ``text`` with its first letter a capital."""
    return text[:1].upper() + text[1:]


def _story(data: SumQuestionData) -> SumStory:
    """Return a sums question's story."""
    assert data.story is not None
    return SUM_STORIES[data.story]


def _story_question(data: SumQuestionData, choices: bool, tiles: bool) -> Pieces:
    """Return a story, then what's asked: the equation, or with ``tiles``, the fraction."""
    story = _story(data)
    name = data.name or ""
    count = data.fraction.numerator
    unit = UnreducedFraction(1, data.fraction.denominator, data.fraction.style)
    before, after = story.setup.split("{unit}")
    if before.startswith("{count}"):  # a sentence starts with a word, not a number
        before = before.replace("{count}", _capitalised(NUMBER_WORDS[count]), 1)
    told: list[Piece] = [
        before.format(name=name, count=count),
        unit,
        after.format(name=name, count=count),
    ]
    if story.times is not None:
        singular, plural = story.times
        if story.days and count <= DAYS_LISTED:
            listed = DAYS[:count]
            days = (
                f"{listed[0]} and {listed[1]}"
                if count == 2
                else f"{', '.join(listed[:-1])}, and {listed[-1]}"
            )
            told.append(f" on {days}")
        else:
            told.append(f" for {count} {singular if count == 1 else plural}")
    done = story.done.format(name=name)
    part = f"the fraction of {story.whole} that {done} in all"
    if tiles:
        asked = f". What is {part}?"
    elif choices:
        asked = f". Which equation can be used to find {part}?"
    else:
        asked = f". Write an addition equation with unit fractions to find {part}."
    return merge_pieces((*told, asked))


def _sum_solution(data: SumQuestionData) -> Pieces:
    """Return a sums question's key: the fraction and its sum, in the order asked."""
    terms = _sum_pieces(_unit_sum(data.fraction))
    if data.form in (SumForm.PICTURE, SumForm.FRACTION):
        return (data.fraction, " = ", *terms)
    return (*terms, " = ", data.fraction)


# --- equal shares


def _figures(data: SharesQuestionData) -> str:
    """Return the plural of a shares question's figure: "squares"."""
    return f"{data.figure}es" if data.figure.endswith("x") else f"{data.figure}s"


def _shares_question(data: SharesQuestionData, choices: bool) -> Pieces:
    """Return an equal shares question, in its form."""
    name, figure, figures, parts = data.name, data.figure, _figures(data), data.parts
    unit = _unit(data, parts)
    match data.form:
        case SharesForm.PAIR if data.shaded:
            return (
                f"{name} draws two congruent figures and shades ",
                data.shaded[0],
                f" of each figure. Which figures could be {name}'s?",
            )
        case SharesForm.PAIR:
            return (
                f"{name} draws two congruent figures. {name} shades an equal area of each figure. "
                f"Which figures could be {name}'s?",
            )
        case SharesForm.DIVIDE:
            return (
                f"This {figure} is divided into {parts} equal parts, and ",
                unit,
                f" of it is shaded. Divide the other {figure} into {parts} equal parts a "
                "different way, and shade ",
                unit,
                " of it.",
            )
        case SharesForm.PARTS:
            return (
                f"{name} drew two congruent {figures}. {name} divided each {figure} into {parts} "
                f"equal parts a different way and shaded 1 part of each. What fraction of its "
                f"{figure} is each shaded part?",
            )
        case SharesForm.STATEMENT:
            first, second = data.part_names
            told = (
                f"{name} drew the two congruent {figures} shown. {name} divided one {figure} into "
                f"{parts} equal {first} parts and the other into {parts} equal {second} parts."
            )
            return (f"{told} {'Which statement is true?' if choices else CIRCLE_WORDS}",)
        case SharesForm.CANNOT:
            told = (
                f"{name} drew four congruent {figures} and shaded the same fraction of each. This "
                f"is one of {name}'s {figures}."
            )
            if choices:
                asked = f"Which {figure} CANNOT be another one of {name}'s {figures}?"
            else:
                asked = (
                    f"Circle the letter of the {figure} that CANNOT be another one of {name}'s "
                    f"{figures}."
                )
            return (f"{told} {asked}",)
        case SharesForm.COMPARE:
            return _compare_question(data, choices)
        case _:
            assert_never(data.form)


def _compare_question(data: SharesQuestionData, choices: bool) -> Pieces:
    """Return a compare question: what the figures are, and what's shaded, then what's asked."""
    first, second = data.shaded
    asked = (
        " Which statement about the shaded parts of these figures is true?"
        if choices
        else f" {CIRCLE_WORDS}"
    )
    if first.denominator != second.denominator:
        told: Pieces = (
            "The two figures shown are congruent. Figure M has ",
            first,
            " shaded, and Figure N has ",
            second,
            " shaded.",
        )
    elif data.sizes[0] != data.sizes[1]:
        told = (
            "The two figures shown are not the same size, and ",
            first,
            " of each figure is shaded.",
        )
    else:
        told = ("The two figures shown are congruent, and ", first, " of each figure is shaded.")
    return merge_pieces((*told, asked))


def _comparison(comparison: Comparison) -> str:
    """Return a statement comparing two figures' shaded parts."""
    match comparison:
        case Comparison.GREATER:
            how = "greater than"
        case Comparison.LESS:
            how = "less than"
        case Comparison.EQUAL:
            how = "equal to"
        case _:
            assert_never(comparison)
    return (
        f"The area of the shaded part of Figure M is {how} the area of the shaded part of Figure N."
    )


def _parts_claim(data: SharesQuestionData, claim: PartsClaim) -> Pieces:
    """Return a statement about two figures' parts."""
    first, second = data.part_names
    figure, parts = data.figure, data.parts
    match claim:
        case PartsClaim.SAME:
            return (
                f"Each {first} part and each {second} part is ",
                _unit(data, parts),
                f" of the area of one {figure}.",
            )
        case PartsClaim.DOUBLED:
            return (
                f"Each {first} part and each {second} part is ",
                _unit(data, 2 * parts),
                f" of the area of one {figure}.",
            )
        case PartsClaim.FIRST_LARGER:
            return (f"Each {first} part has a greater area than each {second} part.",)
        case PartsClaim.SECOND_LARGER:
            return (f"Each {second} part has a greater area than each {first} part.",)
        case _:
            assert_never(claim)


def _parts_sentence(data: SharesQuestionData) -> Pieces:
    """Return the sentence to circle words in about two figures' parts."""
    first, second = data.part_names
    parts = data.parts
    options = _ordered(_unit(data, parts), _unit(data, 2 * parts), parts)
    return merge_pieces(
        (
            f"Each {first} part is ( smaller than / the same size as / larger than ) each "
            f"{second} part, and each part is ",
            *options,
            f" of a {data.figure}.",
        )
    )


def _shares_solution(data: SharesQuestionData, choices: bool) -> Pieces:
    """Return an equal shares question's key."""
    answer = data.answer
    match data.form:
        case SharesForm.PAIR:
            pairs = (
                [each for each in answer if isinstance(each, Figures)]
                if isinstance(answer, tuple)
                else []
            )
            if len(pairs) == 1:
                figure = whole_name(pairs[0].models[0].split)
                return (f"The two {figure}s, each cut into {data.parts} equal parts, 1 shaded",)
            if pairs:
                return (
                    f"Each pair: two congruent figures, each cut into {data.parts} equal parts, 1 "
                    "shaded",
                )
            if data.shaded:
                return ("No pair is two congruent figures with ", data.shaded[0], " of each shaded")
            return ("No pair is two congruent figures with an equal area of each shaded",)
        case SharesForm.DIVIDE:
            assert isinstance(answer, tuple)
            return (f"For example: {'; '.join(str(each) for each in answer[:3])}.",)
        case SharesForm.PARTS:
            return (
                _unit(data, data.parts),
                f" (1 of {data.parts} equal parts of each {data.figure})",
            )
        case SharesForm.STATEMENT:
            return merge_pieces(
                (
                    "The same size: ",
                    *_parts_claim(data, PartsClaim.SAME),
                )
            )
        case SharesForm.CANNOT:
            odd_at = (
                [each for each in answer if isinstance(each, int)]
                if isinstance(answer, tuple)
                else []
            )
            if not odd_at:
                return (f"Every {data.figure} has ", _unit(data, data.parts), " shaded")
            letters = CHOICE_LETTERS if choices else CANDIDATE_LETTERS
            pieces: list[Piece] = []
            for index in odd_at:
                odd = data.candidates[index]
                if pieces:
                    pieces.append("; ")
                if not choices or len(odd_at) > 1:  # one choice's letter starts the key's entry
                    pieces.append(f"{letters[index]}: ")
                if odd.split.equal_parts:
                    pieces += ["it has ", _unit(data, odd.parts), " shaded"]
                else:
                    pieces.append("its parts are not all the same size")
            return merge_pieces(pieces)
        case SharesForm.COMPARE:
            assert isinstance(answer, Comparison)
            return (_comparison(answer),)
        case _:
            assert_never(data.form)


def candidate_labels(data: UnitFractionsQuestionData, choices: bool) -> tuple[str, ...]:
    """Return the letters under a written cannot question's four figures, or none."""
    if isinstance(data, SharesQuestionData) and data.form is SharesForm.CANNOT and not choices:
        return CANDIDATE_LETTERS
    return ()
