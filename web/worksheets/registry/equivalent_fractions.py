"""Options and PDF adapter for the ``equivalent_fractions`` kind."""

from __future__ import annotations

from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.equivalent_fractions.data import QuestionType as EquivalentFractionsType
from core.equivalent_fractions.generator import BANK_LINE_PARTS as EQUIVALENT_BANK_LINE_PARTS
from core.equivalent_fractions.generator import TILE_TYPES as EQUIVALENT_FRACTIONS_TILE_TYPES
from core.equivalent_fractions.generator import (
    count_possible_answers as count_possible_equivalent_fractions_answers,
)
from core.equivalent_fractions.generator import generate_equivalent_fractions_questions
from core.equivalent_fractions.generator import (
    unaskable_types as unaskable_equivalent_fractions_types,
)
from core.equivalent_fractions.pairs import has_proper_pair
from core.equivalent_fractions.representation import EQUIVALENT_FRACTIONS_NAME
from core.equivalent_fractions.representation import (
    QUESTION_TYPE_NAMES as EQUIVALENT_FRACTIONS_TYPE_NAMES,
)
from core.equivalent_fractions.representation import (
    REPRESENTATION_NAMES as EQUIVALENT_FRACTIONS_REPRESENTATION_NAMES,
)
from core.fraction_models.denominators import (
    DEFAULT_DENOMINATORS,
    DENOMINATORS_HINT,
    parse_denominators,
)
from core.fraction_models.pictures import Representation as ComparingFractionsRepresentation
from core.written_numbers import FractionStyle
from render.pdf.equivalent_fractions_worksheet import render_equivalent_fractions_worksheet

from .common import (
    FRACTION_STYLE_LABELS,
    AnswerKey,
    ComparingFractionsRepresentationChoice,
    FractionStyleChoice,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    Title,
    at_most_one_question_per_tile,
    listed,
    tile_slots,
    too_many_problems,
)

# an equivalent fractions QuestionType value
EquivalentFractionsTypeChoice = Literal["show", "models", "find", "two", "explain"]


EQUIVALENT_FRACTIONS_TYPE_LABELS: dict[str, JsonValue] = {
    question_type.value: name for question_type, name in EQUIVALENT_FRACTIONS_TYPE_NAMES.items()
}


EQUIVALENT_FRACTIONS_REPRESENTATION_LABELS: dict[str, JsonValue] = {
    representation.value: name
    for representation, name in EQUIVALENT_FRACTIONS_REPRESENTATION_NAMES.items()
}


