"""
Tests for the basic operations PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the matching renderer makes from the questions listed
in the test case. With ``random`` scripted, an option that the endpoint drops or passes on
incorrectly changes the generated questions and fails that comparison. An invalid request must
return 422 with the Django Ninja validation error and no PDF headers. The renderers themselves
are tested in ``test_basic_operations_worksheet``.

The PDF tests replace these functions:

- ``random.randrange`` returns the position of an addition, subtraction or multiplication
  question's operand pair among all the pairs the ranges allow.
- ``random.choice`` returns the divisor of a division question.
- ``random.randint`` returns the quotient of a division question, and raises ``ValueError`` for
  a value outside the bounds of its call.
- ``random.choices`` returns the ticked operations in turn.
- ``random.sample`` returns the last items, the top of the allowed wrong-answer range, so the PDF
  also shows the limits of the operation's ranges.
- ``random.shuffle`` reverses the list: the options of each question, or the equations on a
  missing-number sheet.
- ``random.random`` returns the row's ``chance``: 0.99, so no choices end in "None of these" and
  x and y are not swapped, or 0.4 on the mix rows, so x and y swap when mix is ticked.

A request without a ``sheet`` token is redirected to a URL with one, so every PDF URL here
carries a token. The redirect is tested in ``test_sheet_redirect``.
"""

from typing import Any

import pytest
from django.test import Client

from core.basic_operations.data import (
    BasicOperationQuestionData,
    MissingNumberQuestionData,
    Operation,
    Unknown,
)
from tests.helpers import (
    choice_returns,
    choices_in_turn,
    pdf_text,
    randint_returns,
    random_always_returns,
    randrange_returns,
    refused,
    render_basic_operations,
    render_missing_numbers,
    reverse_shuffle,
    sample_last,
)


