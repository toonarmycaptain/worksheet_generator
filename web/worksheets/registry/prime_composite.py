"""Options and PDF adapter for the ``prime_composite`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.prime_composite.data import TILE_TYPES, QuestionType
from core.prime_composite.generator import (
    LARGEST_NUMBER as PRIME_COMPOSITE_LARGEST_NUMBER,
)
from core.prime_composite.generator import (
    count_possible_answers as count_possible_prime_composite_answers,
)
from core.prime_composite.generator import generate_prime_composite_questions
from core.prime_composite.representation import PRIME_COMPOSITE_NAME, QUESTION_TYPE_NAMES
from render.pdf.prime_composite_worksheet import render_prime_composite_worksheet

from .common import (
    AnswerKey,
    Choice,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    TilePatternChoice,
    Title,
    at_most_one_question_per_tile,
    listed,
    smallest_raise,
    tile_slots,
    too_many_problems,
)


class PrimeCompositeTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes."""

    core: QuestionType
    FACTOR_PAIRS = "factor_pairs", QuestionType.FACTOR_PAIRS
    COUNT = "count", QuestionType.COUNT
    CHOOSE_TWO = "choose_two", QuestionType.CHOOSE_TWO
    BETWEEN = "between", QuestionType.BETWEEN
    WHOSE_NUMBER = "whose_number", QuestionType.WHOSE_NUMBER
    WHO_IS_CORRECT = "who_is_correct", QuestionType.WHO_IS_CORRECT
    EACH_NUMBER = "each_number", QuestionType.EACH_NUMBER
    LIST_FACTORS = "list_factors", QuestionType.LIST_FACTORS


SMALLEST_PRIME_COMPOSITE_LARGEST = 20  # keeps a range of primes with odd composites to choose


LARGEST_PRIME_COMPOSITE_LARGEST = 1_000


class PrimeCompositeOptions(HeaderOptions):
    """
    Options for the prime and composite kind, built on the core. There is no seed: every sheet is
    new.
    """

    title: Title = PRIME_COMPOSITE_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. With tiles, the page greys out the
    # types that have no counting form.
    question_types: list[PrimeCompositeTypeChoice] = Field(
        list(PrimeCompositeTypeChoice),
        min_length=1,
        title="Question types",
    )
    largest_number: int = Field(
        PRIME_COMPOSITE_LARGEST_NUMBER,
        ge=SMALLEST_PRIME_COMPOSITE_LARGEST,
        le=LARGEST_PRIME_COMPOSITE_LARGEST,
        title="Largest number",
        description="No number to judge prime or composite is larger. A number whose factor "
        "pairs are asked for can be up to twice it.",
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines. The wrong ones are common "
        "mistakes, such as 1 or 2 in a factor pair, or an odd composite for a prime.",
    )
    answer_key: AnswerKey = False
    # Tiles ask counting forms of the questions, and add an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @model_validator(mode="after")
    def _tiles_are_available(self) -> Self:
        # Not built for multiple choice: each choice's letter would need coding as a number. The
        # page hides multiple choice while tiles are ticked, and greys out the tiles while it is.
        # Runs first, so a request with both is told so before anything else.
        if self.self_check_tiles and self.multiple_choice:
            raise ValueError("self_check_tiles: not available with multiple choice")
        return self

    @model_validator(mode="after")
    def _enough_different_answers(self) -> Self:
        # With tiles, a question's answer mustn't be printed in it, or the bank gives it away,
        # and no two answers are the same, which a small largest number can run short of.
        if self.self_check_tiles:
            types = _prime_composite_types(self.question_types)
            without = [
                choice.label
                for choice in PrimeCompositeTypeChoice
                if choice in self.question_types and choice.core not in TILE_TYPES
            ]
            if without:
                raise ValueError(
                    f"question_types: {listed(without)} can't be asked with self-check tiles"
                )
            at_most_one_question_per_tile(self.problems)
            possible = count_possible_prime_composite_answers(types, self.largest_number)
            if self.problems > possible:
                raise too_many_problems(
                    possible,
                    "repeated answers",
                    "choice of question types and largest number",
                    {
                        "largest number": smallest_raise(
                            lambda largest: count_possible_prime_composite_answers(types, largest),
                            self.problems,
                            self.largest_number,
                            LARGEST_PRIME_COMPOSITE_LARGEST,
                        )
                    },
                )
        return self


def _prime_composite_types(ticked: Sequence[PrimeCompositeTypeChoice]) -> list[QuestionType]:
    """Return the ticked question types, each once, in the menu's order."""
    return [choice.core for choice in PrimeCompositeTypeChoice if choice in ticked]


def draw(options: PrimeCompositeOptions, out: BinaryIO) -> None:
    render_prime_composite_worksheet(
        questions=generate_prime_composite_questions(
            options.problems,
            _prime_composite_types(options.question_types),
            largest_number=options.largest_number,
            multiple_choice=options.multiple_choice,
            distinct_answers=options.self_check_tiles,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )
