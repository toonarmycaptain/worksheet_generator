"""Options and PDF adapter for the ``sorting_figures`` kind."""

from __future__ import annotations

from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.sorting_figures.data import Drawn as SortingFiguresDrawn
from core.sorting_figures.data import QuestionType as SortingFiguresType
from core.sorting_figures.generator import TILE_TYPES as SORTING_FIGURES_TILE_TYPES
from core.sorting_figures.generator import TYPE_DRAWN as SORTING_FIGURES_TYPE_DRAWN
from core.sorting_figures.generator import can_make as can_make_sorting_figures
from core.sorting_figures.generator import (
    count_possible_answers as count_possible_sorting_figures_answers,
)
from core.sorting_figures.generator import generate_sorting_figures_questions
from core.sorting_figures.representation import DRAWN_NAMES as SORTING_FIGURES_DRAWN_NAMES
from core.sorting_figures.representation import (
    QUESTION_TYPE_NAMES as SORTING_FIGURES_TYPE_NAMES,
)
from core.sorting_figures.representation import SORTING_FIGURES_NAME
from render.pdf.sorting_figures_worksheet import render_sorting_figures_worksheet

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
    tile_slots,
)


class SortingFiguresTypeChoice(Choice, names=SORTING_FIGURES_TYPE_NAMES):
    """The Question types checkboxes."""

    core: SortingFiguresType
    NAME = "name", SortingFiguresType.NAME
    LISTS = "lists", SortingFiguresType.LISTS
    HOW_MANY = "how_many", SortingFiguresType.HOW_MANY
    STATEMENTS = "statements", SortingFiguresType.STATEMENTS
    WHICH_FITS = "which_fits", SortingFiguresType.WHICH_FITS
    OBJECTS = "objects", SortingFiguresType.OBJECTS
    COUNT_PARTS = "count_parts", SortingFiguresType.COUNT_PARTS
    FLAT_OR_SOLID = "flat_or_solid", SortingFiguresType.FLAT_OR_SOLID
    TABLE = "table", SortingFiguresType.TABLE
    CHECKS = "checks", SortingFiguresType.CHECKS
    SORTING_RULE = "sorting_rule", SortingFiguresType.SORTING_RULE
    SORT = "sort", SortingFiguresType.SORT
    CUT = "cut", SortingFiguresType.CUT
    GROUPS = "groups", SortingFiguresType.GROUPS


class SortingFiguresDrawnChoice(Choice, names=SORTING_FIGURES_DRAWN_NAMES):
    """The Figures shown checkboxes."""

    core: SortingFiguresDrawn
    FLAT = "flat", SortingFiguresDrawn.FLAT
    SOLIDS = "solids", SortingFiguresDrawn.SOLIDS
    OBJECTS = "objects", SortingFiguresDrawn.OBJECTS


# each core member's choice, to name it in a message
_TYPE_CHOICES = {choice.core: choice for choice in SortingFiguresTypeChoice}
_DRAWN_CHOICES = {choice.core: choice for choice in SortingFiguresDrawnChoice}


class SortingFiguresOptions(HeaderOptions):
    """
    Options for the sorting figures kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = SORTING_FIGURES_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. A tiles sheet leaves out the types
    # with no single answer; the page greys them out while tiles are ticked.
    question_types: list[SortingFiguresTypeChoice] = Field(
        list(SortingFiguresTypeChoice),
        min_length=1,
        title="Question types",
    )
    drawn: list[SortingFiguresDrawnChoice] = Field(
        list(SortingFiguresDrawnChoice),
        min_length=1,
        title="Figures shown",
        description="Real objects, such as a can or a tent, stand in for solids.",
    )
    turn_figures: bool = Field(
        True,
        title="Turn flat shapes",
        description="Flat shapes are turned and flipped, such as a square standing on a corner. "
        "Untick to stand each on one of its sides. Solids are always shown in mixed positions.",
    )
    word_list: bool = Field(
        True,
        title="Word list",
        description="Each page with a name to write lists the names to copy.",
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines: names, counts, lists, statements, "
        "figures or tables to choose from. The wrong ones are common mistakes, such as calling "
        "a triangular prism a triangular pyramid.",
    )
    answer_key: AnswerKey = False
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @model_validator(mode="after")
    def _tiles_are_available(self) -> Self:
        # Not built for multiple choice, as on the other sheets. Runs first, so a request with
        # both is told so before anything else.
        if self.self_check_tiles and self.multiple_choice:
            raise ValueError("self_check_tiles: not available with multiple choice")
        return self

    @model_validator(mode="after")
    def _types_can_be_shown(self) -> Self:
        drawn = self.ticked_drawn()
        for each in self.ticked_types():
            if can_make_sorting_figures(each, drawn):
                continue
            name = _TYPE_CHOICES[each].label
            needed = [_DRAWN_CHOICES[kind].label for kind in SORTING_FIGURES_TYPE_DRAWN[each]]
            if each is SortingFiguresType.FLAT_OR_SOLID:
                needs = f"both {listed(needed)}"
            else:
                needs = " or ".join(needed)
            raise ValueError(
                f"drawn: {name} needs {needs} ticked under Figures shown. Tick "
                f"{'them' if each is SortingFiguresType.FLAT_OR_SOLID else 'one'}, or untick "
                f"{name}."
            )
        return self

    @model_validator(mode="after")
    def _questions_can_be_made(self) -> Self:
        if not self.self_check_tiles:
            return self
        types = self.ticked_types()
        if not any(each in SORTING_FIGURES_TILE_TYPES for each in types):
            left_out = [_TYPE_CHOICES[each].label for each in types]
            raise ValueError(
                f"question_types: {listed(left_out)} {'has' if len(left_out) == 1 else 'have'}"
                " no single answer for a tile. Tick another question type, or untick "
                "Self-check tile answers."
            )
        at_most_one_question_per_tile(self.problems)
        possible = count_possible_sorting_figures_answers(types, self.ticked_drawn())
        if self.problems > possible:
            raise ValueError(
                f"problems: at most {possible} without repeated answers for that choice of "
                f"question types and figures shown. Lower problems to {possible}."
            )
        return self

    def ticked_types(self) -> list[SortingFiguresType]:
        """The ticked question types, each once, in the menu's order."""
        return [choice.core for choice in SortingFiguresTypeChoice if choice in self.question_types]

    def ticked_drawn(self) -> list[SortingFiguresDrawn]:
        """The ticked kinds of figure to show, each once, in the menu's order."""
        return [choice.core for choice in SortingFiguresDrawnChoice if choice in self.drawn]


def draw(options: SortingFiguresOptions, out: BinaryIO) -> None:
    render_sorting_figures_worksheet(
        questions=generate_sorting_figures_questions(
            options.problems,
            options.ticked_types(),
            options.ticked_drawn(),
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
        word_list_shown=options.word_list,
    )
