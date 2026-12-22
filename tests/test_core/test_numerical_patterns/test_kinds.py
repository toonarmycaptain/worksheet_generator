"""
Tests for generating questions on a pattern's kind, additive or multiplicative: a question of each
form with ``random`` scripted; the statements, banks and wrong tables and graphs the drawing works
from; the rules every question keeps over many real draws; and the requests the generator refuses.
"""

from collections import Counter
from dataclasses import replace
from decimal import Decimal
from typing import Any

import pytest

from core.basic_operations.data import Operation
from core.numerical_patterns import generator, kinds
from core.numerical_patterns.data import (
    Blanks,
    ChoiceRule,
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestionData,
    PatternQuestion,
    PatternShown,
    PatternTableQuestionData,
    QuadrantGrid,
    Reason,
    RuleGiven,
    Statement,
    TableForm,
    Wording,
)
from core.numerical_patterns.dealing import Dealt
from core.numerical_patterns.kinds import generate_pattern_kind_questions
from core.numerical_patterns.representation import missing_numbers
from core.question import FreeResponse, MultipleChoice, Question
from core.table_contexts import CONTEXTS, TableContext
from tests.data import (
    FLOWERS,
    GARDEN,
    GIFTS,
    ORANGES,
    PATTERN_SALE,
    READING,
    SCORES,
    SOCKS,
    pairs,
)
from tests.helpers import (
    LAST,
    choice_returns,
    increasing,
    numbers_from_mistakes,
    on_grid,
    pattern_limits,
    randint_returns_low,
    random_always_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_returns,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
TABLE, STORY_TABLE, GRAPH, STORY_GRAPH = PatternShown
DOWN, ACROSS, LISTS = TableForm
RULE, GREATER, LESS, X_STEP, X_MULTIPLE = Reason


@pytest.mark.parametrize(
    (
        "operations",
        "shown",
        "forms",
        "multiple_choice",
        "number_bank",
        "contexts",
        "randoms",
        "chosen",
        "ranged",
        "sampled",
        "expected",
    ),
    [
        pytest.param(
            [ADD],
            [TABLE],
            [DOWN],
            True,
            True,
            (),
            # evenly spaced; Input and Output; the true statement and the third longer
            [0.1, 0.1, 0.1, 0.9, 0.1, 0.9],
            [
                (ADD, 0),
                "statement",
                4,
                2,
                "decreasing",
                Wording.CREATE,
                (MULTIPLY, Decimal(4)),
                LAST,
            ],
            [5, 2],
            [],
            Question(
                PatternKindQuestionData(
                    ADD,
                    Decimal(6),
                    Statement(ADD, RULE, ADD, Decimal(6), longer=True),
                    pairs(("8", "14"), ("6", "12"), ("4", "10"), ("2", "8")),
                    KindForm.STATEMENT,
                    Wording.CREATE,
                    input_output=True,
                ),
                MultipleChoice(
                    (
                        Statement(MULTIPLY, RULE, MULTIPLY, Decimal(6)),
                        Statement(ADD, LESS, longer=True),
                        Statement(MULTIPLY, GREATER),
                        Statement(ADD, RULE, ADD, Decimal(6), longer=True),
                    ),
                    frozenset({3}),
                ),
            ),
            id="statements about a table, x decreasing",
        ),
        pytest.param(
            [MULTIPLY],
            [STORY_TABLE],
            [ACROSS],
            True,
            True,
            (SOCKS,),
            [0.9, 0.9],
            [
                (MULTIPLY, 0),
                "sentence",
                3,
                "labelled",
                LabelColumn.NAME,
                Wording.MORE_THAN,
                (ADD, Decimal(6)),
            ],
            [2],
            [
                [0, 1, 3],
                list(pairs(("3", "12"), ("2", "8"), ("5", "20"))),
                ["Maria", "Jamal", "Priya"],
            ],
            Question(
                PatternKindQuestionData(
                    MULTIPLY,
                    Decimal(4),
                    Statement(MULTIPLY, RULE, MULTIPLY, Decimal(4)),
                    pairs(("3", "12"), ("2", "8"), ("5", "20")),
                    KindForm.SENTENCE,
                    Wording.MORE_THAN,
                    shown=STORY_TABLE,
                    table_form=ACROSS,
                    context=SOCKS,
                    label_column=LabelColumn.NAME,
                    row_names=("Maria", "Jamal", "Priya"),
                ),
                MultipleChoice(
                    (
                        Statement(ADD, RULE, MULTIPLY, Decimal(4)),
                        Statement(ADD, RULE, ADD, Decimal(6)),
                        Statement(MULTIPLY, RULE, ADD, Decimal(6)),
                        Statement(MULTIPLY, RULE, MULTIPLY, Decimal(4)),
                    ),
                    frozenset({3}),
                ),
            ),
            id="lettered sentence about a story's table with a Name column",
        ),
        pytest.param(
            [SUBTRACT],
            [STORY_TABLE],
            # days, as the story names a person; drawn in increasing order, the first two pairs
            # change places
            [DOWN],
            False,
            True,
            (GIFTS,),
            [0.9],
            [(SUBTRACT, 0), "sentence", 3, "Maria", "labelled", Wording.CREATE],
            [5],
            [
                [2, 5, 9],
                list(pairs(("8", "2"), ("11", "5"), ("15", "9"))),
                [Decimal(7), Decimal(4), Decimal(5), Decimal(8)],
                [(DIVIDE, Decimal(4))],
                [Decimal(8), Decimal(7), Decimal(5), Decimal(4)],
            ],
            Question(
                PatternKindQuestionData(
                    SUBTRACT,
                    Decimal(6),
                    Statement(SUBTRACT, RULE, SUBTRACT, Decimal(6)),
                    pairs(("11", "5"), ("8", "2"), ("15", "9")),
                    KindForm.SENTENCE,
                    Wording.CREATE,
                    shown=STORY_TABLE,
                    context=GIFTS,
                    name="Maria",
                    label_column=LabelColumn.DAY,
                    bank=(
                        (SUBTRACT, Decimal(6)),
                        (SUBTRACT, Decimal(7)),
                        (DIVIDE, Decimal(4)),
                        (DIVIDE, Decimal(6)),
                    ),
                ),
                FreeResponse(),
            ),
            id="sentence with a bank about a named story's table",
        ),
        pytest.param(
            [DIVIDE],
            [TABLE],
            [LISTS],
            False,
            True,
            (),
            # y from 1; not evenly spaced
            [0.1, 0.9],
            # a diagram without a story keeps x increasing
            [(DIVIDE, 0), "circle", 3, "labelled", Wording.SUM_PRODUCT],
            [2],
            [
                [1, 3, 5],
                [(SUBTRACT, Decimal(12)), (SUBTRACT, Decimal(6)), (SUBTRACT, Decimal(18))],
                # the second 6 is passed over, and 18 comes too late
                [
                    (DIVIDE, Decimal(6)),
                    (SUBTRACT, Decimal(6)),
                    (DIVIDE, Decimal(3)),
                    (SUBTRACT, Decimal(18)),
                    (DIVIDE, Decimal(2)),
                    (DIVIDE, Decimal(5)),
                ],
            ],
            Question(
                PatternKindQuestionData(
                    DIVIDE,
                    Decimal(4),
                    Statement(DIVIDE, RULE, DIVIDE, Decimal(4)),
                    pairs(("8", "2"), ("16", "4"), ("24", "6")),
                    KindForm.CIRCLE,
                    Wording.SUM_PRODUCT,
                    table_form=LISTS,
                    bank=(
                        (DIVIDE, Decimal(3)),
                        (DIVIDE, Decimal(4)),
                        (DIVIDE, Decimal(6)),
                        (SUBTRACT, Decimal(12)),
                    ),
                ),
                FreeResponse(),
            ),
            id="circled sentence with a bank about a mapping diagram",
        ),
        pytest.param(
            [SUBTRACT],
            [GRAPH],
            [DOWN],
            False,
            True,
            (),
            [],
            [(SUBTRACT, 0), "explain", Decimal(3), 4, Wording.DETERMINED],
            [],
            [list(pairs(("4", "1"), ("12", "9"), ("6", "3"), ("9", "6")))],
            Question(
                PatternKindQuestionData(
                    SUBTRACT,
                    Decimal(3),
                    Statement(SUBTRACT, RULE, SUBTRACT, Decimal(3)),
                    pairs(("4", "1"), ("6", "3"), ("9", "6"), ("12", "9")),
                    KindForm.EXPLAIN,
                    Wording.DETERMINED,
                    shown=GRAPH,
                    grid=QuadrantGrid(x_step=1, x_lines=12, y_step=1, y_lines=9),
                ),
                FreeResponse(),
            ),
            id="explain a graph",
        ),
        pytest.param(
            [ADD],
            [STORY_GRAPH],
            [DOWN],
            False,
            False,
            (GIFTS,),
            [],
            # no point drawn fits a multiplying rule, so (2, 4) takes the second's place
            [
                (ADD, 0),
                "sentence",
                Decimal(2),
                3,
                (Decimal(2), Decimal(4)),
                "Maria",
                Wording.MORE_THAN,
            ],
            [1],
            [list(pairs(("0", "2"), ("5", "7"), ("7", "9")))],
            Question(
                PatternKindQuestionData(
                    ADD,
                    Decimal(2),
                    Statement(ADD, RULE, ADD, Decimal(2)),
                    pairs(("0", "2"), ("2", "4"), ("7", "9")),
                    KindForm.SENTENCE,
                    Wording.MORE_THAN,
                    shown=STORY_GRAPH,
                    context=GIFTS,
                    name="Maria",
                    grid=QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=9),
                ),
                FreeResponse(),
            ),
            id="sentence without a bank about a story's graph",
        ),
        pytest.param(
            [DIVIDE],
            [TABLE],
            [DOWN],
            False,
            False,
            (),
            [0.9, 0.1],
            [(DIVIDE, 0), "table", Blanks.Y, True, 4, 1],
            [2, 0],
            [[1, 3]],
            Question(
                PatternTableQuestionData(
                    DIVIDE,
                    Decimal(4),
                    pairs(("8", "2"), ("12", "3"), ("16", "4"), ("20", "5")),
                    blank_y=(1, 3),
                    kind_named=True,
                    fraction_bar=True,
                ),
                FreeResponse(),
            ),
            id="table to complete naming its kind",
        ),
        pytest.param(
            [ADD],
            [STORY_TABLE],
            [ACROSS],
            False,
            False,
            (GIFTS,),
            [0.1],
            # a fraction bar is only for a division rule
            [(ADD, 0), "table", Blanks.X, True, 4, 5, "Maria"],
            [2, 1],
            [[0, 2]],
            Question(
                PatternTableQuestionData(
                    ADD,
                    Decimal(3),
                    pairs(("1", "4"), ("6", "9"), ("11", "14"), ("16", "19")),
                    given=RuleGiven.STORY,
                    context=GIFTS,
                    name="Maria",
                    blank_x=(0, 2),
                    form=ACROSS,
                    kind_named=True,
                ),
                FreeResponse(),
            ),
            id="story's table to complete naming its kind",
        ),
        pytest.param(
            [ADD, MULTIPLY],
            [TABLE],
            [LISTS],
            True,
            True,
            (),
            # no wrong table that follows no rule; no table evenly spaced
            [0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
            [(ADD, 0), "which", MULTIPLY, MULTIPLY, MULTIPLY, 3],
            [3, 0, 1, 3],
            [
                [1, 3, 6],
                [0, 1, 3],
                [0, 2, 4],
                [1, 2, 3],
                ["Maria", "Jamal", "Priya", "Liam"],
            ],
            Question(
                PatternTableQuestionData(
                    ADD,
                    Decimal(4),
                    pairs(("1", "5"), ("3", "7"), ("6", "10")),
                    form=LISTS,
                    kind_named=True,
                    choice_rules=(
                        ChoiceRule(MULTIPLY, Decimal(5)),
                        ChoiceRule(MULTIPLY, Decimal(3)),
                        ChoiceRule(MULTIPLY, Decimal(2)),
                        ChoiceRule(ADD, Decimal(4)),
                    ),
                ),
                MultipleChoice(
                    (
                        pairs(("3", "15"), ("4", "20"), ("5", "25")),
                        pairs(("2", "6"), ("4", "12"), ("6", "18")),
                        pairs(("2", "4"), ("3", "6"), ("5", "10")),
                        pairs(("1", "5"), ("3", "7"), ("6", "10")),
                    ),
                    frozenset({3}),
                ),
            ),
            id="which diagram, the others of the other kind",
        ),
        pytest.param(
            [MULTIPLY],
            [STORY_TABLE],
            [DOWN],
            True,
            True,
            (SOCKS, ORANGES, READING, FLOWERS),
            [0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
            [
                (MULTIPLY, 0),
                "which",
                MULTIPLY,
                MULTIPLY,
                MULTIPLY,
                3,
                # each wrong table: one pair slips, up or down, by an amount; the mistake shown
                *[1, 1, Decimal(1), "off"],
                *[1, -1, Decimal(1), "changing"],
                *[1, 1, Decimal(10), "count on"],
            ],
            [2, 1, 3, 4],
            [
                [0, 1, 3],
                *[[0, 2, 3], [1]],
                *[[0, 1, 4], [2]],
                *[[0, 3, 5], [0]],
                ["Maria", "Jamal", "Priya", "Liam"],
            ],
            Question(
                PatternTableQuestionData(
                    MULTIPLY,
                    Decimal(4),
                    pairs(("2", "8"), ("3", "12"), ("5", "20")),
                    kind_named=True,
                    choice_rules=(
                        ChoiceRule(MULTIPLY, Decimal(6), SOCKS),
                        ChoiceRule(MULTIPLY, Decimal(5), ORANGES),
                        ChoiceRule(MULTIPLY, Decimal(3), READING, "Jamal"),
                        ChoiceRule(MULTIPLY, Decimal(4), FLOWERS),
                    ),
                ),
                MultipleChoice(
                    (
                        pairs(("2", "12"), ("5", "18"), ("7", "24")),
                        pairs(("2", "10"), ("3", "18"), ("6", "42")),
                        pairs(("2", "6"), ("4", "13"), ("5", "15")),
                        pairs(("2", "8"), ("3", "12"), ("5", "20")),
                    ),
                    frozenset({3}),
                ),
            ),
            id="which story's table, the others following no rule",
        ),
        pytest.param(
            [MULTIPLY, ADD],
            [GRAPH],
            [DOWN],
            True,
            True,
            (),
            [0.9],
            # y = 2x, then the largest addends with three points on its grid: 10, 9 and 8
            [(MULTIPLY, 0), "which", 3, Decimal(2), ADD, ADD, ADD, LAST, LAST, LAST],
            [],
            [
                list(pairs(("2", "4"), ("3", "6"), ("4", "8"))),
                list(pairs(("0", "10"), ("1", "11"), ("2", "12"))),
                list(pairs(("0", "9"), ("1", "10"), ("2", "11"))),
                list(pairs(("0", "8"), ("1", "9"), ("2", "10"))),
                ["Maria", "Jamal", "Priya", "Liam"],
            ],
            Question(
                PatternGraphQuestionData(
                    MULTIPLY,
                    Decimal(2),
                    pairs(("2", "4"), ("3", "6"), ("4", "8")),
                    QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=12),
                    kind_named=True,
                    choice_rules=(
                        ChoiceRule(ADD, Decimal(8)),
                        ChoiceRule(ADD, Decimal(9)),
                        ChoiceRule(ADD, Decimal(10)),
                        ChoiceRule(MULTIPLY, Decimal(2)),
                    ),
                ),
                MultipleChoice(
                    (
                        pairs(("0", "8"), ("1", "9"), ("2", "10")),
                        pairs(("0", "9"), ("1", "10"), ("2", "11")),
                        pairs(("0", "10"), ("1", "11"), ("2", "12")),
                        pairs(("2", "4"), ("3", "6"), ("4", "8")),
                    ),
                    frozenset({3}),
                ),
            ),
            id="which graph, the others of the other kind",
        ),
        pytest.param(
            [ADD],
            [STORY_GRAPH],
            [DOWN],
            True,
            True,
            (GIFTS, GARDEN, SCORES, PATTERN_SALE),
            [],
            [
                (ADD, 0),
                "which",
                3,
                Decimal(3),
                ADD,
                ADD,
                ADD,
                # each other graph's rule and points; y = x + 7, the third drawn, stays right
                LAST,
                (
                    Decimal(7),
                    pairs(
                        ("0", "7"), ("1", "8"), ("2", "9"), ("3", "10"), ("4", "11"), ("5", "12")
                    ),
                ),
                LAST,
                # each wrong graph: a gridline; up or down; the mistake
                *[Decimal(1), -1, "off"],
                *[Decimal(1), 1, "changing"],
                # "changing" passes the grid's top, so "off" comes again
                *[Decimal(1), -1, "off"],
            ],
            [2, 0, 2, 1],
            [
                list(pairs(("0", "3"), ("1", "4"), ("2", "5"))),
                list(pairs(("0", "10"), ("1", "11"), ("2", "12"))),
                list(pairs(("0", "7"), ("1", "8"), ("2", "9"))),
                list(pairs(("0", "10"), ("1", "11"), ("2", "12"))),
                ["Maria", "Jamal", "Priya", "Liam"],
            ],
            Question(
                PatternGraphQuestionData(
                    ADD,
                    Decimal(7),
                    pairs(("0", "7"), ("1", "8"), ("2", "9")),
                    QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=12),
                    kind_named=True,
                    choice_rules=(
                        ChoiceRule(ADD, Decimal(10), GIFTS, "Liam"),
                        ChoiceRule(ADD, Decimal(3), GARDEN),
                        ChoiceRule(ADD, Decimal(10), SCORES),
                        ChoiceRule(ADD, Decimal(7), PATTERN_SALE),
                    ),
                ),
                MultipleChoice(
                    (
                        pairs(("0", "10"), ("1", "10"), ("2", "12")),
                        pairs(("0", "3"), ("1", "5"), ("2", "7")),
                        pairs(("0", "9"), ("1", "11"), ("2", "12")),
                        pairs(("0", "7"), ("1", "8"), ("2", "9")),
                    ),
                    frozenset({3}),
                ),
            ),
            id="which story's graph, the others following no rule",
        ),
    ],
)
def test_a_question_of_each_form_is_made_as_drawn(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    shown: list[PatternShown],
    forms: list[TableForm],
    multiple_choice: bool,
    number_bank: bool,
    contexts: tuple[TableContext, ...],
    randoms: list[float],
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[Any]],
    expected: PatternQuestion,
) -> None:
    """
    One question with a whole rule number, dealt the first of ``operations``, ``shown`` and
    ``forms``, is the whole question its draws describe, for each form, each way of showing the
    pattern and each rule.

    - ``generator.CONTEXTS``: ``contexts`` for both decks, taken from the last.
    - ``random.random``: for a table, under y = ax and y = x / a below 1/6 for the smaller quantity
      from 1, then below the even share for evenly spaced; for a table without a story, below 0.25
      for Input and Output; for each statement, below 1/3 for the longer wording; for tables or
      graphs to choose with both kinds ticked, first, below 0.25 for one that follows no rule.
    - ``random.choice``: the kind of rule, the form, then each choice.
    - ``random.randrange``: rule numbers, evenly spaced tables' starts, which of four graphs of
      one kind stays right, and the point to replace or miscompute, by index.
    - ``random.randint``: the lowest, so two numbers left out and graphs of their first points.
    - ``random.sample``: indexes of a table's values, points, banks in order, and names.
    - ``random.shuffle``: reverses, so the right choice comes last.
    """
    monkeypatch.setattr(generator, "CONTEXTS", {ADD: contexts, MULTIPLY: contexts})
    random_returns(monkeypatch, randoms)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    randint_returns_low(monkeypatch)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    questions = generate_pattern_kind_questions(
        1,
        operations=operations,
        rule_places=[0],
        shown=shown,
        forms=forms,
        multiple_choice=multiple_choice,
        number_bank=number_bank,
        fraction_bars=[False, True],
        dealt=[Dealt(shown[0], operations[0], forms[0])],
    )
    assert questions == [expected]


