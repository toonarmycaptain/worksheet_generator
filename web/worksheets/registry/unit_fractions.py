"""Options and PDF adapter for the ``unit_fractions`` kind."""

from __future__ import annotations

from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.fraction_models.denominators import (
    DENOMINATORS_HINT,
    parse_denominators,
)
from core.unit_fractions.data import QuestionType as UnitFractionsType
from core.unit_fractions.data import Representation as UnitFractionsRepresentation
from core.unit_fractions.generator import DEFAULT_DENOMINATORS as UNIT_FRACTIONS_DENOMINATORS
from core.unit_fractions.generator import TILE_TYPES as UNIT_FRACTIONS_TILE_TYPES
from core.unit_fractions.generator import (
    count_possible_answers as count_possible_unit_fractions_answers,
)
from core.unit_fractions.generator import generate_unit_fractions_questions
from core.unit_fractions.generator import unaskable_types as unaskable_unit_fractions_types
from core.unit_fractions.representation import (
    QUESTION_TYPE_NAMES as UNIT_FRACTIONS_TYPE_NAMES,
)
from core.unit_fractions.representation import (
    REPRESENTATION_NAMES as UNIT_FRACTIONS_REPRESENTATION_NAMES,
)
from core.unit_fractions.representation import UNIT_FRACTIONS_NAME
from render.pdf.unit_fractions_worksheet import render_unit_fractions_worksheet

from .common import (
    AnswerKey,
    Choice,
    FractionStyleChoice,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    TilePatternChoice,
    Title,
    at_most_one_question_per_tile,
    listed,
    tile_slots,
    too_many_problems,
)


class UnitFractionsTypeChoice(Choice, names=UNIT_FRACTIONS_TYPE_NAMES):
    """The Question types checkboxes."""

    core: UnitFractionsType
    ONE_PART = "one_part", UnitFractionsType.ONE_PART
    CLAIM = "claim", UnitFractionsType.CLAIM
    STATEMENT = "statement", UnitFractionsType.STATEMENT
    SUM = "sum", UnitFractionsType.SUM
    EQUAL_SHARES = "equal_shares", UnitFractionsType.EQUAL_SHARES


class UnitFractionsRepresentationChoice(Choice, names=UNIT_FRACTIONS_REPRESENTATION_NAMES):
    """The Representations checkboxes."""

    core: UnitFractionsRepresentation
    STRIP = "strip", UnitFractionsRepresentation.STRIP
    GRID = "grid", UnitFractionsRepresentation.GRID
    CIRCLE = "circle", UnitFractionsRepresentation.CIRCLE
    OTHER_SHAPE = "other_shape", UnitFractionsRepresentation.OTHER_SHAPE
    GROUP = "group", UnitFractionsRepresentation.GROUP
    NONE = "none", UnitFractionsRepresentation.NONE


