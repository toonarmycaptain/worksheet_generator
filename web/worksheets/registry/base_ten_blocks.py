"""Options and PDF adapter for the ``base_ten_blocks`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.base_ten_blocks import (
    BLOCKS_QUESTION_NAMES,
    DEFAULT_SMALLEST_BLOCKS_NUMBER,
    LARGEST_BLOCKS_NUMBER,
    LARGEST_BLOCKS_OPERAND,
    BlocksQuestionType,
    count_possible_blocks_questions,
    generate_blocks_questions,
)
from core.basic_operations.regrouping import REGROUPING_NAMES, Regrouping
from render.pdf.base_ten_blocks_worksheet import render_base_ten_blocks_worksheet

from .common import (
    AnswerKey,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    Title,
    at_most_one_question_per_tile,
    smallest_raise,
    tile_slots,
    too_many_problems,
)

BlocksQuestionChoice = Literal["write_number", "add", "subtract"]  # a BlocksQuestionType value


# Base-ten blocks questions checkbox labels: each type's name
BLOCKS_QUESTION_LABELS: dict[str, JsonValue] = {
    question_type.value: name for question_type, name in BLOCKS_QUESTION_NAMES.items()
}


RegroupingChoice = Literal["never", "mixed", "always"]  # a Regrouping value


# Regrouping radio button labels: each choice's name
REGROUPING_LABELS: dict[str, JsonValue] = {
    regrouping.value: name for regrouping, name in REGROUPING_NAMES.items()
}


class BaseTenBlocksOptions(HeaderOptions):
    """
    Options for the base-ten blocks kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = "Base-Ten Blocks"
    problems: Problems = 6
    # The problems are shared evenly among the ticked questions, then shuffled.
    questions: list[BlocksQuestionChoice] = Field(
        ["write_number", "add", "subtract"],
        min_length=1,
        title="Questions",
        json_schema_extra={"labels": BLOCKS_QUESTION_LABELS},
    )
    # Every number on the sheet, answers included. Blocks are drawn for numbers up to
    # LARGEST_BLOCKS_OPERAND, so the smallest can be no more.
    min_number: int = Field(
        DEFAULT_SMALLEST_BLOCKS_NUMBER, ge=1, le=LARGEST_BLOCKS_OPERAND, title="Smallest number"
    )
    max_number: int = Field(
        LARGEST_BLOCKS_NUMBER, ge=1, le=LARGEST_BLOCKS_NUMBER, title="Largest number"
    )
    # Addition and subtraction only
    regrouping: RegroupingChoice = Field(
        "mixed",
        title="Regrouping",
        json_schema_extra={"input": "radio", "labels": REGROUPING_LABELS},
    )
    black_and_white: bool = Field(False, title="Black and white blocks")  # for photocopying
    answer_key: AnswerKey = False
    # Tiles replace the answer boxes with an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = "simple"

    @model_validator(mode="after")
    def _enough_different_questions(self) -> Self:
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
        if self.min_number > self.max_number:
            raise ValueError("min_number: must not be more than the largest number")
        # The problems are shared evenly among the types, and with tiles each tile needs a
        # distinct answer.
        types = _blocks_question_types(self.questions)
        regrouping = Regrouping(self.regrouping)

        def possible_with(largest: int, types: Sequence[BlocksQuestionType] = types) -> int:
            return count_possible_blocks_questions(
                types,
                smallest=self.min_number,
                largest=largest,
                regrouping=regrouping,
                distinct_answers=self.self_check_tiles,
                up_to=self.problems,
            )

        possible = possible_with(self.max_number)
        if self.problems <= possible:
            return self
        raise_to = smallest_raise(
            possible_with, self.problems, self.max_number, LARGEST_BLOCKS_NUMBER
        )
        if possible == 0:
            # Fewer problems can't help: a ticked question can't be made at all.
            stuck = [kind for kind in types if possible_with(self.max_number, [kind]) == 0]
            stuck_names = [BLOCKS_QUESTION_NAMES[kind].lower() for kind in stuck]
            names = " or ".join(stuck_names)
            which = {
                Regrouping.MIXED: "",
                Regrouping.ALWAYS: " that regroup",
                Regrouping.NEVER: " without regrouping",
            }[regrouping]
            fixes = []
            if self.min_number > 1:
                fixes.append("lower the smallest number")
            if raise_to is not None:
                fixes.append(f"raise the largest number to {raise_to:,}")
            if regrouping is not Regrouping.MIXED:
                fixes.append("change the regrouping")
            fixes.append("untick " + " and ".join(stuck_names))
            raise ValueError(
                f"min_number: no {names} questions{which} fit numbers from {self.min_number:,} "
                f"to {self.max_number:,}. {', or '.join(fixes).capitalize()}."
            )
        repeats = "repeated answers" if self.self_check_tiles else "repeats"
        limits = "range of numbers"
        if regrouping is not Regrouping.MIXED and types != [BlocksQuestionType.WRITE_NUMBER]:
            limits += " and regrouping"
        raise too_many_problems(possible, repeats, limits, {"largest number": raise_to})


def _blocks_question_types(ticked: Sequence[str]) -> list[BlocksQuestionType]:
    """Return the ticked question types, each once, in the order of ``BlocksQuestionType``."""
    return [question_type for question_type in BlocksQuestionType if question_type.value in ticked]


def draw(options: BaseTenBlocksOptions, out: BinaryIO) -> None:
    render_base_ten_blocks_worksheet(
        questions=generate_blocks_questions(
            options.problems,
            _blocks_question_types(options.questions),
            smallest=options.min_number,
            largest=options.max_number,
            regrouping=Regrouping(options.regrouping),
            distinct_answers=options.self_check_tiles,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
        black_and_white=options.black_and_white,
    )
