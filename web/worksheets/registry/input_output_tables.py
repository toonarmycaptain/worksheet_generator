"""Options and PDF adapter for the ``input_output_tables`` kind."""

from __future__ import annotations

from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.data import Operation
from core.input_output_tables.data import TILE_TYPES, Blanks, QuestionType
from core.input_output_tables.generator import (
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_LARGEST_SMALLER_FACTOR,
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
    Choice,
    HeaderOptions,
    OperationChoice,
    Operations,
    Problems,
    SelfCheckTiles,
    TilePattern,
    TilePatternChoice,
    Title,
    at_most_one_question_per_tile,
    listed,
    smallest_raise,
    ticked_operations,
    tile_slots,
    too_many_problems,
)

# The number limits' maximums. Their minimums are the smallest at which every operation has a
# rule, so the limits alone never leave a ticked operation without one: at a largest number of
# 12, a multiplication or division table of 2 still has 6 numbers to choose from.
LARGEST_NUMBER = 999
LARGEST_ADDEND = 999
LARGEST_SMALLER_FACTOR = 99


class BlanksChoice(Choice, names=BLANKS_NAMES):
    """The Missing table values radio buttons."""

    core: Blanks
    INPUTS = "inputs", Blanks.INPUTS
    OUTPUTS = "outputs", Blanks.OUTPUTS
    INPUTS_AND_OUTPUTS = "inputs_and_outputs", Blanks.INPUTS_AND_OUTPUTS


class QuestionTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes, in the order the generator takes turns with them."""

    core: QuestionType
    TABLE = "table", QuestionType.TABLE
    SENTENCE = "sentence", QuestionType.SENTENCE
    STATEMENT = "statement", QuestionType.STATEMENT


class InputOutputTableOptions(HeaderOptions):
    """
    Options for the input-output tables kind, built on the core. There is no seed: every sheet is
    new.
    """

    title: Title = INPUT_OUTPUT_TABLES_NAME
    problems: Problems = 6
    # Each problem's operation is drawn at random from those ticked.
    operations: Operations = Field(list(OperationChoice))
    # The operations' own limits show under their pair of boxes (see fields.html), each only
    # while one of its operations is ticked; the largest number, for all of them, after them.
    largest_addend: int = Field(
        DEFAULT_LARGEST_ADDEND,
        ge=1,
        le=LARGEST_ADDEND,
        title="Largest number added/subtracted",
        json_schema_extra={"under": "operations", "operations": ["add", "subtract"]},
    )
    # The label says enough, so the page shows the description only on mouseover.
    largest_smaller_factor: int = Field(
        DEFAULT_LARGEST_SMALLER_FACTOR,
        ge=2,
        le=LARGEST_SMALLER_FACTOR,
        title="Largest smaller factor or divisor",
        description="The smaller number multiplied in each row, and every divisor, is at most "
        "this.",
        json_schema_extra={
            "under": "operations",
            "operations": ["multiply", "divide"],
            "mouseover": True,
        },
    )
    largest_number: int = Field(
        DEFAULT_LARGEST_NUMBER,
        ge=12,
        le=LARGEST_NUMBER,
        title="Largest number",
        description="Every number in every table, the choices' included, is at most this.",
        json_schema_extra={"mouseover": True},
    )
    # Tables to fill in only: multiple choice shows complete tables, so the page hides this
    # while it's ticked or the table type isn't.
    blanks: BlanksChoice = Field(
        BlanksChoice.INPUTS_AND_OUTPUTS,
        title="Missing table values",
        json_schema_extra={"input": "radio"},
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
        list(QuestionTypeChoice), min_length=1, title="Question types"
    )
    answer_key: AnswerKey = False
    # Tiles leave one number out of each table, and add an answer bank page.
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
        # With tiles, each table leaves out one number, and no two tables the same one. Small
        # limits can run short, such as division with outputs only, whose numbers are the
        # quotients: 1 to 6 with a largest number of 12.
        if not self.self_check_tiles:
            return self
        types = _input_output_types(self.question_types)
        without = [
            choice.label
            for choice in QuestionTypeChoice
            if choice in self.question_types and choice.core not in TILE_TYPES
        ]
        if without:
            raise ValueError(
                f"question_types: {listed(without)} can't be asked with self-check tiles"
            )
        at_most_one_question_per_tile(self.problems)
        operations = ticked_operations(self.operations)
        blanks = self.blanks.core

        def possible_with(largest_number: int, largest_addend: int, largest_factor: int) -> int:
            return count_possible_answers(
                operations,
                blanks,
                types,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_smaller_factor=largest_factor,
            )

        number, addend, factor = (
            self.largest_number,
            self.largest_addend,
            self.largest_smaller_factor,
        )
        possible = possible_with(number, addend, factor)
        if self.problems <= possible:
            return self
        # Each limit the ticked operations use, by its label, with the smallest raise that would
        # do; the page hides the others, so they aren't suggested.
        raises: dict[str, int | None] = {
            "largest number": smallest_raise(
                lambda value: possible_with(value, addend, factor),
                self.problems,
                number,
                LARGEST_NUMBER,
            )
        }
        if {Operation.ADD, Operation.SUBTRACT} & set(operations):
            raises["largest number added or subtracted"] = smallest_raise(
                lambda value: possible_with(number, value, factor),
                self.problems,
                addend,
                LARGEST_ADDEND,
            )
        if {Operation.MULTIPLY, Operation.DIVIDE} & set(operations):
            raises["largest smaller factor or divisor"] = smallest_raise(
                lambda value: possible_with(number, addend, value),
                self.problems,
                factor,
                LARGEST_SMALLER_FACTOR,
            )
        limits = "choice of operations, missing table values and largest numbers"
        raise too_many_problems(possible, "repeated answers", limits, raises)


def draw(options: InputOutputTableOptions, out: BinaryIO) -> None:
    render_input_output_tables_worksheet(
        questions=generate_input_output_table_questions(
            options.problems,
            ticked_operations(options.operations),
            blanks=options.blanks.core,
            question_types=_input_output_types(options.question_types),
            multiple_choice=options.multiple_choice,
            distinct_answers=options.self_check_tiles,
            largest_number=options.largest_number,
            largest_addend=options.largest_addend,
            largest_smaller_factor=options.largest_smaller_factor,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )


def _input_output_types(values: list[QuestionTypeChoice]) -> list[QuestionType]:
    # the ticked types, in the menu's order
    return [choice.core for choice in QuestionTypeChoice if choice in values]
