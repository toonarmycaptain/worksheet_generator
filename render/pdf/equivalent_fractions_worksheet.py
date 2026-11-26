"""
PDF worksheets of equivalent fractions questions, with an optional answer key page.

Find questions without a fraction wall, two fractions questions on a number line or a group,
and models questions without pictures go two to a row, in columns, when two come together;
everything else takes the page's width. Each problem is its number and question, then its
pictures, then what the student writes or circles under them, then what the student answers on:
lettered choices, lettered pictures, or an answer line.

Pictures go in a row, each labelled under it, except number lines and strips, which go one above
another, each labelled at its left, so that equal amounts line up. Wholes drawn to scale share
one size of square.

A sheet for the self-check tiles case has no choices, work or answer lines, and ends with a page
for the answer bank and the pattern. A row of problems that would run past the bottom margin
starts on the next page.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil
from typing import BinaryIO

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.equivalent_fractions.data import (
    EquivalentFractionsQuestion,
    ExplainKind,
    ExplainQuestionData,
    FindForm,
    FindQuestionData,
    ModelsQuestionData,
    ShowQuestionData,
    TwoQuestionData,
)
from core.equivalent_fractions.representation import (
    TileAnswer,
    answer_line,
    choice_pieces,
    equivalent_fractions_tile_question,
    labels,
    question,
    solution,
    work,
)
from core.fraction_models.area_models import AreaModel, FractionWall, Grid, Strip
from core.fraction_models.number_lines import FractionLine
from core.fraction_models.object_groups import ObjectGroup
from core.fraction_models.pictures import Picture
from core.question import FreeResponse, MultipleChoice
from core.written_numbers import FractionBlank, Pieces
from render.pdf.graphics.fractions import (
    COLOUR_FRACTIONS,
    GREY_FRACTIONS,
    ROW_LABEL_ROOM,
    ROW_LABEL_SIZE,
    FractionColours,
    draw_area_model,
    draw_fraction_line,
    draw_fraction_wall,
    draw_object_group,
    fraction_line_drop,
    fraction_line_height,
    fraction_wall_height,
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
from render.pdf.tiles import BOX_PADDING, BOX_WIDTH, BankAnswer, BankPicture, draw_tiles_page

QUESTION_SIZE = 12  # every problem's text and its choices
BOX_LINE_SIZE = 16  # a line with a box to write a number in, so the box is large enough
LINE_GAP = 3  # between two lines of a problem's text
NUMBER_WIDTH = 24  # from a problem's number to its text
COLUMN_GAP = 18
COLUMN_WIDTH = (CONTENT_WIDTH - COLUMN_GAP) / 2
BELOW_GAP = 8  # from a problem's text to its pictures, and from those to what follows
ROW_GAP = 22  # from the bottom of a row of problems to the top of the next

# Pictures in a row: each in an equal share of the row, a gap between, at most this large
PICTURE_GAP = 16
GRID_WIDTH, GRID_HEIGHT = 150, 90
ROUND_SIDE = 90  # a circle or another shape cut from its centre
OBJECT_SPACING = 32  # from one object in a group to the next, at most
CELL_SIDE = 30  # a square part of a grid drawn alone, at most
# Pictures one above another: number lines and strips
LINE_WIDTH = 360  # a number line, and a fraction wall
STRIP_WIDTH, STRIP_HEIGHT = 300, 30
STACK_GAP = 8  # between two pictures, one above the other
LABEL_GAP = 8  # from a label at a picture's left to the picture
# Wholes drawn to scale: a square's side, at most, and the most height they take
SCALE_SQUARE = 24
SCALE_HEIGHT = 110

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_GAP = 12  # between two choices in a row
ANSWER_LINE_DROP = 28  # from the top of an answer line's space down to the line
ANSWER_LINE_LENGTH = 110

BANK_PICTURE_WIDTH = BOX_WIDTH - 2 * BOX_PADDING
BANK_PICTURE_HEIGHT = 52
BANK_LINE_WIDTH = BOX_WIDTH - 6  # a number line in a tiles answer bank's box


@dataclass(frozen=True)
class _Pictures:
    """Pictures in a row, or one above another, each with one of ``labels``, if any:
    ``lettered``, the labels are bold choice letters; ``to_scale``, wholes share a square's
    size."""

    pictures: tuple[Picture, ...]
    labels: tuple[str, ...] = ()
    lettered: bool = False
    to_scale: bool = False


@dataclass(frozen=True)
class _Block:
    """A problem as laid out: its text's lines, its pictures, wall and work, and what the
    student answers on."""

    lines: list[Pieces]
    pictures: tuple[_Pictures, ...]  # in order, after the text
    wall: FractionWall | None
    work: list[Pieces]
    picture_choices: _Pictures | None
    choices: tuple[Pieces, ...]  # lettered choices, written
    answer_line: bool
    wide: bool  # whether it takes the page's width, not a column


def render_equivalent_fractions_worksheet(
    questions: Sequence[EquivalentFractionsQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
    black_and_white: bool = False,
) -> None:
    """
    Render equivalent fractions problems, and the answer key if requested, to ``path``, with
    shading in blue, or grey with ``black_and_white``.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with why, its fractions written as the problem writes them. ``path`` is a filename or a
    binary file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must be written,
    with different answers, as ``core.equivalent_fractions.generator`` makes them, and the answer
    bank and pattern follow on a page of their own. ``slot_of[i]`` is the slot of question
    i + 1's answer, as in ``core.self_check_tiles``, so there are at most 12 questions. The answer
    key adds each answer's slot letter.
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
        tile_questions = [equivalent_fractions_tile_question(each.data) for each in questions]
        answers = [_bank_answer(each.answer, colours) for each in tile_questions]
        draw_tiles_page(pdf, header, answers, slot_of)
        solutions = [
            (*solution(each.data), f"    ({choice_label(slot)[0]})")
            for each, slot in zip(questions, slot_of, strict=True)
        ]
    if answer_key:
        draw_answer_key(pdf, header, solutions)
    pdf.save()


