"""
PDF worksheets of unit fractions questions, with an optional answer key page.

One part questions and sums written without a picture or a story go two to a row, in columns,
when two come together; everything else takes the page's width. Each problem is its number and
question, then its pictures, then the sentences the student circles words in, then what the
student answers on: lettered choices, lettered figures or pairs of figures, or an answer line.

Pictures go in a row, each labelled under it, shrunk together when the row is too wide; plain
strips go one above another, each labelled at its left, so that their ends line up. Figures that
aren't the same size are drawn at their sizes, on one line. A pair of figures to choose is drawn
in a box with its letter.

A sheet for the self-check tiles case has no choices, sentences or answer lines, and ends with a
page for the answer bank and the pattern. A row of problems that would run past the bottom
margin starts on the next page.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from math import ceil
from typing import BinaryIO

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.figures.lattice import Lattice
from core.fraction_models.area_models import (
    AreaModel,
    CutShape,
    Grid,
    RadialPartition,
    Rectangle,
    Strip,
)
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice
from core.unit_fractions.data import (
    ClaimQuestionData,
    Figures,
    OnePartQuestionData,
    Picture,
    SharesForm,
    SharesQuestionData,
    StatementQuestionData,
    SumForm,
    SumQuestionData,
    UnitFractionsQuestion,
)
from core.unit_fractions.representation import (
    answer_line,
    candidate_labels,
    choice_pieces,
    labels,
    question,
    solution,
    unit_fractions_tile_question,
    work,
)
from core.written_numbers import Pieces
from render.pdf.graphics.fractions import (
    COLOUR_FRACTIONS,
    GREY_FRACTIONS,
    ROW_LABEL_ROOM,
    ROW_LABEL_SIZE,
    FractionColours,
    draw_area_model,
    draw_object_group,
)
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    FRACTION_ROOM,
    MARGIN,
    TEXT_SIZE,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    draw_pieces,
    new_pdf,
    pieces_width,
    stacked,
    start_page,
    wrap_pieces,
)
from render.pdf.tiles import draw_tiles_page

QUESTION_SIZE = 12  # every problem's text and its choices
LINE_GAP = 3  # between two lines of a problem's text
NUMBER_WIDTH = 24  # from a problem's number to its text
COLUMN_GAP = 18
COLUMN_WIDTH = (CONTENT_WIDTH - COLUMN_GAP) / 2
BELOW_GAP = 8  # from a problem's text to its pictures, and from those to what follows
ROW_GAP = 22  # from the bottom of a row of problems to the top of the next

PICTURE_GAP = 20  # between two pictures in a row
ROUND_SIDE = 90  # a circle, or another shape, drawn in a square this size
CELL_SIDE = 30  # a square part of a grid, at most
GRID_WIDTH, GRID_HEIGHT = 150, 90  # the most a grid takes
OBJECT_SPACING = 32  # from one object in a group to the next
STRIP_WIDTH, STRIP_HEIGHT = 300, 30
STACK_GAP = 8  # between two strips, one above the other
LABEL_GAP = 8  # from a label at a strip's left to the strip
PAIR_PADDING = 8  # inside a pair of figures' box, round the figures
PAIR_GAP = 12  # between two pairs' boxes
PAIR_BOX_COLOUR = (0.6, 0.6, 0.6)

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_GAP = 12  # between two choices in a row
ANSWER_LINE_DROP = 28  # from the top of an answer line's space down to the line
ANSWER_LINE_LENGTH = 140


@dataclass(frozen=True)
class _Row:
    """Pictures in a row, or plain strips one above another, each with one of ``labels``, if
    any: ``lettered``, the labels are bold choice letters. Each is drawn at its share of full
    size in ``sizes``, or all full size."""

    pictures: tuple[Picture, ...]
    labels: tuple[str, ...] = ()
    lettered: bool = False
    sizes: tuple[Fraction, ...] = ()


@dataclass(frozen=True)
class _Block:
    """A problem as laid out: its text's lines, its pictures and sentences, and what the
    student answers on."""

    lines: list[Pieces]
    rows: tuple[_Row, ...]  # in order, after the text
    work: list[Pieces]
    pairs: tuple[Figures, ...]  # pairs of figures to choose
    choices: tuple[Pieces, ...]  # lettered choices, written
    first_letter: int  # the first written choice's letter: after any drawn ones, "D"
    answer_line: bool
    wide: bool  # whether it takes the page's width, not a column


def render_unit_fractions_worksheet(
    questions: Sequence[UnitFractionsQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
    black_and_white: bool = False,
) -> None:
    """
    Render unit fractions problems, and the answer key if requested, to ``path``, with shading
    in blue, or grey with ``black_and_white``.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with why, its fractions written as the problem writes them. ``path`` is a filename or a
    binary file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must be written,
    with different answers, as ``core.unit_fractions.generator`` makes them, and the answer bank
    and pattern follow on a page of their own. ``slot_of[i]`` is the slot of question i + 1's
    answer, as in ``core.self_check_tiles``, so there are at most 12 questions. The answer key
    adds each answer's slot letter.
    """
    colours = GREY_FRACTIONS if black_and_white else COLOUR_FRACTIONS
    tiles = slot_of is not None
    pdf = new_pdf(path, header.title)
    blocks = [_block(each, tiles) for each in questions]
    top = start_page(pdf, header) + QUESTION_SIZE
    for row in _rows(blocks):
        height = max(_height(block) for _, block in row)
        if top - height < MARGIN:
            pdf.showPage()
            top = start_page(pdf, header) + QUESTION_SIZE
        for column, (index, block) in enumerate(row):
            x = MARGIN + column * (COLUMN_WIDTH + COLUMN_GAP)
            _draw_block(pdf, index + 1, block, x, top, colours)
        top -= height + ROW_GAP

    solutions: list[str | Pieces] = [_solution(each) for each in questions]
    if slot_of is not None:
        tile_questions = [unit_fractions_tile_question(each.data) for each in questions]
        draw_tiles_page(pdf, header, [each.answer for each in tile_questions], slot_of)
        solutions = [
            (*solution(each.data), f"    ({choice_label(slot)[0]})")
            for each, slot in zip(questions, slot_of, strict=True)
        ]
    if answer_key:
        draw_answer_key(pdf, header, solutions)
    pdf.save()


def _solution(each: UnitFractionsQuestion) -> Pieces:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    if isinstance(each.response, MultipleChoice):
        entry = solution(each.data, choices=True)
        return (f"{correct_letters(each.response)}) ", *entry)
    return solution(each.data)


def _block(each: UnitFractionsQuestion, tiles: bool) -> _Block:
    """Lay out a problem: what it shows, and whether it's in a column or as wide as the page."""
    data, response = each.data, each.response
    choosing = isinstance(response, MultipleChoice)
    options = response.options if isinstance(response, MultipleChoice) else ()
    rows: list[_Row] = []
    match data:
        case OnePartQuestionData():
            rows.append(_Row((data.picture,)))
        case SumQuestionData() if data.picture is not None:
            rows.append(_Row((data.picture,)))
        case StatementQuestionData():
            rows.append(_Row(data.pictures, labels(data)))
        case ClaimQuestionData():
            rows.append(_Row((data.picture,)))
        case SharesQuestionData() if data.pictures:
            rows.append(_Row(data.pictures, labels(data), sizes=data.sizes))
    if isinstance(data, SharesQuestionData) and data.form is SharesForm.CANNOT and not choosing:
        rows.append(_Row(data.candidates, candidate_labels(data, choosing)))
    drawn = tuple(option for option in options if isinstance(option, AreaModel))
    if drawn:
        letters = tuple(choice_label(index) for index in range(len(drawn)))
        rows.append(_Row(drawn, letters, lettered=True))
    pairs = tuple(option for option in options if isinstance(option, Figures))
    choices = _written_choices(each)  # all, or the last after drawn ones: "None of these"
    wide = _wide(each)
    width = (CONTENT_WIDTH if wide else COLUMN_WIDTH) - NUMBER_WIDTH
    return _Block(
        lines=_wrapped(question(data, choosing, tiles), width),
        rows=tuple(rows),
        work=[line for pieces in work(data, choosing, tiles) for line in _wrapped(pieces, width)],
        pairs=pairs,
        choices=choices,
        first_letter=len(drawn) + len(pairs),
        answer_line=isinstance(response, FreeResponse)
        and not tiles
        and answer_line(data, choosing, tiles),
        wide=wide,
    )


