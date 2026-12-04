"""
Tests for the input-output tables PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions and fails that comparison. An invalid request must return 422
with the Django Ninja validation error and no PDF headers. The renderer itself is tested in
``test_input_output_tables_worksheet``.

The PDF tests use the contexts and names in ``tests.data``, standing in for the banks, and
replace these functions:

- ``random.choice`` returns the picks listed in the case, as ``test_generator`` in
  ``test_core/test_input_output_tables`` describes, and raises ``ValueError`` for a pick that is
  not among its call's items.
- ``random.sample`` returns the samples listed, and raises ``ValueError`` for a sample not drawn
  from its call's population.
- ``random.randrange`` returns the pair left whole, and ``random.randint`` how many inputs are
  left out.
- ``random.shuffle`` reverses the list, so contexts are dealt from the start of their tuple, the
  question types in reverse, and a multiple-choice question's correct option is last.
- ``random.choices`` returns the first of its groups, the multiplication rule numbers up to the
  largest smaller factor.
- ``random.random`` returns 0.99, so no choices end in "None of these".
- ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns the slots
  of a real case.
"""

from typing import Any

import pytest
from django.test import Client

from core.basic_operations.data import Operation
from core.input_output_tables.data import (
    InputOutputRuleQuestionData,
    InputOutputTableQuestionData,
    RuleForm,
)
from tests.data import NAMES, ORANGES, REAL_CASE_SLOTS, SALE, SOCKS, TABLE_CONTEXTS
from tests.helpers import (
    choice_returns,
    choices_first_group,
    conventional_slot_of_returns,
    pdf_text,
    randint_returns,
    random_always_returns,
    randrange_returns,
    refused,
    render_input_output_tables,
    reverse_shuffle,
    sample_returns,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
SENTENCE, PLAIN, EXPLAINED, COMPARISON, FACT, WRITTEN = RuleForm

TIMES_8 = ((4, 32), (7, 56), (9, 72), (10, 80))
TIMES_8_SWAPPED = ((32, 4), (56, 7), (72, 9), (80, 10))
SALE_PAIRS = ((12, 18), (19, 25), (27, 33), (33, 39))


@pytest.mark.parametrize(
    (
        "url",
        "chosen",
        "sampled",
        "ranged",
        "drawn",
        "status",
        "expected_json",
        "pdf_data",
        "filename",
    ),
    [
        (
            # the defaults, with 2 problems: written answers, the first two question types,
            # shuffled, so a sentence to write, then a table leaving out inputs and outputs; each
            # operation drawn from all four
            "/api/worksheets/input_output_tables.pdf?problems=2&sheet=1ab2c3",
            [False, MULTIPLY, 8, ADD, 6],
            [[4, 7, 9, 10], [12, 19, 27, 33], [1]],
            [3],
            [1],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), SENTENCE),
                        (),
                    ),
                    (
                        InputOutputTableQuestionData(SALE, None, ADD, 6, SALE_PAIRS, (1,), (0, 2)),
                        (),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # every option for tables to complete: inputs only
            "/api/worksheets/input_output_tables.pdf?operations=divide&blanks=inputs&problems=1"
            "&answer_key=true&name_line=true&title=Practice&label=Week+3&sheet=1ab2c3",
            [DIVIDE, 8],
            [[4, 7, 9, 10]],
            [2],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputTableQuestionData(
                            SOCKS, None, DIVIDE, 8, TIMES_8_SWAPPED, (0, 1, 3), ()
                        ),
                        (),
                    ),
                ],
                "slot_of": None,
                "answer_key": True,
                "title": "Practice",
                "label": "Week 3",
                "name_line": True,
            },
            "input_output_tables-week-3.pdf",
        ),
        (
            # outputs only
            "/api/worksheets/input_output_tables.pdf?operations=add&blanks=outputs&problems=1"
            "&sheet=1ab2c3",
            [ADD, 6],
            [[12, 19, 27, 33]],
            [1],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputTableQuestionData(SALE, None, ADD, 6, SALE_PAIRS, (), (0, 2, 3)),
                        (),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # multiple choice, every question type by default: one problem, so a table to choose,
            # in the swapped look, without slips
            "/api/worksheets/input_output_tables.pdf?operations=multiply&multiple_choice=true"
            "&problems=1&sheet=1ab2c3",
            [False, True, False, MULTIPLY, 8, [(ADD, 8), (SUBTRACT, 8), (DIVIDE, 8)], (ADD, 8)],
            [[4, 7, 9, 10], [30, 41, 57, 60]],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                        (
                            TIMES_8_SWAPPED,
                            ((30, 38), (41, 49), (57, 65), (60, 68)),
                            ((38, 30), (49, 41), (65, 57), (68, 60)),
                        ),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # a sentence to complete, reversed: dividing or multiplying by 8 or 10
            "/api/worksheets/input_output_tables.pdf?operations=divide&multiple_choice=true"
            "&question_types=sentence&problems=1&sheet=1ab2c3",
            [False, "reverse", True, DIVIDE, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            [0, 0, 0],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputRuleQuestionData(
                            SOCKS, None, TIMES_8_SWAPPED, (DIVIDE, 8), SENTENCE
                        ),
                        ((MULTIPLY, 8), (DIVIDE, 11), (MULTIPLY, 11)),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # a statement to choose, explained, reversed
            "/api/worksheets/input_output_tables.pdf?operations=add&multiple_choice=true"
            "&question_types=statement&problems=1&sheet=1ab2c3",
            [EXPLAINED, False, "reverse", True, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            [0, 0, 0],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputRuleQuestionData(SALE, None, SALE_PAIRS, (ADD, 6), EXPLAINED),
                        ((SUBTRACT, 6), (ADD, 9), (SUBTRACT, 9)),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # two question types ticked: one problem each, shuffled
            "/api/worksheets/input_output_tables.pdf?operations=multiply&multiple_choice=true"
            "&question_types=sentence&question_types=statement&problems=2&sheet=1ab2c3",
            [
                *(PLAIN, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
                *(False, "numbers", True, MULTIPLY, 4, ((2, 3), (7,))),
            ],
            [[4, 7, 9, 10], [2, 3, 5, 6]],
            [0, 0, 0, 2, 2, 2],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), PLAIN),
                        ((DIVIDE, 8), (MULTIPLY, 11), (DIVIDE, 11)),
                    ),
                    (
                        InputOutputRuleQuestionData(
                            ORANGES,
                            None,
                            ((2, 8), (3, 12), (5, 20), (6, 24)),
                            (MULTIPLY, 4),
                            SENTENCE,
                        ),
                        ((MULTIPLY, 2), (MULTIPLY, 3), (MULTIPLY, 7)),
                    ),
                ],
                "slot_of": None,
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # statements to write, one of each form: the fact with its number blank, the fact and
            # its reason with blanks, then a statement to write
            "/api/worksheets/input_output_tables.pdf?operations=add&operations=multiply"
            "&question_types=statement&problems=3&answer_key=true&sheet=1ab2c3",
            [FACT, False, MULTIPLY, 8, EXPLAINED, False, ADD, 6, WRITTEN, False, MULTIPLY, 4],
            [[4, 7, 9, 10], [12, 19, 27, 33], [2, 3, 5, 6]],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    (InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), FACT), ()),
                    (InputOutputRuleQuestionData(SALE, None, SALE_PAIRS, (ADD, 6), EXPLAINED), ()),
                    (
                        InputOutputRuleQuestionData(
                            ORANGES,
                            None,
                            ((2, 8), (3, 12), (5, 20), (6, 24)),
                            (MULTIPLY, 4),
                            WRITTEN,
                        ),
                        (),
                    ),
                ],
                "slot_of": None,
                "answer_key": True,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            # tiles: one number left out of each, and the second table's 2 is used already
            "/api/worksheets/input_output_tables.pdf?operations=divide&blanks=outputs"
            "&question_types=table&self_check_tiles=true&problems=2&sheet=1ab2c3",
            [DIVIDE, 2, (1, 1), DIVIDE, 3, (2, 1)],
            [[1, 2, 4, 7], [1, 2, 4, 7]],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    (
                        InputOutputTableQuestionData(
                            SOCKS, None, DIVIDE, 2, ((2, 1), (4, 2), (8, 4), (14, 7)), (), (1,)
                        ),
                        (),
                    ),
                    (
                        InputOutputTableQuestionData(
                            ORANGES, None, DIVIDE, 3, ((3, 1), (6, 2), (12, 4), (21, 7)), (), (2,)
                        ),
                        (),
                    ),
                ],
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Input-Output Tables",
                "label": "Sheet A",
                "name_line": False,
            },
            "input_output_tables-sheet-a.pdf",
        ),
        (
            "/api/worksheets/input_output_tables.pdf?self_check_tiles=true&multiple_choice=true",
            [],
            [],
            [],
            [],
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            # every question type by default
            "/api/worksheets/input_output_tables.pdf?self_check_tiles=true",
            [],
            [],
            [],
            [],
            422,
            refused(
                "question_types: Complete a sentence about a table and Give a true statement "
                "about a table can't be asked with self-check tiles"
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?question_types=table"
            "&question_types=statement&self_check_tiles=true",
            [],
            [],
            [],
            [],
            422,
            refused(
                "question_types: Give a true statement about a table can't be asked with "
                "self-check tiles"
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?question_types=table&self_check_tiles=true"
            "&problems=13",
            [],
            [],
            [],
            [],
            422,
            refused("problems: self-check tiles has 12 tiles, so at most 12"),
            None,
            None,
        ),
        (
            # with a largest number of 20, only dividing by 2 and 3 leaves 6 quotients to choose
            # from: outputs 1 to 10, so 11 tiles need a largest number of 22; no larger divisor
            # helps
            "/api/worksheets/input_output_tables.pdf?operations=divide&blanks=outputs"
            "&question_types=table&self_check_tiles=true&problems=11&largest_number=20",
            [],
            [],
            [],
            [],
            422,
            refused(
                "problems: at most 10 without repeated answers for that choice of operations, "
                "missing table values and largest numbers. Lower problems to 10, or raise the "
                "largest number to 22."
            ),
            None,
            None,
        ),
        (
            # multiplying by 2 alone gives the even numbers to 20; times 3 would add 3, 9 and 15, so
            # the largest smaller factor is raised to 3 (the largest number to 22 does it too)
            "/api/worksheets/input_output_tables.pdf?operations=multiply&blanks=outputs"
            "&question_types=table&self_check_tiles=true&problems=11&largest_number=20"
            "&largest_smaller_factor=2",
            [],
            [],
            [],
            [],
            422,
            refused(
                "problems: at most 10 without repeated answers for that choice of operations, "
                "missing table values and largest numbers. Lower problems to 10, or raise the "
                "largest number to 22, or raise the largest smaller factor or divisor to 3."
            ),
            None,
            None,
        ),
        (
            # adding 1 or 2 within 12 gives outputs 2 to 12; a larger addend adds none, so only a
            # larger number is suggested
            "/api/worksheets/input_output_tables.pdf?operations=add&blanks=outputs"
            "&question_types=table&self_check_tiles=true&problems=12&largest_number=12"
            "&largest_addend=2",
            [],
            [],
            [],
            [],
            422,
            refused(
                "problems: at most 11 without repeated answers for that choice of operations, "
                "missing table values and largest numbers. Lower problems to 11, or raise the "
                "largest number to 13."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_number=11",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be greater than or equal to 12",
                        "ctx": {"ge": 12},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_number=1000",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be less than or equal to 999",
                        "ctx": {"le": 999},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_addend=0",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_addend"],
                        "msg": "Input should be greater than or equal to 1",
                        "ctx": {"ge": 1},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_addend=1000",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_addend"],
                        "msg": "Input should be less than or equal to 999",
                        "ctx": {"le": 999},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_smaller_factor=1",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_smaller_factor"],
                        "msg": "Input should be greater than or equal to 2",
                        "ctx": {"ge": 2},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?largest_smaller_factor=100",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_smaller_factor"],
                        "msg": "Input should be less than or equal to 99",
                        "ctx": {"le": 99},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?blanks=all",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "blanks"],
                        "msg": "Input should be 'inputs', 'outputs' or 'inputs_and_outputs'",
                        "ctx": {"expected": "'inputs', 'outputs' or 'inputs_and_outputs'"},
                    },
                ],
            },
            None,
            None,
        ),
        (
            "/api/worksheets/input_output_tables.pdf?question_types=all",
            [],
            [],
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'table', 'sentence' or 'statement'",
                        "ctx": {"expected": "'table', 'sentence' or 'statement'"},
                    },
                ],
            },
            None,
            None,
        ),
    ],
)
def test_input_output_tables_pdf(
    url: str,
    chosen: list[Any],
    sampled: list[list[int]],
    ranged: list[int],
    drawn: list[int],
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A request receives the PDF for its options, or the error identifying the invalid option.

    - A rejected request is compared with Ninja's JSON error, and has no PDF headers.
    - A PDF is compared on its filename, its cache header and the text the renderer draws for
      ``pdf_data``.
    """
    monkeypatch.setattr("core.input_output_tables.generator.CONTEXTS", TABLE_CONTEXTS)
    monkeypatch.setattr("core.input_output_tables.generator.NAMES", NAMES)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    randrange_returns(monkeypatch, ranged)
    randint_returns(monkeypatch, drawn)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    conventional_slot_of_returns(monkeypatch, REAL_CASE_SLOTS)

    response = client.get(url)

    assert response.status_code == status
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if not expected_json else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json:
        assert response.json() == expected_json
    else:
        assert pdf_text(response.content) == pdf_text(
            render_input_output_tables(
                questions=pdf_data["questions"],
                slot_of=pdf_data["slot_of"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
            )
        )
