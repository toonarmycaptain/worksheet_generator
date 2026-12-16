"""
PDF worksheets of numerical patterns, with an optional answer key page.

Each problem has its number, the rule as the question gives it, and what to do, one under the
other, then its pictures below:
- a table to complete: the table, beside the graph that gives its rule if there is one, its
  empty cells for the numbers left out, then the number bank if it has one;
- a table to choose: the graph giving its rule if there is one, then four lettered tables or
  List X and List Y diagrams, two to a row, or tables set out across the page one under
  another; a written last choice, such as "None of these", takes the next table's place;
- a graph to choose: four lettered graphs, two to a row, on the grid they share;
- points to plot: a blank grid.
A story's table has its title above it, and a story's graph its title above and what each axis
counts beside it. A problem that would run past the bottom margin starts on the next page.

A sheet for the self-check tiles case has tables to complete only, each leaving out one number,
and ends with a page for the answer bank and pattern.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import BinaryIO, TypeIs

from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestion,
    PatternKindQuestionData,
    PatternQuestion,
    PatternQuestionData,
    PatternTableQuestionData,
    QuadrantGrid,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.representation import (
    BANK_HEADING,
    CHOOSE_GRAPH_PROMPT,
    axis_titles,
    bank_texts,
    choice_prompt,
    complete_prompt,
    equation,
    headings,
    numerical_patterns_tile_question,
    pair_texts,
    plot_prompt,
    plot_solution,
    rule_text,
    solution,
    title,
)
from core.question import MultipleChoice
from render.pdf.graphics.common import draw_polygon
from render.pdf.graphics.coordinate_plane import draw_first_quadrant, draw_point
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    MARGIN,
    NO_BREAK_SPACE,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    fit_font,
    make_room,
    new_pdf,
    start_page,
    wrap,
)
from render.pdf.tables import CELL_PADDING, LINE_GAP, OUTLINE_COLOUR, draw_table
from render.pdf.tiles import draw_tiles_page, tile_solutions

KIND_NOT_DRAWN = "A question on a pattern's kind isn't drawn on this sheet yet."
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
ACROSS_CELL_WIDTH = 40  # each number's cell of a table across the page

LIST_PADDING = 10  # inside a List X and List Y diagram's box, round its lists
LIST_COLUMN_WIDTH = 46  # each list's numbers
LIST_ARROW_WIDTH = 50  # between the lists, where each x's arrow to its y runs
LIST_ARROW_GAP = 4  # between an arrow's ends and the numbers it joins
LIST_ROW_HEIGHT = 20
LIST_UNDERLINE_DROP = 2  # from a list's heading's baseline down to its underline
ARROW_LENGTH = 6
ARROW_HALF_WIDTH = 2.5

BANK_HEADING_GAP = 10  # from the number bank's heading to its box
BANK_HEIGHT = 22
BANK_SLOT_PADDING = 10  # each side of a number in the bank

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
    complete or to choose, graphs to choose and points to plot, in any mix, each drawn as the
    module says. The answer key gives, for a lettered choice, the correct letter and the rule's
    equation; for a table to complete, the equation and each pair with a number left out,
    completed; for points to plot, the equation and its points as examples. ``path`` is a
    filename or a binary file-like object.

    With ``slot_of``, the sheet is for the self-check tiles case: the answer bank and pattern
    follow on a page of their own. Each question must be a table to complete leaving out one
    number, and the numbers must be distinct. ``slot_of[i]`` is the slot of question i + 1's
    answer, as in ``core.self_check_tiles``, so there are at most 12 questions. The answer key
    adds each answer's slot letter.

    Raises ``ValueError`` if ``slot_of`` is given with other than tables to complete.
    """
    if slot_of is not None and not all(_completes_table(question) for question in questions):
        raise ValueError("A self-check tiles sheet takes tables to complete only.")
    pdf = new_pdf(path, header.title)
    y = start_page(pdf, header)
    for number, question in enumerate(questions, start=1):
        lines, rows = _problem(question)
        y = _draw_problem(pdf, header, number, lines, rows, y)

    if slot_of is None:
        solutions = [_solution(question) for question in questions]
    else:
        tile_questions = [
            numerical_patterns_tile_question(question.data)
            for question in questions
            if isinstance(question.data, PatternTableQuestionData)
        ]
        draw_tiles_page(pdf, header, [tile.answer for tile in tile_questions], slot_of)
        solutions = tile_solutions(tile_questions, slot_of)
    if answer_key:
        draw_answer_key(pdf, header, solutions, sums=False)
    pdf.save()


def _completes_table(question: PatternQuestion) -> bool:
    """Return whether the question is a table to complete."""
    return isinstance(question.data, PatternTableQuestionData) and not isinstance(
        question.response, MultipleChoice
    )