def _wide(each: UnitFractionsQuestion) -> bool:
    """Return whether a problem takes the page's width: all but one part questions and sums
    of written fractions."""
    data = each.data
    if isinstance(data, OnePartQuestionData):
        return False
    if isinstance(data, SumQuestionData):
        return data.form not in (SumForm.TOTAL, SumForm.FRACTION) or isinstance(
            each.response, MultipleChoice
        )
    return True


def _written_choices(each: UnitFractionsQuestion) -> tuple[Pieces, ...]:
    """Return a question's written choices as written maths."""
    if not isinstance(each.response, MultipleChoice):
        return ()
    found = [choice_pieces(each.data, option) for option in each.response.options]
    return tuple(pieces for pieces in found if pieces is not None)


def _rows(blocks: Sequence[_Block]) -> list[list[tuple[int, _Block]]]:
    """Return the problems by rows: two column problems side by side when they come together,
    else one to a row."""
    rows: list[list[tuple[int, _Block]]] = []
    index = 0
    while index < len(blocks):
        block = blocks[index]
        if not block.wide and index + 1 < len(blocks) and not blocks[index + 1].wide:
            rows.append([(index, block), (index + 1, blocks[index + 1])])
            index += 2
        else:
            rows.append([(index, block)])
            index += 1
    return rows


def _text_width(block: _Block) -> float:
    """Return the width of a problem's text, beside its number."""
    return (CONTENT_WIDTH if block.wide else COLUMN_WIDTH) - NUMBER_WIDTH


def _wrapped(pieces: Pieces, width: float) -> list[Pieces]:
    """Return ``pieces`` in lines no wider than ``width``."""
    return wrap_pieces(pieces, QUESTION_SIZE, width)


def _room(line: Pieces) -> float:
    """Return the room a line of text needs above and below for a stacked fraction."""
    return FRACTION_ROOM * QUESTION_SIZE / TEXT_SIZE if any(map(stacked, line)) else 0


def _line_height(line: Pieces) -> float:
    """Return the height a line of a problem's text takes."""
    return QUESTION_SIZE + LINE_GAP + 2 * _room(line)


def _lines_height(lines: Sequence[Pieces]) -> float:
    """Return the height lines of text take."""
    return sum(_line_height(line) for line in lines)


# --- choices


def _choices_per_row(block: _Block) -> int:
    """Return how many of a problem's written choices fit in a row: all of them, two, or one."""
    widest = max(pieces_width(choice, QUESTION_SIZE) for choice in block.choices)
    width = _text_width(block)
    return next(
        (
            per_row
            for per_row in (len(block.choices), 2)
            if LETTER_WIDTH + widest <= (width - (per_row - 1) * CHOICE_GAP) / per_row
        ),
        1,
    )


def _choice_rows(block: _Block) -> list[list[list[Pieces]]]:
    """Return a problem's written choices in rows, each choice as its lines: one to a row, a
    choice wraps."""
    per_row = _choices_per_row(block)
    room = (_text_width(block) - (per_row - 1) * CHOICE_GAP) / per_row - LETTER_WIDTH
    wrapped = [wrap_pieces(choice, QUESTION_SIZE, room) for choice in block.choices]
    return [wrapped[start : start + per_row] for start in range(0, len(wrapped), per_row)]


def _choice_row_height(row: Sequence[Sequence[Pieces]]) -> float:
    """Return the height of a row of written choices: its tallest choice's."""
    return max(_lines_height(choice) for choice in row)


# --- pictures


def _stacks(pictures: Sequence[Picture]) -> bool:
    """Return whether pictures go one above another: plain strips."""
    return all(
        isinstance(each, AreaModel) and isinstance(each.split, Strip) and not each.look
        for each in pictures
    )


def _box(picture: Picture) -> tuple[float, float]:
    """Return the room a picture takes at full size: a group's objects spaced out, a grid in
    square parts, a rectangle cut from its centre wider than high, a cut rectangle at its shape,
    and anything else in a square."""
    if isinstance(picture, ObjectGroup):
        columns = min(picture.count, picture.per_row)
        rows = ceil(picture.count / picture.per_row)
        return columns * OBJECT_SPACING, rows * OBJECT_SPACING
    split = picture.split
    if isinstance(split, Strip):
        return STRIP_WIDTH, STRIP_HEIGHT
    if isinstance(split, Grid):
        cell = min(CELL_SIDE, GRID_WIDTH / split.columns, GRID_HEIGHT / split.rows)
        return split.columns * cell, split.rows * cell
    if isinstance(split, RadialPartition) and isinstance(split.outline, Rectangle):
        return GRID_WIDTH, GRID_HEIGHT  # it fills its room, so its room is wider than high
    if isinstance(split, CutShape) and split.outline.lattice is Lattice.SQUARE:
        xs = [float(x) for x, _ in split.outline.corners]
        ys = [float(y) for _, y in split.outline.corners]
        across = (max(xs) - min(xs)) / (max(ys) - min(ys))
        if across >= 1:
            return ROUND_SIDE * min(across, 2), ROUND_SIDE
        return ROUND_SIDE, ROUND_SIDE / max(across, 0.5)
    return ROUND_SIDE, ROUND_SIDE


