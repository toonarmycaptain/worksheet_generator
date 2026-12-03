"""
PDF worksheets of sorting figures questions, with an optional answer key page.

Each problem is its number and question, then a groups question's table, a both sets question's
sets, its figures in rows,
each object labelled, or its groups in boxes, Group X over Group Y or Set A over Set B, then what
the student answers on: statements to circle True or False, names to circle, a list's blanks, a
table to fill in, names to write in a 2-by-2 table's boxes, a 2-by-2 or checks table to fill in,
sentences to end by circling words, two boxes or a Venn diagram to sort into, lettered choices,
written or as tables, or an answer line. Figures in a question are drawn at one scale, so a
larger figure looks larger; a cut figure is drawn larger, for its sections' numbers. Questions
showing one figure, a name or its parts to count, go two to a row, in columns, when two come
together; everything else takes the page's width.

With a word list, every page of a sheet with a name to write starts with the names to copy,
in as many rows as they need. A sheet for the self-check tiles case has no choices or answer
lines, and ends with a page for the answer bank and the pattern. A problem that would run past
the bottom margin starts on the next page.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import BinaryIO

from reportlab.pdfgen.canvas import Canvas

from core.cut_figures.data import CutQuestionData
from core.figure_groups.data import GroupsQuestionData
from core.figure_groups.representation import GROUPS_HEADINGS, groups_table
from core.figures.traits import Shown
from core.question import MultipleChoice
from core.sorting_figures.data import (
    Classification,
    CountPartsQuestionData,
    NameQuestionData,
    ObjectsQuestionData,
    SortingFiguresQuestion,
    TableQuestionData,
)
from core.sorting_figures.representation import (
    CHECK_MARK,
    CLASSIFICATION_HEADINGS,
    OBJECTS_HEADINGS,
    TRUE_FALSE,
    Cell,
    answer_line,
    choice_text,
    choices_are_grids,
    choices_are_tables,
    classification_rows,
    figures,
    figures_are_choices,
    grid,
    group_labels,
    groups,
    item_words,
    labels,
    list_blanks,
    objects_table,
    own_rule,
    question,
    rule_sentences,
    set_rules,
    solution,
    sort_boxes,
    sorting_figures_tile_question,
    statements,
    uses_word_list,
    venn_labels,
    word_list,
    words_to_circle,
)
from render.pdf.graphics.common import OUTLINE_COLOUR
from render.pdf.graphics.flat_figures import MOST_STEP, draw_figure, figure_size
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    MARGIN,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    new_pdf,
    start_page,
    text_width,
    wrap,
)
from render.pdf.tables import CELL_PADDING, LINE_GAP, draw_table
from render.pdf.tiles import draw_tiles_page

QUESTION_SIZE = 12  # every problem's text and its choices
LINE_HEIGHT = 16  # of a problem's text
NUMBER_WIDTH = 24  # from a problem's number to its text
COLUMN_GAP = 18
COLUMN_WIDTH = (CONTENT_WIDTH - COLUMN_GAP) / 2
BELOW_GAP = 8  # from a problem's text to its figures, and from those to what follows
ROW_GAP = 22  # from the bottom of a row of problems to the top of the next

FIGURE_HEIGHT = 64  # the most a figure in a row is drawn high
SINGLE_HEIGHT = 84  # the most a question's one figure is drawn high
CUT_HEIGHT = 170  # the most a cut figure is drawn high, room for its sections' numbers
ROW_FIGURES = 5  # the most figures in a row: more go on as many rows as they need, shared evenly
FIGURE_GAP = 16  # between two figures' shares of a row
FIGURE_ROWS_GAP = 10  # between two rows of figures
LABEL_SIZE = 11  # a label under a figure, "Figure V" or an object's name, or a choice's letter
LABEL_ROOM = 18  # from the bottom of a figure's room down to the bottom of its label
GROUP_HEIGHT = 56  # the most a figure in a group's box is drawn high
GROUP_LABEL_WIDTH = 62  # room for "Group X" left of a group's box
GROUP_GAP = 10  # between two groups' boxes
GROUP_BOX_COLOUR = (0.6, 0.6, 0.6)
GROUP_PADDING = 6  # inside a group's box, round its figures

RULE_INDENT = 16  # a set's rule, in from the problem's text
LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_GAP = 12  # between two choices in a row
ANSWER_LINE_DROP = 28  # from the top of an answer line's space down to the line
ANSWER_LINE_LENGTH = 160
NAMES_LINE_LENGTH = 300  # for a cut figure's section numbers or pieces' names to write
STATEMENT_HEIGHT = 22  # a statement to circle True or False beside
TRUE_FALSE_WIDTH = 120  # room at a statement's right for "True   False"
CIRCLE_WORDS_HEIGHT = 22  # a row of names to circle one of
BLANK_WIDTH = 40  # a list's blank to write a count on
BLANK_GAP = 6  # from a blank to its group's word
BLANKS_GAP = 28  # between two blanks' groups in a row
BLANKS_ROW_HEIGHT = 28

TABLE_ROW_HEIGHT = 22  # a written objects question's table
GROUPS_TITLE_HEIGHT = 18  # a groups table's title, over it
GROUPS_ROW_HEIGHT = 20
GROUPS_WIDTHS = (60, 240)  # a groups table's columns: the group's number, its rule
TABLE_WIDTHS = (160, 160)
CHOICE_TABLE_HEADING = 18  # a table to choose's heading row
CHOICE_TABLE_ROW = 30  # a table to choose's group's row, room for two objects' names
CHOICE_TABLE_GROUP = 64  # a table to choose's group column
CHOICE_TABLE_PADDING = 14  # round the widest object's name in its column
CHOICE_TABLE_SIZE = 10  # a table to choose's text
CHOICE_TABLES_GAP = 12  # between two rows of tables to choose

ITEM_WORDS_HEIGHT = 26  # the box of names a 2-by-2 table's boxes are written from
GRID_HEADINGS_SHARE = 0.4  # of a grid's width, its column of row headings
GRID_HEADING_HEIGHT = 22  # the least a grid's heading row is high
GRID_SIZE = 11  # a grid to fill in's text
GRID_BOX_HEIGHT = {True: 44, False: 26}  # a grid to fill in's row, a 2-by-2 table's or a checks
CHOICE_GRID_SIZE = 9  # a grid to choose's text
CHOICE_GRID_ROW = 20  # the least a grid to choose's row is high
CHECK_SIZE = 5  # half a check mark's width
SENTENCE_GAP = 6  # between a sentence's phrases to circle and the next sentence
SORT_BOX_HEIGHT = 80  # a box to sort figures into
SORT_BOX_GAP = 24  # between the two boxes
SORT_LABEL_SIZE = 11  # a box's or a Venn diagram's circle's label
RULE_LINE_DROP = 22  # from the top of a box of one's own to its rule's line
VENN_WIDTH = 460
VENN_HEIGHT = 206
VENN_RADIUS = 92
VENN_APART = 100  # between the circles' centres: an overlap 84 wide, room for three names
VENN_LABEL_WIDTH = 180  # each circle's label, centred over the circle's outer half

WORD_LIST_HEADING = "Word list:"
WORD_ROW_HEIGHT = 16  # a row of the word list
WORD_LIST_PADDING = 7  # inside the word list's box, over and under its rows
WORD_GAP = 16  # between two words in a row
WORD_LIST_GAP = 14  # from the word list's box down to the first problem


@dataclass(frozen=True)
class _Block:
    """A problem as laid out: its text's lines, its sets' rules, its figures in rows, its groups
    in boxes, and what the student answers on."""

    lines: list[str]
    groups_table: tuple[str, tuple[tuple[str, str], ...]] | None  # a groups question's title, rows
    rules: tuple[str, ...]  # a both sets question's sets, a line each
    rows: tuple[tuple[Shown, ...], ...]  # figures, in rows
    figure_height: float  # the most each row of figures is drawn high
    labels: tuple[str, ...]  # under the figures, in order, or none
    lettered: bool  # whether the figures are choices, lettered as choices are
    groups: tuple[tuple[Shown, ...], ...]  # in boxes, one under another
    group_labels: tuple[str, ...]  # left of the groups' boxes, in order
    statements: tuple[str, ...]  # to circle True or False beside, each
    circle_words: tuple[str, ...]  # names to circle one of
    blanks: tuple[str, ...]  # a list's groups, each after a blank for its count
    table: tuple[tuple[str, str], ...]  # a table to fill in: each object, and a blank
    tables: tuple[tuple[tuple[str, str], ...], ...]  # lettered tables of groups to choose
    item_words: tuple[str, ...]  # names to write in a 2-by-2 table's boxes, in a box
    grid: tuple[tuple[Cell, ...], ...]  # a 2-by-2 or checks table to fill in, or none
    boxes_high: bool  # whether its table's boxes have room for names, as a 2-by-2 table's do
    grids: tuple[tuple[tuple[Cell, ...], ...], ...]  # lettered 2-by-2 or checks tables to choose
    sentences: tuple[tuple[str, tuple[str, ...]], ...]  # each start, and phrases to circle one of
    sort_boxes: tuple[str, ...]  # two boxes' labels, side by side, to sort figures into
    own_rule: bool  # whether each box has a line for its rule
    venn: tuple[str, ...]  # a Venn diagram's circles' labels, or none
    choices: tuple[str, ...]  # lettered choices, written
    answer_line: bool
    line_length: float  # the answer line's, when it has one
    wide: bool  # whether it takes the page's width, not a column
    words: bool  # whether its answer is a name to write, which a word list holds


def render_sorting_figures_worksheet(
    questions: Sequence[SortingFiguresQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
    word_list_shown: bool = True,
) -> None:
    """
    Render sorting figures problems, and the answer key if requested, to ``path``, each page
    starting with the names to copy, with ``word_list_shown``, when the sheet has a name to
    write.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with why. ``path`` is a filename or a binary file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must be written,
    with different answers, as ``core.sorting_figures.generator`` makes them, and the answer bank
    and pattern follow on a page of their own. ``slot_of[i]`` is the slot of question i + 1's
    answer, as in ``core.self_check_tiles``, so there are at most 12 questions. The answer key
    adds each answer's slot letter.
    """
    tiles = slot_of is not None
    pdf = new_pdf(path, header.title)
    blocks = [_block(each, tiles) for each in questions]
    words: tuple[str, ...] = ()
    if word_list_shown:
        words = word_list(
            each.data for each, block in zip(questions, blocks, strict=True) if block.words
        )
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
        tile_questions = [sorting_figures_tile_question(each.data) for each in questions]
        draw_tiles_page(pdf, header, [each.answer for each in tile_questions], slot_of)
        solutions = [
            f"{entry}    ({choice_label(slot)[0]})"
            for entry, slot in zip(solutions, slot_of, strict=True)
        ]
    if answer_key:
        draw_answer_key(pdf, header, solutions, sums=False)
    pdf.save()


def _solution(each: SortingFiguresQuestion) -> str:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    if isinstance(each.response, MultipleChoice):
        return f"{correct_letters(each.response)}) {solution(each.data, choices=True)}"
    return solution(each.data)


# --- the word list


def _word_rows(words: Sequence[str]) -> list[list[str]]:
    """Return the word list's words in rows, as many to a row as fit right of its heading."""
    room = CONTENT_WIDTH - text_width(WORD_LIST_HEADING, QUESTION_SIZE) - 34
    rows: list[list[str]] = [[]]
    used = 0.0
    for word in words:
        width = text_width(word, QUESTION_SIZE)
        if rows[-1] and used + WORD_GAP + width > room:
            rows.append([])
            used = 0.0
        used += (WORD_GAP if rows[-1] else 0) + width
        rows[-1].append(word)
    return rows


