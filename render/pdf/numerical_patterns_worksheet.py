"""
PDF worksheets of numerical patterns, with an optional answer key page.

Each problem has its number, the rule as the question gives it, and what to do, one under the
other, then its pictures below:
- a table to complete: the table or mapping diagram, beside the graph that gives its rule if
  there is one, or below the graph where the table is too wide to fit beside it, its empty cells
  or boxes for the numbers left out, then the number bank if it has one;
- a table to choose: the graph giving its rule if there is one, then four lettered tables or
  mapping diagrams, two to a row, or tables set out across the page one under
  another; a written last choice, such as "None of these", takes the next table's place;
- a graph to choose: four lettered graphs, two to a row, on the grid they share;
- points to plot: a blank grid;
- a question on a pattern's kind: the table or graph showing the pattern, then the lettered
  statements one under another; or the sentence to complete, then its lettered completions two
  to a row or its answer bank; or the sentence to circle words in, then its answer bank; or
  lines to write the kind and why on;
- a question asking for a rule's number: the story's table, mapping diagram or graph, then a line
  to write the amount on beside its unit, or four lettered amounts, two to a row.
A table or graph to choose that names a kind instead of giving a rule has only what to do above
it. A story's table has its title above it, and a story's graph its title above and what each
axis counts beside it; tables or graphs to choose may each show a story of their own. A problem
that would run past the bottom margin starts on the next page.

A sheet for the self-check tiles case has only tables to complete, each leaving out one number,
and questions asking for a rule's number, without the line to write on, and ends with a page for
the answer bank and pattern.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import BinaryIO, TypeIs

from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    KindForm,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestion,
    PatternKindQuestionData,
    PatternNumberQuestion,
    PatternNumberQuestionData,
    PatternQuestion,
    PatternQuestionData,
    PatternTableQuestionData,
    QuadrantGrid,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.representation import (
    ANSWER_BANK_HEADING,
    BANK_HEADING,
    CHOICE_BLANK,
    LIST_HEADINGS,
    amount_line,
    axis_titles,
    bank_texts,
    choice_data,
    choice_prompt,
    choose_graph_prompt,
    circle_sentence,
    complete_prompt,
    completion_text,
    equation_pieces,
    headings,
    kind_bank_texts,
    kind_headings,
    kind_prompt,
    kind_rows,
    kind_solution,
    kind_title,
    number_choice_texts,
    number_headings,
    number_prompt,
    number_rows,
    number_solution_pieces,
    number_tile_question,
    number_title,
    numerical_patterns_tile_question,
    pair_texts,
    plot_prompt,
    plot_solution_pieces,
    rule_pieces,
    sentence_with_blanks,
    solution_pieces,
    statement_text,
    title,
)
from core.question import MultipleChoice
from core.written_numbers import Piece, Pieces, merge_pieces
from render.pdf.graphics.common import draw_polygon
from render.pdf.graphics.coordinate_plane import draw_first_quadrant, draw_point
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    FRACTION_ROOM,
    MARGIN,
    NO_BREAK_SPACE,
    TEXT_SIZE,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    draw_pieces,
    fit_font,
    make_room,
    new_pdf,
    stacked,
    start_page,
    wrap,
    wrap_pieces,
)
from render.pdf.tables import CELL_PADDING, LINE_GAP, OUTLINE_COLOUR, draw_table
from render.pdf.tiles import draw_tiles_page, tile_solutions

PROMPT_SIZE = 12  # every problem's text: its rule and what to do
PROMPT_LINE_HEIGHT = 15
NUMBER_WIDTH = 24  # from a problem's number to its text
BODY_LEFT = MARGIN + NUMBER_WIDTH  # where a problem's text and pictures start
BODY_WIDTH = CONTENT_WIDTH - NUMBER_WIDTH
PICTURE_GAP = 10  # from the last line of a problem's text down to the top of its pictures
ROW_GAP = 16  # between two rows of pictures, such as two rows of lettered choices
SIDE_GAP = 24  # between two pictures side by side
PROBLEM_GAP = 28  # from the bottom of a problem down to the next problem's baseline

LETTER_WIDTH = 26  # room for "A)" left of each choice
LETTER_DROP = 10  # from the top of a choice down to its letter's baseline
CHOICE_COLUMN = (BODY_WIDTH - SIDE_GAP) / 2  # each of two choices in a row, its letter included

TITLE_SIZE = 10  # a story table's title
TITLE_DROP = 10  # from the top of a table's title down to its baseline
TITLE_HEIGHT = 16  # from the top of a table's title down to the table
HEADING_SIZE = 10
BODY_SIZE = 11
HEADING_PADDING = 4  # above and below a heading's lines
ROW_HEIGHT = 20  # each pair's row of a table down the page; at least, a row of one across it
LETTER_COLUMN_WIDTH = 56  # each column of a table down the page headed x and y
STORY_COLUMN_WIDTH = 88  # each column of a table down the page headed with a story's quantities
LETTER_HEADING_WIDTH = 30  # the headings' column of a table across the page headed x and y
STORY_HEADING_WIDTH = 92  # the same, headed with a story's quantities
ACROSS_CELL_WIDTH = 40  # each number's cell of a table across the page, at least
LABEL_COLUMN_WIDTH = 76  # a story table's first column down the page, of days or names

LIST_PADDING = 10  # inside a mapping diagram's box, round its lists
LIST_COLUMN_WIDTH = 46  # each list's numbers
LIST_ARROW_WIDTH = 50  # between the lists, where each x's arrow to its y runs
LIST_ARROW_GAP = 4  # between an arrow's ends and the numbers it joins
LIST_ROW_HEIGHT = 20
LIST_BLANK_WIDTH = 36  # a number left out's empty box
LIST_BLANK_HEIGHT = 16
LIST_UNDERLINE_DROP = 2  # from a list's heading's baseline down to its underline
ARROW_LENGTH = 6
ARROW_HALF_WIDTH = 2.5

BANK_HEADING_GAP = 10  # from the number bank's heading to its box
BANK_HEIGHT = 22
BANK_SLOT_PADDING = 10  # each side of a number or words in the bank

WRITING_LINES = 3  # lines to write a pattern's kind, and why, on
WRITING_LINE_GAP = 26  # from the top of the lines' space, or a line, down to the next line

GIVEN_GRAPH_WIDTH, GIVEN_GRAPH_HEIGHT = 220, 170  # a graph giving a table's rule
CHOICE_GRAPH_WIDTH = CHOICE_COLUMN - LETTER_WIDTH  # a graph to choose, after its letter
CHOICE_GRAPH_HEIGHT = 150
PLOT_GRAPH_WIDTH, PLOT_GRAPH_HEIGHT = 260, 190  # a blank grid to plot points on


@dataclass(frozen=True)
class _Picture:
    """Something drawn ``width`` by ``height``, by ``draw`` given its top-left corner."""

    width: float
    height: float
    draw: Callable[[Canvas, float, float], None]


# A row of pictures, each with its left edge's offset from the problem's text
type _Row = list[tuple[float, _Picture]]


def render_numerical_patterns_worksheet(
    questions: Sequence[PatternQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None = None,
) -> None:
    """
    Render numerical patterns problems, and the answer key if requested, to ``path``: tables to
    complete or to choose, graphs to choose, points to plot, questions on a pattern's kind and
    questions asking for a rule's number, in any mix, each drawn as the module says. The answer
    key gives, for a lettered table or graph, the correct letter and the rule's equation; for a
    table to complete, the equation and each pair with a number left out, completed; for points
    to plot, the equation and its points as examples; for a question on a pattern's kind, the
    true statement, and for one asking for a rule's number, the amount and the rule's equation,
    each after the correct letter where there is one. ``path`` is a filename or a binary
    file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the answer bank and pattern
    follow on a page of their own. Each question must be a table to complete leaving out one
    number, or ask for a rule's number to write, which the sheet gives no line for, and the
    numbers must be distinct. ``slot_of[i]`` is the slot of question i + 1's answer, as in
    ``core.self_check_tiles``, so there are at most 12 questions. The answer key adds each
    answer's slot letter.

    Raises ``ValueError`` if ``slot_of`` is given with any other question.
    """
    if slot_of is not None and not all(_takes_tile(question) for question in questions):
        raise ValueError(
            "A self-check tiles sheet takes tables to complete and rules' numbers to find only."
        )
    pdf = new_pdf(path, header.title)
    y = start_page(pdf, header)
    for number, question in enumerate(questions, start=1):
        lines, rows = _problem(question, tiles=slot_of is not None)
        y = _draw_problem(pdf, header, number, lines, rows, y)

    solutions: list[str | Pieces]
    if slot_of is None:
        solutions = [_solution(question) for question in questions]
    else:
        tile_questions = [
            number_tile_question(question.data)
            if isinstance(question.data, PatternNumberQuestionData)
            else numerical_patterns_tile_question(question.data)
            for question in questions
            if isinstance(question.data, PatternTableQuestionData | PatternNumberQuestionData)
        ]
        draw_tiles_page(pdf, header, [tile.answer for tile in tile_questions], slot_of)
        solutions = tile_solutions(tile_questions, slot_of)
    if answer_key:
        draw_answer_key(pdf, header, solutions, sums=False)
    pdf.save()


def _takes_tile(question: PatternQuestion) -> bool:
    """Return whether the question is a table to complete, or asks for a rule's number to write."""
    return isinstance(
        question.data, PatternTableQuestionData | PatternNumberQuestionData
    ) and not isinstance(question.response, MultipleChoice)


