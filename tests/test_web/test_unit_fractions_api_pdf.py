"""
Tests for the unit fractions PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions and fails that comparison. An invalid request must return 422
with the Django Ninja validation error and no PDF headers. The renderer itself is tested in
``test_unit_fractions_worksheet``.

The PDF tests use the names in ``tests.data``, standing in for the bank, and replace these
functions, as ``test_generator`` in ``test_core/test_unit_fractions`` describes:

- ``random.choice`` returns the last item: the last form, figure and style, and the largest
  denominator least used.
- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked,
  and a multiple-choice question's correct option is last.
- ``random.sample`` takes the first items, and ``random.random`` always returns 0.99, so no
  "one time in n" happens.
- ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns the slots
  of a real case.
"""

from fractions import Fraction
from typing import Any

import pytest
from django.test import Client

from core.fraction_models.area_models import AreaModel, Strip
from core.question import FreeResponse, MultipleChoice, Question
from core.unit_fractions.data import OnePartForm, OnePartQuestionData
from core.unit_fractions.figures import FigureKind, uncut
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.data import NAMES, REAL_CASE_SLOTS
from tests.helpers import (
    choose_last,
    conventional_slot_of_returns,
    pdf_text,
    random_always_returns,
    refused,
    render_unit_fractions,
    reverse_shuffle,
    sample_first,
)

STACKED, SLASH, SLANTED = FractionStyle


def _f(numerator: int, denominator: int, style: FractionStyle) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


def _strip(parts: int) -> AreaModel:
    """Return a strip of ``parts`` equal parts, none shaded."""
    return AreaModel(Strip((Fraction(1, parts),) * parts))


@pytest.mark.parametrize(
    ("url", "status", "expected_json", "pdf_data", "filename"),
    [
        (
            # the defaults, with 1 problem: it takes the first ticked type, one part, in the
            # last form, divide; eighths, the largest denominator, of a circle, the last figure
            # that can be halved into them; in the last style
            "/api/worksheets/unit_fractions.pdf?problems=1&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        OnePartQuestionData(
                            AreaModel(uncut(FigureKind.CIRCLE)),
                            OnePartForm.DIVIDE,
                            _f(1, 8, SLANTED),
                            ("8 parts, from the centre",),
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "black_and_white": False,
                "title": "Unit Fractions",
                "label": "Sheet A",
                "name_line": False,
            },
            "unit_fractions-sheet-a.pdf",
        ),
        (
            # every option for multiple choice: one part of a strip of fourths, told, its wrong
            # choices the rest, one part more and flipped; in grey
            "/api/worksheets/unit_fractions.pdf?question_types=one_part&representations=strip"
            "&denominators=4&fraction_styles=slash&multiple_choice=true&problems=1"
            "&answer_key=true&black_and_white=true&name_line=true&title=Units&label=Week+3"
            "&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        OnePartQuestionData(_strip(4), OnePartForm.TOLD, _f(1, 4, SLASH)),
                        MultipleChoice(
                            (_f(3, 4, SLASH), _f(1, 5, SLASH), _f(4, 1, SLASH), _f(1, 4, SLASH)),
                            frozenset({3}),
                        ),
                    )
                ],
                "slot_of": None,
                "answer_key": True,
                "black_and_white": True,
                "title": "Units",
                "label": "Week 3",
                "name_line": True,
            },
            "unit_fractions-week-3.pdf",
        ),
        (
            # tiles: one part of strips of halves, then thirds, told; the simple pattern's slots
            "/api/worksheets/unit_fractions.pdf?question_types=one_part&representations=strip"
            "&denominators=2,3&self_check_tiles=true&problems=2&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        OnePartQuestionData(_strip(2), OnePartForm.TOLD, _f(1, 2, SLANTED)),
                        FreeResponse(),
                    ),
                    Question(
                        OnePartQuestionData(_strip(3), OnePartForm.TOLD, _f(1, 3, SLANTED)),
                        FreeResponse(),
                    ),
                ],
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "black_and_white": False,
                "title": "Unit Fractions",
                "label": "Sheet A",
                "name_line": False,
            },
            "unit_fractions-sheet-a.pdf",
        ),
        (
            "/api/worksheets/unit_fractions.pdf?question_types=equal_shares&representations=group",
            422,
            refused(
                "question_types: Equal shares of shapes needs Grids, Strips, Circles or Other "
                "shapes ticked (squares and rectangles, circles, triangles and hexagons), and a "
                "denominator from 2 to 8 that one of them can be cut into. Change them, or untick "
                "Equal shares of shapes."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/unit_fractions.pdf?question_types=claim&self_check_tiles=true",
            422,
            refused(
                "question_types: Check a claim has no single answer for a tile. Tick another "
                "question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/unit_fractions.pdf?question_types=sum&representations=strip"
            "&self_check_tiles=true",
            422,
            refused(
                "question_types: Sums of unit fractions on a tiles sheet needs No picture ticked "
                "and a denominator up to 12: its answer is the fraction a sum, written alone or in "
                "a story, makes. Tick No picture, untick Self-check tile answers, or untick Sums "
                "of unit fractions."
            ),
            None,
            None,
        ),
        (
            # halves and thirds: 1/2 and 1/3
            "/api/worksheets/unit_fractions.pdf?question_types=one_part&representations=strip"
            "&denominators=2,3&self_check_tiles=true&problems=12",
            422,
            refused(
                "problems: at most 2 without repeated answers for that choice of question types, "
                "representations and denominators. Lower problems to 2."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/unit_fractions.pdf?multiple_choice=true&self_check_tiles=true",
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/unit_fractions.pdf?denominators=1",
            422,
            refused("denominators: 1 is out of range: denominators go from 2 to 1,000"),
            None,
            None,
        ),
        (
            "/api/worksheets/unit_fractions.pdf?question_types=halves",
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'one_part', 'claim', 'statement', 'sum' or "
                        "'equal_shares'",
                        "ctx": {
                            "expected": "'one_part', 'claim', 'statement', 'sum' or 'equal_shares'"
                        },
                    },
                ],
            },
            None,
            None,
        ),
    ],
)
def test_unit_fractions_pdf(
    url: str,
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
    monkeypatch.setattr("core.unit_fractions.generator.NAMES", NAMES)
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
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
            render_unit_fractions(
                questions=pdf_data["questions"],
                slot_of=pdf_data["slot_of"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
                black_and_white=pdf_data["black_and_white"],
            )
        )
