"""
Tests for the pattern rules PDF endpoint, which shares its generator and renderer with numerical
patterns.

A valid request must return a PDF with the expected filename and cache header, call the
generator with the settings its options describe, and draw the questions the generator returns:
its ``pdf_text`` must equal that of the PDF the renderer makes from them. An invalid request
must return 422 with the Django Ninja validation error and no PDF headers. The renderer itself
is tested in ``test_numerical_patterns_worksheet``, and the generator in
``test_core/test_numerical_patterns``.

The endpoint's generator is replaced: it records what it's called with, and returns the case's
questions, or raises its error. A valid request calls it twice, first to draw nothing, which
checks the limits leave a rule, then for the real count. ``conventional_slot_of``, which gives
the slots of the simple tile pattern, returns the slots of a real case, and ``random.shuffle``,
which orders the complex pattern's, reverses the list. In the rows marked ``short_count``, the
two functions that count the different answers the limits allow are replaced:
``count_possible_answers``, for tables to complete, finds 6 until a limit is raised to the one
that the refusal of those alone names, and ``count_possible_rule_numbers`` finds 4 until one is
raised further, to the one that the refusals with rules' numbers name.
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
    FRACTION_BAR_TABLE,
    KIND_DIAGRAM,
    KIND_EXPLAIN,
    KIND_NAMED_STORY_TABLE,
    KIND_NAMED_TABLE,
    KIND_STATEMENT_QUESTION,
    KIND_STORY_GRAPH_QUESTION,
    KIND_WHICH_GRAPH_QUESTION,
    NUMBER_ACROSS,
    NUMBER_ACROSS_QUESTION,
    NUMBER_CENTS,
    NUMBER_FRACTION_BAR,
    NUMBER_GRAPH,
    NUMBER_LISTS,
    NUMBER_LISTS_LONGER,
    NUMBER_LISTS_QUESTION,
    NUMBER_TABLE,
    REAL_CASE_SLOTS,
)
from tests.helpers import (
    conventional_slot_of_returns,
    pdf_text,
    refused,
    render_numerical_patterns,
    reverse_shuffle,
)

DEFAULT_TYPES = [QuestionType.KIND, QuestionType.RULE_NUMBER]
DEFAULTS: dict[str, Any] = {
    "operations": [Operation.MULTIPLY, Operation.ADD, Operation.SUBTRACT, Operation.DIVIDE],
    "rule_places": [0, 1, 2],
    "given": (RuleGiven.EQUATION, RuleGiven.STORY, RuleGiven.GRAPH, RuleGiven.STORY_GRAPH),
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
            "/api/worksheets/pattern_rules.pdf?problems=1&sheet=1ab2c3",
            False,
            [Question(KIND_EXPLAIN, FreeResponse())],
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&multiple_choice=true&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("self_check_tiles: not available with multiple choice"),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graph and Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?largest_number=11&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?largest_number=1000&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?largest_factor=1&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?largest_factor=100&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?largest_addend=0&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?largest_addend=1000&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?question_types=shape&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "question_types", 0],
                        "msg": "Input should be 'kind' or 'rule_number'",
                        "ctx": {"expected": "'kind' or 'rule_number'"},
                    }
                ]
            },
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?rule_places=thousandths&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?operations=power&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?blanks=z&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?forms=sideways&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?problems=1&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=kind&shown=graph&shown=story_graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: with self-check tiles, Additive or multiplicative leaves one number out "
                "of a table. Tick Table or Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=story_table&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=table&shown=story_table&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page, or untick Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=table&forms=lists&problems=1&sheet=1ab2c3",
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?operations=divide&rule_places=tenths&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?operations=add&operations=divide&rule_places=tenths&rule_places=hundredths&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?question_types=kind&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick "
                "Whole numbers or Tenths, or untick Graph and Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=table&operations=add&rule_places=hundredths&problems=1&sheet=1ab2c3",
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=story_graph&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x \N{MINUS SIGN} a has no hundredths in its rule. "
                "Tick Whole numbers or Tenths."
            ),
            None,
            None,
        ),
        # tiles drop graphs, so a hundredths y = x - a rule is fine
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=kind&operations=subtract&rule_places=hundredths&problems=2&sheet=1ab2c3",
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=table&decimal_x=true&operations=multiply&rule_places=hundredths&sheet=1ab2c3",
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
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=graph&decimal_x=true&operations=multiply&rule_places=hundredths&problems=1&sheet=1ab2c3",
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&decimal_x=true&operations=multiply&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values, and a graph of y = x + a has no hundredths in its "
                "rule. Tick Whole numbers or Tenths, untick Decimal x-values, or untick "
                "Graph and Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=kind&shown=table&operations=multiply&rule_places=whole&largest_number=12&largest_factor=2&blanks=y&problems=12&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=kind&shown=story_table&operations=divide&rule_places=whole&largest_number=12&largest_factor=2&blanks=y&problems=12&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?shown=chart&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?division=slash&sheet=1ab2c3",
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
            "/api/worksheets/pattern_rules.pdf?division=sign&division=fraction_bar&operations=divide&problems=1&sheet=1ab2c3",
            False,
            [Question(KIND_NAMED_STORY_TABLE, FreeResponse())],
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # every option of patterns' kinds
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&shown=story_graph&operations=subtract&operations=divide&division=fraction_bar&number_bank=false&multiple_choice=true&largest_addend=30&largest_factor=9&problems=3&answer_key=true&sheet=1ab2c3",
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # a rule's number, with each way of showing a story's pairs
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&problems=3&answer_key=true&sheet=1ab2c3",
            False,
            [
                Question(NUMBER_TABLE, FreeResponse()),
                Question(NUMBER_LISTS, FreeResponse()),
                Question(NUMBER_GRAPH, FreeResponse()),
            ],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS,
                ),
                (
                    3,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS,
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": True,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # every option of rules' numbers, with multiple choice
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=story_table&forms=across&forms=lists&operations=add&operations=subtract&largest_addend=40&rule_places=tenths&rule_places=hundredths&any_hundredths=true&decimal_x=true&largest_number=500&multiple_choice=true&problems=2&answer_key=true&name_line=true&title=Starting+Amounts&label=Week+3&sheet=1ab2c3",
            False,
            [NUMBER_ACROSS_QUESTION, NUMBER_LISTS_QUESTION],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD, Operation.SUBTRACT],
                        "rule_places": [1, 2],
                        "shown": [PatternShown.STORY_TABLE],
                        "forms": [TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": True,
                        "decimal_x": True,
                        "any_hundredths": True,
                        "largest_number": 500,
                        "largest_addend": 40,
                    },
                ),
                (
                    2,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD, Operation.SUBTRACT],
                        "rule_places": [1, 2],
                        "shown": [PatternShown.STORY_TABLE],
                        "forms": [TableForm.ACROSS, TableForm.LISTS],
                        "multiple_choice": True,
                        "decimal_x": True,
                        "any_hundredths": True,
                        "largest_number": 500,
                        "largest_addend": 40,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": True,
                "title": "Starting Amounts",
                "label": "Week 3",
                "name_line": True,
            },
            "pattern_rules-week-3.pdf",
        ),
        # tiles can ask for a rule's number from a graph
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&self_check_tiles=true&shown=story_graph&problems=1&answer_key=true&sheet=1ab2c3",
            False,
            [Question(NUMBER_GRAPH, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"shown": [PatternShown.STORY_GRAPH], "distinct_answers": True},
                ),
                (
                    1,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"shown": [PatternShown.STORY_GRAPH], "distinct_answers": True},
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:1],
                "answer_key": True,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # both types on tiles, in the complex pattern
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&tile_pattern=complex&problems=2&answer_key=true&sheet=1ab2c3",
            False,
            [
                Question(KIND_NAMED_STORY_TABLE, FreeResponse()),
                Question(NUMBER_TABLE, FreeResponse()),
            ],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS | {"distinct_answers": True},
                ),
                (
                    2,
                    DEFAULT_TYPES,
                    DEFAULTS | {"distinct_answers": True},
                ),
            ],
            200,
            None,
            {
                "slot_of": (11, 10),
                "answer_key": True,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # finding a rule's number leaves nothing out of a table, so missing numbers don't matter
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&self_check_tiles=true&blanks=every_y&problems=2&sheet=1ab2c3",
            False,
            [Question(NUMBER_CENTS, FreeResponse()), Question(NUMBER_ACROSS, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"blanks": [Blanks.EVERY_Y], "distinct_answers": True},
                ),
                (
                    2,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"blanks": [Blanks.EVERY_Y], "distinct_answers": True},
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&blanks=every_y&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "blanks: self-check tiles leave one number out of each table. Tick Some y-values, "
                "Some x-values or Some of each."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&problems=13&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("problems: self-check tiles has 12 tiles, so at most 12"),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&shown=graph&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: with self-check tiles, Additive or multiplicative leaves one number out "
                "of a table. Tick Table."
            ),
            None,
            None,
        ),
        # a rule's number asked of no story: only the ways the other settings allow are named
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=table&shown=graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Tick Table from a story or "
                "Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=table&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused("shown: Find the rule's number asks about a story. Tick Table from a story."),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&shown=graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Tick Table from a story or "
                "Graph of a story, or untick Find the rule's number."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&shown=graph&forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Tick Graph of a story, or "
                "untick Find the rule's number."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&operations=add&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Tick Table from a story, or "
                "untick Find the rule's number."
            ),
            None,
            None,
        ),
        # y = ax has hundredths on a graph
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&operations=multiply&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Tick Table from a story or "
                "Graph of a story, or untick Find the rule's number."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&forms=lists&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "shown: Find the rule's number asks about a story. Untick Find the rule's number."
            ),
            None,
            None,
        ),
        # mapping diagrams only: unticking a story's table is no fix where a type has no other way
        (
            "/api/worksheets/pattern_rules.pdf?forms=lists&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page, or untick Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?forms=lists&shown=table&shown=story_table&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?forms=lists&shown=story_table&shown=story_graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page, or untick Table from a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&forms=lists&shown=story_table&shown=story_graph&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "forms: Additive or multiplicative shows a table from a story down or across "
                "the page. Tick Down the page or Across the page."
            ),
            None,
            None,
        ),
        # with a story's table unticked, both types have a way left
        (
            "/api/worksheets/pattern_rules.pdf?forms=lists&shown=table&shown=graph&shown=story_graph&problems=2&sheet=1ab2c3",
            False,
            [Question(KIND_DIAGRAM, FreeResponse()), Question(NUMBER_GRAPH, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "forms": [TableForm.LISTS],
                    },
                ),
                (
                    2,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "shown": [
                            PatternShown.TABLE,
                            PatternShown.GRAPH,
                            PatternShown.STORY_GRAPH,
                        ],
                        "forms": [TableForm.LISTS],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # a story whose rule's number is asked can be a mapping diagram
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&forms=lists&shown=story_table&problems=1&sheet=1ab2c3",
            False,
            [Question(NUMBER_LISTS_LONGER, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"shown": [PatternShown.STORY_TABLE], "forms": [TableForm.LISTS]},
                ),
                (
                    1,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"shown": [PatternShown.STORY_TABLE], "forms": [TableForm.LISTS]},
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # a story's graph has no hundredths in y = x + a, so with no other way it can't be unticked
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=story_graph&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick Whole "
                "numbers or Tenths."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=story_table&shown=story_graph&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick Whole "
                "numbers or Tenths, or untick Graph of a story."
            ),
            None,
            None,
        ),
        # Graph is ticked too, but only the other type takes it
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x + a has no hundredths in its rule. Tick Whole "
                "numbers or Tenths, or untick Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&shown=story_table&operations=add&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(NUMBER_TABLE, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE],
                    },
                ),
                (
                    1,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE],
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?shown=table&shown=story_graph&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x \N{MINUS SIGN} a has no hundredths in its rule. "
                "Tick Whole numbers or Tenths."
            ),
            None,
            None,
        ),
        # tiles show a pattern's kind in tables only, so just the other type's graph is in the way
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&operations=subtract&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "rule_places: a graph of y = x \N{MINUS SIGN} a has no hundredths in its rule. "
                "Tick Whole numbers or Tenths, or untick Graph of a story."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&shown=story_table&shown=graph&operations=subtract&rule_places=hundredths&problems=2&sheet=1ab2c3",
            False,
            [
                Question(KIND_NAMED_STORY_TABLE, FreeResponse()),
                Question(NUMBER_ACROSS, FreeResponse()),
            ],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE, PatternShown.GRAPH],
                        "distinct_answers": True,
                    },
                ),
                (
                    2,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.SUBTRACT],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE, PatternShown.GRAPH],
                        "distinct_answers": True,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # decimal x-values: a rule's number keeps whole ones, so alone it narrows nothing
        (
            "/api/worksheets/pattern_rules.pdf?question_types=rule_number&decimal_x=true&operations=multiply&rule_places=hundredths&problems=1&sheet=1ab2c3",
            False,
            [Question(NUMBER_TABLE, FreeResponse())],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY],
                        "rule_places": [2],
                        "decimal_x": True,
                    },
                ),
                (
                    1,
                    [QuestionType.RULE_NUMBER],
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
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?decimal_x=true&shown=table&shown=story_graph&operations=multiply&operations=add&rule_places=hundredths&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            refused(
                "decimal_x: y = ax with hundredths in the rule leaves no place for "
                "decimal x-values, and a graph of y = x + a has no hundredths in its "
                "rule. Tick Whole numbers or Tenths, or untick Decimal x-values."
            ),
            None,
            None,
        ),
        # with no graph, y = x + a takes the hundredths and decimal x-values both
        (
            "/api/worksheets/pattern_rules.pdf?decimal_x=true&shown=table&shown=story_table&operations=multiply&operations=add&rule_places=hundredths&problems=2&sheet=1ab2c3",
            False,
            [Question(KIND_NAMED_TABLE, FreeResponse()), Question(NUMBER_TABLE, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY, Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.TABLE, PatternShown.STORY_TABLE],
                        "decimal_x": True,
                    },
                ),
                (
                    2,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.MULTIPLY, Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.TABLE, PatternShown.STORY_TABLE],
                        "decimal_x": True,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # tiles short of rules' numbers: y = x ÷ a has 2 to the largest divisor
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&operations=divide&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"operations": [Operation.DIVIDE], "distinct_answers": True},
                )
            ],
            422,
            refused(
                "problems: at most 11 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 11, or raise the largest multiplier or "
                "divisor to 13."
            ),
            None,
            None,
        ),
        # a type sent twice is asked once
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&question_types=rule_number&operations=divide&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS | {"operations": [Operation.DIVIDE], "distinct_answers": True},
                )
            ],
            422,
            refused(
                "problems: at most 11 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 11, or raise the largest multiplier or "
                "divisor to 13."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&operations=divide&largest_factor=3&problems=3&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 3,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 2 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 2, or raise the largest multiplier or "
                "divisor to 4."
            ),
            None,
            None,
        ),
        # each fix it names
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&operations=divide&largest_factor=3&problems=2&sheet=1ab2c3",
            False,
            [
                Question(NUMBER_FRACTION_BAR, FreeResponse()),
                Question(NUMBER_GRAPH, FreeResponse()),
            ],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 3,
                    },
                ),
                (
                    2,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 3,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&operations=divide&largest_factor=4&problems=3&sheet=1ab2c3",
            False,
            [
                Question(NUMBER_FRACTION_BAR, FreeResponse()),
                Question(NUMBER_GRAPH, FreeResponse()),
                Question(NUMBER_LISTS, FreeResponse()),
            ],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 4,
                    },
                ),
                (
                    3,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 4,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:3],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&operations=add&rule_places=whole&largest_addend=11&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [0],
                        "distinct_answers": True,
                        "largest_addend": 11,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 11 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 11, or raise the largest number added or "
                "subtracted to 12."
            ),
            None,
            None,
        ),
        # fewer rules fit a graph, whatever the limits
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&shown=story_graph&operations=divide&problems=12&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "shown": [PatternShown.STORY_GRAPH],
                        "distinct_answers": True,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 10 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 10."
            ),
            None,
            None,
        ),
        # hundredths up to 1 ending in 5 are 10, and with any hundredths many more
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&shown=story_table&operations=add&rule_places=hundredths&largest_addend=1&problems=11&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE],
                        "distinct_answers": True,
                        "largest_addend": 1,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 10 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 10, or raise the largest number added or "
                "subtracted to 2."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&shown=story_table&operations=add&rule_places=hundredths&any_hundredths=true&largest_addend=1&problems=11&sheet=1ab2c3",
            False,
            [Question(NUMBER_CENTS, FreeResponse())] * 11,
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE],
                        "any_hundredths": True,
                        "distinct_answers": True,
                        "largest_addend": 1,
                    },
                ),
                (
                    11,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "operations": [Operation.ADD],
                        "rule_places": [2],
                        "shown": [PatternShown.STORY_TABLE],
                        "any_hundredths": True,
                        "distinct_answers": True,
                        "largest_addend": 1,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:11],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # with both types, rules' numbers are for half the questions: 2 to 6 for 10
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&operations=divide&largest_factor=6&problems=11&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 6,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 10 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 10, or raise the "
                "largest multiplier or divisor to 7."
            ),
            None,
            None,
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&operations=divide&largest_factor=2&problems=2&sheet=1ab2c3",
            False,
            [
                Question(FRACTION_BAR_TABLE, FreeResponse()),
                Question(NUMBER_FRACTION_BAR, FreeResponse()),
            ],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 2,
                    },
                ),
                (
                    2,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 2,
                    },
                ),
            ],
            200,
            None,
            {
                "slot_of": REAL_CASE_SLOTS[:2],
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&operations=divide&largest_factor=2&problems=3&sheet=1ab2c3",
            False,
            [],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
                        "operations": [Operation.DIVIDE],
                        "distinct_answers": True,
                        "largest_factor": 2,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 2 without repeated answers for that choice of rules, "
                "missing numbers and largest numbers. Lower problems to 2, or raise the "
                "largest multiplier or divisor to 3."
            ),
            None,
            None,
        ),
        # short counts: 4 rules' numbers alone
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=rule_number&problems=12&largest_number=20&largest_addend=10&largest_factor=5&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.RULE_NUMBER],
                    DEFAULTS
                    | {
                        "distinct_answers": True,
                        "largest_number": 20,
                        "largest_addend": 10,
                        "largest_factor": 5,
                    },
                )
            ],
            422,
            refused(
                "problems: at most 4 without repeated answers for that choice of rules and "
                "largest numbers. Lower problems to 4, or raise the largest number to 60, or "
                "raise the largest number added or subtracted to 35, or raise the largest "
                "multiplier or divisor to 9."
            ),
            None,
            None,
        ),
        # 6 tables to complete alone
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&question_types=kind&problems=12&largest_number=20&largest_addend=10&largest_factor=5&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    [QuestionType.KIND],
                    DEFAULTS
                    | {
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
        # both types: 6 tables to complete are fewer than twice the 4 rules' numbers, and each
        # raise allows enough of both
        (
            "/api/worksheets/pattern_rules.pdf?self_check_tiles=true&problems=12&largest_number=20&largest_addend=10&largest_factor=5&sheet=1ab2c3",
            True,
            [],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS
                    | {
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
                "largest number to 60, or raise the largest number added or subtracted "
                "to 35, or raise the largest multiplier or divisor to 9."
            ),
            None,
            None,
        ),
        # the smallest and largest limits
        (
            "/api/worksheets/pattern_rules.pdf?largest_number=12&largest_addend=1&largest_factor=2&problems=1&sheet=1ab2c3",
            False,
            [Question(NUMBER_GRAPH, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS | {"largest_number": 12, "largest_addend": 1, "largest_factor": 2},
                ),
                (
                    1,
                    DEFAULT_TYPES,
                    DEFAULTS | {"largest_number": 12, "largest_addend": 1, "largest_factor": 2},
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        (
            "/api/worksheets/pattern_rules.pdf?largest_number=999&largest_addend=999&largest_factor=99&problems=1&sheet=1ab2c3",
            False,
            [Question(NUMBER_TABLE, FreeResponse())],
            [
                (
                    0,
                    DEFAULT_TYPES,
                    DEFAULTS | {"largest_number": 999, "largest_addend": 999, "largest_factor": 99},
                ),
                (
                    1,
                    DEFAULT_TYPES,
                    DEFAULTS | {"largest_number": 999, "largest_addend": 999, "largest_factor": 99},
                ),
            ],
            200,
            None,
            {
                "slot_of": None,
                "answer_key": False,
                "title": "Finding a Pattern's Rule",
                "label": "Sheet A",
                "name_line": False,
            },
            "pattern_rules-sheet-a.pdf",
        ),
        # numerical patterns' question types
        (
            "/api/worksheets/pattern_rules.pdf?question_types=kind&question_types=table&sheet=1ab2c3",
            False,
            [],
            [],
            422,
            {
                "detail": [
                    {
                        "type": "literal_error",
                        "loc": ["query", "options", "question_types", 1],
                        "msg": "Input should be 'kind' or 'rule_number'",
                        "ctx": {"expected": "'kind' or 'rule_number'"},
                    }
                ]
            },
            None,
            None,
        ),
    ],
)
def test_pattern_rules_pdf(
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

    def count_tables(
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

    def count_rule_numbers(
        most: int,
        *,
        largest_number: int,
        largest_addend: int,
        largest_factor: int,
        **settings: Any,
    ) -> int:
        if largest_number >= 60 or largest_addend >= 35 or largest_factor >= 9:
            return most
        return 4

    monkeypatch.setattr(
        "worksheets.registry.numerical_patterns.generate_numerical_patterns_questions", generate
    )
    if short_count:
        monkeypatch.setattr(
            "worksheets.registry.numerical_patterns.count_possible_answers", count_tables
        )
        monkeypatch.setattr(
            "worksheets.registry.numerical_patterns.count_possible_rule_numbers",
            count_rule_numbers,
        )
    conventional_slot_of_returns(monkeypatch, REAL_CASE_SLOTS)
    reverse_shuffle(monkeypatch)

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
