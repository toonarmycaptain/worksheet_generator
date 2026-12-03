"""
PDF worksheets of quadrilaterals questions, with an optional answer key page.

Each problem is its number and question, then a groups question's table, its figures in rows,
or its sets one under another, each with its label, then what the student answers on: statements
to circle True or False, names to circle, a dot grid, lettered choices, an answer line, or lines
to explain on. Figures in a question are drawn at one scale, so a larger figure looks larger; a
cut figure is drawn larger, for its numbers. Best name questions, one figure each, go two to a
row, in columns, when two come together; everything else takes the page's width.

With a word list, every page of a sheet with a name to write starts with the names to copy. A
sheet for the self-check tiles case has no choices or answer lines, and ends with a page for the
answer bank and the pattern. A problem that would run past the bottom margin starts on the next
page.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import BinaryIO

from reportlab.pdfgen.canvas import Canvas

from core.cut_figures.data import CutQuestionData
from core.figure_groups.data import GroupsQuestionData
from core.figure_groups.representation import GROUPS_HEADINGS, groups_table
from core.figures.flat import DotGrid, ShownFigure
from core.quadrilaterals.data import (
    AllNamedQuestionData,
    BestNameQuestionData,
    DrawQuestionData,
    QuadrilateralsQuestion,
)
from core.quadrilaterals.representation import (
    TRUE_FALSE,
    WORD_LIST,
    answer_line,
    choice_text,
    choices_are_drawn,
    dot_grid,
    explained,
    figures,
    labels,
    quadrilaterals_tile_question,
    question,
    set_labels,
    solution,
    statements,
    uses_word_list,
    words_to_circle,
)
from core.question import MultipleChoice
from render.pdf.graphics.common import OUTLINE_COLOUR
from render.pdf.graphics.flat_figures import (
    MOST_STEP,
    dot_grid_size,
    draw_dot_grid,
    draw_figure,
    figure_size,
)
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    MARGIN,
    TEXT_INDENT,
    TEXT_SIZE,
    TEXT_WIDTH,
    Header,
    choice_label,
    correct_letters,
    new_pdf,
    start_page,
    text_width,
    wrap,
)
from render.pdf.page import (
    LINE_HEIGHT as KEY_LINE_HEIGHT,
)
from render.pdf.tables import draw_table
from render.pdf.tiles import draw_tiles_page

QUESTION_SIZE = 12  # every problem's text and its choices
LINE_HEIGHT = 16  # of a problem's text
NUMBER_WIDTH = 24  # from a problem's number to its text
COLUMN_GAP = 18
COLUMN_WIDTH = (CONTENT_WIDTH - COLUMN_GAP) / 2
BELOW_GAP = 8  # from a problem's text to its figures, and from those to what follows
ROW_GAP = 22  # from the bottom of a row of problems to the top of the next

FIGURE_HEIGHT = 64  # the most a figure in a row is drawn high
CUT_HEIGHT = 170  # the most a cut figure is drawn high, room for its sections' numbers
ROW_FIGURES = 5  # the most figures in a row: more go on as many rows as they need, shared evenly
FIGURE_GAP = 16  # between two figures' shares of a row
FIGURE_ROWS_GAP = 10  # between two rows of figures
LABEL_SIZE = 11  # a label under a figure, "Figure V", or a choice's letter
LABEL_ROOM = 18  # from the bottom of a figure's room down to the bottom of its label
SET_HEIGHT = 52  # the most a figure in a set is drawn high
SET_LABEL_WIDTH = 48  # room for "Set W" or "A)" left of a set
SET_GAP = 10  # between two sets
SET_BOX_COLOUR = (0.6, 0.6, 0.6)
SET_PADDING = 6  # inside a set's box, round its figures

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_GAP = 12  # between two choices in a row
ANSWER_LINE_DROP = 28  # from the top of an answer line's space down to the line
ANSWER_LINE_LENGTH = 160
NAMES_LINE_LENGTH = 300  # for names or numbers of sections to write
EXPLAIN_LINES = 2  # the page's width each, for a sentence to write
EXPLAIN_LINE_GAP = 26  # from one line to explain on down to the next

TABLE_TITLE_HEIGHT = 18  # a groups table's title, over it
TABLE_ROW_HEIGHT = 20
TABLE_WIDTHS = (60, 240)  # a groups table's columns: the group's number, its rule
STATEMENT_HEIGHT = 22  # a statement to circle True or False beside
TRUE_FALSE_WIDTH = 120  # room at a statement's right for "True   False"
CIRCLE_WORDS_HEIGHT = 22  # a row of names to circle one of
DOT_SPACING = 26  # a dot grid's, to draw on
KEY_DOT_SPACING = 12  # the answer key's example's dot grid
DOT_ROOM = 4  # round a dot grid, past its outer dots' middles
KEY_PICTURE_RAISE = 6  # the answer key's example's top, above the next text baseline
KEY_PICTURE_GAP = 30  # below the answer key's example

WORD_LIST_HEADING = "Word list:"
WORD_LIST_HEIGHT = 30  # the word list's box, under the header
WORD_LIST_GAP = 14  # from the word list's box down to the first problem


@dataclass(frozen=True)
class _Block:
    """A problem as laid out: its text's lines, its figures in rows, its sets, and what the
    student answers on."""

    lines: list[str]
    table: tuple[str, tuple[tuple[str, str], ...]] | None  # a groups question's title and rows
    rows: tuple[tuple[ShownFigure, ...], ...]  # figures, in rows
    figure_height: float  # the most each row of figures is drawn high
    labels: tuple[str, ...]  # under the figures, in order, or none
    lettered: bool  # whether the figures are choices, lettered as choices are
    sets: tuple[tuple[ShownFigure, ...], ...]
    set_labels: tuple[str, ...]  # left of the sets, in order, or none, when they're choices
    statements: tuple[str, ...]  # to circle True or False beside, each
    circle_words: tuple[str, ...]  # names to circle one of
    grid: DotGrid | None  # to draw on
    choices: tuple[str, ...]  # lettered choices, written
    answer_line: bool
    line_length: float  # of the answer line
    explained: bool  # whether the answer is a sentence, on lines the page's width
    wide: bool  # whether it takes the page's width, not a column
    words: bool  # whether its answer is a name to write, which a word list holds


def render_quadrilaterals_worksheet(
    questions: Sequence[QuadrilateralsQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
    word_list: bool = True,
) -> None:
    """
    Render quadrilaterals problems, and the answer key if requested, to ``path``, each page
    starting with the names to copy, with ``word_list``, when the sheet has a name to write.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with why. ``path`` is a filename or a binary file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must be written,
    with different answers, as ``core.quadrilaterals.generator`` makes them, and the answer bank
    and pattern follow on a page of their own. ``slot_of[i]`` is the slot of question i + 1's
    answer, as in ``core.self_check_tiles``, so there are at most 12 questions. The answer key
    adds each answer's slot letter.
    """
    tiles = slot_of is not None
    pdf = new_pdf(path, header.title)
    blocks = [_block(each, tiles) for each in questions]
    words = word_list and any(block.words for block in blocks)
    top = _start_page(pdf, header, words)
    for row in _rows(blocks):
        height = max(_height(block) for _, block in row)
        if top - height < MARGIN:
            pdf.showPage()
            top = _start_page(pdf, header, words)
        for column, (index, block) in enumerate(row):
            x = MARGIN + column * (COLUMN_WIDTH + COLUMN_GAP)
            _draw_block(pdf, index + 1, block, x, top)
        top -= height + ROW_GAP

    solutions = [_solution(each) for each in questions]
    if slot_of is not None:
        tile_questions = [quadrilaterals_tile_question(each.data) for each in questions]
        draw_tiles_page(pdf, header, [each.answer for each in tile_questions], slot_of)
        solutions = [
            f"{entry}    ({choice_label(slot)[0]})"
            for entry, slot in zip(solutions, slot_of, strict=True)
        ]
    if answer_key:
        examples = [
            each.data if isinstance(each.data, DrawQuestionData) else None for each in questions
        ]
        _draw_answer_key(pdf, header, solutions, examples)
    pdf.save()


def _draw_answer_key(
    pdf: Canvas,
    header: Header,
    solutions: Sequence[str],
    examples: Sequence[DrawQuestionData | None],
) -> None:
    """
    Draw the answer key, starting on a new page, with each solution numbered and wrapped, as
    ``draw_answer_key`` does, a drawing question's example drawn under it on a small dot grid.
    A solution that would run past the bottom margin starts on the next page.
    """
    key_header = replace(header, title=f"{header.title}: Answer Key", name_line=False)
    pdf.showPage()
    y = start_page(pdf, key_header)
    for number, (entry, example) in enumerate(zip(solutions, examples, strict=True), start=1):
        lines = wrap(entry, TEXT_SIZE, TEXT_WIDTH, sums=False)
        picture = 0.0
        if example is not None:
            picture = (
                dot_grid_size(example.grid, KEY_DOT_SPACING)[1]
                + KEY_PICTURE_GAP
                - KEY_PICTURE_RAISE
            )
        if y - (len(lines) - 1) * KEY_LINE_HEIGHT - picture < MARGIN + KEY_LINE_HEIGHT:
            pdf.showPage()
            y = start_page(pdf, key_header)
        pdf.setFont(FONT, TEXT_SIZE)
        pdf.drawString(MARGIN, y, f"{number}.")
        for line in lines:
            pdf.drawString(MARGIN + TEXT_INDENT, y, line)
            y -= KEY_LINE_HEIGHT
        if example is not None:
            grid = replace(example.grid, drawn=example.answer)
            draw_dot_grid(
                pdf, MARGIN + TEXT_INDENT + DOT_ROOM, y + KEY_PICTURE_RAISE, grid, KEY_DOT_SPACING
            )
            y -= picture


def _solution(each: QuadrilateralsQuestion) -> str:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    if isinstance(each.response, MultipleChoice):
        return f"{correct_letters(each.response)}) {solution(each.data, choices=True)}"
    return solution(each.data)


def _start_page(pdf: Canvas, header: Header, words: bool) -> float:
    """Start a page's header and footer, and the word list under them with ``words``, and return
    the top of the first problem."""
    top = start_page(pdf, header)
    if not words:
        return top
    pdf.saveState()
    pdf.setStrokeColor(OUTLINE_COLOUR)
    pdf.setLineWidth(1)
    box_top = top + 6
    pdf.rect(MARGIN, box_top - WORD_LIST_HEIGHT, CONTENT_WIDTH, WORD_LIST_HEIGHT)
    baseline = box_top - WORD_LIST_HEIGHT / 2 - QUESTION_SIZE * 0.35
    pdf.setFont(BOLD_FONT, QUESTION_SIZE)
    pdf.drawString(MARGIN + 10, baseline, WORD_LIST_HEADING)
    heading = text_width(WORD_LIST_HEADING, QUESTION_SIZE) + 24
    widths = [text_width(word, QUESTION_SIZE) for word in WORD_LIST]
    gap = (CONTENT_WIDTH - heading - 10 - sum(widths)) / (len(WORD_LIST) - 1)
    pdf.setFont(FONT, QUESTION_SIZE)
    x = MARGIN + heading
    for word, width in zip(WORD_LIST, widths, strict=True):
        pdf.drawString(x, baseline, word)
        x += width + gap
    pdf.restoreState()
    return box_top - WORD_LIST_HEIGHT - WORD_LIST_GAP


def _block(each: QuadrilateralsQuestion, tiles: bool) -> _Block:
    """Return a problem as laid out."""
    data = each.data
    choices = isinstance(each.response, MultipleChoice)
    wide = not isinstance(data, BestNameQuestionData)
    width = (CONTENT_WIDTH if wide else COLUMN_WIDTH) - NUMBER_WIDTH
    shown = figures(data)
    per_row = -(-len(shown) // -(-len(shown) // ROW_FIGURES)) if shown else 0
    written: tuple[str, ...] = ()
    if isinstance(each.response, MultipleChoice) and not choices_are_drawn(data, choices):
        written = tuple(
            text for option in each.response.options if (text := choice_text(option)) is not None
        )
    is_set = isinstance(data, AllNamedQuestionData)
    cut = isinstance(data, CutQuestionData)
    return _Block(
        lines=wrap(question(data, choices, tiles), QUESTION_SIZE, width, sums=False),
        table=groups_table(data) if isinstance(data, GroupsQuestionData) else None,
        rows=tuple(shown[start : start + per_row] for start in range(0, len(shown), per_row or 1)),
        figure_height=CUT_HEIGHT if cut else FIGURE_HEIGHT,
        labels=labels(data, choices),
        lettered=choices_are_drawn(data, choices) and not is_set,
        sets=data.sets if isinstance(data, AllNamedQuestionData) else (),
        set_labels=set_labels(data, choices) if isinstance(data, AllNamedQuestionData) else (),
        statements=statements(data, choices),
        circle_words=words_to_circle(data, choices),
        grid=dot_grid(data),
        choices=written,
        answer_line=answer_line(data, choices, tiles),
        line_length=NAMES_LINE_LENGTH if cut else ANSWER_LINE_LENGTH,
        explained=explained(data, choices),
        wide=wide,
        words=uses_word_list(data, choices, tiles),
    )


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


# --- figures


def _step(
    rows: Sequence[Sequence[ShownFigure]], share: float, height: float, most: float = MOST_STEP
) -> float:
    """Return the points per lattice step that lets every figure in ``rows`` fit a share of a
    row ``share`` wide and ``height`` high, up to ``most``."""
    sizes = [figure_size(shown, 1) for row in rows for shown in row]
    return min(
        most,
        *(share / unit_width for unit_width, _ in sizes),
        *(height / unit_height for _, unit_height in sizes),
    )


def _share(width: float, count: int) -> float:
    """Return the width of each of ``count`` figures' shares of a row ``width`` wide."""
    return (width - (count - 1) * FIGURE_GAP) / count


