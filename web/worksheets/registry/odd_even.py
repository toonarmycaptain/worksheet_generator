"""Options and PDF adapter for the ``odd_even`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.odd_even.data import QuestionType
from core.odd_even.generator import LARGEST_NUMBER as ODD_EVEN_LARGEST_NUMBER
from core.odd_even.generator import (
    MISSING_DIGIT_LARGEST,
    SMALLEST_LARGEST,
    generate_odd_even_questions,
)
from core.odd_even.representation import ODD_EVEN_NAME, QUESTION_TYPE_NAMES
from render.pdf.odd_even_worksheet import render_odd_even_worksheet

from .common import AnswerKey, HeaderOptions, Problems, Title

# an odd and even QuestionType value
OddEvenTypeChoice = Literal[
    "pair_up",
    "in_pairs",
    "draw",
    "blocks",
    "which_picture",
    "row",
    "statement",
    "which_number",
    "which_list",
    "missing_digit",
    "story",
]


# The odd and even question types checkbox labels: each type's name
ODD_EVEN_TYPE_LABELS: dict[str, JsonValue] = {
    question_type.value: name for question_type, name in QUESTION_TYPE_NAMES.items()
}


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
        [question_type.value for question_type in QuestionType],
        min_length=1,
        title="Question types",
        json_schema_extra={"labels": ODD_EVEN_TYPE_LABELS},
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
        if "missing_digit" in self.question_types and self.largest_number < MISSING_DIGIT_LARGEST:
            raise ValueError(
                f"largest_number: {QUESTION_TYPE_NAMES[QuestionType.MISSING_DIGIT]} needs a "
                f"largest number of {MISSING_DIGIT_LARGEST} or more. Raise it to "
                f"{MISSING_DIGIT_LARGEST}, or untick "
                f"{QUESTION_TYPE_NAMES[QuestionType.MISSING_DIGIT]}."
            )
        return self


def _odd_even_types(ticked: Sequence[str]) -> list[QuestionType]:
    """Return the ticked question types, each once, in the order of ``QuestionType``."""
    return [question_type for question_type in QuestionType if question_type.value in ticked]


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
