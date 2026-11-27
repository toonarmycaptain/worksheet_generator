"""
Tests for the place-value question generator.

Numbers are drawn from the requested range, each question's forms come from those offered and
never match, and a multiple-choice question's wrong answers come from the same range.
``random`` is scripted in most tests, so each case lists the question that must be produced;
the no-repeats test uses real random draws.
"""

import random
from collections.abc import Sequence
from typing import Any

import pytest

from core.placevalue.data import PlaceValueForm, PlaceValueQuestionData
from core.placevalue.generator import (
    generate_place_value_question,
    generate_place_value_questions,
)
from core.placevalue.representation import WRITTEN_FORMS
from core.question import FreeResponse, MultipleChoice
from tests.data import EXPANDED, EXPANDED_NOTATION, STANDARD, UNIT, WORD
from tests.helpers import (
    marked_last,
    randint_returns,
    randint_returns_low,
    random_always_returns,
    reverse_shuffle,
    sample_first,
)


@pytest.mark.parametrize(
    ("given", "asked", "expected", "chosen_from"),
    [
        # one form each: each is picked from itself
        (
            [STANDARD],
            [EXPANDED],
            PlaceValueQuestionData(35043, STANDARD, EXPANDED),
            [[STANDARD], [EXPANDED]],
        ),
        ([WORD], [STANDARD], PlaceValueQuestionData(35043, WORD, STANDARD), [[WORD], [STANDARD]]),
        # one mixed: picked from the forms other than the fixed one
        (
            [STANDARD],
            WRITTEN_FORMS,
            PlaceValueQuestionData(35043, STANDARD, EXPANDED),
            [[STANDARD], [EXPANDED, UNIT, EXPANDED_NOTATION, WORD]],
        ),
        (
            [WORD],
            WRITTEN_FORMS,
            PlaceValueQuestionData(35043, WORD, STANDARD),
            [[WORD], [STANDARD, EXPANDED, UNIT, EXPANDED_NOTATION]],
        ),
        (
            WRITTEN_FORMS,
            [STANDARD],
            PlaceValueQuestionData(35043, EXPANDED, STANDARD),
            [[EXPANDED, UNIT, EXPANDED_NOTATION, WORD], [STANDARD]],
        ),
        (
            WRITTEN_FORMS,
            [UNIT],
            PlaceValueQuestionData(35043, STANDARD, UNIT),
            [[STANDARD, EXPANDED, EXPANDED_NOTATION, WORD], [UNIT]],
        ),
        # both mixed: the shown form from all five, then the asked form from the other four
        (
            WRITTEN_FORMS,
            WRITTEN_FORMS,
            PlaceValueQuestionData(35043, STANDARD, EXPANDED),
            [
                [STANDARD, EXPANDED, UNIT, EXPANDED_NOTATION, WORD],
                [EXPANDED, UNIT, EXPANDED_NOTATION, WORD],
            ],
        ),
        # some of the forms: the shown form from those that leave another to ask for, in the
        # order given
        (
            [EXPANDED, STANDARD],
            [EXPANDED],
            PlaceValueQuestionData(35043, STANDARD, EXPANDED),
            [[STANDARD], [EXPANDED]],
        ),
        (
            [STANDARD, EXPANDED],
            [EXPANDED, UNIT],
            PlaceValueQuestionData(35043, STANDARD, EXPANDED),
            [[STANDARD, EXPANDED], [EXPANDED, UNIT]],
        ),
        (
            [EXPANDED, UNIT],
            [EXPANDED, UNIT],
            PlaceValueQuestionData(35043, EXPANDED, UNIT),
            [[EXPANDED, UNIT], [UNIT]],
        ),
        (
            [UNIT, WORD, EXPANDED],
            [STANDARD, UNIT],
            PlaceValueQuestionData(35043, UNIT, STANDARD),
            [[UNIT, WORD, EXPANDED], [STANDARD]],
        ),
    ],
)
def test_a_mixed_form_is_picked_from_the_forms_other_than_the_other_one(
    given: Sequence[PlaceValueForm],
    asked: Sequence[PlaceValueForm],
    expected: PlaceValueQuestionData,
    chosen_from: list[list[PlaceValueForm]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The shown form is chosen from the given forms that leave a different one to ask for, then
    the asked form from the asked forms other than the shown one.

    ``random.choice`` takes the first form offered, so only leaving the shown form out of the
    offer keeps a question from asking for the form it shows.
    """
    offered: list[list[PlaceValueForm]] = []

    def first(population: Sequence[Any]) -> Any:
        offered.append(list(population))
        return population[0]

    randint_returns(monkeypatch, [35043])
    monkeypatch.setattr(random, "choice", first)

    assert generate_place_value_question(given, asked).data == expected
    assert offered == chosen_from


@pytest.mark.parametrize(
    ("wrong_answer_count", "low", "high", "drawn", "expected"),
    [
        # written: free response, with no options
        (
            0,
            1000,
            99_999,
            35043,
            (PlaceValueQuestionData(35043, STANDARD, EXPANDED), FreeResponse()),
        ),
        # sample takes the bottom of the range, and shuffle reverses the options
        (
            3,
            1000,
            99_999,
            35043,
            (
                PlaceValueQuestionData(35043, STANDARD, EXPANDED),
                MultipleChoice((1002, 1001, 1000, 35043), frozenset({3})),
            ),
        ),
        # the correct answer is left out of the wrong answers
        (
            3,
            10,
            13,
            10,
            (
                PlaceValueQuestionData(10, STANDARD, EXPANDED),
                MultipleChoice((13, 12, 11, 10), frozenset({3})),
            ),
        ),
        (
            3,
            10,
            13,
            12,
            (
                PlaceValueQuestionData(12, STANDARD, EXPANDED),
                MultipleChoice((13, 11, 10, 12), frozenset({3})),
            ),
        ),
    ],
)
def test_wrong_answers_come_from_the_range(
    wrong_answer_count: int,
    low: int,
    high: int,
    drawn: int,
    expected: tuple[PlaceValueQuestionData, FreeResponse | MultipleChoice[int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each case is the complete question: its data and its response, with no "None of these".
    """
    randint_returns(monkeypatch, [drawn])
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    question = generate_place_value_question(
        [STANDARD], [EXPANDED], low=low, high=high, wrong_answer_count=wrong_answer_count
    )

    assert (question.data, question.response) == expected


@pytest.mark.parametrize(
    ("limits", "expected"),
    [
        ({}, [(1000, 99_999)]),  # 4 and 5 digits by default
        ({"low": 10, "high": 500}, [(10, 500)]),
        ({"low": 1, "high": 999_999}, [(1, 999_999)]),
    ],
)
def test_the_number_is_drawn_from_low_to_high(
    limits: dict[str, int], expected: list[tuple[int, int]], monkeypatch: pytest.MonkeyPatch
) -> None:
    bounds = randint_returns_low(monkeypatch)
    generate_place_value_question([STANDARD], [EXPANDED], **limits)
    assert bounds == expected


@pytest.mark.parametrize(
    ("given", "asked", "low", "high", "message"),
    [
        # no form to show or to ask for
        ([], [EXPANDED], 1000, 99_999, "A question needs a form to show and a form to ask for."),
        ([STANDARD], [], 1000, 99_999, "A question needs a form to show and a form to ask for."),
        # a fixed form asked for in the form it is shown
        ([STANDARD], [STANDARD], 1000, 99_999, "A question cannot ask for the form it shows."),
        ([EXPANDED], [EXPANDED], 1000, 99_999, "A question cannot ask for the form it shows."),
        ([UNIT], [UNIT], 1000, 99_999, "A question cannot ask for the form it shows."),
        (
            [EXPANDED_NOTATION],
            [EXPANDED_NOTATION],
            1000,
            99_999,
            "A question cannot ask for the form it shows.",
        ),
        ([WORD], [WORD], 1000, 99_999, "A question cannot ask for the form it shows."),
        # one form however many times it is listed
        ([UNIT, UNIT], [UNIT], 1000, 99_999, "A question cannot ask for the form it shows."),
        # 0 has no place-value forms
        (
            [STANDARD],
            [EXPANDED],
            0,
            100,
            "The numbers must be from 1 to 999,999, with low no more than high, not 0 to 100.",
        ),
        # past the hundred thousands
        (
            [STANDARD],
            [EXPANDED],
            1,
            1_000_000,
            "The numbers must be from 1 to 999,999, with low no more than high, "
            "not 1 to 1,000,000.",
        ),
        # low above high
        (
            [STANDARD],
            [EXPANDED],
            500,
            10,
            "The numbers must be from 1 to 999,999, with low no more than high, not 500 to 10.",
        ),
    ],
)
def test_place_value_question_errors(
    given: Sequence[PlaceValueForm],
    asked: Sequence[PlaceValueForm],
    low: int,
    high: int,
    message: str,
) -> None:
    """
    No form to show or ask for, only the form shown to ask for, or a range the forms cannot
    write raises ``ValueError``.

    The forms represent 1 to 999,999, and the check is made before any draw.
    """
    with pytest.raises(ValueError) as error:
        generate_place_value_question(given, asked, low=low, high=high)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("count", "given", "asked", "low", "high", "message"),
    [
        # no form to show or to ask for
        (
            1,
            [],
            [EXPANDED],
            1000,
            99_999,
            "A question needs a form to show and a form to ask for.",
        ),
        (
            1,
            [STANDARD],
            [],
            1000,
            99_999,
            "A question needs a form to show and a form to ask for.",
        ),
        # a fixed form asked for in the form it is shown
        (1, [STANDARD], [STANDARD], 1000, 99_999, "A question cannot ask for the form it shows."),
        (1, [EXPANDED], [EXPANDED], 1000, 99_999, "A question cannot ask for the form it shows."),
        (1, [UNIT], [UNIT], 1000, 99_999, "A question cannot ask for the form it shows."),
        (
            1,
            [EXPANDED_NOTATION],
            [EXPANDED_NOTATION],
            1000,
            99_999,
            "A question cannot ask for the form it shows.",
        ),
        (1, [WORD], [WORD], 1000, 99_999, "A question cannot ask for the form it shows."),
        # one form however many times it is listed
        (1, [UNIT, UNIT], [UNIT], 1000, 99_999, "A question cannot ask for the form it shows."),
        # 0 has no place-value forms
        (
            1,
            [STANDARD],
            [EXPANDED],
            0,
            100,
            "The numbers must be from 1 to 999,999, with low no more than high, not 0 to 100.",
        ),
        # past the hundred thousands
        (
            1,
            [STANDARD],
            [EXPANDED],
            1,
            1_000_000,
            "The numbers must be from 1 to 999,999, with low no more than high, "
            "not 1 to 1,000,000.",
        ),
        # low above high
        (
            1,
            [STANDARD],
            [EXPANDED],
            500,
            10,
            "The numbers must be from 1 to 999,999, with low no more than high, not 500 to 10.",
        ),
        # more questions than numbers in the range
        (
            6,
            [STANDARD],
            [EXPANDED],
            1,
            5,
            "Cannot make 6 questions with different numbers: only 5 possible.",
        ),
    ],
)
def test_place_value_sheet_errors(
    count: int,
    given: Sequence[PlaceValueForm],
    asked: Sequence[PlaceValueForm],
    low: int,
    high: int,
    message: str,
) -> None:
    """
    A sheet raises ``ValueError`` as a question does, and when its range has too few numbers.

    The numbers are drawn without replacement, so a range of 5 numbers makes at most 5 questions.
    """
    with pytest.raises(ValueError) as error:
        generate_place_value_questions(count, given, asked, low=low, high=high)
    assert str(error.value) == message


def test_a_sheet_s_numbers_are_drawn_together_so_none_repeats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    ``random.sample`` draws a sheet's numbers at once, and the questions use them in order.

    Its later calls are for wrong answers, which these questions do not have.
    """
    draws: list[tuple[range, int]] = []

    def sample(population: range, k: int) -> list[int]:
        draws.append((population, k))
        return [35043, 50421, 10000][:k]

    monkeypatch.setattr(random, "sample", sample)

    questions = generate_place_value_questions(3, [STANDARD], [EXPANDED])

    assert [question.data for question in questions] == [
        PlaceValueQuestionData(35043, STANDARD, EXPANDED),
        PlaceValueQuestionData(50421, STANDARD, EXPANDED),
        PlaceValueQuestionData(10000, STANDARD, EXPANDED),
    ]
    assert draws[0] == (range(1000, 100_000), 3)


@pytest.mark.parametrize("right_share", [0.0, 1.0])
def test_last_choices(right_share: float, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With a last choice on every question, each of every form ends in "None of these", marked
    right as often as ``EVERY_RIGHT_SHARE`` says, and then only without the number among the
    choices.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", right_share)
    forms = list(PlaceValueForm)

    questions = generate_place_value_questions(12, forms, forms, wrong_answer_count=3)

    assert {
        (marked_last(question), question.data.answer in question.response.options)
        for question in questions
    } == {(bool(right_share), not right_share)}


def test_random_questions_have_different_numbers_and_forms() -> None:
    """Five questions from 1 to 5 use every number once, and none asks for the form it shows."""
    questions = generate_place_value_questions(5, WRITTEN_FORMS, WRITTEN_FORMS, low=1, high=5)

    assert sorted(question.data.answer for question in questions) == [1, 2, 3, 4, 5]
    assert all(question.data.given != question.data.asked for question in questions)
