"""
Tests for the multi-step equations PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, call the
generator with the settings its options describe, and draw the questions the generator returns:
its ``pdf_text`` must equal that of the PDF the renderer makes from them. An invalid request
must return 422 with the Django Ninja validation error and no PDF headers. The renderer itself
is tested in ``test_word_problem_equations_worksheet``, and the generator in
``test_core/test_word_problem_equations``.

The generator draws many random numbers for each story, so instead of scripting them, the
endpoint's generator is replaced: it records what it's called with, and returns the case's
questions. ``conventional_slot_of``, which gives the slots of the simple tile pattern, returns
the slots of a real case. ``FEWEST_STORIES``, the number of stories a question type needs, is
replaced in the rows that refuse for too few stories.
"""

from typing import Any

import pytest
from django.test import Client

from core.arithmetic_expressions.data import GroupSymbols
from core.arithmetic_expressions.representation import parse
from core.question import FreeResponse, Question
from core.word_problem_equations.data import (
    NumberKind,
    QuestionType,
    ResultExpressionQuestionData,
    SheetSettings,
    VariablePlace,
    WordedStory,
    WordProblemEquationsQuestion,
)
from tests.data import (
    EQUATION_CHOICE,
    REAL_CASE_SLOTS,
    STORY_VALUE_DATA,
    VALUE_CHOICE,
    VALUE_DATA,
)
from tests.helpers import (
    conventional_slot_of_returns,
    pdf_text,
    refused,
    render_word_problem_equations,
)

EVERY_TYPE = list(QuestionType)
RESULT_DATA = ResultExpressionQuestionData(
    WordedStory(
        "A store had 3 cases of lightbulbs with 8 lightbulbs in each case. The store sold 2 "
        "lightbulbs in the morning and 7 in the afternoon.",
        None,
        "c",
        "the number of lightbulbs still in the cases",
        "there are 15 lightbulbs still in the cases",
        False,
    ),
    True,
    parse("3 * 8 - (2 + 7)"),
)