def _asks_kind(question: PatternQuestion) -> TypeIs[PatternKindQuestion]:
    """Return whether ``question`` asks a pattern's kind: only such a question holds kind data."""
    return isinstance(question.data, PatternKindQuestionData)


def _asks_number(question: PatternQuestion) -> TypeIs[PatternNumberQuestion]:
    """Return whether ``question`` asks for its rule's number: only such a question holds its
    data."""
    return isinstance(question.data, PatternNumberQuestionData)


def _solution(question: PatternQuestion) -> str | Pieces:
    """Return the question's answer key entry, as ``render_numerical_patterns_worksheet`` says."""
    if _asks_kind(question):
        if isinstance(question.response, MultipleChoice):
            return f"{correct_letters(question.response)}) {kind_solution(question.data)}"
        return kind_solution(question.data)
    if _asks_number(question):
        solution = number_solution_pieces(question.data)
        if isinstance(question.response, MultipleChoice):
            return merge_pieces((f"{correct_letters(question.response)}) ", *solution))
        return solution
    data, response = question.data, question.response
    if isinstance(response, MultipleChoice):
        return merge_pieces((f"{correct_letters(response)}) ", *equation_pieces(data)))
    if isinstance(data, PatternTableQuestionData):
        return solution_pieces(data)
    return plot_solution_pieces(data)