def _start_page(pdf: Canvas, header: Header, words: Sequence[str]) -> float:
    """Start a page's header and footer, and the word list under them when there are
    ``words``, and return the top of the first problem."""
    top = start_page(pdf, header)
    if not words:
        return top
    rows = _word_rows(words)
    height = len(rows) * WORD_ROW_HEIGHT + 2 * WORD_LIST_PADDING
    box_top = top + 6
    pdf.saveState()
    pdf.setStrokeColor(OUTLINE_COLOUR)
    pdf.setLineWidth(1)
    pdf.rect(MARGIN, box_top - height, CONTENT_WIDTH, height)
    first = box_top - WORD_LIST_PADDING - WORD_ROW_HEIGHT / 2 - QUESTION_SIZE * 0.35
    pdf.setFont(BOLD_FONT, QUESTION_SIZE)
    pdf.drawString(MARGIN + 10, first, WORD_LIST_HEADING)
    left = MARGIN + text_width(WORD_LIST_HEADING, QUESTION_SIZE) + 24
    pdf.setFont(FONT, QUESTION_SIZE)
    for index, row in enumerate(rows):
        x = left
        for word in row:
            pdf.drawString(x, first - index * WORD_ROW_HEIGHT, word)
            x += text_width(word, QUESTION_SIZE) + WORD_GAP
    pdf.restoreState()
    return box_top - height - WORD_LIST_GAP


