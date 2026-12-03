"""Options and PDF adapter for the ``slope_and_intercepts`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.line_equations.data import (
    LineFeature,
    LineForm,
)
from core.line_equations.generator import (
    DEFAULT_LARGEST_DENOMINATOR,
    can_ask,
    count_possible_lines,
    generate_line_questions,
)
from core.line_equations.representation import (
    FEATURE_NAMES,
    SLOPE_AND_INTERCEPTS_NAME,
)
from core.line_equations.representation import (
    FORM_NAMES as LINE_FORM_NAMES,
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
    BlankGrids,
    LargestCoordinate,
    LargestDenominator,
    LineMultipleChoice,
    LineNumberStyles,
    WholeIntercepts,
    boxes_to_untick,
    enough_lines,
)

# a LineForm value
LineFormChoice = Literal[
    "slope_intercept",
    "standard",
    "point_slope",
    "point_and_slope",
    "two_points",
    "vertical",
    "horizontal",
    "table",
    "graph",
]


# Lines given as checkbox labels: each form's name, with what it looks like
LINE_FORM_LABELS: dict[str, JsonValue] = {
    form.value: name for form, name in LINE_FORM_NAMES.items()
}


LineFeatureChoice = Literal[
    "slope", "rate_of_change", "y_intercept", "x_intercept", "zero", "slope_and_y_intercept"
]


# Questions ask for checkbox labels: each feature's name
LINE_FEATURE_LABELS: dict[str, JsonValue] = {
    feature.value: name for feature, name in FEATURE_NAMES.items()
}


InterceptAnswerChoice = Literal["number", "point"]


# Intercepts as checkbox labels: each shows what the answer looks like
INTERCEPT_ANSWER_LABELS: dict[str, JsonValue] = {
    "number": "Numbers (2)",
    "point": "Ordered pairs ((0, 2))",
}


class SlopeAndInterceptsOptions(HeaderOptions):
    """
    Options for the slope and intercepts kind, built on the core. There is no seed: every sheet is
    new.
    """

    title: Title = SLOPE_AND_INTERCEPTS_NAME
    problems: Problems = 6
    # Each problem takes the next pair of a form and a question from a shuffled deck of those
    # that can be asked.
    # Every form starts ticked, x = a and y = b too, which makes them about 1 question in 7.
    given: list[LineFormChoice] = Field(
        [
            "slope_intercept",
            "standard",
            "point_slope",
            "point_and_slope",
            "two_points",
            "vertical",
            "horizontal",
            "table",
            "graph",
        ],
        min_length=1,
        title="Lines given as",
        json_schema_extra={"labels": LINE_FORM_LABELS},
    )
    blank_grids: BlankGrids = True
    asked: list[LineFeatureChoice] = Field(
        ["slope", "rate_of_change", "y_intercept", "x_intercept", "zero", "slope_and_y_intercept"],
        min_length=1,
        title="Questions ask for",
        json_schema_extra={"labels": LINE_FEATURE_LABELS},
    )
    # How an x- or y-intercept is answered, each question's drawn from those ticked. The page
    # shows these only while an intercept is ticked (see builder.html).
    intercept_answers: list[InterceptAnswerChoice] = Field(
        ["number", "point"],
        min_length=1,
        title="Intercepts as",
        json_schema_extra={"labels": INTERCEPT_ANSWER_LABELS},
    )
    largest_coordinate: LargestCoordinate = SHEET_LARGEST_COORDINATE
    largest_denominator: LargestDenominator = DEFAULT_LARGEST_DENOMINATOR
    whole_intercepts: WholeIntercepts = False
    number_styles: LineNumberStyles = Field(["fraction", "decimal"])
    answer_key: AnswerKey = False
    multiple_choice: LineMultipleChoice = False
    # Tiles replace the answer lines with an answer bank page, every answer different.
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
        given, asked = _line_forms(self), _line_features(self)
        if not any(can_ask(form, feature) for form in given for feature in asked):
            raise ValueError(
                "asked: none of these fits the lines given. A vertical line has only a slope and "
                "an x-intercept, a horizontal line has no x-intercept or zero, and a point and "
                "the slope give the slope away"
            )
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
        # Each form shows the lines its options allow, and no line repeats on a sheet; with
        # tiles, no answer does.
        repeats = "repeated answers" if self.self_check_tiles else "repeats"
        enough_lines(
            self.problems,
            self.largest_coordinate,
            self.largest_denominator,
            repeats,
            self._count_lines,
            self._unticks,
        )
        return self

    def _count_lines(
        self,
        largest_coordinate: int,
        largest_denominator: int,
        forms: Sequence[LineForm] | None = None,
    ) -> int:
        """
        Return how many problems these options allow without repeating a line, up to the number
        asked, or allow with ``forms`` given instead of the ticked ones.
        """
        return count_possible_lines(
            _line_forms(self) if forms is None else forms,
            _line_features(self),
            largest_coordinate=largest_coordinate,
            largest_denominator=largest_denominator,
            whole_intercepts=self.whole_intercepts,
            number_styles=[NumberStyle(style) for style in self.number_styles],
            distinct_answers=self.self_check_tiles,
            limit=self.problems,
        )

    def _unticks(self) -> list[str]:
        """
        Return the labels of the ticked forms, such as x = a with few lines at a small largest
        number, whose unticking would allow the problems, as ``boxes_to_untick`` finds them.
        """
        features = _line_features(self)
        forms = boxes_to_untick(
            _line_forms(self),
            lambda given: any(can_ask(form, feature) for form in given for feature in features),
            lambda given: self._count_lines(
                self.largest_coordinate, self.largest_denominator, given
            ),
            self.problems,
        )
        return [LINE_FORM_NAMES[form] for form in forms]


def draw(options: SlopeAndInterceptsOptions, out: BinaryIO) -> None:
    render_line_equations_worksheet(
        questions=generate_line_questions(
            options.problems,
            _line_forms(options),
            _line_features(options),
            largest_coordinate=options.largest_coordinate,
            largest_denominator=options.largest_denominator,
            whole_intercepts=options.whole_intercepts,
            number_styles=[NumberStyle(style) for style in options.number_styles],
            as_point_choices=[answer == "point" for answer in options.intercept_answers],
            wrong_answer_count=WRONG_ANSWER_COUNT if options.multiple_choice else 0,
            distinct_answers=options.self_check_tiles,
            blank_grids=options.blank_grids,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )


def _line_forms(options: SlopeAndInterceptsOptions) -> list[LineForm]:
    """Return the ticked forms, each once, in the order of ``LineForm``."""
    return [form for form in LineForm if form.value in options.given]


def _line_features(options: SlopeAndInterceptsOptions) -> list[LineFeature]:
    """Return the ticked features, each once, in the order of ``LineFeature``."""
    return [feature for feature in LineFeature if feature.value in options.asked]