@pytest.mark.parametrize(
    (
        "url",
        "positions",
        "divisors",
        "quotients",
        "chance",
        "status",
        "expected_json",
        "pdf_data",
        "filename",
    ),
    [
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&sheet=1ab2c3",
            [37, 61],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (18, 19, 20)),
                    (BasicOperationQuestionData(Operation.ADD, (5, 6), 11), (18, 19, 20)),
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&name_line=true&sheet=1ab2c3",
            [37, 61],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (18, 19, 20)),
                    (BasicOperationQuestionData(Operation.ADD, (5, 6), 11), (18, 19, 20)),
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": True,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&problems=2&answer_key=true"
            "&sheet=1ab2c3",
            [31, 47],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4), (8, 9, 10)),
                    (BasicOperationQuestionData(Operation.SUBTRACT, (9, 2), 7), (8, 9, 10)),
                ],
                "title": "Subtraction",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2&title=Tables&label=Day+2"
            "&sheet=1ab2c3",
            [73, 30],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (6, 7), 42), (98, 99, 100)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (2, 8), 16), (98, 99, 100)),
                ],
                "title": "Tables",
                "label": "Day 2",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-day-2.pdf",
        ),
        (
            # addition_x and addition_y of 5 lower the top of the wrong answers from 20 to 10
            "/api/worksheets/basic_operations.pdf?problems=1&addition_x=5&addition_y=5&sheet=1ab2c3",
            [22],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [(BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (8, 9, 10))],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?problems=1&label=&sheet=1ab2c3",
            [37],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [(BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (18, 19, 20))],
                "title": "Addition",
                "label": "",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations.pdf",
        ),
        (
            # 3 problems is all the different pairs that 0 and 1 make, and the top of the wrong
            # answers is raised to 3, the number of wrong answers
            "/api/worksheets/basic_operations.pdf?problems=3&addition_x=1&addition_y=1&sheet=1ab2c3",
            [0, 1, 3],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (0, 0), 0), (1, 2, 3)),
                    (BasicOperationQuestionData(Operation.ADD, (0, 1), 1), (0, 2, 3)),
                    (BasicOperationQuestionData(Operation.ADD, (1, 1), 2), (0, 1, 3)),
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # Two operations take turns, and the title names both. Each question's wrong answers
            # come from the top of its own operation's range.
            "/api/worksheets/basic_operations.pdf?operations=add&operations=subtract&problems=2"
            "&sheet=1ab2c3",
            [37, 31],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (18, 19, 20)),
                    (BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4), (8, 9, 10)),
                ],
                "title": "Addition and Subtraction",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # All four: division draws a divisor of 1 to 10, then a quotient for a dividend of up
            # to 100, while the others' operands are up to 10.
            "/api/worksheets/basic_operations.pdf?operations=add&operations=subtract"
            "&operations=multiply&operations=divide&problems=4&sheet=1ab2c3",
            [37, 31, 28],
            [4],
            [7],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (3, 4), 7), (18, 19, 20)),
                    (BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4), (8, 9, 10)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (2, 6), 12), (98, 99, 100)),
                    (BasicOperationQuestionData(Operation.DIVIDE, (28, 4), 7), (98, 99, 100)),
                ],
                "title": "Mixed Operations",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # Options that are not allowed are refused before anything is drawn, and before the
        # redirect, so these URLs have no token.
        (
            "/api/worksheets/basic_operations.pdf?operations=add&operations=divide"
            "&missing_number=divisor",
            [],
            [],
            [],
            0.99,
            422,
            refused("missing_number: only division by itself has a missing dividend or divisor"),
            None,
            None,
        ),
        (
            # Any operation may get every question, so multiplication and division with x and y
            # of 1, each with a single question, limit the sheet.
            "/api/worksheets/basic_operations.pdf?operations=multiply&operations=divide"
            "&multiplication_x=1&multiplication_y=1&division_x=1&division_y=1&problems=4",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "multiply: Insufficient possible questions, try changing x or y.\n"
                "divide: Insufficient possible questions, try changing x or y."
            ),
            None,
            None,
        ),
        (
            # With tiles, 12 problems are dealt 6 to subtraction and 6 to addition, but the two
            # together need 12 different answers from addition's 11.
            "/api/worksheets/basic_operations.pdf?self_check_tiles=true&operations=add"
            "&operations=subtract&addition_x=5&addition_y=5&subtraction_x=5&subtraction_y=5"
            "&problems=12",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "add: Insufficient possible questions, try changing x or y.\n"
                "subtract: Insufficient possible questions, try changing x or y, "
                "or tick Allow negative answers."
            ),
            None,
            None,
        ),
        (
            # not an operation the sheet has
            "/api/worksheets/basic_operations.pdf?operations=power",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "operations", 0],
                        "msg": "Input should be 'add', 'subtract', 'multiply' or 'divide'",
                        "ctx": {"expected": "'add', 'subtract', 'multiply' or 'divide'"},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?problems=0",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "problems"],
                        "msg": "Input should be greater than or equal to 1",
                        "ctx": {"ge": 1},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?problems=21",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "problems"],
                        "msg": "Input should be less than or equal to 20",
                        "ctx": {"le": 20},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?title=",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "string_too_short",
                        "loc": ["query", "title"],
                        "msg": "String should have at least 1 character",
                        "ctx": {"min_length": 1},
                    },
                ],
            },
            None,
            None,
        ),
        (
            # no title: the operation's name
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=1&sheet=1ab2c3",
            [73],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (6, 7), 42), (98, 99, 100))
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # 3 numbers make only 6 different pairs, so 7 problems cannot all be different
            "/api/worksheets/basic_operations.pdf?problems=7&addition_x=2&addition_y=2",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Insufficient possible questions, try changing x or y."),
            None,
            None,
        ),
        (
            # division: a divisor, then a quotient, with the wrong answers up to the largest
            # dividend, 100 by default
            "/api/worksheets/basic_operations.pdf?operations=divide&problems=2&sheet=1ab2c3",
            [],
            [4, 3],
            [7, 5],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.DIVIDE, (28, 4), 7), (98, 99, 100)),
                    (BasicOperationQuestionData(Operation.DIVIDE, (15, 3), 5), (98, 99, 100)),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # a division x of 20 lowers the top of the wrong answers to 20
            "/api/worksheets/basic_operations.pdf?operations=divide&problems=1&division_x=20"
            "&division_y=1-5&sheet=1ab2c3",
            [],
            [4],
            [5],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.DIVIDE, (20, 4), 5), (18, 19, 20)),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # division ignores addition's range
            "/api/worksheets/basic_operations.pdf?operations=divide&problems=1&addition_x=5"
            "&sheet=1ab2c3",
            [],
            [4],
            [7],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.DIVIDE, (28, 4), 7), (98, 99, 100)),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&missing_number=dividend",
            [],
            [],
            [],
            0.99,
            422,
            refused("missing_number: only division has a missing dividend or divisor"),
            None,
            None,
        ),
        (
            # dividing by 1, 2 and 3 into dividends up to 3 makes only 8 different questions;
            # with divisors up to 15, 15 of the 20 facts are 0 divided by a divisor
            "/api/worksheets/basic_operations.pdf?operations=divide&problems=20&division_x=3"
            "&division_y=3",
            [],
            [],
            [],
            0.99,
            422,
            refused("divide: Insufficient possible questions, try changing x or y."),
            None,
            None,
        ),
        (
            # dividends and divisors up to 10 make 15 fact families. Raising the divisor range
            # alone adds none, since no divisor can be larger than the dividend.
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=divisor&problems=20"
            "&division_x=10&division_y=1-10",
            [],
            [],
            [],
            0.99,
            422,
            refused("divide: Insufficient possible questions, try changing x or y."),
            None,
            None,
        ),
        # a missing dividend or divisor: equations to fill in, drawn as a divisor then a quotient
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=dividend&problems=2"
            "&sheet=1ab2c3",
            [],
            [4, 3],
            [6, 4],
            0.99,
            200,
            None,
            {
                "render": render_missing_numbers,
                "cases": [
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 3, 5, 15), ()),
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 4, 7, 28), ()),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=divisor&problems=2"
            "&answer_key=true&title=Find+the+Divisor&label=Day+2&sheet=1ab2c3",
            [],
            [4, 3],
            [6, 4],
            0.99,
            200,
            None,
            {
                "render": render_missing_numbers,
                "cases": [
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 15, 5, 3), ()),
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 28, 7, 4), ()),
                ],
                "title": "Find the Divisor",
                "label": "Day 2",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-day-2.pdf",
        ),
        (
            # mixed: the missing divisor is made first, then the sheet is reversed
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=mixed&problems=2"
            "&sheet=1ab2c3",
            [],
            [4, 3],
            [6, 4],
            0.99,
            200,
            None,
            {
                "render": render_missing_numbers,
                "cases": [
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 3, 5, 15), ()),
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 28, 7, 4), ()),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # limits above the defaults reach the generator: with the default division y of
            # 1-10, the divisor 20 could not be drawn
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=dividend&problems=1"
            "&division_x=500&division_y=1-20&sheet=1ab2c3",
            [],
            [20],
            [24],
            0.99,
            200,
            None,
            {
                "render": render_missing_numbers,
                "cases": [
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 20, 25, 500), ()),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # the per-operation boxes: negatives, product and sum ranges, and mixing x and y
        (
            # a negative y in brackets, and one wrong answer is the answer with its sign changed
            "/api/worksheets/basic_operations.pdf?operations=subtract&subtraction_x=-3-3"
            "&subtraction_y=-3-3&subtraction_allow_negative_answers=true&problems=1&sheet=1ab2c3",
            [35],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.SUBTRACT, (2, -3), 5), (-5, 4, 6)),
                ],
                "title": "Subtraction",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=1-12"
            "&multiplication_y=1-12&multiplication_product_range=100&problems=2&sheet=1ab2c3",
            [133, 106],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (12, 8), 96), (98, 99, 100)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (9, 11), 99), (97, 98, 100)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&addition_sum_range=5-8&problems=1"
            "&sheet=1ab2c3",
            [29],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [(BasicOperationQuestionData(Operation.ADD, (8, 0), 8), (5, 6, 7))],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # x and y differ, so with the chance below 0.5 the pair is swapped
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=1-9"
            "&multiplication_y=10-99&problems=1&sheet=1ab2c3",
            [0],
            [],
            [],
            0.4,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (10, 1), 10), (889, 890, 891)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=1-9"
            "&multiplication_y=10-99&multiplication_mix_xy_yx=false&problems=1&sheet=1ab2c3",
            [0],
            [],
            [],
            0.4,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (1, 10), 10), (889, 890, 891)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&addition_x=1-9&addition_y=10-99"
            "&problems=1&sheet=1ab2c3",
            [0],
            [],
            [],
            0.4,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (10, 1), 11), (106, 107, 108))
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&addition_x=1-9&addition_y=10-99"
            "&addition_mix_xy_yx=false&problems=1&sheet=1ab2c3",
            [0],
            [],
            [],
            0.4,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (1, 10), 11), (106, 107, 108))
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&division_x=-60-60"
            "&division_y=-9-9&problems=1&sheet=1ab2c3",
            [],
            [-4],
            [3],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.DIVIDE, (-12, -4), 3), (-3, 59, 60)),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&missing_number=dividend"
            "&division_x=-60-60&division_y=-9-9&problems=1&answer_key=true&sheet=1ab2c3",
            [],
            [-4],
            [-3],
            0.99,
            200,
            None,
            {
                "render": render_missing_numbers,
                "cases": [
                    (MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, -4, -3, 12), ()),
                ],
                "title": "Division",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-sheet-a.pdf",
        ),
        (
            # commas in the options and the key
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=999"
            "&multiplication_y=999&answer_key=true&problems=1&sheet=1ab2c3",
            [999999],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (
                        BasicOperationQuestionData(Operation.MULTIPLY, (999, 999), 998001),
                        (997998, 997999, 998000),
                    ),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # refused boxes: a text that is not a number or range, a range the wrong way round, and
        # a number past the limit
        (
            "/api/worksheets/basic_operations.pdf?addition_x=abc",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: In x, write a number, such as 9, or a range, such as 10-99."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?addition_x=9-1",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: In x, write the lower number first: 1-9."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?subtraction_y=-5--12",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "subtract: In y, write the lower number first: \N{MINUS SIGN}12 to \N{MINUS SIGN}5."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?division_x=5+to+-3",
            [],
            [],
            [],
            0.99,
            422,
            refused("divide: In x, write the lower number first: \N{MINUS SIGN}3 to 5."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?addition_x=1000",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Keep x between \N{MINUS SIGN}999 and 999."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?multiplication_y=-1000",
            [],
            [],
            [],
            0.99,
            422,
            refused("multiply: Keep y between \N{MINUS SIGN}999 and 999."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&division_y=0",
            [],
            [],
            [],
            0.99,
            422,
            refused("divide: Cannot divide by zero. Change y."),
            None,
            None,
        ),
        (
            # every problem with the ticked operations' boxes is named at once
            "/api/worksheets/basic_operations.pdf?operations=subtract&operations=divide"
            "&subtraction_x=0-10&subtraction_y=11-20&division_y=0",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "divide: Cannot divide by zero. Change y.\n"
                "subtract: Every y is larger than every x, so every answer would be negative. "
                "Change x or y, or tick Allow negative answers."
            ),
            None,
            None,
        ),
        (
            # lowering y would do as well as raising x, so neither is chosen for the teacher
            "/api/worksheets/basic_operations.pdf?operations=subtract"
            "&subtraction_x=10-12&subtraction_y=11-12&problems=20",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "subtract: Insufficient possible questions, try changing x or y, "
                "or tick Allow negative answers."
            ),
            None,
            None,
        ),
        (
            # a box that can't be read, and too few questions, show with the other rows' lines
            "/api/worksheets/basic_operations.pdf?operations=add&operations=subtract"
            "&operations=divide&addition_x=abc&subtraction_x=0-10&subtraction_y=11-20"
            "&division_x=0-3&division_y=1&problems=20",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "add: In x, write a number, such as 9, or a range, such as 10-99.\n"
                "subtract: Every y is larger than every x, so every answer would be negative. "
                "Change x or y, or tick Allow negative answers.\n"
                "divide: Insufficient possible questions, try changing x or y."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=divide&division_y=1000",
            [],
            [],
            [],
            0.99,
            422,
            refused("divide: Keep y between \N{MINUS SIGN}999 and 999."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&subtraction_x=0-2"
            "&subtraction_y=5-6",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "subtract: Every y is larger than every x, so every answer would be "
                "negative. Change x or y, or tick Allow negative answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract"
            "&subtraction_allow_negative_answers=true&subtraction_x=0-2&subtraction_y=0-2"
            "&problems=10",
            [],
            [],
            [],
            0.99,
            422,
            refused("subtract: Insufficient possible questions, try changing x or y."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=4-12"
            "&multiplication_y=1-12&multiplication_product_range=3",
            [],
            [],
            [],
            0.99,
            422,
            refused("multiply: Every product is larger than 3. Change x, y or the product range."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=1-9"
            "&multiplication_y=1-9&multiplication_product_range=200-300",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "multiply: Every product is smaller than 200. Change x, y or the product range."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&multiplication_x=10-11"
            "&multiplication_y=10-11&multiplication_product_range=101-109",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "multiply: No product of those x and y is in 101-109. Change x, y or the product "
                "range."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?addition_sum_range=2000",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Keep the sum range between \N{MINUS SIGN}1998 and 1998."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?multiplication_product_range=-998002",
            [],
            [],
            [],
            0.99,
            422,
            refused("multiply: Keep the product range between \N{MINUS SIGN}998001 and 998001."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?addition_sum_range=abc",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: In the sum range, write a number, such as 9, or a range, such as 10-99."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?addition_sum_range=8-5",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: In the sum range, write the lower number first: 5-8."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?operations=add&addition_sum_range=5-8&problems=17",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Insufficient possible questions, try changing x, y or the sum range."),
            None,
            None,
        ),
        (
            "/api/worksheets/basic_operations.pdf?self_check_tiles=true&operations=add"
            "&addition_sum_range=5-8&problems=12",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Insufficient possible questions, try changing x, y or the sum range."),
            None,
            None,
        ),
        # Never: only sums whose ones stay under 10, the tens written whole;
        # x 40 has 0 to 9, x 49 only 0
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&addition_x=40-49"
            "&addition_y=0-9&addition_regrouping=never&sheet=1ab2c3",
            [0, 54],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (40, 0), 40), (56, 57, 58)),
                    (BasicOperationQuestionData(Operation.ADD, (49, 0), 49), (56, 57, 58)),
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # Always: the 6 differences that borrow, 10 - 1 to 12 - 3
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&problems=2"
            "&subtraction_x=10-12&subtraction_y=0-3&subtraction_regrouping=always"
            "&answer_key=true&sheet=1ab2c3",
            [0, 5],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.SUBTRACT, (10, 1), 9), (10, 11, 12)),
                    (BasicOperationQuestionData(Operation.SUBTRACT, (12, 3), 9), (10, 11, 12)),
                ],
                "title": "Subtraction",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # negatives judged by their sizes: -12 - (-3) is -(12 - 3), which borrows
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&problems=2"
            "&subtraction_x=-12--11&subtraction_y=-3-3&subtraction_allow_negative_answers=true"
            "&subtraction_regrouping=always&sheet=1ab2c3",
            [0, 2],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.SUBTRACT, (-12, -3), -9), (9, 14, 15)),
                    (BasicOperationQuestionData(Operation.SUBTRACT, (-11, -2), -9), (9, 14, 15)),
                ],
                "title": "Subtraction",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # -5 + (-8) is -(5 + 8), 13 written whole; -5 + 9 is 9 - 5, no borrow;
        # only -5 + 10, 10 - 5, borrows
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&addition_x=-5--5"
            "&addition_y=-10-10&addition_regrouping=never&sheet=1ab2c3",
            [2, 19],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.ADD, (-5, -8), -13), (13, 14, 15)),
                    (BasicOperationQuestionData(Operation.ADD, (-5, 9), 4), (-4, 14, 15)),
                ],
                "title": "Addition",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # addition's and subtraction's regrouping leave multiplication alone
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&addition_regrouping=always&subtraction_regrouping=never&sheet=1ab2c3",
            [73, 30],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (6, 7), 42), (98, 99, 100)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (2, 8), 16), (98, 99, 100)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # Never: 21 to 23 times 3 or 4 without a carry; 23 x 4 carries 3 x 4 into the tens
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&multiplication_x=21-23&multiplication_y=3-4&multiplication_regrouping=never"
            "&sheet=1ab2c3",
            [0, 4],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (21, 3), 63), (90, 91, 92)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (23, 3), 69), (90, 91, 92)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # Always, judged with the larger number on top: 24 x 3, 23 x 4 and 24 x 4 carry;
        # 22 x 3, 23 x 3 and 22 x 4 don't
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&multiplication_x=3-4&multiplication_y=22-24&multiplication_regrouping=always"
            "&answer_key=true&sheet=1ab2c3",
            [0, 2],
            [],
            [],
            0.99,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (3, 24), 72), (94, 95, 96)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (4, 24), 96), (93, 94, 95)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": True,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # mix swaps a pair after it is kept: 23 x 3 and 21 x 3 shown as 3 x 23 and 3 x 21
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&multiplication_x=21-23&multiplication_y=3-4&multiplication_regrouping=never"
            "&multiplication_mix_xy_yx=true&sheet=1ab2c3",
            [4, 0],
            [],
            [],
            0.4,
            200,
            None,
            {
                "render": render_basic_operations,
                "cases": [
                    (BasicOperationQuestionData(Operation.MULTIPLY, (3, 23), 69), (90, 91, 92)),
                    (BasicOperationQuestionData(Operation.MULTIPLY, (3, 21), 63), (90, 91, 92)),
                ],
                "title": "Multiplication",
                "label": "Sheet A",
                "name_line": False,
                "answer_key": False,
            },
            "basic_operations-sheet-a.pdf",
        ),
        # a choice that isn't one, in the Multiplication row
        (
            "/api/worksheets/basic_operations.pdf?multiplication_regrouping=sometimes&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "multiplication_regrouping"],
                        "msg": "Input should be 'never', 'mixed' or 'always'",
                        "ctx": {"expected": "'never', 'mixed' or 'always'"},
                    }
                ]
            },
            None,
            None,
        ),
        # single digits never carry when multiplied: 3 x 4 is 12, written whole
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&multiplication_x=0-9&multiplication_y=0-9&multiplication_regrouping=always"
            "&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused("multiply: Insufficient possible questions, try changing x, y or regrouping."),
            None,
            None,
        ),
        # only 23 x 4 carries, and 92 is outside the product range
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=2"
            "&multiplication_x=21-23&multiplication_y=3-4&multiplication_product_range=60-70"
            "&multiplication_regrouping=always&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "multiply: Insufficient possible questions, try changing x, y, the product "
                "range or regrouping."
            ),
            None,
            None,
        ),
        # 5 products without a carry, fewer than 6
        (
            "/api/worksheets/basic_operations.pdf?operations=multiply&problems=6"
            "&multiplication_x=21-23&multiplication_y=3-4&multiplication_regrouping=never"
            "&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused("multiply: Insufficient possible questions, try changing x, y or regrouping."),
            None,
            None,
        ),
        # a choice that isn't one
        (
            "/api/worksheets/basic_operations.pdf?addition_regrouping=sometimes&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "addition_regrouping"],
                        "msg": "Input should be 'never', 'mixed' or 'always'",
                        "ctx": {"expected": "'never', 'mixed' or 'always'"},
                    }
                ]
            },
            None,
            None,
        ),
        # 15 to 17 plus 5 to 9 always carries the ones, 15 questions
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=16&addition_x=15-17"
            "&addition_y=5-9&addition_regrouping=always&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Insufficient possible questions, try changing x, y or regrouping."),
            None,
            None,
        ),
        # single-digit sums never regroup: 5 + 7 is 12, written whole
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&addition_x=5-9"
            "&addition_y=5-9&addition_regrouping=always&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused("add: Insufficient possible questions, try changing x, y or regrouping."),
            None,
            None,
        ),
        # every sum of 20 to 22 from 10 to 19 and 0 to 9 carries the ones
        (
            "/api/worksheets/basic_operations.pdf?operations=add&problems=2&addition_x=10-19"
            "&addition_y=0-9&addition_sum_range=20-22&addition_regrouping=never&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "add: Insufficient possible questions, try changing x, y, the sum range or "
                "regrouping."
            ),
            None,
            None,
        ),
        # 6 differences don't borrow
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&problems=7"
            "&subtraction_x=10-12&subtraction_y=0-3&subtraction_regrouping=never&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused(
                "subtract: Insufficient possible questions, try changing x, y or regrouping, "
                "or tick Allow negative answers."
            ),
            None,
            None,
        ),
        # with negative answers allowed, the tick isn't offered
        (
            "/api/worksheets/basic_operations.pdf?operations=subtract&problems=7"
            "&subtraction_x=10-12&subtraction_y=0-3&subtraction_regrouping=never"
            "&subtraction_allow_negative_answers=true&sheet=1ab2c3",
            [],
            [],
            [],
            0.99,
            422,
            refused("subtract: Insufficient possible questions, try changing x, y or regrouping."),
            None,
            None,
        ),
    ],
)
def test_basic_operations_pdf(
    url: str,
    positions: list[int],
    divisors: list[int],
    quotients: list[int],
    chance: float,
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A request receives the PDF for its options, or the error identifying the invalid option.

    ``randrange`` supplies the position of each addition, subtraction or multiplication
    question's operand pair, ``choice`` the divisor of a division question and ``randint`` its
    quotient, rejecting any value outside the requested range, as the real one never returns
    one. ``choices`` gives the ticked operations in turn, ``sample`` takes the top of the wrong
    answers, and ``shuffle`` reverses the options, or a missing-number sheet's equations.
    ``random`` returns ``chance``, 0.99 so x and y are not swapped, or 0.4 so they swap when mix
    is ticked. The PDF therefore also reflects the operation's range limits, and a URL option
    that is dropped, ignored or misrouted changes the drawn text or fails a draw.

    - A rejected request is compared with Ninja's JSON error, and has no PDF headers.
    - A PDF is compared on its filename, its cache header (24 hours, for the edge cache and
      browsers) and the text that ``pdf_data["render"]`` draws for ``pdf_data``: the questions
      with their wrong answers, the title and label, and whether there is an answer key.

    PDF URLs carry a ``sheet`` token, since without one the endpoint only redirects.
    """
    randrange_returns(monkeypatch, positions)
    choice_returns(monkeypatch, divisors)
    randint_returns(monkeypatch, quotients)
    choices_in_turn(monkeypatch)
    sample_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, chance)

    response = client.get(url)

    assert response.status_code == status
    # headers
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if not expected_json else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json:
        assert response.json() == expected_json
    else:
        assert pdf_text(response.content) == pdf_text(
            pdf_data["render"](
                cases=pdf_data["cases"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
            )
        )