def _problem(
    question: PatternQuestion, *, tiles: bool
) -> tuple[Sequence[str | Pieces], list[_Row]]:
    """
    Return a problem's lines of text and its rows of pictures, as the module says, with
    ``tiles`` as on a sheet for the self-check tiles case.
    """
    if _asks_kind(question):
        return _kind_problem(question)
    if _asks_number(question):
        return _number_problem(question, tiles=tiles)
    data, response = question.data, question.response
    if isinstance(data, PatternGraphQuestionData):
        if isinstance(response, MultipleChoice):
            graphs = [
                _graph(
                    option,
                    data.grid,
                    CHOICE_GRAPH_WIDTH,
                    CHOICE_GRAPH_HEIGHT,
                    *_titles(choice_data(data, index, option)),
                )
                for index, option in enumerate(response.options)
                if not isinstance(option, str)  # a graph to choose has no written choice
            ]
            prompt = choose_graph_prompt(data)
            lines = _wrapped(prompt) if data.kind_named else _lines(data, prompt)
            return lines, _choice_rows(graphs, columns=2)
        grid = _graph((), data.grid, PLOT_GRAPH_WIDTH, PLOT_GRAPH_HEIGHT, *_titles(data))
        return _lines(data, plot_prompt(data)), [[(0, grid)]]

    given_graph: _Picture | None = None
    if data.grid is not None and data.given in GRAPH_GIVENS:
        given_graph = _graph(
            data.graph, data.grid, GIVEN_GRAPH_WIDTH, GIVEN_GRAPH_HEIGHT, *_titles(data)
        )
    if isinstance(response, MultipleChoice):
        choices: list[_Picture | str] = []
        for index, option in enumerate(response.options):
            if isinstance(option, str):
                choices.append(option)
            else:
                shown = choice_data(data, index, option)
                choices.append(_table(shown, option, titled=shown is not data))
        columns = 1 if data.form is TableForm.ACROSS else 2
        rows = [[(0.0, given_graph)]] if given_graph else []
        prompt = choice_prompt(data)
        lines = _wrapped(prompt) if data.kind_named else _lines(data, prompt)
        return lines, rows + _choice_rows(choices, columns)

    titled = data.given is RuleGiven.STORY
    table = _table(data, data.answer, data.blank_x, data.blank_y, titled=titled)
    rows = [[(0, table)]]
    if given_graph is not None:
        beside = given_graph.width + SIDE_GAP
        if beside + table.width <= BODY_WIDTH:
            rows = [[(0, given_graph), (beside, table)]]
        else:
            rows = [[(0, given_graph)], [(0, table)]]
    if data.bank:
        rows.append([(0, _bank(BANK_HEADING, bank_texts(data)))])
    return _lines(data, complete_prompt(data)), rows


