"""
PDF worksheets of order of operations questions, with an optional answer key page.

Each problem is its number and question, then what it shows: the expression, an expression
equal to a step with a box, or a worked simplification's lines; then what the student answers
on:
- lettered choices: values or expressions in a row when every one fits its share of the width,
  else one under another; sentences one under another, wrapped;
- expressions to circle, or to count, without letters, laid out as choices are;
- answer lines: one, or two to explain.

Expressions are drawn with their fractions stacked, and a small gap between a box and a bracket
beside it. An expression equal to a step that is wider than its line breaks before the =. A sheet
for the self-check tiles case has no choices or answer lines, and ends with a page for the answer
bank and pattern. A problem that would run past the bottom margin starts on the next page.
"""

import re
from collections.abc import Sequence
from typing import BinaryIO

from reportlab.pdfgen.canvas import Canvas

from core.basic_operations.representation import SYMBOLS
from core.order_of_operations.data import (
    BracketsQuestionData,
    FindErrorQuestionData,
    FirstOperationQuestionData,
    FirstResultQuestionData,
    OrderOfOperationsQuestion,
    ParenthesesQuestionData,
    StepBlankQuestionData,
    ValueCountQuestionData,
    ValueQuestionData,
)
from core.order_of_operations.representation import (
    TileQuestionData,
    circled,
    option_pieces,
    order_of_operations_tile_question,
    question,
    shown_lines,
    solution,
    tile_answer_pieces,
)
from core.question import BLANK, FreeResponse, MultipleChoice
from core.written_numbers import Piece, Pieces
from render.pdf.page import (
    BOLD_FONT,
    CONTENT_WIDTH,
    FONT,
    FRACTION_ROOM,
    MARGIN,
    NO_BREAK_SPACE,
    Header,
    choice_label,
    correct_letters,
    draw_answer_key,
    draw_pieces,
    make_room,
    new_pdf,
    pieces_width,
    start_page,
    text_width,
    wrap,
    wrap_pieces,
)
from render.pdf.page import TEXT_SIZE as KEY_SIZE
from render.pdf.page import TEXT_WIDTH as KEY_WIDTH
from render.pdf.tiles import draw_tiles_page, tile_solutions

QUESTION_SIZE = 12  # every problem's text and its choices
QUESTION_LINE_HEIGHT = 15
EXPRESSION_SIZE = 13  # the expressions and steps shown under a question
EXPRESSION_LINE_HEIGHT = 20
DESCENT = 5  # from a line's baseline down to the bottom of its space
NUMBER_WIDTH = 24  # from a problem's number to its text
TEXT_WIDTH = CONTENT_WIDTH - NUMBER_WIDTH
EXPRESSION_INDENT = 16  # the expression shown, past the question's text
BOX_GAP = 2  # between a step's box and a bracket beside it, which would touch
BELOW_GAP = 10  # from the question's last line down to the top of what is under it
OPTIONS_GAP = 10  # more, from the lines shown down to the options under them
PROBLEM_GAP = 26  # from the bottom of a problem down to the next problem's baseline

LETTER_WIDTH = 24  # room for "A)" left of each choice
CHOICE_MARGIN = 16  # the least gap between a choice in a row and the next choice's letter
CHOICE_GAP = 6  # between two choices one under another

ANSWER_LINE_DROP = 24  # from the top of an answer line's space down to the line
ANSWER_LINE_GAP = 26  # between two answer lines
EXPLAIN_LINES = 2  # to give an operation, a statement or a step and say why

# The spaces a key entry or a choice doesn't break at: either side of a sign, in a mixed number,
# and between an answer and its working, "14: 2 + 12 = 14"
_SIGN = f"[{''.join(SYMBOLS.values())}=]"
_JOINING_SPACE = re.compile(rf" (?={_SIGN} )|(?<={_SIGN}) |(?<=\d) (?=\d+/\d)|(?<=:) ")
# Where a box and a bracket touch, as on each side of the box in "7(□)"
_BOX_EDGE = re.compile(rf"(?<=[()\[\]])(?={BLANK})|(?<={BLANK})(?=[()\[\]])")