@pytest.mark.parametrize(
    ("operation", "number", "table", "chosen", "sets"),
    [
        (
            ADD,
            Decimal(6),
            pairs(("2", "8"), ("4", "10"), ("6", "12"), ("8", "14")),
            [(MULTIPLY, Decimal(4)), LAST],
            [
                (
                    Statement(ADD, RULE, MULTIPLY, Decimal(4)),
                    Statement(MULTIPLY, RULE, MULTIPLY, Decimal(4)),
                    Statement(MULTIPLY, RULE, ADD, Decimal(6)),
                ),
                (
                    Statement(MULTIPLY, GREATER),
                    Statement(ADD, GREATER),
                    Statement(MULTIPLY, RULE, MULTIPLY, Decimal(4)),
                ),
                (
                    Statement(ADD, X_STEP, number=Decimal(2)),
                    Statement(MULTIPLY, RULE, MULTIPLY, Decimal(6)),
                    Statement(MULTIPLY, X_MULTIPLE, number=Decimal(2)),
                ),
                (
                    Statement(MULTIPLY, GREATER),
                    Statement(ADD, LESS),
                    Statement(MULTIPLY, RULE, MULTIPLY, Decimal(6)),
                ),
            ],
        ),
        (
            # x goes down by 2, the rule's number, so its step isn't a reason
            SUBTRACT,
            Decimal(2),
            pairs(("8", "6"), ("6", "4"), ("4", "2")),
            [(DIVIDE, Decimal(2)), LAST],
            [
                (
                    Statement(SUBTRACT, RULE, DIVIDE, Decimal(2)),
                    Statement(DIVIDE, RULE, DIVIDE, Decimal(2)),
                    Statement(DIVIDE, RULE, SUBTRACT, Decimal(2)),
                ),
                (
                    Statement(DIVIDE, GREATER),
                    Statement(SUBTRACT, GREATER),
                    Statement(DIVIDE, RULE, DIVIDE, Decimal(2)),
                ),
                (
                    Statement(DIVIDE, GREATER),
                    Statement(SUBTRACT, LESS),
                    Statement(DIVIDE, RULE, DIVIDE, Decimal(2)),
                ),
            ],
        ),
        (
            # no pair fits a division rule, and no divisor is 2.5, so the rule's number multiplies
            SUBTRACT,
            Decimal("2.5"),
            pairs(("12", "9.5"), ("8", "5.5"), ("4", "1.5")),
            [LAST],
            [
                (
                    Statement(SUBTRACT, X_STEP, number=Decimal(-4)),
                    Statement(DIVIDE, RULE, MULTIPLY, Decimal("2.5")),
                    Statement(DIVIDE, X_MULTIPLE, number=Decimal(4)),
                ),
                (
                    Statement(DIVIDE, GREATER),
                    Statement(SUBTRACT, LESS),
                    Statement(DIVIDE, RULE, MULTIPLY, Decimal("2.5")),
                ),
            ],
        ),
    ],
)
def test_statement_choices_offers_the_sets_of_wrong_statements_the_table_allows(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    chosen: list[Any],
    sets: list[tuple[Statement, ...]],
) -> None:
    """
    The wrong statements are drawn from "both kinds" and "greater" where a pair fits a rule of the
    other kind, "x facts" where the x-values share a factor and a step other than the rule's
    number, up or down, and always "greater and less".

    - ``random.choice``: the rule fitting one pair, where there is one, then the set.
    - ``random.random``: 0.9, so no statement takes its longer wording.
    """
    offered = choice_returns(monkeypatch, chosen)
    random_always_returns(monkeypatch, 0.9)
    kinds._statement_choices(operation, number, table, pattern_limits())
    assert offered[-1] == sets


