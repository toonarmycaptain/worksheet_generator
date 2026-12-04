"""
PDF worksheets of odd and even questions, with an optional answer key page.

Each problem is its number and question, then what the student answers on:
- a picture of objects, loose or in two rows, or base-ten blocks, then a line for the count and
  "even" and "odd" to circle one of; or an empty box to draw in, then "even" and "odd";
- four pictures in frames, to circle, or lettered to choose from: side by side when loose, one
  under another when in two rows;
- a row of numbers, with "even" and "odd" under each to circle one of, or to circle some of: in
  two rows when one row has no room for them;
- six numbered objects, then lettered lists or an answer line;
- a number with a box for its missing digit, large, to write in;
- lettered choices, in a row when every one fits its share of the width, else one under
  another; or answer lines to explain.

When base-ten blocks are on the sheet, their key heads the first page. A problem that would run
past the bottom margin starts on the next page.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil
from typing import Any, BinaryIO

from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.base_ten_blocks import BlocksDiagram, base_ten_blocks
from core.drawn_objects import DrawnObject
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    OddEvenQuestion,
    Parity,
    RowQuestionData,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
)
from core.odd_even.representation import (
    OddEvenQuestionData,
    list_text,
    missing_digit_text,
    question,
    solution,
    statement_text,
    story_answer_text,
)
from core.question import MultipleChoice
from render.pdf.graphics.base_ten_blocks import (
    BLOCKS_KEY_HEIGHT,
    COLOUR_BLOCKS,
    GREY_BLOCKS,
    BlockColours,
    blocks_height,
    draw_blocks,
    draw_blocks_key,
)
from render.pdf.graphics.common import OUTLINE_COLOUR
from render.pdf.graphics.objects import draw_object
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    MARGIN,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    draw_text,
    make_room,
    new_pdf,
    start_page,
    wrap,
)

QUESTION_SIZE = 12  # every problem's text, its choices and the words to circle
QUESTION_LINE_HEIGHT = 15
NUMBER_WIDTH = 24  # from a problem's number to its text
TEXT_WIDTH = CONTENT_WIDTH - NUMBER_WIDTH
BELOW_GAP = 10  # from the question's last line down to the top of what is under it
PROBLEM_GAP = 26  # from the bottom of a problem down to the next problem's baseline
KEY_RAISE = QUESTION_SIZE  # from the first baseline up to the top of the base-ten blocks' key

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_MARGIN = 16  # the least gap between a choice in a row and the next choice's letter
CHOICE_GAP = 6  # between two choices one under another

OBJECT_SHARE = 0.66  # an object's side, as a share of the step from one object to the next
GROUP_STEP = 36  # from one object to the next in a picture to count
PAIR_ROW_GAP = 3  # between a picture's two rows, less than across, so each pair reads as one
# How far each object in a loose group sits off its place, across and down, as shares of the
# step, in turn: enough to look scattered, too little for neighbours to touch
SCATTER = (
    (0.1, -0.12),
    (-0.14, 0.08),
    (0.12, 0.14),
    (-0.06, -0.14),
    (0.14, 0.04),
    (-0.12, -0.04),
    (0.04, 0.12),
)
PICTURE_GAP = 12  # from a picture down to what is under it

PICTURES_STEP = 18  # from one object to the next in a loose picture to choose from
PICTURES_PAIRED_STEP = 24  # the most from one pair to the next in a paired picture to choose from
FRAME_GAP = 12  # between two pictures' frames
FRAME_PADDING = 6  # from a frame in to its picture
FRAME_RADIUS = 4
FRAME_COLOUR = HexColor("#a0aec0")  # light grey
LETTER_DROP = 4  # from a frame's middle down to its letter's baseline, beside it

COUNT_ROW_DROP = 22  # from the top of the space under a picture down to the count line
COUNT_ROW_HEIGHT = COUNT_ROW_DROP + 4  # down to the bottom of "even" and "odd"
COUNT_LINE_LENGTH = 110
WORDS_GAP = 30  # from the count line's end to "even"
WORD_SPACING = 54  # from the start of "even" to the start of "odd"
DRAW_BOX_HEIGHT = 120  # the box to draw in, as wide as the text

ROW_NUMBER_SIZE = 14  # the numbers in a row to circle or mark
ROW_NUMBER_HEIGHT = 18  # from the top of a row of numbers down to below their baseline
ROW_NUMBER_MARGIN = 8  # the least gap between two numbers in a row
ROW_GAP = 14  # between two rows of numbers
WORD_SIZE = 10  # "even" and "odd" under each number, to circle one of
WORD_LINE_HEIGHT = 13
WORD_GAP = 6  # from a number down to its words

NUMBERED_SIZE = 66  # each numbered object in a list's picture

MISSING_SIZE = 22  # a missing digit's number, under its written question
MISSING_BOX = 30  # the box to write its digit in

ANSWER_LINE_DROP = 24  # from the top of an answer line's space down to the line
ANSWER_LINE_GAP = 26  # between two answer lines
EXPLAIN_LINES = 3  # to say even or odd and why, or whether a group pairs up and why


@dataclass(frozen=True)
class _Group:
    """
    Where a picture's objects go: ``places``, each object's top-left corner as an offset right
    and down from the picture's, each a square ``size`` wide, in a picture ``width`` wide and
    ``height`` high.
    """

    places: tuple[tuple[float, float], ...]
    size: float
    width: float
    height: float


def render_odd_even_worksheet(
    questions: Sequence[OddEvenQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    black_and_white: bool = False,
) -> None:
    """
    Render odd and even problems, and the answer key if requested, to ``path``. Base-ten blocks
    are grey when ``black_and_white`` is set.

    The answer key gives each problem's answer, after the correct letter for lettered choices,
    with the pairs or the digit that show it. ``path`` is a filename or a binary file-like
    object.
    """
    colours = GREY_BLOCKS if black_and_white else COLOUR_BLOCKS
    pdf = new_pdf(path, header.title)
    y = start_page(pdf, header)
    if any(isinstance(each.data, BlocksQuestionData) for each in questions):
        top = y + KEY_RAISE
        draw_blocks_key(pdf, MARGIN, top, colours)
        y = top - BLOCKS_KEY_HEIGHT - PROBLEM_GAP
    for number, each in enumerate(questions, start=1):
        y = _draw_problem(pdf, header, number, each, y, colours)
    if answer_key:
        draw_answer_key(pdf, header, [_solution(each) for each in questions])
    pdf.save()


def _solution(each: OddEvenQuestion) -> str:
    """Return the answer key's entry, after the correct letter for lettered choices."""
    entry = solution(each.data)
    if isinstance(each.response, MultipleChoice):
        return f"{correct_letters(each.response)}) {entry}"
    return entry


