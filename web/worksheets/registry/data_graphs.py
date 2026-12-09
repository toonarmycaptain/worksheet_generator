"""Options and PDF adapter for the ``data_graphs`` kind."""

from __future__ import annotations

import random
from typing import Annotated, BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.discrete_data.data import DataDisplay, DiscreteDataPart
from core.discrete_data.generator import (
    TILE_PARTS,
    available_parts,
    generate_discrete_data_problems,
    most_tile_problems,
)
from core.self_check_tiles import SLOTS
from render.pdf.data_graphs_worksheet import render_data_graphs_worksheet
from render.pdf.graphics.data_displays import NumberListStyle

from .common import (
    AnswerKey,
    Choice,
    HeaderOptions,
    JoinMenus,
    Mixed,
    Problems,
    TilePattern,
    TilePatternChoice,
    Title,
    listed,
    tile_slots,
)


class NumberListStyleChoice(Choice):
    """The ways to show a list of numbers."""

    core: NumberListStyle
    GRID = "grid", NumberListStyle.GRID, "Grid"
    COMMAS = "commas", NumberListStyle.COMMAS, "Commas"


# A list style, or mixed, where each list's style is drawn at random
MixedListStyleChoice = Annotated[NumberListStyleChoice | Mixed, JoinMenus("Mix")]


class DataDisplayChoice(Choice):
    """The Graphs and tables checkboxes."""

    core: DataDisplay
    TABLE = "table", DataDisplay.TABLE, "Frequency table"
    TALLY_TABLE = "tally_table", DataDisplay.TALLY_TABLE, "Tally table"
    PICTOGRAPH = "pictograph", DataDisplay.PICTOGRAPH, "Pictograph"
    BAR_GRAPH = "bar_graph", DataDisplay.BAR_GRAPH, "Bar graph"
    DOT_PLOT = "dot_plot", DataDisplay.DOT_PLOT, "Dot plot"
    LIST = "list", DataDisplay.LIST, "List of numbers"


class DataPartChoice(Choice):
    """The Questions checkboxes."""

    core: DiscreteDataPart
    ANOTHER_DISPLAY = (
        "another_display",
        DiscreteDataPart.ANOTHER_DISPLAY,
        "Show the data another way",
    )
    READ_COUNTS = "read_counts", DiscreteDataPart.READ_COUNTS, "Read the counts"
    FIND_ERROR = "find_error", DiscreteDataPart.FIND_ERROR, "Find the error"
    DOESNT_MATCH = "doesnt_match", DiscreteDataPart.DOESNT_MATCH, "Which one doesn't match"
    ONE_STEP = "one_step", DiscreteDataPart.ONE_STEP, "One-step word problem"
    TWO_STEP = "two_step", DiscreteDataPart.TWO_STEP, "Two-step word problem"


class DataGraphsOptions(HeaderOptions):
    """
    Options for the data and graphs kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = "Data and Graphs — Read, Complete, Solve"
    problems: Problems = 4
    # The data sets are shown in the ticked displays. The page greys out the questions they
    # can't make.
    displays: list[DataDisplayChoice] = Field(
        list(DataDisplayChoice),
        min_length=1,
        title="Graphs and tables",
        description="A list of numbers is plotted as a dot plot on a number line.",
    )
    # Each problem asks one of the first four ticked first, dealt in turn, then the word problems.
    questions: list[DataPartChoice] = Field(
        list(DataPartChoice),
        min_length=1,
        title="Questions",
    )
    list_style: MixedListStyleChoice = Field(
        NumberListStyleChoice.GRID,
        title="Show lists of numbers as",
        json_schema_extra={"input": "radio"},
    )
    multiple_choice: bool = Field(
        False,
        title="Multiple choice",
        description="Lettered choices instead of written answers: the matching graph or table, "
        "list, fix or number. The wrong ones are common mistakes. Which one doesn't match "
        "always has choices, and with self-check tiles, the word problems keep their tiles.",
    )
    answer_key: AnswerKey = False
    # Tiles take the word problems' answers, one tile each, and add an answer bank page. The
    # page greys them out while no word problem is ticked.
    self_check_tiles: bool = Field(
        False,
        title="Self-check tile answers",
        description="Swaps the answer boxes for an answer bank and a picture to match against "
        f"the flipped case. Each word problem takes one of the {SLOTS} tiles, so ticking this "
        f"sets the problems to {SLOTS // len(TILE_PARTS)} with both word problems, or "
        f"{SLOTS} with one.",
    )
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @model_validator(mode="after")
    def _displays_make_the_questions(self) -> Self:
        # Some questions need displays of more than one kind, or ones whose counts take reading.
        available = available_parts(_displays(self.displays))
        missing = [choice for choice in self.questions if choice.core not in available]
        if missing:
            names = [choice.label for choice in missing]
            raise ValueError(f"questions: those graphs and tables can't make {listed(names)}")
        return self

    @model_validator(mode="after")
    def _tiles_fit(self) -> Self:
        # Each word problem takes a tile, and question n's tiles follow question n - 1's.
        if self.self_check_tiles:
            per_problem = sum(part in _parts(self.questions) for part in TILE_PARTS)
            if not per_problem:
                raise ValueError("self_check_tiles: needs a one-step or two-step word problem")
            if self.problems * per_problem > SLOTS:
                raise ValueError(
                    f"problems: self-check tiles has {SLOTS} tiles, one for each word problem, "
                    f"so at most {SLOTS // per_problem}"
                )
            most = most_tile_problems(_displays(self.displays), _parts(self.questions))
            if most is not None and self.problems > most:
                doesnt_match = DataPartChoice.DOESNT_MATCH.label
                raise ValueError(
                    f"problems: at most {most} with a different answer on every tile, as "
                    f"{doesnt_match} has few different answers with those graphs and tables. "
                    "Tick more graphs and tables or questions, or untick it"
                )
        return self


def draw(options: DataGraphsOptions, out: BinaryIO) -> None:
    problems = generate_discrete_data_problems(
        options.problems,
        _displays(options.displays),
        _parts(options.questions),
        multiple_choice=options.multiple_choice,
        distinct_answers=options.self_check_tiles,
    )
    tiles = sum(len(problem.word_problems) for problem in problems)
    render_data_graphs_worksheet(
        problems=problems,
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        list_styles=_list_styles(options.list_style, len(problems)),
        slot_of=tile_slots(options.tile_pattern, tiles) if options.self_check_tiles else None,
    )


def _list_styles(choice: MixedListStyleChoice, count: int) -> list[NumberListStyle]:
    """Return each problem's list style: the one chosen, or for mixed, one drawn at random."""
    if choice is Mixed.MIXED:
        return [random.choice(list(NumberListStyle)) for _ in range(count)]
    return [choice.core] * count


def _displays(ticked: list[DataDisplayChoice]) -> list[DataDisplay]:
    """Return the ticked graphs and tables, in the order sent."""
    return [choice.core for choice in ticked]


def _parts(ticked: list[DataPartChoice]) -> list[DiscreteDataPart]:
    """Return the ticked questions, in the order sent."""
    return [choice.core for choice in ticked]
