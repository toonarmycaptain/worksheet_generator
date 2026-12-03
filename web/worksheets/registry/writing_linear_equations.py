"""Options and PDF adapter for the ``writing_linear_equations`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.line_equations.data import (
    EQUATION_FORMS,
    EQUATION_GIVENS,
    LineForm,
    Relation,
)
from core.line_equations.generator import (
    DEFAULT_LARGEST_DENOMINATOR,
    can_write,
    count_possible_equations,
    generate_equation_questions,
)
from core.line_equations.representation import (
    EQUATION_GIVEN_NAMES,
    WRITING_LINEAR_EQUATIONS_NAME,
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

# a LineForm or Relation value a line's equation is written from
EquationGivenChoice = Literal[
    "slope_intercept",
    "standard",
    "point_slope",
    "point_and_slope",
    "two_points",
    "table",
    "graph",
    "parallel",
    "perpendicular",
]


# Lines given as checkbox labels, on the writing equations sheet: each form's name, with what it
# looks like, or each relation's
EQUATION_GIVEN_LABELS: dict[str, JsonValue] = {
    given.value: name for given, name in EQUATION_GIVEN_NAMES.items()
}


# a LineForm value an equation is written in
EquationFormChoice = Literal["slope_intercept", "standard", "point_slope", "vertical", "horizontal"]


# Write equations in checkbox labels: each form's name, with what it looks like
EQUATION_FORM_LABELS: dict[str, JsonValue] = {
    form.value: LINE_FORM_NAMES[form] for form in EQUATION_FORMS
}


# The page shows this only while x = a or y = b is ticked (see builder.html).
Statements = Annotated[
    bool,
    Field(
        title="Also ask for the slope or direction",
        description="About half the vertical and horizontal lines also ask for the slope, or "
        "whether the line is parallel or perpendicular to the x-axis.",
    ),
]


class WritingLinearEquationsOptions(HeaderOptions):
    """
    Options for the writing linear equations kind, built on the core. There is no seed: every
    sheet is new.
    """

    title: Title = WRITING_LINEAR_EQUATIONS_NAME
    problems: Problems = 6
    # Each problem takes the next pair of a given and a form from a shuffled deck of those that
    # can be asked.
    given: list[EquationGivenChoice] = Field(
        [
            "slope_intercept",
            "standard",
            "point_slope",
            "point_and_slope",
            "two_points",
            "table",
            "graph",
            "parallel",
            "perpendicular",
        ],
        min_length=1,
        title="Lines given as",
        json_schema_extra={"labels": EQUATION_GIVEN_LABELS},
    )
    blank_grids: BlankGrids = True
    # Every form starts ticked, x = a and y = b too, which makes them about 1 question in 3: x = a
    # is asked of two points, a point and slope, a graph and both relations, and y = b of those
    # and a table.
    asked: list[EquationFormChoice] = Field(
        ["slope_intercept", "standard", "point_slope", "vertical", "horizontal"],
        min_length=1,
        title="Write equations in",
        json_schema_extra={"labels": EQUATION_FORM_LABELS},
    )
    statements: Statements = True
    largest_coordinate: LargestCoordinate = SHEET_LARGEST_COORDINATE
    largest_denominator: LargestDenominator = DEFAULT_LARGEST_DENOMINATOR
    whole_intercepts: WholeIntercepts = False
    number_styles: LineNumberStyles = Field(["fraction", "decimal"])
    answer_key: AnswerKey = False
    multiple_choice: LineMultipleChoice = False
    # Tiles replace the answer lines with an answer bank page. No line repeats, so no answer
    # does.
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
        givens, forms = _equation_givens(self), _equation_forms(self)
        if not any(can_write(given, form) for given in givens for form in forms):
            raise ValueError(
                "asked: none of these can be written from the lines given. An equation isn't "
                "rewritten in its own form, and point-slope form, x = a and y = b need a point "
                "given"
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
        givens: Sequence[LineForm | Relation] | None = None,
        forms: Sequence[LineForm] | None = None,
    ) -> int:
        """
        Return how many problems these options allow without repeating a line, up to the number
        asked, or allow with ``givens`` or ``forms`` instead of the ticked ones.
        """
        return count_possible_equations(
            _equation_givens(self) if givens is None else givens,
            _equation_forms(self) if forms is None else forms,
            largest_coordinate=largest_coordinate,
            largest_denominator=largest_denominator,
            whole_intercepts=self.whole_intercepts,
            number_styles=[NumberStyle(style) for style in self.number_styles],
            limit=self.problems,
        )

    def _unticks(self) -> list[str]:
        """
        Return the labels of the ticked forms, such as x = a and y = b with few lines at a small
        largest number, or failing those, of the ticked givens, whose unticking would allow the
        problems, as ``boxes_to_untick`` finds them.
        """
        givens, forms = _equation_givens(self), _equation_forms(self)
        numbers = self.largest_coordinate, self.largest_denominator
        written = boxes_to_untick(
            forms,
            lambda asked: any(can_write(given, form) for given in givens for form in asked),
            lambda asked: self._count_lines(*numbers, forms=asked),
            self.problems,
        )
        if written:
            return [LINE_FORM_NAMES[form] for form in written]
        shown = boxes_to_untick(
            givens,
            lambda given: any(can_write(each, form) for each in given for form in forms),
            lambda given: self._count_lines(*numbers, givens=given),
            self.problems,
        )
        return [EQUATION_GIVEN_NAMES[given] for given in shown]


def draw(options: WritingLinearEquationsOptions, out: BinaryIO) -> None:
    render_line_equations_worksheet(
        questions=generate_equation_questions(
            options.problems,
            _equation_givens(options),
            _equation_forms(options),
            largest_coordinate=options.largest_coordinate,
            largest_denominator=options.largest_denominator,
            whole_intercepts=options.whole_intercepts,
            number_styles=[NumberStyle(style) for style in options.number_styles],
            wrong_answer_count=WRONG_ANSWER_COUNT if options.multiple_choice else 0,
            blank_grids=options.blank_grids,
            statements=options.statements,
        ),
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
    )


def _equation_givens(options: WritingLinearEquationsOptions) -> list[LineForm | Relation]:
    """Return the ticked givens, each once, in the order of ``EQUATION_GIVENS``."""
    return [given for given in EQUATION_GIVENS if given.value in options.given]


def _equation_forms(options: WritingLinearEquationsOptions) -> list[LineForm]:
    """Return the ticked forms, each once, in the order of ``EQUATION_FORMS``."""
    return [form for form in EQUATION_FORMS if form.value in options.asked]
