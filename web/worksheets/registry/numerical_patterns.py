"""Options and PDF adapter for the ``numerical_patterns`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    GRAPHS_SHOWN,
    TABLES_SHOWN,
    TILE_TYPES,
    Blanks,
    PatternQuestion,
    PatternShown,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.generator import (
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    count_possible_answers,
)
from core.numerical_patterns.kinds import TABLE_GIVENS
from core.numerical_patterns.representation import NUMERICAL_PATTERNS_NAME, QUESTION_TYPE_NAMES
from core.numerical_patterns.sheet import generate_numerical_patterns_questions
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
    KIND = "kind", QuestionType.KIND


class RuleGivenChoice(Choice):
    """The Rule given as checkboxes."""

    core: RuleGiven
    EQUATION = "equation", RuleGiven.EQUATION, "Equation"
    STORY = "story", RuleGiven.STORY, "Story and equation"
    GRAPH = "graph", RuleGiven.GRAPH, "Graph and equation"
    STORY_GRAPH = "story_graph", RuleGiven.STORY_GRAPH, "Graph of a story"


class PatternShownChoice(Choice):
    """The Pattern shown as checkboxes, for questions on a pattern's kind."""

    core: PatternShown
    TABLE = "table", PatternShown.TABLE, "Table"
    STORY_TABLE = "story_table", PatternShown.STORY_TABLE, "Table from a story"
    GRAPH = "graph", PatternShown.GRAPH, "Graph"
    STORY_GRAPH = "story_graph", PatternShown.STORY_GRAPH, "Graph of a story"


class TableFormChoice(Choice):
    """The Tables shown as checkboxes."""

    core: TableForm
    DOWN = "down", TableForm.DOWN, "Down the page"
    ACROSS = "across", TableForm.ACROSS, "Across the page"
    LISTS = "lists", TableForm.LISTS, "Mapping diagram"


class RuleChoice(Choice):
    """
    The Rules checkboxes, meaning the rule's operation. Named ``operations`` on the page, so the
    largest number added or subtracted and the largest multiplier or divisor show only while
    one of theirs is ticked.
    """

    core: Operation
    MULTIPLY = "multiply", Operation.MULTIPLY, "y = ax"
    ADD = "add", Operation.ADD, "y = x + a"
    SUBTRACT = "subtract", Operation.SUBTRACT, "y = x \N{MINUS SIGN} a"
    DIVIDE = "divide", Operation.DIVIDE, "y = x ÷ a"