def render_order_of_operations_worksheet(
    questions: Sequence[OrderOfOperationsQuestion],
    path: str | BinaryIO,
    header: Header,
    answer_key: bool,
    slot_of: Sequence[int] | None,
) -> None:
    """
    Render order of operations problems, and the answer key if requested, to ``path``.

    The answer key gives each problem's answer, after the correct letters for lettered choices,
    with the working that shows it where it helps. ``path`` is a filename or a binary file-like
    object.

    With ``slot_of``, the sheet is for the self-check tiles case: the questions must all be
    written tiles forms (see ``core.order_of_operations.generator``), with different answers,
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
        answers = [tile_answer_pieces(data) for data in tile_data]
        draw_tiles_page(pdf, header, answers, slot_of)
        tile_questions = [order_of_operations_tile_question(data) for data in tile_data]
        solutions = tile_solutions(tile_questions, slot_of)
    if answer_key:
        unbroken = [
            _unbroken(entry, KEY_SIZE, KEY_WIDTH) if isinstance(entry, str) else entry
            for entry in solutions
        ]
        # expressions and sentences, not sums to break after each +
        draw_answer_key(pdf, header, unbroken, sums=False)

    pdf.save()


def _tile_data(each: OrderOfOperationsQuestion) -> TileQuestionData:
    """
    Return a tiles sheet's question's data. Raises ``ValueError`` for a question with no tiles
    form.
    """
    data = each.data
    forms = (
        ValueQuestionData,
        StepBlankQuestionData,
        ValueCountQuestionData,
        FirstResultQuestionData,
    )
    if isinstance(data, forms) and isinstance(each.response, FreeResponse):
        return data
    raise ValueError("A self-check tiles sheet asks only written tiles forms.")


def _solution(each: OrderOfOperationsQuestion) -> str:
    """Return the answer key's entry, after the correct letters for lettered choices."""
    entry = solution(each.data)
    if isinstance(each.response, MultipleChoice):
        return f"{correct_letters(each.response)}) {entry}"
    return entry


def _unbroken(text: str, size: float, width: float) -> str:
    """
    Return ``text`` with each expression and equation in it joined by ``NO_BREAK_SPACE``, so that
    it wraps before or after one, not inside it: "Step 1 should be 14 + 5 x 4."

    Working, with more than one =, can break before each =, as can an equation that with any
    answer before it, "14: ", is wider than a line of ``width`` at ``size``.
    """
    words = _JOINING_SPACE.sub(NO_BREAK_SPACE, text).split(" ")
    return " ".join(
        word
        if word.count("=") < 2 and text_width(word, size) <= width
        else word.replace(f"{NO_BREAK_SPACE}=", " =")
        for word in words
    )


