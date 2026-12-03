"""Options and PDF adapter for the ``graphing_linear_equations`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.line_equations.data import (
    GRAPHING_ASKED,
    GRAPHING_GIVENS,
    LineForm,
)
from core.line_equations.generator import (
    DEFAULT_LARGEST_DENOMINATOR,
    can_graph,
    count_possible_graphs,
    generate_graphing_questions,
)
from core.line_equations.representation import (
    FORM_NAMES as LINE_FORM_NAMES,
)
from core.line_equations.representation import (
    GRAPHING_ASKED_NAMES,
    GRAPHING_LINEAR_EQUATIONS_NAME,
)
from core.written_numbers import NumberStyle
from core.wrong_answers import WRONG_ANSWER_COUNT
from render.pdf.line_equations_worksheet import render_line_equations_worksheet

from .common import (
    AnswerKey,
    HeaderOptions,
    Problems,
    SelfCheckTiles,
    TilePattern,
    Title,
    at_most_one_question_per_tile,
    tile_slots,
)
from .lines import (
    SHEET_LARGEST_COORDINATE,
    LargestCoordinate,
    LargestDenominator,
    LineNumberStyles,
    WholeIntercepts,
    boxes_to_untick,
    enough_lines,
)

# a LineForm value a line is graphed or tabled from
GraphingGivenChoice = Literal[
    "slope_intercept",
    "standard",
    "point_slope",
    "slope_and_intercept",
    "intercepts",
    "point_and_slope",
    "two_points",
    "vertical",
    "horizontal",
    "graph",
]


# Lines given as checkbox labels, on the graphing sheet: each form's name
GRAPHING_GIVEN_LABELS: dict[str, JsonValue] = {
    form.value: LINE_FORM_NAMES[form] for form in GRAPHING_GIVENS
}


GraphingAskedChoice = Literal["graph", "table"]  # a LineForm value graphing lines asks for


GRAPHING_ASKED_LABELS: dict[str, JsonValue] = {
    form.value: name for form, name in GRAPHING_ASKED_NAMES.items()
}


GraphingMultipleChoice = Annotated[
    bool,
    Field(
        title="Multiple choice",
        description=f"Shows {WRONG_ANSWER_COUNT + 1} graphs or tables to choose from instead of a "
        "blank grid or table.",
    ),
]


class GraphingLinearEquationsOptions(HeaderOptions):
    """
    Options for the graphing linear equations kind, built on the core. There is no seed: every
    sheet is new.
    """

    title: Title = GRAPHING_LINEAR_EQUATIONS_NAME
    problems: Problems = 6
    # Each problem takes the next pair of a given and what is asked from a shuffled deck of those
    # that can be asked. Every given starts ticked; a graph is only tabled.
    given: list[GraphingGivenChoice] = Field(
        [
            "slope_intercept",
            "standard",
            "point_slope",
            "slope_and_intercept",
            "intercepts",
            "point_and_slope",
            "two_points",
            "vertical",
            "horizontal",
            "graph",
        ],
        min_length=1,
        title="Lines given as",
        json_schema_extra={"labels": GRAPHING_GIVEN_LABELS},
    )
    asked: list[GraphingAskedChoice] = Field(
        ["graph", "table"],
        min_length=1,
        title="Questions ask to",
        json_schema_extra={"labels": GRAPHING_ASKED_LABELS},
    )
    largest_coordinate: LargestCoordinate = SHEET_LARGEST_COORDINATE
    largest_denominator: LargestDenominator = DEFAULT_LARGEST_DENOMINATOR
    whole_intercepts: WholeIntercepts = False
    number_styles: LineNumberStyles = Field(["fraction", "decimal"])
    answer_key: AnswerKey = False
    multiple_choice: GraphingMultipleChoice = False
    # Tiles replace the blank grids and tables with an answer bank of the graphs and tables. No
    # line repeats, so no answer does.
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
    def _a_question_can_be_made(self) -> Self:
        givens, asked = _graphing_givens(self), _graphing_asked(self)
        if not any(can_graph(given, form) for given in givens for form in asked):
            raise ValueError(
                "asked: none of these fits the lines given. A table is completed from an "
                "equation or a graph, never from x = a, and a graph isn't graphed again"
            )
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
        enough_lines(
            self.problems,
            self.largest_coordinate,
            self.largest_denominator,
            "repeats",
            self._count_lines,
            self._unticks,
        )
        return self

    def _count_lines(
        self,
        largest_coordinate: int,
        largest_denominator: int,
        givens: Sequence[LineForm] | None = None,
    ) -> int:
        """
        Return how many problems these options allow without repeating a line, up to the number
        asked, or allow with ``givens`` instead of the ticked ones.
        """
        return count_possible_graphs(
            _graphing_givens(self) if givens is None else givens,
            _graphing_asked(self),
            largest_coordinate=largest_coordinate,
            largest_denominator=largest_denominator,
            whole_intercepts=self.whole_intercepts,
            number_styles=[NumberStyle(style) for style in self.number_styles],
            limit=self.problems,
        )

    def _unticks(self) -> list[str]:
        """
        Return the labels of the ticked givens, such as x = a and y = b with few lines at a small
        largest number, whose unticking would allow the problems, as ``boxes_to_untick`` finds
        them.
        """
        asked = _graphing_asked(self)
        givens = boxes_to_untick(
            _graphing_givens(self),
            lambda given: any(can_graph(each, form) for each in given for form in asked),
            lambda given: self._count_lines(
                self.largest_coordinate, self.largest_denominator, given
            ),
            self.problems,
        )
        return [LINE_FORM_NAMES[given] for given in givens]


def draw(options: GraphingLinearEquationsOptions, out: BinaryIO) -> None:
    render_line_equations_worksheet(
        questions=generate_graphing_questions(
            options.problems,
            _graphing_givens(options),
            _graphing_asked(options),
            largest_coordinate=options.largest_coordinate,
            largest_denominator=options.largest_denominator,
            whole_intercepts=options.whole_intercepts,
            number_styles=[NumberStyle(style) for style in options.number_styles],
            wrong_answer_count=WRONG_ANSWER_COUNT if options.multiple_choice else 0,
            distinct_answers=options.self_check_tiles,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )


def _graphing_givens(options: GraphingLinearEquationsOptions) -> list[LineForm]:
    """Return the ticked givens, each once, in the order of ``GRAPHING_GIVENS``."""
    return [given for given in GRAPHING_GIVENS if given.value in options.given]


def _graphing_asked(options: GraphingLinearEquationsOptions) -> list[LineForm]:
    """Return the ticked asks, each once, in the order of ``GRAPHING_ASKED``."""
    return [form for form in GRAPHING_ASKED if form.value in options.asked]