def _asks_kind(question: PatternQuestion) -> TypeIs[PatternKindQuestion]:
    """Return whether ``question`` asks a pattern's kind: only such a question holds kind data."""
    return isinstance(question.data, PatternKindQuestionData)


def _solution(question: PatternQuestion) -> str:
    """Return the question's answer key entry, as ``render_numerical_patterns_worksheet`` says."""
    if _asks_kind(question):
        raise ValueError(KIND_NOT_DRAWN)
    data, response = question.data, question.response
    if isinstance(response, MultipleChoice):
        return f"{correct_letters(response)}) {equation(data)}"
    if isinstance(data, PatternTableQuestionData):
        return solution(data)
    return plot_solution(data)


def _problem(question: PatternQuestion) -> tuple[list[str], list[_Row]]:
    """Return a problem's lines of text and its rows of pictures, as the module says."""
    if _asks_kind(question):
        raise ValueError(KIND_NOT_DRAWN)
    data, response = question.data, question.response
    if isinstance(data, PatternGraphQuestionData):
        if isinstance(response, MultipleChoice):
            graphs = [
                _graph(data, option, data.grid, CHOICE_GRAPH_WIDTH, CHOICE_GRAPH_HEIGHT)
                for option in response.options
                if not isinstance(option, str)  # a graph to choose has no written choice
            ]
            return _lines(data, CHOOSE_GRAPH_PROMPT), _choice_rows(graphs, columns=2)
        grid = _graph(data, (), data.grid, PLOT_GRAPH_WIDTH, PLOT_GRAPH_HEIGHT)
        return _lines(data, plot_prompt(data)), [[(0, grid)]]

    given_graph: _Picture | None = None
    if data.grid is not None and data.given in GRAPH_GIVENS:
        given_graph = _graph(data, data.graph, data.grid, GIVEN_GRAPH_WIDTH, GIVEN_GRAPH_HEIGHT)
    if isinstance(response, MultipleChoice):
        choices: list[_Picture | str] = [
            option
            if isinstance(option, str)
            else _lists(data, option)
            if data.form is TableForm.LISTS
            else _table(data, option)
            for option in response.options
        ]
        columns = 1 if data.form is TableForm.ACROSS else 2
        rows = [[(0.0, given_graph)]] if given_graph else []
        return _lines(data, choice_prompt(data)), rows + _choice_rows(choices, columns)

    titled = data.given is RuleGiven.STORY
    table = _table(data, data.answer, data.blank_x, data.blank_y, titled=titled)
    first: _Row = [(0, table)]
    if given_graph is not None:
        first = [(0, given_graph), (given_graph.width + SIDE_GAP, table)]
    rows = [first]
    if data.bank:
        rows.append([(0, _bank(data))])
    return _lines(data, complete_prompt(data)), rows