class DivisionChoice(Choice):
    """The Division shown as checkboxes, meaning whether a rule's division is a fraction bar."""

    core: bool
    SIGN = "sign", False, "÷"
    FRACTION_BAR = "fraction_bar", True, "Fraction bar"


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
    # The problems are shared evenly among the ticked types. Tiles ask tables to complete only,
    # so the page greys out Graphs while they're ticked.
    question_types: list[QuestionTypeChoice] = Field(
        list(QuestionTypeChoice), min_length=1, title="Question types"
    )
    # Tables and Graphs only: the page hides the group while neither is ticked. A graph giving
    # the rule is for tables only: the page greys those out while Tables isn't ticked. Graphs
    # take the others.
    given: list[RuleGivenChoice] = Field(list(RuleGivenChoice), min_length=1, title="Rule given as")
    # Additive or multiplicative only: the page hides the group while it isn't ticked, and greys
    # out the graphs while tiles are, which leave a number out of a table.
    shown: list[PatternShownChoice] = Field(
        list(PatternShownChoice), min_length=1, title="Pattern shown as"
    )
    # Tables, and patterns shown as tables, only: the page hides the group while no table is
    # asked. A table from a story whose pattern's kind is asked is never a mapping diagram, as
    # its headings alone name the story's quantities.
    forms: list[TableFormChoice] = Field(
        list(TableFormChoice), min_length=1, title="Tables shown as"
    )
    operations: list[RuleChoice] = Field(list(RuleChoice), min_length=1, title="Rules")
    # Each shows under the rules, only while one of its rules is ticked.
    largest_addend: int = Field(
        DEFAULT_LARGEST_ADDEND,
        ge=1,
        le=LARGEST_ADDEND,
        title="Largest number added or subtracted",
        json_schema_extra={"under": "operations", "operations": ["add", "subtract"]},
    )
    largest_factor: int = Field(
        DEFAULT_LARGEST_FACTOR,
        ge=2,
        le=LARGEST_FACTOR,
        title="Largest multiplier or divisor",
        json_schema_extra={"under": "operations", "operations": ["multiply", "divide"]},
    )
    # Under the rules too: the page hides the group while y = x ÷ a isn't ticked.
    division: list[DivisionChoice] = Field(
        [DivisionChoice.SIGN],
        min_length=1,
        title="Division shown as",
        json_schema_extra={"under": "operations"},
    )
    rule_places: list[RulePlacesChoice] = Field(
        list(RulePlacesChoice), min_length=1, title="Numbers in the rule"
    )
    # Tables, and patterns shown as tables, only, while Hundredths is ticked: a graph's rule
    # lands on whole or half units.
    any_hundredths: bool = Field(
        False,
        title="Any hundredths",
        description="Rules such as y = 4.01x as well as those ending in 5, such as y = 0.25x.",
    )
    # Tables, and patterns shown as tables, only.
    decimal_x: bool = Field(False, title="Decimal x-values")
    # Tables to complete only: the page hides it while no table is asked or multiple choice is
    # ticked, and greys out Every y-value while tiles are ticked.
    blanks: list[BlanksChoice] = Field(list(BlanksChoice), min_length=1, title="Missing numbers")
    # Tables and sentences to complete only, and not with tiles, which bring their own bank.
    number_bank: bool = Field(
        True,
        title="Answer bank",
        description="The missing numbers or words to choose from, with a few wrong ones.",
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
        description="Multiple choice: tables, graphs or sentences to choose from, instead of "
        "tables to complete, points to plot and sentences to complete.",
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
        if QuestionTypeChoice.KIND in self.question_types and not self._tables_shown():
            raise ValueError(
                "shown: self-check tiles leave one number out of a table. Tick "
                f"{_or_listed([PatternShownChoice.TABLE, PatternShownChoice.STORY_TABLE])}."
            )
        if set(self.blanks) == {BlanksChoice.EVERY_Y}:
            raise ValueError(
                "blanks: self-check tiles leave one number out of each table. Tick "
                f"{_or_listed([BlanksChoice.Y, BlanksChoice.X, BlanksChoice.X_AND_Y])}."
            )
        return self

    @model_validator(mode="after")
    def _forms_for_tables(self) -> Self:
        if (
            QuestionTypeChoice.KIND in self.question_types
            and PatternShownChoice.STORY_TABLE in self.shown
            and set(self.forms) == {TableFormChoice.LISTS}
        ):
            raise ValueError(
                f"forms: a {PatternShownChoice.STORY_TABLE.label.lower()} is shown down or across"
                f" the page. Tick {_or_listed([TableFormChoice.DOWN, TableFormChoice.ACROSS])},"
                f" or untick {PatternShownChoice.STORY_TABLE.label}."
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
    def _whole_divisors(self) -> Self:
        # The page greys out y = x ÷ a while Whole numbers is unticked, so it isn't sent.
        if RuleChoice.DIVIDE in self.operations and RulePlacesChoice.WHOLE not in self.rule_places:
            fix = "another rule" if set(self.operations) == {RuleChoice.DIVIDE} else "untick it"
            raise ValueError(
                f"rule_places: {RuleChoice.DIVIDE.label} divides by whole numbers. Tick "
                f"{RulePlacesChoice.WHOLE.label}, or {fix}."
            )
        return self

    @model_validator(mode="after")
    def _graphed_rules(self) -> Self:
        # A graph's rule lands on whole or half units, so only y = ax has hundredths, those
        # ending in 5; y = x ÷ a divides by whole numbers.
        drawn = self._graphs_drawn()
        if (
            drawn
            and RuleChoice.MULTIPLY not in self.operations
            and set(self.rule_places) == {RulePlacesChoice.HUNDREDTHS}
        ):
            rules = [choice.label for choice in RuleChoice if choice in self.operations]
            raise ValueError(
                f"rule_places: a graph of {_or_joined(rules)} has no hundredths in its rule. "
                f"Tick {_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}, or "
                f"untick {listed(drawn)}."
            )
        return self

    @model_validator(mode="after")
    def _decimal_x_room(self) -> Self:
        # Hundredths are the grade's last place, and y = ax with a hundredths rule leaves x none.
        # y = x ÷ a divides by whole numbers, so has no hundredths either.
        if (
            (QuestionTypeChoice.TABLE in self.question_types or self._tables_shown())
            and self.decimal_x
            and RuleChoice.MULTIPLY in self.operations
            and set(self.operations) <= {RuleChoice.MULTIPLY, RuleChoice.DIVIDE}
            and set(self.rule_places) == {RulePlacesChoice.HUNDREDTHS}
        ):
            raise ValueError(
                f"decimal_x: {RuleChoice.MULTIPLY.label} with hundredths in the rule leaves no "
                "place for decimal x-values. Tick "
                f"{_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}, or untick "
                "Decimal x-values."
            )
        # The rules left then have no hundredths on a graph, which tables given as a graph and
        # patterns shown as a graph beside a table need. Graphs alone take whole x-values.
        drawn = self._graphs_drawn(decimal_x_narrows=True)
        if (
            drawn
            and self.decimal_x
            and RuleChoice.MULTIPLY in self.operations
            and set(self.rule_places) == {RulePlacesChoice.HUNDREDTHS}
        ):
            others = [
                choice.label
                for choice in RuleChoice
                if choice in self.operations and choice is not RuleChoice.MULTIPLY
            ]
            raise ValueError(
                f"decimal_x: {RuleChoice.MULTIPLY.label} with hundredths in the rule leaves no "
                f"place for decimal x-values, and a graph of {_or_joined(others)} has no "
                "hundredths in its rule. Tick "
                f"{_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}, untick "
                f"Decimal x-values, or untick {listed(drawn)}."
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
        # Tables to complete take the ways the rule is given; with tiles, a pattern's kind is
        # a table given by its equation or story. Counting the graph-given share over every
        # problem overstates it, so this refuses rather than lets the core fail.
        given = [choice.core for choice in RuleGivenChoice if choice in self.given]
        if QuestionTypeChoice.TABLE not in self.question_types:
            given = []
        if QuestionTypeChoice.KIND in self.question_types:
            given += [
                TABLE_GIVENS[choice.core]
                for choice in self._tables_shown()
                if TABLE_GIVENS[choice.core] not in given
            ]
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
        if {Operation.ADD, Operation.SUBTRACT} & set(operations):
            raises["largest number added or subtracted"] = smallest_raise(
                lambda value: possible_with(number, value, factor),
                self.problems,
                addend,
                LARGEST_ADDEND,
            )
        if {Operation.MULTIPLY, Operation.DIVIDE} & set(operations):
            raises["largest multiplier or divisor"] = smallest_raise(
                lambda value: possible_with(number, addend, value),
                self.problems,
                factor,
                LARGEST_FACTOR,
            )
        limits = "choice of rules, missing numbers and largest numbers"
        raise too_many_problems(possible, "repeated answers", limits, raises)

    def _graphs_drawn(self, *, decimal_x_narrows: bool = False) -> list[str]:
        """
        Return the ticks that draw a graph of a rule, by their labels: Graphs; the ways of giving
        the rule as a graph while Tables is ticked; and the ways of showing a pattern as a graph
        while Additive or multiplicative is, without tiles, which show tables only. When both
        groups have some, each names its group, as their labels overlap. With
        ``decimal_x_narrows``, only those whose rules decimal x-values narrow: not Graphs, and
        patterns shown as a graph only beside one shown as a table.
        """
        drawn = []
        if QuestionTypeChoice.GRAPH in self.question_types and not decimal_x_narrows:
            drawn.append(QuestionTypeChoice.GRAPH.label)
        given = []
        if QuestionTypeChoice.TABLE in self.question_types:
            given = [
                choice.label
                for choice in RuleGivenChoice
                if choice in self.given and choice.core in GRAPH_GIVENS
            ]
        shown = []
        if (
            QuestionTypeChoice.KIND in self.question_types
            and not self.self_check_tiles
            and (self._tables_shown() or not decimal_x_narrows)
        ):
            shown = [
                choice.label
                for choice in PatternShownChoice
                if choice in self.shown and choice.core in GRAPHS_SHOWN
            ]
        if given:
            drawn.append(listed(given) + (" under Rule given as" if shown else ""))
        if shown:
            drawn.append(f"{listed(shown)} under Pattern shown as")
        return drawn

    def _tables_shown(self) -> list[PatternShownChoice]:
        """
        Return the ways of showing a pattern as a table that are ticked, while Additive or
        multiplicative is.
        """
        if QuestionTypeChoice.KIND not in self.question_types:
            return []
        return [
            choice
            for choice in PatternShownChoice
            if choice in self.shown and choice.core in TABLES_SHOWN
        ]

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
            shown=[choice.core for choice in PatternShownChoice if choice in self.shown],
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
            fraction_bars=[choice.core for choice in DivisionChoice if choice in self.division],
        )


def _or_joined(labels: Sequence[str]) -> str:
    """Return ``labels`` as alternatives in a sentence: "A, B or C"."""
    return " or ".join(filter(None, (", ".join(labels[:-1]), labels[-1])))


def _or_listed(choices: Sequence[Choice]) -> str:
    """Return the labels of ``choices`` as alternatives in a sentence: "A, B or C"."""
    return _or_joined([choice.label for choice in choices])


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