@pytest.mark.parametrize(
    ("points", "grid", "largest_number", "steps", "step", "off", "sign", "expected"),
    [
        (
            # half a gridline would make a whole y a decimal
            pairs(("0", "3"), ("1", "4"), ("2", "5")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=9),
            100,
            [Decimal(1)],
            Decimal(1),
            1,
            1,
            {
                "off": pairs(("0", "3"), ("1", "5"), ("2", "5")),
                "changing": pairs(("0", "3"), ("1", "5"), ("2", "7")),
            },
        ),
        (
            pairs(("2", "3"), ("3", "4.5"), ("4", "6")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=9),
            100,
            [Decimal("0.5"), Decimal(1)],
            Decimal("0.5"),
            0,
            -1,
            {
                "off": pairs(("2", "2.5"), ("3", "4.5"), ("4", "6")),
                "changing": pairs(("2", "3"), ("3", "5"), ("4", "7")),
            },
        ),
        (
            pairs(("2", "20"), ("4", "40"), ("6", "60")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=10, y_lines=9),
            100,
            [Decimal(5), Decimal(10)],
            Decimal(5),
            2,
            1,
            {
                "off": pairs(("2", "20"), ("4", "40"), ("6", "65")),
                "changing": pairs(("2", "20"), ("4", "45"), ("6", "70")),
            },
        ),
        (
            # "changing" ends at 55, past the grid's 45
            pairs(("1", "5"), ("8", "40"), ("9", "45")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=5, y_lines=9),
            100,
            [Decimal(5)],
            Decimal(5),
            0,
            -1,
            {"off": pairs(("1", "0"), ("8", "40"), ("9", "45"))},
        ),
        (
            pairs(("0", "7"), ("1", "8"), ("2", "9")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=9),
            100,
            [Decimal(1)],
            Decimal(1),
            2,
            1,
            {},
        ),
        (
            # "changing" ends at 135, on the grid but past a quarter over the largest number
            pairs(("2", "22.5"), ("4", "45"), ("6", "67.5"), ("8", "90")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=15, y_lines=9),
            100,
            [Decimal("7.5"), Decimal(15)],
            Decimal(15),
            3,
            -1,
            {"off": pairs(("2", "22.5"), ("4", "45"), ("6", "67.5"), ("8", "75"))},
        ),
    ],
)
def test_neither_graphs_move_points_by_gridlines_or_halves_no_finer_than_the_points(
    monkeypatch: pytest.MonkeyPatch,
    points: NumberPairs,
    grid: QuadrantGrid,
    largest_number: int,
    steps: list[Decimal],
    step: Decimal,
    off: int,
    sign: int,
    expected: dict[str, NumberPairs],
) -> None:
    """
    One point moves up or down by the step drawn, or each by a step more than the one before, the
    steps offered a gridline and, where the points' decimal places allow it, half of one; a graph
    leaving the grid, or passing a quarter over the largest number, is dropped.

    - ``random.choice``: the step, then up, 1, or down, -1.
    - ``random.randrange``: the index of the point that moves alone.
    """
    offered = choice_returns(monkeypatch, [step, sign])
    randrange_returns(monkeypatch, [off])
    limits = kinds._Limits(largest_number, 100, 12, 2, False, False)
    assert (kinds._neither_graphs(points, grid, limits), offered[0]) == (expected, steps)


