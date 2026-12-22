"""
PDF worksheets of equations for word problems questions, with an optional answer key page.

Each problem is its number, then one under another: its story, the story's table if it has one,
the equation it shows (its signs as boxes when the question asks for them), the question; then
what the student answers on:
- lettered choices: in a row when every one fits its share of the width, else one under
  another;
- answer lines: two to write an equation and find the variable's value, none to fill in the boxes,
  else one.

A sheet for the self-check tiles case has no choices or answer lines, and ends with a page for
the answer bank and pattern. A problem that would run past the bottom margin starts on the next
page.
"""

from collections.abc import Sequence
from typing import BinaryIO

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from core.question import BLANK, FreeResponse, MultipleChoice
from core.word_problem_equations.data import (
    OperationBoxesQuestionData,
    StoryTable,
    StoryValueQuestionData,
    ValueQuestionData,
    WordedStory,
    WordProblemEquationsQuestion,
    WriteAndSolveQuestionData,
)
from core.word_problem_equations.representation import (
    TileQuestionData,
    WordProblemEquationsQuestionData,
    boxes_text,
    equation_text,
    option_text,
    question,
    solution,
    tile_answer,
    word_problem_equations_tile_question,
)
from core.written_numbers import Pieces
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
    text_width,
    wrap,
)
from render.pdf.tables import draw_table
from render.pdf.tiles import draw_tiles_page, tile_solutions

QUESTION_SIZE = 12  # every problem's story, question and choices
QUESTION_LINE_HEIGHT = 15
EQUATION_SIZE = 13  # the equation shown under a story
EQUATION_LINE_HEIGHT = 22  # room for the boxes in place of its signs
DESCENT = 5  # from a line's baseline down to the bottom of its space
NUMBER_WIDTH = 24  # from a problem's number to its text
TEXT_WIDTH = CONTENT_WIDTH - NUMBER_WIDTH
INDENT = 16  # the table and equation, past the story's text
BLOCK_GAP = 8  # between the story, its table, the equation and the question
BELOW_GAP = 10  # from the question's last line down to the top of what is under it
PROBLEM_GAP = 26  # from the bottom of a problem down to the next problem's baseline

TABLE_SIZE = 12
TABLE_ROW_HEIGHT = 20
TABLE_PADDING = 10  # each side of a column's widest text

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_MARGIN = 16  # the least gap between a choice in a row and the next choice's letter
CHOICE_GAP = 6  # between two choices one under another

ANSWER_LINE_DROP = 24  # from the top of an answer line's space down to the line
ANSWER_LINE_GAP = 26  # between two answer lines
WRITE_AND_SOLVE_LINES = 2  # the equation, then the variable's value


