"""
Tests for the equivalent fractions PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions and fails that comparison. An invalid request must return 422
with the Django Ninja validation error and no PDF headers. The renderer itself is tested in
``test_equivalent_fractions_worksheet``.

The PDF tests use the names in ``tests.data``, standing in for the bank, and replace these
functions, as ``test_generator`` in ``test_core/test_equivalent_fractions`` describes:

- ``random.choice`` returns the last item: the last representation that shows a pair, the
  largest value and its last pair, the second fraction first, and the last style.
- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked,
  and a multiple-choice question's correct option is last.
- ``random.sample`` takes the first items, and ``random.random`` always returns 0.99, so no
  "one time in n" happens.
- ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns the slots
  of a real case.
"""

from typing import Any

import pytest
from django.test import Client

from core.equivalent_fractions.data import FindForm, FindQuestionData, ShowForm, ShowQuestionData
from core.fraction_models.area_models import AreaModel, FractionWall, Strip, equal_sizes
from core.fraction_models.number_lines import FractionLine
from core.question import FreeResponse, MultipleChoice, Question
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.data import NAMES, REAL_CASE_SLOTS
from tests.helpers import (
    choose_last,
    conventional_slot_of_returns,
    pdf_text,
    random_always_returns,
    refused,
    render_equivalent_fractions,
    reverse_shuffle,
    sample_first,
)

STACKED, SLASH, SLANTED = FractionStyle


def _f(numerator: int, denominator: int, style: FractionStyle) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


def _strip(parts: int, shaded: int) -> AreaModel:
    """Return a strip of ``parts`` equal parts, the first ``shaded`` of them shaded."""
    return AreaModel(Strip(equal_sizes(parts)), frozenset(range(shaded)))