def _solution(each: EquivalentFractionsQuestion) -> Pieces:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    entry = solution(each.data)
    if isinstance(each.response, MultipleChoice):
        return (f"{correct_letters(each.response)}) ", *entry)
    return entry


def _block(each: EquivalentFractionsQuestion, tiles: bool) -> _Block:
    """Lay out a problem: what it shows, and whether it's in a column or as wide as the page."""
    data, response = each.data, each.response
    choosing = isinstance(response, MultipleChoice)
    options = response.options if isinstance(response, MultipleChoice) else ()
    named = labels(data)
    pictures: tuple[_Pictures, ...] = ()
    wall: FractionWall | None = None
    match data:
        case ShowQuestionData():
            shown = [] if data.given_picture is None else [data.given_picture]
            if data.blank is not None and not tiles:
                shown.append(data.blank)
            pictures = (_Pictures(tuple(shown)),) if shown else ()
        case ModelsQuestionData() if data.pictures:
            pictures = (_Pictures(data.pictures, named),)
        case FindQuestionData():
            wall = data.wall
            pictures = (_Pictures(data.pictures),) if data.pictures else ()
        case TwoQuestionData():
            pictures = (_Pictures((data.picture,)),)
        case ExplainQuestionData():
            # rectangles of squares share a square's size; a hexagon and its piece, a box's
            to_scale = data.kind is ExplainKind.SAME_SIZE and all(
                isinstance(each, AreaModel) and isinstance(each.split, Grid)
                for each in data.pictures
            )
            pictures = (_Pictures(data.pictures, named, to_scale=to_scale),)
    drawn_choices = tuple(
        option for option in options if isinstance(option, AreaModel | ObjectGroup | FractionLine)
    )
    picture_choices = (
        _Pictures(
            drawn_choices,
            tuple(choice_label(index) for index in range(len(drawn_choices))),
            lettered=True,
        )
        if drawn_choices
        else None
    )
    choices = () if picture_choices is not None else _written_choices(each)
    wide = _wide(each, wall)
    width = (CONTENT_WIDTH if wide else COLUMN_WIDTH) - NUMBER_WIDTH
    return _Block(
        lines=_wrapped(question(data, choosing, tiles), width),
        pictures=pictures,
        wall=wall,
        work=[line for pieces in work(data, choosing, tiles) for line in _wrapped(pieces, width)],
        picture_choices=picture_choices,
        choices=choices,
        answer_line=isinstance(response, FreeResponse)
        and not tiles
        and answer_line(data, choosing, tiles),
        wide=wide,
    )