def _draw_problem(
    pdf: Canvas,
    header: Header,
    number: int,
    each: OddEvenQuestion,
    y: float,
    colours: BlockColours,
) -> float:
    """
    Draw a problem from baseline ``y``, moving to a new page first if it won't fit, and return
    the next problem's baseline. Base-ten blocks are drawn in ``colours``.
    """
    choices = isinstance(each.response, MultipleChoice)
    lines = wrap(question(each.data, choices), QUESTION_SIZE, TEXT_WIDTH, sums=False)
    texts = _choice_texts(each)
    below = _below_height(each, texts)
    y = make_room(pdf, header, y, (len(lines) - 1) * QUESTION_LINE_HEIGHT + BELOW_GAP + below)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(MARGIN, y, f"{number}.")
    for line in lines:
        draw_text(pdf, MARGIN + NUMBER_WIDTH, y, line, QUESTION_SIZE)
        y -= QUESTION_LINE_HEIGHT
    # below the last line's baseline, leaving room for its descenders
    top = y + QUESTION_LINE_HEIGHT - BELOW_GAP
    _draw_below(pdf, each, texts, MARGIN + NUMBER_WIDTH, top, colours)
    return top - below - PROBLEM_GAP


def _choice_texts(each: OddEvenQuestion) -> list[str]:
    """Return the problem's lettered choices as written, or none if it has none or they are
    pictures."""
    response = each.response
    if not isinstance(response, MultipleChoice) or isinstance(each.data, WhichPictureQuestionData):
        return []
    return [_option_text(each.data, option) for option in response.options]