def _kind_problem(question: PatternKindQuestion) -> tuple[Sequence[str | Pieces], list[_Row]]:
    """
    Return the lines of text and rows of pictures of a question on a pattern's kind, as the
    module says.
    """
    data, response = question.data, question.response
    lettered = isinstance(response, MultipleChoice)
    shown = _kind_graph(data, data.grid) if data.grid is not None else _kind_table(data)
    rows: list[_Row] = [[(0, shown)]]
    if isinstance(response, MultipleChoice):
        if data.form is KindForm.STATEMENT:
            statements = [
                _text(statement_text(data, option), BODY_WIDTH - LETTER_WIDTH)
                for option in response.options
            ]
            rows += _choice_rows(statements, columns=1)
        else:
            rows.append([(0, _text(sentence_with_blanks(data, CHOICE_BLANK)))])
            completions = [
                _text(completion_text(data, option), CHOICE_COLUMN - LETTER_WIDTH)
                for option in response.options
            ]
            rows += _choice_rows(completions, columns=2)
    elif data.form is KindForm.SENTENCE:
        rows.append([(0, _text(sentence_with_blanks(data)))])
    elif data.form is KindForm.CIRCLE:
        rows.append([(0, _text(circle_sentence(data)))])
    else:
        rows.append([(0, _writing_lines())])
    if data.bank:
        rows.append([(0, _bank(ANSWER_BANK_HEADING, kind_bank_texts(data)))])
    return _wrapped(kind_prompt(data, lettered)), rows


def _number_problem(
    question: PatternNumberQuestion, *, tiles: bool
) -> tuple[Sequence[str | Pieces], list[_Row]]:
    """
    Return the lines of text and rows of pictures of a question asking for a rule's number, as
    the module says, with ``tiles`` having no line to write the amount on.
    """
    data, response = question.data, question.response
    heads, story_title = number_headings(data), number_title(data)
    if data.grid is not None:
        shown = _pattern_graph(data.pairs, data.grid, story_title, *heads)
    else:
        shown = _pattern_table(
            heads, number_rows(data), data.table_form, story=True, table_title=story_title
        )
    rows: list[_Row] = [[(0, shown)]]
    if isinstance(response, MultipleChoice):
        amounts = [
            _text(text, CHOICE_COLUMN - LETTER_WIDTH)
            for text in number_choice_texts(data, response.options)
        ]
        rows += _choice_rows(amounts, columns=2)
    elif not tiles:
        rows.append([(0, _text(amount_line(data)))])
    prompt = number_prompt(data)
    for heading in LIST_HEADINGS:  # a mapping diagram's, never split between lines
        prompt = prompt.replace(heading, heading.replace(" ", NO_BREAK_SPACE))
    return _wrapped(prompt), rows


def _lines(data: PatternQuestionData, prompt: str) -> list[str | Pieces]:
    """
    Return a problem's lines: its rule as given, its equation never split between lines, then
    ``prompt`` on a line of its own.
    """
    texts = [part for part in equation_pieces(data) if isinstance(part, str)]
    rule: list[Piece] = []
    for piece in rule_pieces(data):
        if isinstance(piece, str):
            for text in texts:
                piece = piece.replace(text, text.replace(" ", NO_BREAK_SPACE))
        rule.append(piece)
    return [*wrap_pieces(tuple(rule), PROMPT_SIZE, BODY_WIDTH), *_wrapped(prompt)]


