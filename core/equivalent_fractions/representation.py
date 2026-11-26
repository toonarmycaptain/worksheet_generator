"""
What an equivalent fractions question shows: its question as written maths, the labels under
its pictures, the work it has the student fill in or circle, its choices as written maths, the
answer key's entry, and on a self-check tiles sheet, its tile question.
"""

from fractions import Fraction
from typing import assert_never

from core.drawn_objects import OBJECT_NAMES
from core.equivalent_fractions.data import (
    ALL_OF_THEM,
    NONE_OF_THEM,
    Claim,
    EquivalentFractionsQuestionData,
    ExplainKind,
    ExplainQuestionData,
    FindForm,
    FindQuestionData,
    ModelsQuestionData,
    PointChoice,
    QuestionType,
    Reason,
    ShowForm,
    ShowQuestionData,
    SizeChoice,
    SizeReason,
    Statement,
    TwoForm,
    TwoQuestionData,
)
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES, Story
from core.fraction_models.area_models import AreaModel, Grid
from core.fraction_models.denominators import part_name
from core.fraction_models.number_lines import UNIT_NAMES, FractionLine
from core.fraction_models.object_groups import ObjectGroup
from core.fraction_models.pictures import Picture, Representation
from core.naming_fractions.representation import whole_name
from core.self_check_tiles import TileQuestion
from core.written_numbers import (
    FractionBlank,
    Piece,
    Pieces,
    UnreducedFraction,
    inline,
    merge_pieces,
)

EQUIVALENT_FRACTIONS_NAME = "Equivalent Fractions"
QUESTION_TYPE_NAMES = {
    QuestionType.SHOW: "Show an equivalent fraction",
    QuestionType.MODELS: "Find two equivalent models",
    QuestionType.FIND: "Find an equivalent fraction",
    QuestionType.TWO: "Two fractions for one picture",
    QuestionType.EXPLAIN: "Explain equivalence",
}
REPRESENTATION_NAMES = {
    Representation.STRIP: "Strips",
    Representation.GRID: "Grids",
    Representation.CIRCLE: "Circles",
    Representation.OTHER_SHAPE: "Other shapes",
    Representation.GROUP: "Groups of objects",
    Representation.LINE: "Number lines",
    Representation.WALL: "Fraction strip charts",
    Representation.NONE: "No picture",
}

MODEL_LETTERS = ("W", "X", "Y", "Z")  # under a models question's four pictures
PAIR_LETTERS = ("A", "B")  # under, or on, an explain question's two pictures
ANSWER_BLANK = "________"  # where a written answer goes in a line of work
WIDE_GAP = "        "  # between two blanks, or fractions to circle, on one line
USE_WALL = "Use the fraction strips. "
HALF = Fraction(1, 2)

# A tiles bank answer: written, or for a show question, a picture
type TileAnswer = Pieces | Picture


def question(data: EquivalentFractionsQuestionData, choices: bool, tiles: bool = False) -> Pieces:
    """
    Return the question as written maths, worded for lettered choices with ``choices``, for a
    self-check tiles sheet with ``tiles``, else for a written answer. Pictures, a wall and the
    work under them (see ``work``) come after it.
    """
    match data:
        case ShowQuestionData():
            return _show_question(data, tiles)
        case ModelsQuestionData():
            return (_models_question(data, choices),)
        case FindQuestionData():
            return _find_question(data, choices, tiles)
        case TwoQuestionData():
            return _two_question(data, choices, tiles)
        case ExplainQuestionData():
            return _explain_question(data, choices)
        case _:
            assert_never(data)


def labels(data: EquivalentFractionsQuestionData) -> tuple[str, ...]:
    """Return the labels under a question's pictures, or beside its number lines and strips, in
    order: W to Z for four models, A and B for two, the names in a story; or none."""
    match data:
        case ModelsQuestionData() if data.pictures:
            return MODEL_LETTERS[: len(data.pictures)]
        case ExplainQuestionData() if data.names is not None:
            return data.names
        case ExplainQuestionData() if data.kind in (ExplainKind.PAIR, ExplainKind.SAME_SIZE):
            if isinstance(data.pictures[0], FractionLine):
                return ()  # the points are lettered
            return PAIR_LETTERS
        case _:
            return ()


