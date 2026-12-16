"""Options and PDF adapter for the ``numerical_patterns`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    TILE_TYPES,
    Blanks,
    PatternQuestion,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.generator import (
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    count_possible_answers,
    generate_numerical_patterns_questions,
)
from core.numerical_patterns.representation import NUMERICAL_PATTERNS_NAME, QUESTION_TYPE_NAMES
from render.pdf.numerical_patterns_worksheet import render_numerical_patterns_worksheet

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
    smallest_raise,
    tile_slots,
    too_many_problems,
)

# The number limits' maximums. The largest number's minimum, 12, leaves y = 2x and y = x + 1
# several pairs each.
LARGEST_NUMBER = 999
LARGEST_ADDEND = 999
LARGEST_FACTOR = 99


class QuestionTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes."""

    core: QuestionType
    TABLE = "table", QuestionType.TABLE
    GRAPH = "graph", QuestionType.GRAPH


class RuleGivenChoice(Choice):
    """The Rule given as checkboxes."""

    core: RuleGiven
    EQUATION = "equation", RuleGiven.EQUATION, "Equation"
    STORY = "story", RuleGiven.STORY, "Story and equation"
    GRAPH = "graph", RuleGiven.GRAPH, "Graph and equation"
    STORY_GRAPH = "story_graph", RuleGiven.STORY_GRAPH, "Graph of a story"


class TableFormChoice(Choice):
    """The Tables shown as checkboxes."""

    core: TableForm
    DOWN = "down", TableForm.DOWN, "Down the page"
    ACROSS = "across", TableForm.ACROSS, "Across the page"
    LISTS = "lists", TableForm.LISTS, "List X and List Y"


class RuleChoice(Choice):
    """
    The Rules checkboxes, meaning the rule's operation. Named ``operations`` on the page, so the
    largest number added and the largest multiplier show only while theirs is ticked.
    """

    core: Operation
    MULTIPLY = "multiply", Operation.MULTIPLY, "y = ax"
    ADD = "add", Operation.ADD, "y = x + a"


class RulePlacesChoice(Choice):
    """The Numbers in the rule checkboxes, meaning the rule number's decimal places."""

    core: int
    WHOLE = "whole", 0, "Whole numbers"
    TENTHS = "tenths", 1, "Tenths"
    HUNDREDTHS = "hundredths", 2, "Hundredths"


class BlanksChoice(Choice):
    """The Missing numbers checkboxes."""

    core: Blanks
    Y = "y", Blanks.Y, "Some y-values"
    X = "x", Blanks.X, "Some x-values"
    X_AND_Y = "x_and_y", Blanks.X_AND_Y, "Some of each"
    EVERY_Y = "every_y", Blanks.EVERY_Y, "Every y-value"


