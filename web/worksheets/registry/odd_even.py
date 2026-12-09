"""Options and PDF adapter for the ``odd_even`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.odd_even.data import QuestionType
from core.odd_even.generator import LARGEST_NUMBER as ODD_EVEN_LARGEST_NUMBER
from core.odd_even.generator import (
    MISSING_DIGIT_LARGEST,
    SMALLEST_LARGEST,
    generate_odd_even_questions,
)
from core.odd_even.representation import ODD_EVEN_NAME, QUESTION_TYPE_NAMES
from render.pdf.odd_even_worksheet import render_odd_even_worksheet

from .common import AnswerKey, Choice, HeaderOptions, Problems, Title


class OddEvenTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes."""

    core: QuestionType
    PAIR_UP = "pair_up", QuestionType.PAIR_UP
    IN_PAIRS = "in_pairs", QuestionType.IN_PAIRS
    DRAW = "draw", QuestionType.DRAW
    BLOCKS = "blocks", QuestionType.BLOCKS
    WHICH_PICTURE = "which_picture", QuestionType.WHICH_PICTURE
    ROW = "row", QuestionType.ROW
    STATEMENT = "statement", QuestionType.STATEMENT
    WHICH_NUMBER = "which_number", QuestionType.WHICH_NUMBER
    WHICH_LIST = "which_list", QuestionType.WHICH_LIST
    MISSING_DIGIT = "missing_digit", QuestionType.MISSING_DIGIT
    STORY = "story", QuestionType.STORY


LARGEST_ODD_EVEN_LARGEST = 1_000_000


class OddEvenOptions(HeaderOptions):
    """
    Options for the odd and even kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = ODD_EVEN_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. Below MISSING_DIGIT_LARGEST, the
    # page greys out missing digits.
    question_types: list[OddEvenTypeChoice] = Field(
        list(OddEvenTypeChoice),
        min_length=1,
        title="Question types",
    )
    largest_number: int = Field(
        ODD_EVEN_LARGEST_NUMBER,
        ge=SMALLEST_LARGEST,
        le=LARGEST_ODD_EVEN_LARGEST,
        title="Largest number",
        description="No number on the sheet is larger. Pictures to count show at most 40 "
        "objects, and base-ten blocks at most 999.",
    )
    include_zero: bool = Field(
        False,
        title="Include 0",
        description="0 sometimes appears among the numbers to sort, as an even number.",
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines where a question has them. The "
        "wrong ones are common mistakes, such as judging by the first digit.",
    )
    black_and_white: bool = Field(False, title="Black and white blocks")  # for photocopying
    answer_key: AnswerKey = False

    @model_validator(mode="after")
    def _missing_digit_fits(self) -> Self:
        # Every digit must be able to go in the box, so the number needs room for a tens digit
        # and any ones digit. The page greys out missing digits below this; this is the backstop.
        missing_digit = OddEvenTypeChoice.MISSING_DIGIT
        if missing_digit in self.question_types and self.largest_number < MISSING_DIGIT_LARGEST:
            raise ValueError(
                f"largest_number: {missing_digit.label} needs a "
                f"largest number of {MISSING_DIGIT_LARGEST} or more. Raise it to "
                f"{MISSING_DIGIT_LARGEST}, or untick {missing_digit.label}."
            )
        return self


def _odd_even_types(ticked: Sequence[OddEvenTypeChoice]) -> list[QuestionType]:
    """Return the ticked question types, each once, in the menu's order."""
    return [choice.core for choice in OddEvenTypeChoice if choice in ticked]


def draw(options: OddEvenOptions, out: BinaryIO) -> None:
    render_odd_even_worksheet(
        questions=generate_odd_even_questions(
            options.problems,
            _odd_even_types(options.question_types),
            largest_number=options.largest_number,
            include_zero=options.include_zero,
            multiple_choice=options.multiple_choice,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        black_and_white=options.black_and_white,
    )