class EquivalentFractionsOptions(HeaderOptions):
    """
    Options for the equivalent fractions kind, built on the core. There is no seed: every sheet
    is new.
    """

    title: Title = EQUIVALENT_FRACTIONS_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. A tiles sheet leaves out the types
    # with no single answer; the page greys them out while tiles are ticked.
    question_types: list[EquivalentFractionsTypeChoice] = Field(
        [question_type.value for question_type in EquivalentFractionsType],
        min_length=1,
        title="Question types",
        json_schema_extra={"labels": EQUIVALENT_FRACTIONS_TYPE_LABELS},
    )
    # The pictures each question's fractions are shown with, as its type allows; No picture
    # writes them alone.
    representations: list[ComparingFractionsRepresentationChoice] = Field(
        [representation.value for representation in ComparingFractionsRepresentation],
        min_length=1,
        title="Representations",
        json_schema_extra={"labels": EQUIVALENT_FRACTIONS_REPRESENTATION_LABELS},
    )
    denominators: str = Field(
        DEFAULT_DENOMINATORS, max_length=200, title="Denominators", description=DENOMINATORS_HINT
    )
    fraction_styles: list[FractionStyleChoice] = Field(
        [style.value for style in FractionStyle],
        min_length=1,
        title="Fraction style",
        json_schema_extra={"labels": FRACTION_STYLE_LABELS, "markup": True},
    )
    black_and_white: bool = Field(False, title="Black and white pictures")  # for photocopying
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines: fractions, statements or "
        "pictures to choose from. The wrong ones are common mistakes, such as keeping the top "
        "number: 4/8 for a fraction equivalent to 4/6.",
    )
    answer_key: AnswerKey = False
    # Tiles add an answer bank page, where a show question's answer is a picture.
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
    def _questions_can_be_made(self) -> Self:
        try:
            denominators = parse_denominators(self.denominators)
        except ValueError as error:
            raise ValueError(f"denominators: {error}") from None
        if not has_proper_pair(denominators):
            raise ValueError(
                "denominators: equivalent fractions need two denominators that share a factor, "
                "such as 2 and 4 (1/2 = 2/4) or 4 and 6 (2/4 = 3/6). Add one to Denominators."
            )
        types = self.ticked_types()
        representations = self.ticked_representations()
        tiles = self.self_check_tiles
        if tiles:
            tile_types = [each for each in types if each in EQUIVALENT_FRACTIONS_TILE_TYPES]
            if not tile_types:
                left_out = [EQUIVALENT_FRACTIONS_TYPE_NAMES[each] for each in types]
                raise ValueError(
                    f"question_types: {listed(left_out)} {'has' if len(left_out) == 1 else 'have'}"
                    " no single answer for a tile. Tick another question type, or untick "
                    "Self-check tile answers."
                )
        stuck = unaskable_equivalent_fractions_types(
            types,
            representations,
            denominators,
            multiple_choice=self.multiple_choice,
            distinct_answers=tiles,
        )
        if stuck:
            raise ValueError(f"question_types: {_equivalent_fractions_stuck(stuck[0], tiles)}")
        if tiles:
            at_most_one_question_per_tile(self.problems)
            possible = count_possible_equivalent_fractions_answers(
                types, representations, denominators
            )
            if self.problems > possible:
                raise too_many_problems(
                    possible,
                    "repeated answers",
                    "choice of question types, representations and denominators",
                    {},
                )
        return self

    def ticked_types(self) -> list[EquivalentFractionsType]:
        """The ticked question types, each once, in the order of ``QuestionType``."""
        return [each for each in EquivalentFractionsType if each.value in self.question_types]

    def ticked_representations(self) -> list[ComparingFractionsRepresentation]:
        """The ticked representations, each once, in the order of ``Representation``."""
        return [
            each for each in ComparingFractionsRepresentation if each.value in self.representations
        ]


def _equivalent_fractions_stuck(question_type: EquivalentFractionsType, tiles: bool) -> str:
    """Return why no question of ``question_type`` can be made, and what would allow one."""
    name = EQUIVALENT_FRACTIONS_TYPE_NAMES[question_type]
    shows = "that can show two of the denominators with equivalent fractions"
    match question_type:
        case EquivalentFractionsType.SHOW if tiles:
            return (
                f"{name} on a tiles sheet needs a picture small enough for the answer bank: "
                f"Strips, Grids, Circles, Other shapes or Groups of objects with a denominator "
                f"up to 12, or Number lines with one up to {EQUIVALENT_BANK_LINE_PARTS}, {shows}. "
                f"Change them, untick Self-check tile answers, or untick {name}."
            )
        case EquivalentFractionsType.SHOW | EquivalentFractionsType.TWO:
            return (
                f"{name} needs Strips, Grids, Circles, Other shapes, Groups of objects or Number "
                f"lines ticked, {shows}. Change the representations or denominators, or untick "
                f"{name}."
            )
        case EquivalentFractionsType.MODELS:
            return (
                f"{name} needs Strips, Grids, Circles, Other shapes, Number lines or No picture "
                f"ticked, {shows}. Change the representations or denominators, or untick {name}."
            )
        case EquivalentFractionsType.FIND:
            return (
                f"{name} needs Strips, Grids, Circles, Other shapes, Number lines, Fraction strip "
                f"charts or No picture ticked, {shows}. Change the representations or "
                f"denominators, or untick {name}."
            )
        case _:
            return (
                f"{name} needs Strips, Grids, Circles, Other shapes or Number lines ticked, "
                f"{shows}. Change the representations or denominators, or untick {name}."
            )


def draw(options: EquivalentFractionsOptions, out: BinaryIO) -> None:
    render_equivalent_fractions_worksheet(
        questions=generate_equivalent_fractions_questions(
            options.problems,
            options.ticked_types(),
            options.ticked_representations(),
            parse_denominators(options.denominators),
            styles=[style for style in FractionStyle if style.value in options.fraction_styles],
            multiple_choice=options.multiple_choice,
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
