"""Options and PDF adapter for the ``naming_fractions`` kind."""

from __future__ import annotations

from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.fraction_models.denominators import (
    DEFAULT_DENOMINATORS,
    DENOMINATORS_HINT,
    parse_denominators,
)
from core.naming_fractions.data import QuestionType as NamingFractionsType
from core.naming_fractions.data import Representation as NamingFractionsRepresentation
from core.naming_fractions.generator import (
    count_possible_answers as count_possible_naming_fractions_answers,
)
from core.naming_fractions.generator import (
    generate_naming_fractions_questions,
    unaskable_types,
)
from core.naming_fractions.representation import NAMING_FRACTIONS_NAME
from core.naming_fractions.representation import (
    QUESTION_TYPE_NAMES as NAMING_FRACTIONS_TYPE_NAMES,
)
from core.naming_fractions.representation import (
    REPRESENTATION_NAMES as NAMING_FRACTIONS_REPRESENTATION_NAMES,
)
from render.pdf.naming_fractions_worksheet import render_naming_fractions_worksheet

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
    tile_slots,
    too_many_problems,
)


class NamingFractionsTypeChoice(Choice, names=NAMING_FRACTIONS_TYPE_NAMES):
    """The Question types checkboxes."""

    core: NamingFractionsType
    NAME = "name", NamingFractionsType.NAME
    SHADE = "shade", NamingFractionsType.SHADE
    SHARE = "share", NamingFractionsType.SHARE
    DRAW_SHARES = "draw_shares", NamingFractionsType.DRAW_SHARES


class NamingFractionsRepresentationChoice(Choice, names=NAMING_FRACTIONS_REPRESENTATION_NAMES):
    """The Representations checkboxes: the pictures named, shaded and shared."""

    core: NamingFractionsRepresentation
    STRIP = "strip", NamingFractionsRepresentation.STRIP
    GRID = "grid", NamingFractionsRepresentation.GRID
    CIRCLE = "circle", NamingFractionsRepresentation.CIRCLE
    OTHER_SHAPE = "other_shape", NamingFractionsRepresentation.OTHER_SHAPE
    GROUP = "group", NamingFractionsRepresentation.GROUP


class NamingFractionsOptions(HeaderOptions):
    """
    Options for the naming fractions kind, built on the core. There is no seed: every sheet is
    new.
    """

    title: Title = NAMING_FRACTIONS_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types.
    question_types: list[NamingFractionsTypeChoice] = Field(
        list(NamingFractionsTypeChoice),
        min_length=1,
        title="Question types",
    )
    # The pictures named, shaded and shared; drawing the shares cuts a whole, never a group.
    representations: list[NamingFractionsRepresentationChoice] = Field(
        list(NamingFractionsRepresentationChoice),
        min_length=1,
        title="Representations",
    )
    denominators: str = Field(
        DEFAULT_DENOMINATORS, max_length=200, title="Denominators", description=DENOMINATORS_HINT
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
        description="Lettered choices instead of answer lines, and four pictures to choose from "
        "for shading. The wrong ones are common mistakes, such as the unshaded parts over the "
        "whole.",
    )
    answer_key: AnswerKey = False
    # Tiles add an answer bank page, where a shading question's answer is a picture.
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
        stuck = unaskable_types(types, representations, denominators, self.self_check_tiles)
        if stuck:
            raise ValueError(f"question_types: {_naming_fractions_stuck(stuck[0])}")
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
            possible = count_possible_naming_fractions_answers(types, representations, denominators)
            if self.problems > possible:
                raise too_many_problems(
                    possible,
                    "repeated answers",
                    "choice of question types, representations and denominators",
                    {},
                )
        return self

    def ticked_types(self) -> list[NamingFractionsType]:
        """The ticked question types, each once, in the order of ``QuestionType``."""
        return [
            choice.core for choice in NamingFractionsTypeChoice if choice in self.question_types
        ]

    def ticked_representations(self) -> list[NamingFractionsRepresentation]:
        """The ticked representations, each once, in the order of ``Representation``."""
        return [
            choice.core
            for choice in NamingFractionsRepresentationChoice
            if choice in self.representations
        ]


def _naming_fractions_stuck(question_type: NamingFractionsType) -> str:
    """Return why no question of ``question_type`` can be made, and what would allow one."""
    name = NAMING_FRACTIONS_TYPE_NAMES[question_type]
    match question_type:
        case NamingFractionsType.SHARE:
            return (
                f"{name} needs a denominator with a factor from 2 to 8, and Groups of objects or "
                "a representation that can show it. Change the denominators or representations, "
                f"or untick {name}."
            )
        case NamingFractionsType.DRAW_SHARES:
            return (
                f"{name} needs a denominator from 2 to 8, and Strips, Grids, Circles or Other "
                f"shapes ticked: a group of objects isn't cut. Change them, or untick {name}."
            )
        case _:
            return (
                f"{name} needs a ticked representation that can show one of the denominators. "
                f"Change the denominators or representations, or untick {name}."
            )


def draw(options: NamingFractionsOptions, out: BinaryIO) -> None:
    render_naming_fractions_worksheet(
        questions=generate_naming_fractions_questions(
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