def _wide(each: EquivalentFractionsQuestion, wall: FractionWall | None) -> bool:
    """Return whether a problem takes the page's width: all but find questions without a wall,
    two fractions questions on a number line or a group, and models questions without
    pictures."""
    data = each.data
    match data:
        case FindQuestionData():
            return wall is not None or data.form is FindForm.LIST
        case TwoQuestionData():
            return not isinstance(data.picture, FractionLine | ObjectGroup)
        case ModelsQuestionData():
            return bool(data.pictures)
        case _:
            return True


def _written_choices(each: EquivalentFractionsQuestion) -> tuple[Pieces, ...]:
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


def _size(pieces: Pieces) -> float:
    """Return the size text is drawn at: larger for a line with a box to write a number in."""
    return (
        BOX_LINE_SIZE
        if any(isinstance(piece, FractionBlank) for piece in pieces)
        else QUESTION_SIZE
    )


def _wrapped(pieces: Pieces, width: float) -> list[Pieces]:
    """Return ``pieces`` in lines no wider than ``width``, at their size."""
    return wrap_pieces(pieces, _size(pieces), width)


def _room(line: Pieces) -> float:
    """Return the room a line of text needs above and below for a stacked fraction."""
    return FRACTION_ROOM * _size(line) / TEXT_SIZE if any(map(stacked, line)) else 0


def _line_height(line: Pieces) -> float:
    """Return the height a line of a problem's text takes."""
    return _size(line) + LINE_GAP + 2 * _room(line)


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
    """Return whether pictures go one above another: number lines, and plain strips."""
    return all(
        isinstance(each, FractionLine)
        or (isinstance(each, AreaModel) and isinstance(each.split, Strip) and not each.look)
        for each in pictures
    )


def _label_width(row: _Pictures) -> float:
    """Return the room labels need at the left of pictures one above another."""
    if not row.labels:
        return 0
    font = BOLD_FONT if row.lettered else FONT
    return max(stringWidth(label, font, QUESTION_SIZE) for label in row.labels) + LABEL_GAP


def _stacked_height(picture: Picture) -> float:
    """Return the height of a number line or a strip, one above another."""
    if isinstance(picture, FractionLine):
        return fraction_line_height(picture)
    return STRIP_HEIGHT


def _area_size(models: Sequence[AreaModel], width: float) -> tuple[float, float]:
    """Return the width of each of ``models`` side by side in ``width``, and their height: grids
    wider than high, or alone, in square parts; other shapes square."""
    count = len(models)
    room = (width - (count - 1) * PICTURE_GAP) / count
    split = models[0].split
    if isinstance(split, Grid):
        if count == 1 and split.parts > 1:
            cell = min(CELL_SIDE, room / split.columns, GRID_HEIGHT / split.rows)
            return split.columns * cell, split.rows * cell
        share = min(room, GRID_WIDTH)
        return share, share * GRID_HEIGHT / GRID_WIDTH
    share = min(room, ROUND_SIDE)
    return share, share


def _group_spacing(groups: Sequence[ObjectGroup], width: float) -> float:
    """Return the spacing of ``groups``' objects side by side in ``width``, the same for all,
    so their objects are the same size."""
    room = (width - (len(groups) - 1) * PICTURE_GAP) / len(groups)
    columns = max(min(each.count, each.per_row) for each in groups)
    return min(OBJECT_SPACING, room / columns)