def _wrapped(text: str, width: float = BODY_WIDTH) -> list[str]:
    """Return ``text`` in lines no wider than ``width``, as a problem's text is drawn."""
    return wrap(text, PROMPT_SIZE, width, sums=False)


def _text(text: str, width: float = BODY_WIDTH) -> _Picture:
    """
    Return ``text`` as a problem's text, in lines no wider than ``width``, the first line's
    baseline as far below the top as a lettered choice's letter's.
    """
    lines = _wrapped(text, width)

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.setFillColor("black")
        pdf.setFont(FONT, PROMPT_SIZE)
        for index, line in enumerate(lines):
            pdf.drawString(left, top - LETTER_DROP - index * PROMPT_LINE_HEIGHT, line)

    return _Picture(width, len(lines) * PROMPT_LINE_HEIGHT, draw)


def _writing_lines() -> _Picture:
    """Return ``WRITING_LINES`` lines across the problem, to write a pattern's kind and why."""

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.saveState()
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(0.5)
        for line in range(1, WRITING_LINES + 1):
            y = top - line * WRITING_LINE_GAP
            pdf.line(left, y, left + BODY_WIDTH, y)
        pdf.restoreState()

    return _Picture(BODY_WIDTH, WRITING_LINES * WRITING_LINE_GAP, draw)


def _choice_rows(choices: Sequence[_Picture | str], columns: int) -> list[_Row]:
    """
    Return lettered ``choices`` in rows of ``columns``, each picture after its letter, a
    written choice after its letter in a picture's place.
    """
    lettered = [_lettered(index, choice) for index, choice in enumerate(choices)]
    return [
        [(column * (CHOICE_COLUMN + SIDE_GAP), picture) for column, picture in enumerate(row)]
        for row in (lettered[first : first + columns] for first in range(0, len(lettered), columns))
    ]


def _lettered(index: int, choice: _Picture | str) -> _Picture:
    """Return ``choice`` after its letter, the letter level with its top, or its words."""
    label = choice_label(index)

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, PROMPT_SIZE)
        pdf.drawString(left, top - LETTER_DROP, label)
        if isinstance(choice, str):
            pdf.setFont(FONT, PROMPT_SIZE)
            pdf.drawString(left + LETTER_WIDTH, top - LETTER_DROP, choice)
        else:
            choice.draw(pdf, left + LETTER_WIDTH, top)

    if isinstance(choice, str):
        return _Picture(LETTER_WIDTH, ROW_HEIGHT, draw)
    return _Picture(LETTER_WIDTH + choice.width, choice.height, draw)


def _draw_problem(
    pdf: Canvas,
    header: Header,
    number: int,
    lines: Sequence[str | Pieces],
    rows: Sequence[_Row],
    y: float,
) -> float:
    """
    Draw a problem's number and ``lines`` from baseline ``y``, a line with a stacked fraction
    given room above and below, then its ``rows`` of pictures one under another, first moving
    to a new page if it won't fit. Returns the next baseline.
    """
    heights = [max(picture.height for _, picture in row) for row in rows]
    pictures = sum(heights) + ROW_GAP * (len(rows) - 1)
    rooms = [
        FRACTION_ROOM * PROMPT_SIZE / TEXT_SIZE
        if not isinstance(line, str) and any(map(stacked, line))
        else 0
        for line in lines
    ]
    drop = (len(lines) - 1) * PROMPT_LINE_HEIGHT + 2 * sum(rooms) + PICTURE_GAP + pictures
    y = make_room(pdf, header, y, drop)
    pdf.setFillColor("black")
    pdf.setFont(FONT, PROMPT_SIZE)
    baseline = y
    for index, (line, room) in enumerate(zip(lines, rooms, strict=True)):
        baseline -= room
        if index == 0:
            pdf.drawString(MARGIN, baseline, f"{number}.")
        if isinstance(line, str):
            pdf.drawString(BODY_LEFT, baseline, line)
        else:
            draw_pieces(pdf, BODY_LEFT, baseline, line, PROMPT_SIZE)
        baseline -= room + PROMPT_LINE_HEIGHT
    top = baseline + PROMPT_LINE_HEIGHT - PICTURE_GAP
    for row, height in zip(rows, heights, strict=True):
        for offset, picture in row:
            picture.draw(pdf, BODY_LEFT + offset, top)
        top -= height + ROW_GAP
    return y - drop - PROBLEM_GAP


