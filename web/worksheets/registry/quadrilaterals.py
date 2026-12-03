"""Options and PDF adapter for the ``quadrilaterals`` kind."""

from __future__ import annotations

from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.quadrilaterals.data import QuestionType as QuadrilateralsType
from core.quadrilaterals.generator import TILE_TYPES as QUADRILATERALS_TILE_TYPES
from core.quadrilaterals.generator import (
    count_possible_answers as count_possible_quadrilaterals_answers,
)
from core.quadrilaterals.generator import generate_quadrilaterals_questions
from core.quadrilaterals.representation import QUADRILATERALS_NAME
from core.quadrilaterals.representation import (
    QUESTION_TYPE_NAMES as QUADRILATERALS_TYPE_NAMES,
)
from render.pdf.quadrilaterals_worksheet import render_quadrilaterals_worksheet

from .common import (
    AnswerKey,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    Title,
    at_most_one_question_per_tile,
    listed,
    tile_slots,
)

# a quadrilaterals QuestionType value
QuadrilateralsTypeChoice = Literal[
    "find", "best_name", "group_name", "not_named", "all_named", "cut", "groups", "draw", "clues"
]


QUADRILATERALS_TYPE_LABELS: dict[str, JsonValue] = {
    question_type.value: name for question_type, name in QUADRILATERALS_TYPE_NAMES.items()
}


class QuadrilateralsOptions(HeaderOptions):
    """
    Options for the quadrilaterals kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = QUADRILATERALS_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. A tiles sheet leaves out the types
    # with no single answer; the page greys them out while tiles are ticked.
    question_types: list[QuadrilateralsTypeChoice] = Field(
        [question_type.value for question_type in QuadrilateralsType],
        min_length=1,
        title="Question types",
        json_schema_extra={"labels": QUADRILATERALS_TYPE_LABELS},
    )
    turn_figures: bool = Field(
        True,
        title="Turn figures",
        description="Figures are turned and flipped, such as a square standing on a corner. "
        "Untick to stand each figure on one of its sides.",
    )
    word_list: bool = Field(
        True,
        title="Word list",
        description="Each page with a name to write lists the names to copy.",
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines: names, counts, figures, sets or "
        "statements to choose from. The wrong ones are common mistakes, such as calling a "
        "trapezoid a parallelogram.",
    )
    answer_key: AnswerKey = False
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = "simple"

    @model_validator(mode="after")
    def _tiles_are_available(self) -> Self:
        # Not built for multiple choice, as on the other sheets. Runs first, so a request with
        # both is told so before anything else.
        if self.self_check_tiles and self.multiple_choice:
            raise ValueError("self_check_tiles: not available with multiple choice")
        return self

    @model_validator(mode="after")
    def _questions_can_be_made(self) -> Self:
        if not self.self_check_tiles:
            return self
        types = self.ticked_types()
        if not any(each in QUADRILATERALS_TILE_TYPES for each in types):
            left_out = [QUADRILATERALS_TYPE_NAMES[each] for each in types]
            raise ValueError(
                f"question_types: {listed(left_out)} {'has' if len(left_out) == 1 else 'have'}"
                " no single answer for a tile. Tick another question type, or untick "
                "Self-check tile answers."
            )
        at_most_one_question_per_tile(self.problems)
        possible = count_possible_quadrilaterals_answers(types)
        if self.problems > possible:
            find = QUADRILATERALS_TYPE_NAMES[QuadrilateralsType.FIND]
            tick = f" Or tick {find}." if QuadrilateralsType.FIND not in types else ""
            raise ValueError(
                f"problems: at most {possible} without repeated answers for that choice of "
                f"question types. Lower problems to {possible}.{tick}"
            )
        return self

    def ticked_types(self) -> list[QuadrilateralsType]:
        """The ticked question types, each once, in the order of ``QuestionType``."""
        return [each for each in QuadrilateralsType if each.value in self.question_types]


def draw(options: QuadrilateralsOptions, out: BinaryIO) -> None:
    render_quadrilaterals_worksheet(
        questions=generate_quadrilaterals_questions(
            options.problems,
            options.ticked_types(),
            turned=options.turn_figures,
            multiple_choice=options.multiple_choice,
            distinct_answers=options.self_check_tiles,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
        word_list=options.word_list,
    )