@pytest.mark.parametrize(
    (
        "operations",
        "rule_places",
        "shown",
        "blanks",
        "forms",
        "fraction_bars",
        "multiple_choice",
        "distinct_answers",
        "decimal_x",
        "largest_number",
        "places",
        "message",
    ),
    [
        (
            *([], [0], [TABLE], [Blanks.Y], [DOWN], [False], False, False, False, 100, 2),
            "At least one operation is needed.",
        ),
        (
            *([ADD], [], [TABLE], [Blanks.Y], [DOWN], [False], False, False, False, 100, 2),
            "At least one kind of rule number is needed.",
        ),
        (
            *([ADD], [0], [], [Blanks.Y], [DOWN], [False], False, False, False, 100, 2),
            "At least one way to show the pattern is needed.",
        ),
        (
            *([ADD], [0], [TABLE], [Blanks.Y], [DOWN], [], False, False, False, 100, 2),
            "At least one way to write division is needed.",
        ),
        (
            *([ADD], [0], [GRAPH, TABLE], [Blanks.Y], [], [False], False, False, False, 100, 2),
            "At least one way to set out a table is needed.",
        ),
        (
            *([ADD], [0], [STORY_TABLE], [Blanks.Y], [LISTS], [False], False, False, False),
            *(100, 2),
            "A story's table is set out down or across.",
        ),
        (
            *([ADD], [0, 2], [TABLE], [Blanks.Y], [DOWN], [False], False, False, False, 100, 1),
            "A rule's number has 0 to 1 decimal places.",
        ),
        (
            *([ADD], [0], [TABLE], [Blanks.Y], [DOWN], [False], False, False, False, 4, 2),
            "No rule fits these limits: raise the largest number, or allow more kinds of rule.",
        ),
        (
            *([DIVIDE], [1], [TABLE], [Blanks.Y], [DOWN], [False], False, False, False, 100, 2),
            "Divide rules use whole numbers: tick Whole numbers, or another rule.",
        ),
        # a divisor up to 12 leaves some x = ay whole for every y in tenths
        (
            *([DIVIDE], [0], [TABLE], [Blanks.Y], [DOWN], [False], False, False, True, 100, 1),
            "No rule fits these limits: raise the largest number, or allow more kinds of rule or"
            " whole x-values.",
        ),
        (
            *([ADD], [2], [TABLE, GRAPH], [Blanks.Y], [DOWN], [False], False, False, False),
            *(100, 2),
            "No rule's points land on whole or half units within these limits, to show it as a"
            " graph: tick Whole numbers or Tenths, or raise the largest number.",
        ),
        (
            *([ADD], [0], [GRAPH], [Blanks.Y], [DOWN], [False], False, True, False, 100, 2),
            "Self-check tiles need a table to complete: tick Table or Table from a story.",
        ),
        (
            *([ADD], [0], [TABLE], [Blanks.Y], [DOWN], [False], True, True, False, 100, 2),
            "Different answers are for tables to complete, not to choose.",
        ),
        (
            *([ADD], [0], [TABLE], [Blanks.EVERY_Y], [DOWN], [False], False, True, False, 100, 2),
            "Tables naming a kind need missing numbers other than every y-value.",
        ),
    ],
)
def test_generate_pattern_kind_questions_errors(
    operations: list[Operation],
    rule_places: list[int],
    shown: list[PatternShown],
    blanks: list[Blanks],
    forms: list[TableForm],
    fraction_bars: list[bool],
    multiple_choice: bool,
    distinct_answers: bool,
    decimal_x: bool,
    largest_number: int,
    places: int,
    message: str,
) -> None:
    """
    Each request the generator refuses raises ``ValueError`` with the whole message, naming the
    fix; with ``distinct_answers``, as the table generator it hands the request to does.
    """
    with pytest.raises(ValueError) as error:
        generate_pattern_kind_questions(
            3,
            operations=operations,
            rule_places=rule_places,
            shown=shown,
            blanks=blanks,
            forms=forms,
            fraction_bars=fraction_bars,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
            decimal_x=decimal_x,
            largest_number=largest_number,
            places=places,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operations", "rule_places", "shown", "decimal_x", "largest_number", "places"),
    [
        # divisors up to 12 leave no room for x in tenths, so y = x / a makes no wrong table
        ([ADD, DIVIDE], [0], TABLE, True, 100, 1),
        # four tables need four stories
        ([MULTIPLY], [0], STORY_TABLE, False, 100, 2),
        # no rule of the other kind has three points on the right graph's grid
        ([ADD, MULTIPLY], [0], GRAPH, False, 6, 2),
        # no rule has four points; those with three have no wrong graph that follows no rule
        ([MULTIPLY], [2], GRAPH, False, 6, 2),
    ],
)
def test_tables_or_graphs_to_choose_that_cannot_be_drawn_ask_for_a_statement_instead(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    shown: PatternShown,
    decimal_x: bool,
    largest_number: int,
    places: int,
) -> None:
    """
    Ten questions, each drawn for real as which table or graph shows a kind, all ask for a
    statement instead.

    - ``kinds.CHOICE_FORMS``: which table or graph only.
    - ``kinds._neither_graphs``: makes none, as where every mistake leaves the grid.
    - ``generator.CONTEXTS``: one story for each operation.
    """
    monkeypatch.setattr(kinds, "CHOICE_FORMS", ("which",))
    monkeypatch.setattr(kinds, "_neither_graphs", lambda points, grid, limits: {})
    monkeypatch.setattr(generator, "CONTEXTS", {ADD: (PATTERN_SALE,), MULTIPLY: (SOCKS,)})
    questions = generate_pattern_kind_questions(
        10,
        operations=operations,
        rule_places=rule_places,
        shown=[shown],
        multiple_choice=True,
        decimal_x=decimal_x,
        largest_number=largest_number,
        places=places,
    )
    forms = [
        each.data.form if isinstance(each.data, PatternKindQuestionData) else None
        for each in questions
    ]
    assert forms == [KindForm.STATEMENT] * 10