def _table(
    data: PatternTableQuestionData,
    pairs: NumberPairs,
    blank_x: Sequence[int] = (),
    blank_y: Sequence[int] = (),
    *,
    titled: bool = False,
) -> _Picture:
    """
    Return ``pairs`` as a table under ``data``'s headings, set out as ``data.form`` says,
    across the page or down it, or as a mapping diagram, the numbers at ``blank_x`` and
    ``blank_y`` empty cells, with ``titled`` the story's title above it. A heading too long for
    one line takes more, and its row grows to fit.
    """
    texts = pair_texts(data, pairs)
    rows = [
        (None if index in blank_x else x, None if index in blank_y else y)
        for index, (x, y) in enumerate(texts)
    ]
    if data.form is TableForm.LISTS:
        return _lists(headings(data), rows, table_title=title(data) if titled else None)
    story = axis_titles(data)[0] is not None
    return _grid(
        headings(data),
        rows,
        story=story,
        across=data.form is TableForm.ACROSS,
        table_title=title(data) if titled else None,
    )


def _kind_table(data: PatternKindQuestionData) -> _Picture:
    """
    Return the table showing a pattern whose kind is asked, as ``kind_headings`` heads it and
    ``kind_rows`` fills it, set out as ``data.table_form`` says, a story's title above it.
    """
    return _pattern_table(
        kind_headings(data),
        kind_rows(data),
        data.table_form,
        story=data.context is not None,
        table_title=kind_title(data),
        labelled=data.label_column is not None,
    )


def _pattern_table(
    heads: Sequence[str],
    rows: Sequence[Sequence[str]],
    form: TableForm,
    *,
    story: bool,
    table_title: str | None,
    labelled: bool = False,
) -> _Picture:
    """
    Return a pattern's table without its rule, set out as ``form`` says: a mapping diagram as
    ``_lists`` draws it, without ``table_title``, or a table as ``_grid`` does.
    """
    if form is TableForm.LISTS:
        return _lists(heads, rows)
    return _grid(
        heads,
        rows,
        story=story,
        across=form is TableForm.ACROSS,
        table_title=table_title,
        labelled=labelled,
    )


def _grid(
    heads: Sequence[str],
    rows: Sequence[Sequence[str | None]],
    *,
    story: bool,
    across: bool,
    table_title: str | None,
    labelled: bool = False,
) -> _Picture:
    """
    Return a table headed ``heads``, each of ``rows`` holding one pair's cells in their order,
    ``None`` for an empty cell: ``across`` the page, each heading beside its row, each pair's
    cells a column at least ``ACROSS_CELL_WIDTH`` wide, wider for its widest text; else down
    the page, each heading over its column. Headings are as wide as a ``story``'s quantities
    need, a ``labelled`` table's first column, of days or names, ``LABEL_COLUMN_WIDTH``. A
    heading too long for one line takes more, and its row grows to fit. ``table_title``, if
    given, goes above the table.
    """
    if across:
        heading_width = STORY_HEADING_WIDTH if story else LETTER_HEADING_WIDTH
        cell_width = max(
            [
                ACROSS_CELL_WIDTH,
                *(
                    stringWidth(cell, FONT, BODY_SIZE) + 2 * CELL_PADDING
                    for row in rows
                    for cell in row
                    if cell is not None
                ),
            ]
        )
        heading_widths = [heading_width] * len(heads)
    else:
        column_width = STORY_COLUMN_WIDTH if story else LETTER_COLUMN_WIDTH
        heading_widths = [column_width] * len(heads)
        if labelled:
            heading_widths[0] = LABEL_COLUMN_WIDTH
    lines = [
        simpleSplit(heading, BOLD_FONT, HEADING_SIZE, width - 2 * CELL_PADDING)
        for heading, width in zip(heads, heading_widths, strict=True)
    ]
    heading_height = max(
        ROW_HEIGHT, max(map(len, lines)) * (HEADING_SIZE + LINE_GAP) + 2 * HEADING_PADDING
    )
    head_texts = ["\n".join(each) for each in lines]
    widths: Sequence[float]
    heights: Sequence[float]
    cells: list[list[str | None]]
    if across:
        widths = [heading_width] + [cell_width] * len(rows)
        heights = [heading_height] * len(heads)
        columns = zip(*rows, strict=True)
        cells = [[head, *column] for head, column in zip(head_texts, columns, strict=True)]
    else:
        widths = heading_widths
        heights = [heading_height] + [ROW_HEIGHT] * len(rows)
        cells = [list(head_texts), *map(list, rows)]
    above = TITLE_HEIGHT if table_title else 0

    def draw(pdf: Canvas, left: float, top: float) -> None:
        if table_title:
            pdf.saveState()
            pdf.setFillColor("black")
            fit_font(pdf, table_title, BOLD_FONT, TITLE_SIZE, sum(widths))
            pdf.drawCentredString(left + sum(widths) / 2, top - TITLE_DROP, table_title)
            pdf.restoreState()
        draw_table(
            pdf,
            left,
            top - above,
            widths,
            heights,
            cells,
            heading_row=not across,
            heading_column=across,
            heading_size=HEADING_SIZE,
            body_size=BODY_SIZE,
        )

    return _Picture(sum(widths), above + sum(heights), draw)