def work(
    data: EquivalentFractionsQuestionData, choices: bool, tiles: bool = False
) -> tuple[Pieces, ...]:
    """
    Return the lines a written question has the student fill in or circle under its pictures,
    if any: the fraction with a box, the fractions to circle, blanks for fractions the pictures
    show, and a sentence with words to circle.
    """
    if choices or tiles:
        return ()
    match data:
        case FindQuestionData() if data.form is FindForm.BOX:
            return ((data.given, " = ", _box(data)),)
        case FindQuestionData():
            return (_spaced(data.fractions),)
        case ModelsQuestionData() if not data.pictures:
            return (_spaced(data.fractions),)
        case ExplainQuestionData():
            return _explain_work(data)
        case _:
            return ()


def answer_line(data: EquivalentFractionsQuestionData, choices: bool, tiles: bool = False) -> bool:
    """Return whether a written question's answer goes on a line after everything else: a
    two fractions question asked in words."""
    if choices or tiles:
        return False
    return isinstance(data, TwoQuestionData) and data.form in (TwoForm.ASK, TwoForm.READ)


def solution(data: EquivalentFractionsQuestionData) -> Pieces:
    """Return the answer key's entry: the answer, and why, its fractions written as the question
    writes them."""
    match data:
        case ShowQuestionData():
            entry: Pieces = (data.given, " = ", data.answer)
            if data.others:
                works = "works" if len(data.others) == 1 else "work"
                return (*entry, " (", *_listed(data.others, " and "), f" also {works})")
            return entry
        case ModelsQuestionData():
            first, second = data.answer
            pair = (data.fractions[first], " = ", data.fractions[second])
            if data.pictures:
                return (f"{MODEL_LETTERS[first]} and {MODEL_LETTERS[second]}: ", *pair)
            return pair
        case FindQuestionData():
            return _find_solution(data)
        case TwoQuestionData():
            shown, other = data.answer
            return (shown, " = ", other)
        case ExplainQuestionData():
            return _explain_solution(data)
        case _:
            assert_never(data)


def choice_pieces(data: EquivalentFractionsQuestionData, option: object) -> Pieces | None:
    """Return a written choice as written maths, or ``None`` for a picture to choose."""
    match option:
        case UnreducedFraction() | str():
            return (option,)
        case tuple() if isinstance(data, ModelsQuestionData):
            first, second = option
            if data.pictures:
                return (f"{MODEL_LETTERS[first]} and {MODEL_LETTERS[second]}",)
            return (data.fractions[first], " and ", data.fractions[second])
        case (UnreducedFraction() as first, UnreducedFraction() as second) if isinstance(
            data, TwoQuestionData
        ):
            return (first, " and ", second)
        case tuple():
            return _listed(
                tuple(each for each in option if isinstance(each, UnreducedFraction)), ", "
            )
        case Statement() if isinstance(data, ExplainQuestionData):
            return _statement(data, option)
        case PointChoice() if isinstance(data, ExplainQuestionData):
            first, second = option.fractions
            reason = _point_reason(option.reason, option.fractions)
            return (first, " and ", second, f", because both {reason}")
        case SizeChoice() if isinstance(data, ExplainQuestionData):
            return _size_text(data, option)
        case _:
            return None


# --- tiles


def tile_answer(data: EquivalentFractionsQuestionData) -> TileAnswer:
    """Return the answer as a tiles bank shows it: a show question's picture, the fraction, or
    "all of them" or "none of them"."""
    match data:
        case ShowQuestionData() if data.picture is not None:
            return data.picture
        case FindQuestionData() if data.form is FindForm.EVERY:
            return (ALL_OF_THEM if data.answer else NONE_OF_THEM,)
        case FindQuestionData():
            return (data.answer[0],)
        case TwoQuestionData():
            return (data.answer[1],)
        case _:
            raise ValueError(f"A {type(data).__name__} has no single answer for a tile.")


