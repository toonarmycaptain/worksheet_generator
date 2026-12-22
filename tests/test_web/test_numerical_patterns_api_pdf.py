"""
Tests for the numerical patterns PDF endpoint.

A valid request must return a PDF with the expected filename and cache header, call the
generator with the settings its options describe, and draw the questions the generator returns:
its ``pdf_text`` must equal that of the PDF the renderer makes from them. An invalid request
must return 422 with the Django Ninja validation error and no PDF headers. The renderer itself
is tested in ``test_numerical_patterns_worksheet``, and the generator in
``test_core/test_numerical_patterns``.

The endpoint's generator is replaced: it records what it's called with, and returns the case's
questions, or raises its error. A valid request calls it twice, first to draw nothing, which
checks the limits leave a rule, then for the real count. ``conventional_slot_of``, which gives
the slots of the simple tile pattern, returns the slots of a real case. In the rows marked
``short_count``, ``count_possible_answers``, which counts the different answers the limits
allow, is replaced by one that finds 6 until a limit is raised past the one that refusal names.
"""

from typing import Any

import pytest
from django.test import Client

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    Blanks,
    PatternQuestion,
    PatternShown,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.question import FreeResponse, Question
from tests.data import (
    CHOOSE_GRAPH_QUESTION,
    CHOOSE_TABLE_QUESTION,
    EQUATION_TABLE,
    FRACTION_BAR_TABLE,
    KIND_DIAGRAM,
    KIND_EXPLAIN,
    KIND_NAMED_STORY_TABLE,
    KIND_NAMED_TABLE,
    KIND_STATEMENT_QUESTION,
    KIND_STORY_GRAPH_QUESTION,
    KIND_WHICH_GRAPH_QUESTION,
    LISTS_TABLE,
    MONEY_TABLE,
    ONE_BLANK_TABLE,
    PLOT_GRAPH,
    REAL_CASE_SLOTS,
)
from tests.helpers import (
    conventional_slot_of_returns,
    pdf_text,
    refused,
    render_numerical_patterns,
)

DEFAULT_TYPES = [QuestionType.TABLE, QuestionType.GRAPH, QuestionType.KIND]
DEFAULTS: dict[str, Any] = {
    "operations": [Operation.MULTIPLY, Operation.ADD, Operation.SUBTRACT, Operation.DIVIDE],
    "rule_places": [0, 1, 2],
    "given": [RuleGiven.EQUATION, RuleGiven.STORY, RuleGiven.GRAPH, RuleGiven.STORY_GRAPH],
    "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
    "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
    "multiple_choice": False,
    "number_bank": True,
    "decimal_x": False,
    "any_hundredths": False,
    "distinct_answers": False,
    "largest_number": 100,
    "largest_addend": 25,
    "largest_factor": 12,
    "shown": [
        PatternShown.TABLE,
        PatternShown.STORY_TABLE,
        PatternShown.GRAPH,
        PatternShown.STORY_GRAPH,
    ],
    "fraction_bars": [False],
}