def _layout(row: _Row, width: float) -> tuple[list[tuple[float, float]], float]:
    """Return each picture's room in a row ``width`` wide, all shrunk alike when they're too
    wide together, and the scale they're shrunk to."""
    boxes = [_box(each) for each in row.pictures]
    total = sum(box_width for box_width, _ in boxes) + PICTURE_GAP * (len(boxes) - 1)
    scale = min(1, width / total)
    return [(box_width * scale, height * scale) for box_width, height in boxes], scale


def _label_width(row: _Row) -> float:
    """Return the room labels need at the left of strips one above another."""
    if not row.labels:
        return 0
    font = BOLD_FONT if row.lettered else FONT
    return max(stringWidth(label, font, QUESTION_SIZE) for label in row.labels) + LABEL_GAP


def _row_height(row: _Row, width: float) -> float:
    """Return the height of a row of pictures with their labels under them, or of strips one
    above another."""
    if _stacks(row.pictures):
        count = len(row.pictures)
        return count * STRIP_HEIGHT + (count - 1) * STACK_GAP
    boxes, _ = _layout(row, width)
    return max(height for _, height in boxes) + (ROW_LABEL_ROOM if row.labels else 0)


def _draw_row(
    pdf: Canvas, row: _Row, x: float, top: float, width: float, colours: FractionColours
) -> None:
    """Draw a row of pictures from (``x``, ``top``), each labelled under it, at its size on one
    line, or strips one above another, each labelled at its left."""
    if _stacks(row.pictures):
        room = _label_width(row)
        for index, picture in enumerate(row.pictures):
            assert isinstance(picture, AreaModel)
            strip_width = min(STRIP_WIDTH, width - room)
            draw_area_model(pdf, x + room, top, picture, strip_width, STRIP_HEIGHT, colours)
            if row.labels:
                _label_left(pdf, x, top - STRIP_HEIGHT / 2, row.labels[index], row.lettered)
            top -= STRIP_HEIGHT + STACK_GAP
        return
    boxes, _ = _layout(row, width)
    tallest = max(height for _, height in boxes)
    left = x
    for index, (picture, (box_width, box_height)) in enumerate(
        zip(row.pictures, boxes, strict=True)
    ):
        size = float(row.sizes[index]) if row.sizes else 1.0
        inner_width, inner_height = box_width * size, box_height * size
        inner_left = left + (box_width - inner_width) / 2
        inner_top = top - (tallest - inner_height)  # on one line at the bottom
        if isinstance(picture, ObjectGroup):
            draw_object_group(
                pdf, inner_left, inner_top, picture, inner_width, inner_height, colours
            )
        else:
            draw_area_model(pdf, inner_left, inner_top, picture, inner_width, inner_height, colours)
        if row.labels:
            _label_under(pdf, left + box_width / 2, top - tallest, row.labels[index], row.lettered)
        left += box_width + PICTURE_GAP


def _label_left(pdf: Canvas, x: float, middle: float, label: str, lettered: bool) -> None:
    """Draw a label at a picture's left, level with its middle: a choice's letter in bold."""
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT if lettered else FONT, QUESTION_SIZE)
    pdf.drawString(x, middle - QUESTION_SIZE * 0.35, label)


def _label_under(pdf: Canvas, middle: float, bottom: float, label: str, lettered: bool) -> None:
    """Draw a label centred under a picture whose bottom is at ``bottom``: a choice's letter in
    bold."""
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT if lettered else FONT, ROW_LABEL_SIZE)
    text = label.rstrip(")") if lettered else label
    pdf.drawCentredString(middle, bottom - ROW_LABEL_ROOM + 4, text)


# --- pairs of figures to choose


def _pair_cell_width(block: _Block) -> float:
    """Return the width of one pair's box: two to a row."""
    return (_text_width(block) - PAIR_GAP) / 2


def _pair_row(pair: Figures) -> _Row:
    """Return a pair of figures as a row, at their sizes."""
    return _Row(pair.models, sizes=pair.sizes)


def _pair_height(block: _Block, pair: Figures) -> float:
    """Return the height of a pair's box."""
    inner = _pair_cell_width(block) - LETTER_WIDTH - 2 * PAIR_PADDING
    return _row_height(_pair_row(pair), inner) + 2 * PAIR_PADDING