def _lists(
    heads: Sequence[str], rows: Sequence[Sequence[str | None]], *, table_title: str | None = None
) -> _Picture:
    """
    Return a mapping diagram headed ``heads``, each of ``rows`` an x and its y, ``None`` for a
    number left out: one box holding the two lists side by side, each headed and underlined,
    each x level with its y and an arrow from x to y, a number left out an empty box in its
    list. ``table_title``, if given, goes above the diagram.
    """
    width = 2 * LIST_PADDING + 2 * LIST_COLUMN_WIDTH + LIST_ARROW_WIDTH
    above = TITLE_HEIGHT if table_title else 0
    box_height = 2 * LIST_PADDING + (len(rows) + 1) * LIST_ROW_HEIGHT
    x_heading, y_heading = heads

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.saveState()
        if table_title:
            pdf.setFillColor("black")
            fit_font(pdf, table_title, BOLD_FONT, TITLE_SIZE, width)
            pdf.drawCentredString(left + width / 2, top - TITLE_DROP, table_title)
            top -= above
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(1)
        pdf.rect(left, top - box_height, width, box_height, stroke=1, fill=0)
        x_left = left + LIST_PADDING
        y_left = x_left + LIST_COLUMN_WIDTH + LIST_ARROW_WIDTH
        baseline = top - LIST_PADDING - LIST_ROW_HEIGHT / 2 - BODY_SIZE / 3
        pdf.setFillColor("black")
        pdf.setLineWidth(0.75)
        for heading, heading_left in ((x_heading, x_left), (y_heading, y_left)):
            pdf.setFont(FONT, BODY_SIZE)
            pdf.drawString(heading_left, baseline, heading)
            underline = baseline - LIST_UNDERLINE_DROP
            heading_width = pdf.stringWidth(heading, FONT, BODY_SIZE)
            pdf.line(heading_left, underline, heading_left + heading_width, underline)
        for x, y in rows:
            baseline -= LIST_ROW_HEIGHT
            middle = baseline + BODY_SIZE / 3
            x_width = _list_entry(pdf, x, x_left, baseline)
            _list_entry(pdf, y, y_left, baseline)
            _arrow(pdf, x_left + x_width + LIST_ARROW_GAP, y_left - LIST_ARROW_GAP, middle)
        pdf.restoreState()

    return _Picture(width, above + box_height, draw)


def _list_entry(pdf: Canvas, text: str | None, left: float, baseline: float) -> float:
    """
    Draw a mapping diagram's number ``text`` from ``left`` on ``baseline``, or for ``None`` an
    empty box level with the numbers, and return its width.
    """
    if text is None:
        pdf.saveState()
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(0.75)
        middle = baseline + BODY_SIZE / 3
        pdf.rect(left, middle - LIST_BLANK_HEIGHT / 2, LIST_BLANK_WIDTH, LIST_BLANK_HEIGHT)
        pdf.restoreState()
        return LIST_BLANK_WIDTH
    fit_font(pdf, text, FONT, BODY_SIZE, LIST_COLUMN_WIDTH)
    pdf.drawString(left, baseline, text)
    return pdf.stringWidth(text, FONT, BODY_SIZE)