def equivalent_fractions_tile_question(
    data: EquivalentFractionsQuestionData,
) -> TileQuestion[TileAnswer]:
    """
    Convert a question's data to a ``TileQuestion``: the prompt is the question, written inline,
    the answer as the bank shows it, and the solution the answer key's entry, inline.
    """
    return TileQuestion(
        prompt=inline(question(data, choices=False, tiles=True)),
        answer=tile_answer(data),
        solution=inline(solution(data)),
    )


# --- wording


def noun(picture: Picture, plural: bool = False) -> str:
    """Return what a picture is called: "number line", "group", or its whole's name, "strip",
    "rectangle", "circle", a polygon's name or "figure"."""
    if isinstance(picture, FractionLine):
        name = "number line"
    elif isinstance(picture, ObjectGroup):
        name = "group"
    else:
        name = whole_name(picture.split)
    return f"{name}s" if plural else name


def _show_question(data: ShowQuestionData, tiles: bool) -> Pieces:
    """Return a show question: shade, mark, divide or choose."""
    given = data.given
    if tiles:
        return ("Find the picture that shows a fraction equivalent to ", given, ".")
    if data.form is ShowForm.CHOOSE:
        if data.given_picture is not None:
            return (
                f"{_given_shown(data.given_picture)}Which {noun(data.given_picture)} shows "
                "an equivalent fraction?",
            )
        thing = "picture" if data.picture is None else noun(data.picture)
        return (f"Which {thing} shows a fraction equivalent to ", given, "?")
    blank = data.blank
    assert blank is not None
    parts = data.answer.denominator
    line = isinstance(blank, FractionLine)
    act = "Mark and label" if line else "Shade"
    what = "a fraction" if data.form is ShowForm.OPEN else "the fraction"
    if data.given_picture is not None:
        thing = noun(blank)
        lead = _given_shown(data.given_picture)
        match data.form:
            case ShowForm.CUT if isinstance(blank, ObjectGroup):
                return (f"{lead}Shade the second group to show an equivalent fraction.",)
            case ShowForm.CUT:
                cut = _cut(blank, parts)
                where = "on it" if line else "it"
                return (
                    f"{lead}The second {thing} is {cut}. {act} {where} to show an equivalent "
                    "fraction.",
                )
            case ShowForm.NAMED:
                return (
                    f"{lead}Divide the second {thing} into {_into(blank, parts)}. Then "
                    f"{act.lower()} {'on it ' if line else 'it '}to show an equivalent fraction.",
                )
            case _:
                return (
                    f"{lead}Divide the second {thing} into a different number of equal parts. "
                    f"Then {act.lower()} {'on it ' if line else 'it '}to show an equivalent "
                    "fraction.",
                )
    match data.form:
        case ShowForm.CUT if isinstance(blank, ObjectGroup):
            objects = _objects(blank)
            return (f"Shade the {objects} to show a fraction equivalent to ", given, ".")
        case ShowForm.CUT if line:
            return (
                f"The number line is divided into {part_name(parts)}. {act} the fraction "
                "equivalent to ",
                given,
                ".",
            )
        case ShowForm.CUT:
            return (
                f"The {noun(blank)} is cut into {parts} equal parts. Shade it to show a fraction "
                "equivalent to ",
                given,
                ".",
            )
        case ShowForm.NAMED:
            tail = (
                f"{act} the fraction equivalent to "
                if line
                else "Shade it to show a fraction equivalent to "
            )
            return (f"Divide the {noun(blank)} into {_into(blank, parts)}. {tail}", given, ".")
        case _:
            tail = (
                f"{act} {what} equivalent to "
                if line
                else "Shade it to show a fraction equivalent to "
            )
            return (
                f"Divide the {noun(blank)} into a different number of equal parts. {tail}",
                given,
                ".",
            )


def _given_shown(picture: Picture) -> str:
    """Return what a question says of a given fraction drawn: "The star on the number line shows
    a fraction. ", or "The first circle shows a fraction. "."""
    if isinstance(picture, FractionLine):
        return "The star on the first number line shows a fraction. "
    return f"The first {noun(picture)} shows a fraction. "


def _cut(blank: Picture, parts: int) -> str:
    """Return how a whole to shade or a line to mark is already divided."""
    if isinstance(blank, FractionLine):
        return f"divided into {part_name(parts)}"
    return f"cut into {parts} equal parts"