@pytest.mark.parametrize(
    (
        "url",
        "short_count",
        "returned",
        "expected_calls",
        "status",
        "expected_json",
        "pdf_data",
        "filename",
    ),
    [
        (
            "/api/worksheets/numerical_patterns.pdf?problems=1&sheet=1ab2c3",
            False,
            [Question(EQUATION_TABLE, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS,
                ),
                (
                    1,
                    DEFAULT_TYPES,
                    DEFAULTS,
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        # every option, with multiple choice
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&question_types=graph&given=equation&given=graph&forms=across&forms=lists&operations=add&largest_addend=40&rule_places=tenths&any_hundredths=true&decimal_x=true&blanks=x&number_bank=false&largest_number=500&multiple_choice=true&problems=2&answer_key=true&name_line=true&title=Patterns&label=Week+3&sheet=1ab2c3",
            False,
            [CHOOSE_TABLE_QUESTION, CHOOSE_GRAPH_QUESTION],
            [
                (
                    0,
                    [QuestionType.TABLE, QuestionType.GRAPH],
                    {
                        "operations": [Operation.ADD],
                        "rule_places": [1],
                        "given": [RuleGiven.EQUATION, RuleGiven.GRAPH],
                        "blanks": [Blanks.X],
                        "forms": [TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": True,
                        "number_bank": False,
                        "decimal_x": True,
                        "any_hundredths": True,
                        "distinct_answers": False,
                        "largest_number": 500,
                        "largest_addend": 40,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
                (
                    2,
                    [QuestionType.TABLE, QuestionType.GRAPH],
                    {
                        "operations": [Operation.ADD],
                        "rule_places": [1],
                        "given": [RuleGiven.EQUATION, RuleGiven.GRAPH],
                        "blanks": [Blanks.X],
                        "forms": [TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": True,
                        "number_bank": False,
                        "decimal_x": True,
                        "any_hundredths": True,
                        "distinct_answers": False,
                        "largest_number": 500,
                        "largest_addend": 40,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": True,
                "title": "Patterns",
                "label": "Week 3",
                "name_line": True,
            },
            "numerical_patterns-week-3.pdf",
        ),
        # tiles: the simple pattern's slots
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&self_check_tiles=true&problems=2&sheet=1ab2c3",
            False,
            [Question(MONEY_TABLE, FreeResponse()), Question(ONE_BLANK_TABLE, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [
                            Operation.MULTIPLY,
                            Operation.ADD,
                            Operation.SUBTRACT,
                            Operation.DIVIDE,
                        ],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
                (
                    2,
                    [QuestionType.TABLE],
                    {
                        "operations": [
                            Operation.MULTIPLY,
                            Operation.ADD,
                            Operation.SUBTRACT,
                            Operation.DIVIDE,
                        ],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        # a hundredths y = x + a rule is fine with no graph
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&given=equation&operations=add&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(EQUATION_TABLE, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "given": [RuleGiven.EQUATION],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": False,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
                (
                    1,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "given": [RuleGiven.EQUATION],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": False,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        # lists with multiple choice
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&forms=lists&multiple_choice=true&problems=1&sheet=1ab2c3",
            False,
            [CHOOSE_TABLE_QUESTION],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [
                            Operation.MULTIPLY,
                            Operation.ADD,
                            Operation.SUBTRACT,
                            Operation.DIVIDE,
                        ],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.LISTS],
                        "multiple_choice": True,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": False,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
                (
                    1,
                    [QuestionType.TABLE],
                    {
                        "operations": [
                            Operation.MULTIPLY,
                            Operation.ADD,
                            Operation.SUBTRACT,
                            Operation.DIVIDE,
                        ],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.LISTS],
                        "multiple_choice": True,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": False,
                        "largest_number": 100,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&multiple_choice=true&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("question_types: Graphs can't be asked with self-check tiles"),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&problems=13&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("problems: self-check tiles has 12 tiles, so at most 12"),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&blanks=every_y&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "blanks: self-check tiles leave one number out of each table. Tick Some "
                "y-values, Some x-values or Some of each."
            ),
            None,
            None,
        ),
        # a mapping diagram to complete
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&forms=lists&problems=1&sheet=1ab2c3",
            False,
            [Question(LISTS_TABLE, FreeResponse())],
            [
                (0, [QuestionType.TABLE], DEFAULTS | {"forms": [TableForm.LISTS]}),
                (1, [QuestionType.TABLE], DEFAULTS | {"forms": [TableForm.LISTS]}),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=graph&given=graph&given=story_graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "given: a graph to choose or points to plot needs the rule given "
                "another way. Tick Equation or Story and equation."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=graph&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graphs."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&given=graph&given=story_graph&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graph and equation and Graph of a "
                "story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?given=equation&given=graph&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graphs, Graph and equation under Rule "
                "given as and Graph and Graph of a story under Pattern shown as."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&decimal_x=true&operations=multiply&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values. Tick Whole numbers or Tenths, or untick Decimal "
                "x-values."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_number=11&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be greater than or equal to 12",
                        "ctx": {"ge": 12},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_number=1000&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_number"],
                        "msg": "Input should be less than or equal to 999",
                        "ctx": {"le": 999},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_factor=1&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_factor"],
                        "msg": "Input should be greater than or equal to 2",
                        "ctx": {"ge": 2},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_factor=100&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_factor"],
                        "msg": "Input should be less than or equal to 99",
                        "ctx": {"le": 99},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_addend=0&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "greater_than_equal",
                        "loc": ["query", "largest_addend"],
                        "msg": "Input should be greater than or equal to 1",
                        "ctx": {"ge": 1},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?largest_addend=1000&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "less_than_equal",
                        "loc": ["query", "largest_addend"],
                        "msg": "Input should be less than or equal to 999",
                        "ctx": {"le": 999},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=shape&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'table', 'graph' or 'kind'",
                        "ctx": {"expected": "'table', 'graph' or 'kind'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?rule_places=thousandths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "rule_places", 0],
                        "msg": "Input should be 'whole', 'tenths' or 'hundredths'",
                        "ctx": {"expected": "'whole', 'tenths' or 'hundredths'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?operations=power&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "operations", 0],
                        "msg": "Input should be 'multiply', 'add', 'subtract' or 'divide'",
                        "ctx": {"expected": "'multiply', 'add', 'subtract' or 'divide'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?blanks=z&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "blanks", 0],
                        "msg": "Input should be 'y', 'x', 'x_and_y' or 'every_y'",
                        "ctx": {"expected": "'y', 'x', 'x_and_y' or 'every_y'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?forms=sideways&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "forms", 0],
                        "msg": "Input should be 'down', 'across' or 'lists'",
                        "ctx": {"expected": "'down', 'across' or 'lists'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?given=table&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "given", 0],
                        "msg": "Input should be 'equation', 'story', 'graph' or 'story_graph'",
                        "ctx": {"expected": "'equation', 'story', 'graph' or 'story_graph'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?problems=1&sheet=1ab2c3",
            False,
            ValueError(
                "No rule fits these limits: raise the largest number, or allow more kinds of rule."
            ),
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS,
                ),
            ],
            422,
            refused(
                "largest_number: No rule fits these limits: raise the largest number, "
                "or allow more kinds of rule."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&operations=multiply&rule_places=whole&largest_number=12&largest_factor=2&given=equation&blanks=y&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [0],
                        "given": [RuleGiven.EQUATION],
                        "blanks": [Blanks.Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 12,
                        "largest_addend": 25,
                        "largest_factor": 2,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 24."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&given=graph&operations=multiply&rule_places=whole&largest_number=12&blanks=y&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [0],
                        "given": [RuleGiven.GRAPH],
                        "blanks": [Blanks.Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 12,
                        "largest_addend": 25,
                        "largest_factor": 12,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 18."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&problems=12&largest_number=20&largest_addend=10&largest_factor=5&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [
                            Operation.MULTIPLY,
                            Operation.ADD,
                            Operation.SUBTRACT,
                            Operation.DIVIDE,
                        ],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 20,
                        "largest_addend": 10,
                        "largest_factor": 5,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 50, or raise the largest number added or subtracted to 30, or "
                "raise the largest multiplier or divisor to 7."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&problems=12&largest_number=20&largest_addend=10&largest_factor=5&operations=add&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.ADD],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 20,
                        "largest_addend": 10,
                        "largest_factor": 5,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 50, or raise the largest number added or subtracted to 30."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&problems=12&largest_number=20&largest_addend=10&largest_factor=5&operations=multiply&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [0, 1, 2],
                        "given": [
                            RuleGiven.EQUATION,
                            RuleGiven.STORY,
                            RuleGiven.GRAPH,
                            RuleGiven.STORY_GRAPH,
                        ],
                        "blanks": [Blanks.Y, Blanks.X, Blanks.X_AND_Y, Blanks.EVERY_Y],
                        "forms": [TableForm.DOWN, TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": False,
                        "number_bank": True,
                        "decimal_x": False,
                        "any_hundredths": False,
                        "distinct_answers": True,
                        "largest_number": 20,
                        "largest_addend": 10,
                        "largest_factor": 5,
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.STORY_TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "fraction_bars": [False],
                    },
                ),
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 50, or raise the largest multiplier or divisor to 7."
            ),
            None,
            None,
        ),
        # patterns whose kind is asked
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=kind&shown=graph&shown=story_graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: self-check tiles leave one number out of a table. Tick Table or "
                "Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=story_table&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: a table from a story is shown down or across the page. Tick Down "
                "the page or Across the page, or untick Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=table&shown=story_table&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: a table from a story is shown down or across the page. Tick Down "
                "the page or Across the page, or untick Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=table&forms=lists&problems=1&sheet=1ab2c3",
            False,
            [Question(KIND_DIAGRAM, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS | {"shown": [PatternShown.TABLE], "forms": [TableForm.LISTS]},
                ),
                (
                    1,
                    [QuestionType.KIND],
                    DEFAULTS | {"shown": [PatternShown.TABLE], "forms": [TableForm.LISTS]},
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?operations=divide&rule_places=tenths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: y = x ÷ a divides by whole numbers. Tick Whole numbers, or "
                "another rule."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?operations=add&operations=divide&rule_places=tenths&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: y = x ÷ a divides by whole numbers. Tick Whole numbers, or untick it."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graph and Graph of a story under "
                "Pattern shown as."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=table&operations=add&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(KIND_NAMED_TABLE, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.TABLE],
                    },
                ),
                (
                    1,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.TABLE],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=graph&operations=add&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a or y = x \N{MINUS SIGN} "
                "a has no hundredths in its rule. Tick Whole numbers or Tenths, or untick Graphs."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&question_types=kind&given=equation&given=story_graph&shown=story_graph&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x \N{MINUS SIGN} a has no hundredths in its rule. "
                "Tick Whole numbers or Tenths, or untick Graph of a story under Rule given as "
                "and Graph of a story under Pattern shown as."
            ),
            None,
            None,
        ),
        # tiles drop graphs, so a hundredths y = x - a rule is fine
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=kind&operations=subtract&rule_places=hundredths&problems=2&sheet=1ab2c3",
            False,
            [
                Question(FRACTION_BAR_TABLE, FreeResponse()),
                Question(KIND_NAMED_STORY_TABLE, FreeResponse()),
            ],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT],
                        "rule_places": [2],
                        "distinct_answers": True,
                    },
                ),
                (
                    2,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT],
                        "rule_places": [2],
                        "distinct_answers": True,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=table&decimal_x=true&operations=multiply&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values. Tick Whole numbers or Tenths, or untick Decimal "
                "x-values."
            ),
            None,
            None,
        ),
        # graphs keep whole x-values
        # graphs to plot or choose alone: decimal x-values narrow nothing, as a graph's are whole
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=graph&decimal_x=true&operations=multiply&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(PLOT_GRAPH, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.GRAPH],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [2],
                        "decimal_x": True,
                    },
                ),
                (
                    1,
                    [QuestionType.GRAPH],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [2],
                        "decimal_x": True,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=graph&decimal_x=true&operations=multiply&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(KIND_EXPLAIN, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [2],
                        "shown": [PatternShown.GRAPH],
                        "decimal_x": True,
                    },
                ),
                (
                    1,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [2],
                        "shown": [PatternShown.GRAPH],
                        "decimal_x": True,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&decimal_x=true&operations=multiply&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values, and a graph of y = x + a has no hundredths in its "
                "rule. Tick Whole numbers or Tenths, untick Decimal x-values, or untick "
                "Graph and Graph of a story under Pattern shown as."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&given=equation&given=graph&decimal_x=true&operations=multiply&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values, and a graph of y = x \N{MINUS SIGN} a has no hundredths in its "
                "rule. Tick Whole numbers or Tenths, untick Decimal x-values, or untick "
                "Graph and equation."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=table&question_types=kind&given=equation&given=graph&decimal_x=true&operations=multiply&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values, and a graph of y = x + a has no hundredths in its "
                "rule. Tick Whole numbers or Tenths, untick Decimal x-values, or untick "
                "Graph and equation under Rule given as and Graph and Graph of a story "
                "under Pattern shown as."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=kind&shown=table&operations=multiply&rule_places=whole&largest_number=12&largest_factor=2&blanks=y&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [0],
                        "shown": [PatternShown.TABLE],
                        "blanks": [Blanks.Y],
                        "distinct_answers": True,
                        "largest_number": 12,
                        "largest_factor": 2,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 24."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=kind&shown=story_table&operations=divide&rule_places=whole&largest_number=12&largest_factor=2&blanks=y&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "rule_places": [0],
                        "shown": [PatternShown.STORY_TABLE],
                        "blanks": [Blanks.Y],
                        "distinct_answers": True,
                        "largest_number": 12,
                        "largest_factor": 2,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 24."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?self_check_tiles=true&question_types=table&problems=12&largest_number=20&largest_addend=10&largest_factor=5&operations=add&operations=divide&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.TABLE],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD, Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_number": 20,
                        "largest_addend": 10,
                        "largest_factor": 5,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 6 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 6, or raise the "
                "largest number to 50, or raise the largest number added or subtracted "
                "to 30, or raise the largest multiplier or divisor to 7."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?shown=chart&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "shown", 0],
                        "msg": "Input should be 'table', 'story_table', 'graph' or 'story_graph'",
                        "ctx": {"expected": "'table', 'story_table', 'graph' or 'story_graph'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?division=slash&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "division", 0],
                        "msg": "Input should be 'sign' or 'fraction_bar'",
                        "ctx": {"expected": "'sign' or 'fraction_bar'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/numerical_patterns.pdf?division=sign&division=fraction_bar&operations=divide&problems=1&sheet=1ab2c3",
            False,
            [Question(FRACTION_BAR_TABLE, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS | {"operations": [Operation.DIVIDE], "fraction_bars": [False, True]},
                ),
                (
                    1,
                    DEFAULT_TYPES,
                    DEFAULTS | {"operations": [Operation.DIVIDE], "fraction_bars": [False, True]},
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
        # every option of patterns' kinds
        (
            "/api/worksheets/numerical_patterns.pdf?question_types=kind&shown=story_graph&operations=subtract&operations=divide&division=fraction_bar&number_bank=false&multiple_choice=true&largest_addend=30&largest_factor=9&problems=3&answer_key=true&sheet=1ab2c3",
            False,
            [KIND_STATEMENT_QUESTION, KIND_STORY_GRAPH_QUESTION, KIND_WHICH_GRAPH_QUESTION],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT, Operation.DIVIDE],
                        "shown": [PatternShown.STORY_GRAPH],
                        "multiple_choice": True,
                        "number_bank": False,
                        "largest_addend": 30,
                        "largest_factor": 9,
                        "fraction_bars": [True],
                    },
                ),
                (
                    3,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT, Operation.DIVIDE],
                        "shown": [PatternShown.STORY_GRAPH],
                        "multiple_choice": True,
                        "number_bank": False,
                        "largest_addend": 30,
                        "largest_factor": 9,
                        "fraction_bars": [True],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": True,
                "title": "Numerical Patterns",
                "label": "Sheet A",
                "name_line": False,
            },
            "numerical_patterns-sheet-a.pdf",
        ),
    ],
)
def test_numerical_patterns_pdf(
    url: str,
    short_count: bool,
    returned: list[PatternQuestion] | ValueError,
    expected_calls: list[tuple[int, list[QuestionType], dict[str, Any]]],
    status: int,
    expected_json: dict[str, Any] | None,
    pdf_data: dict[str, Any] | None,
    filename: str | None,
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The endpoint calls the generator with the request's options and returns the PDF of what it
    makes, or refuses invalid options before drawing anything.

    Asserted: the status, the filename and cache headers, then for a 200 the ``pdf_text`` equal to
    the renderer's for the returned questions, or for a 422 the whole Django Ninja error, and in
    both the generator's calls.
    """
    calls: list[tuple[int, list[QuestionType], dict[str, Any]]] = []

    def generate(
        count: int, question_types: list[QuestionType], **settings: Any
    ) -> list[PatternQuestion]:
        calls.append((count, question_types, settings))
        if isinstance(returned, ValueError):
            raise returned
        return returned if count else []

    def count(
        most: int,
        *,
        largest_number: int,
        largest_addend: int,
        largest_factor: int,
        **settings: Any,
    ) -> int:
        if largest_number >= 50 or largest_addend >= 30 or largest_factor >= 7:
            return most
        return 6

    monkeypatch.setattr(
        "worksheets.registry.numerical_patterns.generate_numerical_patterns_questions", generate
    )
    if short_count:
        monkeypatch.setattr("worksheets.registry.numerical_patterns.count_possible_answers", count)
    conventional_slot_of_returns(monkeypatch, REAL_CASE_SLOTS)

    response = client.get(url)

    assert response.status_code == status
    assert response.get("Content-Disposition") == (
        f'inline; filename="{filename}"' if filename else None
    )
    assert response.get("Cache-Control") == ("public, max-age=86400" if not expected_json else None)
    if expected_json is not None:
        assert (response.json(), calls) == (expected_json, expected_calls)
    else:
        assert pdf_data is not None
        assert not isinstance(returned, ValueError)
        expected_pdf = render_numerical_patterns(
            returned,
            pdf_data["slot_of"],
            pdf_data["answer_key"],
            pdf_data["title"],
            pdf_data["label"],
            name_line=pdf_data["name_line"],
        )
        assert (pdf_text(response.content), calls) == (pdf_text(expected_pdf), expected_calls)