def _draw_figure_row(
    pdf: Canvas,
    x: float,
    top: float,
    width: float,
    height: float,
    row: Sequence[ShownFigure],
    step: float,
    count: int,
) -> list[float]:
    """Draw ``row`` side by side at ``step`` points a step, each in the middle of one of
    ``count`` equal shares of ``width``, ``height`` high, from the left, and return the middle of
    each share."""
    share = _share(width, count)
    middles = []
    for index, shown in enumerate(row):
        left = x + index * (share + FIGURE_GAP)
        unit_width, unit_height = figure_size(shown, 1)
        drawn_width, drawn_height = unit_width * step, unit_height * step
        draw_figure(
            pdf, left + (share - drawn_width) / 2, top - (height - drawn_height) / 2, shown, step
        )
        middles.append(left + share / 2)
    return middles


def _label(pdf: Canvas, middle: float, bottom: float, label: str, lettered: bool) -> None:
    """Draw a label centred under a figure whose room's bottom is at ``bottom``: a choice's
    letter in bold."""
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT if lettered else FONT, LABEL_SIZE)
    pdf.drawCentredString(middle, bottom - LABEL_ROOM + 4, label)


def _labelled(block: _Block) -> bool:
    """Whether a problem's figures have labels under them: their letters, or choices' letters."""
    return bool(block.labels) or block.lettered


