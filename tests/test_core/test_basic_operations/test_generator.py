"""
Tests for the arithmetic, missing-number, word-problem, strip-choice, equation-choice,
number-line-choice and multiplication-model generators, with one step or two.

The ``..._from_scripted_draws`` tests pin the exact output: ``random`` is scripted, so each case
lists the questions that must be produced. The no-repeats tests,
``test_missing_number_sheets_can_always_be_finished``,
``test_random_word_problems_have_distinct_answers``,
``test_random_strip_choice_sheets_can_always_be_finished``,
``test_random_equation_choice_sheets_can_always_be_finished``,
``test_random_number_line_choice_sheets_can_always_be_finished``,
``test_random_multiplication_model_sheets_can_always_be_finished``,
``test_random_two_step_problems_have_distinct_answers``,
``test_random_two_step_strip_choice_sheets_can_always_be_finished``,
``test_random_two_step_equation_choice_sheets_can_always_be_finished`` and the mixed sheets'
tests use real random draws.
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import replace

import pytest

from core.basic_operations import word_problems
from core.basic_operations.data import (
    BasicOperationQuestionData,
    MissingNumberQuestionData,
    Operation,
    TwoStepQuestionData,
    TwoStepShape,
    Unknown,
)
from core.basic_operations.generator import (
    answer_bounds,
    count_possible_answers,
    count_possible_equation_choice_problems,
    count_possible_missing_number_questions,
    count_possible_mixed_word_problems,
    count_possible_multiplication_model_problems,
    count_possible_number_line_choice_problems,
    count_possible_questions,
    count_possible_sheet_questions,
    count_possible_strip_choice_problems,
    count_possible_two_step_equation_choice_problems,
    count_possible_two_step_problems,
    count_possible_word_problems,
    generate_basic_operation_question,
    generate_basic_operation_questions,
    generate_equation_choice_problems,
    generate_missing_number_questions,
    generate_mixed_word_problems,
    generate_multiplication_model_problems,
    generate_number_line_choice_problems,
    generate_strip_choice_problems,
    generate_two_step_equation_choice_problems,
    generate_two_step_problems,
    generate_two_step_strip_choice_problems,
    generate_word_problems,
)
from core.basic_operations.multiplication_models import multiplication_model_choices
from core.basic_operations.regrouping import Regrouping
from core.basic_operations.representation import (
    REPRESENTATION_OPERATIONS,
    STRIP_TWO_STEP_SHAPES,
    Representation,
    Response,
    WordProblemKind,
    WordProblemQuestion,
    equation_choices,
    number_line_choices,
    strip_choices,
    two_step_equation_choices,
    two_step_strip_choices,
)
from core.basic_operations.word_problems import OBJECTS, TEMPLATES
from core.question import NONE_OF_THESE, FreeResponse, MultipleChoice, Question
from tests.helpers import (
    LAST,
    choice_returns,
    choices_in_turn,
    choices_returns,
    choose_last,
    marked_last,
    randint_returns,
    random_always_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
    sample_last,
)

# one question: (data, response)
Made = tuple[BasicOperationQuestionData, MultipleChoice[int]]


@pytest.mark.parametrize(
    (
        "operation",
        "ranges",
        "negative_differences",
        "answer_limit",
        "wrong_answer_count",
        "positions",
        "expected",
    ),
    [
        # Pairs are numbered x by x, each x's ys from the lowest: 37 is 3 x 11 + 4. Operands keep
        # the order drawn, and sample takes the top of the wrong answers.
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [37],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                    MultipleChoice((20, 19, 18, 7), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [47],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (4, 3), 7),
                    MultipleChoice((20, 19, 18, 7), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (0, 0), 0),
                    MultipleChoice((20, 19, 18, 0), frozenset({3})),
                )
            ],
        ),
        # the last pair; the correct answer 20 is left out of the wrong answers
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [120],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (10, 10), 20),
                    MultipleChoice((19, 18, 17, 20), frozenset({3})),
                )
            ],
        ),
        # one wrong answer, and five
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            1,
            [37],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                    MultipleChoice((20, 7), frozenset({1})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            5,
            [37],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                    MultipleChoice((20, 19, 18, 17, 16, 7), frozenset({5})),
                )
            ],
        ),
        # ranges not from 0: wrong answers still from 0, up to the largest sum
        (
            Operation.ADD,
            (range(2, 6), range(2, 6)),
            False,
            None,
            3,
            [6],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                    MultipleChoice((10, 9, 8, 7), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(7, 8), range(7, 8)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (7, 7), 14),
                    MultipleChoice((13, 12, 11, 14), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(1, 13), range(1, 13)),
            False,
            None,
            3,
            [55],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (5, 8), 13),
                    MultipleChoice((24, 23, 22, 13), frozenset({3})),
                )
            ],
        ),
        # answers smaller than the wrong answers needed: they go up to 3
        (
            Operation.ADD,
            (range(0, 1), range(0, 1)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (0, 0), 0),
                    MultipleChoice((3, 2, 1, 0), frozenset({3})),
                )
            ],
        ),
        (
            Operation.SUBTRACT,
            (range(0, 1), range(0, 1)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (0, 0), 0),
                    MultipleChoice((3, 2, 1, 0), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 1), range(0, 1)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (0, 0), 0),
                    MultipleChoice((3, 2, 1, 0), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(1, 2), range(1, 2)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (1, 1), 2),
                    MultipleChoice((3, 1, 0, 2), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 2), range(0, 2)),
            False,
            None,
            3,
            [1],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (0, 1), 0),
                    MultipleChoice((3, 2, 1, 0), frozenset({3})),
                )
            ],
        ),
        # Subtraction pairs each x with the ys up to it: x's pairs start at x(x + 1) / 2, so 31
        # is 7 - 3.
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [31],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4),
                    MultipleChoice((10, 9, 8, 4), frozenset({3})),
                )
            ],
        ),
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [20],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (5, 5), 0),
                    MultipleChoice((10, 9, 8, 0), frozenset({3})),
                )
            ],
        ),
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [45],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (9, 0), 9),
                    MultipleChoice((10, 8, 7, 9), frozenset({3})),
                )
            ],
        ),
        # x of 2 has one y, 3 two, 4 three: 7 is 5 - 3, and the differences go up to 3
        (
            Operation.SUBTRACT,
            (range(2, 6), range(2, 6)),
            False,
            None,
            3,
            [7],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (5, 3), 2),
                    MultipleChoice((3, 1, 0, 2), frozenset({3})),
                )
            ],
        ),
        # Negative differences: every pair. One wrong answer is the answer with its sign changed.
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            True,
            None,
            3,
            [40],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (3, 7), -4),
                    MultipleChoice((10, 9, 4, -4), frozenset({3})),
                )
            ],
        ),
        (
            Operation.SUBTRACT,
            (range(-3, 4), range(-3, 4)),
            True,
            None,
            3,
            [35],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (2, -3), 5),
                    MultipleChoice((6, 4, -5, 5), frozenset({3})),
                )
            ],
        ),
        # an answer of 0 has no sign to change
        (
            Operation.ADD,
            (range(-1, 2), range(-1, 2)),
            False,
            None,
            3,
            [6],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (1, -1), 0),
                    MultipleChoice((3, 2, 1, 0), frozenset({3})),
                )
            ],
        ),
        # the changed sign, 3, is already a wrong answer
        (
            Operation.ADD,
            (range(-3, 1), range(0, 1)),
            False,
            None,
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (-3, 0), -3),
                    MultipleChoice((3, 2, 1, -3), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [73],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (6, 7), 42),
                    MultipleChoice((100, 99, 98, 42), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [9],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (0, 9), 0),
                    MultipleChoice((100, 99, 98, 0), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [120],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (10, 10), 100),
                    MultipleChoice((99, 98, 97, 100), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(2, 6), range(2, 6)),
            False,
            None,
            3,
            [6],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (3, 4), 12),
                    MultipleChoice((25, 24, 23, 12), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 25), range(0, 25)),
            False,
            None,
            3,
            [53],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                    MultipleChoice((576, 575, 574, 6), frozenset({3})),
                )
            ],
        ),
        # a negative product: -8 is from -8 to 8, whose top already holds 8
        (
            Operation.MULTIPLY,
            (range(1, 5), range(-2, 3)),
            False,
            None,
            3,
            [15],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (4, -2), -8),
                    MultipleChoice((8, 7, 6, -8), frozenset({3})),
                )
            ],
        ),
        # Products within 0 to 100: x of 1 to 8 has 12 ys each, 9 has 11 (from 96), 10 has 10,
        # 11 has 9 and 12 has 8 (from 126). The wrong answers stop at the limit, 100.
        (
            Operation.MULTIPLY,
            (range(1, 13), range(1, 13)),
            False,
            range(0, 101),
            3,
            [133],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (12, 8), 96),
                    MultipleChoice((100, 99, 98, 96), frozenset({3})),
                )
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(1, 13), range(1, 13)),
            False,
            range(0, 101),
            3,
            [106],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (9, 11), 99),
                    MultipleChoice((100, 98, 97, 99), frozenset({3})),
                )
            ],
        ),
        # Sums within 5 to 8: x of 0 to 5 has 4 ys each, 6 has 3, 7 has 2 (from 27) and 8 one,
        # 0 (at 29).
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            range(5, 9),
            3,
            [29],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (8, 0), 8),
                    MultipleChoice((7, 6, 5, 8), frozenset({3})),
                )
            ],
        ),
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            range(5, 9),
            3,
            [0],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (0, 5), 5),
                    MultipleChoice((8, 7, 6, 5), frozenset({3})),
                )
            ],
        ),
        # a negative x: -3 times y is within -6 to 6 for y of 0 to 2
        (
            Operation.MULTIPLY,
            (range(-3, 4), range(0, 6)),
            False,
            range(-6, 7),
            3,
            [2],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (-3, 2), -6),
                    MultipleChoice((6, 5, 4, -6), frozenset({3})),
                )
            ],
        ),
        # repeats are drawn again: 4 + 3 and 3 + 4 are one question
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [37, 47, 61],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                    MultipleChoice((20, 19, 18, 7), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.ADD, (5, 6), 11),
                    MultipleChoice((20, 19, 18, 11), frozenset({3})),
                ),
            ],
        ),
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [31, 31, 47],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4),
                    MultipleChoice((10, 9, 8, 4), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (9, 2), 7),
                    MultipleChoice((10, 9, 8, 7), frozenset({3})),
                ),
            ],
        ),
        # 3 - 7 and 7 - 3 differ
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            True,
            None,
            3,
            [40, 80],
            [
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (3, 7), -4),
                    MultipleChoice((10, 9, 4, -4), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4),
                    MultipleChoice((10, 9, 8, 4), frozenset({3})),
                ),
            ],
        ),
        (
            Operation.MULTIPLY,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [73, 83, 30],
            [
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (6, 7), 42),
                    MultipleChoice((100, 99, 98, 42), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 8), 16),
                    MultipleChoice((100, 99, 98, 16), frozenset({3})),
                ),
            ],
        ),
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            None,
            3,
            [60, 60, 13],
            [
                (
                    BasicOperationQuestionData(Operation.ADD, (5, 5), 10),
                    MultipleChoice((20, 19, 18, 10), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
                    MultipleChoice((20, 19, 18, 3), frozenset({3})),
                ),
            ],
        ),
    ],
)
def test_questions_from_scripted_draws(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    wrong_answer_count: int,
    positions: list[int],
    expected: list[Made],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A sheet is determined by the pairs drawn, the ranges, the answer limit and the operation.

    - ``randrange`` returns the scripted ``positions``, each a pair's number among those
      allowed, and rejects one outside them.
    - ``sample`` takes the top of the wrong-answer pool.
    - ``shuffle`` reverses the options, so the answer is last.
    - ``random`` returns 0.99, though x and y swap only with ``mixed_order``, which is unset.

    The sheet requests as many questions as ``expected`` has, and each question's data and
    response must match exactly.
    """
    randrange_returns(monkeypatch, positions)
    sample_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_basic_operation_questions(
        len(expected),
        [operation],
        {operation: ranges},
        negative_differences=negative_differences,
        answer_limits={} if answer_limit is None else {operation: answer_limit},
        wrong_answer_count=wrong_answer_count,
    )

    assert [(q.data, q.response) for q in questions] == expected


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "regrouping", "expected"),
    [
        # sums within 2 to 3
        (
            Operation.ADD,
            (range(0, 4), range(0, 4)),
            False,
            range(2, 4),
            Regrouping.MIXED,
            [(0, 2), (0, 3), (1, 1), (1, 2), (2, 0), (2, 1), (3, 0)],
        ),
        # products within 0 to 6
        (
            Operation.MULTIPLY,
            (range(1, 5), range(1, 5)),
            False,
            range(0, 7),
            Regrouping.MIXED,
            [(1, 1), (1, 2), (1, 3), (1, 4), (2, 1), (2, 2), (2, 3), (3, 1), (3, 2), (4, 1)],
        ),
        # an x of 0 or 1 has no product within 4 to 6
        (
            Operation.MULTIPLY,
            (range(0, 3), range(1, 4)),
            False,
            range(4, 7),
            Regrouping.MIXED,
            [(2, 2), (2, 3)],
        ),
        # negative x: the ys are found the other way round
        (
            Operation.MULTIPLY,
            (range(-2, 0), range(-2, 3)),
            False,
            range(1, 3),
            Regrouping.MIXED,
            [(-2, -1), (-1, -2), (-1, -1)],
        ),
        # an x of 3 has no y at most 3
        (
            Operation.SUBTRACT,
            (range(3, 6), range(4, 7)),
            False,
            None,
            Regrouping.MIXED,
            [(4, 4), (5, 4), (5, 5)],
        ),
        (
            Operation.SUBTRACT,
            (range(0, 2), range(0, 2)),
            True,
            None,
            Regrouping.MIXED,
            [(0, 0), (0, 1), (1, 0), (1, 1)],
        ),
        # negative sums
        (
            Operation.ADD,
            (range(-2, 1), range(0, 2)),
            False,
            range(-1, 1),
            Regrouping.MIXED,
            [(-2, 1), (-1, 0), (-1, 1), (0, 0)],
        ),
        # ones sums of 9 at most
        (
            Operation.ADD,
            (range(14, 17), range(4, 7)),
            False,
            None,
            Regrouping.NEVER,
            [(14, 4), (14, 5), (15, 4)],
        ),
        (
            Operation.ADD,
            (range(14, 17), range(4, 7)),
            False,
            None,
            Regrouping.ALWAYS,
            [(14, 6), (15, 5), (15, 6), (16, 4), (16, 5), (16, 6)],
        ),
        # the limit leaves 15 + 4, 15 + 5, 16 + 3, 16 + 4 and 17 + 3; of those, 20 carries
        (
            Operation.ADD,
            (range(15, 18), range(3, 6)),
            False,
            range(19, 21),
            Regrouping.NEVER,
            [(15, 4), (16, 3)],
        ),
        # the leading column's sum is written whole: only 52 + 58 carries, in the ones
        (
            Operation.ADD,
            (range(51, 53), range(57, 59)),
            False,
            None,
            Regrouping.NEVER,
            [(51, 57), (51, 58), (52, 57)],
        ),
        # single digits: every sum written whole
        (
            Operation.ADD,
            (range(5, 8), range(5, 8)),
            False,
            None,
            Regrouping.NEVER,
            [(5, 5), (5, 6), (5, 7), (6, 5), (6, 6), (6, 7), (7, 5), (7, 6), (7, 7)],
        ),
        # 23 x 4 carries 3 x 4 into the tens; 21 and 22 times 3 or 4, and 23 x 3, don't
        (
            Operation.MULTIPLY,
            (range(21, 24), range(3, 5)),
            False,
            None,
            Regrouping.NEVER,
            [(21, 3), (21, 4), (22, 3), (22, 4), (23, 3)],
        ),
        (
            Operation.MULTIPLY,
            (range(21, 24), range(3, 5)),
            False,
            None,
            Regrouping.ALWAYS,
            [(23, 4)],
        ),
        # y on top as the larger: 24 x 3, 23 x 4 and 24 x 4 carry
        (
            Operation.MULTIPLY,
            (range(3, 5), range(22, 25)),
            False,
            None,
            Regrouping.ALWAYS,
            [(3, 24), (4, 23), (4, 24)],
        ),
        # of those, only 72 is a product of 70 to 89
        (
            Operation.MULTIPLY,
            (range(3, 5), range(22, 25)),
            False,
            range(70, 90),
            Regrouping.ALWAYS,
            [(3, 24)],
        ),
        # 10 - 1 to 10 - 3, 11 - 2, 11 - 3 and 12 - 3 borrow
        (
            Operation.SUBTRACT,
            (range(10, 13), range(0, 4)),
            False,
            None,
            Regrouping.NEVER,
            [(10, 0), (11, 0), (11, 1), (12, 0), (12, 1), (12, 2)],
        ),
        # -12 - (-3) is -(12 - 3), and -11 - (-3) and -11 - (-2) are -(11 - 3) and -(11 - 2)
        (
            Operation.SUBTRACT,
            (range(-12, -10), range(-3, 4)),
            True,
            None,
            Regrouping.ALWAYS,
            [(-12, -3), (-11, -3), (-11, -2)],
        ),
    ],
)
def test_every_position_draws_each_allowed_pair_once(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    regrouping: Regrouping,
    expected: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Drawing each position in turn gives every allowed pair once, x by x, and nothing else, so
    every allowed pair is equally likely.

    ``randrange`` returns 0, 1, 2 and so on, one per question, and records its stop, which must
    be the number of pairs each time. No wrong answers are requested.
    """
    stops = randrange_returns(monkeypatch, list(range(len(expected))))

    pairs = [
        generate_basic_operation_question(
            operation,
            ranges,
            negative_differences=negative_differences,
            answer_limit=answer_limit,
            regrouping=regrouping,
            wrong_answer_count=0,
        ).data.operands
        for _ in expected
    ]

    assert (pairs, stops) == (expected, [len(expected)] * len(expected))


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "regrouping", "message"),
    [
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            range(50, 61),
            Regrouping.MIXED,
            "No x and y meet the limits.",
        ),
        (
            Operation.SUBTRACT,
            (range(0, 3), range(5, 7)),
            False,
            None,
            Regrouping.MIXED,
            "No x and y meet the limits.",
        ),
        # products skip 101 to 109
        (
            Operation.MULTIPLY,
            (range(10, 12), range(10, 12)),
            False,
            range(101, 110),
            Regrouping.MIXED,
            "No x and y meet the limits.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(0, 1)),
            False,
            None,
            Regrouping.MIXED,
            "No x and y meet the limits.",
        ),
        # single digits never borrow
        (
            Operation.SUBTRACT,
            (range(0, 10), range(0, 10)),
            False,
            None,
            Regrouping.ALWAYS,
            "No x and y meet the limits.",
        ),
        # single-digit sums and products are written whole
        (
            Operation.ADD,
            (range(0, 10), range(0, 10)),
            False,
            None,
            Regrouping.ALWAYS,
            "No x and y meet the limits.",
        ),
        (
            Operation.MULTIPLY,
            (range(0, 4), range(0, 4)),
            False,
            None,
            Regrouping.ALWAYS,
            "No x and y meet the limits.",
        ),
        # every one of 14 to 16 times 14 to 16 carries 4, 5 or 6 times 4 or more
        (
            Operation.MULTIPLY,
            (range(14, 17), range(14, 17)),
            False,
            None,
            Regrouping.NEVER,
            "No x and y meet the limits.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(1, 11)),
            False,
            None,
            Regrouping.NEVER,
            "Only addition, subtraction and multiplication can need regrouping.",
        ),
    ],
)
def test_basic_operation_question_errors(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    regrouping: Regrouping,
    message: str,
) -> None:
    """
    A question with no x and y its settings allow, or that judges regrouping in division,
    raises ``ValueError`` saying so.
    """
    with pytest.raises(ValueError) as error:
        generate_basic_operation_question(
            operation,
            ranges,
            negative_differences=negative_differences,
            answer_limit=answer_limit,
            regrouping=regrouping,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operation", "positions", "drawn", "expected"),
    [
        # 1 to 9 and 10 to 99 differ, so x and y swap when random is below 0.5
        (Operation.MULTIPLY, [0], [0.4], [(10, 1)]),
        (Operation.MULTIPLY, [0], [0.6], [(1, 10)]),
        (Operation.ADD, [0], [0.4], [(10, 1)]),
        (Operation.ADD, [0], [0.6], [(1, 10)]),
        # 1 x 10 swapped back is a repeat of 10 x 1
        (Operation.MULTIPLY, [0, 0, 1], [0.4, 0.6, 0.6], [(10, 1), (1, 11)]),
    ],
)
def test_mixed_order_swaps_x_and_y_half_the_time(
    operation: Operation,
    positions: list[int],
    drawn: list[float],
    expected: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With ``mixed_order``, a pair from different ranges is swapped when ``random`` is below 0.5.

    - ``randrange`` returns the scripted ``positions``, with x from 1 to 9 and y from 10 to 99.
    - ``random`` returns ``drawn`` in turn; one left over or too few fails the test.

    No wrong answers are requested.
    """
    randrange_returns(monkeypatch, positions)
    random_returns(monkeypatch, drawn)

    questions = generate_basic_operation_questions(
        len(expected),
        [operation],
        {operation: (range(1, 10), range(10, 100))},
        mixed_order=[operation],
        wrong_answer_count=0,
    )

    assert [question.data.operands for question in questions] == expected


def test_mixed_order_draws_nothing_when_x_and_y_match(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With ``mixed_order`` and the same range for x and y, nothing is swapped and ``random`` is
    not called: its fake has no values, so a call fails the test. ``randrange`` returns 37.
    """
    randrange_returns(monkeypatch, [37])
    random_returns(monkeypatch, [])

    questions = generate_basic_operation_questions(
        1,
        [Operation.ADD],
        {Operation.ADD: (range(0, 11), range(0, 11))},
        mixed_order=[Operation.ADD],
        wrong_answer_count=0,
    )

    assert [question.data.operands for question in questions] == [(3, 4)]


@pytest.mark.parametrize(
    ("operation", "positions", "divisors", "quotients", "expected"),
    [
        # 121 pairs of 0 to 10
        (Operation.ADD, [37], [], [], ([121], [], [])),
        # 66 pairs with x ≥ y
        (Operation.SUBTRACT, [31], [], [], ([66], [], [])),
        (Operation.MULTIPLY, [73], [], [], ([121], [], [])),
        # divisors 1 to 10, and quotients keeping the dividend within 0 to 100
        (Operation.DIVIDE, [], [4], [7], ([], [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]], [(0, 25)])),
    ],
)
def test_the_default_ranges(
    operation: Operation,
    positions: list[int],
    divisors: list[int],
    quotients: list[int],
    expected: tuple[list[int], list[list[int]], list[tuple[int, int]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With no ranges given, x and y are 0 to 10, and for division, dividends 0 to 100 and divisors
    1 to 10.

    - ``randrange`` returns ``positions`` and records each stop: the number of pairs.
    - ``choice`` returns ``divisors`` and records the divisors offered.
    - ``randint`` returns ``quotients`` and records each call's bounds.
    """
    stops = randrange_returns(monkeypatch, positions)
    offered = choice_returns(monkeypatch, divisors)
    bounds = randint_returns(monkeypatch, quotients)

    generate_basic_operation_questions(1, [operation], wrong_answer_count=0)

    assert (stops, offered, bounds) == expected


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "mixed", "count"),
    [
        (Operation.ADD, (range(0, 11), range(0, 11)), False, None, False, 10),
        (Operation.SUBTRACT, (range(0, 11), range(0, 11)), False, None, False, 10),
        (Operation.MULTIPLY, (range(0, 11), range(0, 11)), False, None, False, 10),
        # every possible pair, in either order, used once
        (Operation.ADD, (range(0, 6), range(0, 6)), False, None, False, 21),
        (Operation.SUBTRACT, (range(0, 6), range(0, 6)), False, None, False, 21),
        (Operation.MULTIPLY, (range(0, 6), range(0, 6)), False, None, False, 21),
        (Operation.MULTIPLY, (range(3, 4), range(3, 4)), False, None, False, 1),
        # every division fact with a dividend up to 10
        (Operation.DIVIDE, (range(0, 11), range(1, 11)), False, None, False, 37),
        # every one with a divisor of at least 2 and a dividend up to 20
        (Operation.DIVIDE, (range(0, 21), range(2, 11)), False, None, False, 45),
        # every pair of -2 to 2, in either order: 3 - (-1) and -1 - 3 differ
        (Operation.SUBTRACT, (range(-2, 3), range(-2, 3)), True, None, False, 25),
        (Operation.ADD, (range(-2, 3), range(-2, 3)), False, None, False, 15),
        # mixed order: 1 x 3 and 3 x 1 are the same question
        (Operation.MULTIPLY, (range(1, 3), range(3, 5)), False, None, True, 4),
        # every pair of 1 to 12 with a product up to 100
        (Operation.MULTIPLY, (range(1, 13), range(1, 13)), False, range(0, 101), False, 72),
    ],
)
def test_random_questions_have_no_repeats_even_when_flipped(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    mixed: bool,
    count: int,
) -> None:
    """
    A sheet of the requested size is always produced, with no question repeated: for addition
    and multiplication, not even in the other order.

    This uses real random draws, including sheets that need every possible pair and so finish
    only once the last unused pair is drawn.
    """
    questions = generate_basic_operation_questions(
        count,
        [operation],
        {operation: ranges},
        mixed_order=[operation] if mixed else [],
        negative_differences=negative_differences,
        answer_limits={} if answer_limit is None else {operation: answer_limit},
    )
    pairs = [
        tuple(sorted(question.data.operands))
        if operation in (Operation.ADD, Operation.MULTIPLY)
        else question.data.operands
        for question in questions
    ]
    assert len(questions) == count
    assert len(set(pairs)) == count


@pytest.mark.parametrize(
    (
        "operation",
        "ranges",
        "negative_differences",
        "answer_limit",
        "distinct_answers",
        "count",
        "message",
    ),
    [
        # 3 numbers make only 6 different pairs
        (
            Operation.MULTIPLY,
            (range(1, 4), range(1, 4)),
            False,
            None,
            False,
            7,
            "Cannot make 7 different questions: only 6 possible.",
        ),
        (
            Operation.MULTIPLY,
            (range(0, 6), range(0, 6)),
            False,
            None,
            False,
            22,
            "Cannot make 22 different questions: only 21 possible.",
        ),
        (
            Operation.MULTIPLY,
            (range(3, 4), range(3, 4)),
            False,
            None,
            False,
            2,
            "Cannot make 2 different questions: only 1 possible.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(1, 11)),
            False,
            None,
            False,
            38,
            "Cannot make 38 different questions: only 37 possible.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(1, 3)),
            False,
            None,
            False,
            18,
            "Cannot make 18 different questions: only 17 possible.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 2), range(1, 2)),
            False,
            None,
            False,
            3,
            "Cannot make 3 different questions: only 2 possible.",
        ),
        # no number is in both ranges, so no pair is the reverse of another: 9 x 90
        (
            Operation.ADD,
            (range(1, 10), range(10, 100)),
            False,
            None,
            False,
            811,
            "Cannot make 811 different questions: only 810 possible.",
        ),
        # 16 pairs, but 2 + 3 and 3 + 2 are one question
        (
            Operation.ADD,
            (range(0, 4), range(2, 6)),
            False,
            None,
            False,
            16,
            "Cannot make 16 different questions: only 15 possible.",
        ),
        (
            Operation.SUBTRACT,
            (range(0, 3), range(0, 3)),
            True,
            None,
            False,
            10,
            "Cannot make 10 different questions: only 9 possible.",
        ),
        (
            Operation.SUBTRACT,
            (range(0, 3), range(0, 3)),
            False,
            None,
            False,
            7,
            "Cannot make 7 different questions: only 6 possible.",
        ),
        # every y is larger than every x
        (
            Operation.SUBTRACT,
            (range(0, 3), range(5, 7)),
            False,
            None,
            False,
            1,
            "Cannot make 1 different questions: only 0 possible.",
        ),
        # products skip 101 to 109
        (
            Operation.MULTIPLY,
            (range(10, 12), range(10, 12)),
            False,
            range(101, 110),
            False,
            1,
            "Cannot make 1 different questions: only 0 possible.",
        ),
        # sums of 5 to 8: 3 + 4 + 4 + 5 pairs
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            range(5, 9),
            False,
            17,
            "Cannot make 17 different questions: only 16 possible.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(0, 1)),
            False,
            None,
            False,
            1,
            "Cannot make 1 different questions: only 0 possible.",
        ),
        # distinct answers: 11 sums
        (
            Operation.ADD,
            (range(0, 6), range(0, 6)),
            False,
            None,
            True,
            12,
            "Cannot make 12 questions with different answers: only 11 possible.",
        ),
        # 11 differences
        (
            Operation.SUBTRACT,
            (range(0, 11), range(0, 11)),
            False,
            None,
            True,
            12,
            "Cannot make 12 questions with different answers: only 11 possible.",
        ),
        # 15 products
        (
            Operation.MULTIPLY,
            (range(0, 6), range(0, 6)),
            False,
            None,
            True,
            16,
            "Cannot make 16 questions with different answers: only 15 possible.",
        ),
        # 0 1 2 3 4 6 9
        (
            Operation.MULTIPLY,
            (range(0, 4), range(0, 4)),
            False,
            None,
            True,
            8,
            "Cannot make 8 questions with different answers: only 7 possible.",
        ),
        (
            Operation.DIVIDE,
            (range(0, 11), range(1, 11)),
            False,
            None,
            True,
            12,
            "Cannot make 12 questions with different answers: only 11 possible.",
        ),
        # the sums 5 to 8
        (
            Operation.ADD,
            (range(0, 11), range(0, 11)),
            False,
            range(5, 9),
            True,
            5,
            "Cannot make 5 questions with different answers: only 4 possible.",
        ),
        # the differences -6 to 6
        (
            Operation.SUBTRACT,
            (range(-3, 4), range(-3, 4)),
            True,
            None,
            True,
            14,
            "Cannot make 14 questions with different answers: only 13 possible.",
        ),
    ],
)
def test_basic_operation_sheet_errors(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    distinct_answers: bool,
    count: int,
    message: str,
) -> None:
    """
    Requesting more questions than the settings allow raises ``ValueError`` saying how many.

    Without that check, generation would loop forever looking for a pair or an answer that does
    not exist. The cases request one more than are possible, or two from a range with one pair.
    """
    with pytest.raises(ValueError) as error:
        generate_basic_operation_questions(
            count,
            [operation],
            {operation: ranges},
            negative_differences=negative_differences,
            answer_limits={} if answer_limit is None else {operation: answer_limit},
            distinct_answers=distinct_answers,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operation", "positions", "expected", "stops"),
    [
        # 2 + 5 is skipped: its answer 7 is already used by 3 + 4
        (
            Operation.ADD,
            [37, 27, 13],
            [
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
            ],
            [121, 121, 121],
        ),
        # 9 - 5 is skipped: its answer 4 is already used by 7 - 3
        (
            Operation.SUBTRACT,
            [31, 50, 38],
            [
                BasicOperationQuestionData(Operation.SUBTRACT, (7, 3), 4),
                BasicOperationQuestionData(Operation.SUBTRACT, (8, 2), 6),
            ],
            [66, 66, 66],
        ),
        # 3 x 4 is skipped: its answer 12 is already used by 2 x 6
        (
            Operation.MULTIPLY,
            [28, 37, 16],
            [
                BasicOperationQuestionData(Operation.MULTIPLY, (2, 6), 12),
                BasicOperationQuestionData(Operation.MULTIPLY, (1, 5), 5),
            ],
            [121, 121, 121],
        ),
        # a repeated pair is still skipped, even in the other order
        (
            Operation.ADD,
            [37, 47, 13],
            [
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
            ],
            [121, 121, 121],
        ),
    ],
)
def test_distinct_answers_from_scripted_draws(
    operation: Operation,
    positions: list[int],
    expected: list[BasicOperationQuestionData],
    stops: list[int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With ``distinct_answers``, a pair whose answer is already used is redrawn.

    - ``randrange`` returns the scripted ``positions``, each a pair's number among those of 0
      to 10, and records each stop, the number of pairs.

    No wrong answers are requested, so only operands are drawn, and every position must be used.
    """
    asked = randrange_returns(monkeypatch, positions)

    questions = generate_basic_operation_questions(
        len(expected),
        [operation],
        {operation: (range(0, 11), range(0, 11))},
        wrong_answer_count=0,
        distinct_answers=True,
    )

    assert ([question.data for question in questions], asked) == (expected, stops)


@pytest.mark.parametrize(
    ("operations", "ranges", "negative_differences", "answer_limits", "count"),
    [
        # the sums 0 to 10, each once
        ([Operation.ADD], {Operation.ADD: (range(0, 6), range(0, 6))}, False, {}, 11),
        # the differences 0 to 10
        ([Operation.SUBTRACT], {Operation.SUBTRACT: (range(0, 11), range(0, 11))}, False, {}, 11),
        # 0 1 2 3 4 5 6 8 9 10 12 15 16 20 25
        ([Operation.MULTIPLY], {Operation.MULTIPLY: (range(0, 6), range(0, 6))}, False, {}, 15),
        ([Operation.ADD], {Operation.ADD: (range(0, 11), range(0, 11))}, False, {}, 12),
        # the quotients 0 to 10
        ([Operation.DIVIDE], {Operation.DIVIDE: (range(0, 11), range(1, 11))}, False, {}, 11),
        # 0 to 11, where 6 to 11 come only from dividing by 1
        ([Operation.DIVIDE], {Operation.DIVIDE: (range(0, 12), range(1, 12))}, False, {}, 12),
        # the differences -6 to 6
        ([Operation.SUBTRACT], {Operation.SUBTRACT: (range(-3, 4), range(-3, 4))}, True, {}, 13),
        # the sums 5 to 8
        (
            [Operation.ADD],
            {Operation.ADD: (range(0, 11), range(0, 11))},
            False,
            {Operation.ADD: range(5, 9)},
            4,
        ),
        # every answer from 0 to 10, 5 of them differences up to 5
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 6), range(0, 6)),
                Operation.SUBTRACT: (range(0, 6), range(0, 6)),
            },
            False,
            {},
            11,
        ),
        # every answer from 0 to 4
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 3), range(0, 3)),
                Operation.SUBTRACT: (range(0, 3), range(0, 3)),
                Operation.MULTIPLY: (range(0, 3), range(0, 3)),
            },
            False,
            {},
            5,
        ),
        # 3 each: subtraction and division have only 11 answers, too few for 12 drawn at random
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
                Operation.DIVIDE: (range(0, 11), range(1, 11)),
            },
            False,
            {},
            12,
        ),
    ],
)
def test_random_questions_have_distinct_answers(
    operations: list[Operation],
    ranges: dict[Operation, tuple[range, range]],
    negative_differences: bool,
    answer_limits: dict[Operation, range],
    count: int,
) -> None:
    """A sheet is produced even when it needs every possible answer, with no answer repeated."""
    questions = generate_basic_operation_questions(
        count,
        operations,
        ranges,
        negative_differences=negative_differences,
        answer_limits=answer_limits,
        wrong_answer_count=0,
        distinct_answers=True,
    )
    answers = [question.data.answer for question in questions]
    assert len(answers) == count
    assert len(set(answers)) == count


@pytest.mark.parametrize(
    ("operations", "ranges", "picks", "positions", "divisors", "quotients", "expected", "asked"),
    [
        # 3 + 4 and 4 - 3 share a pair, but not an operation, so both are kept
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
            },
            [Operation.ADD, Operation.SUBTRACT],
            [37, 13],
            [],
            [],
            [
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                BasicOperationQuestionData(Operation.SUBTRACT, (4, 3), 1),
            ],
            ([121, 66], [], []),
        ),
        # addition's x and y are 0 to 10, and division's dividend 0 to 20: a divisor of 1 to 5,
        # then a quotient keeping the dividend within 20
        (
            [Operation.ADD, Operation.DIVIDE],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.DIVIDE: (range(0, 21), range(1, 6)),
            },
            [Operation.ADD, Operation.DIVIDE],
            [37],
            [4],
            [5],
            [
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                BasicOperationQuestionData(Operation.DIVIDE, (20, 4), 5),
            ],
            ([121], [[1, 2, 3, 4, 5]], [(0, 5)]),
        ),
    ],
)
def test_mixed_questions_from_scripted_draws(
    operations: list[Operation],
    ranges: dict[Operation, tuple[range, range]],
    picks: list[Operation],
    positions: list[int],
    divisors: list[int],
    quotients: list[int],
    expected: list[BasicOperationQuestionData],
    asked: tuple[list[int], list[list[int]], list[tuple[int, int]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each question's operation is drawn from those given, and its operands are drawn for it from
    that operation's ranges.

    - ``choices`` returns ``picks``, the operation for each question.
    - ``randrange`` returns ``positions`` and records each stop, the number of pairs.
    - ``choice`` returns ``divisors`` and records the divisors offered.
    - ``randint`` returns ``quotients`` and records each call's bounds.

    No wrong answers are requested, so only operands are drawn.
    """
    choices_returns(monkeypatch, picks)
    stops = randrange_returns(monkeypatch, positions)
    offered = choice_returns(monkeypatch, divisors)
    bounds = randint_returns(monkeypatch, quotients)

    questions = generate_basic_operation_questions(
        len(expected), operations, ranges, wrong_answer_count=0
    )

    assert [question.data for question in questions] == expected
    assert (stops, offered, bounds) == asked


@pytest.mark.parametrize(
    ("operations", "ranges", "answer_limits", "positions", "expected", "stops"),
    [
        # 10 - 3 is redrawn: 3 + 4 already has its answer, 7
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
            },
            {},
            [37, 58, 48],
            [
                BasicOperationQuestionData(Operation.SUBTRACT, (9, 3), 6),
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
            ],
            [121, 66, 66],
        ),
        # subtraction of 0 and 1 has 2 answers to addition's 3, so it is generated first, and
        # addition takes the extra question
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 2), range(0, 2)),
                Operation.SUBTRACT: (range(0, 2), range(0, 2)),
            },
            {},
            [1, 3, 0],
            [
                BasicOperationQuestionData(Operation.ADD, (0, 0), 0),
                BasicOperationQuestionData(Operation.ADD, (1, 1), 2),
                BasicOperationQuestionData(Operation.SUBTRACT, (1, 0), 1),
            ],
            [3, 4, 4],
        ),
        # all three have the 4 answers needed, a tie, so they keep the sampled order, and the
        # extra question goes to the last, multiplication
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
            },
            {},
            [37, 50, 25, 56],
            [
                BasicOperationQuestionData(Operation.MULTIPLY, (5, 1), 5),
                BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                BasicOperationQuestionData(Operation.SUBTRACT, (9, 5), 4),
                BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
            ],
            [121, 66, 121, 121],
        ),
        # sums of 5 and 6 are only 2 answers, so addition goes first; 2 x 3 is redrawn, as
        # 6 + 0 has its answer
        (
            [Operation.ADD, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
            },
            {Operation.ADD: range(5, 7)},
            [12, 25, 56, 120],
            [
                BasicOperationQuestionData(Operation.MULTIPLY, (10, 10), 100),
                BasicOperationQuestionData(Operation.MULTIPLY, (5, 1), 5),
                BasicOperationQuestionData(Operation.ADD, (6, 0), 6),
            ],
            [13, 121, 121, 121],
        ),
    ],
)
def test_dealt_questions_from_scripted_draws(
    operations: list[Operation],
    ranges: dict[Operation, tuple[range, range]],
    answer_limits: dict[Operation, range],
    positions: list[int],
    expected: list[BasicOperationQuestionData],
    stops: list[int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With ``distinct_answers``, the operations are dealt out evenly instead of drawn.

    They are generated from fewest possible answers to most, then the sheet is shuffled.

    - ``sample`` keeps the operations' order, which decides between equal counts.
    - ``shuffle`` reverses the sheet.
    - ``randrange`` returns the scripted ``positions`` and records each stop, the number of
      pairs; every position must be used.

    No wrong answers are requested, so only operands are drawn.
    """
    asked = randrange_returns(monkeypatch, positions)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_basic_operation_questions(
        len(expected),
        operations,
        ranges,
        answer_limits=answer_limits,
        wrong_answer_count=0,
        distinct_answers=True,
    )

    assert ([question.data for question in questions], asked) == (expected, stops)


@pytest.mark.parametrize(
    (
        "operations",
        "ranges",
        "negative_differences",
        "answer_limits",
        "distinct_answers",
        "up_to",
        "expected",
    ),
    [
        # every pair of 0 to 10, as in count_possible_questions
        ([Operation.ADD], {Operation.ADD: (range(0, 11), range(0, 11))}, False, {}, False, 100, 66),
        # the fewer of addition's 66 and the 8 division facts with dividends and divisors up to 3
        (
            [Operation.ADD, Operation.DIVIDE],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.DIVIDE: (range(0, 4), range(1, 4)),
            },
            False,
            {},
            False,
            100,
            8,
        ),
        # dealt 5 and 6: subtraction has 6 answers (0 to 5), and addition 11 (0 to 10) for all
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 6), range(0, 6)),
                Operation.SUBTRACT: (range(0, 6), range(0, 6)),
            },
            False,
            {},
            True,
            100,
            11,
        ),
        # dealt 2 and 3: subtraction's 2 answers (0 and 1) allow no more, so division takes the
        # extra question
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            {
                Operation.SUBTRACT: (range(0, 2), range(0, 2)),
                Operation.DIVIDE: (range(0, 101), range(1, 11)),
            },
            False,
            {},
            True,
            100,
            5,
        ),
        # every answer from 0 to 4: subtraction has 3, multiplication 4 and addition 5
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 3), range(0, 3)),
                Operation.SUBTRACT: (range(0, 3), range(0, 3)),
                Operation.MULTIPLY: (range(0, 3), range(0, 3)),
            },
            False,
            {},
            True,
            100,
            5,
        ),
        # the defaults with tiles: 3 each, though subtraction has only 11 answers
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
                Operation.DIVIDE: (range(0, 101), range(1, 11)),
            },
            False,
            {},
            True,
            12,
            12,
        ),
        # capped
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.SUBTRACT: (range(0, 11), range(0, 11)),
            },
            False,
            {},
            False,
            4,
            4,
        ),
        # the differences -6 to 6
        (
            [Operation.SUBTRACT],
            {Operation.SUBTRACT: (range(-3, 4), range(-3, 4))},
            True,
            {},
            True,
            100,
            13,
        ),
        # without negative answers, only 0 to 6
        (
            [Operation.SUBTRACT],
            {Operation.SUBTRACT: (range(-3, 4), range(-3, 4))},
            False,
            {},
            True,
            100,
            7,
        ),
        # dealt 4 and 5: addition's sums of 5 to 8 are 4 answers
        (
            [Operation.ADD, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
            },
            False,
            {Operation.ADD: range(5, 9)},
            True,
            100,
            9,
        ),
        # the 16 pairs with sums of 5 to 8, fewer than multiplication's 66
        (
            [Operation.ADD, Operation.MULTIPLY],
            {
                Operation.ADD: (range(0, 11), range(0, 11)),
                Operation.MULTIPLY: (range(0, 11), range(0, 11)),
            },
            False,
            {Operation.ADD: range(5, 9)},
            False,
            100,
            16,
        ),
    ],
)
def test_count_possible_sheet_questions(
    operations: list[Operation],
    ranges: dict[Operation, tuple[range, range]],
    negative_differences: bool,
    answer_limits: dict[Operation, range],
    distinct_answers: bool,
    up_to: int,
    expected: int,
) -> None:
    """
    Without distinct answers, any one operation may be drawn for every question, so the count
    is the least of theirs. With them, it is the most questions that can be dealt out evenly.
    """
    possible = count_possible_sheet_questions(
        operations,
        ranges,
        negative_differences=negative_differences,
        answer_limits=answer_limits,
        distinct_answers=distinct_answers,
        up_to=up_to,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "up_to", "count"),
    [
        (Operation.ADD, (range(0, 3), range(0, 3)), False, None, 100, 5),  # 0 1 2 3 4
        (Operation.ADD, (range(3, 5), range(3, 5)), False, None, 100, 3),  # 6 7 8
        (Operation.SUBTRACT, (range(0, 4), range(0, 4)), False, None, 100, 4),  # 0 1 2 3
        (Operation.SUBTRACT, (range(5, 8), range(5, 8)), False, None, 100, 3),  # 0 1 2
        (Operation.MULTIPLY, (range(0, 4), range(0, 4)), False, None, 100, 7),  # 0 1 2 3 4 6 9
        (Operation.MULTIPLY, (range(2, 4), range(2, 4)), False, None, 100, 3),  # 4 6 9
        (Operation.ADD, (range(0, 3), range(0, 3)), False, None, 5, 5),  # exactly up_to
        (Operation.MULTIPLY, (range(0, 4), range(0, 4)), False, None, 7, 7),
        # more than up_to stops at up_to
        (Operation.ADD, (range(0, 3), range(0, 3)), False, None, 3, 3),
        (Operation.SUBTRACT, (range(0, 4), range(0, 4)), False, None, 3, 3),
        (Operation.MULTIPLY, (range(0, 4), range(0, 4)), False, None, 3, 3),
        (Operation.MULTIPLY, (range(0, 1000), range(0, 1000)), False, None, 12, 12),
        (Operation.DIVIDE, (range(0, 11), range(1, 11)), False, None, 100, 11),  # 0 to 10
        (Operation.DIVIDE, (range(0, 21), range(2, 11)), False, None, 100, 11),  # 0 to 10
        (Operation.DIVIDE, (range(0, 1000), range(1, 1000)), False, None, 12, 12),
        (Operation.ADD, (range(1, 10), range(10, 100)), False, None, 1000, 98),  # 11 to 108
        (Operation.SUBTRACT, (range(-3, 4), range(-3, 4)), True, None, 100, 13),  # -6 to 6
        # every y is larger than every x
        (Operation.SUBTRACT, (range(0, 3), range(5, 7)), False, None, 100, 0),
        # 10 - 6 down to 0, as 0 - 5 is left out
        (Operation.SUBTRACT, (range(0, 11), range(5, 7)), False, None, 100, 6),
        (Operation.ADD, (range(0, 11), range(0, 11)), False, range(5, 9), 100, 4),  # 5 to 8
        # no sum reaches 50
        (Operation.ADD, (range(0, 11), range(0, 11)), False, range(50, 61), 100, 0),
        # products skip 101 to 109
        (Operation.MULTIPLY, (range(10, 12), range(10, 12)), False, range(101, 110), 100, 0),
        (Operation.MULTIPLY, (range(1, 13), range(1, 13)), False, range(0, 101), 100, 53),
        # -9 -6 -4 -3 -2 -1 0 1 2 3 4 6 9
        (Operation.MULTIPLY, (range(-3, 4), range(-3, 4)), False, None, 100, 13),
        # -10 to 10, dividing by 1 or -1
        (Operation.DIVIDE, (range(-10, 11), range(-2, 3)), False, None, 100, 21),
        # -10 to 0, dividing by -1
        (Operation.DIVIDE, (range(0, 11), range(-2, 0)), False, None, 100, 11),
    ],
)
def test_count_possible_answers(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    up_to: int,
    count: int,
) -> None:
    possible = count_possible_answers(
        operation,
        ranges,
        negative_differences=negative_differences,
        answer_limit=answer_limit,
        up_to=up_to,
    )
    assert possible == count


@pytest.mark.parametrize(
    ("ranges", "divisors", "quotients", "offered", "bounds", "expected"),
    [
        # a divisor, then a quotient that keeps the dividend within 100
        (
            (range(0, 101), range(1, 11)),
            [4],
            [7],
            [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
            [(0, 25)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (28, 4), 7),
                    MultipleChoice((100, 99, 98, 7), frozenset({3})),
                )
            ],
        ),
        # a quotient of 0
        (
            (range(0, 101), range(1, 11)),
            [3],
            [0],
            [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
            [(0, 33)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (0, 3), 0),
                    MultipleChoice((100, 99, 98, 0), frozenset({3})),
                )
            ],
        ),
        (
            (range(0, 13), range(1, 13)),
            [12],
            [1],
            [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]],
            [(0, 1)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (12, 12), 1),
                    MultipleChoice((12, 11, 10, 1), frozenset({3})),
                )
            ],
        ),
        # 0 is never a divisor
        (
            (range(0, 11), range(0, 4)),
            [2],
            [5],
            [[1, 2, 3]],
            [(0, 5)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (10, 2), 5),
                    MultipleChoice((10, 9, 8, 5), frozenset({3})),
                )
            ],
        ),
        # dividends of 5 and 6 rule out divisors 4 and 7 to 10, whose quotients would not be
        # whole, and the answers are at least 1
        (
            (range(5, 7), range(1, 11)),
            [6],
            [1],
            [[1, 2, 3, 5, 6]],
            [(1, 1)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (6, 6), 1),
                    MultipleChoice((6, 5, 4, 1), frozenset({3})),
                )
            ],
        ),
        # a negative divisor: the quotient keeps the dividend within -60 to 60, and the
        # answer with its sign changed is one wrong answer
        (
            (range(-60, 61), range(-9, 10)),
            [-4],
            [3],
            [[-9, -8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8, 9]],
            [(-15, 15)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (-12, -4), 3),
                    MultipleChoice((60, 59, -3, 3), frozenset({3})),
                )
            ],
        ),
        # negative dividends only
        (
            (range(-20, 0), range(1, 6)),
            [5],
            [-3],
            [[1, 2, 3, 4, 5]],
            [(-4, -1)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (-15, 5), -3),
                    MultipleChoice((20, 19, 3, -3), frozenset({3})),
                )
            ],
        ),
        # a fact already used is drawn again
        (
            (range(0, 101), range(1, 11)),
            [4, 4, 2],
            [7, 7, 3],
            [
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            ],
            [(0, 25), (0, 25), (0, 50)],
            [
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (28, 4), 7),
                    MultipleChoice((100, 99, 98, 7), frozenset({3})),
                ),
                (
                    BasicOperationQuestionData(Operation.DIVIDE, (6, 2), 3),
                    MultipleChoice((100, 99, 98, 3), frozenset({3})),
                ),
            ],
        ),
    ],
)
def test_division_from_scripted_draws(
    ranges: tuple[range, range],
    divisors: list[int],
    quotients: list[int],
    offered: list[list[int]],
    bounds: list[tuple[int, int]],
    expected: list[Made],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A division sheet is determined by the divisors and quotients drawn and the ranges.

    - ``choice`` returns ``divisors`` and records the divisors offered.
    - ``randint`` returns ``quotients`` and records each call's bounds.
    - ``sample`` takes the top of the wrong-answer pool.
    - ``shuffle`` reverses the options, so the answer is last.
    """
    asked = choice_returns(monkeypatch, divisors)
    drawn_from = randint_returns(monkeypatch, quotients)
    sample_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_basic_operation_questions(
        len(expected), [Operation.DIVIDE], {Operation.DIVIDE: ranges}
    )

    assert (asked, drawn_from) == (offered, bounds)
    assert [(q.data, q.response) for q in questions] == expected


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "up_to", "count"),
    [
        # pairs of operands, ignoring their order
        (Operation.ADD, (range(0, 11), range(0, 11)), False, None, 100, 66),
        (Operation.SUBTRACT, (range(0, 6), range(0, 6)), False, None, 100, 21),
        (Operation.MULTIPLY, (range(1, 4), range(1, 4)), False, None, 100, 6),
        # more than up_to stops at up_to
        (Operation.MULTIPLY, (range(0, 11), range(0, 11)), False, None, 20, 20),
        # division facts: 11 dividing by 1 (the quotients 0 to 10), 6 by 2, 4 by 3, 3 each by 4
        # and 5, and 2 each by 6 to 10
        (Operation.DIVIDE, (range(0, 11), range(1, 11)), False, None, 100, 37),
        (Operation.DIVIDE, (range(0, 11), range(1, 3)), False, None, 100, 17),
        # the basic operations page's defaults
        (Operation.DIVIDE, (range(0, 101), range(1, 11)), False, None, 1000, 301),
        # 11 + 7 + 6 + 5 + 4 + 3 + 3 + 3 + 3, dividing by 2 to 10
        (Operation.DIVIDE, (range(0, 21), range(2, 11)), False, None, 100, 45),
        (Operation.DIVIDE, (range(0, 2), range(1, 2)), False, None, 100, 2),  # 0 ÷ 1 and 1 ÷ 1
        (Operation.DIVIDE, (range(0, 101), range(1, 11)), False, None, 20, 20),
        # no number is in both ranges, so no pair is the reverse of another
        (Operation.ADD, (range(1, 10), range(10, 100)), False, None, 1000, 810),
        # 16 pairs, but 2 + 3 and 3 + 2 are one question
        (Operation.ADD, (range(0, 4), range(2, 6)), False, None, 100, 15),
        (Operation.MULTIPLY, (range(1, 13), range(1, 13)), False, range(0, 101), 100, 72),
        # sums of 5 to 8: 3 + 4 + 4 + 5 pairs
        (Operation.ADD, (range(0, 11), range(0, 11)), False, range(5, 9), 100, 16),
        (Operation.SUBTRACT, (range(0, 3), range(0, 3)), True, None, 100, 9),
        (Operation.SUBTRACT, (range(-2, 3), range(-2, 3)), True, None, 100, 25),
        # every y is larger than every x
        (Operation.SUBTRACT, (range(0, 3), range(5, 7)), False, None, 100, 0),
        # 0 is never a divisor: 11 + 6 + 4
        (Operation.DIVIDE, (range(0, 11), range(0, 4)), False, None, 100, 21),
        # 13 each dividing by 1 and -1, and 7 each by 2 and -2
        (Operation.DIVIDE, (range(-6, 7), range(-2, 3)), False, None, 100, 40),
        # products skip 101 to 109
        (Operation.MULTIPLY, (range(10, 12), range(10, 12)), False, range(101, 110), 100, 0),
        # 20 pairs, less 0 x 1, 0 x 2 and 1 x 2 reversed
        (Operation.MULTIPLY, (range(-2, 3), range(0, 4)), False, None, 100, 17),
    ],
)
def test_count_possible_questions(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    up_to: int,
    count: int,
) -> None:
    possible = count_possible_questions(
        operation,
        ranges,
        negative_differences=negative_differences,
        answer_limit=answer_limit,
        up_to=up_to,
    )
    assert possible == count