def _scale_square(models: Sequence[AreaModel], width: float) -> float:
    """Return the side of a square for wholes drawn to scale side by side in ``width``."""
    grids = [each.split for each in models if isinstance(each.split, Grid)]
    across = sum(grid.columns for grid in grids)
    room = width - (len(grids) - 1) * PICTURE_GAP * 2
    return min(SCALE_SQUARE, room / across, SCALE_HEIGHT / max(grid.rows for grid in grids))


def _pictures_height(row: _Pictures, width: float) -> float:
    """Return the height of pictures in a row, with their labels under them, or one above
    another."""
    pictures = row.pictures
    if _stacks(pictures):
        heights = sum(_stacked_height(each) for each in pictures)
        return heights + (len(pictures) - 1) * STACK_GAP
    label = ROW_LABEL_ROOM if row.labels else 0
    first = pictures[0]
    if isinstance(first, ObjectGroup):
        groups = [each for each in pictures if isinstance(each, ObjectGroup)]
        rows = max(ceil(each.count / each.per_row) for each in groups)
        return rows * _group_spacing(groups, width) + label
    models = [each for each in pictures if isinstance(each, AreaModel)]
    if row.to_scale:
        square = _scale_square(models, width)
        tallest = max(each.split.rows for each in models if isinstance(each.split, Grid))
        return tallest * square + label
    return _area_size(models, width)[1] + label


def _draw_pictures(
    pdf: Canvas, row: _Pictures, x: float, top: float, width: float, colours: FractionColours
) -> None:
    """Draw pictures in a row from (``x``, ``top``), each labelled under it, or one above
    another, each labelled at its left."""
    pictures = row.pictures
    if _stacks(pictures):
        room = _label_width(row)
        for index, picture in enumerate(pictures):
            height = _stacked_height(picture)
            if isinstance(picture, FractionLine):
                middle = top - fraction_line_drop(picture)
                draw_fraction_line(
                    pdf, x + room, top, picture, min(LINE_WIDTH, width - room), colours
                )
            else:
                assert isinstance(picture, AreaModel)
                middle = top - height / 2
                strip_width = min(STRIP_WIDTH, width - room)
                draw_area_model(pdf, x + room, top, picture, strip_width, height, colours)
            if row.labels:
                _label_left(pdf, x, middle, row.labels[index], row.lettered)
            top -= height + STACK_GAP
        return
    first = pictures[0]
    if isinstance(first, ObjectGroup):
        groups = [each for each in pictures if isinstance(each, ObjectGroup)]
        spacing = _group_spacing(groups, width)
        rows = max(ceil(each.count / each.per_row) for each in groups)
        share = max(min(each.count, each.per_row) for each in groups) * spacing
        for index, group in enumerate(groups):
            left = x + index * (share + PICTURE_GAP)
            columns = min(group.count, group.per_row)
            group_rows = ceil(group.count / group.per_row)
            draw_object_group(
                pdf, left, top, group, columns * spacing, group_rows * spacing, colours
            )
            if row.labels:
                _label_under(
                    pdf, left + share / 2, top - rows * spacing, row.labels[index], row.lettered
                )
        return
    models = [each for each in pictures if isinstance(each, AreaModel)]
    if row.to_scale:
        square = _scale_square(models, width)
        tallest = max(each.split.rows for each in models if isinstance(each.split, Grid))
        left = x
        for index, model in enumerate(models):
            assert isinstance(model.split, Grid)
            across, down = model.split.columns * square, model.split.rows * square
            draw_area_model(pdf, left, top, model, across, down, colours)
            if row.labels:
                _label_under(
                    pdf, left + across / 2, top - tallest * square, row.labels[index], False
                )
            left += across + PICTURE_GAP * 2
        return
    share, height = _area_size(models, width)
    for index, model in enumerate(models):
        left = x + index * (share + PICTURE_GAP)
        draw_area_model(pdf, left, top, model, share, height, colours)
        if row.labels:
            _label_under(pdf, left + share / 2, top - height, row.labels[index], row.lettered)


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


# --- a problem


