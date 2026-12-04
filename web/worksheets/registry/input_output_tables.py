"""Options and PDF adapter for the ``input_output_tables`` kind."""

from __future__ import annotations

from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.input_output_tables.data import TILE_TYPES, Blanks, QuestionType
from core.input_output_tables.generator import (
    count_possible_answers,
    generate_input_output_table_questions,
)
from core.input_output_tables.representation import (
    BLANKS_NAMES,
    INPUT_OUTPUT_TABLES_NAME,
    QUESTION_TYPE_NAMES,
)
from render.pdf.input_output_tables_worksheet import render_input_output_tables_worksheet

from .common import (
    AnswerKey,
    HeaderOptions,
    Operations,
    Problems,
    SelfCheckTiles,
    TilePattern,
    Title,
    at_most_one_question_per_tile,
    listed,
    ticked_operations,
    tile_slots,
    too_many_problems,
)

BlanksChoice = Literal["inputs", "outputs", "inputs_and_outputs"]  # a Blanks value


# Missing table values radio button labels: each choice's name
BLANKS_LABELS: dict[str, JsonValue] = {blanks.value: name for blanks, name in BLANKS_NAMES.items()}


QuestionTypeChoice = Literal["table", "sentence", "statement"]  # a QuestionType value


# Question types checkbox labels: each type's name
QUESTION_TYPE_LABELS: dict[str, JsonValue] = {
    question_type.value: name for question_type, name in QUESTION_TYPE_NAMES.items()
}


class InputOutputTableOptions(HeaderOptions):
    """
    Options for the input-output tables kind, built on the core. There is no seed: every sheet is
    new.
    """

    title: Title = INPUT_OUTPUT_TABLES_NAME
    problems: Problems = 6
    # Each problem's operation is drawn at random from those ticked.
    operations: Operations = Field(["add", "subtract", "multiply", "divide"])
    # Tables to fill in only: multiple choice shows complete tables, so the page hides this
    # while it's ticked or the table type isn't.
    blanks: BlanksChoice = Field(
        "inputs_and_outputs",
        title="Missing table values",
        json_schema_extra={"input": "radio", "labels": BLANKS_LABELS},
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of written answers: tables, words for a sentence's "
        "blank, or statements.",
    )
    # The problems are shared evenly among the ticked types, each asked in a mix of forms. Tiles
    # ask tables only, so the page greys out the others while they're ticked.
    question_types: list[QuestionTypeChoice] = Field(
        ["table", "sentence", "statement"],
        min_length=1,
        title="Question types",
        json_schema_extra={"labels": QUESTION_TYPE_LABELS},
    )
    answer_key: AnswerKey = False
    # Tiles leave one number out of each table, and add an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = "simple"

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
        # With tiles, each table leaves out one number, and no two tables the same one. Division
        # with outputs only, and multiplication with inputs only, can run short: those numbers
        # are 1 to 10.
        if self.self_check_tiles:
            types = _input_output_types(self.question_types)
            without = [QUESTION_TYPE_NAMES[each] for each in types if each not in TILE_TYPES]
            if without:
                raise ValueError(
                    f"question_types: {listed(without)} can't be asked with self-check tiles"
                )
            at_most_one_question_per_tile(self.problems)
            operations = ticked_operations(self.operations)
            possible = count_possible_answers(operations, Blanks(self.blanks), types)
            if self.problems > possible:
                limits = "choice of operations and missing table values"
                raise too_many_problems(possible, "repeated answers", limits, {})
        return self


def draw(options: InputOutputTableOptions, out: BinaryIO) -> None:
    render_input_output_tables_worksheet(
        questions=generate_input_output_table_questions(
            options.problems,
            ticked_operations(options.operations),
            blanks=Blanks(options.blanks),
            question_types=_input_output_types(options.question_types),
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


def _input_output_types(values: list[QuestionTypeChoice]) -> list[QuestionType]:
    # the ticked types, in the order the generator takes turns with them
    return [question_type for question_type in QuestionType if question_type.value in values]
