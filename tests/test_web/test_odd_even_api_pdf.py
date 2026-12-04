"""
Tests for the odd and even PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions or the limits they are drawn within, and fails that comparison. An
invalid request must return 422 with the Django Ninja validation error and no PDF headers. The
renderer itself is tested in ``test_odd_even_worksheet``.

The PDF tests use the names in ``tests.data``, standing in for the bank, and replace these
functions:

- ``random.choice``, ``random.sample`` and ``random.randint`` return the picks, samples and
  numbers listed in the case, as ``test_generator`` in ``test_core/test_odd_even`` describes, and
  raise ``ValueError`` for one not among its call's items. ``randint`` also records its bounds,
  which the case lists.
- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked and
  a multiple-choice question's correct option is last.
- ``random.random`` returns the listed numbers: below a third puts a 0 in a row.
- ``random.randrange`` returns the place the 0 takes.
"""

from typing import Any

import pytest
from django.test import Client

from core.drawn_objects import DrawnObject
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    Parity,
    RowQuestionData,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.data import NAMES
from tests.helpers import (
    choice_returns,
    pdf_text,
    randint_returns,
    random_returns,
    randrange_returns,
    refused,
    render_odd_even,
    reverse_shuffle,
    sample_returns,
)

EVEN, ODD = Parity
DEALT = list(NAMES)  # the first sample: how the names are dealt