class NumericalPatternsOptions(HeaderOptions):
    """
    Options for the numerical patterns kind, built on the core. There is no seed: every sheet
    is new.
    """

    title: Title = NUMERICAL_PATTERNS_NAME
    problems: Problems = 6
    # The problems are shared evenly among the ticked types. Tiles ask tables only, so the page
    # greys out Graphs while they're ticked.
    question_types: list[QuestionTypeChoice] = Field(
        list(QuestionTypeChoice), min_length=1, title="Question types"
    )
    # A graph giving the rule is for tables only: the page greys those out while Tables isn't
    # ticked. Graphs take the others.
    given: list[RuleGivenChoice] = Field(list(RuleGivenChoice), min_length=1, title="Rule given as")
    # Tables only, and List X and List Y for multiple choice only: the page hides the group
    # while Tables isn't ticked, and greys out the lists without multiple choice.
    forms: list[TableFormChoice] = Field(
        list(TableFormChoice), min_length=1, title="Tables shown as"
    )
    operations: list[RuleChoice] = Field(list(RuleChoice), min_length=1, title="Rules")
    # Each shows under the rules, only while its rule is ticked.
    largest_addend: int = Field(
        DEFAULT_LARGEST_ADDEND,
        ge=1,
        le=LARGEST_ADDEND,
        title="Largest number added",
        json_schema_extra={"under": "operations", "operations": ["add"]},
    )
    largest_factor: int = Field(
        DEFAULT_LARGEST_FACTOR,
        ge=2,
        le=LARGEST_FACTOR,
        title="Largest multiplier",
        json_schema_extra={"under": "operations", "operations": ["multiply"]},
    )
    rule_places: list[RulePlacesChoice] = Field(
        list(RulePlacesChoice), min_length=1, title="Numbers in the rule"
    )
    # Tables only, while Hundredths is ticked: a graph's rule lands on whole or half units.
    any_hundredths: bool = Field(
        False,
        title="Any hundredths",
        description="Rules such as y = 4.01x as well as those ending in 5, such as y = 0.25x.",
    )
    # Tables only.
    decimal_x: bool = Field(False, title="Decimal x-values")
    # Tables to complete only: the page hides it while Tables isn't ticked or multiple choice
    # is, and greys out Every y-value while tiles are ticked.
    blanks: list[BlanksChoice] = Field(list(BlanksChoice), min_length=1, title="Missing numbers")
    # Tables to complete only, as blanks, and not with tiles, which bring their own bank.
    number_bank: bool = Field(
        True,
        title="Number bank",
        description="The missing numbers to choose from, with a few wrong ones.",
    )
    # The label says enough, so the page shows the description only on mouseover.
    largest_number: int = Field(
        DEFAULT_LARGEST_NUMBER,
        ge=12,
        le=LARGEST_NUMBER,
        title="Largest number",
        description="Every x and y in every table and graph is at most this; a wrong choice's "
        "may be a little more.",
        json_schema_extra={"mouseover": True},
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered tables or graphs to choose from, instead of tables to complete "
        "and points to plot.",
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
    def _tile_types(self) -> Self:
        if not self.self_check_tiles:
            return self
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
        if set(self.blanks) == {BlanksChoice.EVERY_Y}:
            raise ValueError(
                "blanks: self-check tiles leave one number out of each table. Tick "
                f"{_or_listed([BlanksChoice.Y, BlanksChoice.X, BlanksChoice.X_AND_Y])}."
            )
        return self

    @model_validator(mode="after")
    def _forms_for_tables(self) -> Self:
        if (
            QuestionTypeChoice.TABLE in self.question_types
            and not self.multiple_choice
            and set(self.forms) == {TableFormChoice.LISTS}
        ):
            raise ValueError(
                f"forms: {TableFormChoice.LISTS.label} is for multiple choice. Tick "
                f"{_or_listed([TableFormChoice.DOWN, TableFormChoice.ACROSS])}."
            )
        return self

    @model_validator(mode="after")
    def _graphs_given_another_way(self) -> Self:
        if QuestionTypeChoice.GRAPH in self.question_types and all(
            choice.core in GRAPH_GIVENS for choice in self.given
        ):
            raise ValueError(
                "given: a graph to choose or points to plot needs the rule given another way. "
                f"Tick {_or_listed([RuleGivenChoice.EQUATION, RuleGivenChoice.STORY])}."
            )
        return self

    @model_validator(mode="after")
    def _graphed_rules(self) -> Self:
        # A graph's rule lands on whole or half units, so y = x + a never has hundredths.
        drawn = self._graphs_drawn()
        if (
            drawn
            and set(self.operations) == {RuleChoice.ADD}
            and set(self.rule_places) == {RulePlacesChoice.HUNDREDTHS}
        ):
            raise ValueError(
                f"rule_places: a graph of {RuleChoice.ADD.label} has no hundredths in its rule. "
                f"Tick {_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}, or "
                f"untick {listed(drawn)}."
            )
        return self

    @model_validator(mode="after")
    def _decimal_x_room(self) -> Self:
        # Hundredths are the grade's last place, and y = ax with a hundredths rule leaves x none.
        if (
            QuestionTypeChoice.TABLE in self.question_types
            and self.decimal_x
            and set(self.operations) == {RuleChoice.MULTIPLY}
            and set(self.rule_places) == {RulePlacesChoice.HUNDREDTHS}
        ):
            raise ValueError(
                f"decimal_x: {RuleChoice.MULTIPLY.label} with hundredths in the rule leaves no "
                "place for decimal x-values. Tick "
                f"{_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}, or untick "
                "Decimal x-values."
            )
        return self

    @model_validator(mode="after")
    def _can_be_made(self) -> Self:
        # Any refusal the core has that the checks above don't foresee, such as limits leaving
        # no rule, without drawing a question, so it's a 422 and not a 500.
        try:
            self.questions(0)
        except ValueError as error:
            raise ValueError(f"largest_number: {error}") from None
        return self

    @model_validator(mode="after")
    def _enough_different_answers(self) -> Self:
        # With tiles, each table leaves out one number, and no two tables the same one. Small
        # limits can run short, such as y = 2x up to 12.
        if not self.self_check_tiles:
            return self
        operations = [choice.core for choice in RuleChoice if choice in self.operations]
        rule_places = [choice.core for choice in RulePlacesChoice if choice in self.rule_places]
        given = [choice.core for choice in RuleGivenChoice if choice in self.given]
        blanks = [choice.core for choice in BlanksChoice if choice in self.blanks]

        def possible_with(largest_number: int, largest_addend: int, largest_factor: int) -> int:
            return count_possible_answers(
                self.problems,
                operations=operations,
                rule_places=rule_places,
                given=given,
                blanks=blanks,
                decimal_x=self.decimal_x,
                any_hundredths=self.any_hundredths,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
            )

        number, addend, factor = self.largest_number, self.largest_addend, self.largest_factor
        possible = possible_with(number, addend, factor)
        if self.problems <= possible:
            return self
        # Each limit the ticked rules use, by its label, with the smallest raise that would do;
        # the page hides the others, so they aren't suggested.
        raises: dict[str, int | None] = {
            "largest number": smallest_raise(
                lambda value: possible_with(value, addend, factor),
                self.problems,
                number,
                LARGEST_NUMBER,
            )
        }
        if Operation.ADD in operations:
            raises["largest number added"] = smallest_raise(
                lambda value: possible_with(number, value, factor),
                self.problems,
                addend,
                LARGEST_ADDEND,
            )
        if Operation.MULTIPLY in operations:
            raises["largest multiplier"] = smallest_raise(
                lambda value: possible_with(number, addend, value),
                self.problems,
                factor,
                LARGEST_FACTOR,
            )
        limits = "choice of rules, missing numbers and largest numbers"
        raise too_many_problems(possible, "repeated answers", limits, raises)

    def _graphs_drawn(self) -> list[str]:
        """
        Return the labels of the ticks that draw a graph of a rule: Graphs, and a way of giving
        the rule as a graph while Tables is ticked.
        """
        drawn = []
        if QuestionTypeChoice.GRAPH in self.question_types:
            drawn.append(QuestionTypeChoice.GRAPH.label)
        if QuestionTypeChoice.TABLE in self.question_types:
            drawn += [
                choice.label
                for choice in RuleGivenChoice
                if choice in self.given and choice.core in GRAPH_GIVENS
            ]
        return drawn

    def questions(self, count: int) -> list[PatternQuestion]:
        """
        Return ``count`` questions these options describe, as the core makes them; with 0,
        none, but every refusal the core has for these options is raised.
        """
        return generate_numerical_patterns_questions(
            count,
            [choice.core for choice in QuestionTypeChoice if choice in self.question_types],
            operations=[choice.core for choice in RuleChoice if choice in self.operations],
            rule_places=[choice.core for choice in RulePlacesChoice if choice in self.rule_places],
            given=[choice.core for choice in RuleGivenChoice if choice in self.given],
            blanks=[choice.core for choice in BlanksChoice if choice in self.blanks],
            forms=[choice.core for choice in TableFormChoice if choice in self.forms],
            multiple_choice=self.multiple_choice,
            number_bank=self.number_bank,
            decimal_x=self.decimal_x,
            any_hundredths=self.any_hundredths,
            distinct_answers=self.self_check_tiles,
            largest_number=self.largest_number,
            largest_addend=self.largest_addend,
            largest_factor=self.largest_factor,
        )


def _or_listed(choices: Sequence[Choice]) -> str:
    """Return the labels of ``choices`` as alternatives in a sentence: "A, B or C"."""
    labels = [choice.label for choice in choices]
    return " or ".join(filter(None, (", ".join(labels[:-1]), labels[-1])))


def draw(options: NumericalPatternsOptions, out: BinaryIO) -> None:
    render_numerical_patterns_worksheet(
        questions=options.questions(options.problems),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )
