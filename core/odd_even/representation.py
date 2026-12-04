"""
What an odd and even question shows: its question, the wording of its options, and the answer
key's entry.
"""

from collections.abc import Iterable

from core.drawn_objects import OBJECT_NAMES
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    PairsAnswer,
    Parity,
    ParityAnswer,
    QuestionType,
    RowQuestionData,
    Statement,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
    Wording,
    parity,
)
from core.question import BLANK

ODD_EVEN_NAME = "Odd and Even Numbers"
QUESTION_TYPE_NAMES = {
    QuestionType.PAIR_UP: "Loop objects in pairs",
    QuestionType.IN_PAIRS: "Count objects shown in pairs",
    QuestionType.DRAW: "Draw a number in pairs",
    QuestionType.BLOCKS: "Read base-ten blocks",
    QuestionType.WHICH_PICTURE: "Find the picture with an even or odd count",
    QuestionType.ROW: "Circle even or odd under each number",
    QuestionType.STATEMENT: "Explain why a number is even or odd",
    QuestionType.WHICH_NUMBER: "Find the even or odd numbers",
    QuestionType.WHICH_LIST: "Find the even or odd numbers in a picture",
    QuestionType.MISSING_DIGIT: "Find a missing ones digit",
    QuestionType.STORY: "Decide whether a group pairs up",
}
EXPLAIN = "Explain how you know."  # after a written statement or story question
# The name of each place, from the ones up, as a statement's reason writes it
PLACE_NAMES = (
    "ones",
    "tens",
    "hundreds",
    "thousands",
    "ten thousands",
    "hundred thousands",
    "millions",
)

# Any odd and even question's data
type OddEvenQuestionData = (
    CountPictureQuestionData
    | DrawQuestionData
    | BlocksQuestionData
    | WhichPictureQuestionData
    | RowQuestionData
    | StatementQuestionData
    | WhichNumberQuestionData
    | WhichListQuestionData
    | MissingDigitQuestionData
    | StoryQuestionData
)


def question(data: OddEvenQuestionData, choices: bool) -> str:
    """
    Return the question, as exams word it where they ask it, worded for lettered choices with
    ``choices``, else for a written answer. Pictures, and numbers to choose from or mark, such as
    a row's, are drawn below it, not written in it; a missing digit's box is ``BLANK``.
    """
    match data:
        case CountPictureQuestionData():
            plural = OBJECT_NAMES[data.kind][1]
            asked = f"How many {plural}? Circle even or odd."
            return asked if data.paired else f"Loop the {plural} in pairs. {asked}"
        case DrawQuestionData():
            plural = OBJECT_NAMES[data.kind][1]
            return f"Draw {data.count} {plural} in pairs. Is {data.count} even or odd?"
        case BlocksQuestionData():
            return "What number do the base-ten blocks show? Circle even or odd."
        case WhichPictureQuestionData():
            shows = f"an {data.asked} number of {OBJECT_NAMES[data.kind][1]}"
            if choices:
                return f"Which picture shows {shows}?"
            return f"Circle each picture that shows {shows}."
        case RowQuestionData():
            return "Circle even or odd under each number."
        case StatementQuestionData():
            if choices:
                return f"Which statement about the number {data.number:,} is true?"
            return f"Is {data.number:,} even or odd? {EXPLAIN}"
        case WhichNumberQuestionData():
            if choices:
                return f"Which number is {data.asked}?"
            return f"Circle the {data.asked} numbers."
        case WhichListQuestionData():
            story = data.story
            rule = story.rule.format(name=data.name, asked=data.asked)
            asked = story.question if choices else story.instruction
            setup = story.setup.format(name=data.name)
            return f"{setup} {rule} {asked.format(name=data.name)}"
        case MissingDigitQuestionData():
            shown = missing_digit_text(data.prefix)
            if choices:
                return f"Which digit can go in the box to make {shown} {data.asked}?"
            return f"Write a digit in the box to make {shown} {data.asked}."
        case StoryQuestionData():
            pairs = data.story
            setup = pairs.setup.format(name=data.name, n=data.number)
            asked = pairs.anyone_left if data.left_over else pairs.everyone
            return f"{setup} {asked}" if choices else f"{setup} {asked} {EXPLAIN}"


def missing_digit_text(prefix: int) -> str:
    """Return the number with ``prefix``'s digits and a box for its ones digit: "52□", "1,00□"."""
    return f"{prefix * 10:,}"[:-1] + BLANK