# --- a problem's layout


def _block(each: SortingFiguresQuestion, tiles: bool) -> _Block:
    """Return a problem as laid out."""
    data = each.data
    choices = isinstance(each.response, MultipleChoice)
    single = isinstance(data, NameQuestionData | CountPartsQuestionData)
    cut = isinstance(data, CutQuestionData)
    width = (COLUMN_WIDTH if single else CONTENT_WIDTH) - NUMBER_WIDTH
    shown = figures(data)
    per_row = -(-len(shown) // -(-len(shown) // ROW_FIGURES)) if shown else 0
    written: tuple[str, ...] = ()
    tables: tuple[tuple[tuple[str, str], ...], ...] = ()
    grids: tuple[tuple[tuple[Cell, ...], ...], ...] = ()
    if isinstance(each.response, MultipleChoice):
        options = each.response.options
        if choices_are_grids(data, choices):
            grids = tuple(grid(data, option) for option in options)
        elif choices_are_tables(data, choices):
            assert isinstance(data, ObjectsQuestionData)  # only its choices are tables
            tables = tuple(
                classification_rows(option, data)
                for option in options
                if isinstance(option, Classification)
            )
        else:
            written = tuple(
                text for option in options if (text := choice_text(option, data)) is not None
            )
    return _Block(
        lines=wrap(question(data, choices, tiles), QUESTION_SIZE, width, sums=False),
        groups_table=groups_table(data) if isinstance(data, GroupsQuestionData) else None,
        rules=set_rules(data),
        rows=tuple(shown[start : start + per_row] for start in range(0, len(shown), per_row or 1)),
        figure_height=SINGLE_HEIGHT if single else CUT_HEIGHT if cut else FIGURE_HEIGHT,
        labels=labels(data, choices),
        lettered=figures_are_choices(data, choices),
        groups=groups(data),
        group_labels=group_labels(data),
        statements=statements(data, choices),
        circle_words=words_to_circle(data, choices),
        blanks=list_blanks(data, choices),
        table=objects_table(data, choices),
        tables=tables,
        item_words=item_words(data, choices),
        grid=() if choices else grid(data),
        boxes_high=isinstance(data, TableQuestionData),
        grids=grids,
        sentences=rule_sentences(data, choices),
        sort_boxes=sort_boxes(data, choices),
        own_rule=own_rule(data),
        venn=venn_labels(data),
        choices=written,
        answer_line=answer_line(data, choices, tiles),
        line_length=NAMES_LINE_LENGTH if cut else ANSWER_LINE_LENGTH,
        wide=not single,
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
    rows: Sequence[Sequence[Shown]], share: float, height: float, most: float = MOST_STEP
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
    row: Sequence[Shown],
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
    """Whether a problem's figures have labels under them: their letters or names, or choices'
    letters."""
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
    most = height if height == CUT_HEIGHT else MOST_STEP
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


def _groups_table_height(block: _Block) -> float:
    """Return the height a groups question's table takes, with its title."""
    if block.groups_table is None:
        return 0
    return GROUPS_TITLE_HEIGHT + (len(block.groups_table[1]) + 1) * GROUPS_ROW_HEIGHT


def _draw_groups_table(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a groups question's table from ``top`` down, its title over it, centred."""
    assert block.groups_table is not None  # only a groups question's block is drawn with one
    title, rows = block.groups_table
    width = sum(GROUPS_WIDTHS)
    x = left + (_text_width(block) - width) / 2
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT, QUESTION_SIZE)
    pdf.drawCentredString(x + width / 2, top - QUESTION_SIZE, title)
    draw_table(
        pdf,
        x,
        top - GROUPS_TITLE_HEIGHT,
        GROUPS_WIDTHS,
        [GROUPS_ROW_HEIGHT] * (len(rows) + 1),
        [GROUPS_HEADINGS, *rows],
        heading_row=True,
        heading_size=QUESTION_SIZE,
        body_size=QUESTION_SIZE,
    )


def _groups_height(block: _Block) -> float:
    """Return the height a problem's groups' boxes take, one under another."""
    if not block.groups:
        return 0
    box = GROUP_HEIGHT + 2 * GROUP_PADDING
    return len(block.groups) * box + (len(block.groups) - 1) * GROUP_GAP


def _draw_groups(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's groups one under another, each in a box with its label at its left.
    Every figure is drawn at one scale."""
    box_width = _text_width(block) - GROUP_LABEL_WIDTH
    width = box_width - 2 * GROUP_PADDING
    count = max(len(each) for each in block.groups)
    step = _step(block.groups, _share(width, count), GROUP_HEIGHT)
    box_left = left + GROUP_LABEL_WIDTH
    box_height = GROUP_HEIGHT + 2 * GROUP_PADDING
    for group, label in zip(block.groups, block.group_labels, strict=True):
        pdf.saveState()
        pdf.setStrokeColorRGB(*GROUP_BOX_COLOUR)
        pdf.setLineWidth(0.8)
        pdf.rect(box_left, top - box_height, box_width, box_height)
        pdf.restoreState()
        _draw_figure_row(
            pdf,
            box_left + GROUP_PADDING,
            top - GROUP_PADDING,
            width,
            GROUP_HEIGHT,
            group,
            step,
            count,
        )
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        pdf.drawString(left, top - box_height / 2 - QUESTION_SIZE * 0.35, label)
        top -= box_height + GROUP_GAP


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


def _table_cells(rows: tuple[tuple[str, str], ...]) -> list[tuple[str, str]]:
    """Return a table to choose's cells: each group's word, and its objects a line each."""
    return [(word, objects.replace(", ", "\n")) for word, objects in rows]


def _objects_width(block: _Block) -> float:
    """Return the width of the object column of every table to choose, so all are one size."""
    names = [
        line
        for table in block.tables
        for _, objects in _table_cells(table)
        for line in objects.split("\n")
    ]
    widest = max(text_width(name, CHOICE_TABLE_SIZE) for name in [*names, "Object"])
    return widest + 2 * CHOICE_TABLE_PADDING


def _tables_per_row(block: _Block) -> int:
    """Return how many tables to choose fit in a row: two, or one."""
    table = LETTER_WIDTH + CHOICE_TABLE_GROUP + _objects_width(block)
    return 2 if 2 * table + CHOICE_GAP <= _text_width(block) else 1


def _table_height(rows: int) -> float:
    """Return the height of a table to choose with ``rows`` groups."""
    return CHOICE_TABLE_HEADING + rows * CHOICE_TABLE_ROW


def _tables_height(block: _Block) -> float:
    """Return the height a problem's tables to choose take, in rows."""
    if not block.tables:
        return 0
    rows = -(-len(block.tables) // _tables_per_row(block))
    return rows * _table_height(len(block.tables[0])) + (rows - 1) * CHOICE_TABLES_GAP


def _draw_tables(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's tables to choose in rows from ``top`` down, each after its letter."""
    per_row = _tables_per_row(block)
    share = (_text_width(block) - (per_row - 1) * CHOICE_GAP) / per_row
    widths = (CHOICE_TABLE_GROUP, _objects_width(block))
    height = _table_height(len(block.tables[0]))
    for index, table in enumerate(block.tables):
        row, column = divmod(index, per_row)
        x = left + column * (share + CHOICE_GAP)
        table_top = top - row * (height + CHOICE_TABLES_GAP)
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        pdf.drawString(x, table_top - QUESTION_SIZE * 0.85, choice_label(index))
        draw_table(
            pdf,
            x + LETTER_WIDTH,
            table_top,
            widths,
            [CHOICE_TABLE_HEADING] + [CHOICE_TABLE_ROW] * len(table),
            [CLASSIFICATION_HEADINGS, *_table_cells(table)],
            heading_row=True,
            heading_size=CHOICE_TABLE_SIZE,
            body_size=CHOICE_TABLE_SIZE,
        )


# --- sets' rules, statements, names to circle, blanks and tables to fill in


def _draw_rules(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a both sets question's sets, a line each, set in from its text."""
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    for index, rule in enumerate(block.rules):
        pdf.drawString(left + RULE_INDENT, top - index * LINE_HEIGHT - QUESTION_SIZE * 0.85, rule)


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


def _blank_rows(block: _Block) -> list[list[str]]:
    """Return a list's groups in rows, as many to a row as fit, each after its blank."""
    rows: list[list[str]] = [[]]
    used = 0.0
    for word in block.blanks:
        width = BLANK_WIDTH + BLANK_GAP + text_width(word, QUESTION_SIZE)
        if rows[-1] and used + BLANKS_GAP + width > _text_width(block):
            rows.append([])
            used = 0.0
        used += (BLANKS_GAP if rows[-1] else 0) + width
        rows[-1].append(word)
    return rows


def _blanks_height(block: _Block) -> float:
    """Return the height a list's blanks take."""
    return len(_blank_rows(block)) * BLANKS_ROW_HEIGHT if block.blanks else 0


def _draw_blanks(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a list's groups in rows, each word after a line to write its count on."""
    pdf.setFillColor("black")
    pdf.setStrokeColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    for index, row in enumerate(_blank_rows(block)):
        baseline = top - index * BLANKS_ROW_HEIGHT - BLANKS_ROW_HEIGHT + 8
        x = left
        for word in row:
            pdf.line(x, baseline - 2, x + BLANK_WIDTH, baseline - 2)
            pdf.drawString(x + BLANK_WIDTH + BLANK_GAP, baseline, word)
            x += BLANK_WIDTH + BLANK_GAP + text_width(word, QUESTION_SIZE) + BLANKS_GAP


def _table_to_fill_height(block: _Block) -> float:
    """Return the height a written objects question's table takes."""
    return (len(block.table) + 1) * TABLE_ROW_HEIGHT if block.table else 0


def _draw_table_to_fill(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a written objects question's table, each object's group left blank, centred."""
    x = left + (_text_width(block) - sum(TABLE_WIDTHS)) / 2
    draw_table(
        pdf,
        x,
        top,
        TABLE_WIDTHS,
        [TABLE_ROW_HEIGHT] * (len(block.table) + 1),
        [OBJECTS_HEADINGS, *((name, None) for name, _ in block.table)],
        heading_row=True,
        heading_size=QUESTION_SIZE,
        body_size=QUESTION_SIZE,
    )


# --- 2-by-2 and checks tables, sentences to end, boxes and Venn diagrams to sort into


def _draw_item_words(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw the names a 2-by-2 table's boxes are written from, in a row in a box, spaced
    evenly."""
    width = _text_width(block)
    pdf.saveState()
    pdf.setStrokeColor(OUTLINE_COLOUR)
    pdf.setLineWidth(1)
    pdf.rect(left, top - ITEM_WORDS_HEIGHT, width, ITEM_WORDS_HEIGHT)
    pdf.restoreState()
    share = width / len(block.item_words)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    baseline = top - ITEM_WORDS_HEIGHT / 2 - QUESTION_SIZE * 0.35
    for index, word in enumerate(block.item_words):
        pdf.drawCentredString(left + (index + 0.5) * share, baseline, word)


@dataclass(frozen=True)
class _GridLayout:
    """A grid as drawn: its columns' widths, its rows' heights, and its cells' text, a line too
    long for its column broken onto more."""

    widths: tuple[float, ...]
    heights: tuple[float, ...]
    cells: tuple[tuple[str | None, ...], ...]
    size: float  # of its text


def _grid_layout(
    cells: Sequence[Sequence[Cell]], width: float, size: float, least: float
) -> _GridLayout:
    """Return a grid ``width`` wide laid out, its headings' column ``GRID_HEADINGS_SHARE`` of
    it and the rest shared evenly, its text at ``size`` broken to fit its columns, and each row
    below the headings at least ``least`` high. A check mark's cell is left empty, for
    ``_draw_grid`` to draw it."""
    others = len(cells[0]) - 1
    first = width * GRID_HEADINGS_SHARE
    widths = (first, *([(width - first) / others] * others))
    texts = tuple(
        tuple(
            "\n".join(wrap(cell, size, widths[column] - 2 * CELL_PADDING, sums=False))
            if isinstance(cell, str) and cell
            else None
            for column, cell in enumerate(row)
        )
        for row in cells
    )
    heights = tuple(
        max(
            GRID_HEADING_HEIGHT if index == 0 else least,
            *((text.count("\n") + 1) * (size + LINE_GAP) + 8 for text in row if text),
        )
        for index, row in enumerate(texts)
    )
    return _GridLayout(widths, heights, texts, size)


def _draw_grid(
    pdf: Canvas, cells: Sequence[Sequence[Cell]], layout: _GridLayout, x: float, top: float
) -> None:
    """Draw a grid laid out as ``layout`` with its top-left corner at (``x``, ``top``), its
    first row and column shaded headings, and a check mark in each box ``cells`` checks."""
    draw_table(
        pdf,
        x,
        top,
        layout.widths,
        layout.heights,
        layout.cells,
        heading_row=True,
        heading_column=True,
        heading_size=layout.size,
        body_size=layout.size,
    )
    pdf.saveState()
    pdf.setStrokeColor("black")
    pdf.setLineWidth(1.5)
    row_top = top
    for row, height in zip(cells, layout.heights, strict=True):
        column_left = x
        for cell, width in zip(row, layout.widths, strict=True):
            if cell is CHECK_MARK:
                middle_x, middle_y = column_left + width / 2, row_top - height / 2
                tick = pdf.beginPath()
                tick.moveTo(middle_x - CHECK_SIZE, middle_y)
                tick.lineTo(middle_x - CHECK_SIZE / 3, middle_y - CHECK_SIZE * 0.8)
                tick.lineTo(middle_x + CHECK_SIZE * 1.2, middle_y + CHECK_SIZE)
                pdf.drawPath(tick, stroke=1, fill=0)
            column_left += width
        row_top -= height
    pdf.restoreState()


def _grid_to_fill(block: _Block) -> _GridLayout:
    """Return a problem's table to fill in laid out, most of its width wide."""
    least = GRID_BOX_HEIGHT[block.boxes_high]
    return _grid_layout(block.grid, _text_width(block) * 0.85, GRID_SIZE, least)


def _grid_to_fill_height(block: _Block) -> float:
    """Return the height a problem's table to fill in takes."""
    return sum(_grid_to_fill(block).heights) if block.grid else 0


def _draw_grid_to_fill(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's 2-by-2 or checks table to fill in, its boxes empty."""
    _draw_grid(pdf, block.grid, _grid_to_fill(block), left, top)


def _grid_share(block: _Block) -> float:
    """Return the width of each of a problem's grids to choose, two to a row, after its
    letter."""
    return (_text_width(block) - CHOICE_GAP) / 2 - LETTER_WIDTH


def _choice_grids(block: _Block) -> list[_GridLayout]:
    """Return a problem's grids to choose laid out, every one the same size: each row as high
    as that row is in any of them."""
    layouts = [
        _grid_layout(each, _grid_share(block), CHOICE_GRID_SIZE, CHOICE_GRID_ROW)
        for each in block.grids
    ]
    heights = tuple(max(each) for each in zip(*(layout.heights for layout in layouts), strict=True))
    return [_GridLayout(each.widths, heights, each.cells, each.size) for each in layouts]


def _grids_height(block: _Block) -> float:
    """Return the height a problem's grids to choose take, two to a row."""
    if not block.grids:
        return 0
    rows = -(-len(block.grids) // 2)
    return rows * sum(_choice_grids(block)[0].heights) + (rows - 1) * CHOICE_TABLES_GAP


def _draw_grids(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw a problem's grids to choose, two to a row from ``top`` down, each after its
    letter."""
    layouts = _choice_grids(block)
    height = sum(layouts[0].heights)
    for index, (cells, layout) in enumerate(zip(block.grids, layouts, strict=True)):
        row, column = divmod(index, 2)
        x = left + column * (_grid_share(block) + LETTER_WIDTH + CHOICE_GAP)
        grid_top = top - row * (height + CHOICE_TABLES_GAP)
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        pdf.drawString(x, grid_top - QUESTION_SIZE * 0.85, choice_label(index))
        _draw_grid(pdf, cells, layout, x + LETTER_WIDTH, grid_top)


def _phrases_per_row(block: _Block, phrases: Sequence[str]) -> int:
    """Return how many of a sentence's phrases to circle fit in a row: all of them, two, or
    one."""
    widest = max(text_width(each, QUESTION_SIZE) for each in phrases)
    width = _text_width(block)
    return next(
        (count for count in (len(phrases), 2) if widest + CHOICE_GAP <= width / count),
        1,
    )


def _sentence_height(block: _Block, phrases: Sequence[str]) -> float:
    """Return the height a sentence and its phrases to circle take."""
    rows = -(-len(phrases) // _phrases_per_row(block, phrases))
    return LINE_HEIGHT + rows * CIRCLE_WORDS_HEIGHT


def _sentences_height(block: _Block) -> float:
    """Return the height a problem's sentences to end take, one under another."""
    if not block.sentences:
        return 0
    heights = [_sentence_height(block, phrases) for _, phrases in block.sentences]
    return sum(heights) + (len(heights) - 1) * SENTENCE_GAP


def _draw_sentences(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw each sentence's start, then its phrases in rows under it, spaced evenly, to circle
    the one that ends it."""
    for start, phrases in block.sentences:
        pdf.setFillColor("black")
        pdf.setFont(FONT, QUESTION_SIZE)
        pdf.drawString(left, top - QUESTION_SIZE * 0.85, f"{start} ...")
        per_row = _phrases_per_row(block, phrases)
        share = _text_width(block) / per_row
        for index, phrase in enumerate(phrases):
            row, column = divmod(index, per_row)
            baseline = top - LINE_HEIGHT - row * CIRCLE_WORDS_HEIGHT - QUESTION_SIZE
            pdf.drawCentredString(left + (column + 0.5) * share, baseline, phrase)
        top -= _sentence_height(block, phrases) + SENTENCE_GAP


def _sort_box_width(block: _Block) -> float:
    """Return the width of each of a problem's two boxes to sort into."""
    return (_text_width(block) - SORT_BOX_GAP) / 2


def _label_lines(text: str, width: float) -> list[str]:
    """Return a box's or a circle's label broken into lines ``width`` wide."""
    return wrap(text, SORT_LABEL_SIZE, width, sums=False)


def _labels_height(labels: Sequence[str], width: float) -> float:
    """Return the height labels ``width`` wide take over what they label: the longest's."""
    lines = max(len(_label_lines(each, width)) for each in labels)
    return lines * (SORT_LABEL_SIZE + 3) + 4


def _sort_boxes_height(block: _Block) -> float:
    """Return the height a problem's two boxes to sort into take, with their labels."""
    if not block.sort_boxes:
        return 0
    return _labels_height(block.sort_boxes, _sort_box_width(block)) + SORT_BOX_HEIGHT


def _draw_label(pdf: Canvas, text: str, middle: float, top: float, width: float) -> None:
    """Draw a label in bold, centred on ``middle`` in lines ``width`` wide from ``top`` down."""
    pdf.setFillColor("black")
    pdf.setFont(BOLD_FONT, SORT_LABEL_SIZE)
    for index, line in enumerate(_label_lines(text, width)):
        pdf.drawCentredString(middle, top - (index + 1) * (SORT_LABEL_SIZE + 3) + 3, line)


def _draw_sort_boxes(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw two empty boxes side by side, each under its label, and for a rule of one's own
    each with a line in its top for the rule."""
    width = _sort_box_width(block)
    box_top = top - _labels_height(block.sort_boxes, width)
    for index, label in enumerate(block.sort_boxes):
        x = left + index * (width + SORT_BOX_GAP)
        _draw_label(pdf, label, x + width / 2, top, width)
        pdf.saveState()
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(1)
        pdf.rect(x, box_top - SORT_BOX_HEIGHT, width, SORT_BOX_HEIGHT)
        if block.own_rule:
            baseline = box_top - RULE_LINE_DROP
            pdf.setFillColor("black")
            pdf.setFont(FONT, QUESTION_SIZE)
            pdf.drawString(x + 8, baseline, "Rule:")
            start = x + 14 + text_width("Rule:", QUESTION_SIZE)
            pdf.line(start, baseline - 2, x + width - 8, baseline - 2)
        pdf.restoreState()


def _venn_height(block: _Block) -> float:
    """Return the height a problem's Venn diagram takes, with its circles' labels."""
    if not block.venn:
        return 0
    return _labels_height(block.venn, VENN_LABEL_WIDTH) + VENN_HEIGHT


def _draw_venn(pdf: Canvas, block: _Block, left: float, top: float) -> None:
    """Draw an empty Venn diagram centred across the problem: two overlapping circles in a
    rectangle, each circle's label over the rectangle above the circle's outer half."""
    x = left + (_text_width(block) - VENN_WIDTH) / 2
    box_top = top - _labels_height(block.venn, VENN_LABEL_WIDTH)
    middle_y = box_top - VENN_HEIGHT / 2
    pdf.saveState()
    pdf.setStrokeColor(OUTLINE_COLOUR)
    pdf.setLineWidth(1)
    pdf.rect(x, box_top - VENN_HEIGHT, VENN_WIDTH, VENN_HEIGHT)
    for index, label in enumerate(block.venn):
        pdf.circle(x + VENN_WIDTH / 2 + (index - 0.5) * VENN_APART, middle_y, VENN_RADIUS)
        label_x = x + VENN_WIDTH / 2 + (index - 0.5) * (VENN_APART + VENN_RADIUS)
        _draw_label(pdf, label, label_x, top, VENN_LABEL_WIDTH)
    pdf.restoreState()


# --- a problem


def _height(block: _Block) -> float:
    """Return the height a problem takes, from the top of its first line."""
    height: float = len(block.lines) * LINE_HEIGHT
    parts = (
        _groups_table_height(block),
        len(block.rules) * LINE_HEIGHT,
        _rows_height(block),
        _groups_height(block),
        len(block.statements) * STATEMENT_HEIGHT,
        CIRCLE_WORDS_HEIGHT if block.circle_words else 0,
        _blanks_height(block),
        _table_to_fill_height(block),
        _tables_height(block),
        ITEM_WORDS_HEIGHT if block.item_words else 0,
        _grid_to_fill_height(block),
        _grids_height(block),
        _sentences_height(block),
        _sort_boxes_height(block),
        _venn_height(block),
        _choices_height(block),
    )
    for part in parts:
        if part:
            height += BELOW_GAP + part
    if block.answer_line:
        height += ANSWER_LINE_DROP
    return height


def _draw_block(pdf: Canvas, number: int, block: _Block, x: float, top: float) -> None:
    """Draw a problem with its top-left corner at (``x``, ``top``): its text, its sets' rules,
    its figures or groups, what it's answered on, and its answer line."""
    left = x + NUMBER_WIDTH
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(x, top - QUESTION_SIZE * 0.85, f"{number}.")
    for line in block.lines:
        pdf.drawString(left, top - QUESTION_SIZE * 0.85, line)
        top -= LINE_HEIGHT
    parts = (
        (block.groups_table, _draw_groups_table, _groups_table_height(block)),
        (block.rules, _draw_rules, len(block.rules) * LINE_HEIGHT),
        (block.rows, _draw_rows, _rows_height(block)),
        (block.groups, _draw_groups, _groups_height(block)),
        (block.statements, _draw_statements, len(block.statements) * STATEMENT_HEIGHT),
        (block.circle_words, _draw_circle_words, CIRCLE_WORDS_HEIGHT),
        (block.blanks, _draw_blanks, _blanks_height(block)),
        (block.table, _draw_table_to_fill, _table_to_fill_height(block)),
        (block.tables, _draw_tables, _tables_height(block)),
        (block.item_words, _draw_item_words, ITEM_WORDS_HEIGHT),
        (block.grid, _draw_grid_to_fill, _grid_to_fill_height(block)),
        (block.grids, _draw_grids, _grids_height(block)),
        (block.sentences, _draw_sentences, _sentences_height(block)),
        (block.sort_boxes, _draw_sort_boxes, _sort_boxes_height(block)),
        (block.venn, _draw_venn, _venn_height(block)),
        (block.choices, _draw_choices, _choices_height(block)),
    )
    for present, draw, height in parts:
        if present:
            top -= BELOW_GAP
            draw(pdf, block, left, top)
            top -= height
    if block.answer_line:
        pdf.setStrokeColor("black")
        line_y = top - ANSWER_LINE_DROP + 4
        pdf.line(left, line_y, left + min(block.line_length, _text_width(block)), line_y)