def _draw_problem(
    pdf: Canvas,
    header: Header,
    number: int,
    each: OrderOfOperationsQuestion,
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
    lines = wrap(question(data, choices), QUESTION_SIZE, TEXT_WIDTH, sums=False)
    shown = [line for pieces in shown_lines(data) for line in _expression_lines(pieces)]
    options = (
        [option_pieces(data, option) for option in response.options]
        if isinstance(response, MultipleChoice)
        else circled(data, choices)
    )
    answer_lines = 0 if tiles or options else _answer_lines(each)
    shown_height = sum(_line_height(line) for line in shown)
    below = _options_height(options) + answer_lines * ANSWER_LINE_GAP
    options_gap = OPTIONS_GAP if shown and options else 0
    above = (len(lines) - 1) * QUESTION_LINE_HEIGHT + BELOW_GAP
    height = above + shown_height + options_gap + below
    y = make_room(pdf, header, y, height)
    pdf.setFillColor("black")
    pdf.setFont(FONT, QUESTION_SIZE)
    pdf.drawString(MARGIN, y, f"{number}.")
    left = MARGIN + NUMBER_WIDTH
    for line in lines:
        pdf.drawString(left, y, line)
        y -= QUESTION_LINE_HEIGHT
    # below the last line's baseline, leaving room for its descenders
    top = y + QUESTION_LINE_HEIGHT - BELOW_GAP
    for pieces in shown:
        line_height = _line_height(pieces)
        baseline = top - line_height + DESCENT + (FRACTION_ROOM if _stacked(pieces) else 0)
        x: float = left + EXPRESSION_INDENT
        for part in _box_parts(pieces):
            x = draw_pieces(pdf, x, baseline, part, EXPRESSION_SIZE) + BOX_GAP
        top -= line_height
    top -= options_gap
    if options:
        _draw_options(pdf, options, left, top, lettered=choices)
    for index in range(answer_lines):
        line_y = top - ANSWER_LINE_DROP - index * ANSWER_LINE_GAP
        pdf.line(left, line_y, left + TEXT_WIDTH, line_y)
    return top - below - PROBLEM_GAP


def _answer_lines(each: OrderOfOperationsQuestion) -> int:
    """Return how many answer lines a written problem has: two to explain, else one."""
    explained = (
        FirstOperationQuestionData,
        ParenthesesQuestionData,
        BracketsQuestionData,
        FindErrorQuestionData,
    )
    return EXPLAIN_LINES if isinstance(each.data, explained) else 1


def _stacked(pieces: Pieces) -> bool:
    """Return whether ``pieces`` has a stacked fraction."""
    return not all(isinstance(piece, str) for piece in pieces)


def _expression_lines(shown: Pieces) -> list[Pieces]:
    """
    Return the lines ``shown``, one of ``shown_lines``, is drawn on: one, or two where it is an
    expression equal to a step and is wider than a line, the second starting with the =.
    """
    joined = tuple(
        piece.replace(" ", NO_BREAK_SPACE).replace(f"{NO_BREAK_SPACE}=", " =")
        if isinstance(piece, str)
        else piece
        for piece in shown
    )
    gaps = (len(_box_parts(shown)) - 1) * BOX_GAP
    return wrap_pieces(joined, EXPRESSION_SIZE, TEXT_WIDTH - EXPRESSION_INDENT - gaps)


def _box_parts(line: Pieces) -> list[list[Piece]]:
    """
    Return ``line`` split wherever a box and a bracket touch, to draw with ``BOX_GAP`` between
    the parts: one part, the whole line, where none do.
    """
    parts: list[list[Piece]] = [[]]
    for piece in line:
        first, *rest = _BOX_EDGE.split(piece) if isinstance(piece, str) else [piece]
        parts[-1].append(first)
        parts += [[each] for each in rest]
    return parts


def _line_height(pieces: Pieces) -> float:
    """Return the height of a line of an expression, taller with a stacked fraction."""
    return EXPRESSION_LINE_HEIGHT + (2 * FRACTION_ROOM if _stacked(pieces) else 0)


def _in_a_row(options: Sequence[Pieces]) -> bool:
    """Return whether every option fits its share of the width, beside its letter."""
    share = TEXT_WIDTH / len(options)
    room = share - LETTER_WIDTH - CHOICE_MARGIN
    return all(pieces_width(option, QUESTION_SIZE) <= room for option in options)


def _option_lines(option: Pieces) -> list[Pieces]:
    """Return an option's lines one under another: a sentence wrapped, else one line."""
    if len(option) == 1 and isinstance(option[0], str):
        width = TEXT_WIDTH - LETTER_WIDTH
        text = _unbroken(option[0], QUESTION_SIZE, width)
        return [(line,) for line in wrap(text, QUESTION_SIZE, width, sums=False)]
    return [option]


def _option_line_height(line: Pieces) -> float:
    """Return the height of a line of an option, taller with a stacked fraction."""
    return QUESTION_LINE_HEIGHT + (2 * FRACTION_ROOM if _stacked(line) else 0)


def _options_height(options: Sequence[Pieces]) -> float:
    """Return the height of the options, in a row or one under another."""
    if not options:
        return 0
    if _in_a_row(options):
        return max(_option_line_height(option) for option in options)
    heights = [
        sum(_option_line_height(line) for line in _option_lines(option)) for option in options
    ]
    return sum(heights) + (len(options) - 1) * CHOICE_GAP


def _draw_options(
    pdf: Canvas, options: Sequence[Pieces], left: float, top: float, lettered: bool
) -> None:
    """
    Draw the options from ``top`` down, lettered with ``lettered``: in a row, each in an equal
    share of the width, when every one fits, else one under another, a sentence wrapped beside
    its letter.
    """
    if _in_a_row(options):
        share = TEXT_WIDTH / len(options)
        stacked = any(_stacked(option) for option in options)
        height = max(_option_line_height(option) for option in options)
        baseline = top - height + DESCENT + (FRACTION_ROOM if stacked else 0)
        for index, option in enumerate(options):
            x = left + index * share
            if lettered:
                pdf.setFont(BOLD_FONT, QUESTION_SIZE)
                pdf.drawString(x, baseline, choice_label(index))
            draw_pieces(pdf, x + LETTER_WIDTH, baseline, option, QUESTION_SIZE)
        return
    y = top
    for index, option in enumerate(options):
        for line_index, line in enumerate(_option_lines(option)):
            height = _option_line_height(line)
            baseline = y - height + DESCENT + (FRACTION_ROOM if _stacked(line) else 0)
            if lettered and line_index == 0:
                pdf.setFont(BOLD_FONT, QUESTION_SIZE)
                pdf.drawString(left, baseline, choice_label(index))
            draw_pieces(pdf, left + LETTER_WIDTH, baseline, line, QUESTION_SIZE)
            y -= height
        y -= CHOICE_GAP
