"""Options and PDF adapter for the ``multiplication_models`` kind."""

from __future__ import annotations

from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.generator import (
    MULTIPLICATION_MODELS_DEFAULT_LARGEST_PRODUCT,
    MULTIPLICATION_MODELS_LARGEST_FACTOR,
    MULTIPLICATION_MODELS_LARGEST_PRODUCT,
    count_possible_multiplication_model_problems,
    generate_multiplication_model_problems,
)
from core.basic_operations.multiplication_models import MULTIPLICATION_MODELS_NAME
from render.pdf.multiplication_models_worksheet import render_multiplication_models_worksheet

from .common import AnswerKey, HeaderOptions, Problems, Title, smallest_raise, too_many_problems


class MultiplicationModelsOptions(HeaderOptions):
    """
    Options for the kind where three models of each multiplication word problem are chosen from
    six, built on the core. There is no seed: every sheet is new.
    """

    title: Title = MULTIPLICATION_MODELS_NAME
    problems: Problems = 4
    # At least 3 and 6, so there is always a fact other than 2 x 2 to draw from.
    max_factor: int = Field(
        MULTIPLICATION_MODELS_LARGEST_FACTOR,
        ge=3,
        le=MULTIPLICATION_MODELS_LARGEST_FACTOR,
        title="Largest factor",
    )
    max_product: int = Field(
        MULTIPLICATION_MODELS_DEFAULT_LARGEST_PRODUCT,
        ge=6,
        le=MULTIPLICATION_MODELS_LARGEST_PRODUCT,
        title="Largest product",
    )
    no_jump_labels: bool = Field(False, title="Leave the number-line jumps unnumbered")
    answer_key: AnswerKey = False

    @model_validator(mode="after")
    def _enough_different_problems(self) -> Self:
        def possible_with(factor: int, product: int) -> int:
            return count_possible_multiplication_model_problems(
                up_to=self.problems, largest_factor=factor, largest_product=product
            )

        possible = possible_with(self.max_factor, self.max_product)
        if self.problems <= possible:
            return self
        raises = {
            "largest factor": smallest_raise(
                lambda factor: possible_with(factor, self.max_product),
                self.problems,
                self.max_factor,
                MULTIPLICATION_MODELS_LARGEST_FACTOR,
            ),
            "largest product": smallest_raise(
                lambda product: possible_with(self.max_factor, product),
                self.problems,
                self.max_product,
                MULTIPLICATION_MODELS_LARGEST_PRODUCT,
            ),
        }
        raise too_many_problems(possible, "repeats", "largest factor and largest product", raises)


def draw(options: MultiplicationModelsOptions, out: BinaryIO) -> None:
    render_multiplication_models_worksheet(
        questions=generate_multiplication_model_problems(
            options.problems, largest_factor=options.max_factor, largest_product=options.max_product
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        jump_labels=not options.no_jump_labels,
    )