def _pairs_height(block: _Block) -> float:
    """Return the height of a problem's pairs to choose, two to a row."""
    rows = [block.pairs[start : start + 2] for start in range(0, len(block.pairs), 2)]
    heights = [max(_pair_height(block, pair) for pair in row) for row in rows]
    return sum(heights) + PAIR_GAP * (len(rows) - 1)


def _draw_pairs(
    pdf: Canvas, block: _Block, left: float, top: float, colours: FractionColours
) -> None:
    """Draw a problem's pairs of figures to choose, two to a row, each in a box with its
    letter."""
    cell = _pair_cell_width(block)
    inner = cell - LETTER_WIDTH - 2 * PAIR_PADDING
    for start in range(0, len(block.pairs), 2):
        row = block.pairs[start : start + 2]
        height = max(_pair_height(block, pair) for pair in row)
        for column, pair in enumerate(row):
            x = left + column * (cell + PAIR_GAP)
            pdf.setStrokeColorRGB(*PAIR_BOX_COLOUR)
            pdf.rect(x, top - height, cell, height, stroke=1, fill=0)
            pdf.setStrokeColor("black")
            _label_left(pdf, x + PAIR_PADDING, top - height / 2, choice_label(start + column), True)
            figures = _pair_row(pair)
            figures_top = top - (height - _row_height(figures, inner)) / 2
            _draw_row(pdf, figures, x + LETTER_WIDTH + PAIR_PADDING, figures_top, inner, colours)
        top -= height + PAIR_GAP


# --- a problem


def _height(block: _Block) -> float:
    """Return the height a problem takes, from the top of its first line."""
    width = _text_width(block)
    height = _lines_height(block.lines)
    for row in block.rows[:1]:
        height += BELOW_GAP + _row_height(row, width)
    if block.work:
        height += BELOW_GAP + _lines_height(block.work)
    for row in block.rows[1:]:
        height += BELOW_GAP + _row_height(row, width)
    if block.pairs:
        height += BELOW_GAP + _pairs_height(block)
    if block.choices:
        height += BELOW_GAP + sum(_choice_row_height(row) for row in _choice_rows(block))
    if block.answer_line:
        height += ANSWER_LINE_DROP
    return height


def _draw_lines(pdf: Canvas, lines: Sequence[Pieces], left: float, top: float) -> float:
    """Draw lines of text from (``left``, ``top``) down, and return the y below them."""
    for line in lines:
        baseline = top - _room(line) - QUESTION_SIZE * 0.85
        pdf.setFillColor("black")
        pdf.setStrokeColor("black")
        draw_pieces(pdf, left, baseline, line, QUESTION_SIZE)
        top -= _line_height(line)
    return top


def _draw_block(
    pdf: Canvas, number: int, block: _Block, x: float, top: float, colours: FractionColours
) -> None:
    """Draw a problem with its top-left corner at (``x``, ``top``): its text, its first row of
    pictures, its sentences, then any more rows, its pairs, its choices and its answer line."""
    left = x + NUMBER_WIDTH
    width = _text_width(block)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(x, top - _room(block.lines[0]) - QUESTION_SIZE * 0.85, f"{number}.")
    top = _draw_lines(pdf, block.lines, left, top)
    for row in block.rows[:1]:
        top -= BELOW_GAP
        _draw_row(pdf, row, left, top, width, colours)
        top -= _row_height(row, width)
    if block.work:
        top -= BELOW_GAP
        top = _draw_lines(pdf, block.work, left, top)
    for row in block.rows[1:]:
        top -= BELOW_GAP
        _draw_row(pdf, row, left, top, width, colours)
        top -= _row_height(row, width)
    if block.pairs:
        top -= BELOW_GAP
        _draw_pairs(pdf, block, left, top, colours)
        top -= _pairs_height(block)
    if block.choices:
        top -= BELOW_GAP
        letter = block.first_letter
        per_row = _choices_per_row(block)
        share = (width - (per_row - 1) * CHOICE_GAP) / per_row
        for choice_row in _choice_rows(block):
            for column, choice in enumerate(choice_row):
                choice_x = left + column * (share + CHOICE_GAP)
                baseline = top - _room(choice[0]) - QUESTION_SIZE * 0.85
                _label_left(
                    pdf, choice_x, baseline + QUESTION_SIZE * 0.35, choice_label(letter), True
                )
                _draw_lines(pdf, choice, choice_x + LETTER_WIDTH, top)
                letter += 1
            top -= _choice_row_height(choice_row)
    pdf.setStrokeColor("black")
    if block.answer_line:
        line_y = top - ANSWER_LINE_DROP + 4
        pdf.line(left, line_y, left + min(ANSWER_LINE_LENGTH, width), line_y)