def _into(blank: Picture, parts: int) -> str:
    """Return what a whole or a line is to be divided into: "3 equal parts", "eighths"."""
    return part_name(parts) if isinstance(blank, FractionLine) else f"{parts} equal parts"


def _objects(group: ObjectGroup) -> str:
    """Return the plural name of a group's objects."""
    return OBJECT_NAMES[group.kind][1]


def _models_question(data: ModelsQuestionData, choices: bool) -> str:
    """Return a models question: circle, or choose, the two equivalent models or fractions."""
    if not data.pictures:
        return (
            "Which two fractions are equivalent?"
            if choices
            else ("Circle the two fractions that are equivalent.")
        )
    first = data.pictures[0]
    things = "number lines" if isinstance(first, FractionLine) else "models"
    if choices:
        return f"Which two {things} show equivalent fractions?"
    return f"Circle the letters of the two {things} that show equivalent fractions."


def _use(data: FindQuestionData) -> str:
    """Return what a find question says first about its wall or pictures, or nothing."""
    if data.wall is not None:
        return USE_WALL
    if data.pictures:
        if isinstance(data.pictures[0], FractionLine):
            return "Use the number lines. "
        return "Use the models. "
    return ""


def _box(data: FindQuestionData) -> FractionBlank:
    """Return a box question's answer with its missing number left out, in its style."""
    answer = data.answer[0]
    if data.missing_numerator:
        return FractionBlank(None, answer.denominator, answer.style)
    return FractionBlank(answer.numerator, None, answer.style)


def _find_question(data: FindQuestionData, choices: bool, tiles: bool) -> Pieces:
    """Return a find question."""
    use = _use(data)
    given = data.given
    match data.form:
        case FindForm.BOX if tiles:
            return (f"{use}Find the fraction that completes ", given, " = ", _box(data), ".")
        case FindForm.BOX:
            return (f"{use}Write the missing number.",)
        case FindForm.WHICH:
            return (f"{use}Which fraction is equivalent to ", given, "?")
        case FindForm.LIST:
            return (f"{use}Which list shows only fractions equivalent to ", given, "?")
        case FindForm.EVERY if tiles:
            return (
                "Which of these are equivalent to ",
                given,
                ": ",
                *_listed(data.fractions, ", "),
                "?",
            )
        case FindForm.EVERY if choices:
            return ("Which fraction is equivalent to ", given, "?")
        case FindForm.EVERY:
            return ("Circle every fraction equivalent to ", given, ".")
        case _:
            assert_never(data.form)


def _find_solution(data: FindQuestionData) -> Pieces:
    """Return a find question's key: the fraction or list, or those equivalent, if any."""
    given = data.given
    if data.form is FindForm.EVERY:
        if not data.answer:
            return ("none of them is equivalent to ", given)
        if len(data.answer) == 1:
            return (data.answer[0], " = ", given)
        return (*_listed(data.answer, " and "), ": each is equivalent to ", given)
    if data.form is FindForm.LIST:
        return (*_listed(data.answer, ", "), ": each is equivalent to ", given)
    return (given, " = ", data.answer[0])


def _subject(data: TwoQuestionData) -> str:
    """Return what a two fractions question is about: "Point P", or "The shaded part of the
    rectangle"."""
    if data.letter is not None:
        return f"Point {data.letter}"
    return f"The shaded part of the {noun(data.picture)}"


def _two_question(data: TwoQuestionData, choices: bool, tiles: bool) -> Pieces:
    """Return a two fractions question, in its form."""
    shown, other = data.answer
    subject = _subject(data)
    point = data.letter is not None
    shows = "can represent" if point else "shows"
    lower = subject[0].lower() + subject[1:]
    match data.form:
        case TwoForm.BLANKS:
            return (
                f"{subject} {shows} ",
                FractionBlank(None, shown.denominator, shown.style),
                " and ",
                FractionBlank(None, other.denominator, other.style),
                ".",
            )
        case TwoForm.TOP:
            blank = FractionBlank(None, other.denominator, other.style)
            return (f"{subject} {shows} ", shown, " and ", blank, ".")
        case TwoForm.BOTTOM:
            blank = FractionBlank(other.numerator, None, other.style)
            return (f"{subject} {shows} ", shown, " and ", blank, ".")
        case TwoForm.ASK:
            also = "can it also represent" if point else "does it also show"
            return (
                f"{subject} {shows} ",
                shown,
                f". What fraction in {part_name(other.denominator)} {also}?",
            )
        case TwoForm.READ:
            verb = "can represent" if point else "shows"
            return (f"Write the fraction in {part_name(other.denominator)} that {lower} {verb}.",)
        case TwoForm.PAIRS:
            if point:
                return (f"Which two fractions can point {data.letter} represent?",)
            return (f"Which two fractions does {lower} show?",)
        case TwoForm.SELECT:
            if point:
                return (f"Which two fractions can point {data.letter} represent? Choose two.",)
            return (f"Which two fractions does {lower} show? Choose two.",)
        case TwoForm.EVERY:
            if point:
                return (f"Which fraction can point {data.letter} represent?",)
            return (f"Which fraction does {lower} show?",)
        case _:
            assert_never(data.form)


# --- explain


def _story(data: ExplainQuestionData) -> Story:
    """Return an explain question's story."""
    assert data.story is not None
    return (DISTANCE_STORIES if data.unit is not None else WHOLE_STORIES)[data.story]


def _story_pieces(data: ExplainQuestionData) -> Pieces:
    """Return a story's two sentences, a fraction each."""
    story = _story(data)
    assert data.names is not None
    pieces: list[Piece] = []
    for index, (name, fraction) in enumerate(zip(data.names, data.fractions, strict=True)):
        unit = "" if data.unit is None else UNIT_NAMES[data.unit][0]
        size = " the same size" if index and data.unit is None else ""
        sentence = story.sentence.replace("{name}", name).replace("{size}", size)
        before, after = sentence.replace("{unit}", unit).split("{fraction}")
        pieces += [" " if index else "", before, fraction, after]
    return merge_pieces(pieces)


def _both(data: ExplainQuestionData) -> str:
    """Return the two people of a story, as the question names them."""
    assert data.names is not None
    first, second = data.names
    return _story(data).both.format(first=first, second=second)


def _verdict(story: Story, same: bool) -> str:
    """Return a story's statement that both are, or aren't, the same: "They ate the same
    amount"."""
    if same:
        return f"{story.theirs} {story.past} {story.amount}"
    return f"{story.theirs} did not {story.base} {story.amount}"


def _claim(data: ExplainQuestionData) -> Pieces:
    """Return the second person's claim, as they say it."""
    story = _story(data)
    first, second = data.fractions
    same = f"{story.ours} {story.past} {story.amount}, because "
    match data.claim:
        case Claim.SAME:
            return (same, first, " and ", second, " are equivalent.")
        case Claim.MORE_TOP:
            tops = f"{second.numerator} is more than {first.numerator}"
            return (f"{story.mine} {story.past} {story.more}, because {tops}.",)
        case Claim.SAME_TOP:
            return (f"{same}both fractions have a numerator of {first.numerator}.",)
        case Claim.DIFFERENT:
            different = f"{story.ours} did not {story.base} {story.amount}, because "
            return (different, first, " and ", second, " are not equivalent.")
        case None:
            raise ValueError("A claim question needs a claim.")
        case _:
            assert_never(data.claim)


def _claims_same(claim: Claim | None) -> bool:
    """Return whether a claim says the two are the same."""
    return claim in (Claim.SAME, Claim.SAME_TOP)


def _explain_question(data: ExplainQuestionData, choices: bool) -> Pieces:
    """Return an explain question."""
    circle = "Circle the words that make the sentence true."
    match data.kind:
        case ExplainKind.PAIR:
            line = isinstance(data.pictures[0], FractionLine)
            if choices:
                about = "points A and B" if line else "the models"
                return (f"Which statement about {about} is true?",)
            which = "point A and point B show" if line else "each model shows"
            return (f"Write the fraction {which}. Then {circle[0].lower()}{circle[1:]}",)
        case ExplainKind.POINT:
            letter = _point_letter(data)
            if choices:
                return (f"Which two fractions can point {letter} represent, and why?",)
            return (
                f"Write two fractions point {letter} can represent. Then "
                f"{circle[0].lower()}{circle[1:]}",
            )
        case ExplainKind.SAME_SIZE:
            first, second = data.fractions
            asked = (
                "Shape A has ",
                first,
                " shaded. Shape B has ",
                second,
                " shaded. Is the same amount shaded?",
            )
            return asked if choices else merge_pieces((*asked, f" {circle}"))
        case ExplainKind.STORY:
            story = _story(data)
            did = f" Did {_both(data)} {story.base} {story.amount}?"
            return merge_pieces((*_story_pieces(data), did if choices else f"{did} {circle}"))
        case ExplainKind.CLAIM:
            assert data.names is not None
            claimant = data.names[1]
            right = f'" Is {claimant} right?' + ("" if choices else f" {circle}")
            said = (f' {claimant} says, "', *_claim(data), right)
            return merge_pieces((*_story_pieces(data), *said))
        case _:
            assert_never(data.kind)


def _point_letter(data: ExplainQuestionData) -> str:
    """Return the letter of an explain question's one point."""
    line = data.pictures[0]
    assert isinstance(line, FractionLine) and line.points
    return line.points[0].letter or ""


def _explain_work(data: ExplainQuestionData) -> tuple[Pieces, ...]:
    """Return a written explain question's lines: blanks for the fractions, and the sentence
    with words to circle."""
    reasons: list[Piece] = []
    for index, each in enumerate(data.offered):
        reasons += [" / " if index else "", *_reason(data, each)]
    offered = merge_pieces(reasons)
    match data.kind:
        case ExplainKind.PAIR:
            blanks = f"A: {ANSWER_BLANK}{WIDE_GAP}B: {ANSWER_BLANK}"
            sentence = ("The fractions ( are / are not ) equivalent, because ( ", *offered, " ).")
            return ((blanks,), merge_pieces(sentence))
        case ExplainKind.POINT:
            letter = _point_letter(data)
            return (
                (f"Point {letter} can represent {ANSWER_BLANK} or {ANSWER_BLANK}.",),
                merge_pieces(("The two fractions are equal because they both ( ", *offered, " ).")),
            )
        case ExplainKind.SAME_SIZE:
            return (("( Yes / No ). The shapes are ( the same size / different sizes ).",),)
        case ExplainKind.STORY:
            story = _story(data)
            same, different = _verdict(story, True), _verdict(story, False)
            return (merge_pieces((f"( {same} / {different} ), because ( ", *offered, " ).")),)
        case ExplainKind.CLAIM:
            return (merge_pieces(("( Yes / No ), because ( ", *offered, " ).")),)
        case _:
            assert_never(data.kind)


def _statement(data: ExplainQuestionData, statement: Statement) -> Pieces:
    """Return a statement as its choice writes it."""
    reason = _reason(data, statement.reason, choice=True)
    match data.kind:
        case ExplainKind.STORY:
            head = f"{_verdict(_story(data), statement.equivalent)}, because "
        case ExplainKind.CLAIM:
            yes = statement.equivalent == _claims_same(data.claim)
            head = f"{'Yes' if yes else 'No'}, because "
        case _:
            are = "are" if statement.equivalent else "are not"
            head = f"The fractions {are} equivalent, because "
    return merge_pieces((head, *reason, "."))


def _parts(count: int) -> str:
    """Return "1 part" or "3 parts"."""
    return f"{count} part" if count == 1 else f"{count} parts"


def _reason(data: ExplainQuestionData, reason: Reason, choice: bool = False) -> Pieces:
    """Return a reason as a statement or the sentence to circle words in writes it: about the
    models or the points for two pictures, about the fractions in a story, or why two fractions
    name one point."""
    if data.kind is ExplainKind.POINT:
        return (_point_reason(reason, data.fractions),)
    if data.kind in (ExplainKind.STORY, ExplainKind.CLAIM):
        return _story_reason(data, reason)
    return (_model_reason(data, reason, choice),)