@pytest.mark.parametrize(
    (
        "url",
        "chosen",
        "sampled",
        "drawn",
        "randoms",
        "ranged",
        "status",
        "expected_json",
        "pdf_data",
        "bounds",
        "filename",
    ),
    [
        (
            # the defaults, with 1 problem: it takes the first type, loose objects to count,
            # written
            "/api/worksheets/odd_even.pdf?problems=1&sheet=1ab2c3",
            [7, DrawnObject.TRUCK],
            [DEALT],
            [],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    Question(
                        CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)),
                        FreeResponse(),
                    )
                ],
                "answer_key": False,
                "title": "Odd and Even Numbers",
                "label": "Sheet A",
                "name_line": False,
                "black_and_white": False,
            },
            [],
            "odd_even-sheet-a.pdf",
        ),
        (
            # every option: blocks, grey, with a key, within 500
            "/api/worksheets/odd_even.pdf?question_types=blocks&largest_number=500"
            "&include_zero=true&multiple_choice=true&black_and_white=true&answer_key=true"
            "&name_line=true&title=Pairs&label=Week+3&problems=1&sheet=1ab2c3",
            [],
            [DEALT],
            [205],
            [],
            [],
            200,
            None,
            {
                "questions": [Question(BlocksQuestionData(205, (205, ODD)), FreeResponse())],
                "answer_key": True,
                "title": "Pairs",
                "label": "Week 3",
                "name_line": True,
                "black_and_white": True,
            },
            [(10, 500)],
            "odd_even-week-3.pdf",
        ),
        (
            # a row with 0 allowed takes 0 at the fifth place
            "/api/worksheets/odd_even.pdf?question_types=row&include_zero=true&problems=1"
            "&sheet=1ab2c3",
            [],
            [DEALT, [305, 18, 7, 640, 91, 52, 8, 777, 400, 3]],
            [],
            [0.1],
            [4],
            200,
            None,
            {
                "questions": [
                    Question(
                        RowQuestionData(
                            (305, 18, 7, 640, 0, 52, 8, 777, 400, 3),
                            (ODD, EVEN, ODD, EVEN, EVEN, EVEN, EVEN, ODD, EVEN, ODD),
                        ),
                        FreeResponse(),
                    )
                ],
                "answer_key": False,
                "title": "Odd and Even Numbers",
                "label": "Sheet A",
                "name_line": False,
                "black_and_white": False,
            },
            [],
            "odd_even-sheet-a.pdf",
        ),
        (
            # a missing digit with the smallest largest number it takes, lettered
            "/api/worksheets/odd_even.pdf?question_types=missing_digit&largest_number=19"
            "&multiple_choice=true&problems=1&sheet=1ab2c3",
            [ODD, 7],
            [DEALT, [6, 0, 4]],
            [1],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    Question(
                        MissingDigitQuestionData(1, ODD, (1, 3, 5, 7, 9)),
                        MultipleChoice((0, 4, 6, 7), frozenset({3})),
                    )
                ],
                "answer_key": False,
                "title": "Odd and Even Numbers",
                "label": "Sheet A",
                "name_line": False,
                "black_and_white": False,
            },
            [(1, 1)],
            "odd_even-sheet-a.pdf",
        ),
        (
            # every other type at 18: only a missing digit needs 19. The types come in their own
            # order, not the URL's, and are dealt from the last
            "/api/worksheets/odd_even.pdf?question_types=blocks&question_types=draw"
            "&largest_number=18&problems=2&sheet=1ab2c3",
            [12, DrawnObject.COUNTER],
            [DEALT],
            [15],
            [],
            [],
            200,
            None,
            {
                "questions": [
                    Question(BlocksQuestionData(15, (15, ODD)), FreeResponse()),
                    Question(DrawQuestionData(DrawnObject.COUNTER, 12, EVEN), FreeResponse()),
                ],
                "answer_key": False,
                "title": "Odd and Even Numbers",
                "label": "Sheet A",
                "name_line": False,
                "black_and_white": False,
            },
            [(10, 18)],
            "odd_even-sheet-a.pdf",
        ),
        (
            # every type is ticked by default, a missing digit among them
            "/api/worksheets/odd_even.pdf?largest_number=18",
            [],
            [],
            [],
            [],
            [],
            422,
            refused(
                "largest_number: Find a missing ones digit needs a largest number of 19 or more. "
                "Raise it to 19, or untick Find a missing ones digit."
            ),
            None,
            [],
            None,
        ),
        (
            "/api/worksheets/odd_even.pdf?question_types=blocks&largest_number=9",
            [],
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
                        "msg": "Input should be greater than or equal to 10",
                        "ctx": {"ge": 10},
                    },
                ],
            },
            None,
            [],
            None,
        ),
        (
            "/api/worksheets/odd_even.pdf?largest_number=1000001",
            [],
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
                        "msg": "Input should be less than or equal to 1000000",
                        "ctx": {"le": 1000000},
                    },
                ],
            },
            None,
            [],
            None,
        ),
        (
            "/api/worksheets/odd_even.pdf?question_types=all",
            [],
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
                        "msg": "Input should be 'pair_up', 'in_pairs', 'draw', 'blocks', "
                        "'which_picture', 'row', 'statement', 'which_number', 'which_list', "
                        "'missing_digit' or 'story'",
                        "ctx": {
                            "expected": "'pair_up', 'in_pairs', 'draw', 'blocks', "
                            "'which_picture', 'row', 'statement', 'which_number', 'which_list', "
                            "'missing_digit' or 'story'"
                        },
                    },
                ],
            },
            None,
            [],
            None,
        ),
    ],
)
def test_odd_even_pdf(
    url: str,
    chosen: list[Any],
    sampled: list[list[Any]],
    drawn: list[int],
    randoms: list[float],
    ranged: list[int],
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    bounds: list[tuple[int, int]],
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A request receives the PDF for its options, or the error identifying the invalid option.

    - A rejected request is compared with Ninja's JSON error, and has no PDF headers.
    - A PDF is compared on its filename, its cache header, the bounds its numbers were drawn
      within, and the text the renderer draws for ``pdf_data``.
    """
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    drawn_within = randint_returns(monkeypatch, drawn)
    random_returns(monkeypatch, randoms)
    randrange_returns(monkeypatch, ranged)
    reverse_shuffle(monkeypatch)

    response = client.get(url)

    assert response.status_code == status
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if not expected_json else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json:
        assert response.json() == expected_json
    else:
        assert drawn_within == bounds
        assert pdf_text(response.content) == pdf_text(
            render_odd_even(
                questions=pdf_data["questions"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
                black_and_white=pdf_data["black_and_white"],
            )
        )
