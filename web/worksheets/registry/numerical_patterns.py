"""
Options and PDF adapter for the two number pattern kinds: ``numerical_patterns``, which gives a
rule and asks for its tables and graphs, and ``pattern_rules``, which shows the pairs and asks
about their rule. The fields and checks they share come first, then each kind's own.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import Annotated, BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    GRAPH_GIVENS,
    GRAPHS_SHOWN,
    STORIES_SHOWN,
    TABLES_SHOWN,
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
from core.numerical_patterns.representation import (
    NUMERICAL_PATTERNS_NAME,
    PATTERN_RULES_NAME,
    QUESTION_TYPE_NAMES,
)
from core.numerical_patterns.rule_numbers import count_possible_rule_numbers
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


class NumericalPatternsTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes of numerical patterns, which gives the rule."""

    core: QuestionType
    TABLE = "table", QuestionType.TABLE
    GRAPH = "graph", QuestionType.GRAPH


class PatternRulesTypeChoice(Choice, names=QUESTION_TYPE_NAMES):
    """The Question types checkboxes of finding a pattern's rule, which shows its pairs."""

    core: QuestionType
    KIND = "kind", QuestionType.KIND
    RULE_NUMBER = "rule_number", QuestionType.RULE_NUMBER


class RuleGivenChoice(Choice):
    """The Rule given as checkboxes, for tables and graphs made from a rule."""

    core: RuleGiven
    EQUATION = "equation", RuleGiven.EQUATION, "Equation"
    STORY = "story", RuleGiven.STORY, "Story and equation"
    GRAPH = "graph", RuleGiven.GRAPH, "Graph and equation"
    STORY_GRAPH = "story_graph", RuleGiven.STORY_GRAPH, "Graph of a story"


class PatternShownChoice(Choice):
    """
    The Pattern shown as checkboxes, for questions on a pattern's kind and on its rule's number.
    """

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


# The options both kinds share
TableForms = Annotated[list[TableFormChoice], Field(min_length=1, title="Tables shown as")]


Rules = Annotated[list[RuleChoice], Field(min_length=1, title="Rules")]


# This and the largest multiplier each show under the rules, only while one of its rules is ticked.
LargestAddend = Annotated[
    int,
    Field(
        ge=1,
        le=LARGEST_ADDEND,
        title="Largest number added or subtracted",
        json_schema_extra={"under": "operations", "operations": ["add", "subtract"]},
    ),
]


LargestFactor = Annotated[
    int,
    Field(
        ge=2,
        le=LARGEST_FACTOR,
        title="Largest multiplier or divisor",
        json_schema_extra={"under": "operations", "operations": ["multiply", "divide"]},
    ),
]


# Under the rules too: the page hides the group while y = x ÷ a isn't ticked.
DivisionForms = Annotated[
    list[DivisionChoice],
    Field(min_length=1, title="Division shown as", json_schema_extra={"under": "operations"}),
]


RulePlaces = Annotated[list[RulePlacesChoice], Field(min_length=1, title="Numbers in the rule")]


# For tables only, while Hundredths is ticked: a graph's rule lands on whole or half units.
AnyHundredths = Annotated[
    bool,
    Field(
        title="Any hundredths",
        description="Rules such as y = 4.01x as well as those ending in 5, such as y = 0.25x.",
    ),
]


DecimalX = Annotated[bool, Field(title="Decimal x-values")]


# For tables to complete only: the page hides it while none is asked or multiple choice is
# ticked, and greys out Every y-value while tiles are ticked.
MissingNumbers = Annotated[list[BlanksChoice], Field(min_length=1, title="Missing numbers")]


# The label says enough, so the page shows the description only on mouseover.
LargestNumber = Annotated[
    int,
    Field(
        ge=12,
        le=LARGEST_NUMBER,
        title="Largest number",
        description="Every x and y in every table and graph is at most this; a wrong choice's "
        "may be a little more.",
        json_schema_extra={"mouseover": True},
    ),
]


type PatternOptions = NumericalPatternsOptions | PatternRulesOptions


def _tiles_or_multiple_choice(options: PatternOptions) -> None:
    """
    Raise ``ValueError`` if ``options`` ask for self-check tiles with multiple choice, which isn't
    built: each choice's letter would need coding as a number. The page hides multiple choice
    while tiles are ticked, and greys out the tiles while it is.
    """
    if options.self_check_tiles and options.multiple_choice:
        raise ValueError("self_check_tiles: not available with multiple choice")


def _one_number_left_out(options: PatternOptions) -> None:
    """
    Raise ``ValueError`` if every table to complete would leave out every y-value, where
    self-check tiles need one number left out.
    """
    if set(options.blanks) == {BlanksChoice.EVERY_Y}:
        raise ValueError(
            "blanks: self-check tiles leave one number out of each table. Tick "
            f"{_or_listed([BlanksChoice.Y, BlanksChoice.X, BlanksChoice.X_AND_Y])}."
        )


def _whole_divisors(options: PatternOptions) -> None:
    """
    Raise ``ValueError`` if y = x ÷ a is ticked without Whole numbers. The page greys it out then,
    so it isn't sent.
    """
    if (
        RuleChoice.DIVIDE in options.operations
        and RulePlacesChoice.WHOLE not in options.rule_places
    ):
        fix = "another rule" if set(options.operations) == {RuleChoice.DIVIDE} else "untick it"
        raise ValueError(
            f"rule_places: {RuleChoice.DIVIDE.label} divides by whole numbers. Tick "
            f"{RulePlacesChoice.WHOLE.label}, or {fix}."
        )


def _rules_fit_graphs(options: PatternOptions) -> bool:
    """
    Return whether some ticked rule can be graphed. A graph's rule lands on whole or half units,
    so only y = ax has hundredths, those ending in 5; y = x ÷ a divides by whole numbers.
    """
    return RuleChoice.MULTIPLY in options.operations or set(options.rule_places) != {
        RulePlacesChoice.HUNDREDTHS
    }


def _graphed_rules(options: PatternOptions, drawn: Sequence[str], *, can_untick: bool) -> None:
    """
    Raise ``ValueError`` if no ticked rule can be graphed and a graph of one is asked. ``drawn``
    holds the labels of the ticks that draw one, and ``can_untick`` is whether unticking them
    all leaves something to ask.
    """
    if drawn and not _rules_fit_graphs(options):
        rules = [choice.label for choice in RuleChoice if choice in options.operations]
        untick = f", or untick {listed(drawn)}" if can_untick else ""
        raise ValueError(
            f"rule_places: a graph of {_or_joined(rules)} has no hundredths in its rule. "
            f"Tick {_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}{untick}."
        )


def _decimal_x_room(options: PatternOptions, drawn: Sequence[str], *, can_untick: bool) -> None:
    """
    Raise ``ValueError`` if tables with decimal x-values leave no rule that every one of them can
    follow. Hundredths are the grade's last place, so y = ax with a hundredths rule leaves x none.
    The rules left then, y = x + a and y = x - a, have no hundredths on a graph, so graphs made
    with the tables have none to draw. ``drawn`` holds the labels of the ticks that draw those,
    and ``can_untick`` is whether unticking them all leaves something to ask.
    """
    if (
        not options.decimal_x
        or RuleChoice.MULTIPLY not in options.operations
        or set(options.rule_places) != {RulePlacesChoice.HUNDREDTHS}
    ):
        return
    reason = (
        f"{RuleChoice.MULTIPLY.label} with hundredths in the rule leaves no place for decimal "
        "x-values"
    )
    fixes = [
        f"Tick {_or_listed([RulePlacesChoice.WHOLE, RulePlacesChoice.TENTHS])}",
        "untick Decimal x-values",
    ]
    others = [
        choice.label
        for choice in RuleChoice
        if choice in options.operations and choice is not RuleChoice.MULTIPLY
    ]
    if others:
        if not drawn:
            return
        reason += f", and a graph of {_or_joined(others)} has no hundredths in its rule"
        if can_untick:
            fixes.append(f"untick {listed(drawn)}")
    raise ValueError(f"decimal_x: {reason}. {', '.join(fixes[:-1])}, or {fixes[-1]}.")


def _limits_leave_a_rule(options: PatternOptions) -> None:
    """
    Raise ``ValueError`` for any refusal the core has that the other checks don't foresee, such as
    limits leaving no rule, without drawing a question, so it's a 422 and not a 500.
    """
    try:
        options.questions(0)
    except ValueError as error:
        raise ValueError(f"largest_number: {error}") from None


def _possible_tables(
    options: PatternOptions,
    given: Sequence[RuleGiven],
    largest_number: int,
    largest_addend: int,
    largest_factor: int,
) -> int:
    """
    Return how many tables to complete ``options`` allow, up to the problems asked, with their
    rules ``given`` so and these limits, when each leaves out one number and no two the same one.
    """
    return count_possible_answers(
        options.problems,
        operations=_operations(options),
        rule_places=_rule_places(options),
        given=given,
        blanks=[choice.core for choice in BlanksChoice if choice in options.blanks],
        decimal_x=options.decimal_x,
        any_hundredths=options.any_hundredths,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_factor=largest_factor,
    )


def _enough_different_answers(
    options: PatternOptions, possible_with: Callable[[int, int, int], int], limits: str
) -> None:
    """
    Raise ``too_many_problems`` if a tiles sheet, where no two questions have the same answer, asks
    for more problems than ``possible_with`` counts for its largest number, largest addend and
    largest factor. Small limits can run short, such as y = 2x up to 12. ``limits`` names the
    settings that count depends on. It suggests the smallest raise of each limit the ticked rules
    use that would do; the page hides the others.
    """
    number, addend, factor = options.largest_number, options.largest_addend, options.largest_factor
    possible = possible_with(number, addend, factor)
    if options.problems <= possible:
        return
    raises: dict[str, int | None] = {
        "largest number": smallest_raise(
            lambda value: possible_with(value, addend, factor),
            options.problems,
            number,
            LARGEST_NUMBER,
        )
    }
    if {RuleChoice.ADD, RuleChoice.SUBTRACT} & set(options.operations):
        raises["largest number added or subtracted"] = smallest_raise(
            lambda value: possible_with(number, value, factor),
            options.problems,
            addend,
            LARGEST_ADDEND,
        )
    if {RuleChoice.MULTIPLY, RuleChoice.DIVIDE} & set(options.operations):
        raises["largest multiplier or divisor"] = smallest_raise(
            lambda value: possible_with(number, addend, value),
            options.problems,
            factor,
            LARGEST_FACTOR,
        )
    raise too_many_problems(possible, "repeated answers", limits, raises)


def _questions(
    options: PatternOptions,
    count: int,
    question_types: Sequence[QuestionType],
    *,
    given: Sequence[RuleGiven] = tuple(RuleGiven),
    shown: Sequence[PatternShown] = tuple(PatternShown),
) -> list[PatternQuestion]:
    """
    Return ``count`` questions of ``question_types`` that ``options`` describe, as the core makes
    them; with 0, none, but every refusal the core has for these options is raised. A kind passes
    whichever of ``given`` and ``shown`` its types take; the core ignores the other.
    """
    return generate_numerical_patterns_questions(
        count,
        question_types,
        operations=_operations(options),
        rule_places=_rule_places(options),
        given=given,
        shown=shown,
        blanks=[choice.core for choice in BlanksChoice if choice in options.blanks],
        forms=[choice.core for choice in TableFormChoice if choice in options.forms],
        multiple_choice=options.multiple_choice,
        number_bank=options.number_bank,
        decimal_x=options.decimal_x,
        any_hundredths=options.any_hundredths,
        distinct_answers=options.self_check_tiles,
        largest_number=options.largest_number,
        largest_addend=options.largest_addend,
        largest_factor=options.largest_factor,
        fraction_bars=[choice.core for choice in DivisionChoice if choice in options.division],
    )


def _operations(options: PatternOptions) -> list[Operation]:
    """Return the ticked rules' operations, each once, in the menu's order."""
    return [choice.core for choice in RuleChoice if choice in options.operations]


def _rule_places(options: PatternOptions) -> list[int]:
    """Return the ticked decimal places of a rule's number, each once, in the menu's order."""
    return [choice.core for choice in RulePlacesChoice if choice in options.rule_places]


def _or_joined(labels: Sequence[str]) -> str:
    """Return ``labels`` as alternatives in a sentence: "A, B or C"."""
    return " or ".join(filter(None, (", ".join(labels[:-1]), labels[-1])))


def _or_listed(choices: Sequence[Choice]) -> str:
    """Return the labels of ``choices`` as alternatives in a sentence: "A, B or C"."""
    return _or_joined([choice.label for choice in choices])


class NumericalPatternsOptions(HeaderOptions):
    """
    Options for the numerical patterns kind, built on the core: tables and graphs made from a
    rule. There is no seed: every sheet is new.
    """

    title: Title = NUMERICAL_PATTERNS_NAME
    problems: Problems = 6
    # The problems are shared evenly among the ticked types. Tiles take one number each, so the
    # page greys out Graphs while they're ticked.
    question_types: list[NumericalPatternsTypeChoice] = Field(
        list(NumericalPatternsTypeChoice), min_length=1, title="Question types"
    )
    # A graph giving the rule is for tables only: the page greys those out while Tables isn't
    # ticked. Graphs take the others.
    given: list[RuleGivenChoice] = Field(list(RuleGivenChoice), min_length=1, title="Rule given as")
    # Tables only: the page hides the group while Tables isn't ticked.
    forms: TableForms = Field(list(TableFormChoice))
    operations: Rules = Field(list(RuleChoice))
    largest_addend: LargestAddend = DEFAULT_LARGEST_ADDEND
    largest_factor: LargestFactor = DEFAULT_LARGEST_FACTOR
    division: DivisionForms = Field([DivisionChoice.SIGN])
    rule_places: RulePlaces = Field(list(RulePlacesChoice))
    any_hundredths: AnyHundredths = False
    # Tables only, as a graph's x-values are whole.
    decimal_x: DecimalX = False
    blanks: MissingNumbers = Field(list(BlanksChoice))
    # Tables to complete only, and not with tiles, which bring their own bank.
    number_bank: bool = Field(
        True,
        title="Answer bank",
        description="The missing numbers to choose from, with a few wrong ones.",
    )
    largest_number: LargestNumber = DEFAULT_LARGEST_NUMBER
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Multiple choice: tables or graphs to choose from, instead of tables to "
        "complete and points to plot.",
    )
    answer_key: AnswerKey = False
    # Tiles leave one number out of each table, and add an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @model_validator(mode="after")
    def _can_be_made(self) -> Self:
        # tiles with multiple choice comes first, so it's told before anything else
        _tiles_or_multiple_choice(self)
        if self.self_check_tiles:
            self._types_for_tiles()
            at_most_one_question_per_tile(self.problems)
            _one_number_left_out(self)
        self._graphs_given_another_way()
        _whole_divisors(self)
        _graphed_rules(self, self._graphs_drawn(), can_untick=self._asks_without_graphs())
        # graphs alone take whole x-values
        if NumericalPatternsTypeChoice.TABLE in self.question_types:
            _decimal_x_room(self, self._graph_givens(), can_untick=self._asks_without_graphs())
        _limits_leave_a_rule(self)
        if self.self_check_tiles:
            _enough_different_answers(
                self,
                partial(_possible_tables, self, self._givens()),
                "choice of rules, missing numbers and largest numbers",
            )
        return self

    def _types_for_tiles(self) -> None:
        """Raise ``ValueError`` if Graphs is ticked, which has no single number for a tile."""
        if NumericalPatternsTypeChoice.GRAPH in self.question_types:
            raise ValueError(
                f"question_types: {NumericalPatternsTypeChoice.GRAPH.label} can't be asked with "
                "self-check tiles"
            )

    def _graphs_given_another_way(self) -> None:
        """Raise ``ValueError`` if Graphs is ticked and its rule could only be given as a graph."""
        if NumericalPatternsTypeChoice.GRAPH in self.question_types and all(
            choice.core in GRAPH_GIVENS for choice in self.given
        ):
            raise ValueError(
                "given: a graph to choose or points to plot needs the rule given another way. "
                f"Tick {_or_listed([RuleGivenChoice.EQUATION, RuleGivenChoice.STORY])}."
            )

    def _graphs_drawn(self) -> list[str]:
        """
        Return the ticks that draw a graph of a rule, by their labels: Graphs, and the ways of
        giving a table's rule as a graph.
        """
        graphs = (
            [NumericalPatternsTypeChoice.GRAPH.label]
            if NumericalPatternsTypeChoice.GRAPH in self.question_types
            else []
        )
        return graphs + self._graph_givens()

    def _graph_givens(self) -> list[str]:
        """
        Return the ticked ways of giving a table's rule as a graph, by their labels: none while
        Tables isn't ticked.
        """
        if NumericalPatternsTypeChoice.TABLE not in self.question_types:
            return []
        return [
            choice.label
            for choice in RuleGivenChoice
            if choice in self.given and choice.core in GRAPH_GIVENS
        ]

    def _asks_without_graphs(self) -> bool:
        """
        Return whether every tick that draws a graph can be unticked, leaving Tables ticked and a
        way of giving its rule.
        """
        return NumericalPatternsTypeChoice.TABLE in self.question_types and any(
            choice.core not in GRAPH_GIVENS for choice in self.given
        )

    def _givens(self) -> list[RuleGiven]:
        """Return the ticked ways of giving the rule, each once, in the menu's order."""
        return [choice.core for choice in RuleGivenChoice if choice in self.given]

    def questions(self, count: int) -> list[PatternQuestion]:
        """Return ``count`` questions these options describe, as ``_questions`` does."""
        types = [
            choice.core for choice in NumericalPatternsTypeChoice if choice in self.question_types
        ]
        return _questions(self, count, types, given=self._givens())