def _model_reason(data: ExplainQuestionData, reason: Reason, choice: bool) -> str:
    """Return a reason about two models, or two points on number lines."""
    first, second = data.fractions
    line = isinstance(data.pictures[0], FractionLine)
    more = "B" if second.numerator > first.numerator else "A"
    above = first.value > HALF
    match reason:
        case Reason.SAME_AMOUNT if line:
            return "the points are the same distance from 0"
        case Reason.SAME_AMOUNT:
            return "the same amount of each whole is shaded"
        case Reason.DIFFERENT_AMOUNT if line:
            return "the points are different distances from 0"
        case Reason.DIFFERENT_AMOUNT:
            return "different amounts of the wholes are shaded"
        case Reason.SHADED_COUNTS if line:
            return (
                f"point A is {_parts(first.numerator)} from 0 and point B is "
                f"{_parts(second.numerator)} from 0"
            )
        case Reason.SHADED_COUNTS:
            return (
                f"model A has {_parts(first.numerator)} shaded and model B has "
                f"{_parts(second.numerator)} shaded"
            )
        case Reason.PART_COUNTS if not choice:
            return f"the {'lines' if line else 'models'} have different numbers of parts"
        case Reason.PART_COUNTS:
            thing = "line" if line else "model"
            return (
                f"{thing} A has {_parts(first.denominator)} and {thing} B has "
                f"{_parts(second.denominator)}"
            )
        case Reason.SAME_SHADED if line:
            return f"both points are {_parts(first.numerator)} from 0"
        case Reason.SAME_SHADED:
            return f"both models have {_parts(first.numerator)} shaded"
        case Reason.SAME_SIDE if line:
            nearer = "closer to 1 than to 0" if above else "closer to 0 than to 1"
            return f"both points are {nearer}"
        case Reason.SAME_SIDE:
            return f"both models are {'more' if above else 'less'} than half shaded"
        case Reason.MORE_SHADED if line:
            return f"point {more} is more parts from 0"
        case Reason.MORE_SHADED:
            return f"model {more} has more parts shaded"
        case Reason.SAME_PARTS:
            return f"both have {first.denominator} equal parts"
        case _:
            assert_never(reason)


def _story_reason(data: ExplainQuestionData, reason: Reason) -> Pieces:
    """Return a reason about a story's fractions."""
    first, second = data.fractions
    distance = data.unit is not None
    half = UnreducedFraction(1, 2, first.style)
    match reason:
        case Reason.SAME_AMOUNT:
            how = "the same distance from 0" if distance else "the same part of a whole"
            return (first, " and ", second, f" are {how}")
        case Reason.DIFFERENT_AMOUNT:
            how = "different distances from 0" if distance else "different parts of a whole"
            return (first, " and ", second, f" are {how}")
        case Reason.SHADED_COUNTS:
            more, fewer = (second, first) if second.numerator > first.numerator else (first, second)
            return (
                more,
                f" has {_parts(more.numerator)} and ",
                fewer,
                f" has only {fewer.numerator}",
            )
        case Reason.PART_COUNTS:
            bottoms = f"{first.denominator} and {second.denominator}"
            return (f"the fractions have different denominators, {bottoms}",)
        case Reason.SAME_SHADED:
            return (f"both fractions have a numerator of {first.numerator}",)
        case Reason.SAME_SIDE:
            return (f"both fractions are {'more' if first.value > HALF else 'less'} than ", half)
        case Reason.MORE_SHADED:
            more, fewer = (second, first) if second.numerator > first.numerator else (first, second)
            return (more, " has more parts than ", fewer)
        case Reason.SAME_PARTS:
            return (f"both have {first.denominator} equal parts",)
        case _:
            assert_never(reason)


def _point_reason(reason: Reason, fractions: tuple[UnreducedFraction, UnreducedFraction]) -> str:
    """Return a reason two fractions name one point, true or not: "are halfway between 0 and
    1", "have 6 equal parts", "are 3 parts from 0"."""
    first, second = fractions
    match reason:
        case Reason.SAME_AMOUNT if first.value == HALF and second.value == HALF:
            return "are halfway between 0 and 1"
        case Reason.SAME_AMOUNT:
            return "are the same distance from 0"
        case Reason.SAME_PARTS:
            return f"have {first.denominator} equal parts"
        case Reason.SAME_SHADED:
            return f"are {_parts(first.numerator)} from 0"
        case _:
            raise ValueError(f"Two fractions of one point aren't explained by {reason}.")


def _size_text(data: ExplainQuestionData, choice: SizeChoice) -> Pieces:
    """Return a statement about two wholes drawn to scale, as its choice writes it."""
    first, second = data.fractions
    match choice.reason:
        case SizeReason.SAME_SIZE:
            return ("Yes. The shapes are the same size, with the same fraction shaded.",)
        case SizeReason.DIFFERENT_SIZES:
            return ("No. The shapes are different sizes, so the shaded parts are too.",)
        case SizeReason.SAME_FRACTION if first == second:
            return ("Yes. Any two shapes with ", first, " shaded have the same amount of shading.")
        case SizeReason.SAME_FRACTION:
            return (
                "Yes. ",
                first,
                " and ",
                second,
                " are equivalent, so the shaded parts are the same.",
            )
        case SizeReason.SAME_AMOUNT:
            return ("Yes. The shaded parts are the same size, but the fractions differ.",)
        case SizeReason.NOT_EQUIVALENT:
            return (
                "No. ",
                first,
                " and ",
                second,
                " are not equivalent, so different amounts are shaded.",
            )
        case SizeReason.LOOK_DIFFERENT:
            return ("No. The shapes look different, so the shaded parts can't be the same size.",)
        case SizeReason.MORE_PARTS:
            more = "B" if second.denominator > first.denominator else "A"
            return (f"No. Shape {more} has more parts, so its fraction is greater.",)
        case _:
            assert_never(choice.reason)


def _explain_solution(data: ExplainQuestionData) -> Pieces:
    """Return an explain question's key: the right statement, and the fractions."""
    answer = data.answer
    first, second = data.fractions
    match answer:
        case SizeChoice():
            sizes = [
                _units(each, each.parts) for each in data.pictures if isinstance(each, AreaModel)
            ]
            if answer.reason is SizeReason.SAME_AMOUNT:
                shaded = _units(data.pictures[0], first.numerator)
                unequal = " \N{NOT EQUAL TO} "
                return (
                    f"Yes: each has {shaded} shaded, all the same size, though ",
                    first,
                    unequal,
                    second,
                )
            if answer.same:
                return (
                    f"Yes: both shapes are {sizes[0]}, and the same fraction of each is shaded",
                )
            return (f"No: the shapes are different sizes ({sizes[0]} and {sizes[1]})",)
        case PointChoice():
            return (
                first,
                " and ",
                second,
                f": both {_point_reason(answer.reason, answer.fractions)}",
            )
        case Statement():
            sign = " = " if answer.equivalent else " \N{NOT EQUAL TO} "
            return merge_pieces((first, sign, second, ". ", *_statement(data, answer)))
        case _:
            assert_never(answer)


def _units(picture: Picture, count: int) -> str:
    """Return ``count`` of the parts a whole drawn to scale is made of: "4 squares", or "1
    triangle" of a hexagon."""
    grid = isinstance(picture, AreaModel) and isinstance(picture.split, Grid)
    unit = "square" if grid else "triangle"
    return f"{count} {unit}" if count == 1 else f"{count} {unit}s"


def _spaced(fractions: tuple[UnreducedFraction, ...]) -> Pieces:
    """Return fractions to circle, spaced out in a row."""
    pieces: list[Piece] = []
    for index, fraction in enumerate(fractions):
        if index:
            pieces.append(WIDE_GAP)
        pieces.append(fraction)
    return tuple(pieces)


def _listed(fractions: tuple[UnreducedFraction, ...], last: str) -> Pieces:
    """Return fractions as a list, "2/4, 3/6, 4/8", with ``last`` before the last of them."""
    pieces: list[Piece] = []
    for index, fraction in enumerate(fractions):
        if index:
            pieces.append(last if index == len(fractions) - 1 else ", ")
        pieces.append(fraction)
    return tuple(pieces)