def statement_text(statement: Statement) -> str:
    """
    Return a statement as exams word it: "It is odd because the digit in the ones place is odd.",
    "It is even because it can be divided by 2 evenly."
    """
    if statement.place is None:
        if statement.wording is Wording.DIVIDED:
            can = "can" if statement.divisible else "cannot"
            fact = f"it {can} be divided by {statement.divisor} evenly"
        else:
            fact = f"it is {_divisible(statement)}"
    else:
        digit = f"the digit in the {PLACE_NAMES[statement.place]} place"
        if statement.wording is Wording.PARITY:
            fact = f"{digit} is {Parity.EVEN if statement.divisible else Parity.ODD}"
        else:
            fact = f"{digit} is {_divisible(statement)}"
    return f"It is {statement.says} because {fact}."


def list_text(numbers: Iterable[int]) -> str:
    """Return numbers on objects as a list option writes them, without commas in them, as the
    objects show them: "21, 25, 1033"."""
    return ", ".join(map(str, numbers))


def story_answer_text(data: StoryQuestionData, option: ParityAnswer | PairsAnswer) -> str:
    """Return a pair story's option: "No, because 23 is odd.", "No: 11 pairs and 1 left
    over."."""
    yes = "Yes" if option.yes else "No"
    if isinstance(option, ParityAnswer):
        return f"{yes}, because {data.number:,} is {option.parity}."
    return f"{yes}: {_pairs(option.pairs, option.left_over)}."


def solution(data: OddEvenQuestionData) -> str:
    """
    Return the answer key's entry, after the correct letters for lettered choices: the answer,
    with the pairs or the digit that show it.
    """
    match data:
        case CountPictureQuestionData():
            return f"{data.count}, {_split(data.count)}"
        case DrawQuestionData():
            return f"{data.count} {OBJECT_NAMES[data.kind][1]}, {_split(data.count)}"
        case BlocksQuestionData():
            return f"{data.number}, {parity(data.number)}: {_blocks_reason(data.number)}"
        case WhichPictureQuestionData():
            counts = [data.counts[index] for index in data.answer]
            return f"{_listed(map(str, counts))} {OBJECT_NAMES[data.kind][1]}"
        case RowQuestionData():
            return ", ".join(
                f"{number:,}: {kind}"
                for number, kind in zip(data.numbers, data.answer, strict=True)
            )
        case StatementQuestionData():
            ones = data.number % 10
            return f"{data.answer}: the digit in the ones place, {ones}, is {data.answer}"
        case WhichNumberQuestionData():
            return _listed(f"{number:,}" for number in data.answer)
        case WhichListQuestionData():
            return list_text(data.answer)
        case MissingDigitQuestionData():
            return f"any of {_listed(map(str, data.answer), 'or')}"
        case StoryQuestionData():
            kind = parity(data.number)
            happens = data.story.left if kind is Parity.ODD else data.story.paired
            yes = "Yes" if data.answer else "No"
            return f"{yes}: {data.number:,} is {kind}, so {happens}."


def _divisible(statement: Statement) -> str:
    """Return "divisible by 2" or "not divisible by 2", with the statement's divisor."""
    return f"{'' if statement.divisible else 'not '}divisible by {statement.divisor}"


def _pairs(pairs: int, left_over: int) -> str:
    """Return a split into pairs: "11 pairs and 1 left over", "12 pairs"."""
    made = f"{pairs} {'pair' if pairs == 1 else 'pairs'}"
    return f"{made} and {left_over} left over" if left_over else made


def _split(number: int) -> str:
    """Return a number's parity and how it splits into pairs: "odd: 7 pairs and 1 left over"."""
    return f"{parity(number)}: {_pairs(*divmod(number, 2))}"


def _blocks_reason(number: int) -> str:
    """
    Return why base-ten blocks show an even or odd number: each ten and hundred makes pairs, so
    only the ones decide, as in "the tens make pairs, and 7 ones make 3 pairs and 1 left over".
    """
    tens = "hundreds and tens" if number >= 100 else "tens"
    ones = number % 10
    if ones == 0:
        return f"the {tens} make pairs, and there are no ones"
    if ones == 1:
        return f"the {tens} make pairs, and 1 one is left over"
    return f"the {tens} make pairs, and {ones} ones make {_pairs(*divmod(ones, 2))}"


def _listed(items: Iterable[str], joiner: str = "and") -> str:
    """Return items as a list in a sentence: "A", "A and B", "A, B or C"."""
    names = list(items)
    return f" {joiner} ".join(filter(None, (", ".join(names[:-1]), names[-1]))) if names else ""