def _arrow(pdf: Canvas, start: float, tip: float, y: float) -> None:
    """Draw an arrow along ``y`` from ``start`` to its head at ``tip``, pointing right."""
    pdf.line(start, y, tip - ARROW_LENGTH, y)
    draw_polygon(
        pdf,
        [
            (tip, y),
            (tip - ARROW_LENGTH, y + ARROW_HALF_WIDTH),
            (tip - ARROW_LENGTH, y - ARROW_HALF_WIDTH),
        ],
    )


def _bank(heading: str, texts: Sequence[str]) -> _Picture:
    """
    Return a bank: ``heading``, then ``texts``, numbers or words, in a box beside it, each in
    an equal slot, as many to a row as fit and the rest in rows below.
    """
    heading_width = stringWidth(heading, BOLD_FONT, BODY_SIZE) + BANK_HEADING_GAP
    room = BODY_WIDTH - heading_width
    widest = max(stringWidth(text, FONT, BODY_SIZE) for text in texts)
    slot = min(widest + 2 * BANK_SLOT_PADDING, room)
    per_row = min(len(texts), int(room // slot))
    rows = -(-len(texts) // per_row)
    height = rows * BANK_HEIGHT

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.saveState()
        first_baseline = top - BANK_HEIGHT / 2 - BODY_SIZE / 3
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, BODY_SIZE)
        pdf.drawString(left, first_baseline, heading)
        box_left = left + heading_width
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(1)
        pdf.rect(box_left, top - height, slot * per_row, height, stroke=1, fill=0)
        for index, text in enumerate(texts):
            row, column = divmod(index, per_row)
            fit_font(pdf, text, FONT, BODY_SIZE, slot - 2)
            baseline = first_baseline - row * BANK_HEIGHT
            pdf.drawCentredString(box_left + (column + 0.5) * slot, baseline, text)
        pdf.restoreState()

    return _Picture(heading_width + slot * per_row, height, draw)


def _titles(data: PatternQuestionData) -> tuple[str | None, str | None, str | None]:
    """Return a graph's title, then what its x-axis and y-axis count, as a story gives them."""
    return title(data), *axis_titles(data)


def _kind_graph(data: PatternKindQuestionData, grid: QuadrantGrid) -> _Picture:
    """
    Return the graph showing a pattern whose kind is asked: its points on ``grid``, its own, a
    story's title above and its quantities beside the axes.
    """
    x_title, y_title = kind_headings(data)[-2:] if data.context is not None else (None, None)
    return _pattern_graph(data.pairs, grid, kind_title(data), x_title, y_title)


def _pattern_graph(
    points: NumberPairs,
    grid: QuadrantGrid,
    graph_title: str | None,
    x_title: str | None,
    y_title: str | None,
) -> _Picture:
    """Return a pattern's graph without its rule, as ``_graph`` draws it, as large as a graph
    giving a rule."""
    return _graph(
        points, grid, GIVEN_GRAPH_WIDTH, GIVEN_GRAPH_HEIGHT, graph_title, x_title, y_title
    )


def _graph(
    points: NumberPairs,
    grid: QuadrantGrid,
    width: float,
    height: float,
    graph_title: str | None = None,
    x_title: str | None = None,
    y_title: str | None = None,
) -> _Picture:
    """
    Return ``points`` plotted on ``grid``, filling a box ``width`` by ``height``, with
    ``graph_title`` above it and what each axis counts beside it, as ``draw_first_quadrant``
    draws them; with no points, the grid is blank.
    """

    def draw(pdf: Canvas, left: float, top: float) -> None:
        plane = draw_first_quadrant(
            pdf,
            left,
            top,
            width,
            height,
            grid.x_step,
            grid.x_lines,
            grid.y_step,
            grid.y_lines,
            title=graph_title,
            x_title=x_title,
            y_title=y_title,
        )
        for x, y in points:
            draw_point(pdf, plane, (float(x), float(y)))

    return _Picture(width, height, draw)