@pytest.mark.parametrize(
    (
        "operation",
        "ranges",
        "negative_differences",
        "answer_limit",
        "regrouping",
        "up_to",
        "questions",
        "answers",
    ),
    [
        # 14 + 4, 14 + 5 and 15 + 4, sums 18 and 19
        (Operation.ADD, (range(14, 17), range(4, 7)), False, None, Regrouping.NEVER, 100, 3, 2),
        # 14 + 6, 15 + 5, 15 + 6, 16 + 4, 16 + 5 and 16 + 6, sums 20 to 22
        (
            Operation.ADD,
            (range(14, 17), range(4, 7)),
            False,
            None,
            Regrouping.ALWAYS,
            100,
            6,
            3,
        ),
        (Operation.ADD, (range(14, 17), range(4, 7)), False, None, Regrouping.ALWAYS, 2, 2, 2),
        # 15 + 4 and 16 + 3, both 19
        (
            Operation.ADD,
            (range(15, 18), range(3, 6)),
            False,
            range(19, 21),
            Regrouping.NEVER,
            100,
            2,
            1,
        ),
        # every single-digit sum is written whole: the 9 pairs of 5 to 7, 3 of them reversed
        # repeats, sums 10 to 14
        (Operation.ADD, (range(5, 8), range(5, 8)), False, None, Regrouping.NEVER, 100, 6, 5),
        # 21 x 3, 21 x 4, 22 x 3, 22 x 4 and 23 x 3: products 63, 84, 66, 88 and 69
        (
            Operation.MULTIPLY,
            (range(21, 24), range(3, 5)),
            False,
            None,
            Regrouping.NEVER,
            100,
            5,
            5,
        ),
        (
            Operation.MULTIPLY,
            (range(21, 24), range(3, 5)),
            False,
            None,
            Regrouping.NEVER,
            3,
            3,
            3,
        ),
        # only 23 x 4
        (
            Operation.MULTIPLY,
            (range(21, 24), range(3, 5)),
            False,
            None,
            Regrouping.ALWAYS,
            100,
            1,
            1,
        ),
        # the 9 pairs of 0 to 2, 3 of them reversed repeats; products 0, 1, 2 and 4
        (
            Operation.MULTIPLY,
            (range(0, 3), range(0, 3)),
            False,
            None,
            Regrouping.NEVER,
            100,
            6,
            4,
        ),
        # all 9 of 14 to 16 times 14 to 16 carry: 6 questions, 6 products
        (
            Operation.MULTIPLY,
            (range(14, 17), range(14, 17)),
            False,
            None,
            Regrouping.ALWAYS,
            100,
            6,
            6,
        ),
        (
            Operation.MULTIPLY,
            (range(14, 17), range(14, 17)),
            False,
            None,
            Regrouping.NEVER,
            100,
            0,
            0,
        ),
        # differences 10 to 12; 9 to 7
        (
            Operation.SUBTRACT,
            (range(10, 13), range(0, 4)),
            False,
            None,
            Regrouping.NEVER,
            100,
            6,
            3,
        ),
        (
            Operation.SUBTRACT,
            (range(10, 13), range(0, 4)),
            False,
            None,
            Regrouping.ALWAYS,
            100,
            6,
            3,
        ),
        # only 10 - 1; 9 has no y kept
        (
            Operation.SUBTRACT,
            (range(9, 12), range(0, 2)),
            False,
            None,
            Regrouping.ALWAYS,
            100,
            1,
            1,
        ),
        # -12 - (-3), -11 - (-3) and -11 - (-2): -9 and -8
        (
            Operation.SUBTRACT,
            (range(-12, -10), range(-3, 4)),
            True,
            None,
            Regrouping.ALWAYS,
            100,
            3,
            2,
        ),
    ],
)
def test_count_possible_questions_and_answers_keep_only_what_regrouping_allows(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    regrouping: Regrouping,
    up_to: int,
    questions: int,
    answers: int,
) -> None:
    """
    ``count_possible_questions`` and ``count_possible_answers`` count only the pairs, and their
    answers, that ``regrouping`` keeps, each capped at ``up_to``.
    """
    counts = (
        count_possible_questions(
            operation,
            ranges,
            negative_differences=negative_differences,
            answer_limit=answer_limit,
            regrouping=regrouping,
            up_to=up_to,
        ),
        count_possible_answers(
            operation,
            ranges,
            negative_differences=negative_differences,
            answer_limit=answer_limit,
            regrouping=regrouping,
            up_to=up_to,
        ),
    )
    assert counts == (questions, answers)


@pytest.mark.parametrize(
    ("operations", "ranges", "regrouping", "distinct_answers", "expected"),
    [
        # addition's 3 questions that don't carry, fewer than subtraction's 12
        (
            [Operation.ADD, Operation.SUBTRACT],
            {
                Operation.ADD: (range(14, 17), range(4, 7)),
                Operation.SUBTRACT: (range(10, 13), range(0, 4)),
            },
            {Operation.ADD: Regrouping.NEVER},
            False,
            3,
        ),
        # multiplication's 5 questions that don't carry
        (
            [Operation.MULTIPLY],
            {Operation.MULTIPLY: (range(21, 24), range(3, 5))},
            {Operation.MULTIPLY: Regrouping.NEVER},
            False,
            5,
        ),
        # an entry for an operation not on the sheet changes nothing: all 6 sums
        (
            [Operation.ADD],
            {Operation.ADD: (range(4, 7), range(4, 7))},
            {Operation.SUBTRACT: Regrouping.NEVER},
            False,
            6,
        ),
        # sums 20 to 22
        (
            [Operation.ADD],
            {Operation.ADD: (range(14, 17), range(4, 7))},
            {Operation.ADD: Regrouping.ALWAYS},
            True,
            3,
        ),
    ],
)
def test_count_possible_sheet_questions_keeps_each_operations_regrouping(
    operations: list[Operation],
    ranges: dict[Operation, tuple[range, range]],
    regrouping: dict[Operation, Regrouping],
    distinct_answers: bool,
    expected: int,
) -> None:
    """Each operation keeps the questions its entry in ``regrouping`` does, Mixed if none."""
    possible = count_possible_sheet_questions(
        operations, ranges, regrouping=regrouping, distinct_answers=distinct_answers, up_to=100
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operation", "ranges", "regrouping", "positions", "pairs", "expected"),
    [
        # positions 0 and 5 of 14 + 6, 15 + 5, 15 + 6, 16 + 4, 16 + 5 and 16 + 6
        (
            Operation.ADD,
            (range(14, 17), range(4, 7)),
            {Operation.ADD: Regrouping.ALWAYS},
            [0, 5],
            6,
            [(14, 6), (16, 6)],
        ),
        # positions 0 and 4 of 3 x 21, 3 x 22, 3 x 23, 4 x 21 and 4 x 22
        (
            Operation.MULTIPLY,
            (range(3, 5), range(21, 24)),
            {Operation.MULTIPLY: Regrouping.NEVER},
            [0, 4],
            5,
            [(3, 21), (4, 22)],
        ),
        # positions 1 and 5 of 10 - 0, 11 - 0, 11 - 1, 12 - 0, 12 - 1 and 12 - 2
        (
            Operation.SUBTRACT,
            (range(10, 13), range(0, 4)),
            {Operation.SUBTRACT: Regrouping.NEVER},
            [1, 5],
            6,
            [(11, 0), (12, 2)],
        ),
        # subtraction's entry leaves addition's 9 pairs
        (
            Operation.ADD,
            (range(4, 7), range(4, 7)),
            {Operation.SUBTRACT: Regrouping.NEVER},
            [0, 8],
            9,
            [(4, 4), (6, 6)],
        ),
    ],
)
def test_sheets_draw_only_the_pairs_each_operations_regrouping_keeps(
    operation: Operation,
    ranges: tuple[range, range],
    regrouping: dict[Operation, Regrouping],
    positions: list[int],
    pairs: int,
    expected: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    ``generate_basic_operation_questions`` passes each operation its own entry in
    ``regrouping``.

    - ``randrange`` returns the scripted ``positions`` and records its stops, which must be the
      ``pairs``, the number of pairs kept.
    - ``shuffle`` reverses its list, which leaves the questions in the order drawn.

    No wrong answers are requested.
    """
    stops = randrange_returns(monkeypatch, positions)
    reverse_shuffle(monkeypatch)

    questions = generate_basic_operation_questions(
        len(expected), [operation], {operation: ranges}, regrouping=regrouping, wrong_answer_count=0
    )

    assert ([q.data.operands for q in questions], stops) == (expected, [pairs] * len(expected))


@pytest.mark.parametrize(
    ("operation", "ranges", "negative_differences", "answer_limit", "expected"),
    [
        (Operation.ADD, (range(0, 11), range(0, 11)), False, None, (0, 20)),
        (Operation.ADD, (range(0, 11), range(0, 11)), False, range(5, 9), (5, 8)),
        # a limit holding no sum leaves the lowest above the highest
        (Operation.ADD, (range(0, 11), range(0, 11)), False, range(50, 61), (50, 20)),
        (Operation.MULTIPLY, (range(1, 13), range(1, 13)), False, range(0, 101), (1, 100)),
        (Operation.MULTIPLY, (range(-3, 4), range(0, 6)), False, None, (-15, 15)),
        (Operation.MULTIPLY, (range(-3, 0), range(2, 5)), False, None, (-12, -2)),
        (Operation.SUBTRACT, (range(0, 11), range(0, 11)), False, None, (0, 10)),
        (Operation.SUBTRACT, (range(0, 11), range(0, 11)), True, None, (-10, 10)),
        # no pair with x ≥ y leaves the lowest above the highest
        (Operation.SUBTRACT, (range(0, 3), range(5, 7)), False, None, (0, -3)),
        (Operation.DIVIDE, (range(0, 101), range(1, 11)), False, None, (0, 100)),
        (Operation.DIVIDE, (range(-60, 61), range(-9, 10)), False, None, (-60, 60)),
        # 6 ÷ 6 and 6 ÷ 1
        (Operation.DIVIDE, (range(5, 7), range(1, 11)), False, None, (1, 6)),
        # 0 is never a divisor
        (Operation.DIVIDE, (range(0, 11), range(0, 4)), False, None, (0, 10)),
    ],
)
def test_answer_bounds(
    operation: Operation,
    ranges: tuple[range, range],
    negative_differences: bool,
    answer_limit: range | None,
    expected: tuple[int, int],
) -> None:
    bounds = answer_bounds(
        operation, ranges, negative_differences=negative_differences, answer_limit=answer_limit
    )
    assert bounds == expected


@pytest.mark.parametrize(
    ("unknown", "distinct_answers", "ranges", "divisors", "quotients", "asked", "expected"),
    [
        # a divisor, then a quotient other than 0 that keeps the dividend within 100
        (
            Unknown.FIRST,
            False,
            (range(0, 101), range(1, 11)),
            [4],
            [6],
            ([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]], [(0, 24)]),
            [MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 4, 7, 28)],
        ),
        (
            Unknown.SECOND,
            False,
            (range(0, 101), range(1, 11)),
            [4],
            [6],
            ([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]], [(0, 24)]),
            [MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 28, 7, 4)],
        ),
        # □ ÷ 7 = 4 is from the family of □ ÷ 4 = 7, so it is drawn again; the sheet is reversed
        (
            Unknown.FIRST,
            False,
            (range(0, 101), range(1, 11)),
            [4, 7, 2],
            [6, 3, 2],
            (
                [
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                ],
                [(0, 24), (0, 13), (0, 49)],
            ),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 2, 3, 6),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 4, 7, 28),
            ],
        ),
        # mixed: the missing divisor is made first, then the missing dividend
        (
            None,
            False,
            (range(0, 101), range(1, 11)),
            [4, 3],
            [6, 4],
            (
                [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
                [(0, 24), (0, 32)],
            ),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 3, 5, 15),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 28, 7, 4),
            ],
        ),
        # with distinct answers, □ ÷ 2 = 14 is drawn again: its answer is 28, like □ ÷ 4 = 7
        (
            Unknown.FIRST,
            True,
            (range(0, 101), range(1, 11)),
            [4, 2, 3],
            [6, 13, 4],
            (
                [
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                ],
                [(0, 24), (0, 49), (0, 32)],
            ),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 3, 5, 15),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 4, 7, 28),
            ],
        ),
        # Every divisor from 1 to 10, which drawing one at a time could deadlock on. In order
        # from 1, each divisor takes its largest quotient whose family is still free; 10 finds
        # its only family, {1, 10}, held by 1, which moves on to 4. Nothing is drawn by choice
        # or randint.
        (
            Unknown.SECOND,
            True,
            (range(0, 11), range(1, 11)),
            [],
            [],
            ([], []),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 10, 1, 10),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 9, 1, 9),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 8, 1, 8),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 7, 1, 7),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 6, 1, 6),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 5, 1, 5),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 8, 2, 4),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 9, 3, 3),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 10, 5, 2),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 4, 4, 1),
            ],
        ),
        # mixed with distinct answers: the missing divisor 1 (100 ÷ □ = 100) rules out the
        # answer 1, so □ ÷ 1 = 1 is drawn again
        (
            None,
            True,
            (range(0, 101), range(1, 11)),
            [1, 4],
            [0, 6],
            (
                [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
                [(0, 99), (0, 24)],
            ),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 4, 7, 28),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 100, 100, 1),
            ],
        ),
        # negatives: a quotient of -3 stays -3, and 0 drawn becomes 1, as 0 is skipped
        (
            Unknown.FIRST,
            False,
            (range(-60, 61), range(-9, 10)),
            [-4, 3],
            [-3, 0],
            (
                [
                    [-9, -8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                    [-9, -8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                ],
                [(-15, 14), (-20, 19)],
            ),
            [
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, 3, 1, 3),
                MissingNumberQuestionData(Operation.DIVIDE, Unknown.FIRST, -4, -3, 12),
            ],
        ),
        # dividends from 5 leave quotients of 3 to 10 dividing by 2, none of them 0
        (
            Unknown.SECOND,
            False,
            (range(5, 21), range(2, 3)),
            [2],
            [4],
            ([[2]], [(3, 10)]),
            [MissingNumberQuestionData(Operation.DIVIDE, Unknown.SECOND, 8, 4, 2)],
        ),
    ],
)
def test_missing_number_questions_from_scripted_draws(
    unknown: Unknown | None,
    distinct_answers: bool,
    ranges: tuple[range, range],
    divisors: list[int],
    quotients: list[int],
    asked: tuple[list[list[int]], list[tuple[int, int]]],
    expected: list[MissingNumberQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A missing-number sheet is determined by the facts drawn, the ranges and the missing number.

    - ``choice`` returns ``divisors`` and records the divisors offered.
    - ``randint`` returns ``quotients`` and records each call's bounds; a quotient range holding
      0 is drawn one shorter, with 0 and up moved one higher.
    - ``sample`` takes the divisors in order and ``shuffle`` reverses: missing divisors with
      distinct answers are matched together, each divisor trying its quotients from the
      largest, and the finished sheet is reversed.
    """
    offered = choice_returns(monkeypatch, divisors)
    bounds = randint_returns(monkeypatch, quotients)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_missing_number_questions(
        len(expected), Operation.DIVIDE, unknown, ranges, distinct_answers=distinct_answers
    )

    assert [question.data for question in questions] == expected
    assert (offered, bounds) == asked


@pytest.mark.parametrize(
    ("unknown", "distinct_answers", "ranges", "count"),
    [
        # every divisor: drawing one at a time deadlocked on about a third of these sheets
        (Unknown.SECOND, True, (range(0, 11), range(1, 11)), 10),
        (Unknown.SECOND, True, (range(0, 13), range(1, 13)), 12),
        (Unknown.SECOND, True, (range(0, 21), range(1, 11)), 10),
        (Unknown.SECOND, True, (range(0, 101), range(1, 11)), 10),
        (Unknown.SECOND, True, (range(-10, 11), range(-10, 11)), 20),
        (Unknown.FIRST, True, (range(0, 11), range(1, 11)), 10),  # every dividend from 1 to 10
        # 3 missing divisors and 4 missing dividends
        (None, True, (range(0, 11), range(1, 11)), 7),
        # every fact family
        (Unknown.SECOND, False, (range(0, 11), range(1, 11)), 15),
        (Unknown.FIRST, False, (range(0, 11), range(1, 11)), 15),
        (None, False, (range(0, 11), range(1, 11)), 15),
    ],
)
def test_missing_number_sheets_can_always_be_finished(
    unknown: Unknown | None,
    distinct_answers: bool,
    ranges: tuple[range, range],
    count: int,
) -> None:
    """
    A sheet needing every question its settings allow always completes, with no family repeated.

    Each sheet is generated 50 times with real random draws. Before missing divisors with
    distinct answers were generated together, the first row's sheets deadlocked about a third
    of the time.
    """
    sheets = [
        generate_missing_number_questions(
            count, Operation.DIVIDE, unknown, ranges, distinct_answers=distinct_answers
        )
        for _ in range(50)
    ]
    families = [
        {
            frozenset(
                (
                    q.data.known if q.data.unknown is Unknown.FIRST else q.data.answer,
                    q.data.result,
                )
            )
            for q in sheet
        }
        for sheet in sheets
    ]

    assert [len(sheet) for sheet in sheets] == [count] * 50
    assert [len(family) for family in families] == [count] * 50


@pytest.mark.parametrize(
    ("unknown", "distinct_answers", "ranges", "up_to", "count"),
    [
        # the fact families, whichever number is missing
        (Unknown.FIRST, False, (range(0, 11), range(1, 11)), 100, 15),
        (Unknown.SECOND, False, (range(0, 11), range(1, 11)), 100, 15),
        (None, False, (range(0, 11), range(1, 11)), 100, 15),
        (Unknown.SECOND, False, (range(0, 2), range(1, 2)), 100, 1),  # 1 ÷ 1 only
        # more than up_to stops at up_to
        (Unknown.SECOND, False, (range(0, 101), range(1, 11)), 12, 12),
        # with distinct answers: the divisors, or the dividends
        (Unknown.SECOND, True, (range(0, 11), range(1, 11)), 100, 10),
        (Unknown.SECOND, True, (range(0, 101), range(1, 4)), 100, 3),
        (Unknown.FIRST, True, (range(0, 11), range(1, 11)), 100, 10),
        # mixed: 3 missing divisors can use up 6 of the 10 dividends, which leaves 4
        (None, True, (range(0, 11), range(1, 11)), 100, 7),
        # mixed with only 2 divisors: 2 missing divisors and 3 missing dividends
        (None, True, (range(0, 101), range(1, 3)), 100, 5),
        # 11 and 12 have no quotient but 0 with dividends up to 10
        (Unknown.SECOND, True, (range(0, 11), range(1, 13)), 100, 10),
        # 0 is never a divisor: 10 families dividing by 1, then {2, 2} to {2, 5} and {3, 3}
        (Unknown.FIRST, False, (range(0, 11), range(0, 4)), 100, 15),
        # the dividends -6 to 6 but 0
        (Unknown.FIRST, True, (range(-6, 7), range(-2, 3)), 100, 12),
        # the divisors -2, -1, 1 and 2
        (Unknown.SECOND, True, (range(-6, 7), range(-2, 3)), 100, 4),
        (Unknown.FIRST, False, (range(-6, 7), range(-2, 3)), 100, 30),
    ],
)
def test_count_possible_missing_number_questions(
    unknown: Unknown | None,
    distinct_answers: bool,
    ranges: tuple[range, range],
    up_to: int,
    count: int,
) -> None:
    possible = count_possible_missing_number_questions(
        Operation.DIVIDE, unknown, ranges, distinct_answers=distinct_answers, up_to=up_to
    )
    assert possible == count


@pytest.mark.parametrize(
    ("operation", "unknown", "distinct_answers", "ranges", "count", "exception", "message"),
    [
        # one equation more than dividends and divisors up to 10 allow
        (
            Operation.DIVIDE,
            Unknown.SECOND,
            True,
            (range(0, 11), range(1, 11)),
            11,
            ValueError,
            "Cannot make 11 questions with different answers: only 10 possible.",
        ),
        (
            Operation.DIVIDE,
            None,
            True,
            (range(0, 11), range(1, 11)),
            8,
            ValueError,
            "Cannot make 8 questions with different answers: only 7 possible.",
        ),
        (
            Operation.DIVIDE,
            Unknown.FIRST,
            False,
            (range(0, 11), range(1, 11)),
            16,
            ValueError,
            "Cannot make 16 different questions: only 15 possible.",
        ),
        # a dividend of 0 has only the quotient 0, which a missing number never has
        (
            Operation.DIVIDE,
            Unknown.FIRST,
            False,
            (range(0, 1), range(1, 11)),
            1,
            ValueError,
            "Cannot make 1 different questions: only 0 possible.",
        ),
        # an operation other than division
        (
            Operation.ADD,
            Unknown.FIRST,
            False,
            (range(0, 11), range(1, 11)),
            1,
            NotImplementedError,
            "Missing numbers are built for division only.",
        ),
        (
            Operation.SUBTRACT,
            Unknown.FIRST,
            False,
            (range(0, 11), range(1, 11)),
            1,
            NotImplementedError,
            "Missing numbers are built for division only.",
        ),
        (
            Operation.MULTIPLY,
            Unknown.FIRST,
            False,
            (range(0, 11), range(1, 11)),
            1,
            NotImplementedError,
            "Missing numbers are built for division only.",
        ),
    ],
)
def test_missing_number_sheet_errors(
    operation: Operation,
    unknown: Unknown | None,
    distinct_answers: bool,
    ranges: tuple[range, range],
    count: int,
    exception: type[Exception],
    message: str,
) -> None:
    """
    A missing-number sheet the settings cannot produce raises an error naming the reason.

    Missing numbers are built only for division, and any other operation raises
    ``NotImplementedError`` before the count is checked.
    """
    with pytest.raises(exception) as error:
        generate_missing_number_questions(
            count, operation, unknown, ranges, distinct_answers=distinct_answers
        )
    assert str(error.value) == message


GROUPS = (2, 6)  # a multiplication or division word problem's number of groups
GROUP_SIZES = (2, 20)  # and the size of each group


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "picks",
        "distinct_answers",
        "largest_number",
        "largest_operand",
        "largest_groups",
        "largest_size",
        "drawn",
        "bounds",
        "expected",
    ),
    [
        # one addition, with the default limits: operands from 1 to 999
        (
            1,
            [Operation.ADD],
            [Operation.ADD],
            False,
            999,
            999,
            6,
            20,
            [1, 99],
            [(1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (1, 99),
                    100,
                    "A basket held 1 card. Maria added 99 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # The default 4. 305 - 305 is redrawn, as its difference is 0, and 300 and 645 are
        # swapped. 600 + 950 is redrawn, as its sum is over 999.
        (
            4,
            [Operation.ADD, Operation.SUBTRACT],
            [Operation.SUBTRACT, Operation.SUBTRACT, Operation.ADD, Operation.ADD],
            False,
            999,
            999,
            6,
            20,
            [305, 305, 300, 645, 512, 48, 600, 950, 47, 925, 99, 99],
            [
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
                (1, 999),
            ],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (645, 300),
                    345,
                    "Maria needs 645 cards in all and has 300 so far. "
                    "How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (512, 48),
                    464,
                    "Maria had 512 points and lost 48 points. How many points does Maria have now?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 925),
                    972,
                    "A basket held 47 cards. Maria added 925 more. "
                    "How many cards are in the basket now?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (99, 99),
                    198,
                    "Maria scored 99 points, then scored 99 more points. How many points in all?",
                ),
            ],
        ),
        # A largest number of 99 caps the operands, and the sum too: 60 + 50 is redrawn. A
        # difference is within the first operand already.
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            [Operation.ADD, Operation.SUBTRACT],
            False,
            99,
            999,
            6,
            20,
            [60, 50, 47, 25, 25, 72],
            [(1, 99), (1, 99), (1, 99), (1, 99), (1, 99), (1, 99)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 25),
                    72,
                    "A basket held 47 cards. Maria added 25 more. "
                    "How many cards are in the basket now?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (72, 25),
                    47,
                    "Maria needs 72 cards in all and has 25 so far. "
                    "How many more cards are needed?",
                ),
            ],
        ),
        # Base-ten blocks: the operands stay within the largest operand, 599, but the sum can go
        # up to the largest number.
        (
            1,
            [Operation.ADD],
            [Operation.ADD],
            False,
            999,
            599,
            6,
            20,
            [450, 380],
            [(1, 599), (1, 599)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (450, 380),
                    830,
                    "A basket held 450 cards. Maria added 380 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # the operands are drawn up to the smaller of the two limits
        (
            1,
            [Operation.SUBTRACT],
            [Operation.SUBTRACT],
            False,
            99,
            599,
            6,
            20,
            [25, 72],
            [(1, 99), (1, 99)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (72, 25),
                    47,
                    "Maria needs 72 cards in all and has 25 so far. "
                    "How many more cards are needed?",
                ),
            ],
        ),
        # without distinct answers, 150 - 40 and 55 + 55 can both be 110
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            [Operation.SUBTRACT, Operation.ADD],
            False,
            999,
            999,
            6,
            20,
            [40, 150, 55, 55],
            [(1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (150, 40),
                    110,
                    "Maria needs 150 cards in all and has 40 so far. "
                    "How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (55, 55),
                    110,
                    "A basket held 55 cards. Maria added 55 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # with them, 55 + 55 is redrawn
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            [Operation.SUBTRACT, Operation.ADD],
            True,
            999,
            999,
            6,
            20,
            [40, 150, 55, 55, 47, 25],
            [(1, 999), (1, 999), (1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (150, 40),
                    110,
                    "Maria needs 150 cards in all and has 40 so far. "
                    "How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 25),
                    72,
                    "A basket held 47 cards. Maria added 25 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # multiplication: the groups, then the size of each, with the whole to find
        (
            1,
            [Operation.MULTIPLY],
            [Operation.MULTIPLY],
            False,
            999,
            999,
            6,
            20,
            [3, 4],
            [GROUPS, GROUP_SIZES],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 4),
                    12,
                    "3 friends each have 4 cards. How many cards do they have together?",
                ),
            ],
        ),
        # division: the same draws share the whole, 12, into 3 groups, with their size to find
        (
            1,
            [Operation.DIVIDE],
            [Operation.DIVIDE],
            False,
            999,
            999,
            6,
            20,
            [3, 4],
            [GROUPS, GROUP_SIZES],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (12, 3),
                    4,
                    "Maria divides 12 cards into 3 equal piles. How many cards are in each pile?",
                ),
            ],
        ),
        # A second 3 groups of 4 is redrawn. 4 groups of 3 is another story, so it stays, even
        # with the same answer.
        (
            2,
            [Operation.MULTIPLY],
            [Operation.MULTIPLY, Operation.MULTIPLY],
            False,
            999,
            999,
            6,
            20,
            [3, 4, 3, 4, 4, 3],
            [GROUPS, GROUP_SIZES, GROUPS, GROUP_SIZES, GROUPS, GROUP_SIZES],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 4),
                    12,
                    "3 friends each have 4 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (4, 3),
                    12,
                    "Maria buys 4 packs of cards with 3 in each pack. How many cards in all?",
                ),
            ],
        ),
        # with distinct answers, 12 shared into 3 is redrawn, as 2 groups of 2 is also 4
        (
            2,
            [Operation.MULTIPLY, Operation.DIVIDE],
            [Operation.MULTIPLY, Operation.DIVIDE],
            True,
            999,
            999,
            6,
            20,
            [2, 2, 3, 4, 3, 5],
            [GROUPS, GROUP_SIZES, GROUPS, GROUP_SIZES, GROUPS, GROUP_SIZES],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (2, 2),
                    4,
                    "2 friends each have 2 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (15, 3),
                    5,
                    "Maria divides 15 cards into 3 equal piles. How many cards are in each pile?",
                ),
            ],
        ),
        # the largest number is for addition and subtraction: 6 groups of 20 goes past 20
        (
            2,
            [Operation.ADD, Operation.MULTIPLY],
            [Operation.ADD, Operation.MULTIPLY],
            False,
            20,
            999,
            6,
            20,
            [7, 9, 6, 20],
            [(1, 20), (1, 20), GROUPS, GROUP_SIZES],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (7, 9),
                    16,
                    "A basket held 7 cards. Maria added 9 more. "
                    "How many cards are in the basket now?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (6, 20),
                    120,
                    "6 friends each have 20 cards. How many cards do they have together?",
                ),
            ],
        ),
        # the number of groups and the size of each have limits of their own, and the product
        # is whatever they make, past the largest number
        (
            1,
            [Operation.MULTIPLY],
            [Operation.MULTIPLY],
            False,
            999,
            999,
            12,
            999,
            [12, 999],
            [(2, 12), (2, 999)],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (12, 999),
                    11_988,
                    "12 friends each have 999 cards. How many cards do they have together?",
                ),
            ],
        ),
        # and so is the total a division shares, written with a comma
        (
            1,
            [Operation.DIVIDE],
            [Operation.DIVIDE],
            False,
            999,
            999,
            12,
            999,
            [12, 987],
            [(2, 12), (2, 999)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (11_844, 12),
                    987,
                    "Maria divides 11,844 cards into 12 equal piles. "
                    "How many cards are in each pile?",
                ),
            ],
        ),
        # Without a largest number the sum isn't capped: numbers up to 10 make 7 + 6 = 13.
        (
            1,
            [Operation.ADD],
            [Operation.ADD],
            False,
            None,
            10,
            6,
            20,
            [7, 6],
            [(1, 10), (1, 10)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (7, 6),
                    13,
                    "A basket held 7 cards. Maria added 6 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
    ],
)
def test_word_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    picks: list[Operation],
    distinct_answers: bool,
    largest_number: int | None,
    largest_operand: int,
    largest_groups: int,
    largest_size: int,
    drawn: list[int],
    bounds: list[tuple[int, int]],
    expected: list[BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each problem's numbers are drawn, and redrawn until they meet the limits and repeat no
    problem: an addition's or subtraction's operands, and a multiplication's or division's groups
    and size of each.

    ``picks`` are the operations drawn, and the wording is scripted as in ``test_word_problems``.
    Every scripted draw must be made, within ``bounds``. The problems are free response, with no
    wrong answers.
    """
    drawn_from = randint_returns(monkeypatch, drawn)
    choices_returns(monkeypatch, picks)
    sample_first(monkeypatch)
    choose_last(monkeypatch)

    questions = generate_word_problems(
        count,
        operations,
        distinct_answers=distinct_answers,
        largest_number=largest_number,
        largest_operand=largest_operand,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )

    assert drawn_from == bounds
    assert questions == [Question(data, FreeResponse()) for data in expected]


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "largest_operand"),
    [
        # the most problems allowed, 20
        ([Operation.ADD, Operation.SUBTRACT], 20, 999, 999),
        # the most division allows, with its 19 answers, 2 to 20
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 19, 999, 999),
        # The most a largest number of 15 allows: 14 sums, 2 to 15, and 14 differences, 1 to 14.
        # Every answer is used, so the last problems are found by redrawing.
        ([Operation.ADD, Operation.SUBTRACT], 14, 15, 999),
        # base-ten blocks
        ([Operation.ADD, Operation.SUBTRACT], 20, 999, 599),
    ],
)
def test_random_word_problems_have_distinct_answers(
    operations: list[Operation], count: int, largest_number: int, largest_operand: int
) -> None:
    """A sheet of the most problems the limits allow is produced with no answer repeated."""
    questions = generate_word_problems(
        count,
        operations,
        distinct_answers=True,
        largest_number=largest_number,
        largest_operand=largest_operand,
    )
    assert len({question.data.answer for question in questions}) == count


@pytest.mark.parametrize(
    (
        "operations",
        "distinct_answers",
        "up_to",
        "largest_number",
        "largest_operand",
        "largest_groups",
        "largest_size",
        "expected",
    ),
    [
        # addition's answers, the sums from 1 + 1 to 999
        ([Operation.ADD], False, 1000, 999, 999, 6, 20, 998),
        ([Operation.ADD], True, 1000, 999, 999, 6, 20, 998),
        # subtraction's, the differences from 1 to 999 - 1
        ([Operation.SUBTRACT], True, 1000, 999, 999, 6, 20, 998),
        # with a largest number of 20
        ([Operation.ADD], True, 100, 20, 999, 6, 20, 19),
        ([Operation.SUBTRACT], True, 100, 20, 999, 6, 20, 19),
        # base-ten blocks: the operands stop at 599, but a sum can still reach 999
        ([Operation.ADD], True, 1000, 999, 599, 6, 20, 998),
        ([Operation.SUBTRACT], True, 1000, 999, 599, 6, 20, 598),
        # the smallest largest number with a sum, 1 + 1, and a difference, 2 - 1
        ([Operation.ADD], True, 100, 2, 999, 6, 20, 1),
        ([Operation.SUBTRACT], True, 100, 2, 999, 6, 20, 1),
        # below that, none
        ([Operation.ADD], True, 100, 1, 999, 6, 20, 0),
        ([Operation.SUBTRACT], True, 100, 1, 999, 6, 20, 0),
        # 5 group counts (2 to 6) times 19 sizes (2 to 20)
        ([Operation.MULTIPLY], False, 100, 999, 999, 6, 20, 95),
        ([Operation.DIVIDE], False, 100, 999, 999, 6, 20, 95),
        # the distinct products of those
        ([Operation.MULTIPLY], True, 100, 999, 999, 6, 20, 59),
        # a division's answer is the size of each group
        ([Operation.DIVIDE], True, 100, 999, 999, 6, 20, 19),
        # multiplication and division ignore the largest number
        ([Operation.DIVIDE], True, 100, 20, 999, 6, 20, 19),
        # the least of the operations'
        ([Operation.ADD, Operation.DIVIDE], True, 100, 999, 999, 6, 20, 19),
        ([Operation.ADD, Operation.DIVIDE], True, 100, 10, 999, 6, 20, 9),
        # capped
        ([Operation.MULTIPLY, Operation.DIVIDE], False, 12, 999, 999, 6, 20, 12),
        # 2 to 10 groups of 2 to 10: 9 group counts times 9 sizes
        ([Operation.MULTIPLY], False, 100, 999, 999, 10, 10, 81),
        # a division's answers, the sizes 2 to 10, so 12 different answers need sizes up to 13
        ([Operation.DIVIDE], True, 100, 999, 999, 10, 10, 9),
        ([Operation.DIVIDE], True, 100, 999, 999, 10, 13, 12),
        # the products of 2 groups of 2 to 13: 4, 6 and on to 26
        ([Operation.MULTIPLY], True, 100, 999, 999, 2, 13, 12),
        # the fewest, 2 groups of 2
        ([Operation.MULTIPLY], False, 100, 999, 999, 2, 2, 1),
        ([Operation.DIVIDE], False, 100, 999, 999, 2, 2, 1),
        # the most, 99 groups of up to 999, capped too
        ([Operation.MULTIPLY], False, 20, 999, 999, 99, 999, 20),
        ([Operation.DIVIDE], True, 20, 999, 999, 99, 999, 20),
        # without a largest number, operands up to 10 make the sums 2 to 20
        ([Operation.ADD], False, 1000, None, 10, 6, 20, 19),
    ],
)
def test_count_possible_word_problems(
    operations: list[Operation],
    distinct_answers: bool,
    up_to: int,
    largest_number: int | None,
    largest_operand: int,
    largest_groups: int,
    largest_size: int,
    expected: int,
) -> None:
    """
    Any one operation may be drawn for every problem, so the count is the least of theirs.
    Addition and subtraction count their answers, with distinct answers or not.
    """
    possible = count_possible_word_problems(
        operations,
        distinct_answers=distinct_answers,
        up_to=up_to,
        largest_number=largest_number,
        largest_operand=largest_operand,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("distinct_answers", "taken", "expected"),
    [
        # 3 + 4 is already on the sheet, so it's drawn again
        (
            False,
            [BasicOperationQuestionData(Operation.ADD, (3, 4), 7, "On the sheet already.")],
            BasicOperationQuestionData(
                Operation.ADD,
                (5, 6),
                11,
                "A basket held 5 cards. Maria added 6 more. How many cards are in the basket now?",
            ),
        ),
        # with distinct answers, 3 + 4 is drawn again for its answer, as 5 + 2 makes 7 too
        (
            True,
            [BasicOperationQuestionData(Operation.ADD, (5, 2), 7, "On the sheet already.")],
            BasicOperationQuestionData(
                Operation.ADD,
                (5, 6),
                11,
                "A basket held 5 cards. Maria added 6 more. How many cards are in the basket now?",
            ),
        ),
    ],
)
def test_word_problems_repeat_no_problem_taken(
    distinct_answers: bool,
    taken: list[BasicOperationQuestionData],
    expected: BasicOperationQuestionData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    No problem repeats the operation and operands of one in ``taken``, those already on the
    sheet, or with distinct answers its answer: such a draw, 3 + 4, is drawn again, as 5 + 6.
    Every scripted draw must be made.
    """
    drawn_from = randint_returns(monkeypatch, [3, 4, 5, 6])
    sample_first(monkeypatch)
    choose_last(monkeypatch)

    questions = generate_word_problems(
        1,
        [Operation.ADD],
        distinct_answers=distinct_answers,
        largest_number=None,
        largest_operand=10,
        taken=taken,
    )

    assert drawn_from == [(1, 10)] * 4
    assert questions == [Question(expected, FreeResponse())]


@pytest.mark.parametrize(
    ("operations", "distinct_answers", "count", "largest_number", "message"),
    [
        (
            [Operation.DIVIDE],
            True,
            20,
            999,
            "Cannot make 20 problems with different answers: only 19 possible.",
        ),
        (
            [Operation.ADD, Operation.SUBTRACT],
            True,
            15,
            15,
            "Cannot make 15 problems with different answers: only 14 possible.",
        ),
        (
            [Operation.ADD],
            False,
            1,
            1,
            "Cannot make 1 different problems: only 0 possible.",
        ),
        (
            [Operation.MULTIPLY],
            False,
            96,
            999,
            "Cannot make 96 different problems: only 95 possible.",
        ),
    ],
)
def test_word_problem_sheet_errors(
    operations: list[Operation],
    distinct_answers: bool,
    count: int,
    largest_number: int,
    message: str,
) -> None:
    """
    Requesting more problems than the operations and limits allow raises ``ValueError`` saying
    how many.

    Without that check, generation would loop forever looking for an answer or a problem that
    does not exist.
    """
    with pytest.raises(ValueError) as error:
        generate_word_problems(
            count, operations, distinct_answers=distinct_answers, largest_number=largest_number
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "largest_number",
        "largest_groups",
        "largest_size",
        "drawn",
        "bounds",
        "expected",
    ),
    [
        # The defaults, a largest number of 100 and 12 groups: one of each operation, then the
        # sheet is shuffled. An addition's or subtraction's smaller number is at most 12.
        (
            4,
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            100,
            12,
            20,
            [3, 4, 3, 4, 47, 9, 47, 5],
            [(2, 12), (2, 20), (2, 12), (2, 20), (1, 100), (1, 12), (1, 100), (1, 12)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (12, 3),
                    4,
                    "Maria divides 12 cards into 3 equal piles. How many cards are in each pile?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 4),
                    12,
                    "3 friends each have 4 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria needs 47 cards in all and has 9 so far. How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # the largest number caps a dividend and a product too: 6 groups of 20 and 12 groups of
        # 20 are over 100, so they're redrawn
        (
            2,
            [Operation.MULTIPLY, Operation.DIVIDE],
            100,
            12,
            20,
            [6, 20, 4, 5, 12, 20, 6, 7],
            [(2, 12), (2, 20), (2, 12), (2, 20), (2, 12), (2, 20), (2, 12), (2, 20)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (20, 4),
                    5,
                    "Maria divides 20 cards into 4 equal piles. How many cards are in each pile?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (6, 7),
                    42,
                    "6 friends each have 7 cards. How many cards do they have together?",
                ),
            ],
        ),
        # 2 groups of 2 and 2 + 2 draw the same strip, so both are redrawn
        (
            2,
            [Operation.ADD, Operation.MULTIPLY],
            100,
            12,
            20,
            [2, 2, 2, 3, 2, 2, 2, 3],
            [(2, 12), (2, 20), (2, 12), (2, 20), (1, 100), (1, 12), (1, 100), (1, 12)],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (2, 3),
                    6,
                    "2 friends each have 3 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (2, 3),
                    5,
                    "A basket held 2 cards. Maria added 3 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # A largest number of groups of 5 caps every strip's groups: a division's and a
        # multiplication's, and an addition's or subtraction's smaller number. Every number can
        # still reach 100.
        (
            4,
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            100,
            5,
            20,
            [5, 20, 5, 20, 100, 5, 95, 5],
            [(2, 5), (2, 20), (2, 5), (2, 20), (1, 100), (1, 5), (1, 100), (1, 5)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (100, 5),
                    20,
                    "Maria divides 100 cards into 5 equal piles. How many cards are in each pile?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (5, 20),
                    100,
                    "5 friends each have 20 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (100, 5),
                    95,
                    "Maria needs 100 cards in all and has 5 so far. "
                    "How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (95, 5),
                    100,
                    "A basket held 95 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # 3 problems split between 2 operations: the extra goes to the last, subtraction
        (
            3,
            [Operation.ADD, Operation.SUBTRACT],
            100,
            12,
            20,
            [47, 9, 60, 12, 47, 5],
            [(1, 100), (1, 12), (1, 100), (1, 12), (1, 100), (1, 12)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria needs 47 cards in all and has 9 so far. How many more cards are needed?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (60, 12),
                    48,
                    "Maria had 60 points and lost 12 points. How many points does Maria have now?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # a largest number under 12 caps the smaller number first, and 7 + 6 is over 10
        (
            1,
            [Operation.ADD],
            10,
            12,
            20,
            [7, 6, 3, 6],
            [(1, 10), (1, 10), (1, 10), (1, 10)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (3, 6),
                    9,
                    "A basket held 3 cards. Maria added 6 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # the largest group size caps a multiplication's groups: 12 groups of at most 3
        (
            1,
            [Operation.MULTIPLY],
            100,
            12,
            3,
            [12, 3],
            [(2, 12), (2, 3)],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (12, 3),
                    36,
                    "12 friends each have 3 cards. How many cards do they have together?",
                ),
            ],
        ),
    ],
)
def test_strip_choice_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    drawn: list[int],
    bounds: list[tuple[int, int]],
    expected: list[BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The operations are split evenly, then the sheet is shuffled. Each problem's numbers are
    drawn, and redrawn until they meet the limits and aren't left out: every number at most the
    largest number, a dividend and a product included, and no strip of more groups than the
    largest number of groups.

    ``sample`` keeps the operations' order, so any extra problems go to the last, and ``shuffle``
    reverses the sheet and each problem's choices. The wording takes the first two names, the last
    object and each operation's templates from the last. Every scripted draw must be made, within
    ``bounds``. Each problem's choices are those of ``strip_choices``, tested in
    ``test_representation``.
    """
    drawn_from = randint_returns(monkeypatch, drawn)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    choose_last(monkeypatch)

    questions = generate_strip_choice_problems(
        count,
        operations,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )

    assert drawn_from == bounds
    assert questions == [Question(data, strip_choices(data)) for data in expected]


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "largest_groups"),
    [
        # every multiplication within 20 but 2 groups of 2
        ([Operation.MULTIPLY], 26, 20, 12),
        # one of each, with 2 groups of 3 the only multiplication
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 4, 6, 2),
        # the most problems allowed, 20, with the defaults
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 20, 100, 12),
    ],
)
def test_random_strip_choice_sheets_can_always_be_finished(
    operations: list[Operation], count: int, largest_number: int, largest_groups: int
) -> None:
    """A sheet of the most problems the limits allow is produced, with no problem repeated."""
    questions = generate_strip_choice_problems(
        count, operations, largest_number=largest_number, largest_groups=largest_groups
    )
    problems = {(question.data.operation, question.data.operands) for question in questions}
    assert len(problems) == count


@pytest.mark.parametrize(
    ("operations", "up_to", "largest_number", "largest_groups", "largest_size", "expected"),
    [
        # the defaults: the sums from 1 + 1 to 100, and the differences from 1 to 99
        ([Operation.ADD], 1000, 100, 12, 20, 99),
        ([Operation.SUBTRACT], 1000, 100, 12, 20, 99),
        # 2 to 12 groups of 2 to 20 within 100, but 2 groups of 2
        ([Operation.MULTIPLY], 1000, 100, 12, 20, 148),
        # every one of those shared, as 4 shared into 2 draws a strip of its own
        ([Operation.DIVIDE], 1000, 100, 12, 20, 149),
        # 2 groups only: of 3 to 20, or 4 to 40 shared into them
        ([Operation.MULTIPLY], 1000, 100, 2, 20, 18),
        ([Operation.DIVIDE], 1000, 100, 2, 20, 19),
        # the largest number caps the product too
        ([Operation.MULTIPLY], 1000, 20, 12, 20, 26),
        # the sums from 1 + 1 to 10
        ([Operation.ADD], 1000, 10, 12, 20, 9),
        # Split evenly, each operation needs only its share: 2 groups of 3, the only
        # multiplication, is enough for 1 of 2 problems, and 1 of 4.
        ([Operation.ADD, Operation.MULTIPLY], 1000, 6, 2, 20, 2),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            1000,
            6,
            2,
            20,
            4,
        ),
        # 2 groups of 2 is the only multiplication within 5 in 2 groups, and it's left out
        ([Operation.ADD, Operation.MULTIPLY], 1000, 5, 2, 20, 0),
        # capped
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            20,
            100,
            12,
            20,
            20,
        ),
        # 2 to 12 groups of 2 or 3, but 2 groups of 2
        ([Operation.MULTIPLY], 1000, 100, 12, 3, 21),
        # every one of those shared
        ([Operation.DIVIDE], 1000, 100, 12, 3, 22),
        # the largest number still caps the product: 2 groups of 3 to 50
        ([Operation.MULTIPLY], 1000, 100, 2, 999, 48),
    ],
)
def test_count_possible_strip_choice_problems(
    operations: list[Operation],
    up_to: int,
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    expected: int,
) -> None:
    """
    Each operation counts as on word problems, except that the largest number caps a product or
    dividend too, and 2 groups of 2 is left out. Split evenly, the count is the least of the
    operations' for each operation.
    """
    possible = count_possible_strip_choice_problems(
        operations,
        up_to=up_to,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "largest_groups", "message"),
    [
        # 2 groups of 2 is left out, and no other multiplication is within 5 in 2 groups
        (
            [Operation.ADD, Operation.MULTIPLY],
            1,
            5,
            2,
            "Cannot make 1 different problems: only 0 possible.",
        ),
        (
            [Operation.MULTIPLY],
            27,
            20,
            12,
            "Cannot make 27 different problems: only 26 possible.",
        ),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            5,
            6,
            2,
            "Cannot make 5 different problems: only 4 possible.",
        ),
    ],
)
def test_strip_choice_sheet_errors(
    operations: list[Operation],
    count: int,
    largest_number: int,
    largest_groups: int,
    message: str,
) -> None:
    """
    Requesting more problems than the operations and limits allow raises ``ValueError`` saying
    how many.
    """
    with pytest.raises(ValueError) as error:
        generate_strip_choice_problems(
            count, operations, largest_number=largest_number, largest_groups=largest_groups
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "largest_number",
        "largest_groups",
        "largest_size",
        "sheet_operations",
        "drawn",
        "bounds",
        "expected",
    ),
    [
        # The defaults: one of each operation, then the sheet is shuffled. Multiplication and
        # division are 2 to 6 groups of 2 to 20, as on any word problem. Subtraction is worded with
        # its comparison, the last of its templates.
        (
            4,
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            999,
            6,
            20,
            None,
            [3, 4, 3, 4, 47, 9, 47, 5],
            [(2, 6), (2, 20), (2, 6), (2, 20), (1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (12, 3),
                    4,
                    "Maria divides 12 cards into 3 equal piles. How many cards are in each pile?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 4),
                    12,
                    "3 friends each have 4 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria has 47 cards and Jamal has 9 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # 2 groups of 2 and 4 - 2 stand: a wrong equation with the answer, as 2 + 2 or 4 ÷ 2 would
        # be, is never in a fair set
        (
            2,
            [Operation.SUBTRACT, Operation.MULTIPLY],
            999,
            6,
            20,
            None,
            [2, 2, 4, 2],
            [(2, 6), (2, 20), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (2, 2),
                    4,
                    "2 friends each have 2 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (4, 2),
                    2,
                    "Maria has 4 cards and Jamal has 2 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
            ],
        ),
        # With + and -, 5 + 5 has no fair set of wrong equations, so it's redrawn: 2 + 4.
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            999,
            6,
            20,
            None,
            [47, 9, 5, 5, 2, 4],
            [(1, 999), (1, 999), (1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria has 47 cards and Jamal has 9 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (2, 4),
                    6,
                    "A basket held 2 cards. Maria added 4 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # the largest number caps an addition's numbers, not its sum, so 7 + 6 = 13 stands
        # within 10, and it doesn't cap a product
        (
            2,
            [Operation.ADD, Operation.MULTIPLY],
            10,
            6,
            20,
            None,
            [6, 20, 7, 6],
            [(2, 6), (2, 20), (1, 10), (1, 10)],
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (6, 20),
                    120,
                    "6 friends each have 20 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (7, 6),
                    13,
                    "A basket held 7 cards. Maria added 6 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # 3 problems split between 2 operations: the extra goes to the last, subtraction, whose
        # second problem takes the next of its comparisons
        (
            3,
            [Operation.ADD, Operation.SUBTRACT],
            999,
            6,
            20,
            None,
            [47, 9, 60, 12, 47, 5],
            [(1, 999), (1, 999), (1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria has 47 cards and Jamal has 9 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (60, 12),
                    48,
                    "A school sold 60 tickets on Friday and 12 tickets on Saturday. "
                    "How many more tickets were sold on Friday than on Saturday?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # Equations draw no strip, so up to 99 groups: 32 groups of 28 shared, whose total the
        # largest number doesn't cap
        (
            1,
            [Operation.DIVIDE],
            100,
            32,
            28,
            None,
            [32, 28],
            [(2, 32), (2, 28)],
            [
                BasicOperationQuestionData(
                    Operation.DIVIDE,
                    (896, 32),
                    28,
                    "Maria divides 896 cards into 32 equal piles. How many cards are in each pile?",
                ),
            ],
        ),
        # On a mixed sheet, drawn one operation at a time, the choices take the sheet's
        # operations: with all four, the last set is the other three operations.
        (
            1,
            [Operation.ADD],
            999,
            6,
            20,
            list(Operation),
            [47, 25],
            [(1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 25),
                    72,
                    "A basket held 47 cards. Maria added 25 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
    ],
)
def test_equation_choice_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    sheet_operations: list[Operation] | None,
    drawn: list[int],
    bounds: list[tuple[int, int]],
    expected: list[BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The operations are split evenly, then the sheet is shuffled. Each problem's numbers are
    drawn, and redrawn until they meet the limits and the problem has a fair set of wrong
    equations: an addition's or subtraction's numbers at most the largest number, its answer not
    capped.

    ``sample`` keeps the operations' order, so any extra problems go to the last, and ``shuffle``
    reverses the sheet and each problem's choices. The wording takes the first two names, the last
    object and each operation's templates from the last, comparisons included. Every scripted draw
    must be made, within ``bounds``. Each problem's choices are those of ``equation_choices`` for
    the sheet's operations, ``operations`` unless ``sheet_operations`` are given, tested in
    ``test_representation``.
    """
    drawn_from = randint_returns(monkeypatch, drawn)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    choose_last(monkeypatch)

    questions = generate_equation_choice_problems(
        count,
        operations,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
        sheet_operations=sheet_operations,
    )

    signs = sheet_operations or operations
    assert drawn_from == bounds
    assert questions == [Question(data, equation_choices(data, signs)) for data in expected]


@pytest.mark.parametrize(
    ("operations", "count", "largest_number"),
    [
        # every multiplication of 2 to 6 groups of 2 to 20
        ([Operation.MULTIPLY], 95, 999),
        # and every division
        ([Operation.DIVIDE], 95, 999),
        # the sums 2 to 8 of numbers up to 4, though 1 + 1 to 4 + 4 have no fair set with
        # addition alone
        ([Operation.ADD], 7, 4),
        # the most problems allowed, 20, with the defaults
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 20, 999),
    ],
)
def test_random_equation_choice_sheets_can_always_be_finished(
    operations: list[Operation], count: int, largest_number: int
) -> None:
    """A sheet of the most problems the limits allow is produced, with no problem repeated."""
    questions = generate_equation_choice_problems(count, operations, largest_number=largest_number)
    problems = {(question.data.operation, question.data.operands) for question in questions}
    assert len(problems) == count


@pytest.mark.parametrize(
    ("operations", "up_to", "largest_number", "largest_groups", "largest_size", "expected"),
    [
        # the defaults: the sums from 1 + 1 to 999 + 999, and the differences from 1 to 998
        ([Operation.ADD], 2000, 999, 6, 20, 1997),
        ([Operation.SUBTRACT], 1000, 999, 6, 20, 998),
        # 2 to 6 groups of 2 to 20, each with a fair set of wrong equations
        ([Operation.MULTIPLY], 1000, 999, 6, 20, 95),
        # every one of those shared
        ([Operation.DIVIDE], 1000, 999, 6, 20, 95),
        # the largest number doesn't cap a product
        ([Operation.MULTIPLY], 1000, 10, 6, 20, 95),
        # the sums from 1 + 1 to 10 + 10
        ([Operation.ADD], 1000, 10, 6, 20, 19),
        # Split evenly, each operation needs only its share: addition's 5 sums of numbers up to
        # 3 are enough for 5 of 10 problems.
        ([Operation.ADD, Operation.MULTIPLY], 1000, 3, 6, 20, 10),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            1000,
            999,
            6,
            20,
            380,
        ),
        # capped
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            20,
            999,
            6,
            20,
            20,
        ),
        # 2 to 32 groups of 2 to 28
        ([Operation.MULTIPLY], 1000, 999, 32, 28, 837),
        # 2 groups of 2 and of 3, and 4 and 6 shared into 2
        ([Operation.MULTIPLY], 1000, 999, 2, 3, 2),
        ([Operation.DIVIDE], 1000, 999, 2, 3, 2),
    ],
)
def test_count_possible_equation_choice_problems(
    operations: list[Operation],
    up_to: int,
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    expected: int,
) -> None:
    """
    Each operation counts as on word problems, of only the problems with a fair set of wrong
    equations, though an addition or subtraction without one leaves its answer to another pair.
    Split evenly, the count is the least of the operations' for each operation.
    """
    possible = count_possible_equation_choice_problems(
        operations,
        up_to=up_to,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "message"),
    [
        (
            [Operation.MULTIPLY],
            96,
            999,
            "Cannot make 96 different problems: only 95 possible.",
        ),
        (
            [Operation.ADD],
            20,
            10,
            "Cannot make 20 different problems: only 19 possible.",
        ),
        # split evenly: addition's 5 sums of numbers up to 3 aren't enough for 6 of 11 problems
        (
            [Operation.ADD, Operation.MULTIPLY],
            11,
            3,
            "Cannot make 11 different problems: only 10 possible.",
        ),
    ],
)
def test_equation_choice_sheet_errors(
    operations: list[Operation], count: int, largest_number: int, message: str
) -> None:
    """
    Requesting more problems than the operations and limits allow raises ``ValueError`` saying
    how many.
    """
    with pytest.raises(ValueError) as error:
        generate_equation_choice_problems(count, operations, largest_number=largest_number)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("count", "operations", "largest_number", "drawn", "bounds", "expected"),
    [
        # The defaults: one of each, then the sheet is shuffled. The addition, drawn 5 and 47,
        # puts its larger number first. Subtraction is worded with its comparison.
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            999,
            [9, 47, 5, 47],
            [(1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria has 47 cards and Jamal has 9 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # an addition's numbers differ, so 30 + 30 is redrawn
        (
            1,
            [Operation.ADD],
            999,
            [30, 30, 47, 5],
            [(1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # the largest number caps an addition's numbers, not its sum, so 50 and 60, put in order
        # as 60 + 50, make 110 within 100
        (
            1,
            [Operation.ADD],
            100,
            [50, 60],
            [(1, 100), (1, 100)],
            [
                BasicOperationQuestionData(
                    Operation.ADD,
                    (60, 50),
                    110,
                    "A basket held 60 cards. Maria added 50 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
        # 3 problems split between 2 operations: the extra goes to the last, subtraction, whose
        # second problem takes the next of its comparisons
        (
            3,
            [Operation.ADD, Operation.SUBTRACT],
            999,
            [47, 9, 60, 12, 5, 47],
            [(1, 999), (1, 999), (1, 999), (1, 999), (1, 999), (1, 999)],
            [
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (47, 9),
                    38,
                    "Maria has 47 cards and Jamal has 9 cards. "
                    "How many more cards does Maria have than Jamal?",
                ),
                BasicOperationQuestionData(
                    Operation.SUBTRACT,
                    (60, 12),
                    48,
                    "A school sold 60 tickets on Friday and 12 tickets on Saturday. "
                    "How many more tickets were sold on Friday than on Saturday?",
                ),
                BasicOperationQuestionData(
                    Operation.ADD,
                    (47, 5),
                    52,
                    "A basket held 47 cards. Maria added 5 more. "
                    "How many cards are in the basket now?",
                ),
            ],
        ),
    ],
)
def test_number_line_choice_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    largest_number: int,
    drawn: list[int],
    bounds: list[tuple[int, int]],
    expected: list[BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The operations are split evenly, then the sheet is shuffled. Each problem's numbers are
    drawn, and redrawn until they meet the limits: the numbers given at most the largest number,
    and an addition's numbers different, with the larger first.

    ``sample`` keeps the operations' order, so any extra problems go to the last, and ``shuffle``
    reverses the sheet and each problem's choices. The wording takes the first two names, the last
    object and each operation's templates from the last, comparisons included, and each wrong
    landing tries below the answer first. Every scripted draw must be made, within ``bounds``.
    Each problem's choices are those of ``number_line_choices``, tested in
    ``test_representation``.
    """
    drawn_from = randint_returns(monkeypatch, drawn)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    choose_last(monkeypatch)

    questions = generate_number_line_choice_problems(
        count, operations, largest_number=largest_number
    )

    assert drawn_from == bounds
    assert questions == [Question(data, number_line_choices(data)) for data in expected]


@pytest.mark.parametrize(
    ("operations", "count", "largest_number"),
    [
        # 2 + 1 and 3 + 1, the only additions within 4 with different numbers
        ([Operation.ADD], 2, 4),
        # the differences 1 to 3
        ([Operation.SUBTRACT], 3, 4),
        # one of each, at the smallest largest number with an addition
        ([Operation.ADD, Operation.SUBTRACT], 2, 3),
        # the most problems allowed, 20, with the defaults
        ([Operation.ADD, Operation.SUBTRACT], 20, 999),
    ],
)
def test_random_number_line_choice_sheets_can_always_be_finished(
    operations: list[Operation], count: int, largest_number: int
) -> None:
    """
    A sheet of the most problems the limits allow is produced, with no problem repeated, and
    every problem has its number lines to choose from.
    """
    questions = generate_number_line_choice_problems(
        count, operations, largest_number=largest_number
    )
    problems = {(question.data.operation, question.data.operands) for question in questions}
    assert len(problems) == count


@pytest.mark.parametrize(
    ("operations", "up_to", "largest_number", "expected"),
    [
        # the sums from 2 + 1 to 999 + 998, as 1 + 1 and 999 + 999 have the same numbers
        ([Operation.ADD], 2000, 999, 1995),
        # the differences from 1 to 998, as on any word problem
        ([Operation.SUBTRACT], 2000, 999, 998),
        # 2 + 1, 3 + 1 and 3 + 2; only 2 + 1; and below that, none
        ([Operation.ADD], 2000, 3, 3),
        ([Operation.ADD], 2000, 2, 1),
        ([Operation.ADD], 2000, 1, 0),
        # Split evenly, each operation needs only its share: subtraction's 2 differences within 3
        # are enough for 2 of 4 problems.
        ([Operation.ADD, Operation.SUBTRACT], 2000, 3, 4),
        ([Operation.ADD, Operation.SUBTRACT], 2000, 999, 1996),
        # capped
        ([Operation.ADD, Operation.SUBTRACT], 20, 999, 20),
    ],
)
def test_count_possible_number_line_choice_problems(
    operations: list[Operation], up_to: int, largest_number: int, expected: int
) -> None:
    """
    Subtraction counts as on word problems, and addition counts the sums of two different numbers.
    Split evenly, the count is the least of the operations' for each operation.
    """
    possible = count_possible_number_line_choice_problems(
        operations, up_to=up_to, largest_number=largest_number
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "message"),
    [
        (
            [Operation.ADD],
            4,
            3,
            "Cannot make 4 different problems: only 3 possible.",
        ),
        (
            [Operation.ADD],
            1,
            1,
            "Cannot make 1 different problems: only 0 possible.",
        ),
        # split evenly: subtraction's 2 differences within 3 aren't enough for 3 of 5 problems
        (
            [Operation.ADD, Operation.SUBTRACT],
            5,
            3,
            "Cannot make 5 different problems: only 4 possible.",
        ),
    ],
)
def test_number_line_choice_sheet_errors(
    operations: list[Operation], count: int, largest_number: int, message: str
) -> None:
    """
    Requesting more problems than the operations and limits allow raises ``ValueError`` saying
    how many.
    """
    with pytest.raises(ValueError) as error:
        generate_number_line_choice_problems(count, operations, largest_number=largest_number)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("count", "largest_factor", "largest_product", "expected"),
    [
        # the defaults: 12 groups of 8, the last fact within 100, then 12 groups of 7
        (
            2,
            12,
            100,
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (12, 8),
                    96,
                    "12 friends each have 8 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (12, 7),
                    84,
                    "Maria buys 12 packs of cards with 7 in each pack. How many cards in all?",
                ),
            ],
        ),
        # Every fact with factors up to 4 within 12. No fact comes after its turn, so 3 groups of
        # 4 never comes, nor 2 groups of 4, nor 2 groups of 3. 4 groups of 4 is over 12, and 2
        # groups of 2 is left out.
        (
            4,
            4,
            12,
            [
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (4, 3),
                    12,
                    "4 friends each have 3 cards. How many cards do they have together?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (4, 2),
                    8,
                    "Maria buys 4 packs of cards with 2 in each pack. How many cards in all?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 3),
                    9,
                    "Each basket has 3 cards. How many cards are in 3 baskets?",
                ),
                BasicOperationQuestionData(
                    Operation.MULTIPLY,
                    (3, 2),
                    6,
                    "Maria plants 3 rows with 2 flowers in each row. How many flowers did Maria "
                    "plant?",
                ),
            ],
        ),
    ],
)
def test_multiplication_model_problems_from_scripted_draws(
    count: int,
    largest_factor: int,
    largest_product: int,
    expected: list[BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each problem is a fact drawn from those within the limits, with no fact or its turn drawn
    twice, and 2 groups of 2 left out.

    ``choice`` takes the last of the facts left, ordered by groups and then size, and the last
    object. The wording takes the first two names and the multiplication templates from the
    last. Each problem's choices are those of ``multiplication_model_choices``, with ``choice``
    taking the last, ``sample`` the first and ``shuffle`` reversing, tested in
    ``test_multiplication_models``.
    """
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_multiplication_model_problems(
        count, largest_factor=largest_factor, largest_product=largest_product
    )

    assert questions == [Question(data, multiplication_model_choices(data)) for data in expected]


@pytest.mark.parametrize(
    ("count", "largest_factor", "largest_product"),
    [
        # 2 x 3, 2 x 4, 3 x 3 and 3 x 4, every fact with factors up to 4 within 12
        (4, 4, 12),
        # only 2 x 3
        (1, 3, 6),
        # the most problems allowed, 20, with the defaults
        (20, 12, 100),
    ],
)
def test_random_multiplication_model_sheets_can_always_be_finished(
    count: int, largest_factor: int, largest_product: int
) -> None:
    """
    A sheet of the most problems the limits allow is produced, with no fact repeated, turned
    round or not.
    """
    questions = generate_multiplication_model_problems(
        count, largest_factor=largest_factor, largest_product=largest_product
    )
    facts = {tuple(sorted(question.data.operands)) for question in questions}
    assert len(facts) == count


@pytest.mark.parametrize(
    ("up_to", "largest_factor", "largest_product", "expected"),
    [
        # the 59 facts with factors 2 to 12 within 100, 3 x 4 and 4 x 3 counted once, and 2 x 2
        # left out
        (100, 12, 100, 59),
        # within 20: 2 x 3 to 2 x 10, 3 x 3 to 3 x 6, 4 x 4 and 4 x 5
        (100, 12, 20, 14),
        # 2 x 3, 2 x 4, 3 x 3 and 3 x 4
        (100, 4, 12, 4),
        # only 2 x 3
        (100, 3, 6, 1),
        # only 2 x 2, which is left out
        (100, 2, 100, 0),
        # capped
        (20, 12, 100, 20),
    ],
)
def test_count_possible_multiplication_model_problems(
    up_to: int, largest_factor: int, largest_product: int, expected: int
) -> None:
    """Each fact within the limits counts once with its turn, and 2 x 2 is left out."""
    possible = count_possible_multiplication_model_problems(
        up_to=up_to, largest_factor=largest_factor, largest_product=largest_product
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("count", "largest_factor", "largest_product", "message"),
    [
        (5, 4, 12, "Cannot make 5 different problems: only 4 possible."),
        (1, 2, 100, "Cannot make 1 different problems: only 0 possible."),
    ],
)
def test_multiplication_model_sheet_errors(
    count: int, largest_factor: int, largest_product: int, message: str
) -> None:
    """Requesting more problems than the limits allow raises ``ValueError`` saying how many."""
    with pytest.raises(ValueError) as error:
        generate_multiplication_model_problems(
            count, largest_factor=largest_factor, largest_product=largest_product
        )
    assert str(error.value) == message


# the shapes of two-step problem: the steps' operations, and the second step's operand carried
ADD_THEN_ADD = (Operation.ADD, Operation.ADD, Unknown.FIRST)
SUBTRACT_THEN_SUBTRACT = (Operation.SUBTRACT, Operation.SUBTRACT, Unknown.FIRST)
SUBTRACT_THEN_DIVIDE = (Operation.SUBTRACT, Operation.DIVIDE, Unknown.FIRST)
MULTIPLY_THEN_ADD = (Operation.MULTIPLY, Operation.ADD, Unknown.FIRST)
MULTIPLY_THEN_SUBTRACT = (Operation.MULTIPLY, Operation.SUBTRACT, Unknown.SECOND)
# and some of the shapes only text only shows; in the _GROUPS ones the first step's answer is
# the number of groups, and otherwise the size of each group
ADD_THEN_MULTIPLY = (Operation.ADD, Operation.MULTIPLY, Unknown.SECOND)
ADD_THEN_MULTIPLY_GROUPS = (Operation.ADD, Operation.MULTIPLY, Unknown.FIRST)
MULTIPLY_THEN_MULTIPLY = (Operation.MULTIPLY, Operation.MULTIPLY, Unknown.SECOND)
MULTIPLY_THEN_MULTIPLY_GROUPS = (Operation.MULTIPLY, Operation.MULTIPLY, Unknown.FIRST)
DIVIDE_THEN_SUBTRACT = (Operation.DIVIDE, Operation.SUBTRACT, Unknown.FIRST)
DIVIDE_THEN_DIVIDE = (Operation.DIVIDE, Operation.DIVIDE, Unknown.FIRST)
SUBTRACT_THEN_MULTIPLY = (Operation.SUBTRACT, Operation.MULTIPLY, Unknown.SECOND)
SUBTRACT_THEN_MULTIPLY_GROUPS = (Operation.SUBTRACT, Operation.MULTIPLY, Unknown.FIRST)
SUBTRACT_THEN_DIVIDE_GROUPS = (Operation.SUBTRACT, Operation.DIVIDE, Unknown.SECOND)
# and some of the shapes added last, where the first step's answer is added to the second step's
# other number, as in c + (a + b)
ADD_THEN_ADDED_TO = (Operation.ADD, Operation.ADD, Unknown.SECOND)
MULTIPLY_THEN_ADDED_TO = (Operation.MULTIPLY, Operation.ADD, Unknown.SECOND)
CARDS = ("card", "cards")  # the object chosen for a problem's wording


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "picks",
        "distinct_answers",
        "largest_number",
        "largest_groups",
        "largest_size",
        "chosen",
        "expected",
    ),
    [
        # what's left of 24 after 6, shared into 3, with the default limits
        (
            1,
            [Operation.SUBTRACT, Operation.DIVIDE],
            [SUBTRACT_THEN_DIVIDE],
            False,
            999,
            6,
            20,
            [
                18,
                BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                BasicOperationQuestionData(Operation.DIVIDE, (18, 3), 6),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                        BasicOperationQuestionData(Operation.DIVIDE, (18, 3), 6),
                    ),
                    Unknown.FIRST,
                    6,
                    "Maria has 24 cards. 6 are in a box, and the rest are in 3 bags with the same "
                    "number in each bag. How many cards are in each bag?",
                ),
            ],
        ),
        # the first step's answer taken from the whole, the second step's first operand
        (
            1,
            [Operation.SUBTRACT, Operation.MULTIPLY],
            [MULTIPLY_THEN_SUBTRACT],
            False,
            999,
            6,
            20,
            [
                15,
                BasicOperationQuestionData(Operation.MULTIPLY, (3, 5), 15),
                BasicOperationQuestionData(Operation.SUBTRACT, (45, 15), 30),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.MULTIPLY, (3, 5), 15),
                        BasicOperationQuestionData(Operation.SUBTRACT, (45, 15), 30),
                    ),
                    Unknown.SECOND,
                    30,
                    "A store had 45 cards. It sold 3 packs with 5 cards in each pack. "
                    "How many cards does the store have left?",
                ),
            ],
        ),
        # adding three numbers
        (
            1,
            [Operation.ADD],
            [ADD_THEN_ADD],
            False,
            999,
            6,
            20,
            [
                10,
                BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                        BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                    ),
                    Unknown.FIRST,
                    17,
                    "A jar held 4 cards. Maria added 6 more, and then Jamal added 7 more. "
                    "How many cards are in the jar now?",
                ),
            ],
        ),
        # equal groups, with a part added
        (
            1,
            [Operation.ADD, Operation.MULTIPLY],
            [MULTIPLY_THEN_ADD],
            False,
            999,
            6,
            20,
            [
                15,
                BasicOperationQuestionData(Operation.MULTIPLY, (3, 5), 15),
                BasicOperationQuestionData(Operation.ADD, (15, 4), 19),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.MULTIPLY, (3, 5), 15),
                        BasicOperationQuestionData(Operation.ADD, (15, 4), 19),
                    ),
                    Unknown.FIRST,
                    19,
                    "There are 3 boxes with 5 cards in each box. Maria brings 4 more. "
                    "How many cards are there now?",
                ),
            ],
        ),
        # a repeated problem is redrawn, and each problem has its own template
        (
            2,
            [Operation.SUBTRACT],
            [SUBTRACT_THEN_SUBTRACT, SUBTRACT_THEN_SUBTRACT],
            False,
            999,
            6,
            20,
            [
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 7), 13),
                CARDS,
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                    ),
                    Unknown.FIRST,
                    12,
                    "A box held 25 cards. Maria took out 5, and then Jamal took out 8. "
                    "How many cards are left in the box?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 7), 13),
                    ),
                    Unknown.FIRST,
                    13,
                    "Maria had 25 cards. Maria gave 5 to Jamal and then lost 7. "
                    "How many cards does Maria have left?",
                ),
            ],
        ),
        # with distinct answers, a second answer of 17 is redrawn
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            [ADD_THEN_ADD, SUBTRACT_THEN_SUBTRACT],
            True,
            999,
            6,
            20,
            [
                10,
                BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 3), 17),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                CARDS,
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                        BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                    ),
                    Unknown.FIRST,
                    17,
                    "A jar held 4 cards. Maria added 6 more, and then Jamal added 7 more. "
                    "How many cards are in the jar now?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                    ),
                    Unknown.FIRST,
                    12,
                    "A box held 25 cards. Maria took out 5, and then Jamal took out 8. "
                    "How many cards are left in the box?",
                ),
            ],
        ),
        # without, it's kept
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            [ADD_THEN_ADD, SUBTRACT_THEN_SUBTRACT],
            False,
            999,
            6,
            20,
            [
                10,
                BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 3), 17),
                CARDS,
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                        BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                    ),
                    Unknown.FIRST,
                    17,
                    "A jar held 4 cards. Maria added 6 more, and then Jamal added 7 more. "
                    "How many cards are in the jar now?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 3), 17),
                    ),
                    Unknown.FIRST,
                    17,
                    "A box held 25 cards. Maria took out 5, and then Jamal took out 3. "
                    "How many cards are left in the box?",
                ),
            ],
        ),
        # with up to 12 groups, 18 can be shared into 9
        (
            1,
            [Operation.SUBTRACT, Operation.DIVIDE],
            [SUBTRACT_THEN_DIVIDE],
            False,
            999,
            12,
            20,
            [
                18,
                BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                BasicOperationQuestionData(Operation.DIVIDE, (18, 9), 2),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                        BasicOperationQuestionData(Operation.DIVIDE, (18, 9), 2),
                    ),
                    Unknown.FIRST,
                    2,
                    "Maria has 24 cards. 6 are in a box, and the rest are in 9 bags with the same "
                    "number in each bag. How many cards are in each bag?",
                ),
            ],
        ),
        # dividing twice: the first answer, 30, can go past the largest group size, 20
        (
            1,
            [Operation.DIVIDE],
            [DIVIDE_THEN_DIVIDE],
            False,
            999,
            6,
            20,
            [
                30,
                BasicOperationQuestionData(Operation.DIVIDE, (60, 2), 30),
                BasicOperationQuestionData(Operation.DIVIDE, (30, 3), 10),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.DIVIDE, (60, 2), 30),
                        BasicOperationQuestionData(Operation.DIVIDE, (30, 3), 10),
                    ),
                    Unknown.FIRST,
                    10,
                    "Maria puts 60 cards into 2 equal boxes, then splits each box's cards equally "
                    "into 3 bags. How many cards are in each bag?",
                ),
            ],
        ),
        # the first step's answer is the size of each group, the second step's second operand
        (
            1,
            [Operation.ADD, Operation.MULTIPLY],
            [ADD_THEN_MULTIPLY],
            False,
            999,
            6,
            20,
            [
                6,
                BasicOperationQuestionData(Operation.ADD, (2, 4), 6),
                BasicOperationQuestionData(Operation.MULTIPLY, (3, 6), 18),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (2, 4), 6),
                        BasicOperationQuestionData(Operation.MULTIPLY, (3, 6), 18),
                    ),
                    Unknown.SECOND,
                    18,
                    "Each of 3 bags has 2 cards from Maria and 4 from Jamal. "
                    "How many cards are in the bags altogether?",
                ),
            ],
        ),
        (
            1,
            [Operation.SUBTRACT, Operation.DIVIDE],
            [DIVIDE_THEN_SUBTRACT],
            False,
            999,
            6,
            20,
            [
                6,
                BasicOperationQuestionData(Operation.DIVIDE, (24, 4), 6),
                BasicOperationQuestionData(Operation.SUBTRACT, (6, 2), 4),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.DIVIDE, (24, 4), 6),
                        BasicOperationQuestionData(Operation.SUBTRACT, (6, 2), 4),
                    ),
                    Unknown.FIRST,
                    4,
                    "24 cards are put into 4 equal boxes. Maria takes 2 out of one box. "
                    "How many cards are left in that box?",
                ),
            ],
        ),
        # Without a largest number, only the numbers given keep the limits: 3 rows of 4 boxes
        # make 12 boxes, though the largest number of groups is 6.
        (
            1,
            [Operation.MULTIPLY],
            [MULTIPLY_THEN_MULTIPLY_GROUPS],
            False,
            None,
            6,
            20,
            [
                12,
                BasicOperationQuestionData(Operation.MULTIPLY, (3, 4), 12),
                BasicOperationQuestionData(Operation.MULTIPLY, (12, 15), 180),
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.MULTIPLY, (3, 4), 12),
                        BasicOperationQuestionData(Operation.MULTIPLY, (12, 15), 180),
                    ),
                    Unknown.FIRST,
                    180,
                    "Maria stacks 3 rows of boxes with 4 boxes in each row. Each box has 15 cards "
                    "in it. How many cards are in the boxes?",
                ),
            ],
        ),
    ],
)
def test_two_step_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    picks: list[TwoStepShape],
    distinct_answers: bool,
    largest_number: int | None,
    largest_groups: int,
    largest_size: int,
    chosen: list[object],
    expected: list[TwoStepQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each problem's shape is drawn, as ``picks``. Then ``chosen`` lists the draws: for each
    problem, the number its first step carries into its second, then each step, redrawn while the
    problem repeats a problem, or with ``distinct_answers`` an answer; then the object for each
    problem's wording.

    Every pick must be among those offered, as listed in
    ``test_two_step_problems_offer_only_steps_that_repeat_no_number``. The wording takes the first
    two names and each shape's templates from the last. The problems are free response, with no
    wrong answers.
    """
    choices_returns(monkeypatch, picks)
    choice_returns(monkeypatch, chosen)
    sample_first(monkeypatch)

    questions = generate_two_step_problems(
        count,
        operations,
        distinct_answers=distinct_answers,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )

    assert questions == [Question(data, FreeResponse()) for data in expected]


@pytest.mark.parametrize(
    (
        "operations",
        "picks",
        "largest_number",
        "largest_groups",
        "largest_size",
        "chosen",
        "offered",
    ),
    [
        # Three numbers that make at most 7: 7 can't be carried, as nothing is left to add, and
        # 4 is 1 + 3 or 3 + 1, but not 2 + 2. After 1 + 3, only 2 can be added, not 1 or 3.
        (
            [Operation.ADD],
            [ADD_THEN_ADD],
            7,
            6,
            20,
            [
                4,
                BasicOperationQuestionData(Operation.ADD, (1, 3), 4),
                BasicOperationQuestionData(Operation.ADD, (4, 2), 6),
                CARDS,
            ],
            [
                [3, 4, 5, 6],
                [
                    BasicOperationQuestionData(Operation.ADD, (1, 3), 4),
                    BasicOperationQuestionData(Operation.ADD, (3, 1), 4),
                ],
                [BasicOperationQuestionData(Operation.ADD, (4, 2), 6)],
                OBJECTS,
            ],
        ),
        # Equal groups with a part added, within 10: 4 and 9 can't be carried, as 2 groups of 2
        # and 3 groups of 3 repeat a number. After 2 groups of 3, neither 2 nor 3 can be added.
        (
            [Operation.ADD, Operation.MULTIPLY],
            [MULTIPLY_THEN_ADD],
            10,
            6,
            20,
            [
                6,
                BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                BasicOperationQuestionData(Operation.ADD, (6, 4), 10),
                CARDS,
            ],
            [
                [6, 8],
                [
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                    BasicOperationQuestionData(Operation.MULTIPLY, (3, 2), 6),
                ],
                [
                    BasicOperationQuestionData(Operation.ADD, (6, 1), 7),
                    BasicOperationQuestionData(Operation.ADD, (6, 4), 10),
                ],
                OBJECTS,
            ],
        ),
        # Dividing twice within 60, in 2 or 3 groups of at most 5. The first answer can still go
        # past 5, but not to 14, which needs groups of 7. After 30 shared into 2, 15 can only be
        # shared into 3, and 45 shared into 3 isn't offered, as then the 3 would repeat.
        (
            [Operation.DIVIDE],
            [DIVIDE_THEN_DIVIDE],
            60,
            3,
            5,
            [
                15,
                BasicOperationQuestionData(Operation.DIVIDE, (30, 2), 15),
                BasicOperationQuestionData(Operation.DIVIDE, (15, 3), 5),
                CARDS,
            ],
            [
                [4, 6, 8, 9, 10, 12, 15],
                [BasicOperationQuestionData(Operation.DIVIDE, (30, 2), 15)],
                [BasicOperationQuestionData(Operation.DIVIDE, (15, 3), 5)],
                OBJECTS,
            ],
        ),
        # Sharing among what's left of up to 4 friends: the friends are groups, so there are at
        # most 4 to start with, not 20. 4 can't be carried, as 5 - 1 needs 5 friends. After
        # 4 - 2, 4 can't be shared, as the 4 would repeat.
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            [SUBTRACT_THEN_DIVIDE_GROUPS],
            20,
            4,
            4,
            [
                2,
                BasicOperationQuestionData(Operation.SUBTRACT, (4, 2), 2),
                BasicOperationQuestionData(Operation.DIVIDE, (8, 2), 4),
                CARDS,
            ],
            [
                [2, 3],
                [
                    BasicOperationQuestionData(Operation.SUBTRACT, (3, 1), 2),
                    BasicOperationQuestionData(Operation.SUBTRACT, (4, 2), 2),
                ],
                [
                    BasicOperationQuestionData(Operation.DIVIDE, (6, 2), 3),
                    BasicOperationQuestionData(Operation.DIVIDE, (8, 2), 4),
                ],
                OBJECTS,
            ],
        ),
        # Boxes, up to 4, with some given away: no more than 4 to start with, and those boxes
        # hold at most 12 in all, so 3 boxes, 1 given away, hold 2 or 4 each, not 5 or 6.
        (
            [Operation.SUBTRACT, Operation.MULTIPLY],
            [SUBTRACT_THEN_MULTIPLY_GROUPS],
            12,
            4,
            6,
            [
                2,
                BasicOperationQuestionData(Operation.SUBTRACT, (3, 1), 2),
                BasicOperationQuestionData(Operation.MULTIPLY, (2, 4), 8),
                CARDS,
            ],
            [
                [2, 3],
                [
                    BasicOperationQuestionData(Operation.SUBTRACT, (3, 1), 2),
                    BasicOperationQuestionData(Operation.SUBTRACT, (4, 2), 2),
                ],
                [
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 2), 4),
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 4), 8),
                ],
                OBJECTS,
            ],
        ),
        # Bags of up to 4 with some taken out of each: no bag starts with more than 4, so only 2
        # and 3 can be left in each, and 3 is only 4 - 1.
        (
            [Operation.SUBTRACT, Operation.MULTIPLY],
            [SUBTRACT_THEN_MULTIPLY],
            20,
            3,
            4,
            [
                3,
                BasicOperationQuestionData(Operation.SUBTRACT, (4, 1), 3),
                BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                CARDS,
            ],
            [
                [2, 3],
                [BasicOperationQuestionData(Operation.SUBTRACT, (4, 1), 3)],
                [
                    BasicOperationQuestionData(Operation.MULTIPLY, (2, 3), 6),
                    BasicOperationQuestionData(Operation.MULTIPLY, (3, 3), 9),
                ],
                OBJECTS,
            ],
        ),
        # Without a largest number, an added number that counts groups keeps the groups limit, but
        # their sum, carried, needn't: within 3 groups of up to 3, 1 + 3 or 3 + 1 boxes of 2 make
        # 4 boxes. 2 + 3 or 3 + 2 boxes of 2 or 3 would repeat a number, as would 2 + 2.
        (
            [Operation.ADD, Operation.MULTIPLY],
            [ADD_THEN_MULTIPLY_GROUPS],
            None,
            3,
            3,
            [
                4,
                BasicOperationQuestionData(Operation.ADD, (1, 3), 4),
                BasicOperationQuestionData(Operation.MULTIPLY, (4, 2), 8),
                CARDS,
            ],
            [
                [3, 4],
                [
                    BasicOperationQuestionData(Operation.ADD, (1, 3), 4),
                    BasicOperationQuestionData(Operation.ADD, (3, 1), 4),
                ],
                [BasicOperationQuestionData(Operation.MULTIPLY, (4, 2), 8)],
                OBJECTS,
            ],
        ),
    ],
)
def test_two_step_problems_offer_only_steps_that_repeat_no_number(
    operations: list[Operation],
    picks: list[TwoStepShape],
    largest_number: int | None,
    largest_groups: int,
    largest_size: int,
    chosen: list[object],
    offered: list[object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Each draw offers only what can make a problem that repeats none of its given numbers, so no
    problem is drawn again for that. ``offered`` lists what each draw is chosen from: the numbers
    the first step can carry, then the first steps, the second steps, and the objects.
    """
    choices_returns(monkeypatch, picks)
    drawn_from = choice_returns(monkeypatch, chosen)
    sample_first(monkeypatch)

    generate_two_step_problems(
        1,
        operations,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )

    assert drawn_from == offered


@pytest.mark.parametrize(
    ("operations", "largest_number", "expected"),
    [
        # multiplying twice can't be done within 10, either way, so the other six shapes take
        # turns, the two added last after the first four
        (
            [Operation.ADD, Operation.MULTIPLY],
            10,
            [
                ADD_THEN_ADD,
                ADD_THEN_MULTIPLY,
                ADD_THEN_MULTIPLY_GROUPS,
                MULTIPLY_THEN_ADD,
                ADD_THEN_ADDED_TO,
                MULTIPLY_THEN_ADDED_TO,
            ],
        ),
        # within 36 it can, both ways, with 6 problems each, so it takes its turns ahead of the
        # two shapes added last
        (
            [Operation.ADD, Operation.MULTIPLY],
            36,
            [
                ADD_THEN_ADD,
                ADD_THEN_MULTIPLY,
                ADD_THEN_MULTIPLY_GROUPS,
                MULTIPLY_THEN_ADD,
                MULTIPLY_THEN_MULTIPLY,
                MULTIPLY_THEN_MULTIPLY_GROUPS,
            ],
        ),
    ],
)
def test_two_step_problems_draw_only_the_shapes_the_limits_allow(
    operations: list[Operation],
    largest_number: int,
    expected: list[TwoStepShape],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    ``choices`` takes the shapes it's offered in turn, in the bank's order, so the problems'
    shapes show which were offered.
    """
    choices_in_turn(monkeypatch)

    questions = generate_two_step_problems(6, operations, largest_number=largest_number)

    assert [question.data.shape for question in questions] == expected


@pytest.mark.parametrize(
    ("operations", "count", "largest_number"),
    [
        # tiles: 12 answers with the defaults
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 12, 999),
        # Sharing what's left: every answer, the sizes 2 to 20. The last are found by redrawing.
        ([Operation.SUBTRACT, Operation.DIVIDE], 19, 999),
        # adding three numbers within 20: every answer, 6 to 20
        ([Operation.ADD], 15, 20),
        # the shapes that only multiply and divide
        ([Operation.MULTIPLY, Operation.DIVIDE], 12, 999),
    ],
)
def test_random_two_step_problems_have_distinct_answers(
    operations: list[Operation], count: int, largest_number: int
) -> None:
    """A sheet of the most problems the limits allow is produced with no answer repeated."""
    questions = generate_two_step_problems(
        count, operations, distinct_answers=True, largest_number=largest_number
    )
    assert len({question.data.answer for question in questions}) == count


@pytest.mark.parametrize(
    (
        "operations",
        "distinct_answers",
        "up_to",
        "largest_number",
        "largest_groups",
        "largest_size",
        "split_evenly",
        "shapes",
        "expected",
    ),
    [
        # three different numbers that make at most 6: 1, 2 and 3 in any order, with 1 answer
        ([Operation.ADD], False, 1000, 6, 6, 20, False, STRIP_TWO_STEP_SHAPES, 6),
        ([Operation.ADD], True, 1000, 6, 6, 20, False, STRIP_TWO_STEP_SHAPES, 1),
        # 5 is too small for three different numbers
        ([Operation.ADD], False, 1000, 5, 6, 20, False, STRIP_TWO_STEP_SHAPES, 0),
        # two different numbers taken from a whole of at most 6, leaving 1 to 3
        ([Operation.SUBTRACT], False, 1000, 6, 6, 20, False, STRIP_TWO_STEP_SHAPES, 14),
        ([Operation.SUBTRACT], True, 1000, 6, 6, 20, False, STRIP_TWO_STEP_SHAPES, 3),
        # the default largest number: sums from 1 + 2 + 3 to 999, and differences from 1 to
        # 999 - 1 - 2
        ([Operation.ADD], True, 1000, 999, 6, 20, False, STRIP_TWO_STEP_SHAPES, 994),
        ([Operation.SUBTRACT], True, 1000, 999, 6, 20, False, STRIP_TWO_STEP_SHAPES, 996),
        # sharing what's left into 2 groups within 20: 4 to 18 left, each in fewer ways
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            False,
            1000,
            20,
            2,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            64,
        ),
        # more groups, more ways
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            False,
            1000,
            20,
            6,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            143,
        ),
        # its answers, the sizes of each group, 2 to 20
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            True,
            1000,
            999,
            6,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            19,
        ),
        # the least of the shapes'
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            True,
            1000,
            999,
            6,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            19,
        ),
        # every shape adds or subtracts
        ([Operation.MULTIPLY], False, 1000, 999, 6, 20, False, STRIP_TWO_STEP_SHAPES, 0),
        (
            [Operation.MULTIPLY, Operation.DIVIDE],
            False,
            1000,
            999,
            6,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            0,
        ),
        # Split evenly, each shape needs only its share: 6 of each of two shapes. With distinct
        # answers, any shape's answer can be any problem's.
        (
            [Operation.ADD, Operation.SUBTRACT],
            False,
            1000,
            6,
            6,
            20,
            True,
            STRIP_TWO_STEP_SHAPES,
            12,
        ),
        ([Operation.ADD, Operation.SUBTRACT], True, 1000, 6, 6, 20, True, STRIP_TWO_STEP_SHAPES, 1),
        # 2 groups within 12, with a part added: 7 problems, so 7 of each of the five shapes
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            False,
            1000,
            12,
            2,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            7,
        ),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            False,
            1000,
            12,
            2,
            20,
            True,
            STRIP_TWO_STEP_SHAPES,
            35,
        ),
        # capped
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            False,
            20,
            999,
            6,
            20,
            False,
            STRIP_TWO_STEP_SHAPES,
            20,
        ),
        # Every shape, as text only shows them. Multiplying twice within 24, with up to 3 groups:
        # 2 groups of 4 in 3 groups, and 3 groups of 4 in 2, both 24.
        ([Operation.MULTIPLY], False, 1000, 24, 3, 20, False, None, 2),
        ([Operation.MULTIPLY], True, 1000, 24, 3, 20, False, None, 1),
        ([Operation.MULTIPLY], False, 1000, 23, 3, 20, False, None, 0),
        # Dividing twice within 60, with up to 3 groups: 2 then 3 groups, or 3 then 2, with each
        # answer 2 to 10. The first answer can go past 20, up to 30, or there'd be 14.
        ([Operation.DIVIDE], False, 1000, 60, 3, 20, False, None, 18),
        # multiplication and division alone make problems too
        ([Operation.MULTIPLY, Operation.DIVIDE], False, 20, 999, 6, 20, False, None, 20),
        # Multiplying twice can't be done within 10, either way, so it isn't drawn: the least of
        # adding three numbers (66 each way), the sum as the size of each group (6) or as the
        # number of groups (6), and multiplying then adding (6 each way)
        ([Operation.ADD, Operation.MULTIPLY], False, 1000, 10, 6, 20, False, None, 6),
        # split evenly among those six
        ([Operation.ADD, Operation.MULTIPLY], False, 1000, 10, 6, 20, True, None, 36),
        # As above, with each answer at most 5: 4 in each order. The first answer can still go
        # past 5, up to 15, or there'd be only 1, 12 shared into 3, then into 2.
        ([Operation.DIVIDE], False, 1000, 60, 3, 5, False, None, 8),
        # Without a largest number, only the numbers given keep the limits: c x (a x b), with c
        # and a 2 and 3 in either order and b from 4 to 20, has the fewest, 34, though 3 x 20
        # makes 60 in each group. (a x b) x c, with a 2 or 3, has 612.
        ([Operation.MULTIPLY], False, 1000, None, 3, 20, False, None, 34),
    ],
)
def test_count_possible_two_step_problems(
    operations: list[Operation],
    distinct_answers: bool,
    up_to: int,
    largest_number: int | None,
    largest_groups: int,
    largest_size: int,
    split_evenly: bool,
    shapes: frozenset[TwoStepShape] | None,
    expected: int,
) -> None:
    """
    Any one shape may be drawn for every problem, so the count is the least of theirs: its
    problems with no number repeated, or with distinct answers its answers. A shape the limits
    allow no problem of isn't drawn, so it doesn't count. The largest number caps every number,
    the first step's answer too; without it, the limits cap only the numbers given. ``shapes``
    limits the shapes, as a strip diagram's five do.
    """
    possible = count_possible_two_step_problems(
        operations,
        distinct_answers=distinct_answers,
        up_to=up_to,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
        split_evenly=split_evenly,
        shapes=shapes,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "distinct_answers", "count", "largest_number", "shapes", "message"),
    [
        # every shape a strip diagram shows adds or subtracts
        (
            [Operation.MULTIPLY, Operation.DIVIDE],
            False,
            1,
            999,
            STRIP_TWO_STEP_SHAPES,
            "Cannot make 1 different problems: only 0 possible.",
        ),
        (
            [Operation.ADD],
            False,
            7,
            6,
            None,
            "Cannot make 7 different problems: only 6 possible.",
        ),
        (
            [Operation.ADD],
            True,
            2,
            6,
            None,
            "Cannot make 2 problems with different answers: only 1 possible.",
        ),
        # multiplying twice needs at least 2 groups of 3 groups of 4, 24
        (
            [Operation.MULTIPLY],
            False,
            1,
            23,
            None,
            "Cannot make 1 different problems: only 0 possible.",
        ),
    ],
)
def test_two_step_sheet_errors(
    operations: list[Operation],
    distinct_answers: bool,
    count: int,
    largest_number: int,
    shapes: frozenset[TwoStepShape] | None,
    message: str,
) -> None:
    """
    Requesting more problems than the operations and limits allow raises ``ValueError`` saying
    how many.
    """
    with pytest.raises(ValueError) as error:
        generate_two_step_problems(
            count,
            operations,
            distinct_answers=distinct_answers,
            largest_number=largest_number,
            shapes=shapes,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    (
        "count",
        "operations",
        "largest_number",
        "largest_groups",
        "largest_size",
        "chosen",
        "expected",
    ),
    [
        # the defaults, a largest number of 100 and 12 groups: one of each shape, then the sheet
        # is shuffled
        (
            2,
            [Operation.ADD, Operation.SUBTRACT],
            100,
            12,
            20,
            [
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                10,
                BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                CARDS,
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                    ),
                    Unknown.FIRST,
                    12,
                    "A box held 25 cards. Maria took out 5, and then Jamal took out 8. "
                    "How many cards are left in the box?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (4, 6), 10),
                        BasicOperationQuestionData(Operation.ADD, (10, 7), 17),
                    ),
                    Unknown.FIRST,
                    17,
                    "A jar held 4 cards. Maria added 6 more, and then Jamal added 7 more. "
                    "How many cards are in the jar now?",
                ),
            ],
        ),
        # 3 problems split between 2 shapes: the extra goes to the last, sharing what's left,
        # which can share 18 into 9 with up to 12 groups
        (
            3,
            [Operation.SUBTRACT, Operation.DIVIDE],
            100,
            12,
            20,
            [
                18,
                BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                BasicOperationQuestionData(Operation.DIVIDE, (18, 9), 2),
                18,
                BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                BasicOperationQuestionData(Operation.DIVIDE, (18, 3), 6),
                20,
                BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                CARDS,
                CARDS,
                CARDS,
            ],
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                        BasicOperationQuestionData(Operation.DIVIDE, (18, 9), 2),
                    ),
                    Unknown.FIRST,
                    2,
                    "Maria has 24 cards. 6 are in a box, and the rest are in 9 bags with the same "
                    "number in each bag. How many cards are in each bag?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (24, 6), 18),
                        BasicOperationQuestionData(Operation.DIVIDE, (18, 3), 6),
                    ),
                    Unknown.FIRST,
                    6,
                    "Maria had 24 cards and used 6. Maria put the rest into 3 equal groups. "
                    "How many cards are in each group?",
                ),
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.SUBTRACT, (25, 5), 20),
                        BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                    ),
                    Unknown.FIRST,
                    12,
                    "A box held 25 cards. Maria took out 5, and then Jamal took out 8. "
                    "How many cards are left in the box?",
                ),
            ],
        ),
    ],
)
def test_two_step_strip_choice_problems_from_scripted_draws(
    count: int,
    operations: list[Operation],
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    chosen: list[object],
    expected: list[TwoStepQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The shapes are split evenly, then the sheet is shuffled, and each problem is drawn as in
    ``test_two_step_problems_from_scripted_draws``.

    ``sample`` keeps the shapes' order, so any extra problems go to the last, and ``shuffle``
    reverses the sheet and each problem's choices. Each problem's choices are those of
    ``two_step_strip_choices``, tested in ``test_representation``.
    """
    choice_returns(monkeypatch, chosen)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_two_step_strip_choice_problems(
        count,
        operations,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )

    assert questions == [Question(data, two_step_strip_choices(data)) for data in expected]


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "largest_groups"),
    [
        # the most problems allowed, 20, with the defaults
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], 20, 100, 12),
        # every multiplication with a part added within 12 in 2 groups, 7, and as many sums of
        # three numbers
        ([Operation.ADD, Operation.MULTIPLY], 14, 12, 2),
    ],
)
def test_random_two_step_strip_choice_sheets_can_always_be_finished(
    operations: list[Operation], count: int, largest_number: int, largest_groups: int
) -> None:
    """A sheet of the most problems the limits allow is produced, with no problem repeated."""
    questions = generate_two_step_strip_choice_problems(
        count, operations, largest_number=largest_number, largest_groups=largest_groups
    )
    assert len({question.data.steps for question in questions}) == count


@pytest.mark.parametrize(
    ("keep", "expected"),
    [
        # Within 6 the numbers are 1, 2 and 3. Every draw takes the last offered: a sum of 5,
        # its last first step that some number can follow, 3 + 2, and then 1.
        (
            None,
            (
                BasicOperationQuestionData(Operation.ADD, (3, 2), 5),
                BasicOperationQuestionData(Operation.ADD, (5, 1), 6),
            ),
        ),
        # A problem ``keep`` is false of gives way to the first it's true of, with the shuffled
        # order unshuffled: the smallest sum, 3, its first step 1 + 2, then 3.
        (
            lambda data: data.steps[0].operands != (3, 2),
            (
                BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
                BasicOperationQuestionData(Operation.ADD, (3, 3), 6),
            ),
        ),
        # A shape it's false of for every problem isn't drawn, so the turn passes to the next:
        # 1 + (3 + 2)
        (
            lambda data: data.shape != ADD_THEN_ADD,
            (
                BasicOperationQuestionData(Operation.ADD, (3, 2), 5),
                BasicOperationQuestionData(Operation.ADD, (1, 5), 6),
            ),
        ),
    ],
)
def test_two_step_problems_keep(
    keep: Callable[[TwoStepQuestionData], bool] | None,
    expected: tuple[BasicOperationQuestionData, BasicOperationQuestionData],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    ``keep`` leaves problems out, such as those without fair equations to choose from: a draw it
    is false of moves on through a shuffled order of the shape's problems, which ``sample``
    leaves in order. ``choices`` takes the shapes in turn, adding three numbers first.
    """
    choices_in_turn(monkeypatch)
    choose_last(monkeypatch)
    sample_first(monkeypatch)

    questions = generate_two_step_problems(1, [Operation.ADD], largest_number=6, keep=keep)

    assert [question.data.steps for question in questions] == [expected]


@pytest.mark.parametrize(
    ("distinct_answers", "taken", "expected"),
    [
        # (1 + 2) + 3 is already on the sheet, worded, so it's drawn again
        (
            False,
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
                        BasicOperationQuestionData(Operation.ADD, (3, 3), 6),
                    ),
                    Unknown.FIRST,
                    6,
                    "On the sheet already.",
                )
            ],
            TwoStepQuestionData(
                (
                    BasicOperationQuestionData(Operation.ADD, (1, 3), 4),
                    BasicOperationQuestionData(Operation.ADD, (4, 2), 6),
                ),
                Unknown.FIRST,
                6,
                "A jar held 1 card. Maria added 3 more, and then Jamal added 2 more. "
                "How many cards are in the jar now?",
            ),
        ),
        # with distinct answers, (1 + 2) + 3 is drawn again for its answer, as (2 + 3) + 1 makes
        # 6 too
        (
            True,
            [
                TwoStepQuestionData(
                    (
                        BasicOperationQuestionData(Operation.ADD, (2, 3), 5),
                        BasicOperationQuestionData(Operation.ADD, (5, 1), 6),
                    ),
                    Unknown.FIRST,
                    6,
                    "On the sheet already.",
                )
            ],
            TwoStepQuestionData(
                (
                    BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
                    BasicOperationQuestionData(Operation.ADD, (3, 4), 7),
                ),
                Unknown.FIRST,
                7,
                "A jar held 1 card. Maria added 2 more, and then Jamal added 4 more. "
                "How many cards are in the jar now?",
            ),
        ),
    ],
)
def test_two_step_problems_repeat_no_problem_taken(
    distinct_answers: bool,
    taken: list[TwoStepQuestionData],
    expected: TwoStepQuestionData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    No problem repeats one in ``taken``, those already on the sheet, whatever its wording, or
    with distinct answers its answer: such a draw, (1 + 2) + 3, is drawn again. ``chosen`` lists
    both draws, then the object.
    """
    choices_returns(monkeypatch, [ADD_THEN_ADD])
    redrawn = expected.steps
    choice_returns(
        monkeypatch,
        [
            3,
            BasicOperationQuestionData(Operation.ADD, (1, 2), 3),
            BasicOperationQuestionData(Operation.ADD, (3, 3), 6),
            redrawn[0].answer,
            redrawn[0],
            redrawn[1],
            CARDS,
        ],
    )
    sample_first(monkeypatch)

    questions = generate_two_step_problems(
        1,
        [Operation.ADD],
        distinct_answers=distinct_answers,
        largest_number=None,
        largest_given=6,
        taken=taken,
    )

    assert questions == [Question(expected, FreeResponse())]


@pytest.mark.parametrize(
    ("operations", "up_to", "largest_number", "largest_groups", "largest_size", "expected"),
    [
        # with the defaults, capped
        ([Operation.ADD, Operation.SUBTRACT], 20, 999, 6, 20, 20),
        # one operation, with its own mistakes
        ([Operation.SUBTRACT], 20, 999, 6, 20, 20),
        # Multiplication alone, with its wrong sign +. Only the numbers given keep the limits, so
        # the first product may pass them. c x (a x b) has the fewest: c and a from 2 to 6 groups
        # and b from 2 to 20, all different, 340, every one with fair equations. Split evenly,
        # 680.
        ([Operation.MULTIPLY], 999, 999, 6, 20, 680),
        # Within 6 there's no (a ÷ b) ÷ c, so that shape isn't drawn, and of the seven left, the
        # only (a - b) ÷ c, (5 - 1) ÷ 2, makes the fewest, 1. Split evenly, 7.
        ([Operation.SUBTRACT, Operation.DIVIDE], 99, 6, 6, 20, 7),
        # Within 3 every addition adds 1, 2 and 3 in some order, 6 to a shape, each with fair
        # equations; with at most 2 groups of 2, every multiplication repeats a number, so only
        # the two shapes of addition are drawn. Split evenly, 12.
        ([Operation.ADD, Operation.MULTIPLY], 99, 3, 2, 2, 12),
    ],
)
def test_count_possible_two_step_equation_choice_problems(
    operations: list[Operation],
    up_to: int,
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    expected: int,
) -> None:
    """
    As ``count_possible_two_step_problems`` counts with every shape split evenly, of only the
    problems with fair equations to choose from.
    """
    possible = count_possible_two_step_equation_choice_problems(
        operations,
        up_to=up_to,
        largest_number=largest_number,
        largest_groups=largest_groups,
        largest_size=largest_size,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "chosen", "expected"),
    [
        # Two problems split among the eight shapes of - and ÷: with ``sample`` keeping their
        # order, the last two, shuffled.
        (
            [Operation.SUBTRACT, Operation.DIVIDE],
            [
                5,
                BasicOperationQuestionData(Operation.DIVIDE, (20, 4), 5),
                BasicOperationQuestionData(Operation.SUBTRACT, (30, 5), 25),
                8,
                BasicOperationQuestionData(Operation.SUBTRACT, (9, 1), 8),
                BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                CARDS,
                CARDS,
                LAST,
                LAST,
                LAST,
                LAST,
            ],
            [
                (
                    TwoStepQuestionData(
                        (
                            BasicOperationQuestionData(Operation.DIVIDE, (20, 4), 5),
                            BasicOperationQuestionData(Operation.SUBTRACT, (30, 5), 25),
                        ),
                        Unknown.SECOND,
                        25,
                        "A store had 30 cards. A school ordered 20 cards in 4 equal boxes, and "
                        "the store sent the first box. How many cards does the store have left?",
                    ),
                    "c",
                ),
                (
                    TwoStepQuestionData(
                        (
                            BasicOperationQuestionData(Operation.SUBTRACT, (9, 1), 8),
                            BasicOperationQuestionData(Operation.SUBTRACT, (20, 8), 12),
                        ),
                        Unknown.SECOND,
                        12,
                        "A class wants to collect 20 cards. They collected 9, but 1 was lost. "
                        "How many more cards do they need?",
                    ),
                    "c",
                ),
            ],
        ),
    ],
)
def test_two_step_equation_choice_problems_from_scripted_draws(
    operations: list[Operation],
    chosen: list[object],
    expected: list[tuple[TwoStepQuestionData, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The shapes are split evenly, as on Strip Diagram multiple choice, and each problem is drawn
    and worded as in ``test_two_step_problems_from_scripted_draws``. Each problem's choices are
    those of ``two_step_equation_choices`` with the ticked operations and its wording's letter,
    tested in ``test_representation``; ``choice`` takes the last pair of mistakes and set.
    """
    choice_returns(monkeypatch, chosen)
    sample_first(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    questions = generate_two_step_equation_choice_problems(len(expected), operations)

    choose_last(monkeypatch)
    assert questions == [
        Question(data, two_step_equation_choices(data, letter, operations))
        for data, letter in expected
    ]


@pytest.mark.parametrize(
    "operations",
    [
        [Operation.ADD, Operation.SUBTRACT],
        [Operation.SUBTRACT, Operation.DIVIDE],
        [Operation.MULTIPLY, Operation.DIVIDE],
        [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
        [Operation.ADD],
        [Operation.SUBTRACT],
        [Operation.MULTIPLY],
        [Operation.DIVIDE],
    ],
)
def test_random_two_step_equation_choice_sheets_can_always_be_finished(
    operations: list[Operation],
) -> None:
    """
    A sheet of 30 problems is produced with no problem repeated, each with four different
    equations to choose from.
    """
    questions = generate_two_step_equation_choice_problems(30, operations)
    assert len({replace(question.data, question_text=None) for question in questions}) == 30
    assert {len(set(question.response.options)) for question in questions} == {4}


@pytest.mark.parametrize(
    ("operations", "count", "largest_number", "largest_groups", "largest_size", "message"),
    [
        # as counted above
        (
            [Operation.MULTIPLY],
            681,
            999,
            6,
            20,
            "Cannot make 681 different problems: only 680 possible.",
        ),
        (
            [Operation.ADD, Operation.MULTIPLY],
            13,
            3,
            2,
            2,
            "Cannot make 13 different problems: only 12 possible.",
        ),
    ],
)
def test_two_step_equation_choice_sheet_errors(
    operations: list[Operation],
    count: int,
    largest_number: int,
    largest_groups: int,
    largest_size: int,
    message: str,
) -> None:
    with pytest.raises(ValueError) as error:
        generate_two_step_equation_choice_problems(
            count,
            operations,
            largest_number=largest_number,
            largest_groups=largest_groups,
            largest_size=largest_size,
        )
    assert str(error.value) == message


FIVE_WRITTEN: list[WordProblemKind] = [
    (representation, Response.FREE_RESPONSE) for representation in Representation
]
ALL_SEVEN: list[WordProblemKind] = [
    *FIVE_WRITTEN,
    (Representation.NUMBER_LINE, Response.MULTIPLE_CHOICE),
    (Representation.EQUATION, Response.MULTIPLE_CHOICE),
]
TWO_STEP_KINDS: list[WordProblemKind] = [
    (Representation.STRIP, Response.FREE_RESPONSE),
    (Representation.NONE, Response.FREE_RESPONSE),
    (Representation.EQUATION, Response.FREE_RESPONSE),
    (Representation.EQUATION, Response.MULTIPLE_CHOICE),
]
# each representation's answer chosen from numbers
FIVE_NUMBER_CHOICES: list[WordProblemKind] = [
    (representation, Response.NUMBER_CHOICE) for representation in Representation
]


@pytest.mark.parametrize(
    (
        "operations",
        "kinds",
        "two_steps",
        "distinct_answers",
        "largest_number",
        "up_to",
        "expected",
    ),
    [
        # Blocks show numbers up to 599, so their sums run from 2 to 1,198: 1,197, fewer than a
        # strip's 1,997.
        (
            [Operation.ADD],
            [
                (Representation.BLOCKS, Response.FREE_RESPONSE),
                (Representation.STRIP, Response.FREE_RESPONSE),
            ],
            False,
            False,
            999,
            2000,
            1197,
        ),
        # Number lines show only the addition, which the strip shows too, and the strip's
        # multiplication has the fewest: 2 to 6 groups of 2 to 20, 95.
        (
            [Operation.ADD, Operation.MULTIPLY],
            [
                (Representation.NUMBER_LINE, Response.FREE_RESPONSE),
                (Representation.STRIP, Response.FREE_RESPONSE),
            ],
            False,
            False,
            999,
            2000,
            95,
        ),
        # no kind shows multiplication
        (
            [Operation.MULTIPLY],
            [
                (Representation.NUMBER_LINE, Response.FREE_RESPONSE),
                (Representation.BLOCKS, Response.FREE_RESPONSE),
            ],
            False,
            False,
            999,
            2000,
            0,
        ),
        # with distinct answers, the sums 2 to 20 of numbers up to 10, blocks' and text's alike
        (
            [Operation.ADD],
            [
                (Representation.NONE, Response.FREE_RESPONSE),
                (Representation.BLOCKS, Response.FREE_RESPONSE),
            ],
            False,
            True,
            10,
            2000,
            19,
        ),
        # Within 3 every two-step addition adds 1, 2 and 3 in some order, 6 to a shape, each with
        # fair equations to choose from, so the half answered by choosing allows as many as the
        # written half.
        (
            [Operation.ADD],
            [
                (Representation.EQUATION, Response.FREE_RESPONSE),
                (Representation.EQUATION, Response.MULTIPLE_CHOICE),
            ],
            True,
            False,
            3,
            999,
            6,
        ),
        # an answer chosen from numbers counts as a written one: blocks' 1,197 again
        (
            [Operation.ADD],
            [
                (Representation.BLOCKS, Response.NUMBER_CHOICE),
                (Representation.STRIP, Response.NUMBER_CHOICE),
            ],
            False,
            False,
            999,
            2000,
            1197,
        ),
        # Multiplication alone: c x (a x b) has the fewest, 340, every one with fair equations to
        # choose from.
        (
            [Operation.MULTIPLY],
            [
                (Representation.EQUATION, Response.MULTIPLE_CHOICE),
                (Representation.NONE, Response.FREE_RESPONSE),
            ],
            True,
            False,
            999,
            999,
            340,
        ),
    ],
)
def test_count_possible_mixed_word_problems(
    operations: list[Operation],
    kinds: list[WordProblemKind],
    two_steps: bool,
    distinct_answers: bool,
    largest_number: int,
    up_to: int,
    expected: int,
) -> None:
    """
    Any one problem may be drawn as any kind that can show it, so the count is the least that
    any kind allows for any operation it shows, or with two steps any shape it draws, each as on
    a sheet of that kind alone, with up to 6 groups of up to 20. A way of answering that no kind
    can make a problem of allows none.
    """
    possible = count_possible_mixed_word_problems(
        operations,
        kinds,
        up_to=up_to,
        two_steps=two_steps,
        distinct_answers=distinct_answers,
        largest_number=largest_number,
    )
    assert possible == expected


@pytest.mark.parametrize(
    ("operations", "kinds", "count", "expected"),
    [
        # every representation shows addition, so each has 2 of 10
        (
            [Operation.ADD],
            FIVE_WRITTEN,
            10,
            {(representation, Response.FREE_RESPONSE): 2 for representation in Representation},
        ),
        # only the strip shows multiplication
        (
            [Operation.MULTIPLY],
            [
                (Representation.STRIP, Response.FREE_RESPONSE),
                (Representation.NUMBER_LINE, Response.FREE_RESPONSE),
                (Representation.BLOCKS, Response.FREE_RESPONSE),
            ],
            4,
            {(Representation.STRIP, Response.FREE_RESPONSE): 4},
        ),
        # Half are chosen, all equations, the only kind chosen; the written half goes to the
        # strip, which has fewer.
        (
            [Operation.ADD],
            [
                (Representation.STRIP, Response.FREE_RESPONSE),
                (Representation.EQUATION, Response.FREE_RESPONSE),
                (Representation.EQUATION, Response.MULTIPLE_CHOICE),
            ],
            4,
            {
                (Representation.STRIP, Response.FREE_RESPONSE): 2,
                (Representation.EQUATION, Response.MULTIPLE_CHOICE): 2,
            },
        ),
        # Half written, half chosen; the chosen split between the equation and the number.
        (
            [Operation.ADD],
            [
                (Representation.EQUATION, Response.FREE_RESPONSE),
                (Representation.EQUATION, Response.MULTIPLE_CHOICE),
                (Representation.EQUATION, Response.NUMBER_CHOICE),
            ],
            4,
            {
                (Representation.EQUATION, Response.FREE_RESPONSE): 2,
                (Representation.EQUATION, Response.MULTIPLE_CHOICE): 1,
                (Representation.EQUATION, Response.NUMBER_CHOICE): 1,
            },
        ),
        # answers chosen from numbers, shared between the representations
        (
            [Operation.ADD],
            [
                (Representation.STRIP, Response.NUMBER_CHOICE),
                (Representation.BLOCKS, Response.NUMBER_CHOICE),
            ],
            4,
            {
                (Representation.STRIP, Response.NUMBER_CHOICE): 2,
                (Representation.BLOCKS, Response.NUMBER_CHOICE): 2,
            },
        ),
    ],
)
def test_mixed_word_problems_spread_evenly(
    operations: list[Operation],
    kinds: list[WordProblemKind],
    count: int,
    expected: dict[WordProblemKind, int],
) -> None:
    """
    The ways of answering are dealt out evenly, then each problem goes to a kind answered that way
    that can show it, to whichever representation has the fewest so far, those the fewest kinds
    can show first. These cases come out the same whatever is drawn.
    """
    sheet = generate_mixed_word_problems(count, operations, kinds)

    made = Counter((representation, _response(question)) for representation, question in sheet)
    assert made == expected


@pytest.mark.parametrize(
    ("operations", "kinds", "two_steps", "count"),
    [
        # the most problems allowed, 20
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            FIVE_WRITTEN,
            False,
            20,
        ),
        ([Operation.ADD, Operation.SUBTRACT], ALL_SEVEN, False, 20),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            TWO_STEP_KINDS,
            True,
            20,
        ),
        ([Operation.MULTIPLY], TWO_STEP_KINDS, True, 20),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            [*ALL_SEVEN, *FIVE_NUMBER_CHOICES],
            False,
            20,
        ),
        (
            [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE],
            [*TWO_STEP_KINDS, *FIVE_NUMBER_CHOICES[:2], FIVE_NUMBER_CHOICES[4]],
            True,
            20,
        ),
    ],
)
def test_random_mixed_word_problem_sheets_can_always_be_finished(
    operations: list[Operation], kinds: list[WordProblemKind], two_steps: bool, count: int
) -> None:
    """
    A sheet is produced with no problem repeated, across the kinds too, and each problem drawn
    with a representation that can show its operations.
    """
    sheet = generate_mixed_word_problems(count, operations, kinds, two_steps=two_steps)

    assert len({replace(question.data, question_text=None) for _, question in sheet}) == count
    assert all(
        {step.operation for step in _steps(question.data)}
        <= REPRESENTATION_OPERATIONS[representation]
        for representation, question in sheet
    )


@pytest.mark.parametrize("right_share", [0.0, 1.0])
@pytest.mark.parametrize("two_steps", [False, True])
def test_last_choices_on_word_problems(
    two_steps: bool, right_share: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    With a last choice on every question, every kind answered by choosing ends in one: four
    different choices, the last marked right as often as ``EVERY_RIGHT_SHARE`` says, and a
    number to choose is the answer, unless "None of these" is marked and the answer isn't shown.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", right_share)
    kinds = [
        (Representation.STRIP, Response.MULTIPLE_CHOICE),
        (Representation.NUMBER_LINE, Response.MULTIPLE_CHOICE),
        (Representation.EQUATION, Response.MULTIPLE_CHOICE),
        (Representation.NONE, Response.NUMBER_CHOICE),
    ]

    sheet = generate_mixed_word_problems(20, list(Operation), kinds, two_steps=two_steps)

    broken = []
    for representation, question in sheet:
        assert isinstance(question.response, MultipleChoice)
        options = question.response.options
        right = [options[index] for index in question.response.correct_indexes]
        numbers_wrong = representation is Representation.NONE and (
            question.data.answer in options
        ) == (right == [NONE_OF_THESE])
        if (
            len(set(options)) != 4
            or marked_last(question) is not bool(right_share)
            or numbers_wrong
        ):
            broken.append((representation, question))
    assert broken == []


@pytest.mark.parametrize("right_share", [0.0, 1.0])
def test_last_choices_on_arithmetic(right_share: float, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With a last choice on every question, each ends in "None of these", marked right as often
    as ``EVERY_RIGHT_SHARE`` says, and then only without the answer among the numbers.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", right_share)

    questions = generate_basic_operation_questions(20, list(Operation))

    assert {
        (marked_last(question), question.data.answer in question.response.options)
        for question in questions
    } == {(bool(right_share), not right_share)}


@pytest.mark.parametrize(
    ("operations", "two_steps"),
    [
        ([Operation.ADD, Operation.SUBTRACT], False),
        ([Operation.MULTIPLY, Operation.DIVIDE], False),
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], False),
        ([Operation.DIVIDE], False),
        ([Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY, Operation.DIVIDE], True),
        ([Operation.MULTIPLY], True),
    ],
)
def test_random_number_choices(operations: list[Operation], two_steps: bool) -> None:
    """
    Each problem whose answer is chosen from numbers has four different choices, whole numbers
    from 0 up and now and then a last "None of these", and the right one marked: the answer, or
    "None of these" when the answer isn't among the numbers.
    """
    kinds = [(Representation.NONE, Response.NUMBER_CHOICE)]
    sheet = generate_mixed_word_problems(20, operations, kinds, two_steps=two_steps)

    for _, question in sheet:
        assert isinstance(question.response, MultipleChoice)
        options = question.response.options
        numbers = [option for option in options if option != NONE_OF_THESE]
        assert len(set(options)) == 4 and all(
            isinstance(number, int) and number >= 0 for number in numbers
        )
        right = question.data.answer if question.data.answer in numbers else NONE_OF_THESE
        assert [options[index] for index in question.response.correct_indexes] == [right]


@pytest.mark.parametrize(
    ("operations", "kinds", "two_steps", "count", "largest_number"),
    [
        # every answer, the sums 2 to 13 of numbers up to 7, as tiles need
        ([Operation.ADD], FIVE_WRITTEN, False, 12, 7),
        ([Operation.MULTIPLY, Operation.DIVIDE], TWO_STEP_KINDS[:3], True, 12, 999),
    ],
)
def test_random_mixed_word_problems_have_distinct_answers(
    operations: list[Operation],
    kinds: list[WordProblemKind],
    two_steps: bool,
    count: int,
    largest_number: int,
) -> None:
    """With distinct answers, no two problems on a mixed sheet share an answer."""
    sheet = generate_mixed_word_problems(
        count,
        operations,
        kinds,
        two_steps=two_steps,
        distinct_answers=True,
        largest_number=largest_number,
    )
    assert len({question.data.answer for _, question in sheet}) == count


def test_mixed_word_problems_use_every_story_before_repeating_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A mixed sheet is worded in one pass, as a sheet of one kind is, so 14 additions, one for each
    addition story in the bank, use each story once, however they're split among the
    representations. Each kind's problems are worded first too, so the sheet's stories are the
    last 14.
    """
    used: list[str] = []
    fill = word_problems._fill
    monkeypatch.setattr(
        word_problems,
        "_fill",
        lambda template, numbers: used.append(template) or fill(template, numbers),
    )

    generate_mixed_word_problems(len(TEMPLATES[Operation.ADD]), [Operation.ADD], FIVE_WRITTEN)

    assert sorted(used[-len(TEMPLATES[Operation.ADD]) :]) == sorted(TEMPLATES[Operation.ADD])


@pytest.mark.parametrize(
    ("operations", "kinds", "distinct_answers", "count", "largest_number", "message"),
    [
        # the sums 2 to 6 of numbers up to 3
        (
            [Operation.ADD],
            [(Representation.NONE, Response.FREE_RESPONSE)],
            False,
            6,
            3,
            "Cannot make 6 different problems: only 5 possible.",
        ),
        (
            [Operation.ADD],
            [
                (Representation.NONE, Response.FREE_RESPONSE),
                (Representation.EQUATION, Response.MULTIPLE_CHOICE),
            ],
            True,
            4,
            999,
            "Multiple choice answers are letters, so they can't be distinct answers.",
        ),
        (
            [Operation.ADD],
            [(Representation.STRIP, Response.NUMBER_CHOICE)],
            True,
            4,
            999,
            "Multiple choice answers are letters, so they can't be distinct answers.",
        ),
    ],
)
def test_mixed_word_problem_sheet_errors(
    operations: list[Operation],
    kinds: list[WordProblemKind],
    distinct_answers: bool,
    count: int,
    largest_number: int,
    message: str,
) -> None:
    """
    Requesting more problems than the kinds allow, or distinct answers from choices, raises
    ``ValueError``.
    """
    with pytest.raises(ValueError) as error:
        generate_mixed_word_problems(
            count,
            operations,
            kinds,
            distinct_answers=distinct_answers,
            largest_number=largest_number,
        )
    assert str(error.value) == message


def _steps(
    data: BasicOperationQuestionData | TwoStepQuestionData,
) -> tuple[BasicOperationQuestionData, ...]:
    """Return the problem's steps: its two for a two-step problem, or else the problem itself."""
    return data.steps if isinstance(data, TwoStepQuestionData) else (data,)


def _response(question: WordProblemQuestion) -> Response:
    """
    Return how the problem is answered: in writing, by choosing its representation, or by
    choosing its answer from numbers.
    """
    if not isinstance(question.response, MultipleChoice):
        return Response.FREE_RESPONSE
    if isinstance(question.response.options[0], int):
        return Response.NUMBER_CHOICE
    return Response.MULTIPLE_CHOICE