def _option_text(data: OddEvenQuestionData, option: Any) -> str:
    """Return a choice as written: a statement, a number, a list, a story's answer or a digit."""
    match data:
        case StatementQuestionData():
            return statement_text(option)
        case WhichNumberQuestionData():
            return f"{option:,}"
        case WhichListQuestionData():
            return list_text(option)
        case StoryQuestionData():
            return story_answer_text(data, option)
    return str(option)


def _below_height(each: OddEvenQuestion, texts: Sequence[str]) -> float:
    """
    Return the height of what is under the question, from the top of the space below its last
    line: as ``_draw_below`` draws it.
    """
    data = each.data
    match data:
        case CountPictureQuestionData():
            picture = _group(data.count, data.paired, TEXT_WIDTH, GROUP_STEP).height
            return picture + PICTURE_GAP + COUNT_ROW_HEIGHT
        case DrawQuestionData():
            return DRAW_BOX_HEIGHT + PICTURE_GAP + COUNT_ROW_HEIGHT
        case BlocksQuestionData():
            return blocks_height(_diagram(data.number)) + PICTURE_GAP + COUNT_ROW_HEIGHT
        case WhichPictureQuestionData():
            return _pictures_height(data, isinstance(each.response, MultipleChoice))
        case RowQuestionData():
            return _rows_height(_number_rows(data.numbers), words=True)
        case WhichNumberQuestionData() if not texts:
            return _rows_height(_number_rows(data.numbers), words=False)
        case WhichListQuestionData():
            under = _choices_height(texts) if texts else ANSWER_LINE_DROP
            return NUMBERED_SIZE + PICTURE_GAP + under
        case MissingDigitQuestionData() if not texts:
            return MISSING_BOX
        case StatementQuestionData() | StoryQuestionData() if not texts:
            return ANSWER_LINE_DROP + (EXPLAIN_LINES - 1) * ANSWER_LINE_GAP
    return _choices_height(texts)


def _draw_below(
    pdf: Canvas,
    each: OddEvenQuestion,
    texts: Sequence[str],
    left: float,
    top: float,
    colours: BlockColours,
) -> None:
    """
    Draw what is under the question from ``top`` down, ``_below_height`` high, with base-ten
    blocks in ``colours``.
    """
    data = each.data
    match data:
        case CountPictureQuestionData():
            group = _group(data.count, data.paired, TEXT_WIDTH, GROUP_STEP)
            _draw_group(pdf, data.kind, group, left, top)
            _draw_count_row(pdf, left, top - group.height - PICTURE_GAP, line=True)
        case DrawQuestionData():
            pdf.saveState()
            pdf.setStrokeColor(OUTLINE_COLOUR)
            pdf.rect(left, top - DRAW_BOX_HEIGHT, TEXT_WIDTH, DRAW_BOX_HEIGHT)
            pdf.restoreState()
            _draw_count_row(pdf, left, top - DRAW_BOX_HEIGHT - PICTURE_GAP, line=False)
        case BlocksQuestionData():
            diagram = _diagram(data.number)
            draw_blocks(pdf, left, top, diagram, colours, note=False)
            under = top - blocks_height(diagram) - PICTURE_GAP
            _draw_count_row(pdf, left, under, line=True)
        case WhichPictureQuestionData():
            _draw_pictures(pdf, data, isinstance(each.response, MultipleChoice), left, top)
        case RowQuestionData():
            _draw_number_rows(pdf, _number_rows(data.numbers), left, top, words=True)
        case WhichNumberQuestionData() if not texts:
            _draw_number_rows(pdf, _number_rows(data.numbers), left, top, words=False)
        case WhichListQuestionData():
            _draw_numbered(pdf, data.story.kind, data.numbers, left, top)
            under = top - NUMBERED_SIZE - PICTURE_GAP
            if texts:
                _draw_choices(pdf, texts, left, under)
            else:
                _draw_answer_lines(pdf, 1, left, under)
        case MissingDigitQuestionData() if not texts:
            baseline = top - MISSING_BOX / 2 - MISSING_SIZE * 0.35  # the box's top at ``top``
            pdf.setFont(FONT, MISSING_SIZE)
            draw_text(
                pdf, left, baseline, missing_digit_text(data.prefix), MISSING_SIZE, MISSING_BOX
            )
        case StatementQuestionData() | StoryQuestionData() if not texts:
            _draw_answer_lines(pdf, EXPLAIN_LINES, left, top)
        case _:
            _draw_choices(pdf, texts, left, top)


