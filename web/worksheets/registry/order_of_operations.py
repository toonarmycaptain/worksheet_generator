"""Options and PDF adapter for the ``order_of_operations`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.arithmetic_expressions.random_expressions import NumberKind
from core.order_of_operations.data import TILE_TYPES as ORDER_OF_OPERATIONS_TILE_TYPES
from core.order_of_operations.data import GroupSymbols, SheetSettings
from core.order_of_operations.data import QuestionType as OrderOfOperationsType
from core.order_of_operations.generator import (
    generate_order_of_operations_questions,
    tile_answers_limit,
)
from core.order_of_operations.representation import (
    GROUP_SYMBOLS_NAMES,
    LEVEL_NAMES,
    NUMBER_KIND_NAMES,
    ORDER_OF_OPERATIONS_NAME,
)
from core.order_of_operations.representation import (
    QUESTION_TYPE_NAMES as ORDER_OF_OPERATIONS_TYPE_NAMES,
)
from render.pdf.order_of_operations_worksheet import render_order_of_operations_worksheet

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
    too_many_problems,
)


class OrderOfOperationsTypeChoice(Choice, names=ORDER_OF_OPERATIONS_TYPE_NAMES):
    """The Question types checkboxes."""

    core: OrderOfOperationsType
    VALUE = "value", OrderOfOperationsType.VALUE
    NEXT_STEP = "next_step", OrderOfOperationsType.NEXT_STEP
    HAS_VALUE = "has_value", OrderOfOperationsType.HAS_VALUE
    FIRST_OPERATION = "first_operation", OrderOfOperationsType.FIRST_OPERATION
    PARENTHESES = "parentheses", OrderOfOperationsType.PARENTHESES
    FIND_ERROR = "find_error", OrderOfOperationsType.FIND_ERROR


class GroupingChoice(Choice, names=LEVEL_NAMES):
    """The Grouping checkboxes: how deeply an expression's groups nest, as a number of levels."""

    core: int
    NONE = "none", 0
    ONE = "one", 1
    TWO = "two", 2


class GroupSymbolsChoice(Choice, names=GROUP_SYMBOLS_NAMES):
    """The Groups inside groups radio buttons: each way of writing them, as it looks."""

    core: GroupSymbols
    BRACKETS = "brackets", GroupSymbols.BRACKETS
    PARENTHESES = "parentheses", GroupSymbols.PARENTHESES
    MIXED = "mixed", GroupSymbols.MIXED


class NumberKindChoice(Choice, names=NUMBER_KIND_NAMES):
    """The Numbers checkboxes."""

    core: NumberKind
    WHOLE = "whole", NumberKind.WHOLE
    DECIMAL = "decimal", NumberKind.DECIMAL
    FRACTION = "fraction", NumberKind.FRACTION


class OrderOfOperationsOptions(HeaderOptions):
    """
    Options for the order of operations kind, built on the core. There is no seed: every sheet
    is new.
    """

    title: Title = ORDER_OF_OPERATIONS_NAME
    problems: Problems = 10
    # The problems are shared evenly among the ticked types. With tiles, the page greys out the
    # types that have no tiles form.
    question_types: list[OrderOfOperationsTypeChoice] = Field(
        list(OrderOfOperationsTypeChoice),
        min_length=1,
        title="Question types",
    )
    # Each problem's drawn from those ticked. The parentheses and which-has-the-value questions
    # need a group, so with only No grouping ticked they have one level.
    grouping: list[GroupingChoice] = Field(
        [GroupingChoice.ONE, GroupingChoice.TWO],
        min_length=1,
        title="Grouping",
    )
    group_symbols: GroupSymbolsChoice = Field(
        GroupSymbolsChoice.BRACKETS,
        title="Groups inside groups",
        json_schema_extra={"input": "radio"},
    )
    implied: bool = Field(True, title="Multiplication without a sign: 3(25 + 19)")
    # Fractions are in about 1 problem in 10, decimals in about 1 in 3 of the rest, when whole
    # numbers are ticked too.
    numbers: list[NumberKindChoice] = Field(
        list(NumberKindChoice),
        min_length=1,
        title="Numbers",
    )
    # The label says enough, so the page shows the description only on mouseover.
    largest_number: int = Field(
        50,
        ge=10,
        le=1_000,
        title="Largest number in an expression",
        description="Answers and later steps can be larger: 25(5) \N{MULTIPLICATION SIGN} 12 = "
        "1,500.",
        json_schema_extra={"mouseover": True},
    )
    largest_multiplier: int = Field(
        12,
        ge=2,
        le=99,
        title="Largest multiplier or divisor",
        description="The smaller number in each multiplication, and every divisor, is at most "
        "this.",
        json_schema_extra={"mouseover": True},
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of answer lines. The wrong ones are common "
        "mistakes, such as working left to right or ignoring the parentheses.",
    )
    answer_key: AnswerKey = False
    # Tiles ask forms of the questions whose answer is a number, and add an answer bank page.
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
        # With tiles, an answer must be a number the question doesn't print, and no two answers
        # are the same: "How many have the value?" alone has only 0 to 4.
        if self.self_check_tiles:
            types = _order_of_operations_types(self.question_types)
            without = [
                ORDER_OF_OPERATIONS_TYPE_NAMES[each]
                for each in types
                if each not in ORDER_OF_OPERATIONS_TILE_TYPES
            ]
            if without:
                raise ValueError(
                    f"question_types: {listed(without)} can't be asked with self-check tiles"
                )
            at_most_one_question_per_tile(self.problems)
            limit = tile_answers_limit(types)
            if limit is not None and self.problems > limit:
                raise too_many_problems(limit, "repeated answers", "choice of question types", {})
        return self

    def settings(self) -> SheetSettings:
        """The sheet settings these options describe, as the generator takes them."""
        return SheetSettings(
            levels=tuple(choice.core for choice in self.grouping),
            numbers=tuple(choice.core for choice in NumberKindChoice if choice in self.numbers),
            symbols=self.group_symbols.core,
            implied=self.implied,
            largest_number=self.largest_number,
            largest_multiplier=self.largest_multiplier,
        )


def _order_of_operations_types(
    ticked: Sequence[OrderOfOperationsTypeChoice],
) -> list[OrderOfOperationsType]:
    """Return the ticked question types, each once, in the menu's order."""
    return [choice.core for choice in OrderOfOperationsTypeChoice if choice in ticked]


def draw(options: OrderOfOperationsOptions, out: BinaryIO) -> None:
    render_order_of_operations_worksheet(
        questions=generate_order_of_operations_questions(
            options.problems,
            _order_of_operations_types(options.question_types),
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
