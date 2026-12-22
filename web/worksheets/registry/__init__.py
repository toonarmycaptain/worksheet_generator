"""
The worksheet kinds the site serves, and how to render each one.

Each kind pairs an options schema, validated from the query string, with an adapter that
renders the PDF into a buffer. A legacy kind's adapter does what its script's ``main()`` does,
and its option names match the script's CLI flags (``--no-regroup`` becomes ``no_regroup``).
A legacy kind's booleans default to False, so an unticked HTML checkbox, which the browser
does not submit, means the default. A core kind's page sends an unticked box as false (see
builder.html), so a core boolean may default to True.

Temporary: the phase 5 CLI and the shared core replace these adapters.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO
from typing import Any, BinaryIO

from ninja import Schema

from . import (
    base_ten_blocks,
    basic_operations,
    comparing_fractions,
    data_graphs,
    equivalent_fractions,
    fraction_number_lines,
    graphing_linear_equations,
    input_output_tables,
    multiplication_models,
    naming_fractions,
    numerical_patterns,
    odd_even,
    order_of_operations,
    place_value,
    prime_composite,
    quadrilaterals,
    slope_and_intercepts,
    sorting_figures,
    strip_choice,
    unit_fractions,
    word_problem_equations,
    word_problems,
    writing_linear_equations,
)
from .legacy import (
    BlockOptions,
    DataGraphMCOptions,
    DataGraphOptions,
    MultiplicationMCOptions,
    NumberLineMCOptions,
    NumberLineOptions,
    Options,
    StripOptions,
    WordOptions,
    WorksheetOptions,
    draw_block,
    draw_data_graph,
    draw_data_graph_mc,
    draw_multiplication_mc,
    draw_number_line,
    draw_number_line_mc,
    draw_strip,
    draw_word,
    draw_worksheet,
)


@dataclass(frozen=True)
class Kind[O: Options]:
    options: type[O]
    draw: Callable[[O, int, BinaryIO], None]

    def render(self, options: O, seed: int) -> bytes:
        """Render the PDF for these options and seed, and return its bytes."""
        out = BytesIO()
        self.draw(options, seed, out)
        return out.getvalue()


@dataclass(frozen=True)
class CoreKind[O: Schema]:
    """A kind built on the core. Unlike ``Kind``, it takes no seed."""

    options: type[O]
    draw: Callable[[O, BinaryIO], None]

    def render(self, options: O) -> bytes:
        """Render the PDF for these options, and return its bytes."""
        out = BytesIO()
        self.draw(options, out)
        return out.getvalue()


# The imported scripts, and the only kinds the /legacy page shows.
# kind (used in the URL and the PDF filename) -> how to make it
LEGACY_KINDS: dict[str, Kind[Any]] = {
    "block": Kind(BlockOptions, draw_block),
    "word": Kind(WordOptions, draw_word),
    "strip": Kind(StripOptions, draw_strip),
    "number_line": Kind(NumberLineOptions, draw_number_line),
    "number_line_mc": Kind(NumberLineMCOptions, draw_number_line_mc),
    "multiplication_mc": Kind(MultiplicationMCOptions, draw_multiplication_mc),
    "data_graph": Kind(DataGraphOptions, draw_data_graph),
    "data_graph_mc": Kind(DataGraphMCOptions, draw_data_graph_mc),
    "worksheet": Kind(WorksheetOptions, draw_worksheet),
}


# The kinds built on the core.
CORE_KINDS: dict[str, CoreKind[Any]] = {
    "basic_operations": CoreKind(basic_operations.BasicOperationOptions, basic_operations.draw),
    "place_value": CoreKind(place_value.PlaceValueOptions, place_value.draw),
    "word_problems": CoreKind(word_problems.WordProblemOptions, word_problems.draw),
    "strip_choice": CoreKind(strip_choice.StripChoiceOptions, strip_choice.draw),
    "base_ten_blocks": CoreKind(base_ten_blocks.BaseTenBlocksOptions, base_ten_blocks.draw),
    "multiplication_models": CoreKind(
        multiplication_models.MultiplicationModelsOptions, multiplication_models.draw
    ),
    "data_graphs": CoreKind(data_graphs.DataGraphsOptions, data_graphs.draw),
    "input_output_tables": CoreKind(
        input_output_tables.InputOutputTableOptions, input_output_tables.draw
    ),
    "numerical_patterns": CoreKind(
        numerical_patterns.NumericalPatternsOptions, numerical_patterns.draw
    ),
    "pattern_rules": CoreKind(numerical_patterns.PatternRulesOptions, numerical_patterns.draw),
    "prime_composite": CoreKind(prime_composite.PrimeCompositeOptions, prime_composite.draw),
    "odd_even": CoreKind(odd_even.OddEvenOptions, odd_even.draw),
    "naming_fractions": CoreKind(naming_fractions.NamingFractionsOptions, naming_fractions.draw),
    "fraction_number_lines": CoreKind(
        fraction_number_lines.FractionNumberLinesOptions, fraction_number_lines.draw
    ),
    "unit_fractions": CoreKind(unit_fractions.UnitFractionsOptions, unit_fractions.draw),
    "equivalent_fractions": CoreKind(
        equivalent_fractions.EquivalentFractionsOptions, equivalent_fractions.draw
    ),
    "comparing_fractions": CoreKind(
        comparing_fractions.ComparingFractionsOptions, comparing_fractions.draw
    ),
    "order_of_operations": CoreKind(
        order_of_operations.OrderOfOperationsOptions, order_of_operations.draw
    ),
    "word_problem_equations": CoreKind(
        word_problem_equations.WordProblemEquationsOptions, word_problem_equations.draw
    ),
    "slope_and_intercepts": CoreKind(
        slope_and_intercepts.SlopeAndInterceptsOptions, slope_and_intercepts.draw
    ),
    "writing_linear_equations": CoreKind(
        writing_linear_equations.WritingLinearEquationsOptions, writing_linear_equations.draw
    ),
    "graphing_linear_equations": CoreKind(
        graphing_linear_equations.GraphingLinearEquationsOptions, graphing_linear_equations.draw
    ),
    "quadrilaterals": CoreKind(quadrilaterals.QuadrilateralsOptions, quadrilaterals.draw),
    "sorting_figures": CoreKind(sorting_figures.SortingFiguresOptions, sorting_figures.draw),
}