def _diagram(number: int) -> BlocksDiagram:
    """Return ``number`` as base-ten blocks, alone."""
    return BlocksDiagram((base_ten_blocks(number),), None)


def _group(count: int, paired: bool, width: float, step: float) -> _Group:
    """
    Return where ``count`` objects go in a picture at most ``width`` wide.

    With ``paired``, they stand in two rows, a pair to a column, so an odd count leaves the last
    column's top one alone; the columns are ``step`` apart, or closer where ``width`` needs.
    Otherwise they are loose: in rows ``step`` apart, as even as the rows allow, every other row
    shifted half a step and each object a little off its place, as ``SCATTER`` says.
    """
    if paired:
        columns = ceil(count / 2)
        across = min(step, width / columns)
        size = across * OBJECT_SHARE
        down = size + PAIR_ROW_GAP
        inset = (across - size) / 2
        places = tuple(
            (column * across + inset, row * down)
            for column, row in (divmod(index, 2) for index in range(count))
        )
        return _Group(places, size, columns * across, 2 * size + PAIR_ROW_GAP)
    size = step * OBJECT_SHARE
    most = max(int((width - step / 2) // step), 1)
    rows = ceil(count / most)
    per_row = ceil(count / rows)
    shift = step / 2 if rows > 1 else 0
    inset = (step - size) / 2
    places_list = []
    for index in range(count):
        row, column = divmod(index, per_row)
        across, down = SCATTER[index % len(SCATTER)]
        x = column * step + (shift if row % 2 else 0) + inset + across * step
        places_list.append((x, row * step + inset + down * step))
    return _Group(tuple(places_list), size, per_row * step + shift, rows * step)


def _draw_group(pdf: Canvas, kind: DrawnObject, group: _Group, left: float, top: float) -> None:
    """Draw ``group``'s objects of ``kind`` from the top-left corner (``left``, ``top``)."""
    for x, down in group.places:
        draw_object(pdf, kind, left + x, top - down, group.size)


def _draw_count_row(pdf: Canvas, left: float, top: float, line: bool) -> None:
    """
    Draw from ``top`` down a line for the count, with ``line``, then "even" and "odd" to circle
    one of, ``COUNT_ROW_HEIGHT`` high.
    """
    baseline = top - COUNT_ROW_DROP
    x = left
    if line:
        pdf.line(left, baseline, left + COUNT_LINE_LENGTH, baseline)
        x += COUNT_LINE_LENGTH + WORDS_GAP
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    for index, word in enumerate(Parity):
        pdf.drawString(x + index * WORD_SPACING, baseline, word)


def _pictures(data: WhichPictureQuestionData, choices: bool) -> tuple[list[_Group], float]:
    """
    Return the groups of a "which picture" question's pictures and their frames' width: four
    across when loose; one under another when paired, beside their letters with ``choices``,
    every pair the same distance apart.
    """
    if data.paired:
        width = TEXT_WIDTH - (LETTER_WIDTH if choices else 0)
        inner = width - 2 * FRAME_PADDING
        step = min(PICTURES_PAIRED_STEP, inner / ceil(max(data.counts) / 2))
        return [_group(count, True, inner, step) for count in data.counts], width
    width = (TEXT_WIDTH - (len(data.counts) - 1) * FRAME_GAP) / len(data.counts)
    inner = width - 2 * FRAME_PADDING
    return [_group(count, False, inner, PICTURES_STEP) for count in data.counts], width


def _pictures_height(data: WhichPictureQuestionData, choices: bool) -> float:
    """Return how high ``_draw_pictures`` draws ``data``'s pictures."""
    groups, _ = _pictures(data, choices)
    frame = max(group.height for group in groups) + 2 * FRAME_PADDING
    if data.paired:
        return len(groups) * frame + (len(groups) - 1) * FRAME_GAP
    return frame + (QUESTION_LINE_HEIGHT if choices else 0)


def _draw_pictures(
    pdf: Canvas, data: WhichPictureQuestionData, choices: bool, left: float, top: float
) -> None:
    """
    Draw a "which picture" question's pictures from ``top`` down, each centred in a frame of the
    tallest one's height: four across, lettered above with ``choices``, when loose; one under
    another, lettered left, when paired.
    """
    groups, width = _pictures(data, choices)
    frame = max(group.height for group in groups) + 2 * FRAME_PADDING
    for index, group in enumerate(groups):
        if data.paired:
            x = left + (LETTER_WIDTH if choices else 0)
            y = top - index * (frame + FRAME_GAP)
            if choices:
                _draw_letter(pdf, index, left, y - frame / 2 - LETTER_DROP)
        else:
            x = left + index * (width + FRAME_GAP)
            y = top
            if choices:
                _draw_letter(pdf, index, x, top - QUESTION_SIZE)
                y -= QUESTION_LINE_HEIGHT
        pdf.saveState()
        pdf.setStrokeColor(FRAME_COLOUR)
        pdf.roundRect(x, y - frame, width, frame, FRAME_RADIUS)
        pdf.restoreState()
        corner_x = x + (width - group.width) / 2
        _draw_group(pdf, data.kind, group, corner_x, y - (frame - group.height) / 2)


def _draw_letter(pdf: Canvas, index: int, x: float, baseline: float) -> None:
    """Draw the letter of the choice at ``index``, "A)", from ``x`` along ``baseline``."""
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT, QUESTION_SIZE)
    pdf.drawString(x, baseline, choice_label(index))


def _number_rows(numbers: Sequence[int]) -> list[list[str]]:
    """Return numbers as written, in one row, or in two when one row has no room for them."""
    texts = [f"{number:,}" for number in numbers]
    room = TEXT_WIDTH / len(texts) - ROW_NUMBER_MARGIN
    if all(stringWidth(text, BOLD_FONT, ROW_NUMBER_SIZE) <= room for text in texts):
        return [texts]
    half = ceil(len(texts) / 2)
    return [texts[:half], texts[half:]]


def _row_height(words: bool) -> float:
    """Return the height of one row of numbers, with or without ``words`` under each."""
    return ROW_NUMBER_HEIGHT + (WORD_GAP + 2 * WORD_LINE_HEIGHT if words else 0)


def _rows_height(rows: Sequence[Sequence[str]], words: bool) -> float:
    """Return how high ``_draw_number_rows`` draws ``rows``."""
    return len(rows) * _row_height(words) + (len(rows) - 1) * ROW_GAP


def _draw_number_rows(
    pdf: Canvas, rows: Sequence[Sequence[str]], left: float, top: float, words: bool
) -> None:
    """
    Draw rows of numbers from ``top`` down, each number centred in an equal share of the width,
    the first row's share for every row; with ``words``, "even" and "odd" under each, one under
    the other.
    """
    share = TEXT_WIDTH / len(rows[0])
    for row in rows:
        baseline = top - ROW_NUMBER_SIZE
        for index, text in enumerate(row):
            centre = left + (index + 0.5) * share
            pdf.setFillColor("black")
            pdf.setFont(BOLD_FONT, ROW_NUMBER_SIZE)
            pdf.drawCentredString(centre, baseline, text)
            if words:
                under = top - ROW_NUMBER_HEIGHT - WORD_GAP
                pdf.setFont(FONT, WORD_SIZE)
                for line, word in enumerate(Parity):
                    pdf.drawCentredString(centre, under - WORD_SIZE - line * WORD_LINE_HEIGHT, word)
        top -= _row_height(words) + ROW_GAP


def _draw_numbered(
    pdf: Canvas, kind: DrawnObject, numbers: Sequence[int], left: float, top: float
) -> None:
    """Draw an object of ``kind`` for each of ``numbers``, with it on, each centred in an equal
    share of the width."""
    share = TEXT_WIDTH / len(numbers)
    for index, number in enumerate(numbers):
        x = left + index * share + (share - NUMBERED_SIZE) / 2
        draw_object(pdf, kind, x, top, NUMBERED_SIZE, number)


def _in_a_row(texts: Sequence[str]) -> bool:
    """Return whether every choice fits its share of the width, beside its letter."""
    share = TEXT_WIDTH / len(texts)
    room = share - LETTER_WIDTH - CHOICE_MARGIN
    return all(stringWidth(text, FONT, QUESTION_SIZE) <= room for text in texts)


def _choice_lines(texts: Sequence[str]) -> list[list[str]]:
    """Return each choice's lines, wrapped beside its letter, for choices one under another."""
    return [wrap(text, QUESTION_SIZE, TEXT_WIDTH - LETTER_WIDTH, sums=False) for text in texts]


def _choices_height(texts: Sequence[str]) -> float:
    """Return how high ``_draw_choices`` draws ``texts``."""
    if _in_a_row(texts):
        return QUESTION_LINE_HEIGHT
    lines = _choice_lines(texts)
    count = sum(len(each_lines) for each_lines in lines)
    return count * QUESTION_LINE_HEIGHT + (len(lines) - 1) * CHOICE_GAP


def _draw_choices(pdf: Canvas, texts: Sequence[str], left: float, top: float) -> None:
    """
    Draw lettered choices from ``top`` down: in a row, each in an equal share of the width,
    when every one fits, else one under another, each wrapped beside its letter.
    """
    baseline = top - QUESTION_SIZE
    if _in_a_row(texts):
        share = TEXT_WIDTH / len(texts)
        for index, text in enumerate(texts):
            x = left + index * share
            _draw_letter(pdf, index, x, baseline)
            pdf.setFont(FONT, QUESTION_SIZE)
            pdf.drawString(x + LETTER_WIDTH, baseline, text)
        return
    for index, lines in enumerate(_choice_lines(texts)):
        _draw_letter(pdf, index, left, baseline)
        pdf.setFont(FONT, QUESTION_SIZE)
        for line in lines:
            pdf.drawString(left + LETTER_WIDTH, baseline, line)
            baseline -= QUESTION_LINE_HEIGHT
        baseline -= CHOICE_GAP


def _draw_answer_lines(pdf: Canvas, count: int, left: float, top: float) -> None:
    """Draw ``count`` answer lines the width of the text, from ``top`` down."""
    y = top - ANSWER_LINE_DROP
    for _ in range(count):
        pdf.line(left, y, left + TEXT_WIDTH, y)
        y -= ANSWER_LINE_GAP