def render_word_problem_equations_worksheet(
    questions: Sequence[WordProblemEquationsQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
) -> None:
    """
    Render equations for word problems questions, and the answer key if requested, to ``path``.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with the working that shows it where it helps. ``path`` is a filename or a binary file-like
    object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must all be
    written tiles forms (see ``core.word_problem_equations.generator``), with different answers,
    and the answer bank and pattern follow on a page of their own. ``slot_of[i]`` is the slot of
    question i + 1's answer, as in ``core.self_check_tiles``, so there are at most 12 questions.
    The answer key adds each answer's slot letter.
    """
    pdf = new_pdf(path, header.title)
    y = start_page(pdf, header)
    for number, each in enumerate(questions, start=1):
        y = _draw_problem(pdf, header, number, each, slot_of is not None, y)

    if slot_of is None:
        solutions: list[str | Pieces] = [_solution(each) for each in questions]
    else:
        tile_data = [_tile_data(each) for each in questions]
        draw_tiles_page(pdf, header, [tile_answer(data) for data in tile_data], slot_of)
        tile_questions = [word_problem_equations_tile_question(data) for data in tile_data]
        solutions = tile_solutions(tile_questions, slot_of)
    if answer_key:
        # equations and sentences, not sums to break after each +
        draw_answer_key(pdf, header, solutions, sums=False)

    pdf.save()


def _tile_data(each: WordProblemEquationsQuestion) -> TileQuestionData:
    """
    Return a tiles sheet's question's data. Raises ``ValueError`` for a question with no tiles
    form.
    """
    data = each.data
    forms = (ValueQuestionData, StoryValueQuestionData, WriteAndSolveQuestionData)
    if isinstance(data, forms) and isinstance(each.response, FreeResponse):
        return data
    raise ValueError("A self-check tiles sheet asks only written tiles forms.")


def _solution(each: WordProblemEquationsQuestion) -> str:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    entry = solution(each.data)
    if isinstance(each.response, MultipleChoice):
        return f"{correct_letters(each.response)}) {entry}"
    return entry


def _story(data: WordProblemEquationsQuestionData) -> WordedStory | None:
    """Return the story ``data`` tells, or ``None`` for an equation alone."""
    return None if isinstance(data, ValueQuestionData) else data.story


def _shown_equation(data: WordProblemEquationsQuestionData) -> str | None:
    """
    Return the equation drawn above the question, its signs as boxes when it asks for them, or
    ``None`` where the equation is the answer, or the question asks for an expression.
    """
    match data:
        case OperationBoxesQuestionData():
            # a box is wider than a sign: a space more each side keeps it off the numbers
            boxes = boxes_text(data.equation, brackets=data.brackets)
            return boxes.replace(BLANK, f" {BLANK} ")
        case ValueQuestionData() | StoryValueQuestionData():
            return equation_text(data.equation, brackets=data.brackets)
        case _:
            return None


def _answer_lines(data: WordProblemEquationsQuestionData) -> int:
    """
    Return how many answer lines a written problem has: two to write an equation and find the
    variable's value, none to write signs in the boxes, else one.
    """
    match data:
        case WriteAndSolveQuestionData():
            return WRITE_AND_SOLVE_LINES
        case OperationBoxesQuestionData():
            return 0
        case _:
            return 1


def _draw_problem(
    pdf: Canvas,
    header: Header,
    number: int,
    each: WordProblemEquationsQuestion,
    tiles: bool,
    y: float,
) -> float:
    """
    Draw a problem from baseline ``y``, moving to a new page first if it won't fit, and return
    the next problem's baseline. On a tiles sheet, ``tiles``, it has no choices or answer lines.
    """
    data = each.data
    response = each.response
    choices = isinstance(response, MultipleChoice)
    story = _story(data)
    story_lines = [] if story is None else wrap(story.text, QUESTION_SIZE, TEXT_WIDTH, sums=False)
    table = None if story is None else story.table
    equation = _shown_equation(data)
    lines = wrap(question(data, choices), QUESTION_SIZE, TEXT_WIDTH, sums=False)
    options = (
        [option_text(option, brackets=data.brackets) for option in response.options]
        if isinstance(response, MultipleChoice)
        else []
    )
    answer_lines = 0 if tiles or choices else _answer_lines(data)

    blocks = [
        len(story_lines) * QUESTION_LINE_HEIGHT if story_lines else None,
        _table_height(table) if table is not None else None,
        EQUATION_LINE_HEIGHT if equation is not None else None,
        len(lines) * QUESTION_LINE_HEIGHT,
    ]
    heights = [height for height in blocks if height is not None]
    below = _options_height(options) + answer_lines * ANSWER_LINE_GAP
    # from the first line's baseline, the story's or an equation alone's, up to the top of its
    # space; the problem's number shares that baseline
    first_rise = (QUESTION_LINE_HEIGHT if story_lines else EQUATION_LINE_HEIGHT) - DESCENT
    height = sum(heights) + (len(heights) - 1) * BLOCK_GAP + BELOW_GAP + below - first_rise
    y = make_room(pdf, header, y, height)

    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(MARGIN, y, f"{number}.")
    left = MARGIN + NUMBER_WIDTH
    top = y + first_rise
    if story_lines:
        top = _draw_lines(pdf, left, top, story_lines) - BLOCK_GAP
    if table is not None:
        _draw_story_table(pdf, left + INDENT, top, table)
        top -= _table_height(table) + BLOCK_GAP
    if equation is not None:
        # an equation alone starts the problem, beside its number
        indent = INDENT if story is not None else 0
        baseline = top - EQUATION_LINE_HEIGHT + DESCENT
        pdf.setFont(FONT, EQUATION_SIZE)
        draw_text(pdf, left + indent, baseline, equation, EQUATION_SIZE)
        top -= EQUATION_LINE_HEIGHT + BLOCK_GAP
    top = _draw_lines(pdf, left, top, lines) - BELOW_GAP
    if options:
        _draw_options(pdf, options, left, top)
    for index in range(answer_lines):
        line_y = top - ANSWER_LINE_DROP - index * ANSWER_LINE_GAP
        pdf.line(left, line_y, left + TEXT_WIDTH, line_y)
    return top - below - PROBLEM_GAP


def _draw_lines(pdf: Canvas, left: float, top: float, lines: Sequence[str]) -> float:
    """Draw ``lines`` one under another from ``top`` down, and return the top below them."""
    pdf.setFont(FONT, QUESTION_SIZE)
    for line in lines:
        pdf.drawString(left, top - QUESTION_LINE_HEIGHT + DESCENT, line)
        top -= QUESTION_LINE_HEIGHT
    return top


def _table_height(table: StoryTable) -> float:
    """Return the height of ``table``: its heading row and a row for each entry."""
    return (len(table.rows) + 1) * TABLE_ROW_HEIGHT


def _draw_story_table(pdf: Canvas, x: float, top: float, table: StoryTable) -> None:
    """
    Draw ``table`` with its top-left corner at (``x``, ``top``): its headings shaded, each column
    as wide as its widest text.
    """
    cells = [table.headings, *table.rows]
    widths = [
        max(
            stringWidth(row[column], BOLD_FONT if index == 0 else FONT, TABLE_SIZE)
            for index, row in enumerate(cells)
        )
        + 2 * TABLE_PADDING
        for column in range(2)
    ]
    draw_table(
        pdf,
        x,
        top,
        widths,
        [TABLE_ROW_HEIGHT] * len(cells),
        cells,
        heading_row=True,
        heading_size=TABLE_SIZE,
        body_size=TABLE_SIZE,
    )


def _in_a_row(options: Sequence[str]) -> bool:
    """Return whether every option fits its share of the width, beside its letter."""
    room = TEXT_WIDTH / len(options) - LETTER_WIDTH - CHOICE_MARGIN
    return all(text_width(option, QUESTION_SIZE) <= room for option in options)


def _options_height(options: Sequence[str]) -> float:
    """Return the height of the options, in a row or one under another."""
    if not options:
        return 0
    if _in_a_row(options):
        return QUESTION_LINE_HEIGHT
    return len(options) * QUESTION_LINE_HEIGHT + (len(options) - 1) * CHOICE_GAP


def _draw_options(pdf: Canvas, options: Sequence[str], left: float, top: float) -> None:
    """
    Draw the lettered options from ``top`` down: in a row, each in an equal share of the width,
    when every one fits, else one under another.
    """
    in_a_row = _in_a_row(options)
    share = TEXT_WIDTH / len(options)
    baseline = top - QUESTION_LINE_HEIGHT + DESCENT
    for index, option in enumerate(options):
        x = left + index * share if in_a_row else left
        pdf.setFont(BOLD_FONT, QUESTION_SIZE)
        pdf.drawString(x, baseline, choice_label(index))
        pdf.setFont(FONT, QUESTION_SIZE)
        draw_text(pdf, x + LETTER_WIDTH, baseline, option, QUESTION_SIZE)
        if not in_a_row:
            baseline -= QUESTION_LINE_HEIGHT + CHOICE_GAP