@pytest.mark.parametrize(
    ("operation", "number", "largest_number", "lowest", "wanted", "offered", "drawn", "expected"),
    [
        (
            # every point of y = x + 7 up to 12, from x = 0
            *(ADD, 7, 12, None, 3),
            pairs(("0", "7"), ("1", "8"), ("2", "9"), ("3", "10"), ("4", "11"), ("5", "12")),
            pairs(("0", "7"), ("1", "8"), ("3", "10")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=10),
        ),
        (
            # without (0, 7), which shows the 7
            *(ADD, 7, 12, 1, 3),
            pairs(("1", "8"), ("2", "9"), ("3", "10"), ("4", "11"), ("5", "12")),
            pairs(("1", "8"), ("3", "10"), ("4", "11")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=11),
        ),
        (
            # y is the smaller quantity, so without (7, 0)
            *(SUBTRACT, 7, 12, 1, 3),
            pairs(("8", "1"), ("9", "2"), ("10", "3"), ("11", "4"), ("12", "5")),
            pairs(("8", "1"), ("10", "3"), ("11", "4")),
            QuadrantGrid(x_step=1, x_lines=11, y_step=1, y_lines=9),
        ),
        (
            # y from 2 with or without a lowest of 2, so none is left out
            *(DIVIDE, 2, 12, 2, 3),
            pairs(("4", "2"), ("6", "3"), ("8", "4"), ("10", "5"), ("12", "6")),
            pairs(("4", "2"), ("8", "4"), ("12", "6")),
            QuadrantGrid(x_step=1, x_lines=12, y_step=1, y_lines=9),
        ),
        (
            # six points drawn, but y = x + 8 up to 12 has five, four from x = 1
            *(ADD, 8, 12, 1, 6),
            pairs(("1", "9"), ("2", "10"), ("3", "11"), ("4", "12")),
            pairs(("1", "9"), ("2", "10"), ("3", "11"), ("4", "12")),
            QuadrantGrid(x_step=1, x_lines=9, y_step=1, y_lines=12),
        ),
    ],
)
def test_shown_graph_draws_from_the_points_on_a_grid_with_the_smaller_quantity_from_the_lowest(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: int,
    largest_number: int,
    lowest: int | None,
    wanted: int,
    offered: NumberPairs,
    drawn: NumberPairs,
    expected: QuadrantGrid,
) -> None:
    """
    A pattern's graph shows as many of the rule's points as drawn, or all there are if fewer, from
    those on a grid whose smaller quantity, y under y = x - a and y = x / a, is at least
    ``lowest``, on the grid that fits them.

    - ``random.choice``: how many points.
    - ``random.sample``: the points, ``drawn``, from those ``offered``.
    """
    choice_returns(monkeypatch, [wanted])
    populations = sample_returns(monkeypatch, [list(drawn)])
    found = kinds._shown_graph(operation, Decimal(number), pattern_limits(largest_number), lowest)
    assert (found, populations) == ((drawn, expected), [offered])


@pytest.mark.parametrize(
    ("context", "asked", "expected"),
    [
        (SOCKS, (), False),
        # {name} in its title and nouns; in its title alone
        (READING, (), True),
        (GIFTS, (), True),
        # in a text a question shows beside them
        (SOCKS, ("Each package has the same number of socks.", "How many socks?"), False),
        (SOCKS, ("Each package has the same number of socks.", "How many has {name}?"), True),
    ],
)
def test_named_finds_a_name_in_a_story_s_title_headings_or_nouns_or_the_texts_asked_with_them(
    context: TableContext, asked: tuple[str, ...], expected: bool
) -> None:
    """A story needs a name when any text a question shows has a slot for one."""
    assert kinds._named(context, *asked) is expected


def test_a_story_whose_quantity_grows_is_never_given_a_column_of_days_or_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With a day or name wanted beside every table, each story in the bank told at least once, none
    of those whose larger quantity grows through the story, such as the cookies as students
    arrive, has one: its x-values increase, as its moments do.

    - ``kinds.ROW_ORDERS``: rows in no order beside a day or a name, wherever a story allows it.
    - ``kinds.WRITTEN_FORMS``: a kind to explain only.
    """
    growing = {
        "Class Party",
        "Food Drive",
        "Potluck Dinner",
        "{name}'s Money Jar",
        "{name}'s Stickers",
        "Filling a Tank",
        "Basketball Game",
        "An Aunt and Her Nephew",
        "Car Odometer",
        "{name}'s Book",
        "Mountain Trail",
        "{name}'s Reading",
        "{name}'s Savings",
    }
    monkeypatch.setattr(kinds, "ROW_ORDERS", ("labelled",))
    monkeypatch.setattr(kinds, "WRITTEN_FORMS", ("explain",))
    questions = generate_pattern_kind_questions(
        2 * max(len(stories) for stories in CONTEXTS.values()),
        operations=[ADD, MULTIPLY],
        rule_places=[0],
        shown=[STORY_TABLE],
    )
    told = set()
    broken = []
    for each in questions:
        data = each.data
        assert isinstance(data, PatternKindQuestionData) and data.context is not None
        if data.context.title in growing:
            told.add(data.context.title)
            if data.label_column is not None or not increasing([x for x, _ in data.pairs]):
                broken.append(data)
    assert (told, broken) == (growing, [])


def test_grid_of_errors() -> None:
    """Points no grid holds, a y of 0.3, fail an assertion, as those drawn always lie on one."""
    with pytest.raises(AssertionError) as error:
        kinds._grid_of([pairs(("1", "0.3"))])
    assert str(error.value) == "Graph points with no grid."


@pytest.mark.parametrize(
    ("operation", "number", "table", "chosen", "sampled", "expected"),
    [
        (
            ADD,
            Decimal(3),
            pairs(("1", "4"), ("3", "6"), ("7", "10")),
            [1, -1, Decimal(1)],
            [1],
            {
                "off": pairs(("1", "4"), ("3", "5"), ("7", "10")),
                "changing": pairs(("1", "4"), ("3", "7"), ("7", "12")),
                "count on": pairs(("1", "4"), ("3", "7"), ("7", "10")),
                "row count": pairs(("1", "3"), ("3", "6"), ("7", "9")),
            },
        ),
        (
            # "off" makes y 20, 15, 21, not increasing; counting on by 5 follows y = 5x
            MULTIPLY,
            Decimal(5),
            pairs(("2", "10"), ("3", "15"), ("4", "20")),
            [2, 1, Decimal(10), 1, Decimal(1)],
            [0, 2],
            {
                "changing": pairs(("2", "10"), ("3", "18"), ("4", "28")),
                "row count": pairs(("2", "5"), ("3", "10"), ("4", "15")),
            },
        ),
        (
            # "changing" ends at 16 times 8, past 125
            MULTIPLY,
            Decimal(12),
            pairs(("2", "24"), ("4", "48"), ("5", "60"), ("6", "72"), ("8", "96")),
            [1, 1, Decimal(1)],
            [2],
            {
                "off": pairs(("2", "24"), ("4", "48"), ("5", "61"), ("6", "72"), ("8", "96")),
                "count on": pairs(("2", "24"), ("4", "36"), ("5", "48"), ("6", "60"), ("8", "72")),
                "row count": pairs(("2", "12"), ("4", "24"), ("5", "36"), ("6", "48"), ("8", "60")),
            },
        ),
        (
            # y = x + 4 with x and y exchanged, so x takes the mistake
            SUBTRACT,
            Decimal(4),
            pairs(("5", "1"), ("8", "4"), ("14", "10")),
            [1, 1, Decimal(10)],
            [2],
            {
                "off": pairs(("5", "1"), ("8", "4"), ("24", "10")),
                "changing": pairs(("5", "1"), ("9", "4"), ("16", "10")),
                "count on": pairs(("5", "1"), ("9", "4"), ("13", "10")),
            },
        ),
        (
            DIVIDE,
            Decimal(3),
            pairs(("6", "2"), ("9", "3"), ("15", "5")),
            [1, -1, Decimal(1)],
            [0],
            {
                "off": pairs(("5", "2"), ("9", "3"), ("15", "5")),
                "changing": pairs(("6", "2"), ("12", "3"), ("25", "5")),
                "count on": pairs(("6", "2"), ("9", "3"), ("12", "5")),
            },
        ),
    ],
)
def test_neither_tables_are_the_mistakes_tables_that_fit_and_follow_no_rule(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    chosen: list[Any],
    sampled: list[int],
    expected: dict[str, NumberPairs],
) -> None:
    """
    Each mistake makes a table with the same x-values, or under y = x - a and y = x / a the same
    y-values; one past 125, not increasing or following a rule is dropped.

    - ``random.choice``: how many pairs slip, then for each, up, 1, or down, -1, and by how much.
    - ``random.sample``: the indexes of the pairs that slip.
    """
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, [sampled])
    assert kinds._neither_tables(operation, number, table, pattern_limits()) == expected


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (pairs(("1", "4"), ("3", "6")), True),
        (pairs(("9", "5"), ("7", "3")), True),
        (pairs(("8", "2"), ("12", "3"), ("20", "5")), True),
        (pairs(("0", "0"), ("2", "6"), ("3", "9")), True),
        (pairs(("0", "1"), ("2", "6"), ("3", "9")), False),
        (pairs(("1", "3"), ("2", "6"), ("4", "13")), False),
    ],
)
def test_follows_a_rule_finds_the_same_amount_from_x_or_the_same_multiple_of_it(
    table: NumberPairs, expected: bool
) -> None:
    """Pairs follow a rule where y - x is always the same, or y / x is, with y 0 where x is."""
    assert kinds._follows_a_rule(table) is expected


@pytest.mark.parametrize(
    ("operation", "number", "table", "x_places", "ranged", "chosen", "expected"),
    [
        (
            # no pair fits a multiplying rule; (14, 21), of y = 1.5x, takes the first's place
            *(ADD, Decimal(7), pairs(("3", "10"), ("4", "11"), ("5", "12")), 0),
            *([0], [(Decimal(14), Decimal(21))]),
            pairs(("4", "11"), ("5", "12"), ("14", "21")),
        ),
        (
            *(SUBTRACT, Decimal(6), pairs(("11", "5"), ("13", "7"), ("17", "11")), 0),
            *([2], [(Decimal(8), Decimal(2))]),
            pairs(("8", "2"), ("11", "5"), ("13", "7")),
        ),
        (
            # (1, 8) fits y = 8x already
            *(ADD, Decimal(7), pairs(("1", "8"), ("3", "10"), ("4", "11")), 0, [], []),
            pairs(("1", "8"), ("3", "10"), ("4", "11")),
        ),
        (
            # no whole x fits: 1.25 at 1 isn't whole or a half
            *(ADD, Decimal("0.25"), pairs(("3", "3.25"), ("4", "4.25"), ("6", "6.25")), 0),
            *([], []),
            pairs(("3", "3.25"), ("4", "4.25"), ("6", "6.25")),
        ),
        (
            *(ADD, Decimal(7), pairs(("0.3", "7.3"), ("1.1", "8.1"), ("2.7", "9.7")), 1, [], []),
            pairs(("0.3", "7.3"), ("1.1", "8.1"), ("2.7", "9.7")),
        ),
        (
            *(MULTIPLY, Decimal("0.5"), pairs(("2", "1"), ("4", "2"), ("6", "3")), 0, [], []),
            pairs(("2", "1"), ("4", "2"), ("6", "3")),
        ),
    ],
)
def test_planted_puts_in_a_pair_that_also_fits_a_multiplicative_rule_where_none_does(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    x_places: int,
    ranged: list[int],
    chosen: list[tuple[Decimal, Decimal]],
    expected: NumberPairs,
) -> None:
    """
    An additive table without a pair that fits a rule of the other kind takes one in place of a
    pair drawn, x still increasing; one that has such a pair, can't have one, has decimal x-values
    or is multiplicative stays as it is.

    - ``random.randrange``: the index of the pair replaced.
    - ``random.choice``: the pair put in, from those that fit.
    """
    randrange_returns(monkeypatch, ranged)
    choice_returns(monkeypatch, chosen)
    assert kinds._planted(operation, number, table, x_places, pattern_limits()) == expected


@pytest.mark.parametrize(
    ("table", "step", "factor"),
    [
        (pairs(("2", "8"), ("4", "10"), ("6", "12")), Decimal(2), Decimal(2)),
        (pairs(("9", "3"), ("6", "2"), ("3", "1")), Decimal(-3), Decimal(3)),
        (pairs(("0", "5"), ("10", "15"), ("20", "25")), Decimal(10), Decimal(10)),
        (pairs(("4", "8"), ("8", "16"), ("20", "40")), None, Decimal(4)),
        (pairs(("1", "3"), ("2", "4"), ("3", "5")), Decimal(1), None),
        (pairs(("0.5", "1"), ("1", "2"), ("1.5", "3")), Decimal("0.5"), None),
    ],
)
def test_x_step_and_x_factor_find_an_even_step_and_a_whole_number_every_x_shares(
    table: NumberPairs, step: Decimal | None, factor: Decimal | None
) -> None:
    """
    The step is ``None`` for x-values unevenly spaced, negative for decreasing ones; the factor
    is ``None`` where only 1 divides every x, or an x is a decimal.
    """
    assert (kinds._x_step(table), kinds._x_factor(table)) == (step, factor)


@pytest.mark.parametrize(
    ("operation", "number", "table", "chosen", "wrong_operation", "wrong_number", "other"),
    [
        (
            *(ADD, Decimal(6), pairs(("2", "8"), ("5", "11"), ("7", "13"))),
            *([(MULTIPLY, Decimal(4))], MULTIPLY, Decimal(4), MULTIPLY),
        ),
        # no pair fits a rule of the other kind, so the rule's number stands in it
        (
            *(ADD, Decimal("0.25"), pairs(("3", "3.25"), ("4", "4.25"), ("6", "6.25"))),
            *([], MULTIPLY, Decimal("0.25"), MULTIPLY),
        ),
        # a divisor is whole, so 2.5 multiplies
        (
            *(SUBTRACT, Decimal("2.5"), pairs(("4", "1.5"), ("8", "5.5"), ("12", "9.5"))),
            *([], MULTIPLY, Decimal("2.5"), DIVIDE),
        ),
    ],
)
def test_completion_choices_pair_each_kind_with_the_true_rule_and_a_false_one(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    chosen: list[Any],
    wrong_operation: Operation,
    wrong_number: Decimal,
    other: Operation,
) -> None:
    """
    The four completions are each kind with the true rule and with a rule of the other kind that
    fits one pair, or with none, one with the rule's number.

    - ``random.choice``: the rule fitting one pair.
    - ``random.shuffle``: reverses, so the right completion comes last.
    """
    choice_returns(monkeypatch, chosen)
    reverse_shuffle(monkeypatch)
    choices = kinds._completion_choices(operation, number, table, pattern_limits())
    assert choices == MultipleChoice(
        (
            Statement(other, RULE, operation, number),
            Statement(other, RULE, wrong_operation, wrong_number),
            Statement(operation, RULE, wrong_operation, wrong_number),
            Statement(operation, RULE, operation, number),
        ),
        frozenset({3}),
    )


@pytest.mark.parametrize(
    ("operation", "number", "table", "sampled", "expected"),
    [
        (
            # no divisor is a decimal, so the other kind's rules multiply
            SUBTRACT,
            Decimal("2.5"),
            pairs(("4", "1.5"), ("8", "5.5"), ("12", "9.5")),
            [
                [Decimal("1.5"), Decimal("0.5"), Decimal("3.5"), Decimal("4.5"), Decimal("1.25")],
                [],
                [Decimal("3.5"), Decimal("0.5"), Decimal("1.5"), Decimal("4.5"), Decimal("1.25")],
            ],
            (
                (SUBTRACT, Decimal("1.5")),
                (SUBTRACT, Decimal("2.5")),
                (MULTIPLY, Decimal("2.5")),
                (MULTIPLY, Decimal("3.5")),
            ),
        ),
        (
            # y is below x, so no pair fits an adding rule
            MULTIPLY,
            Decimal("0.5"),
            pairs(("2", "1"), ("4", "2"), ("8", "4")),
            [
                [Decimal("2.5"), Decimal("1.5"), Decimal("0.25")],
                [],
                [Decimal("0.25"), Decimal("1.5"), Decimal("2.5")],
            ],
            (
                (ADD, Decimal("0.25")),
                (ADD, Decimal("0.5")),
                (MULTIPLY, Decimal("0.5")),
                (MULTIPLY, Decimal("2.5")),
            ),
        ),
    ],
)
def test_sentence_bank_fills_the_other_kind_with_the_rule_s_number_where_no_pair_fits_it(
    monkeypatch: pytest.MonkeyPatch,
    operation: Operation,
    number: Decimal,
    table: NumberPairs,
    sampled: list[list[Decimal]],
    expected: tuple[tuple[Operation, Decimal], ...],
) -> None:
    """
    Without a pair that fits a rule of the other kind, the bank's two of that kind take the rule's
    number and the first nearby one, additive rules first, each kind by number.

    - ``random.sample``: the order of the nearby numbers for the true operation, of the rules
      fitting one pair, here none, and of the nearby numbers for the other kind.
    """
    sample_returns(monkeypatch, sampled)
    assert kinds._sentence_bank(operation, number, table, pattern_limits()) == expected


DRAWS = 40  # questions in each case drawn for real
RULES = [
    pytest.param([ADD], [0, 1, 2], False, 100, id="add"),
    pytest.param([SUBTRACT], [0, 1, 2], False, 100, id="subtract"),
    pytest.param([MULTIPLY], [0, 1, 2], False, 100, id="multiply"),
    pytest.param([DIVIDE], [0], False, 100, id="divide"),
    pytest.param([ADD, SUBTRACT], [0, 1, 2], False, 100, id="additive"),
    pytest.param([MULTIPLY, DIVIDE], [0, 1, 2], False, 100, id="multiplicative"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1, 2], False, 100, id="every rule"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1], True, 100, id="decimal x"),
    pytest.param([ADD, SUBTRACT, MULTIPLY, DIVIDE], [0, 1, 2], False, 1000, id="to 1,000"),
]


def _drawn(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
    *,
    multiple_choice: bool = False,
    number_bank: bool = True,
) -> list[PatternQuestion]:
    """Return ``DRAWS`` real questions on a pattern's kind with these settings."""
    return generate_pattern_kind_questions(
        DRAWS,
        operations=operations,
        rule_places=rule_places,
        decimal_x=decimal_x,
        largest_number=largest_number,
        multiple_choice=multiple_choice,
        number_bank=number_bank,
    )


def _follows(operation: Operation, number: Decimal, table: NumberPairs) -> bool:
    """Return whether every pair follows the rule, x ``operation`` ``number``."""
    return all(
        {
            ADD: y == x + number,
            SUBTRACT: y == x - number,
            MULTIPLY: y == x * number,
            DIVIDE: y * number == x,
        }[operation]
        for x, y in table
    )


def _suits(context: TableContext | None, operation: Operation, table: NumberPairs) -> bool:
    """
    Return whether a story's quantities can be decimals where the pairs' numbers are, x the larger
    quantity under y = x - a and y = x / a; without a story, any can.
    """
    if context is None:
        return True
    x_decimals, y_decimals = context.smaller_decimals, context.larger_decimals
    if operation in (SUBTRACT, DIVIDE):
        x_decimals, y_decimals = y_decimals, x_decimals
    return all((x_decimals or x % 1 == 0) and (y_decimals or y % 1 == 0) for x, y in table)


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_every_pattern_shown_follows_its_rule_set_out_as_its_story_and_form_allow(
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
    multiple_choice: bool,
) -> None:
    """
    Each pattern's pairs follow its rule from 0 to the largest number: 3 to 6 points on its grid,
    x whole and increasing, or a table of 3 to 5 pairs, x increasing or decreasing, or in no order
    beside a story's first column. A story suits its decimals, a mapping diagram is only for a
    pattern shown as a table, never a story's or a graph, and only a table without a story that
    isn't a diagram is headed Input and Output.
    """
    broken = []
    for each in _drawn(
        operations, rule_places, decimal_x, largest_number, multiple_choice=multiple_choice
    ):
        data = each.data
        if not isinstance(data, PatternKindQuestionData):
            continue
        xs = [x for x, _ in data.pairs]
        story = data.shown in (STORY_TABLE, STORY_GRAPH)
        ordered = increasing(xs) or increasing(xs[::-1])
        if data.shown in (GRAPH, STORY_GRAPH):
            set_out = (
                data.grid is not None
                and 3 <= len(xs) <= 6
                and increasing(xs)
                and all(x % 1 == 0 for x in xs)
                and all(on_grid(data.grid, point) for point in data.pairs)
            )
        else:
            set_out = data.grid is None and 3 <= len(xs) <= 5
            set_out = set_out and ordered is (data.label_column is None)
        if not (
            set_out
            and _follows(data.operation, data.number, data.pairs)
            and all(0 <= value <= largest_number for pair in data.pairs for value in pair)
            and (data.context is not None) is story
            and _suits(data.context, data.operation, data.pairs)
            and (data.label_column is None or data.shown is STORY_TABLE)
            and (data.table_form is not LISTS or data.shown is TABLE)
            and not (data.input_output and (data.table_form is LISTS or data.shown is not TABLE))
        ):
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
def test_exactly_one_table_or_graph_to_choose_is_of_the_named_kind_and_every_story_suits(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
) -> None:
    """
    Of four different tables or graphs, only the right one, the answer, is of the named kind: y
    the same amount from x in every pair for additive, the same multiple of it for multiplicative.
    It follows the question's rule, whichever operation of its kind that has.
    No number passes a quarter over the largest, each point is on the grid, and each choice's
    story is its own and suits its decimals.

    - ``kinds.CHOICE_FORMS``: which table or graph only.
    """
    monkeypatch.setattr(kinds, "CHOICE_FORMS", ("which",))
    broken = []
    shown = set()
    for each in _drawn(operations, rule_places, decimal_x, largest_number, multiple_choice=True):
        data, response = each.data, each.response
        if isinstance(data, PatternKindQuestionData):
            continue
        assert isinstance(response, MultipleChoice)
        tables = [option for option in response.options if isinstance(option, tuple)]
        stories = [rule.context for rule in data.choice_rules]
        shown.add((type(data), stories[0] is None))
        if data.operation in (ADD, SUBTRACT):
            named = [len({y - x for x, y in table}) == 1 for table in tables]
        else:
            named = [
                all(y * table[-1][0] == table[-1][1] * x for x, y in table) for table in tables
            ]
        titles = {story.title for story in stories if story is not None}
        if not (
            len(set(tables)) == 4
            and _follows(data.operation, data.number, data.answer)
            and named == [table == data.answer for table in tables]
            and response.correct_indexes == {tables.index(data.answer)}
            and all(
                0 <= value <= largest_number * Decimal("1.25")
                for table in tables
                for pair in table
                for value in pair
            )
            and (
                isinstance(data, PatternTableQuestionData)
                or all(on_grid(data.grid, point) for table in tables for point in table)
            )
            and len(titles) in (0, 4)
            and all(
                _suits(rule.context, rule.operation, table)
                for rule, table in zip(data.choice_rules, tables, strict=True)
            )
        ):
            broken.append(each)
    assert (broken, shown) == (
        [],
        {
            (PatternTableQuestionData, True),
            (PatternTableQuestionData, False),
            (PatternGraphQuestionData, True),
            (PatternGraphQuestionData, False),
        },
    )


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
def test_four_different_statements_name_each_kind_twice_and_only_one_is_right(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
) -> None:
    """
    The four statements or completions differ in more than their longer wording and name each kind
    twice; the right one, the answer, is the only one naming the pattern's kind with a rule every
    pair follows.

    - ``kinds.CHOICE_FORMS``: statements and sentences only.
    """
    monkeypatch.setattr(kinds, "CHOICE_FORMS", ("statement", "sentence"))
    broken = []
    for each in _drawn(operations, rule_places, decimal_x, largest_number, multiple_choice=True):
        data, response = each.data, each.response
        assert isinstance(data, PatternKindQuestionData) and isinstance(response, MultipleChoice)
        additive = [option.kind in (ADD, SUBTRACT) for option in response.options]
        right = {
            index
            for index, option in enumerate(response.options)
            if additive[index] is (data.operation in (ADD, SUBTRACT))
            and option.operation is not None
            and option.number is not None
            and _follows(option.operation, option.number, data.pairs)
        }
        (index,) = response.correct_indexes
        if not (
            len({replace(option, longer=False) for option in response.options}) == 4
            and sum(additive) == 2
            and right == {index}
            and response.options[index] == data.answer
            and data.bank == ()
        ):
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
@pytest.mark.parametrize("number_bank", [False, True])
def test_a_sentence_s_bank_holds_two_rules_a_kind_and_a_circled_one_s_four_numbers_or_all_there_are(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
    number_bank: bool,
) -> None:
    """
    With a bank, a sentence's holds four different rules, the right one among them, two of each
    kind; a circled sentence's the right rule and three others, their numbers increasing, or
    fewer only where the rules fitting one pair and the numbers near the right one make fewer
    different numbers, as 3 and 4 beside y = 2x for 2 → 4, 3 → 6 and 4 → 8. No rule's number is
    0. Without a bank, neither has any, nor does a kind to explain ever.

    - ``kinds.WRITTEN_FORMS``: every form but a table to complete.
    """
    monkeypatch.setattr(kinds, "WRITTEN_FORMS", ("sentence", "circle", "explain"))
    limits = pattern_limits(largest_number)
    broken = []
    for each in _drawn(operations, rule_places, decimal_x, largest_number, number_bank=number_bank):
        data = each.data
        assert isinstance(data, PatternKindQuestionData)
        bank = data.bank
        if not number_bank or data.form is KindForm.EXPLAIN:
            fine = bank == ()
        else:
            fine = (data.operation, data.number) in bank
            fine = fine and all(number > 0 for _, number in bank)
            if data.form is KindForm.CIRCLE:
                rule = data.operation, data.number
                one_pair = generator._one_pair_rules(*rule, data.pairs, limits)
                nearby = kinds._usable(
                    data.operation, generator._nearby_numbers(data.number), limits
                )
                numbers = {data.number, *nearby, *(number for _, number in one_pair)}
                fine = fine and len(bank) == min(4, len(numbers))
                fine = fine and increasing([number for _, number in bank])
            else:
                additive = sum(operation in (ADD, SUBTRACT) for operation, _ in bank)
                fine = fine and len(set(bank)) == 4 and additive == 2
        if not fine:
            broken.append(data)
    assert broken == []


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
def test_tables_naming_their_kind_keep_two_pairs_whole_and_stories_never_a_diagram(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    decimal_x: bool,
    largest_number: int,
) -> None:
    """
    Each table to complete names its kind, follows its rule, leaves out a number in at least two
    pairs and none in at least two; its bank holds those left out and 3 or 4 others, or fewer
    only if they are all that mistakes make; a story's table suits its decimals and is set out
    down or across.

    - ``kinds.WRITTEN_FORMS``: a table to complete, or for a graph, a kind to explain.
    """
    monkeypatch.setattr(kinds, "WRITTEN_FORMS", ("table", "table", "table", "explain"))
    broken = []
    found = set()
    for each in _drawn(operations, rule_places, decimal_x, largest_number):
        data = each.data
        if not isinstance(data, PatternTableQuestionData):
            continue
        found.add(data.given)
        left_out = {*data.blank_x, *data.blank_y}
        missing = set(missing_numbers(data))
        wrong = set(data.bank) - missing
        if not (
            data.kind_named
            and _follows(data.operation, data.number, data.answer)
            and 2 <= len(left_out) <= len(data.answer) - 2
            and missing <= set(data.bank)
            and (len(wrong) in (3, 4) or numbers_from_mistakes(data, largest_number) <= wrong)
            and _suits(data.context, data.operation, data.answer)
            and not (data.given is RuleGiven.STORY and data.form is LISTS)
        ):
            broken.append(data)
    assert (broken, found) == ([], {RuleGiven.EQUATION, RuleGiven.STORY})