@pytest.mark.parametrize(
    (
        "url",
        "fewest_stories",
        "returned",
        "expected_call",
        "status",
        "expected_json",
        "pdf_data",
        "filename",
    ),
    [
        (
            "/api/worksheets/word_problem_equations.pdf?problems=1&sheet=1ab2c3",
            None,
            [Question(VALUE_DATA, FreeResponse())],
            (1, EVERY_TYPE, SheetSettings(), False, False),
            200,
            None,
            {"slot_of": None, "answer_key": False, "title": "Equations for Multi-Step Problems"},
            "word_problem_equations-sheet-a.pdf",
        ),
        (
            # every option for multiple choice
            ""
            "/api/worksheets/word_problem_equations.pdf?question_types=equation&question_types=value"
            "&group_symbols=mixed&numbers=whole&variable_places=inside&operations=3"
            "&largest_number=500&multiple_choice=true&problems=2&answer_key=true&name_line=true"
            "&title=Equations&label=Week+3&sheet=1ab2c3",
            None,
            [EQUATION_CHOICE, VALUE_CHOICE],
            (
                2,
                [QuestionType.EQUATION, QuestionType.VALUE],
                SheetSettings(
                    operations=(3,),
                    variable_places=(VariablePlace.INSIDE,),
                    numbers=(NumberKind.WHOLE,),
                    symbols=GroupSymbols.MIXED,
                    largest_number=500,
                ),
                True,
                False,
            ),
            200,
            None,
            {"slot_of": None, "answer_key": True, "title": "Equations", "label": "Week 3"},
            "word_problem_equations-week-3.pdf",
        ),
        (
            # tiles: the simple pattern's slots
            ""
            "/api/worksheets/word_problem_equations.pdf?question_types=value&question_types=story_value&self_check_tiles=true"
            "&problems=2&sheet=1ab2c3",
            None,
            [Question(VALUE_DATA, FreeResponse()), Question(STORY_VALUE_DATA, FreeResponse())],
            (2, [QuestionType.VALUE, QuestionType.STORY_VALUE], SheetSettings(), False, True),
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Equations for Multi-Step Problems",
            },
            "word_problem_equations-sheet-a.pdf",
        ),
        (
            # money only, with every number of operations: enough stories for the result type
            ""
            "/api/worksheets/word_problem_equations.pdf?numbers=cents&question_types=result_expression&operations=2&operations=3"
            "&operations=4&problems=1&sheet=1ab2c3",
            None,
            [Question(RESULT_DATA, FreeResponse())],
            (
                1,
                [QuestionType.RESULT_EXPRESSION],
                SheetSettings(numbers=(NumberKind.CENTS,)),
                False,
                False,
            ),
            200,
            None,
            {"slot_of": None, "answer_key": False, "title": "Equations for Multi-Step Problems"},
            "word_problem_equations-sheet-a.pdf",
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?self_check_tiles=true&multiple_choice=true&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?self_check_tiles=true"
            "&question_types=value&question_types=equation&question_types=result_expression"
            "&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused(
                "question_types: Equation for a story and Expression for a story's result can't "
                "be asked "
                "with self-check tiles"
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?self_check_tiles=true&question_types=value&problems=13&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused("problems: self-check tiles has 12 tiles, so at most 12"),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?numbers=cents&question_types=equation&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused("numbers: Equation for a story uses whole numbers only. Tick Whole numbers."),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?numbers=cents"
            "&question_types=equation&question_types=value&question_types=story_value"
            "&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused(
                "numbers: Equation for a story and Value of the unknown in an equation use whole "
                "numbers "
                "only. Tick Whole numbers."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?numbers=cents"
            "&question_types=result_expression&operations=2&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused(
                "question_types: too few stories fit these ticks for Expression for a story's "
                "result. "
                "Tick Whole numbers or another number of operations."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?question_types=story_value"
            "&numbers=cents&operations=2&variable_places=alone&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            refused(
                "question_types: too few stories fit these ticks for Value of the unknown, with "
                "its story. "
                "Tick Whole numbers, another number of operations or another place for the "
                "variable."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?question_types=result_expression"
            "&operations=4&variable_places=inside&largest_number=50&sheet=1ab2c3",
            6,
            [],
            None,
            422,
            refused(
                "largest_number: too few stories fit 50 for Expression for a story's result. "
                "Raise it "
                "to 53."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?question_types=result_expression"
            "&operations=4&variable_places=inside&largest_number=50&sheet=1ab2c3",
            8,
            [],
            None,
            422,
            refused(
                "question_types: too few stories fit these ticks for Expression for a story's "
                "result. "
                "Tick another number of operations."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?largest_number=49&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be greater than or equal to 50",
                        "ctx": {"ge": 50},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?largest_number=10000000&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be less than or equal to 9999999",
                        "ctx": {"le": 9999999},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?variable_places=nowhere&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "variable_places", 0],
                        "msg": "Input should be 'alone' or 'inside'",
                        "ctx": {"expected": "'alone' or 'inside'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/word_problem_equations.pdf?operations=5&sheet=1ab2c3",
            None,
            [],
            None,
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "operations", 0],
                        "msg": "Input should be '2', '3' or '4'",
                        "ctx": {"expected": "'2', '3' or '4'"},
                    }
                ]
            },
            None,
            None,
        ),
    ],
)
def test_word_problem_equations_pdf(
    url: str,
    fewest_stories: int | None,
    returned: list[WordProblemEquationsQuestion],
    expected_call: tuple[int, list[QuestionType], SheetSettings, bool, bool] | None,
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The endpoint calls the generator with the request's options and returns the PDF of what it
    makes, or refuses invalid options before drawing anything.
    """
    calls: list[tuple[int, list[QuestionType], SheetSettings, bool, bool]] = []

    def generate(
        count: int,
        question_types: list[QuestionType],
        settings: SheetSettings,
        *,
        multiple_choice: bool,
        distinct_answers: bool,
    ) -> list[WordProblemEquationsQuestion]:
        calls.append((count, question_types, settings, multiple_choice, distinct_answers))
        return returned

    monkeypatch.setattr(
        "worksheets.registry.word_problem_equations.generate_word_problem_equation_questions",
        generate,
    )
    if fewest_stories is not None:
        monkeypatch.setattr(
            "worksheets.registry.word_problem_equations.FEWEST_STORIES", fewest_stories
        )
    conventional_slot_of_returns(monkeypatch, REAL_CASE_SLOTS)

    response = client.get(url)

    assert response.status_code == status
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if filename else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json is not None:
        assert (response.json(), calls) == (expected_json, [])
    else:
        assert pdf_data is not None
        expected_pdf = render_word_problem_equations(
            returned,
            pdf_data["slot_of"],
            pdf_data["answer_key"],
            pdf_data["title"],
            pdf_data.get("label", "Sheet A"),
            name_line="label" in pdf_data,
        )
        assert (pdf_text(response.content), calls) == (pdf_text(expected_pdf), [expected_call])