def _height(block: _Block) -> float:
    """Return the height a problem takes, from the top of its first line."""
    width = _text_width(block)
    height = _lines_height(block.lines)
    for row in block.pictures:
        height += BELOW_GAP + _pictures_height(row, width)
    if block.wall is not None:
        height += BELOW_GAP + fraction_wall_height(block.wall)
    if block.work:
        height += BELOW_GAP + _lines_height(block.work)
    if block.picture_choices is not None:
        height += BELOW_GAP + _pictures_height(block.picture_choices, width)
    if block.choices:
        height += BELOW_GAP + sum(_choice_row_height(row) for row in _choice_rows(block))
    if block.answer_line:
        height += ANSWER_LINE_DROP
    return height


def _draw_lines(pdf: Canvas, lines: Sequence[Pieces], left: float, top: float) -> float:
    """Draw lines of text from (``left``, ``top``) down, and return the y below them."""
    for line in lines:
        size = _size(line)
        baseline = top - _room(line) - size * 0.85
        pdf.setFillColor("black")
        pdf.setStrokeColor("black")
        draw_pieces(pdf, left, baseline, line, size)
        top -= _line_height(line)
    return top


def _draw_block(
    pdf: Canvas, number: int, block: _Block, x: float, top: float, colours: FractionColours
) -> None:
    """Draw a problem with its top-left corner at (``x``, ``top``)."""
    left = x + NUMBER_WIDTH
    width = _text_width(block)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(x, top - _room(block.lines[0]) - QUESTION_SIZE * 0.85, f"{number}.")
    top = _draw_lines(pdf, block.lines, left, top)
    for row in block.pictures:
        top -= BELOW_GAP
        _draw_pictures(pdf, row, left, top, width, colours)
        top -= _pictures_height(row, width)
    if block.wall is not None:
        top -= BELOW_GAP
        draw_fraction_wall(pdf, left, top, block.wall, min(LINE_WIDTH, width))
        top -= fraction_wall_height(block.wall)
    if block.work:
        top -= BELOW_GAP
        top = _draw_lines(pdf, block.work, left, top)
    if block.picture_choices is not None:
        top -= BELOW_GAP
        _draw_pictures(pdf, block.picture_choices, left, top, width, colours)
        top -= _pictures_height(block.picture_choices, width)
    if block.choices:
        top -= BELOW_GAP
        letter = 0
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


# --- the tiles bank


def _bank_answer(answer: TileAnswer, colours: FractionColours) -> BankAnswer:
    """Return an answer as the tiles bank draws it: written, or a picture small enough for a
    box."""
    if isinstance(answer, tuple):
        return answer
    if isinstance(answer, FractionLine):
        line = answer
        height = fraction_line_height(line, compact=True)

        def draw_line(pdf: Canvas, x: float, top: float) -> None:
            draw_fraction_line(pdf, x, top, line, BANK_LINE_WIDTH, colours, compact=True)

        return BankPicture(BANK_LINE_WIDTH, height, draw_line)
    width, height = _bank_size(answer)
    picture = answer

    def draw(pdf: Canvas, x: float, top: float) -> None:
        if isinstance(picture, ObjectGroup):
            draw_object_group(pdf, x, top, picture, width, height, colours)
        else:
            draw_area_model(pdf, x, top, picture, width, height, colours)

    return BankPicture(width, height, draw)


def _bank_size(picture: AreaModel | ObjectGroup) -> tuple[float, float]:
    """Return the size a picture is drawn at in the bank: strips long and low, grids in square
    parts, groups in square spaces, other shapes square, all within a box."""
    most_width, most_height = BANK_PICTURE_WIDTH, BANK_PICTURE_HEIGHT
    if isinstance(picture, ObjectGroup):
        columns = min(picture.count, picture.per_row)
        rows = ceil(picture.count / picture.per_row)
        spacing = min(most_width / columns, most_height / rows, OBJECT_SPACING)
        return columns * spacing, rows * spacing
    split = picture.split
    if isinstance(split, Strip):
        return most_width, most_height * 0.35
    if isinstance(split, Grid):
        cell = min(most_width / split.columns, most_height / split.rows)
        return split.columns * cell, split.rows * cell
    side = min(most_width, most_height)
    return side, side
