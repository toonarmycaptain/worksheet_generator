"""
Tests for the quadrilaterals PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, and its
``pdf_text`` must equal that of the PDF the renderer makes from the questions listed in the
test case. With ``random`` scripted, an option that the endpoint drops or passes on incorrectly
changes the generated questions and fails that comparison. An invalid request must return 422
with the Django Ninja validation error and no PDF headers. The renderer itself is tested in
``test_quadrilaterals_worksheet``.

The PDF tests replace these functions, as ``test_generator`` in ``test_core/test_quadrilaterals``
describes:

- ``random.choice`` returns the last item: the form or best name used least that comes last,
  the last figure of a pool, a curved shape for a figure that isn't a quadrilateral, and a turn
  of 345 degrees, mirrored.
- ``random.shuffle`` reverses the list, and a multiple-choice question's correct option is last.
- ``random.sample`` takes the first items, and ``random.random`` always returns 0.99, so no
  quadrilateral has a dent.
- ``random.randrange`` returns the case's wordings.
- ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns the slots
  of a real case.
"""

from typing import Any

import pytest
from django.test import Client

from core.figures.attributes import FigureName
from core.figures.flat import (
    CurvedShape,
    DotGrid,
    Figure,
    LatticePolygon,
    Pose,
    ShownFigure,
)
from core.figures.shapes import CURVED_SHAPES, figures_named, resting_pose
from core.quadrilaterals.data import (
    BestNameQuestionData,
    DrawQuestionData,
    FindForm,
    FindQuestionData,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.data import REAL_CASE_SLOTS
from tests.helpers import (
    choose_last,
    conventional_slot_of_returns,
    pdf_text,
    random_always_returns,
    randrange_returns,
    refused,
    render_quadrilaterals,
    reverse_shuffle,
    sample_first,
)

SQUARE, RECTANGLE, RHOMBUS, QUADRILATERAL = (
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.QUADRILATERAL,
)
SQUARES = figures_named(SQUARE)
# the last quadrilateral none of the five names fit, without a dent
LAST_OTHER = next(
    each
    for each in reversed(figures_named(QUADRILATERAL))
    if not (isinstance(each, LatticePolygon) and each.dents)
)


def _shown(*figures: Figure | CurvedShape) -> tuple[ShownFigure, ...]:
    """Return ``figures`` turned 345 degrees and mirrored, the last pose."""
    return tuple(ShownFigure(each, Pose(345, True)) for each in figures)


@pytest.mark.parametrize(
    ("url", "drawn", "status", "expected_json", "pdf_data", "filename"),
    [
        (
            # the defaults, with 1 problem: it takes the first type, find, in the last form,
            # how many, with 8 quadrilaterals, the last count, a square and a rectangle twice
            "/api/worksheets/quadrilaterals.pdf?problems=1&sheet=1ab2c3",
            [2],
            200,
            None,
            {
                "questions": [
                    Question(
                        FindQuestionData(
                            _shown(
                                figures_named(RECTANGLE)[-2],
                                SQUARES[-2],
                                LAST_OTHER,
                                figures_named(FigureName.TRAPEZOID)[-1],
                                figures_named(FigureName.PARALLELOGRAM)[-1],
                                figures_named(RHOMBUS)[-1],
                                figures_named(RECTANGLE)[-1],
                                SQUARES[-1],
                            ),
                            FindForm.HOW_MANY,
                            (0, 1, 2, 3, 4, 5, 6, 7),
                            2,
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Quadrilaterals",
                "label": "Sheet A",
                "name_line": False,
            },
            "quadrilaterals-sheet-a.pdf",
        ),
        (
            # every option for multiple choice: a best name, standing, its wrong names the first
            # three others
            "/api/worksheets/quadrilaterals.pdf?question_types=best_name&turn_figures=false"
            "&multiple_choice=true&problems=1&answer_key=true&name_line=true&title=Shapes"
            "&label=Week+3&sheet=1ab2c3",
            [4],
            200,
            None,
            {
                "questions": [
                    Question(
                        BestNameQuestionData(
                            ShownFigure(LAST_OTHER, resting_pose(LAST_OTHER)), QUADRILATERAL, 4
                        ),
                        MultipleChoice((RHOMBUS, RECTANGLE, SQUARE, QUADRILATERAL), frozenset({3})),
                    )
                ],
                "slot_of": None,
                "answer_key": True,
                "word_list": True,
                "title": "Shapes",
                "label": "Week 3",
                "name_line": True,
            },
            "quadrilaterals-week-3.pdf",
        ),
        (
            # a written best name without the word list
            "/api/worksheets/quadrilaterals.pdf?question_types=best_name&word_list=false"
            "&problems=1&sheet=1ab2c3",
            [0],
            200,
            None,
            {
                "questions": [
                    Question(
                        BestNameQuestionData(_shown(LAST_OTHER)[0], QUADRILATERAL, 0),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": False,
                "title": "Quadrilaterals",
                "label": "Sheet A",
                "name_line": False,
            },
            "quadrilaterals-sheet-a.pdf",
        ),
        (
            # tiles: how many, with the count dealt first, 0, then a best name, square, dealt
            # first; shuffled in reverse; the simple pattern's slots
            "/api/worksheets/quadrilaterals.pdf?question_types=find&question_types=best_name"
            "&self_check_tiles=true&problems=2&sheet=1ab2c3",
            [5, 1],
            200,
            None,
            {
                "questions": [
                    Question(
                        BestNameQuestionData(_shown(SQUARES[-1])[0], SQUARE, 1), FreeResponse()
                    ),
                    Question(
                        FindQuestionData(_shown(*CURVED_SHAPES[-8:]), FindForm.HOW_MANY, (), 5),
                        FreeResponse(),
                    ),
                ],
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "word_list": True,
                "title": "Quadrilaterals",
                "label": "Sheet A",
                "name_line": False,
            },
            "quadrilaterals-sheet-a.pdf",
        ),
        (
            # a written drawing question, its wording the case's
            "/api/worksheets/quadrilaterals.pdf?question_types=draw&problems=1&sheet=1ab2c3",
            [2],
            200,
            None,
            {
                "questions": [
                    Question(
                        DrawQuestionData(
                            DotGrid(6, 6),
                            LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1))),
                            2,
                        ),
                        FreeResponse(),
                    )
                ],
                "slot_of": None,
                "answer_key": False,
                "word_list": True,
                "title": "Quadrilaterals",
                "label": "Sheet A",
                "name_line": False,
            },
            "quadrilaterals-sheet-a.pdf",
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=not_named&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Figures none of the names fit has no single answer for a tile. "
                "Tick another question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=not_named&question_types=all_named"
            "&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Figures none of the names fit and Set the names all fit have no "
                "single answer for a tile. Tick another question type, or untick Self-check tile "
                "answers."
            ),
            None,
            None,
        ),
        (
            # the six best names
            "/api/worksheets/quadrilaterals.pdf?question_types=best_name&question_types=not_named"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of question types. "
                "Lower problems to 6. Or tick Find the quadrilaterals."
            ),
            None,
            None,
        ),
        (
            # 0 to 8 quadrilaterals
            "/api/worksheets/quadrilaterals.pdf?question_types=find&self_check_tiles=true"
            "&problems=12",
            [],
            422,
            refused(
                "problems: at most 9 without repeated answers for that choice of question types. "
                "Lower problems to 9."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=draw&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Draw a quadrilateral has no single answer for a tile. Tick "
                "another question type, or untick Self-check tile answers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=draw&question_types=clues"
            "&self_check_tiles=true",
            [],
            422,
            refused(
                "question_types: Draw a quadrilateral and Riddles and statements have no single "
                "answer for a tile. Tick another question type, or untick Self-check tile "
                "answers."
            ),
            None,
            None,
        ),
        (
            # 2 or 3 quadrilaterals in a cut figure
            "/api/worksheets/quadrilaterals.pdf?question_types=cut&self_check_tiles=true"
            "&problems=12",
            [],
            422,
            refused(
                "problems: at most 2 without repeated answers for that choice of question types. "
                "Lower problems to 2. Or tick Find the quadrilaterals."
            ),
            None,
            None,
        ),
        (
            # draw has no tile answer, so only the cut figure's 2 counts
            "/api/worksheets/quadrilaterals.pdf?question_types=cut&question_types=draw"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 2 without repeated answers for that choice of question types. "
                "Lower problems to 2. Or tick Find the quadrilaterals."
            ),
            None,
            None,
        ),
        (
            # the 7 sets of groups
            "/api/worksheets/quadrilaterals.pdf?question_types=groups&self_check_tiles=true"
            "&problems=12",
            [],
            422,
            refused(
                "problems: at most 7 without repeated answers for that choice of question types. "
                "Lower problems to 7. Or tick Find the quadrilaterals."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=cut&question_types=groups"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 9 without repeated answers for that choice of question types. "
                "Lower problems to 9. Or tick Find the quadrilaterals."
            ),
            None,
            None,
        ),
        (
            # a cut figure's counts are among find's 0 to 8
            "/api/worksheets/quadrilaterals.pdf?question_types=find&question_types=cut"
            "&self_check_tiles=true&problems=12",
            [],
            422,
            refused(
                "problems: at most 9 without repeated answers for that choice of question types. "
                "Lower problems to 9."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?multiple_choice=true&self_check_tiles=true",
            [],
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/quadrilaterals.pdf?question_types=circles",
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        # the list's first entry
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'find', 'best_name', 'group_name', 'not_named', "
                        "'all_named', 'cut', 'groups', 'draw' or 'clues'",
                        "ctx": {
                            "expected": "'find', 'best_name', 'group_name', 'not_named', "
                            "'all_named', 'cut', 'groups', 'draw' or 'clues'"
                        },
                    },
                ],
            },
            None,
            None,
        ),
    ],
)
def test_quadrilaterals_pdf(
    url: str,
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
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randrange_returns(monkeypatch, drawn)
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
            render_quadrilaterals(
                questions=pdf_data["questions"],
                slot_of=pdf_data["slot_of"],
                answer_key=pdf_data["answer_key"],
                title=pdf_data["title"],
                label=pdf_data["label"],
                name_line=pdf_data["name_line"],
                word_list=pdf_data["word_list"],
            )
        )