def _lines(data: PatternQuestionData, prompt: str) -> list[str]:
    """
    Return a problem's lines: its rule as given, its equation never split between lines, then
    ``prompt`` on a line of its own.
    """
    rule = equation(data)
    text = rule_text(data).replace(rule, rule.replace(" ", NO_BREAK_SPACE))
    return wrap(text, PROMPT_SIZE, BODY_WIDTH, sums=False) + wrap(
        prompt, PROMPT_SIZE, BODY_WIDTH, sums=False
    )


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
    pdf: Canvas, header: Header, number: int, lines: Sequence[str], rows: Sequence[_Row], y: float
) -> float:
    """
    Draw a problem's number and ``lines`` from baseline ``y``, then its ``rows`` of pictures one
    under another, first moving to a new page if it won't fit. Returns the next baseline.
    """
    heights = [max(picture.height for _, picture in row) for row in rows]
    pictures = sum(heights) + ROW_GAP * (len(rows) - 1)
    drop = (len(lines) - 1) * PROMPT_LINE_HEIGHT + PICTURE_GAP + pictures
    y = make_room(pdf, header, y, drop)
    pdf.setFillColor("black")
    pdf.setFont(FONT, PROMPT_SIZE)
    pdf.drawString(MARGIN, y, f"{number}.")
    baseline = y
    for line in lines:
        pdf.drawString(BODY_LEFT, baseline, line)
        baseline -= PROMPT_LINE_HEIGHT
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
    across the page or down it, the numbers at ``blank_x`` and ``blank_y`` empty cells, with
    ``titled`` the story's title above it. A heading too long for one line takes more, and its
    row grows to fit.
    """
    texts = pair_texts(data, pairs)
    xs = [None if index in blank_x else x for index, (x, _) in enumerate(texts)]
    ys = [None if index in blank_y else y for index, (_, y) in enumerate(texts)]
    story = axis_titles(data)[0] is not None
    across = data.form is TableForm.ACROSS
    if across:
        heading_width = STORY_HEADING_WIDTH if story else LETTER_HEADING_WIDTH
    else:
        heading_width = STORY_COLUMN_WIDTH if story else LETTER_COLUMN_WIDTH
    lines = [
        simpleSplit(heading, BOLD_FONT, HEADING_SIZE, heading_width - 2 * CELL_PADDING)
        for heading in headings(data)
    ]
    heading_height = max(
        ROW_HEIGHT, max(map(len, lines)) * (HEADING_SIZE + LINE_GAP) + 2 * HEADING_PADDING
    )
    x_heading, y_heading = ("\n".join(each) for each in lines)
    widths: Sequence[float]
    heights: Sequence[float]
    cells: list[list[str | None]]
    if across:
        widths = [heading_width] + [ACROSS_CELL_WIDTH] * len(pairs)
        heights = [heading_height] * 2
        cells = [[x_heading, *xs], [y_heading, *ys]]
    else:
        widths = [heading_width] * 2
        heights = [heading_height] + [ROW_HEIGHT] * len(pairs)
        cells = [[x_heading, y_heading], *([x, y] for x, y in zip(xs, ys, strict=True))]
    table_title = title(data) if titled else None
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


def _lists(data: PatternTableQuestionData, pairs: NumberPairs) -> _Picture:
    """
    Return ``pairs`` as a List X and List Y diagram: one box holding the two lists side by
    side, each headed and underlined, each x level with its y and an arrow from x to y.
    """
    texts = pair_texts(data, pairs)
    width = 2 * LIST_PADDING + 2 * LIST_COLUMN_WIDTH + LIST_ARROW_WIDTH
    height = 2 * LIST_PADDING + (len(pairs) + 1) * LIST_ROW_HEIGHT
    x_heading, y_heading = headings(data)

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.saveState()
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(1)
        pdf.rect(left, top - height, width, height, stroke=1, fill=0)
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
        for x, y in texts:
            baseline -= LIST_ROW_HEIGHT
            fit_font(pdf, x, FONT, BODY_SIZE, LIST_COLUMN_WIDTH)
            pdf.drawString(x_left, baseline, x)
            start = x_left + pdf.stringWidth(x, FONT, BODY_SIZE) + LIST_ARROW_GAP
            fit_font(pdf, y, FONT, BODY_SIZE, LIST_COLUMN_WIDTH)
            pdf.drawString(y_left, baseline, y)
            _arrow(pdf, start, y_left - LIST_ARROW_GAP, baseline + BODY_SIZE / 3)
        pdf.restoreState()

    return _Picture(width, height, draw)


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


def _bank(data: PatternTableQuestionData) -> _Picture:
    """
    Return the number bank: its heading, then its numbers in a box, each in an equal slot,
    the slots narrower if they don't all fit beside the heading.
    """
    texts = bank_texts(data)
    heading_width = stringWidth(BANK_HEADING, BOLD_FONT, BODY_SIZE) + BANK_HEADING_GAP
    widest = max(stringWidth(text, FONT, BODY_SIZE) for text in texts)
    slot = min(widest + 2 * BANK_SLOT_PADDING, (BODY_WIDTH - heading_width) / len(texts))
    width = heading_width + slot * len(texts)

    def draw(pdf: Canvas, left: float, top: float) -> None:
        pdf.saveState()
        baseline = top - BANK_HEIGHT / 2 - BODY_SIZE / 3
        pdf.setFillColor("black")
        pdf.setFont(BOLD_FONT, BODY_SIZE)
        pdf.drawString(left, baseline, BANK_HEADING)
        box_left = left + heading_width
        pdf.setStrokeColor(OUTLINE_COLOUR)
        pdf.setLineWidth(1)
        pdf.rect(box_left, top - BANK_HEIGHT, slot * len(texts), BANK_HEIGHT, stroke=1, fill=0)
        for index, text in enumerate(texts):
            fit_font(pdf, text, FONT, BODY_SIZE, slot - 2)
            pdf.drawCentredString(box_left + (index + 0.5) * slot, baseline, text)
        pdf.restoreState()

    return _Picture(width, BANK_HEIGHT, draw)


def _graph(
    data: PatternQuestionData,
    points: NumberPairs,
    grid: QuadrantGrid,
    width: float,
    height: float,
) -> _Picture:
    """
    Return ``points`` plotted on ``grid``, filling a box ``width`` by ``height``, the story's
    title above it and what each axis counts beside it, as ``draw_first_quadrant`` draws them;
    with no points, the grid is blank.
    """
    graph_title = title(data)
    x_title, y_title = axis_titles(data)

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
