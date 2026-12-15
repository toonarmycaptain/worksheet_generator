"""Options and PDF adapter for the ``word_problem_equations`` kind."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.word_problem_equations.data import CENTS_TYPES, NumberKind, SheetSettings, VariablePlace
from core.word_problem_equations.data import TILE_TYPES as WORD_PROBLEM_EQUATIONS_TILE_TYPES
from core.word_problem_equations.data import QuestionType as WordProblemEquationsType
from core.word_problem_equations.generator import (
    FEWEST_STORIES,
    generate_word_problem_equation_questions,
    story_counts,
)
from core.word_problem_equations.representation import (
    NUMBER_KIND_NAMES,
    VARIABLE_PLACE_NAMES,
    WORD_PROBLEM_EQUATIONS_NAME,
)
from core.word_problem_equations.representation import (
    QUESTION_TYPE_NAMES as WORD_PROBLEM_EQUATIONS_TYPE_NAMES,
)
from render.pdf.word_problem_equations_worksheet import render_word_problem_equations_worksheet

from .common import (
    AnswerKey,
    Choice,
    GroupSymbolsChoice,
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
)

LARGEST_NUMBER = 9_999_999  # the field's highest: a 7-digit number, as the items' tables show


class WordProblemEquationsTypeChoice(Choice, names=WORD_PROBLEM_EQUATIONS_TYPE_NAMES):
    """The Question types checkboxes."""

    core: WordProblemEquationsType
    EQUATION = "equation", WordProblemEquationsType.EQUATION
    OPERATION_BOXES = "operation_boxes", WordProblemEquationsType.OPERATION_BOXES
    VALUE = "value", WordProblemEquationsType.VALUE
    STORY_VALUE = "story_value", WordProblemEquationsType.STORY_VALUE
    WRITE_AND_SOLVE = "write_and_solve", WordProblemEquationsType.WRITE_AND_SOLVE
    RESULT_EXPRESSION = "result_expression", WordProblemEquationsType.RESULT_EXPRESSION


class OperationCountChoice(Choice):
    """The Operations in each equation checkboxes, meaning a number of operations."""

    core: int
    TWO = "2", 2, "2"
    THREE = "3", 3, "3"
    FOUR = "4", 4, "4"


class VariablePlaceChoice(Choice, names=VARIABLE_PLACE_NAMES):
    """The Variable checkboxes: where the unknown sits in the equation."""

    core: VariablePlace
    ALONE = "alone", VariablePlace.ALONE
    INSIDE = "inside", VariablePlace.INSIDE


class StoryNumbersChoice(Choice, names=NUMBER_KIND_NAMES):
    """The Numbers checkboxes."""

    core: NumberKind
    WHOLE = "whole", NumberKind.WHOLE
    CENTS = "cents", NumberKind.CENTS


class WordProblemEquationsOptions(HeaderOptions):
    """
    Options for the equations for word problems kind, built on the core. There is no seed:
    every sheet is new.
    """

    title: Title = WORD_PROBLEM_EQUATIONS_NAME
    problems: Problems = 8
    # The problems are shared evenly among the ticked types. With tiles, the page greys out the
    # types that have no tiles form.
    question_types: list[WordProblemEquationsTypeChoice] = Field(
        list(WordProblemEquationsTypeChoice),
        min_length=1,
        title="Question types",
    )
    # Each problem's number of operations and variable place is drawn from those ticked.
    operations: list[OperationCountChoice] = Field(
        list(OperationCountChoice),
        min_length=1,
        title="Operations in each equation",
    )
    # The expression for a result shows no variable, so it uses stories with the variable alone.
    variable_places: list[VariablePlaceChoice] = Field(
        list(VariablePlaceChoice),
        min_length=1,
        title="Variable",
    )
    group_symbols: GroupSymbolsChoice = Field(
        GroupSymbolsChoice.BRACKETS,
        title="Groups inside groups",
        json_schema_extra={"input": "radio"},
    )
    # Cents are in about 1 money story in 3 when whole numbers are ticked too, and only in the
    # types whose equation is shown or not asked for (core's CENTS_TYPES).
    numbers: list[StoryNumbersChoice] = Field(
        list(StoryNumbersChoice),
        min_length=1,
        title="Numbers",
    )
    # The label says enough, so the page shows the description only on mouseover.
    largest_number: int = Field(
        2_000,
        ge=50,
        le=LARGEST_NUMBER,
        title="Largest number",
        description="Every number in a story, its equation and the working is at most this.",
        json_schema_extra={"mouseover": True},
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines. The wrong ones are common "
        "mistakes, such as a sign the wrong way round or parentheses in the wrong place.",
    )
    answer_key: AnswerKey = False
    # Tiles ask the types whose answer is the variable's value, and add an answer bank page.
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
    def _tile_types(self) -> Self:
        if self.self_check_tiles:
            without = [
                WORD_PROBLEM_EQUATIONS_TYPE_NAMES[each]
                for each in _word_problem_equations_types(self.question_types)
                if each not in WORD_PROBLEM_EQUATIONS_TILE_TYPES
            ]
            if without:
                raise ValueError(
                    f"question_types: {listed(without)} can't be asked with self-check tiles"
                )
            at_most_one_question_per_tile(self.problems)
        return self

    @model_validator(mode="after")
    def _whole_number_types(self) -> Self:
        if StoryNumbersChoice.WHOLE not in self.numbers:
            whole_only = [
                WORD_PROBLEM_EQUATIONS_TYPE_NAMES[each]
                for each in _word_problem_equations_types(self.question_types)
                if each not in CENTS_TYPES
            ]
            if whole_only:
                verb = "uses" if len(whole_only) == 1 else "use"
                raise ValueError(
                    f"numbers: {listed(whole_only)} {verb} whole numbers only. Tick Whole numbers."
                )
        return self

    @model_validator(mode="after")
    def _enough_stories(self) -> Self:
        # Each type needs a few stories whose numbers fit, so a sheet doesn't tell one story
        # over and over. Raising the largest number helps only if the ticks allow enough.
        settings = self.settings()
        short = [
            each
            for each in _word_problem_equations_types(self.question_types)
            if story_counts(each, settings)[1] < FEWEST_STORIES
        ]
        if not short:
            return self
        raises = [
            smallest_raise(
                _stories_fitting(each, settings),
                FEWEST_STORIES,
                self.largest_number,
                LARGEST_NUMBER,
            )
            for each in short
        ]
        names = listed([WORD_PROBLEM_EQUATIONS_TYPE_NAMES[each] for each in short])
        if None not in raises:
            raise_to = max(each for each in raises if each is not None)
            raise ValueError(
                f"largest_number: too few stories fit {self.largest_number:,} for {names}. "
                f"Raise it to {raise_to:,}."
            )
        raise ValueError(
            f"question_types: too few stories fit these ticks for {names}. "
            f"Tick {self._more_ticks(short)}."
        )

    def _more_ticks(self, short: Sequence[WordProblemEquationsType]) -> str:
        """
        Return the ticks that would let ``short``'s types tell more stories, in a sentence:
        Whole numbers, another number of operations, another place for the variable, each only
        if something there is unticked; the variable's place doesn't change the result
        expression's stories.
        """
        ticks = []
        if StoryNumbersChoice.WHOLE not in self.numbers:
            ticks.append("Whole numbers")
        if len(set(self.operations)) < len(OperationCountChoice):
            ticks.append("another number of operations")
        variable_matters = any(
            each is not WordProblemEquationsType.RESULT_EXPRESSION for each in short
        )
        if variable_matters and len(set(self.variable_places)) < len(VariablePlaceChoice):
            ticks.append("another place for the variable")
        return " or ".join(filter(None, (", ".join(ticks[:-1]), ticks[-1])))

    def settings(self) -> SheetSettings:
        """The sheet settings these options describe, as the generator takes them."""
        return SheetSettings(
            operations=tuple(
                choice.core for choice in OperationCountChoice if choice in self.operations
            ),
            variable_places=tuple(
                choice.core for choice in VariablePlaceChoice if choice in self.variable_places
            ),
            numbers=tuple(choice.core for choice in StoryNumbersChoice if choice in self.numbers),
            symbols=self.group_symbols.core,
            largest_number=self.largest_number,
        )


def _word_problem_equations_types(
    ticked: Sequence[WordProblemEquationsTypeChoice],
) -> list[WordProblemEquationsType]:
    """Return the ticked question types, each once, in the menu's order."""
    return [choice.core for choice in WordProblemEquationsTypeChoice if choice in ticked]


def _stories_fitting(
    question_type: WordProblemEquationsType, settings: SheetSettings
) -> Callable[[int], int]:
    """
    Return the function giving, for a largest number, how many stories ``question_type`` may
    tell under ``settings``' ticks with that largest number.
    """
    return lambda limit: story_counts(question_type, replace(settings, largest_number=limit))[1]


def draw(options: WordProblemEquationsOptions, out: BinaryIO) -> None:
    render_word_problem_equations_worksheet(
        questions=generate_word_problem_equation_questions(
            options.problems,
            _word_problem_equations_types(options.question_types),
            options.settings(),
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