class PatternRulesOptions(HeaderOptions):
    """
    Options for the pattern rules kind, built on the core: patterns shown without their rule, to
    tell additive from multiplicative or to find the number in the rule. There is no seed: every
    sheet is new.
    """

    title: Title = PATTERN_RULES_NAME
    problems: Problems = 6
    # The problems are shared evenly among the ticked types.
    question_types: list[PatternRulesTypeChoice] = Field(
        list(PatternRulesTypeChoice), min_length=1, title="Question types"
    )
    # Finding a rule's number takes the two from a story, with tiles too; tiles ask a pattern's
    # kind by leaving a number out of a table. The page greys out those that no ticked type
    # takes.
    shown: list[PatternShownChoice] = Field(
        list(PatternShownChoice), min_length=1, title="Pattern shown as"
    )
    # Patterns shown as tables only: the page hides the group while none is. A table from a story
    # whose pattern's kind is asked is never a mapping diagram, as its headings alone name the
    # story's quantities; one whose rule's number is asked can be, as its text names them.
    forms: TableForms = Field(list(TableFormChoice))
    operations: Rules = Field(list(RuleChoice))
    largest_addend: LargestAddend = DEFAULT_LARGEST_ADDEND
    largest_factor: LargestFactor = DEFAULT_LARGEST_FACTOR
    # Finding a rule's number writes the rule in its answer key only, so with that type alone the
    # page also hides the group while the answer key isn't ticked.
    division: DivisionForms = Field([DivisionChoice.SIGN])
    rule_places: RulePlaces = Field(list(RulePlacesChoice))
    any_hundredths: AnyHundredths = False
    # Patterns shown as tables only. Finding a rule's number has whole x-values under y = ax and
    # y = x ÷ a, so with that type alone the page shows it only while y = x + a or y = x - a is
    # ticked.
    decimal_x: DecimalX = False
    # Additive or multiplicative only: finding a rule's number leaves nothing out.
    blanks: MissingNumbers = Field(list(BlanksChoice))
    # Additive or multiplicative's tables and sentences to complete only, and not with tiles,
    # which bring their own bank.
    number_bank: bool = Field(
        True,
        title="Answer bank",
        description="The missing numbers or words to choose from, with a few wrong ones.",
    )
    largest_number: LargestNumber = DEFAULT_LARGEST_NUMBER
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Multiple choice: tables, graphs, sentences or numbers to choose from, "
        "instead of tables and sentences to complete, and numbers to write.",
    )
    answer_key: AnswerKey = False
    # Tiles leave one number out of each table that names its pattern's kind, or ask for the
    # rule's number, and add an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @model_validator(mode="after")
    def _can_be_made(self) -> Self:
        # tiles with multiple choice comes first, so it's told before anything else
        _tiles_or_multiple_choice(self)
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
            if PatternRulesTypeChoice.KIND in self.question_types:
                self._tables_for_tiles()
                _one_number_left_out(self)
        self._stories_for_rule_numbers()
        self._forms_for_story_tables()
        _whole_divisors(self)
        _graphed_rules(self, self._graphs_drawn(), can_untick=self._asks_without_graphs())
        # finding a rule's number keeps x-values whole where decimals leave no room
        if self._tables_shown():
            _decimal_x_room(self, self._kind_graphs(), can_untick=self._asks_without_graphs())
        _limits_leave_a_rule(self)
        if self.self_check_tiles:
            _enough_different_answers(
                self,
                self._possible_answers,
                "choice of rules, missing numbers and largest numbers"
                if PatternRulesTypeChoice.KIND in self.question_types
                else "choice of rules and largest numbers",
            )
        return self

    def _tables_for_tiles(self) -> None:
        """
        Raise ``ValueError`` if a pattern's kind would be asked of no table, which self-check tiles
        leave a number out of. Each way it names is one the other settings allow.
        """
        if self._tables_shown():
            return
        tables = [PatternShownChoice.TABLE]
        if self._takes_story_tables():
            tables.append(PatternShownChoice.STORY_TABLE)
        raise ValueError(
            f"shown: with self-check tiles, {PatternRulesTypeChoice.KIND.label} leaves one number "
            f"out of a table. Tick {_or_listed(tables)}."
        )

    def _stories_for_rule_numbers(self) -> None:
        """
        Raise ``ValueError`` if a rule's number would be asked of no story. With that type alone
        the page greys out the ways without one, so this is for a form that asks a pattern's kind
        too. Each way it names is one the other settings allow.
        """
        if PatternRulesTypeChoice.RULE_NUMBER not in self.question_types or any(
            choice.core in STORIES_SHOWN for choice in self.shown
        ):
            return
        stories = []
        if self._takes_story_tables():
            stories.append(PatternShownChoice.STORY_TABLE)
        if _rules_fit_graphs(self):
            stories.append(PatternShownChoice.STORY_GRAPH)
        fixes = [f"tick {_or_listed(stories)}"] if stories else []
        if PatternRulesTypeChoice.KIND in self.question_types:
            fixes.append(f"untick {PatternRulesTypeChoice.RULE_NUMBER.label}")
        advice = ", or ".join(fixes)
        raise ValueError(
            f"shown: {PatternRulesTypeChoice.RULE_NUMBER.label} asks about a story. "
            f"{advice[0].upper()}{advice[1:]}."
        )

    def _forms_for_story_tables(self) -> None:
        """
        Raise ``ValueError`` if a story's table whose pattern's kind is asked could only be a
        mapping diagram. Unticking those tables is a fix only if each ticked type keeps a way of
        its own.
        """
        if PatternShownChoice.STORY_TABLE not in self.shown or self._takes_story_tables():
            return
        rest = set(self.shown) - {PatternShownChoice.STORY_TABLE}
        kind_has_another = bool(rest) and (
            not self.self_check_tiles or PatternShownChoice.TABLE in rest
        )
        number_has_another = (
            PatternRulesTypeChoice.RULE_NUMBER not in self.question_types
            or PatternShownChoice.STORY_GRAPH in rest
        )
        untick = (
            f", or untick {PatternShownChoice.STORY_TABLE.label}"
            if kind_has_another and number_has_another
            else ""
        )
        raise ValueError(
            f"forms: {PatternRulesTypeChoice.KIND.label} shows a "
            f"{PatternShownChoice.STORY_TABLE.label.lower()} down or across the page. Tick "
            f"{_or_listed([TableFormChoice.DOWN, TableFormChoice.ACROSS])}{untick}."
        )

    def _takes_story_tables(self) -> bool:
        """
        Return whether Table from a story can be ticked with these forms: not with Mapping
        diagram alone while Additive or multiplicative is ticked, which never sets one out so.
        """
        return PatternRulesTypeChoice.KIND not in self.question_types or set(self.forms) != {
            TableFormChoice.LISTS
        }

    def _tables_shown(self) -> list[PatternShownChoice]:
        """
        Return the ticked ways of showing a pattern whose kind is asked as a table: none while
        Additive or multiplicative isn't ticked.
        """
        if PatternRulesTypeChoice.KIND not in self.question_types:
            return []
        return [
            choice
            for choice in PatternShownChoice
            if choice in self.shown and choice.core in TABLES_SHOWN
        ]

    def _kind_graphs(self) -> list[str]:
        """
        Return the ticked ways of showing a pattern whose kind is asked as a graph, by their
        labels: none while Additive or multiplicative isn't ticked, or with tiles, which show its
        tables only.
        """
        if PatternRulesTypeChoice.KIND not in self.question_types or self.self_check_tiles:
            return []
        return [
            choice.label
            for choice in PatternShownChoice
            if choice in self.shown and choice.core in GRAPHS_SHOWN
        ]

    def _graphs_drawn(self) -> list[str]:
        """
        Return the ticks that draw a graph of a rule, by their labels: a pattern's kind takes
        either graph, and a rule's number Graph of a story.
        """
        graphs = self._kind_graphs()
        story_graph = PatternShownChoice.STORY_GRAPH
        if (
            not graphs
            and PatternRulesTypeChoice.RULE_NUMBER in self.question_types
            and story_graph in self.shown
        ):
            return [story_graph.label]
        return graphs

    def _asks_without_graphs(self) -> bool:
        """
        Return whether every tick that draws a graph can be unticked, leaving each ticked type
        something to show.
        """
        return (
            PatternRulesTypeChoice.KIND not in self.question_types or bool(self._tables_shown())
        ) and (
            PatternRulesTypeChoice.RULE_NUMBER not in self.question_types
            or PatternShownChoice.STORY_TABLE in self.shown
        )

    def _possible_answers(
        self, largest_number: int, largest_addend: int, largest_factor: int
    ) -> int:
        """
        Return how many questions with different answers a tiles sheet can ask with these limits,
        up to the problems asked. Tables to complete are counted for all of them, not for their
        share, as both types draw on one set of answers. There are few numbers to find in a rule,
        such as the 11 of y = x ÷ a up to its default largest divisor, 12, so theirs are counted
        for their even share.
        """
        possible = self.problems
        if PatternRulesTypeChoice.KIND in self.question_types:
            given = [TABLE_GIVENS[choice.core] for choice in self._tables_shown()]
            possible = _possible_tables(self, given, largest_number, largest_addend, largest_factor)
        if PatternRulesTypeChoice.RULE_NUMBER in self.question_types:
            numbers = count_possible_rule_numbers(
                self.problems,
                operations=_operations(self),
                rule_places=_rule_places(self),
                shown=self._shown(),
                any_hundredths=self.any_hundredths,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
            )
            possible = min(possible, numbers * len(set(self.question_types)))
        return possible

    def _shown(self) -> list[PatternShown]:
        """Return the ticked ways of showing a pattern, each once, in the menu's order."""
        return [choice.core for choice in PatternShownChoice if choice in self.shown]

    def questions(self, count: int) -> list[PatternQuestion]:
        """Return ``count`` questions these options describe, as ``_questions`` does."""
        types = [choice.core for choice in PatternRulesTypeChoice if choice in self.question_types]
        return _questions(self, count, types, shown=self._shown())


def draw(options: PatternOptions, out: BinaryIO) -> None:
    render_numerical_patterns_worksheet(
        questions=options.questions(options.problems),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )
