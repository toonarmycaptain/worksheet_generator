"""
Tests for the input-output table generator.

``random`` is scripted, so each case lists the questions that must be produced. The tests use
the contexts and names in ``tests.data``, standing in for the banks, and replace these
functions:

- ``random.choice`` returns the picks listed in the case, in order. For each question: first
  what is chosen once for it (for a table to choose, whether its tables share their inputs;
  sharing, how many pairs all four agree in, then each wrong table's kind as ``_shared_kinds``
  draws them, with how many pairs it slips in; not sharing, the size of its wrong tables,
  whether the second has slips, and if so their column and how many; for a question asking for
  the rule with more than one form, its form; for any question asking for the rule, whether
  its table is evenly spaced; on a multiple-choice sheet, its wrong rules' pattern, whether a
  comparison has the larger quantity as subject, and for a wrong rule of the other operation
  its operation, then the pair it fits, unless the first, then whether the twin read off is the
  matching rule's); then its operation, its name if its context has one, and its rule's number;
  then for a table asked for with its rule evenly spaced, its gap and starting quantity, or,
  holding the rule's number, a divisor of an addition rule's number for a wrong rule of the
  other operation, or both, (gap, the (place, quantity) pairs it must hold); not evenly spaced,
  with a divisor, those (place, quantity) pairs; for a multiple-choice rule question, the pair
  (numbers read off the table, other wrong numbers) its wrong rules take, or for a wrong rule of
  the other operation, the pair of twins' numbers (the rule's, the matching rule's); then with
  distinct
  answers, the cell left out, for a swapped table to choose, each try's kind of wrong rule and
  rule, for each slip its sign and amount, and for a statement, the nearby number's rule. A
  pick that is not among its call's items raises ``ValueError``.
- ``random.sample`` returns the samples listed: the pairs all four shared-inputs tables agree
  in and the pairs each slips in, then each table's smaller quantities (around a divisor, those
  below it, then those above), then any wrong table's,
  and the pairs whose inputs are left out. A sample that is not drawn from its call's
  population raises ``ValueError``.
- ``random.randrange`` returns the pair left whole, or how many shared-inputs wrong tables are
  smaller than the correct one; for a multiple-choice rule question, the wrong rules' rank,
  then how many wrong numbers are read off the table, and whether its smaller quantities hold
  the rule's number (they do when the draw is below the read-off count), then for a wrong rule
  of the other operation, whether its twin is below it; ``random.randint`` returns how many
  inputs are left out.
- ``random.shuffle`` reverses the list, so contexts are dealt from the start of their tuple, a
  multiple-choice question's correct option is last, and so on, as each test says.
- ``random.choices`` takes the first of the groups a multiplication rule's number is drawn
  from, the numbers up to the largest smaller factor, unless a test says otherwise.
- ``random.random`` returns 0.99, so no choices end in "None of these", and a wrong rule of
  the other operation fits a pair other than the first, unless a test says otherwise.
"""

import random
from typing import Any

import pytest

from core.basic_operations.data import Operation
from core.input_output_tables.contexts import TableContext
from core.input_output_tables.data import (
    Blanks,
    InputOutputRuleQuestionData,
    InputOutputTableQuestionData,
    QuestionType,
    RuleForm,
)
from core.input_output_tables.generator import (
    count_possible_answers,
    generate_input_output_table_questions,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.data import (
    COMPARISON_CONTEXTS,
    FLOWERS,
    GARDEN,
    GIFTS,
    MARBLES,
    NAMES,
    ORANGES,
    READING,
    SALE,
    SOCKS,
    STICKERS,
    TABLE_CONTEXTS,
)
from tests.helpers import (
    choice_returns,
    choices_first_group,
    marked_last,
    randint_returns,
    random_always_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_returns,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
INPUTS, OUTPUTS, INPUTS_AND_OUTPUTS = Blanks
TABLE, SENTENCE, STATEMENT = QuestionType
SENTENCE_FORM, PLAIN, EXPLAINED, COMPARISON, FACT, WRITTEN = RuleForm

# The kinds of wrong rule for multiplying by 8: another operation, then a number up to 3 away, 11
# among them though it is past the largest smaller factor, 10: wrong rules aren't held to it
WRONG_OPERATIONS_BY_8 = [(ADD, 8), (SUBTRACT, 8), (DIVIDE, 8)]
WRONG_NUMBERS_FOR_8 = [
    (MULTIPLY, 5),
    (MULTIPLY, 6),
    (MULTIPLY, 7),
    (MULTIPLY, 9),
    (MULTIPLY, 10),
    (MULTIPLY, 11),
]
# The table times 8, and swapped
TIMES_8 = ((4, 32), (7, 56), (9, 72), (10, 80))
TIMES_8_SWAPPED = ((32, 4), (56, 7), (72, 9), (80, 10))
SALE_PAIRS = ((12, 18), (19, 25), (27, 33), (33, 39))


def use_test_banks(
    monkeypatch: pytest.MonkeyPatch,
    contexts: dict[Operation, tuple[TableContext, ...]] = TABLE_CONTEXTS,
) -> None:
    """Replace the context and name banks with the stand-ins in ``tests.data``."""
    monkeypatch.setattr("core.input_output_tables.generator.CONTEXTS", contexts)
    monkeypatch.setattr("core.input_output_tables.generator.NAMES", NAMES)


@pytest.mark.parametrize(
    ("operations", "blanks", "count", "chosen", "sampled", "ranged", "drawn", "expected"),
    [
        (
            # the first pair whole, the other outputs left out
            [MULTIPLY],
            OUTPUTS,
            1,
            [MULTIPLY, 8],
            [[4, 7, 9, 10]],
            [0],
            [],
            [InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8, (), (1, 2, 3))],
        ),
        (
            # division takes the larger quantity first
            [DIVIDE],
            OUTPUTS,
            1,
            [DIVIDE, 8],
            [[4, 7, 9, 10]],
            [3],
            [],
            [InputOutputTableQuestionData(SOCKS, None, DIVIDE, 8, TIMES_8_SWAPPED, (), (0, 1, 2))],
        ),
        (
            # addition's smaller quantities leave room for 6 more: from 1 to 94
            [ADD],
            OUTPUTS,
            1,
            [ADD, 6],
            [[12, 19, 27, 33]],
            [1],
            [],
            [
                InputOutputTableQuestionData(
                    SALE, None, ADD, 6, ((12, 18), (19, 25), (27, 33), (33, 39)), (), (0, 2, 3)
                )
            ],
        ),
        (
            # subtraction takes the larger quantity first
            [SUBTRACT],
            OUTPUTS,
            1,
            [SUBTRACT, 6],
            [[12, 19, 27, 33]],
            [2],
            [],
            [
                InputOutputTableQuestionData(
                    SALE, None, SUBTRACT, 6, ((18, 12), (25, 19), (33, 27), (39, 33)), (), (0, 1, 3)
                )
            ],
        ),
        (
            # 1, 3, 5 has two equal gaps in a row, so it's drawn again
            [MULTIPLY],
            OUTPUTS,
            1,
            [MULTIPLY, 3],
            [[1, 3, 5, 9], [1, 3, 4, 9]],
            [0],
            [],
            [
                InputOutputTableQuestionData(
                    SOCKS, None, MULTIPLY, 3, ((1, 3), (3, 9), (4, 12), (9, 27)), (), (1, 2, 3)
                )
            ],
        ),
        (
            # inputs only
            [DIVIDE],
            INPUTS,
            1,
            [DIVIDE, 8],
            [[4, 7, 9, 10]],
            [1],
            [],
            [InputOutputTableQuestionData(SOCKS, None, DIVIDE, 8, TIMES_8_SWAPPED, (0, 2, 3), ())],
        ),
        (
            # inputs and outputs: one of the three pairs left out loses its input
            [DIVIDE],
            INPUTS_AND_OUTPUTS,
            1,
            [DIVIDE, 8],
            [[4, 7, 9, 10], [3]],
            [2],
            [1],
            [InputOutputTableQuestionData(SOCKS, None, DIVIDE, 8, TIMES_8_SWAPPED, (3,), (0, 1))],
        ),
        (
            # inputs and outputs: two lose their inputs, in order whatever order they're drawn in
            [ADD],
            INPUTS_AND_OUTPUTS,
            1,
            [ADD, 6],
            [[12, 19, 27, 33], [3, 1]],
            [0],
            [2],
            [
                InputOutputTableQuestionData(
                    SALE, None, ADD, 6, ((12, 18), (19, 25), (27, 33), (33, 39)), (1, 3), (2,)
                )
            ],
        ),
        (
            # contexts are dealt in turn, a name drawn for the one with a name, and dealt again
            # once all are used
            [MULTIPLY],
            OUTPUTS,
            4,
            [MULTIPLY, 8, MULTIPLY, 4, MULTIPLY, "Ana", 5, MULTIPLY, 2],
            [[4, 7, 9, 10], [1, 2, 4, 7], [2, 3, 5, 6], [1, 2, 4, 7]],
            [0, 0, 0, 0],
            [],
            [
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8, (), (1, 2, 3)),
                InputOutputTableQuestionData(
                    ORANGES, None, MULTIPLY, 4, ((1, 4), (2, 8), (4, 16), (7, 28)), (), (1, 2, 3)
                ),
                InputOutputTableQuestionData(
                    READING, "Ana", MULTIPLY, 5, ((2, 10), (3, 15), (5, 25), (6, 30)), (), (1, 2, 3)
                ),
                InputOutputTableQuestionData(
                    SOCKS, None, MULTIPLY, 2, ((1, 2), (2, 4), (4, 8), (7, 14)), (), (1, 2, 3)
                ),
            ],
        ),
        (
            # each question's operation is drawn from those given, its context from its own deck
            [ADD, DIVIDE],
            OUTPUTS,
            2,
            [DIVIDE, 2, ADD, 1],
            [[1, 2, 4, 7], [10, 11, 13, 16]],
            [0, 0],
            [],
            [
                InputOutputTableQuestionData(
                    SOCKS, None, DIVIDE, 2, ((2, 1), (4, 2), (8, 4), (14, 7)), (), (1, 2, 3)
                ),
                InputOutputTableQuestionData(
                    SALE, None, ADD, 1, ((10, 11), (11, 12), (13, 14), (16, 17)), (), (1, 2, 3)
                ),
            ],
        ),
    ],
)
def test_tables_to_complete(
    operations: list[Operation],
    blanks: Blanks,
    count: int,
    chosen: list[Any],
    sampled: list[list[int]],
    ranged: list[int],
    drawn: list[int],
    expected: list[InputOutputTableQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each table follows its drawn operation and number, leaving out the cells drawn."""
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    randrange_returns(monkeypatch, ranged)
    randint_returns(monkeypatch, drawn)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(count, operations, blanks=blanks)

    assert questions == [Question(data, FreeResponse()) for data in expected]


@pytest.mark.parametrize(
    ("operations", "blanks", "count", "chosen", "sampled", "expected", "last_offered"),
    [
        (
            # the second table's 2 is used, so its cell isn't offered
            [DIVIDE],
            OUTPUTS,
            2,
            [DIVIDE, 2, (1, 1), DIVIDE, 3, (2, 1)],
            [[1, 2, 4, 7], [1, 2, 4, 7]],
            [
                InputOutputTableQuestionData(
                    SOCKS, None, DIVIDE, 2, ((2, 1), (4, 2), (8, 4), (14, 7)), (), (1,)
                ),
                InputOutputTableQuestionData(
                    ORANGES, None, DIVIDE, 3, ((3, 1), (6, 2), (12, 4), (21, 7)), (), (2,)
                ),
            ],
            [(0, 1), (2, 1), (3, 1)],
        ),
        (
            # inputs only: only inputs are offered
            [MULTIPLY],
            INPUTS,
            1,
            [MULTIPLY, 8, (1, 0)],
            [[4, 7, 9, 10]],
            [InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8, (1,), ())],
            [(0, 0), (1, 0), (2, 0), (3, 0)],
        ),
        (
            # inputs and outputs: every cell is offered
            [MULTIPLY],
            INPUTS_AND_OUTPUTS,
            1,
            [MULTIPLY, 8, (3, 0)],
            [[4, 7, 9, 10]],
            [InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8, (3,), ())],
            [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)],
        ),
        (
            # the fifth table's outputs, 1, 2, 4 and 7, are all used, so it's drawn again
            [DIVIDE],
            OUTPUTS,
            5,
            [
                *(DIVIDE, 2, (0, 1)),
                *(DIVIDE, 3, (1, 1)),
                *(DIVIDE, "Ana", 4, (2, 1)),
                *(DIVIDE, 5, (3, 1)),
                *(DIVIDE, 6),
                *(DIVIDE, "Ana", 7, (1, 1)),
            ],
            [[1, 2, 4, 7], [1, 2, 4, 7], [1, 2, 4, 7], [1, 2, 4, 7], [1, 2, 4, 7], [1, 3, 4, 9]],
            [
                InputOutputTableQuestionData(
                    SOCKS, None, DIVIDE, 2, ((2, 1), (4, 2), (8, 4), (14, 7)), (), (0,)
                ),
                InputOutputTableQuestionData(
                    ORANGES, None, DIVIDE, 3, ((3, 1), (6, 2), (12, 4), (21, 7)), (), (1,)
                ),
                InputOutputTableQuestionData(
                    READING, "Ana", DIVIDE, 4, ((4, 1), (8, 2), (16, 4), (28, 7)), (), (2,)
                ),
                InputOutputTableQuestionData(
                    SOCKS, None, DIVIDE, 5, ((5, 1), (10, 2), (20, 4), (35, 7)), (), (3,)
                ),
                InputOutputTableQuestionData(
                    READING, "Ana", DIVIDE, 7, ((7, 1), (21, 3), (28, 4), (63, 9)), (), (1,)
                ),
            ],
            [(1, 1), (3, 1)],
        ),
    ],
)
def test_distinct_answers_leave_out_one_unused_number(
    operations: list[Operation],
    blanks: Blanks,
    count: int,
    chosen: list[Any],
    sampled: list[list[int]],
    expected: list[InputOutputTableQuestionData],
    last_offered: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each table leaves out one number, chosen from the cells ``blanks`` allows whose numbers no
    earlier table left out; a table whose numbers are all used is drawn again.
    """
    use_test_banks(monkeypatch)
    offered = choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        count, operations, blanks=blanks, distinct_answers=True
    )

    assert questions == [Question(data, FreeResponse()) for data in expected]
    assert offered[-1] == last_offered


@pytest.mark.parametrize(
    ("operations", "chosen", "ranged", "sampled", "expected"),
    [
        (
            # swapped look: adding 8, its numbers adding up to more
            [MULTIPLY],
            [False, True, False, MULTIPLY, 8, WRONG_OPERATIONS_BY_8, (ADD, 8)],
            [],
            [[4, 7, 9, 10], [30, 41, 57, 60]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((38, 30), (49, 41), (65, 57), (68, 60)),
                        ((30, 38), (41, 49), (57, 65), (60, 68)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, a wrong number adding up to less: times 5 puts a 4 in the first pair,
            # as the correct table has, so times 6 is tried
            [MULTIPLY],
            [
                *(False, False, False, MULTIPLY, 8),
                *(WRONG_NUMBERS_FOR_8, (MULTIPLY, 5), WRONG_NUMBERS_FOR_8, (MULTIPLY, 6)),
            ],
            [],
            [[4, 7, 9, 10], [4, 5, 7, 10], [1, 3, 4, 6]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((6, 1), (18, 3), (24, 4), (36, 6)),
                        ((1, 6), (3, 18), (4, 24), (6, 36)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look: subtracting 6 adds up to more than the correct table, not less, so
            # adding 4 is tried
            [ADD],
            [
                *(False, False, False, ADD, 6),
                *([(SUBTRACT, 6), (MULTIPLY, 6), (DIVIDE, 6)], (SUBTRACT, 6)),
                *([(ADD, 3), (ADD, 4), (ADD, 5), (ADD, 7), (ADD, 8), (ADD, 9)], (ADD, 4)),
            ],
            [],
            [[12, 19, 27, 33], [50, 61, 63, 80], [2, 5, 9, 10]],
            Question(
                InputOutputTableQuestionData(
                    SALE, None, ADD, 6, ((12, 18), (19, 25), (27, 33), (33, 39))
                ),
                MultipleChoice(
                    (
                        ((6, 2), (9, 5), (13, 9), (14, 10)),
                        ((2, 6), (5, 9), (9, 13), (10, 14)),
                        ((18, 12), (25, 19), (33, 27), (39, 33)),
                        ((12, 18), (19, 25), (27, 33), (33, 39)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # division alone has no shared-inputs look, so none is drawn: only the size
            [DIVIDE],
            [True, False, DIVIDE, 8, [(ADD, 8), (SUBTRACT, 8), (MULTIPLY, 8)], (ADD, 8)],
            [],
            [[4, 7, 9, 10], [30, 41, 57, 60]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, DIVIDE, 8, TIMES_8_SWAPPED),
                MultipleChoice(
                    (
                        ((38, 30), (49, 41), (65, 57), (68, 60)),
                        ((30, 38), (41, 49), (57, 65), (60, 68)),
                        TIMES_8,
                        TIMES_8_SWAPPED,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, slips: the third output, 72, less the rule's number, 8, adds up to
            # less, as drawn
            [MULTIPLY],
            [False, False, True, 1, 1, MULTIPLY, 8, -1, 8],
            [],
            [[2], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((32, 4), (56, 7), (64, 9), (80, 10)),
                        ((4, 32), (7, 56), (9, 64), (10, 80)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, slips: the third output, 72, off by 1, a slip in counting on
            [MULTIPLY],
            [False, False, True, 1, 1, MULTIPLY, 8, -1, 1],
            [],
            [[2], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((32, 4), (56, 7), (71, 9), (80, 10)),
                        ((4, 32), (7, 56), (9, 71), (10, 80)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, slips: the third output, 72, off by 2, up to 74, which keeps it even
            [MULTIPLY],
            [False, True, True, 1, 1, MULTIPLY, 8, 1, 2],
            [],
            [[2], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((32, 4), (56, 7), (74, 9), (80, 10)),
                        ((4, 32), (7, 56), (9, 74), (10, 80)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, slips: the first output, 32, less its input, 4, adds up to less, not
            # more, so the slip is tried again in the same cell: 32 and 4, adding up to more
            [MULTIPLY],
            [False, True, True, 1, 1, MULTIPLY, 8, -1, 4, 1, 4],
            [],
            [[0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((36, 4), (56, 7), (72, 9), (80, 10)),
                        ((4, 36), (7, 56), (9, 72), (10, 80)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, slips in two inputs, the smaller quantities, each 1 less
            [MULTIPLY],
            [False, False, True, 0, 2, MULTIPLY, 8, -1, 1, -1, 1],
            [],
            [[2, 0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((32, 3), (56, 7), (72, 8), (80, 10)),
                        ((3, 32), (7, 56), (8, 72), (10, 80)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # swapped look, a slip in addition: 25 and 10 would be out of order, so 25 and 1
            [ADD],
            [False, True, True, 1, 1, ADD, 6, 1, 10, 1, 1],
            [],
            [[1], [12, 19, 27, 33]],
            Question(
                InputOutputTableQuestionData(
                    SALE, None, ADD, 6, ((12, 18), (19, 25), (27, 33), (33, 39))
                ),
                MultipleChoice(
                    (
                        ((18, 12), (26, 19), (33, 27), (39, 33)),
                        ((12, 18), (19, 26), (27, 33), (33, 39)),
                        ((18, 12), (25, 19), (33, 27), (39, 33)),
                        ((12, 18), (19, 25), (27, 33), (33, 39)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, all four right in the second pair, 7 and 56, and one smaller than
            # the correct table: plus 8 and times 5 and 6 would put 56 above the next output, out
            # of order, so the wrong rules left are times 7, 9 and 10, shuffled in reverse
            [MULTIPLY],
            [True, 1, False, False, False, False, False, MULTIPLY, 8],
            [1],
            [[1], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 28), (7, 56), (9, 63), (10, 70)),
                        ((4, 36), (7, 56), (9, 81), (10, 90)),
                        ((4, 40), (7, 56), (9, 90), (10, 100)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, the correct table with a slip, 32 less 4, then times 10 and 9: one
            # smaller than the correct table
            [MULTIPLY],
            [True, 1, True, 1, False, False, False, MULTIPLY, 8, -1, 4],
            [1],
            [[1], [0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 36), (7, 56), (9, 81), (10, 90)),
                        ((4, 40), (7, 56), (9, 90), (10, 100)),
                        ((4, 28), (7, 56), (9, 72), (10, 80)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, times 10, a copy of it with a slip, 40 and 4, agreeing with it in
            # the other pairs, then times 9: all larger
            [MULTIPLY],
            [True, 1, False, True, 1, False, MULTIPLY, 8, 1, 4],
            [0],
            [[1], [0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 36), (7, 56), (9, 81), (10, 90)),
                        ((4, 44), (7, 56), (9, 90), (10, 100)),
                        ((4, 40), (7, 56), (9, 90), (10, 100)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, times 10 with a slip, 90 less 10, then times 9 and 7
            [MULTIPLY],
            [True, 1, False, False, True, 1, False, False, MULTIPLY, 8, -1, 10],
            [1],
            [[1], [2], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 28), (7, 56), (9, 63), (10, 70)),
                        ((4, 36), (7, 56), (9, 81), (10, 90)),
                        ((4, 40), (7, 56), (9, 80), (10, 100)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, times 10 with a slip: 90 and 10 is out of order, so the next wrong
            # rules are tried, times 10 again, now 90 less 10, then times 7 and 9
            [MULTIPLY],
            [True, 1, False, False, True, 1, False, False, MULTIPLY, 8, 1, 10, -1, 10],
            [1],
            [[1], [2], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 36), (7, 56), (9, 81), (10, 90)),
                        ((4, 28), (7, 56), (9, 63), (10, 70)),
                        ((4, 40), (7, 56), (9, 80), (10, 100)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, all four right in the first pair, as exams' socks tables are, and
            # all three wrong tables smaller than the correct one
            [MULTIPLY],
            [True, 1, False, False, False, False, False, MULTIPLY, 8],
            [3],
            [[0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 32), (7, 35), (9, 45), (10, 50)),
                        ((4, 32), (7, 42), (9, 54), (10, 60)),
                        ((4, 32), (7, 49), (9, 63), (10, 70)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, all four right in two pairs, the first and last: only times 5, 6
            # and 7 keep their outputs in order between 32 and 80, all smaller
            [MULTIPLY],
            [True, 2, False, False, False, False, False, MULTIPLY, 8],
            [3],
            [[3, 0], [4, 7, 9, 10]],
            Question(
                InputOutputTableQuestionData(SOCKS, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((4, 32), (7, 35), (9, 45), (10, 80)),
                        ((4, 32), (7, 42), (9, 54), (10, 80)),
                        ((4, 32), (7, 49), (9, 63), (10, 80)),
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_tables_to_choose(
    operations: list[Operation],
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A table to choose comes with three wrong tables. In the swapped look, they are the table
    swapped, a second table and that one swapped: the second follows a wrong rule, or is the
    correct table with slips in the cells drawn. A second table of the wrong size, with a number
    in the same pair as the correct table, or with slips out of order, is tried again. In the
    shared-inputs look, all four are right in the pairs drawn and have the same inputs, and the
    wrong tables are of the kinds drawn: wrong rules' tables in the other pairs, with or without
    slips, the correct table with slips, or a copy of a wrong rule's table with slips. The
    number asked for are smaller than the correct table.
    """
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, operations, question_types=[TABLE], multiple_choice=True
    )

    assert questions == [expected]


@pytest.mark.parametrize(
    ("chosen", "ranged", "sampled", "expected"),
    [
        (
            # swapped look, one try allowed: times 5 adds up to less than the correct table, not
            # more
            [
                *(False, True, False, MULTIPLY, 8, WRONG_NUMBERS_FOR_8, (MULTIPLY, 5)),
                *(MULTIPLY, 8, WRONG_OPERATIONS_BY_8, (ADD, 8)),
            ],
            [],
            [[4, 7, 9, 10], [1, 2, 4, 7], [4, 7, 9, 10], [30, 41, 57, 60]],
            Question(
                InputOutputTableQuestionData(ORANGES, None, MULTIPLY, 8, TIMES_8),
                MultipleChoice(
                    (
                        ((38, 30), (49, 41), (65, 57), (68, 60)),
                        ((30, 38), (41, 49), (57, 65), (60, 68)),
                        TIMES_8_SWAPPED,
                        TIMES_8,
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # shared inputs, all three larger: right in the first pair, times 8 has only times 9
            # and 10 above it, so new numbers are drawn, times 3, still right in the first pair,
            # whose times 4, 5 and 6 are larger
            [True, 1, False, False, False, False, False, MULTIPLY, 8, MULTIPLY, 3],
            [0],
            [[0], [4, 7, 9, 10], [1, 2, 4, 7]],
            Question(
                InputOutputTableQuestionData(
                    ORANGES, None, MULTIPLY, 3, ((1, 3), (2, 6), (4, 12), (7, 21))
                ),
                MultipleChoice(
                    (
                        ((1, 3), (2, 8), (4, 16), (7, 28)),
                        ((1, 3), (2, 10), (4, 20), (7, 35)),
                        ((1, 3), (2, 12), (4, 24), (7, 42)),
                        ((1, 3), (2, 6), (4, 12), (7, 21)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_new_numbers_for_a_table_to_choose_keep_its_look_and_size(
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    When a question's numbers leave no room for wrong tables of the size chosen, new numbers are
    drawn, with the next context, and its look and size are kept: the picks have none for the
    second try, so drawing them again would fail.
    """
    use_test_banks(monkeypatch)
    monkeypatch.setattr("core.input_output_tables.generator.WRONG_TABLE_TRIES", 1)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, [MULTIPLY], question_types=[TABLE], multiple_choice=True
    )

    assert questions == [expected]


@pytest.mark.parametrize(
    ("operations", "question_types", "count", "chosen", "ranged", "sampled", "expected"),
    [
        (
            # a sentence, one operation with four numbers: one wrong number below 8, 6, and two
            # above, 9 and 10, read off the table; the rule's number isn't in it
            [MULTIPLY],
            [SENTENCE],
            1,
            [False, "numbers", True, MULTIPLY, 8, ((9, 10), (6,))],
            [1, 2, 2],
            [[4, 7, 9, 10]],
            [
                Question(
                    InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), SENTENCE_FORM),
                    MultipleChoice(
                        ((MULTIPLY, 6), (MULTIPLY, 10), (MULTIPLY, 9), (MULTIPLY, 8)),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # a sentence about division, reversed: its wrong number above 8, 11, as 9 and 10
            # are in the table and none of its wrong numbers is, unless read off it
            [DIVIDE],
            [SENTENCE],
            1,
            [False, "reverse", True, DIVIDE, 8, ((), (11,))],
            [0, 0, 0],
            [[4, 7, 9, 10]],
            [
                Question(
                    InputOutputRuleQuestionData(
                        SOCKS, None, TIMES_8_SWAPPED, (DIVIDE, 8), SENTENCE_FORM
                    ),
                    MultipleChoice(
                        ((MULTIPLY, 11), (DIVIDE, 11), (MULTIPLY, 8), (DIVIDE, 8)), frozenset({3})
                    ),
                )
            ],
        ),
        (
            # a plain statement with a wrong rule of the other operation: plus 49 fits the
            # second pair, 7 and 56; the rule's twin below it, 6, and the matching rule's above
            [MULTIPLY],
            [STATEMENT],
            1,
            [PLAIN, False, "other operation", True, MULTIPLY, 1, False, MULTIPLY, 8, (6, 51)],
            [1, 0, 0, 0],
            [[4, 7, 9, 10]],
            [
                Question(
                    InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), PLAIN),
                    MultipleChoice(
                        ((ADD, 51), (ADD, 49), (MULTIPLY, 6), (MULTIPLY, 8)), frozenset({3})
                    ),
                )
            ],
        ),
        (
            # an explained statement about addition, reversed
            [ADD],
            [STATEMENT],
            1,
            [EXPLAINED, False, "reverse", True, ADD, 6, ((), (9,))],
            [0, 0, 0],
            [[12, 19, 27, 33]],
            [
                Question(
                    InputOutputRuleQuestionData(
                        SALE, None, ((12, 18), (19, 25), (27, 33), (33, 39)), (ADD, 6), EXPLAINED
                    ),
                    MultipleChoice(
                        ((SUBTRACT, 9), (ADD, 9), (SUBTRACT, 6), (ADD, 6)), frozenset({3})
                    ),
                )
            ],
        ),
        (
            # three wrong numbers below 2 aren't there, so new numbers are drawn, times 8, with
            # the same pattern and place, and the next context: 4 read off the table, and 5 and
            # 6, the near numbers it leaves
            [MULTIPLY],
            [SENTENCE],
            1,
            [False, "numbers", True, MULTIPLY, 2, MULTIPLY, 8, ((4,), (5, 6))],
            [3, 1, 2],
            [[4, 7, 9, 10], [4, 7, 9, 10]],
            [
                Question(
                    InputOutputRuleQuestionData(
                        ORANGES, None, TIMES_8, (MULTIPLY, 8), SENTENCE_FORM
                    ),
                    MultipleChoice(
                        ((MULTIPLY, 6), (MULTIPLY, 5), (MULTIPLY, 4), (MULTIPLY, 8)),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # the questions are shared evenly among the types, then shuffled: here reversed
            [MULTIPLY],
            [SENTENCE, STATEMENT],
            2,
            [
                *(PLAIN, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
                *(False, "numbers", True, MULTIPLY, 4, ((2, 3), (7,))),
            ],
            [0, 0, 0, 2, 2, 2],
            [[4, 7, 9, 10], [2, 3, 5, 6]],
            [
                Question(
                    InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), PLAIN),
                    MultipleChoice(
                        ((DIVIDE, 11), (MULTIPLY, 11), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                    ),
                ),
                Question(
                    InputOutputRuleQuestionData(
                        ORANGES,
                        None,
                        ((2, 8), (3, 12), (5, 20), (6, 24)),
                        (MULTIPLY, 4),
                        SENTENCE_FORM,
                    ),
                    MultipleChoice(
                        ((MULTIPLY, 7), (MULTIPLY, 3), (MULTIPLY, 2), (MULTIPLY, 4)),
                        frozenset({3}),
                    ),
                ),
            ],
        ),
    ],
)
def test_questions_asking_for_the_rule(
    operations: list[Operation],
    question_types: list[QuestionType],
    count: int,
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: list[Question[Any, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The rule is chosen from four, its own and three wrong rules' in the pattern drawn, with the
    rule's number at the place drawn among the numbers, shown as a sentence to circle or as
    statements, plain or explained.
    """
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        count, operations, question_types=question_types, multiple_choice=True
    )

    assert questions == expected


@pytest.mark.parametrize(
    ("operations", "question_types", "multiple_choice", "chosen", "sampled", "population"),
    [
        # a table about multiplication whose rule is asked for leaves out 1, whose pair would
        # show the rule's number
        (
            [MULTIPLY],
            [STATEMENT],
            True,
            [PLAIN, False, "reverse", True, MULTIPLY, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            range(2, 13),
        ),
        (
            [DIVIDE],
            [STATEMENT],
            True,
            [PLAIN, False, "reverse", True, DIVIDE, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            range(2, 13),
        ),
        (
            [MULTIPLY],
            [SENTENCE],
            True,
            [False, "reverse", True, MULTIPLY, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            range(2, 13),
        ),
        # written in, as much as chosen
        ([MULTIPLY], [SENTENCE], False, [False, MULTIPLY, 8], [[4, 7, 9, 10]], range(2, 13)),
        ([DIVIDE], [STATEMENT], False, [FACT, False, DIVIDE, 8], [[4, 7, 9, 10]], range(2, 13)),
        # a statement about addition keeps 1
        (
            [ADD],
            [STATEMENT],
            True,
            [PLAIN, False, "reverse", True, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            range(1, 95),
        ),
        ([ADD], [STATEMENT], False, [WRITTEN, False, ADD, 6], [[12, 19, 27, 33]], range(1, 95)),
    ],
)
def test_the_smaller_quantities_a_question_asking_for_the_rule_draws_from(
    operations: list[Operation],
    question_types: list[QuestionType],
    multiple_choice: bool,
    chosen: list[Any],
    sampled: list[list[int]],
    population: range,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The table's smaller quantities are drawn from ``population``; its wrong number above."""
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, [0, 0, 0])
    populations = sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    generate_input_output_table_questions(
        1, operations, question_types=question_types, multiple_choice=multiple_choice
    )

    assert populations[0] == population


@pytest.mark.parametrize(
    ("operations", "question_types", "count", "chosen", "ranged", "sampled", "expected"),
    [
        (
            # a sentence, its operation and number written in
            [MULTIPLY],
            [SENTENCE],
            1,
            [False, MULTIPLY, 8],
            [],
            [[4, 7, 9, 10]],
            [InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), SENTENCE_FORM)],
        ),
        (
            # a statement: the fact, its number left out
            [DIVIDE],
            [STATEMENT],
            1,
            [FACT, False, DIVIDE, 8],
            [],
            [[4, 7, 9, 10]],
            [InputOutputRuleQuestionData(SOCKS, None, TIMES_8_SWAPPED, (DIVIDE, 8), FACT)],
        ),
        (
            # a statement: the fact and its reason, with blanks
            [ADD],
            [STATEMENT],
            1,
            [EXPLAINED, False, ADD, 6],
            [],
            [[12, 19, 27, 33]],
            [
                InputOutputRuleQuestionData(
                    SALE, None, ((12, 18), (19, 25), (27, 33), (33, 39)), (ADD, 6), EXPLAINED
                )
            ],
        ),
        (
            # a statement written by the student
            [MULTIPLY],
            [STATEMENT],
            1,
            [WRITTEN, False, MULTIPLY, 4],
            [],
            [[2, 3, 5, 6]],
            [
                InputOutputRuleQuestionData(
                    SOCKS, None, ((2, 8), (3, 12), (5, 20), (6, 24)), (MULTIPLY, 4), WRITTEN
                )
            ],
        ),
        (
            # the three types shared evenly, then shuffled: here reversed, the table to complete
            # last, its outputs left out but the first
            [MULTIPLY],
            [TABLE, SENTENCE, STATEMENT],
            3,
            [WRITTEN, False, MULTIPLY, 8, False, MULTIPLY, 4, MULTIPLY, "Ana", 5],
            [0],
            [[4, 7, 9, 10], [2, 3, 5, 6], [2, 3, 5, 6]],
            [
                InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), WRITTEN),
                InputOutputRuleQuestionData(
                    ORANGES, None, ((2, 8), (3, 12), (5, 20), (6, 24)), (MULTIPLY, 4), SENTENCE_FORM
                ),
                InputOutputTableQuestionData(
                    READING, "Ana", MULTIPLY, 5, ((2, 10), (3, 15), (5, 25), (6, 30)), (), (1, 2, 3)
                ),
            ],
        ),
    ],
)
def test_questions_with_written_answers(
    operations: list[Operation],
    question_types: list[QuestionType],
    count: int,
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: list[InputOutputRuleQuestionData | InputOutputTableQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Without multiple choice, every type is answered in writing: a sentence's blank takes the
    rule's operation and number, and a statement is the fact with a blank, the fact and its
    reason with blanks, or written whole, as drawn.
    """
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        count, operations, blanks=OUTPUTS, question_types=question_types
    )

    assert questions == [Question(data, FreeResponse()) for data in expected]


def test_distinct_answers_make_statements_first_from_unused_rule_numbers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With distinct answers, the statements, each the fact with its number left out, are made
    before the tables, and keep their shuffled places: here reversed, statement first. The
    second statement's 8 is used, so new numbers are drawn, with the next context; each table
    then leaves out a number neither statement asks for.
    """
    use_test_banks(monkeypatch)
    choice_returns(
        monkeypatch,
        [
            *(False, MULTIPLY, 8),
            *(False, MULTIPLY, 8, MULTIPLY, "Ana", 4),
            *(MULTIPLY, 2, (3, 1)),
            *(MULTIPLY, 3, (0, 1)),
        ],
    )
    sample_returns(monkeypatch, [[4, 7, 9, 10], [2, 3, 5, 6], [1, 2, 4, 7], [1, 3, 4, 9]])
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        4,
        [MULTIPLY],
        blanks=OUTPUTS,
        question_types=[TABLE, STATEMENT],
        distinct_answers=True,
    )

    assert questions == [
        Question(
            InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), FACT), FreeResponse()
        ),
        Question(
            InputOutputTableQuestionData(
                SOCKS, None, MULTIPLY, 2, ((1, 2), (2, 4), (4, 8), (7, 14)), (), (3,)
            ),
            FreeResponse(),
        ),
        Question(
            InputOutputRuleQuestionData(
                READING, "Ana", ((2, 8), (3, 12), (5, 20), (6, 24)), (MULTIPLY, 4), FACT
            ),
            FreeResponse(),
        ),
        Question(
            InputOutputTableQuestionData(
                ORANGES, None, MULTIPLY, 3, ((1, 3), (3, 9), (4, 12), (9, 27)), (), (0,)
            ),
            FreeResponse(),
        ),
    ]


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "blanks",
        "question_types",
        "multiple_choice",
        "distinct_answers",
        "message",
    ),
    [
        (1, [], OUTPUTS, [TABLE], False, False, "At least one operation is needed."),
        (1, [MULTIPLY], OUTPUTS, [], False, False, "At least one question type is needed."),
        (
            1,
            [MULTIPLY],
            OUTPUTS,
            [TABLE],
            True,
            True,
            "Multiple-choice answers are letters, not numbers to keep distinct.",
        ),
        (
            1,
            [MULTIPLY],
            OUTPUTS,
            [TABLE, SENTENCE],
            False,
            True,
            "A sentence's answer is an operation and a number, not one number.",
        ),
        (
            # division's outputs are 1 to 50: the smaller quantity of dividing by 2, up to 100
            51,
            [DIVIDE],
            OUTPUTS,
            [TABLE],
            False,
            True,
            "Cannot make 51 questions with different answers: only 50 possible.",
        ),
        (
            # dividing takes the numbers 2 to 10
            10,
            [DIVIDE],
            OUTPUTS,
            [STATEMENT],
            False,
            True,
            "Cannot make 10 questions with different answers: only 9 possible.",
        ),
    ],
)
def test_generate_input_output_table_questions_errors(
    count: int,
    operations: list[Operation],
    blanks: Blanks,
    question_types: list[QuestionType],
    multiple_choice: bool,
    distinct_answers: bool,
    message: str,
) -> None:
    with pytest.raises(ValueError) as error:
        generate_input_output_table_questions(
            count,
            operations,
            blanks=blanks,
            question_types=question_types,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operations", "blanks", "question_types", "possible"),
    [
        # division's outputs: the smaller quantities, 1 to 50 (dividing by 2 up to 100)
        ([DIVIDE], OUTPUTS, [TABLE], 50),
        # its inputs: 2 to 100 but the 21 primes above 10, which no divisor from 2 to 10 divides
        ([DIVIDE], INPUTS, [TABLE], 78),
        # both: the inputs, 1, and the 11 primes from 11 to 47
        ([DIVIDE], INPUTS_AND_OUTPUTS, [TABLE], 90),
        # multiplying's outputs: those 78 products, and 11 and 13, the first multiples of the
        # rules past 10 that no rule up to 10 makes
        ([MULTIPLY], OUTPUTS, [TABLE], 80),
        ([MULTIPLY], INPUTS, [TABLE], 50),
        # both: the 80, 1, and the 9 primes from 17 to 47
        ([MULTIPLY], INPUTS_AND_OUTPUTS, [TABLE], 90),
        # addition's outputs: 1 + 1 up to 100
        ([ADD], OUTPUTS, [TABLE], 99),
        # subtraction's outputs: 1 up to 100 - 1
        ([SUBTRACT], OUTPUTS, [TABLE], 99),
        ([ADD, SUBTRACT], OUTPUTS, [TABLE], 100),
        ([ADD, SUBTRACT, MULTIPLY, DIVIDE], INPUTS_AND_OUTPUTS, [TABLE], 100),
        # statements alone: the rule's numbers, 2 to 16 for multiplying (a rule past 10 needs 6
        # rows of at most 10 within 100) and 2 to 10 for dividing
        ([MULTIPLY], OUTPUTS, [STATEMENT], 15),
        ([DIVIDE], OUTPUTS, [STATEMENT], 9),
        ([MULTIPLY, DIVIDE], INPUTS, [STATEMENT], 15),
        # 1 to 20 for adding and subtracting, which take in 2 to 16
        ([ADD, MULTIPLY], OUTPUTS, [STATEMENT], 20),
        # both types: division's 50 outputs, but 9 rule numbers: statements second and every
        # second, 9 of 19 questions
        ([DIVIDE], OUTPUTS, [TABLE, STATEMENT], 19),
        # 90 numbers, but 15 rule numbers: statements first and every second, 15 of 30 questions
        ([MULTIPLY], INPUTS_AND_OUTPUTS, [STATEMENT, TABLE], 30),
        # statements second: 15 of 31 questions
        ([MULTIPLY], INPUTS_AND_OUTPUTS, [TABLE, STATEMENT], 31),
    ],
)
def test_count_possible_answers(
    operations: list[Operation],
    blanks: Blanks,
    question_types: list[QuestionType],
    possible: int,
) -> None:
    """
    The count is the most questions whose answers can all differ: for tables alone, the number
    of different numbers a table's one blank can hold; for statements alone, of rule numbers;
    with both, as many of those numbers as leave the statements, in turn among the types, no
    more than the rule numbers.
    """
    assert count_possible_answers(operations, blanks, question_types) == possible


@pytest.mark.parametrize(
    (
        "operations",
        "largest_number",
        "largest_addend",
        "largest_smaller_factor",
        "chosen",
        "sampled",
        "rule_numbers",
        "population",
    ),
    [
        # adding or subtracting: 1 to the largest addend, each leaving 6 smaller quantities
        ([ADD], 100, 20, 10, [ADD, 6], [12, 19, 27, 33], list(range(1, 21)), range(1, 95)),
        ([ADD], 12, 50, 10, [ADD, 6], [1, 2, 4, 5], list(range(1, 7)), range(1, 7)),
        ([SUBTRACT], 100, 5, 10, [SUBTRACT, 5], [12, 19, 27, 33], list(range(1, 6)), range(1, 96)),
        # multiplying: 2 up, the largest number leaving 6 rows, past the largest smaller factor
        # only if it is at least 6; the first group drawn, the numbers up to it
        ([MULTIPLY], 100, 20, 10, [MULTIPLY, 8], [4, 7, 9, 10], list(range(2, 11)), range(1, 13)),
        ([MULTIPLY], 12, 20, 10, [MULTIPLY, 2], [1, 2, 4, 5], [2], range(1, 7)),
        ([MULTIPLY], 100, 20, 5, [MULTIPLY, 5], [4, 7, 9, 10], list(range(2, 6)), range(1, 21)),
        ([MULTIPLY], 100, 20, 6, [MULTIPLY, 6], [4, 7, 9, 10], list(range(2, 7)), range(1, 17)),
        # dividing: 2 to the largest smaller factor, each leaving 6 quotients
        ([DIVIDE], 100, 20, 10, [DIVIDE, 8], [4, 7, 9, 10], list(range(2, 11)), range(1, 13)),
        ([DIVIDE], 100, 20, 3, [DIVIDE, 3], [4, 7, 9, 10], [2, 3], range(1, 34)),
        ([DIVIDE], 12, 20, 10, [DIVIDE, 2], [1, 2, 4, 5], [2], range(1, 7)),
    ],
)
def test_the_limits_set_a_rules_numbers_and_the_smaller_quantities_of_its_table(
    operations: list[Operation],
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
    chosen: list[Any],
    sampled: list[int],
    rule_numbers: list[int],
    population: range,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The rule's number is drawn from the numbers the limits allow its operation, and its table's
    smaller quantities from ``population``: up to the largest number less an added number, or
    divided by a multiplied one, and for a multiplication rule past the largest smaller factor,
    no more than that many.
    """
    use_test_banks(monkeypatch)
    offered = choice_returns(monkeypatch, chosen)
    populations = sample_returns(monkeypatch, [sampled])
    randrange_returns(monkeypatch, [0])
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    generate_input_output_table_questions(
        1,
        operations,
        blanks=OUTPUTS,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_smaller_factor=largest_smaller_factor,
    )

    assert list(offered[1]) == rule_numbers
    assert populations[0] == population


@pytest.mark.parametrize(
    (
        "largest_number",
        "largest_smaller_factor",
        "small",
        "large",
        "weights",
        "chosen",
        "sampled",
        "population",
    ),
    [
        # times 11 to 16 have 9, 8, 7, 7, 6 and 6 rows; times 2 to 10 have 50, 33, 25, 20, 16,
        # 14, 12, 11 and 10: 191 rows against 43
        (
            100,
            10,
            range(2, 11),
            range(11, 17),
            [191, 43],
            [MULTIPLY, 12],
            [1, 2, 4, 7],
            range(1, 9),
        ),
        # past 10 only the first 10 rows count, as the smaller factor is at most 10: times 50
        # takes 1 to 10, times 100 takes 1 to 9
        (
            999,
            10,
            range(2, 11),
            range(11, 167),
            [1922, 1372],
            [MULTIPLY, 50],
            [3, 5, 8, 9],
            range(1, 11),
        ),
        # with 6, times 7 and up take 6 rows each
        (100, 6, range(2, 7), range(7, 17), [144, 60], [MULTIPLY, 16], [1, 2, 4, 5], range(1, 7)),
    ],
)
def test_multiplication_rules_past_the_largest_smaller_factor_are_drawn_as_often_as_their_rows(
    largest_number: int,
    largest_smaller_factor: int,
    small: range,
    large: range,
    weights: list[int],
    chosen: list[Any],
    sampled: list[int],
    population: range,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A multiplication rule's number is drawn from the numbers up to the largest smaller factor, or
    from those past it, the groups weighted by their numbers' rows, so a rule with few rows isn't
    as likely as one with many. Here the second group is drawn, and the rule from it has a table
    whose smaller quantities are from ``population``.
    """
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    populations = sample_returns(monkeypatch, [sampled])
    randrange_returns(monkeypatch, [0])
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    calls: list[tuple[Any, Any]] = []

    def choices(groups: Any, weights: Any) -> list[Any]:
        calls.append((groups, weights))
        return [groups[1]]

    monkeypatch.setattr(random, "choices", choices)

    generate_input_output_table_questions(
        1,
        [MULTIPLY],
        blanks=OUTPUTS,
        largest_number=largest_number,
        largest_smaller_factor=largest_smaller_factor,
    )

    assert calls == [((list(small), list(large)), weights)]
    assert populations[0] == population


def test_wrong_tables_are_not_held_to_the_limits_on_rules_only_to_the_largest_number(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With the largest smaller factor 2, the only rule is times 2, and the wrong table follows
    times 5, drawn from the kind that has near numbers but no times 1; its smaller quantities
    are held to the largest number, 100, as its population, 1 to 20, shows.
    """
    use_test_banks(monkeypatch)
    choice_returns(
        monkeypatch,
        [
            *(False, True, False, MULTIPLY, 2),
            *([(MULTIPLY, 3), (MULTIPLY, 4), (MULTIPLY, 5)], (MULTIPLY, 5)),
        ],
    )
    populations = sample_returns(monkeypatch, [[1, 2, 4, 7], [3, 6, 10, 15]])
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1,
        [MULTIPLY],
        question_types=[TABLE],
        multiple_choice=True,
        largest_smaller_factor=2,
    )

    assert questions == [
        Question(
            InputOutputTableQuestionData(
                SOCKS, None, MULTIPLY, 2, ((1, 2), (2, 4), (4, 8), (7, 14))
            ),
            MultipleChoice(
                (
                    ((15, 3), (30, 6), (50, 10), (75, 15)),
                    ((3, 15), (6, 30), (10, 50), (15, 75)),
                    ((2, 1), (4, 2), (8, 4), (14, 7)),
                    ((1, 2), (2, 4), (4, 8), (7, 14)),
                ),
                frozenset({3}),
            ),
        )
    ]
    assert populations[1] == range(1, 21)


@pytest.mark.parametrize(
    (
        "operations",
        "largest_number",
        "largest_addend",
        "largest_smaller_factor",
        "chosen",
        "ranged",
        "sampled",
        "expected",
    ),
    [
        # multiplying, with 2 the largest smaller factor: times 1, 3 and 5 are offered beside
        # times 2, though times 1 can't be a rule
        (
            [MULTIPLY],
            100,
            20,
            2,
            [False, "numbers", True, MULTIPLY, 2, ((), (1, 3, 5))],
            [1, 0, 0],
            [[6, 9, 10, 13]],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS,
                    None,
                    ((6, 12), (9, 18), (10, 20), (13, 26)),
                    (MULTIPLY, 2),
                    SENTENCE_FORM,
                ),
                MultipleChoice(
                    ((MULTIPLY, 5), (MULTIPLY, 3), (MULTIPLY, 1), (MULTIPLY, 2)), frozenset({3})
                ),
            ),
        ),
        # adding, with 2 the largest addend: plus 3, 4 and 5 beside plus 2
        (
            [ADD],
            100,
            2,
            10,
            [False, "numbers", True, ADD, 2, ((), (3, 4, 5))],
            [0, 0, 0],
            [[12, 19, 27, 33]],
            Question(
                InputOutputRuleQuestionData(
                    SALE, None, ((12, 14), (19, 21), (27, 29), (33, 35)), (ADD, 2), SENTENCE_FORM
                ),
                MultipleChoice(((ADD, 5), (ADD, 4), (ADD, 3), (ADD, 2)), frozenset({3})),
            ),
        ),
        # dividing, with 3 the largest divisor: divide by 6 and 4 beside divide by 3, and 2,
        # the lowest a divisor goes
        (
            [DIVIDE],
            100,
            20,
            3,
            [False, "numbers", True, DIVIDE, 3, ((), (2, 4, 6))],
            [1, 0, 0],
            [[7, 9, 10, 13]],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((21, 7), (27, 9), (30, 10), (39, 13)), (DIVIDE, 3), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((DIVIDE, 6), (DIVIDE, 4), (DIVIDE, 2), (DIVIDE, 3)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_wrong_rules_to_choose_are_not_held_to_the_limits_on_rules(
    operations: list[Operation],
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The wrong rules beside the rule are numbers near its own: past the largest addend or the
    largest smaller factor, times 1 and plus 1 included, and for division not below 2.
    """
    use_test_banks(monkeypatch)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1,
        operations,
        question_types=[SENTENCE],
        multiple_choice=True,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_smaller_factor=largest_smaller_factor,
    )

    assert questions == [expected]


def test_a_question_whose_plan_fits_no_numbers_gets_a_new_plan_after_plan_tries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With the largest addend 2 and a plan asking for one wrong number below the rule's, a rule of
    plus 1 can't fill it. With one try allowed for a plan, that plan is dropped and a new one
    drawn, with the next context and a rule of plus 2, which can: the picks list the pattern
    twice, so a question that kept its plan would fail on the second.
    """
    use_test_banks(monkeypatch)
    monkeypatch.setattr("core.input_output_tables.generator.PLAN_TRIES", 1)
    choice_returns(
        monkeypatch,
        [
            *(False, "numbers", True, ADD, 1),
            *(False, "numbers", True, ADD, "Ana", 2, ((), (1, 3, 4))),
        ],
    )
    randrange_returns(monkeypatch, [1, 0, 0, 1, 0, 0])
    sample_returns(monkeypatch, [[1, 3, 7, 10], [12, 19, 27, 33]])
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1,
        [ADD],
        question_types=[SENTENCE],
        multiple_choice=True,
        largest_addend=2,
    )

    assert questions == [
        Question(
            InputOutputRuleQuestionData(
                GIFTS, "Ana", ((12, 14), (19, 21), (27, 29), (33, 35)), (ADD, 2), SENTENCE_FORM
            ),
            MultipleChoice(((ADD, 4), (ADD, 3), (ADD, 1), (ADD, 2)), frozenset({3})),
        )
    ]


@pytest.mark.parametrize(
    ("operations", "largest_number", "largest_addend", "largest_smaller_factor", "message"),
    [
        # adding 1 to a number leaves 5 smaller quantities within 6, short of 6
        ([ADD], 6, 20, 10, "No rule for add fits within these limits: raise them."),
        ([SUBTRACT], 6, 20, 10, "No rule for subtract fits within these limits: raise them."),
        ([ADD], 100, 0, 10, "No rule for add fits within these limits: raise them."),
        # times 2 leaves 5 within 11
        ([MULTIPLY], 11, 20, 10, "No rule for multiply fits within these limits: raise them."),
        ([DIVIDE], 11, 20, 10, "No rule for divide fits within these limits: raise them."),
        # a divisor is at least 2
        ([DIVIDE], 100, 20, 1, "No rule for divide fits within these limits: raise them."),
        # the first operation given that has none is named
        ([ADD, MULTIPLY], 6, 20, 10, "No rule for add fits within these limits: raise them."),
        ([MULTIPLY, ADD], 11, 20, 10, "No rule for multiply fits within these limits: raise them."),
    ],
)
def test_limits_leaving_an_operation_no_rule_errors(
    operations: list[Operation],
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
    message: str,
) -> None:
    """
    Both functions refuse limits that leave an operation given no rule, naming the first such
    operation.
    """
    with pytest.raises(ValueError) as generate_error:
        generate_input_output_table_questions(
            1,
            operations,
            largest_number=largest_number,
            largest_addend=largest_addend,
            largest_smaller_factor=largest_smaller_factor,
        )
    with pytest.raises(ValueError) as count_error:
        count_possible_answers(
            operations,
            OUTPUTS,
            largest_number=largest_number,
            largest_addend=largest_addend,
            largest_smaller_factor=largest_smaller_factor,
        )
    assert (str(generate_error.value), str(count_error.value)) == (message, message)


def test_distinct_answers_are_counted_within_the_limits_given_to_the_generator() -> None:
    """With distinct answers, the generator counts the answers possible within its limits."""
    with pytest.raises(ValueError) as error:
        generate_input_output_table_questions(
            7,
            [MULTIPLY],
            blanks=OUTPUTS,
            distinct_answers=True,
            largest_number=12,
        )
    assert str(error.value) == "Cannot make 7 questions with different answers: only 6 possible."


@pytest.mark.parametrize(
    (
        "operations",
        "blanks",
        "question_types",
        "largest_number",
        "largest_addend",
        "largest_smaller_factor",
        "possible",
    ),
    [
        # rule numbers: adding 1 to 5, or to 6 within 12 (a rule leaves 6 smaller quantities)
        ([ADD], OUTPUTS, [STATEMENT], 100, 5, 10, 5),
        ([ADD], OUTPUTS, [STATEMENT], 12, 50, 10, 6),
        # multiplying: 2 to 5; 2 to 166 within 999 (past 10, 6 rows of 10 or fewer); only 2
        # within 12
        ([MULTIPLY], OUTPUTS, [STATEMENT], 100, 20, 5, 4),
        ([MULTIPLY], OUTPUTS, [STATEMENT], 999, 20, 10, 165),
        ([MULTIPLY], OUTPUTS, [STATEMENT], 12, 20, 10, 1),
        # dividing: 2 and 3; only 2 within 12
        ([DIVIDE], OUTPUTS, [STATEMENT], 100, 20, 3, 2),
        ([DIVIDE], OUTPUTS, [STATEMENT], 12, 20, 10, 1),
        # tables within 12: times 2 on 1 to 6, giving the outputs 2 to 12 evenly, and 1 to 6
        ([MULTIPLY], OUTPUTS, [TABLE], 12, 20, 10, 6),
        ([MULTIPLY], INPUTS, [TABLE], 12, 20, 10, 6),
        # adding 1 to 6 within 12: outputs 2 to 12
        ([ADD], OUTPUTS, [TABLE], 12, 50, 10, 11),
        # times 2 alone with 2 the largest smaller factor: the even numbers to 100
        ([MULTIPLY], OUTPUTS, [TABLE], 100, 20, 2, 50),
    ],
)
def test_count_possible_answers_within_the_limits(
    operations: list[Operation],
    blanks: Blanks,
    question_types: list[QuestionType],
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
    possible: int,
) -> None:
    """The count follows the rule numbers, and the numbers of tables, that the limits allow."""
    assert (
        count_possible_answers(
            operations,
            blanks,
            question_types,
            largest_number=largest_number,
            largest_addend=largest_addend,
            largest_smaller_factor=largest_smaller_factor,
        )
        == possible
    )


@pytest.mark.parametrize(
    ("largest_number", "largest_addend", "largest_smaller_factor"),
    [(12, 1, 2), (20, 5, 3), (100, 20, 10), (999, 50, 10)],
)
def test_tables_to_choose_keep_every_number_within_the_limits(
    largest_number: int,
    largest_addend: int,
    largest_smaller_factor: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Every number in every table of 40 questions on all four operations, the wrong tables'
    included, is at most the largest number; each rule adds or subtracts at most the largest
    addend, divides by at most the largest smaller factor, or multiplies with the smaller of its
    number and each row's smaller quantity within it. Small limits make some plans fit no
    numbers, so this also shows that those questions are made.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0)

    questions = generate_input_output_table_questions(
        40,
        list(Operation),
        question_types=[TABLE],
        multiple_choice=True,
        largest_number=largest_number,
        largest_addend=largest_addend,
        largest_smaller_factor=largest_smaller_factor,
    )

    tables = [
        (question.data, option)
        for question in questions
        if isinstance(question.response, MultipleChoice)
        for option in question.response.options
    ]
    assert all(
        1 <= number <= largest_number
        for _, option in tables
        if not isinstance(option, str)
        for pair in option
        for number in pair
    )
    assert all(
        (data.operation in (ADD, SUBTRACT) and data.number <= largest_addend)
        or (data.operation is DIVIDE and data.number <= largest_smaller_factor)
        or (
            data.operation is MULTIPLY
            and all(min(*pair, data.number) <= largest_smaller_factor for pair in data.answer)
        )
        for data in {id(data): data for data, _ in tables}.values()
        if isinstance(data, InputOutputTableQuestionData)
    )


@pytest.mark.parametrize("right_share", [0.0, 1.0])
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_last_choices(
    question_type: QuestionType, right_share: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    With a last choice on every question, each ends in "None of these" after three different
    tables or rules, marked right as often as ``EVERY_RIGHT_SHARE`` says.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", right_share)

    questions = generate_input_output_table_questions(
        12, list(Operation), question_types=[question_type], multiple_choice=True
    )

    assert {
        (marked_last(question), len(set(question.response.options))) for question in questions
    } == {(bool(right_share), 4)}


@pytest.mark.parametrize(
    (
        "operations",
        "largest_smaller_factor",
        "chosen",
        "ranged",
        "sampled",
        "offered",
        "expected",
    ),
    [
        # an evenly spaced table, 5, 7, 9, 11 times 3: its steps, 2 and 6, are the wrong numbers
        # whenever the rank allows, here with 4, the near number left, one of three above 3
        (
            [MULTIPLY],
            10,
            [True, "numbers", True, MULTIPLY, 3, 2, 5, ((), (2, 6, 4))],
            [1, 0, 0],
            [],
            [((), (2, 6, 4))],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((5, 15), (7, 21), (9, 27), (11, 33)), (MULTIPLY, 3), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 4), (MULTIPLY, 6), (MULTIPLY, 2), (MULTIPLY, 3)), frozenset({3})
                ),
            ),
        ),
        # one number read off the table, 7, and both steps, 2 and 10, of 3, 5, 7, 9 times 5,
        # which holds the rule's number: a read-off is any table number up to 16, the largest
        # number to multiply by, and below 5 only 3 could stand beside the steps, which are
        # kept in preference to other near numbers, so 3 and 4 are left out
        (
            [MULTIPLY],
            10,
            [True, "numbers", True, MULTIPLY, 5, (2, ((1, 5),)), ((7,), (2, 10))],
            [1, 1, 0],
            [],
            [((7,), (2, 10)), ((9,), (2, 10)), ((15,), (2, 10))],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((3, 15), (5, 25), (7, 35), (9, 45)), (MULTIPLY, 5), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 10), (MULTIPLY, 2), (MULTIPLY, 7), (MULTIPLY, 5)), frozenset({3})
                ),
            ),
        ),
        # with the largest smaller factor 3, nothing past times 3 is read off the table: of
        # its numbers, 2, 7, 9, 12, 6, 21, 27 and 36, only 2
        (
            [MULTIPLY],
            3,
            [False, "numbers", True, MULTIPLY, 3, ((2,), (4, 5))],
            [1, 1, 2],
            [[2, 7, 9, 12]],
            [((2,), (4, 5))],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((2, 6), (7, 21), (9, 27), (12, 36)), (MULTIPLY, 3), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 5), (MULTIPLY, 4), (MULTIPLY, 2), (MULTIPLY, 3)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_wrong_rules_read_numbers_off_the_table_or_step_between_its_rows(
    operations: list[Operation],
    largest_smaller_factor: int,
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    offered: list[tuple[tuple[int, ...], tuple[int, ...]]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The wrong rules' numbers are drawn from the pairs (numbers read off the table, other
    numbers) that have the rank asked for, among those with the most steps between the rows of
    an evenly spaced table. A number read off, or a step, beside multiplying or dividing is at
    most the largest number a rule of that operation can have, ticked or not.
    """
    use_test_banks(monkeypatch)
    items = choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1,
        operations,
        question_types=[SENTENCE],
        multiple_choice=True,
        largest_smaller_factor=largest_smaller_factor,
    )

    assert (items[-1], questions) == (offered, [expected])


@pytest.mark.parametrize(
    ("operations", "chosen", "drawn", "ranged", "sampled", "offered", "expected"),
    [
        # plus 8 with 4 in the first pair, drawn as a divisor of 8 among 1, 2 and 4: times 3
        # fits 4 and 12; the rule's twin above it, 10 or 11 as 9 is in the table, and the
        # matching rule's below, 2 or 1
        (
            [ADD],
            [False, "other operation", True, ADD, False, ADD, 8, ((0, 4),), (11, 2)],
            [0.74, 0.99],
            [0, 0, 0, 1],
            [[], [7, 9, 12]],
            [(10, 1), (10, 2), (11, 1), (11, 2)],
            Question(
                InputOutputRuleQuestionData(
                    SALE, None, ((4, 12), (7, 15), (9, 17), (12, 20)), (ADD, 8), SENTENCE_FORM
                ),
                MultipleChoice(((MULTIPLY, 2), (MULTIPLY, 3), (ADD, 11), (ADD, 8)), frozenset({3})),
            ),
        ),
        # divided by 8 in the first pair, 32 and 4: minus 28 fits it; the rule's twin above
        # it, only 11, as 9 and 10 are in the table
        (
            [DIVIDE],
            [False, "other operation", True, DIVIDE, False, DIVIDE, 8, (11, 31)],
            [0.0, 0.99],
            [0, 0, 0, 0],
            [[4, 7, 9, 10]],
            [(11, 29), (11, 30), (11, 31)],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, TIMES_8_SWAPPED, (DIVIDE, 8), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((SUBTRACT, 31), (SUBTRACT, 28), (DIVIDE, 11), (DIVIDE, 8)), frozenset({3})
                ),
            ),
        ),
        # minus 20, evenly spaced with a divisor of 20 in the last pair: 4 or 5 with the gap
        # 1, or 10 with gaps 1 to 3; 30 and 10 fit divided by 3, and dividing by 1 is no twin;
        # the step, 3, is the matching rule's number, so no twin is a step
        (
            [SUBTRACT],
            [
                *(True, "other operation", True, SUBTRACT, 3, False, SUBTRACT, 20),
                *((3, ((3, 10),)), (17, 2)),
            ],
            [0.9, 0.99],
            [1, 0, 0, 1],
            [],
            [(17, 2), (18, 2), (19, 2)],
            Question(
                InputOutputRuleQuestionData(
                    SALE,
                    None,
                    ((21, 1), (24, 4), (27, 7), (30, 10)),
                    (SUBTRACT, 20),
                    SENTENCE_FORM,
                ),
                MultipleChoice(
                    ((DIVIDE, 2), (DIVIDE, 3), (SUBTRACT, 17), (SUBTRACT, 20)), frozenset({3})
                ),
            ),
        ),
        # plus 3 leaves no divisor with three quantities below it for the last pair, so new
        # numbers, plus 20; around 10, 2, 4, 6 are evenly spaced, so others are drawn; times 4
        # is in the table and times 6 fits 4 and 24, so the matching rule's twin is times 5
        (
            [ADD],
            [
                *(False, "other operation", True, ADD, 3, False, ADD, 3, ADD, "Ana", 20),
                *(((3, 10),), ((3, 10),), (23, 5)),
            ],
            [0.75, 0.99],
            [0, 0, 0, 0],
            [[2, 4, 6], [], [1, 4, 8], []],
            [(22, 5), (23, 5)],
            Question(
                InputOutputRuleQuestionData(
                    GIFTS, "Ana", ((1, 21), (4, 24), (8, 28), (10, 30)), (ADD, 20), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 5), (MULTIPLY, 3), (ADD, 23), (ADD, 20)), frozenset({3})
                ),
            ),
        ),
        # times 5: plus 8, fitting 2 and 10, is in the first table, so new numbers; the rule's
        # twin times 8 would match plus 8's number, so only times 6 is left
        (
            [MULTIPLY],
            [False, "other operation", True, MULTIPLY, False, MULTIPLY, 5, MULTIPLY, 5, (6, 11)],
            [0.0, 0.99],
            [0, 0, 0, 0],
            [[2, 3, 8, 12], [2, 4, 7, 9]],
            [(6, 11)],
            Question(
                InputOutputRuleQuestionData(
                    ORANGES,
                    None,
                    ((2, 10), (4, 20), (7, 35), (9, 45)),
                    (MULTIPLY, 5),
                    SENTENCE_FORM,
                ),
                MultipleChoice(((ADD, 11), (ADD, 8), (MULTIPLY, 6), (MULTIPLY, 5)), frozenset({3})),
            ),
        ),
        # times 3 with plus 4 fitting 2 and 6: in the first table plus 5, 6 and 7 are all in
        # it, leaving the matching rule no twin above, so new numbers
        (
            [MULTIPLY],
            [False, "other operation", True, MULTIPLY, False, MULTIPLY, 3, MULTIPLY, 3, (1, 7)],
            [0.0, 0.99],
            [1, 0, 0, 0],
            [[2, 5, 7, 11], [2, 5, 9, 10]],
            [(1, 7)],
            Question(
                InputOutputRuleQuestionData(
                    ORANGES,
                    None,
                    ((2, 6), (5, 15), (9, 27), (10, 30)),
                    (MULTIPLY, 3),
                    SENTENCE_FORM,
                ),
                MultipleChoice(((ADD, 7), (ADD, 4), (MULTIPLY, 1), (MULTIPLY, 3)), frozenset({3})),
            ),
        ),
        # times 8 with plus 28 fitting 4 and 32: the rule's twin is read off the table above 8,
        # 9 or 10, and the rule's number isn't in it; the matching rule's twin below 28
        (
            [MULTIPLY],
            [False, "other operation", True, MULTIPLY, False, MULTIPLY, 8, (10, 26)],
            [0.0, 0.99],
            [0, 1, 1, 1],
            [[4, 7, 9, 10]],
            [(9, 25), (9, 26), (9, 27), (10, 25), (10, 26), (10, 27)],
            Question(
                InputOutputRuleQuestionData(SOCKS, None, TIMES_8, (MULTIPLY, 8), SENTENCE_FORM),
                MultipleChoice(
                    ((ADD, 26), (ADD, 28), (MULTIPLY, 10), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
        ),
        # plus 6 holding both 6 and a divisor of it, 2, in the first pair, so 6 comes later:
        # times 4 fits 2 and 8. The matching rule's twin is read off above 4, up to 16, the
        # largest number to multiply by, so not 20 or 26, and not 6, the rule's number
        (
            [ADD],
            [False, "other operation", True, ADD, True, ADD, 6, ((0, 2), (2, 6)), (9, 12)],
            [0.0, 0.99],
            [0, 1, 0, 0],
            [[], [5], [20]],
            [(7, 5), (7, 8), (7, 11), (7, 12), (9, 5), (9, 8), (9, 11), (9, 12)],
            Question(
                InputOutputRuleQuestionData(
                    SALE, None, ((2, 8), (5, 11), (6, 12), (20, 26)), (ADD, 6), SENTENCE_FORM
                ),
                MultipleChoice(((MULTIPLY, 12), (MULTIPLY, 4), (ADD, 9), (ADD, 6)), frozenset({3})),
            ),
        ),
        # times 4, evenly spaced with the gap 3 and holding 4 first: plus 12 fits 4 and 16; the
        # rule's twin is read off above 4, and the matching rule's twin below 12 is the step
        # between the inputs, 3, kept over the near numbers 9 and 11
        (
            [MULTIPLY],
            [True, "other operation", True, MULTIPLY, False, MULTIPLY, 4, (3, ((0, 4),)), (13, 3)],
            [0.0, 0.99],
            [0, 1, 0, 1],
            [],
            [(7, 3), (10, 3), (13, 3), (16, 3)],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS,
                    None,
                    ((4, 16), (7, 28), (10, 40), (13, 52)),
                    (MULTIPLY, 4),
                    SENTENCE_FORM,
                ),
                MultipleChoice(
                    ((ADD, 3), (ADD, 12), (MULTIPLY, 13), (MULTIPLY, 4)), frozenset({3})
                ),
            ),
        ),
        # plus 12, evenly spaced holding a divisor of 12, 3, first and 12 last: times 5 fits 3
        # and 15; its twin is read off above 5, not 12, the rule's number, and the rule's twin
        # is below 12, 10 or 11 as 9 is in the table
        (
            [ADD],
            [
                *(True, "other operation", True, ADD, True, ADD, 12),
                *((3, ((0, 3), (3, 12))), (10, 15)),
            ],
            [0.0, 0.99],
            [1, 1, 0, 0],
            [],
            [(10, 6), (10, 9), (10, 15), (11, 6), (11, 9), (11, 15)],
            Question(
                InputOutputRuleQuestionData(
                    SALE, None, ((3, 15), (6, 18), (9, 21), (12, 24)), (ADD, 12), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 15), (MULTIPLY, 5), (ADD, 10), (ADD, 12)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_a_wrong_rule_of_the_other_operation_fits_one_pair_beside_a_twin_of_each_rule(
    operations: list[Operation],
    chosen: list[Any],
    drawn: list[float],
    ranged: list[int],
    sampled: list[list[int]],
    offered: list[tuple[int, int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    In the other operation's pattern, the matching rule, of the other kind going the same way,
    fits the pair drawn, the first when ``random.random`` is below 0.75; an addition table holds
    a divisor of the rule's number there, and the rule's number later when it holds that too.
    Each rule has a twin on the side drawn: with one number read off, the drawn twin's is a
    number of the table, up to the largest rule number beside multiplying; every other twin is
    a step between the rows if one fits, else up to 3 away. The pair of twins is drawn from
    those whose four numbers differ, with no twin fitting a pair. The question and the pairs of
    twins offered are asserted.
    """
    use_test_banks(monkeypatch)
    items = choice_returns(monkeypatch, chosen)
    random_returns(monkeypatch, drawn)
    randrange_returns(monkeypatch, ranged)
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)

    questions = generate_input_output_table_questions(
        1, operations, question_types=[SENTENCE], multiple_choice=True
    )

    assert (items[-1], questions) == (offered, [expected])


@pytest.mark.parametrize(
    ("operations", "chosen", "offered", "expected"),
    [
        # adding and multiplying: the plan draws adding, and plus 3, leaving no room, is
        # followed by plus 20, never a multiplying rule
        (
            [ADD, MULTIPLY],
            [
                *(False, "other operation", True, ADD, 3, False, ADD, 3, ADD, "Ana", 20),
                *(((3, 10),), ((3, 10),), (23, 5)),
            ],
            ((ADD, MULTIPLY), (ADD,), (ADD,)),
            Question(
                InputOutputRuleQuestionData(
                    GIFTS, "Ana", ((1, 21), (4, 24), (8, 28), (10, 30)), (ADD, 20), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((MULTIPLY, 5), (MULTIPLY, 3), (ADD, 23), (ADD, 20)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_a_wrong_rule_of_the_other_operation_keeps_its_operation_when_new_numbers_are_drawn(
    operations: list[Operation],
    chosen: list[Any],
    offered: tuple[tuple[Operation, ...], ...],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    In the other operation's pattern, the plan draws the operation from the sheet's, and each
    draw of new numbers is offered only that one. The operations offered to the plan and to
    each draw, and the question, are asserted.
    """
    use_test_banks(monkeypatch)
    items = choice_returns(monkeypatch, chosen)
    random_returns(monkeypatch, [0.75, 0.99])
    randrange_returns(monkeypatch, [0, 0, 0, 0])
    sample_returns(monkeypatch, [[2, 4, 6], [], [1, 4, 8], []])
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)

    questions = generate_input_output_table_questions(
        1, operations, question_types=[SENTENCE], multiple_choice=True
    )

    assert ((items[3], items[6], items[8]), questions) == (offered, [expected])


@pytest.mark.parametrize(
    ("chosen", "ranged", "expected", "offered"),
    [
        # a table to write the sentence for: the gaps that fit among 2 to 12 are 1 to 3, and
        # starting at 3 (of 2 and 3) with the gap 3 ends at 12
        (
            [True, MULTIPLY, 8, 3, 3],
            [],
            InputOutputRuleQuestionData(
                SOCKS, None, ((3, 24), (6, 48), (9, 72), (12, 96)), (MULTIPLY, 8), SENTENCE_FORM
            ),
            ([1, 2, 3], range(2, 4)),
        ),
    ],
)
def test_a_table_written_in_for_a_rule_is_evenly_spaced_with_the_gap_and_start_drawn(
    chosen: list[Any],
    ranged: list[int],
    expected: InputOutputRuleQuestionData,
    offered: tuple[list[int], range],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    An evenly spaced table has a gap drawn from those that fit its smaller quantities, and its
    first quantity from those that leave room for the rest.
    """
    use_test_banks(monkeypatch)
    items = choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, [MULTIPLY], question_types=[SENTENCE], multiple_choice=False
    )

    assert (questions, (items[3], items[4])) == ([Question(expected, FreeResponse())], offered)


@pytest.mark.parametrize(
    ("chosen", "ranged", "expected", "placements", "offered"),
    [
        # evenly spaced and holding the rule's number, 8: it can be any place in the table, at
        # gaps 1 to 3 where the others fit among 2 to 12; here the third, with gap 3
        (
            [True, "reverse", True, MULTIPLY, 8, (3, ((2, 8),)), ((5,), ())],
            [1, 1, 0],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((2, 16), (5, 40), (8, 64), (11, 88)), (MULTIPLY, 8), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((DIVIDE, 5), (MULTIPLY, 5), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
            [
                (1, ((0, 8),)),
                (1, ((1, 8),)),
                (1, ((2, 8),)),
                (1, ((3, 8),)),
                (2, ((1, 8),)),
                (2, ((2, 8),)),
                (2, ((3, 8),)),
                (3, ((2, 8),)),
            ],
            # read-offs are held to 10, the largest divisor, as the wrong rules divide
            [((2,), ()), ((5,), ())],
        ),
    ],
)
def test_a_table_for_the_rule_to_choose_is_evenly_spaced_around_the_rules_number_when_planned(
    chosen: list[Any],
    ranged: list[int],
    expected: Question[Any, Any],
    placements: list[tuple[int, tuple[tuple[int, int], ...]]],
    offered: list[tuple[tuple[int, ...], tuple[int, ...]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A table holding the rule's number and evenly spaced has the gap and the number's place
    drawn together from those that keep every quantity among the smaller quantities allowed.
    """
    use_test_banks(monkeypatch)
    items = choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, [MULTIPLY], question_types=[SENTENCE], multiple_choice=True
    )

    assert (questions, items[5], items[6]) == ([expected], placements, offered)


@pytest.mark.parametrize(
    ("wrong_table_tries", "groups", "chosen", "ranged", "sampled", "expected", "populations"),
    [
        # holding the rule's number, 8, three others are drawn: 2, 5, 11 with 8 are evenly
        # spaced, so others are drawn again, 2, 6, 11
        (
            20,
            [0],
            [False, "reverse", True, MULTIPLY, 8, ((2,), ())],
            [1, 1, 0],
            [[2, 5, 11], [2, 6, 11]],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((2, 16), (6, 48), (8, 64), (11, 88)), (MULTIPLY, 8), SENTENCE_FORM
                ),
                MultipleChoice(
                    ((DIVIDE, 2), (MULTIPLY, 2), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
            [[2, 3, 4, 5, 6, 7, 9, 10, 11, 12], [2, 3, 4, 5, 6, 7, 9, 10, 11, 12]],
        ),
        # with one try for the numbers, 2, 5, 11 end them: new numbers, the next context
        (
            1,
            [0, 0],
            [False, "reverse", True, MULTIPLY, 8, MULTIPLY, 8, ((2,), ())],
            [1, 1, 0],
            [[2, 5, 11], [2, 6, 11]],
            Question(
                InputOutputRuleQuestionData(
                    ORANGES,
                    None,
                    ((2, 16), (6, 48), (8, 64), (11, 88)),
                    (MULTIPLY, 8),
                    SENTENCE_FORM,
                ),
                MultipleChoice(
                    ((DIVIDE, 2), (MULTIPLY, 2), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
            [[2, 3, 4, 5, 6, 7, 9, 10, 11, 12], [2, 3, 4, 5, 6, 7, 9, 10, 11, 12]],
        ),
        # a table not holding the rule's number, with 8 among its quantities: new numbers
        (
            20,
            [0, 0],
            [False, "reverse", True, MULTIPLY, 8, MULTIPLY, 8, ((), (11,))],
            [0, 0, 0],
            [[4, 7, 8, 10], [4, 7, 9, 10]],
            Question(
                InputOutputRuleQuestionData(ORANGES, None, TIMES_8, (MULTIPLY, 8), SENTENCE_FORM),
                MultipleChoice(
                    ((DIVIDE, 11), (MULTIPLY, 11), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
            [range(2, 13), range(2, 13)],
        ),
        # a rule of times 12 has smaller quantities from 2 to 8, short of 12, which a table
        # holding the rule's number needs: new numbers
        (
            20,
            [1, 0],
            [False, "reverse", True, MULTIPLY, 12, MULTIPLY, 8, ((7,), ())],
            [1, 1, 0],
            [[4, 7, 10]],
            Question(
                InputOutputRuleQuestionData(
                    ORANGES,
                    None,
                    ((4, 32), (7, 56), (8, 64), (10, 80)),
                    (MULTIPLY, 8),
                    SENTENCE_FORM,
                ),
                MultipleChoice(
                    ((DIVIDE, 7), (MULTIPLY, 7), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
            [[2, 3, 4, 5, 6, 7, 9, 10, 11, 12]],
        ),
    ],
)
def test_a_table_holds_the_rules_number_only_when_planned_else_new_numbers_are_drawn(
    wrong_table_tries: int,
    groups: list[int],
    chosen: list[Any],
    ranged: list[int],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    populations: list[Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A table that holds the rule's number as a smaller quantity is drawn with it and three
    others, again while their gaps are even, up to ``WRONG_TABLE_TRIES``; one that mustn't hold
    it is drawn again, with new numbers, if it does. ``random.choices`` takes the group of rule
    numbers listed in ``groups`` in turn: 0 for those up to the largest smaller factor, 1 for
    the larger.
    """
    use_test_banks(monkeypatch)
    monkeypatch.setattr("core.input_output_tables.generator.WRONG_TABLE_TRIES", wrong_table_tries)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, ranged)
    drawn_from = sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    group_indexes = iter(groups)
    monkeypatch.setattr(random, "choices", lambda options, weights: [options[next(group_indexes)]])
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, [MULTIPLY], question_types=[SENTENCE], multiple_choice=True
    )

    assert (questions, drawn_from) == ([expected], populations)


def test_comparisons_take_the_next_context_with_comparisons_and_repeat_those_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A comparison takes the context with comparisons nearest the end of the deck, whatever lies
    after it: here the flowers, marbles and stickers, in the deck's order. With none left, a new
    shuffled deck goes beneath the rest and the flowers come again, before a plain statement
    takes the deck's last context, the socks, which have none.
    """
    use_test_banks(monkeypatch, COMPARISON_CONTEXTS)
    choice_returns(
        monkeypatch,
        [
            *(COMPARISON, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
            *(COMPARISON, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
            *(COMPARISON, False, "reverse", True, MULTIPLY, "Ana", 8, ((), (11,))),
            *(COMPARISON, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
            *(PLAIN, False, "reverse", True, MULTIPLY, 8, ((), (11,))),
        ],
    )
    randrange_returns(monkeypatch, [0] * 15)
    sample_returns(monkeypatch, [[4, 7, 9, 10]] * 5)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        5, [MULTIPLY], question_types=[STATEMENT], multiple_choice=True
    )

    wrong_rules = MultipleChoice(
        ((DIVIDE, 11), (MULTIPLY, 11), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
    )
    assert questions == [
        Question(
            InputOutputRuleQuestionData(context, name, TIMES_8, (MULTIPLY, 8), form), wrong_rules
        )
        for context, name, form in [
            (FLOWERS, None, COMPARISON),
            (MARBLES, None, COMPARISON),
            (STICKERS, "Ana", COMPARISON),
            (FLOWERS, None, COMPARISON),
            (SOCKS, None, PLAIN),
        ]
    ]


@pytest.mark.parametrize(
    ("operations", "chosen", "sampled", "expected"),
    [
        # adding: the subject the plan drew, the smaller quantity or the larger, is kept
        (
            [ADD],
            [COMPARISON, False, "reverse", False, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            Question(
                InputOutputRuleQuestionData(GARDEN, None, SALE_PAIRS, (ADD, 6), COMPARISON, False),
                MultipleChoice(((SUBTRACT, 9), (ADD, 9), (SUBTRACT, 6), (ADD, 6)), frozenset({3})),
            ),
        ),
        (
            [ADD],
            [COMPARISON, False, "reverse", True, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            Question(
                InputOutputRuleQuestionData(GARDEN, None, SALE_PAIRS, (ADD, 6), COMPARISON, True),
                MultipleChoice(((SUBTRACT, 9), (ADD, 9), (SUBTRACT, 6), (ADD, 6)), frozenset({3})),
            ),
        ),
        # multiplying and dividing: "times as many" is said from the larger side only, so the
        # smaller quantity as subject, as the plan drew it, becomes the larger
        (
            [MULTIPLY],
            [COMPARISON, False, "reverse", False, MULTIPLY, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            Question(
                InputOutputRuleQuestionData(
                    FLOWERS, None, TIMES_8, (MULTIPLY, 8), COMPARISON, True
                ),
                MultipleChoice(
                    ((DIVIDE, 11), (MULTIPLY, 11), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
        ),
        (
            [DIVIDE],
            [COMPARISON, False, "reverse", False, DIVIDE, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            Question(
                InputOutputRuleQuestionData(
                    FLOWERS, None, TIMES_8_SWAPPED, (DIVIDE, 8), COMPARISON, True
                ),
                MultipleChoice(
                    ((MULTIPLY, 11), (DIVIDE, 11), (MULTIPLY, 8), (DIVIDE, 8)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_a_comparison_of_adding_has_the_planned_subject_and_one_of_multiplying_the_larger(
    operations: list[Operation],
    chosen: list[Any],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The question data names which quantity a comparison has as its subject."""
    use_test_banks(monkeypatch, COMPARISON_CONTEXTS)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, [0, 0, 0])
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, operations, question_types=[STATEMENT], multiple_choice=True
    )

    assert questions == [expected]


@pytest.mark.parametrize(
    ("contexts", "operations", "chosen", "sampled", "forms", "operations_offered"),
    [
        # no context has comparisons: none is offered
        (
            {ADD: (SALE,), MULTIPLY: (SOCKS,)},
            [ADD, MULTIPLY],
            [PLAIN, False, "reverse", True, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            (PLAIN, EXPLAINED),
            (ADD, MULTIPLY),
        ),
        # only adding's context has them: a comparison is about adding
        (
            {ADD: (GARDEN,), MULTIPLY: (SOCKS,)},
            [ADD, MULTIPLY],
            [COMPARISON, False, "reverse", True, ADD, 6, ((), (9,))],
            [[12, 19, 27, 33]],
            (PLAIN, EXPLAINED, COMPARISON),
            (ADD,),
        ),
        # only multiplying's
        (
            {ADD: (SALE,), MULTIPLY: (FLOWERS,)},
            [ADD, MULTIPLY],
            [COMPARISON, False, "reverse", True, MULTIPLY, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            (PLAIN, EXPLAINED, COMPARISON),
            (MULTIPLY,),
        ),
        # both: either
        (
            {ADD: (GARDEN,), MULTIPLY: (FLOWERS,)},
            [ADD, MULTIPLY],
            [COMPARISON, False, "reverse", True, MULTIPLY, 8, ((), (11,))],
            [[4, 7, 9, 10]],
            (PLAIN, EXPLAINED, COMPARISON),
            (ADD, MULTIPLY),
        ),
    ],
)
def test_a_comparison_is_offered_only_for_the_operations_with_a_context_with_comparisons(
    contexts: dict[Operation, tuple[TableContext, ...]],
    operations: list[Operation],
    chosen: list[Any],
    sampled: list[list[int]],
    forms: tuple[RuleForm, ...],
    operations_offered: tuple[Operation, ...],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A statement's forms include the comparison if some operation ticked has a context with
    comparisons, and a comparison's operation is drawn from those that do.
    """
    use_test_banks(monkeypatch, contexts)
    items = choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, [0, 0, 0])
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    generate_input_output_table_questions(
        1, operations, question_types=[STATEMENT], multiple_choice=True
    )

    assert (items[0], items[4]) == (forms, operations_offered)


@pytest.mark.parametrize(
    ("chosen", "sampled", "expected"),
    [
        # a plain statement beside times 2 offers times 1 as a wrong rule
        (
            [PLAIN, False, "reverse", True, MULTIPLY, 2, ((), (1,))],
            [[3, 5, 6, 9]],
            Question(
                InputOutputRuleQuestionData(
                    SOCKS, None, ((3, 6), (5, 10), (6, 12), (9, 18)), (MULTIPLY, 2), PLAIN
                ),
                MultipleChoice(
                    ((DIVIDE, 1), (MULTIPLY, 1), (DIVIDE, 2), (MULTIPLY, 2)), frozenset({3})
                ),
            ),
        ),
        # a comparison can't: "1 times as many" doesn't read, so with a wrong number below 2
        # asked for, no wrong rules fit; new numbers are drawn, with the next context with
        # comparisons, and times 8 with a wrong number below 8
        (
            [COMPARISON, False, "reverse", True, MULTIPLY, 2, MULTIPLY, 8, ((), (6,))],
            [[3, 5, 6, 9], [4, 7, 9, 10]],
            Question(
                InputOutputRuleQuestionData(MARBLES, None, TIMES_8, (MULTIPLY, 8), COMPARISON),
                MultipleChoice(
                    ((DIVIDE, 6), (MULTIPLY, 6), (DIVIDE, 8), (MULTIPLY, 8)), frozenset({3})
                ),
            ),
        ),
    ],
)
def test_a_comparison_of_times_as_many_offers_no_wrong_rule_below_times_2(
    chosen: list[Any],
    sampled: list[list[int]],
    expected: Question[Any, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The wrong numbers of a comparison of "times as many" are at least 2, others' at least 1."""
    use_test_banks(monkeypatch, COMPARISON_CONTEXTS)
    choice_returns(monkeypatch, chosen)
    randrange_returns(monkeypatch, [1, 0, 0])
    sample_returns(monkeypatch, sampled)
    reverse_shuffle(monkeypatch)
    choices_first_group(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_input_output_table_questions(
        1, [MULTIPLY], question_types=[STATEMENT], multiple_choice=True
    )

    assert questions == [expected]