class UnitFractionsOptions(HeaderOptions):
    """
    Options for the unit fractions kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = UNIT_FRACTIONS_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. A tiles sheet leaves out the types
    # with no single answer; the page greys them out while tiles are ticked.
    question_types: list[UnitFractionsTypeChoice] = Field(
        list(UnitFractionsTypeChoice),
        min_length=1,
        title="Question types",
    )
    # The pictures each question shows, as its type allows. Equal shares draws squares and
    # rectangles for Grids or Strips, triangles and hexagons for Other shapes, and circles for
    # Circles; No picture writes a sum alone or tells it as a story.
    representations: list[UnitFractionsRepresentationChoice] = Field(
        list(UnitFractionsRepresentationChoice),
        min_length=1,
        title="Representations",
    )
    denominators: str = Field(
        UNIT_FRACTIONS_DENOMINATORS,
        max_length=200,
        title="Denominators",
        description=DENOMINATORS_HINT,
    )
    fraction_styles: list[FractionStyleChoice] = Field(
        list(FractionStyleChoice),
        min_length=1,
        title="Fraction style",
        json_schema_extra={"markup": True},
    )
    black_and_white: bool = Field(False, title="Black and white pictures")  # for photocopying
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines: fractions, sums, statements or "
        "pictures to choose from. The wrong ones are common mistakes, such as counting the "
        "unshaded parts: 1/3 for 1 of 4 equal parts.",
    )
    answer_key: AnswerKey = False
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
    def _questions_can_be_made(self) -> Self:
        try:
            denominators = parse_denominators(self.denominators)
        except ValueError as error:
            raise ValueError(f"denominators: {error}") from None
        types = self.ticked_types()
        representations = self.ticked_representations()
        tiles = self.self_check_tiles
        if tiles and not any(each in UNIT_FRACTIONS_TILE_TYPES for each in types):
            left_out = [UNIT_FRACTIONS_TYPE_NAMES[each] for each in types]
            raise ValueError(
                f"question_types: {listed(left_out)} {'has' if len(left_out) == 1 else 'have'}"
                " no single answer for a tile. Tick another question type, or untick "
                "Self-check tile answers."
            )
        stuck = unaskable_unit_fractions_types(
            types,
            representations,
            denominators,
            multiple_choice=self.multiple_choice,
            distinct_answers=tiles,
        )
        if stuck:
            raise ValueError(f"question_types: {_unit_fractions_stuck(stuck[0], tiles)}")
        if tiles:
            at_most_one_question_per_tile(self.problems)
            possible = count_possible_unit_fractions_answers(types, representations, denominators)
            if self.problems > possible:
                raise too_many_problems(
                    possible,
                    "repeated answers",
                    "choice of question types, representations and denominators",
                    {},
                )
        return self

    def ticked_types(self) -> list[UnitFractionsType]:
        """The ticked question types, each once, in the order of ``QuestionType``."""
        return [choice.core for choice in UnitFractionsTypeChoice if choice in self.question_types]

    def ticked_representations(self) -> list[UnitFractionsRepresentation]:
        """The ticked representations, each once, in the order of ``Representation``."""
        return [
            choice.core
            for choice in UnitFractionsRepresentationChoice
            if choice in self.representations
        ]


def _unit_fractions_stuck(question_type: UnitFractionsType, tiles: bool) -> str:
    """Return why no question of ``question_type`` can be made, and what would allow one."""
    name = UNIT_FRACTIONS_TYPE_NAMES[question_type]
    match question_type:
        case UnitFractionsType.SUM if tiles:
            return (
                f"{name} on a tiles sheet needs No picture ticked and a denominator up to 12: its "
                "answer is the fraction a sum, written alone or in a story, makes. Tick No "
                f"picture, untick Self-check tile answers, or untick {name}."
            )
        case UnitFractionsType.SUM:
            return (
                f"{name} needs a denominator up to 12, and No picture or a ticked representation "
                f"that can show it. Change them, or untick {name}."
            )
        case UnitFractionsType.STATEMENT:
            return (
                f"{name} needs Strips, Grids, Circles or Other shapes ticked, and a denominator "
                "up to 12 they can show cut into equal parts and into unequal parts. Change "
                f"them, or untick {name}."
            )
        case UnitFractionsType.EQUAL_SHARES:
            return (
                f"{name} needs Grids, Strips, Circles or Other shapes ticked (squares and "
                "rectangles, circles, triangles and hexagons), and a denominator from 2 to 8 "
                f"that one of them can be cut into. Change them, or untick {name}."
            )
        case _:
            return (
                f"{name} needs Strips, Grids, Circles, Other shapes or Groups of objects ticked, "
                f"with a denominator they can show. Change them, or untick {name}."
            )


def draw(options: UnitFractionsOptions, out: BinaryIO) -> None:
    render_unit_fractions_worksheet(
        questions=generate_unit_fractions_questions(
            options.problems,
            options.ticked_types(),
            options.ticked_representations(),
            parse_denominators(options.denominators),
            styles=[
                choice.core for choice in FractionStyleChoice if choice in options.fraction_styles
            ],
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