def _rows_height(block: _Block) -> float:
    """Return the height a problem's rows of figures take, with their labels."""
    if not block.rows:
        return 0
    row = block.figure_height + (LABEL_ROOM if _labelled(block) else 0)
    return len(block.rows) * row + (len(block.rows) - 1) * FIGURE_ROWS_GAP


def _draw_rows(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's rows of figures from ``top`` down, at one scale, each labelled."""
    width = _text_width(block)
    height = block.figure_height
    count = max(len(row) for row in block.rows)
    # a cut figure's numbers are a size, so it's drawn as large as it fits, past MOST_STEP
    most = MOST_STEP if height == FIGURE_HEIGHT else height
    step = _step(block.rows, _share(width, count), height, most)
    position = 0
    for row in block.rows:
        middles = _draw_figure_row(pdf, left, top, width, height, row, step, count)
        for middle in middles:
            if block.lettered:
                _label(pdf, middle, top - height, choice_label(position)[0], True)
            elif block.labels:
                _label(pdf, middle, top - height, block.labels[position], False)
            position += 1
        top -= height + (LABEL_ROOM if _labelled(block) else 0) + FIGURE_ROWS_GAP


def _sets_height(block: _Block) -> float:
    """Return the height a problem's sets take, one under another."""
    if not block.sets:
        return 0
    return len(block.sets) * (SET_HEIGHT + 2 * SET_PADDING) + (len(block.sets) - 1) * SET_GAP


def _draw_sets(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's sets one under another, each in a box with its label at its left: a
    choice's letter in bold, when they're choices. Every figure is drawn at one scale."""
    width = _text_width(block) - SET_LABEL_WIDTH - 2 * SET_PADDING
    count = max(len(each) for each in block.sets)
    step = _step(block.sets, _share(width, count), SET_HEIGHT)
    box_left = left + SET_LABEL_WIDTH
    for index, figures_set in enumerate(block.sets):
        box_height = SET_HEIGHT + 2 * SET_PADDING
        pdf.saveState()
        pdf.setStrokeColorRGB(*SET_BOX_COLOUR)
        pdf.setLineWidth(0.8)
        pdf.rect(box_left, top - box_height, _text_width(block) - SET_LABEL_WIDTH, box_height)
        pdf.restoreState()
        _draw_figure_row(
            pdf,
            box_left + SET_PADDING,
            top - SET_PADDING,
            width,
            SET_HEIGHT,
            figures_set,
            step,
            count,
        )
        lettered = not block.set_labels
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT if lettered else FONT, QUESTION_SIZE)
        label = choice_label(index) if lettered else block.set_labels[index]
        pdf.drawString(left, top - box_height / 2 - QUESTION_SIZE * 0.35, label)
        top -= box_height + SET_GAP


# --- choices


def _choices_per_row(block: _Block) -> int:
    """Return how many of a problem's written choices fit in a row: all of them, two, or one."""
    widest = max(text_width(choice, QUESTION_SIZE) for choice in block.choices)
    width = _text_width(block)
    return next(
        (
            per_row
            for per_row in (len(block.choices), 2)
            if LETTER_WIDTH + widest <= (width - (per_row - 1) * CHOICE_GAP) / per_row
        ),
        1,
    )


def _choices_height(block: _Block) -> float:
    """Return the height a problem's written choices take, a row of them a line high."""
    if not block.choices:
        return 0
    per_row = _choices_per_row(block)
    return -(-len(block.choices) // per_row) * LINE_HEIGHT


def _draw_choices(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's written choices in rows from ``top`` down, each after its letter."""
    per_row = _choices_per_row(block)
    share = (_text_width(block) - (per_row - 1) * CHOICE_GAP) / per_row
    for index, choice in enumerate(block.choices):
        row, column = divmod(index, per_row)
        x = left + column * (share + CHOICE_GAP)
        baseline = top - row * LINE_HEIGHT - QUESTION_SIZE * 0.85
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        pdf.drawString(x, baseline, choice_label(index))
        pdf.setFont(FONT, QUESTION_SIZE)
        pdf.drawString(x + LETTER_WIDTH, baseline, choice)


# --- a problem


def _height(block: _Block) -> float:
    """Return the height a problem takes, from the top of its first line."""
    height: float = len(block.lines) * LINE_HEIGHT
    parts = (
        _table_height(block),
        _rows_height(block),
        _sets_height(block),
        len(block.statements) * STATEMENT_HEIGHT,
        CIRCLE_WORDS_HEIGHT if block.circle_words else 0,
        _grid_height(block),
        _choices_height(block),
    )
    for part in parts:
        if part:
            height += BELOW_GAP + part
    if block.answer_line:
        height += ANSWER_LINE_DROP
    if block.explained:
        height += EXPLAIN_LINES * EXPLAIN_LINE_GAP
    return height


# --- tables, statements, names to circle and dot grids


def _table_height(block: _Block) -> float:
    """Return the height a groups question's table takes, with its title."""
    if block.table is None:
        return 0
    return TABLE_TITLE_HEIGHT + (len(block.table[1]) + 1) * TABLE_ROW_HEIGHT


def _draw_table(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a groups question's table from ``top`` down, its title over it, centred."""
    assert block.table is not None  # only a groups question's block is drawn with one
    title, rows = block.table
    width = sum(TABLE_WIDTHS)
    x = left + (_text_width(block) - width) / 2
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT, QUESTION_SIZE)
    pdf.drawCentredString(x + width / 2, top - QUESTION_SIZE, title)
    draw_table(
        pdf,
        x,
        top - TABLE_TITLE_HEIGHT,
        TABLE_WIDTHS,
        [TABLE_ROW_HEIGHT] * (len(rows) + 1),
        [GROUPS_HEADINGS, *rows],
        heading_row=True,
        heading_size=QUESTION_SIZE,
        body_size=QUESTION_SIZE,
    )


def _draw_statements(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw statements one under another, each numbered, with "True   False" at its right to
    circle one."""
    right = left + _text_width(block)
    for index, statement in enumerate(block.statements):
        baseline = top - index * STATEMENT_HEIGHT - QUESTION_SIZE
        pdf.setFillColor("black")
        pdf.setFont(FONT, QUESTION_SIZE)
        pdf.drawString(left, baseline, f"{index + 1})")
        pdf.drawString(left + LETTER_WIDTH, baseline, statement)
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        true, false = TRUE_FALSE
        pdf.drawString(right - TRUE_FALSE_WIDTH, baseline, true)
        pdf.drawRightString(right, baseline, false)


def _draw_circle_words(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw names in a row across the problem's width, spaced evenly, to circle one."""
    share = _text_width(block) / len(block.circle_words)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    for index, word in enumerate(block.circle_words):
        pdf.drawCentredString(left + (index + 0.5) * share, top - QUESTION_SIZE, word)


def _grid_height(block: _Block) -> float:
    """Return the height a dot grid to draw on takes."""
    if block.grid is None:
        return 0
    return dot_grid_size(block.grid, DOT_SPACING)[1] + 2 * DOT_ROOM


def _draw_block(pdf: Canvas, number: int, block: _Block, x: float, top: float) -> None:
    """Draw a problem with its top-left corner at (``x``, ``top``): its text, its figures or
    sets, its choices and its answer line."""
    left = x + NUMBER_WIDTH
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(x, top - QUESTION_SIZE * 0.85, f"{number}.")
    for line in block.lines:
        pdf.drawString(left, top - QUESTION_SIZE * 0.85, line)
        top -= LINE_HEIGHT
    if block.table is not None:
        top -= BELOW_GAP
        _draw_table(pdf, block, left, top)
        top -= _table_height(block)
    if block.rows:
        top -= BELOW_GAP
        _draw_rows(pdf, block, left, top)
        top -= _rows_height(block)
    if block.sets:
        top -= BELOW_GAP
        _draw_sets(pdf, block, left, top)
        top -= _sets_height(block)
    if block.statements:
        top -= BELOW_GAP
        _draw_statements(pdf, block, left, top)
        top -= len(block.statements) * STATEMENT_HEIGHT
    if block.circle_words:
        top -= BELOW_GAP
        _draw_circle_words(pdf, block, left, top)
        top -= CIRCLE_WORDS_HEIGHT
    if block.grid is not None:
        top -= BELOW_GAP
        draw_dot_grid(pdf, left + DOT_ROOM, top - DOT_ROOM, block.grid, DOT_SPACING)
        top -= _grid_height(block)
    if block.choices:
        top -= BELOW_GAP
        _draw_choices(pdf, block, left, top)
        top -= _choices_height(block)
    if block.answer_line:
        pdf.setStrokeColor("black")
        line_y = top - ANSWER_LINE_DROP + 4
        pdf.line(left, line_y, left + min(block.line_length, _text_width(block)), line_y)
    if block.explained:
        pdf.setStrokeColor("black")
        for index in range(1, EXPLAIN_LINES + 1):
            line_y = top - index * EXPLAIN_LINE_GAP + 4
            pdf.line(left, line_y, left + _text_width(block), line_y)