@pytest.mark.parametrize(("operations", "rule_places", "decimal_x", "largest_number"), RULES)
def test_a_tiles_sheet_s_tables_name_their_kind_and_leave_out_numbers_not_used_already(
    operations: list[Operation], rule_places: list[int], decimal_x: bool, largest_number: int
) -> None:
    """
    With ``distinct_answers``, twelve tables naming their kind each leave out one number, no two
    the same and none from 1 to 10, which ``used`` holds already; ``used`` gains all twelve.
    """
    already = {Decimal(number) for number in range(1, 11)}
    used = set(already)
    questions = generate_pattern_kind_questions(
        12,
        operations=operations,
        rule_places=rule_places,
        decimal_x=decimal_x,
        largest_number=largest_number,
        distinct_answers=True,
        used=used,
    )
    tables = [each.data for each in questions if isinstance(each.data, PatternTableQuestionData)]
    missing = [value for data in tables for value in missing_numbers(data)]
    named = [data.kind_named for data in tables]
    assert (named, len(missing), used - already) == ([True] * 12, 12, set(missing))


@pytest.mark.parametrize(
    ("operations", "rule_places", "shown", "expected_operations", "expected_shown"),
    [
        (
            [ADD, SUBTRACT, MULTIPLY, DIVIDE],
            [0],
            [TABLE, STORY_TABLE, GRAPH, STORY_GRAPH],
            {ADD: 3, SUBTRACT: 3, MULTIPLY: 3, DIVIDE: 3},
            {TABLE: 3, STORY_TABLE: 3, GRAPH: 3, STORY_GRAPH: 3},
        ),
        ([DIVIDE, ADD], [0, 1], [TABLE], {DIVIDE: 6, ADD: 6}, {TABLE: 12}),
        # y = x + a with hundredths has no graph, so y = ax takes its place
        ([ADD, MULTIPLY], [2], [GRAPH], {MULTIPLY: 12}, {GRAPH: 12}),
    ],
)
def test_twelve_questions_share_the_rules_and_ways_of_showing_a_pattern_evenly(
    monkeypatch: pytest.MonkeyPatch,
    operations: list[Operation],
    rule_places: list[int],
    shown: list[PatternShown],
    expected_operations: dict[Operation, int],
    expected_shown: dict[PatternShown, int],
) -> None:
    """
    Each operation and each way of showing a pattern takes an even share of the questions, however
    many kinds of number it has; an operation no graph can show gives way to one that can.

    - ``kinds.WRITTEN_FORMS``: a kind to explain only.
    """
    monkeypatch.setattr(kinds, "WRITTEN_FORMS", ("explain",))
    questions = generate_pattern_kind_questions(
        12, operations=operations, rule_places=rule_places, shown=shown
    )
    data = [each.data for each in questions if isinstance(each.data, PatternKindQuestionData)]
    shared = Counter(each.operation for each in data), Counter(each.shown for each in data)
    assert shared == (expected_operations, expected_shown)


@pytest.mark.parametrize(
    ("count", "shown", "forms", "multiple_choice", "tiles", "expected"),
    [
        # graphs take none
        (
            12,
            [TABLE, STORY_TABLE, GRAPH, STORY_GRAPH],
            [DOWN, ACROSS, LISTS],
            False,
            False,
            {DOWN: 2, ACROSS: 2, LISTS: 2},
        ),
        # both tables without a story are diagrams
        (
            8,
            [TABLE, STORY_TABLE, GRAPH, STORY_GRAPH],
            [DOWN, LISTS],
            False,
            False,
            {DOWN: 2, LISTS: 2},
        ),
        # one table without a story, to choose, to write or as a tile, is the diagram
        (
            3,
            [STORY_TABLE, TABLE],
            [DOWN, ACROSS, LISTS],
            False,
            False,
            {DOWN: 1, ACROSS: 1, LISTS: 1},
        ),
        (
            3,
            [STORY_TABLE, TABLE],
            [DOWN, ACROSS, LISTS],
            True,
            False,
            {DOWN: 1, ACROSS: 1, LISTS: 1},
        ),
        (
            3,
            [STORY_TABLE, TABLE],
            [DOWN, ACROSS, LISTS],
            False,
            True,
            {DOWN: 1, ACROSS: 1, LISTS: 1},
        ),
        # stories take the other forms ticked
        (6, [STORY_TABLE], [LISTS, ACROSS, DOWN], True, False, {ACROSS: 3, DOWN: 3}),
        (4, [STORY_TABLE, GRAPH], [LISTS, DOWN], False, False, {DOWN: 2}),
        (4, [TABLE, GRAPH], [LISTS], False, False, {LISTS: 2}),
        (4, [GRAPH, STORY_GRAPH], [], False, False, {}),
    ],
)
def test_ways_to_set_out_a_table_are_shared_among_the_tables_a_diagram_never_a_story_s(
    count: int,
    shown: list[PatternShown],
    forms: list[TableForm],
    multiple_choice: bool,
    tiles: bool,
    expected: dict[TableForm, int],
) -> None:
    """
    However many questions show a graph, and whether a table is shown, to choose or to complete,
    each way ticked to set out a table that some table can take is on the sheet where there are
    as many tables as ways, as often as the others or one more or less. No story's table is a
    mapping diagram.
    """
    questions = generate_pattern_kind_questions(
        count,
        operations=[ADD, MULTIPLY],
        rule_places=[0],
        shown=shown,
        forms=forms,
        multiple_choice=multiple_choice,
        distinct_answers=tiles,
    )
    found: Counter[TableForm] = Counter()
    of_stories = set()
    for each in questions:
        data = each.data
        if isinstance(data, PatternTableQuestionData):
            found[data.form] += 1
            if data.context is not None or any(rule.context for rule in data.choice_rules):
                of_stories.add(data.form)
        elif isinstance(data, PatternKindQuestionData) and data.grid is None:
            found[data.table_form] += 1
            if data.context is not None:
                of_stories.add(data.table_form)
    assert found == expected and LISTS not in of_stories


def test_a_tile_whose_operation_has_no_new_number_left_takes_another_operation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Two tables up to 12, one dealt each operation, with every number of y = x / 2 used already:
    both add, each leaving out a number still left.

    - ``generator.DISTINCT_TRIES``: 1, so the table dealt division soon runs short.
    """
    monkeypatch.setattr(generator, "DISTINCT_TRIES", 1)
    questions = generate_pattern_kind_questions(
        2,
        operations=[DIVIDE, ADD],
        rule_places=[0],
        shown=[TABLE],
        distinct_answers=True,
        used={Decimal(number) for number in (1, 2, 3, 4, 5, 6, 8, 10, 12)},
        largest_number=12,
    )
    tables = [each.data for each in questions if isinstance(each.data, PatternTableQuestionData)]
    missing = {number for data in tables for number in missing_numbers(data)}
    assert ([data.operation for data in tables], len(missing), missing <= {0, 7, 9, 11}) == (
        [ADD, ADD],
        2,
        True,
    )