@pytest.mark.parametrize(
    ("url", "status", "expected_json", "pdf_data", "filename"),
    [
        (
            # the defaults, with 1 problem: it takes the first ticked type, show, on a number
            # line, the last representation that shows a pair, and the largest value's pair, 6/8
            # and 3/4, in the last style; the line is to divide any other way, 9/12 the other
            # way up to 12 parts
            "/api/worksheets/equivalent_fractions.pdf?problems=1&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        ShowQuestionData(
                            _f(6, 8, SLANTED),
                            None,
                            ShowForm.OPEN,
                            FractionLine(1),
                            None,
                            (_f(9, 12, SLANTED),),
                            _f(3, 4, SLANTED),
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "black_and_white": False,
                "title": "Equivalent Fractions",
                "label": "Sheet A",
                "name_line": False,
            },
            "equivalent_fractions-sheet-a.pdf",
        ),
        (
            # every option for multiple choice: which fraction is equivalent to 6/8, with an
            # unlabelled chart of fourths and eighths; 3/4 right, last, in grey
            "/api/worksheets/equivalent_fractions.pdf?question_types=find&representations=wall"
            "&denominators=4,8&fraction_styles=slash&multiple_choice=true&problems=1"
            "&answer_key=true&black_and_white=true&name_line=true&title=Equivalent&label=Week+3"
            "&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        FindQuestionData(
                            _f(6, 8, SLASH),
                            FindForm.WHICH,
                            True,
                            (),
                            (),
                            FractionWall((1, 4, 8), False),
                            (_f(3, 4, SLASH),),
                        ),
                        MultipleChoice(
                            (_f(2, 4, SLASH), _f(5, 8, SLASH), _f(1, 4, SLASH), _f(3, 4, SLASH)),
                            frozenset({3}),
                        ),
                    )
                ],
                "slot_of": None,
                "answer_key": True,
                "black_and_white": True,
                "title": "Equivalent",
                "label": "Week 3",
                "name_line": True,
            },
            "equivalent_fractions-week-3.pdf",
        ),
        (
            # tiles: 2/4 and 1/2 found from each other on strips, and 4/4 shown as 2 of 2; the
            # simple pattern's slots
            "/api/worksheets/equivalent_fractions.pdf?question_types=show&question_types=find"
            "&representations=strip&denominators=2,4&self_check_tiles=true&problems=3"
            "&sheet=1ab2c3",
            200,
            None,
            {
                "questions": [
                    Question(
                        FindQuestionData(
                            _f(2, 4, SLANTED),
                            FindForm.BOX,
                            True,
                            (),
                            (_strip(4, 2), _strip(2, 0)),
                            None,
                            (_f(1, 2, SLANTED),),
                        ),
                        FreeResponse(),
                    ),
                    Question(
                        FindQuestionData(
                            _f(1, 2, SLANTED),
                            FindForm.BOX,
                            True,
                            (),
                            (_strip(2, 1), _strip(4, 0)),
                            None,
                            (_f(2, 4, SLANTED),),
                        ),
                        FreeResponse(),
                    ),
                    Question(
                        ShowQuestionData(
                            _f(4, 4, SLANTED),
                            None,
                            ShowForm.CHOOSE,
                            None,
                            _strip(2, 2),
                            (),
                            _f(2, 2, SLANTED),
                        ),
                        FreeResponse(),
                    ),
                ],
                "slot_of": REAL_CASE_SLOTS[:3],
                "answer_key": False,
                "black_and_white": False,
                "title": "Equivalent Fractions",
                "label": "Sheet A",
                "name_line": False,
            },
            "equivalent_fractions-sheet-a.pdf",
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?denominators=2-",
            422,
            refused('denominators: "2-" isn\'t a number or a range such as 2-12'),
            None,
            None,
        ),
        (
            # halves and thirds make no pair
            "/api/worksheets/equivalent_fractions.pdf?denominators=2,3",
            422,
            refused(
                "denominators: equivalent fractions need two denominators that share a factor, "
                "such as 2 and 4 (1/2 = 2/4) or 4 and 6 (2/4 = 3/6). Add one to Denominators."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=models&question_types=explain"
            "&self_check_tiles=true",
            422,
            refused(
                "question_types: Find two equivalent models and Explain equivalence have no single "
                "answer for a tile. Tick another question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=explain&self_check_tiles=true",
            422,
            refused(
                "question_types: Explain equivalence has no single answer for a tile. Tick "
                "another question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            # ninths and twelfths make lines too many parts for the answer bank, though not for
            # a written sheet
            "/api/worksheets/equivalent_fractions.pdf?question_types=show&representations=line"
            "&denominators=9,12&self_check_tiles=true",
            422,
            refused(
                "question_types: Show an equivalent fraction on a tiles sheet needs a picture "
                "small enough for the answer bank: Strips, Grids, Circles, Other shapes or Groups "
                "of objects with a denominator up to 12, or Number lines with one up to 8, that "
                "can show two of the denominators with equivalent fractions. Change them, untick "
                "Self-check tile answers, or untick Show an equivalent fraction."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=two&representations=none",
            422,
            refused(
                "question_types: Two fractions for one picture needs Strips, Grids, Circles, Other "
                "shapes, Groups of objects or Number lines ticked, that can show two of the "
                "denominators with equivalent fractions. Change the representations or "
                "denominators, or untick Two fractions for one picture."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=models&representations=wall",
            422,
            refused(
                "question_types: Find two equivalent models needs Strips, Grids, Circles, Other "
                "shapes, Number lines or No picture ticked, that can show two of the denominators "
                "with equivalent fractions. Change the representations or denominators, or untick "
                "Find two equivalent models."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=find&representations=group",
            422,
            refused(
                "question_types: Find an equivalent fraction needs Strips, Grids, Circles, Other "
                "shapes, Number lines, Fraction strip charts or No picture ticked, that can show "
                "two of the denominators with equivalent fractions. Change the representations or "
                "denominators, or untick Find an equivalent fraction."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=explain&representations=none",
            422,
            refused(
                "question_types: Explain equivalence needs Strips, Grids, Circles, Other shapes or "
                "Number lines ticked, that can show two of the denominators with equivalent "
                "fractions. Change the representations or denominators, or untick Explain "
                "equivalence."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?self_check_tiles=true&multiple_choice=true",
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?self_check_tiles=true&problems=13",
            422,
            refused("problems: self-check tiles has 12 tiles, so at most 12"),
            None,
            None,
        ),
        (
            # halves and fourths: 1/2, 2/4, 2/2 and 4/4
            "/api/worksheets/equivalent_fractions.pdf?question_types=find&representations=strip"
            "&denominators=2,4&self_check_tiles=true&problems=12",
            422,
            refused(
                "problems: at most 4 without repeated answers for that choice of question types, "
                "representations and denominators. Lower problems to 4."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/equivalent_fractions.pdf?question_types=shade",
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'show', 'models', 'find', 'two' or 'explain'",
                        "ctx": {"expected": "'show', 'models', 'find', 'two' or 'explain'"},
                    },
                ],
            },
            None,
            None,
        ),
    ],
)
def test_equivalent_fractions_pdf(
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
    monkeypatch.setattr("core.equivalent_fractions.generator.NAMES", NAMES)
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
            render_equivalent_fractions(
                questions=pdf_data["questions"],
                slot_of=pdf_data["slot_of"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
                black_and_white=pdf_data["black_and_white"],
            )
        )
