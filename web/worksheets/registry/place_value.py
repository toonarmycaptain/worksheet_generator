"""Options and PDF adapter for the ``place_value`` kind."""

from __future__ import annotations

from typing import Annotated, BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.placevalue.data import PlaceValueForm
from core.placevalue.generator import (
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_SMALLEST_NUMBER,
    generate_place_value_questions,
)
from core.placevalue.representation import (
    FORM_NAMES,
    LARGEST_NUMBER,
    place_value_tile_question,
)
from core.wrong_answers import WRONG_ANSWER_COUNT
from render.pdf.place_value_worksheet import render_place_value_worksheet
from render.pdf.self_check_tiles_worksheet import render_self_check_tiles_worksheet

from .common import (
    AnswerKey,
    Choice,
    HeaderOptions,
    JoinMenus,
    Mixed,
    Problems,
    SelfCheckTiles,
    TilePattern,
    TilePatternChoice,
    Title,
    at_most_one_question_per_tile,
    tile_slots,
    too_many_problems,
)


class WrittenFormChoice(Choice, names=FORM_NAMES):
    """The written forms: the From and To dropdowns' forms, and the ones mixed can pick."""

    core: PlaceValueForm
    STANDARD = "standard", PlaceValueForm.STANDARD
    EXPANDED = "expanded", PlaceValueForm.EXPANDED
    UNIT = "unit", PlaceValueForm.UNIT
    EXPANDED_NOTATION = "expanded_notation", PlaceValueForm.EXPANDED_NOTATION
    WORD = "word", PlaceValueForm.WORD


# The From and To dropdowns: a written form, or mixed
FormChoice = Annotated[WrittenFormChoice | Mixed, JoinMenus()]


class PlaceValueOptions(HeaderOptions):
    """Options for the place-value kind, built on the core. There is no seed: every sheet is new."""

    title: Title = "Place Value"
    problems: Problems = 8
    given: FormChoice = Field(WrittenFormChoice.STANDARD, title="From")
    asked: FormChoice = Field(WrittenFormChoice.EXPANDED, title="To")
    # The forms mixed picks from, every one ticked to start with. Each list is used only while
    # its dropdown is on mixed, and the page shows it under the dropdown only then (see
    # builder.html).
    given_mix: list[WrittenFormChoice] = Field(
        list(WrittenFormChoice),
        min_length=1,
        title="Question forms",
        json_schema_extra={"under": "given"},
    )
    asked_mix: list[WrittenFormChoice] = Field(
        list(WrittenFormChoice),
        min_length=1,
        title="Answer forms",
        json_schema_extra={"under": "asked"},
    )
    min_number: int = Field(
        DEFAULT_SMALLEST_NUMBER, ge=1, le=LARGEST_NUMBER, title="Smallest number"
    )
    max_number: int = Field(DEFAULT_LARGEST_NUMBER, ge=1, le=LARGEST_NUMBER, title="Largest number")
    answer_key: AnswerKey = False
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description=f"Lists {WRONG_ANSWER_COUNT + 1} choices under each number instead of an "
        "answer line: the wrong ones are random numbers from the range.",
    )
    # Tiles replace the answer lines with an answer bank page.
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
    def _a_question_can_be_made(self) -> Self:
        given = _place_value_forms(self.given, self.given_mix)
        asked = _place_value_forms(self.asked, self.asked_mix)
        # one form for both: standard to standard, or mixed with only standard ticked to standard
        if len({*given, *asked}) == 1:
            raise ValueError("asked: must be a different form from given")
        if self.min_number > self.max_number:
            raise ValueError("min_number: must not be more than the largest number")
        possible = self.max_number - self.min_number + 1
        if self.problems > possible:
            needed = self.min_number + self.problems - 1
            raises = {"largest number": needed if needed <= LARGEST_NUMBER else None}
            raise too_many_problems(possible, "repeats", "range of numbers", raises)
        # The wrong answers come from the same range, and are never the correct one.
        if self.multiple_choice and self.max_number - self.min_number < WRONG_ANSWER_COUNT:
            raise ValueError(
                f"max_number: must be at least {WRONG_ANSWER_COUNT} more than the smallest "
                f"number, for {WRONG_ANSWER_COUNT} wrong answers"
            )
        # The numbers are distinct, so the answers are too.
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
        return self


def draw(options: PlaceValueOptions, out: BinaryIO) -> None:
    questions = generate_place_value_questions(
        options.problems,
        _place_value_forms(options.given, options.given_mix),
        _place_value_forms(options.asked, options.asked_mix),
        low=options.min_number,
        high=options.max_number,
        wrong_answer_count=WRONG_ANSWER_COUNT if options.multiple_choice else 0,
    )
    if options.self_check_tiles:
        render_self_check_tiles_worksheet(
            questions=[place_value_tile_question(question.data) for question in questions],
            slot_of=tile_slots(options.tile_pattern, options.problems),
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )
    else:
        render_place_value_worksheet(
            questions=questions,
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )


def _place_value_forms(choice: FormChoice, mix: list[WrittenFormChoice]) -> list[PlaceValueForm]:
    """
    Return the forms a question may take: the chosen one, or for mixed the ticked ones, each
    once, in the menu's order.
    """
    if choice is Mixed.MIXED:
        return [form.core for form in WrittenFormChoice if form in mix]
    return [choice.core]
