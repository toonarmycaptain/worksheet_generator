"""
Tests for the odd and even question generator.

``test_questions`` scripts ``random``, so each case lists the questions that must be produced. The
names come from ``tests.data``, standing in for the bank, and stories are taken from the end of
their banks. These functions are replaced:

- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked,
  pictures and numbers shown, and a multiple-choice question's correct option, come out last, and
  its wrong options reversed.
- ``random.choice`` returns the picks listed in the case, in order. A pick that is not among its
  call's items raises ``ValueError``. For each question, before any digits:
  - count pictures: the count, then the kind of object; drawing: the same;
  - which picture: the parity asked, with a written question how many pictures to circle, then
    the kind of object;
  - which number: the parity asked, with a written question how many numbers to circle and how
    many wrong numbers have the asked parity's other digits, then each number's digits, first to
    last, the right ones first;
  - statement, with choices: the true statement, the wrong statements and the digits they name,
    in the order of ``_wrong_statements``, then the one with the right parity of its three;
  - which list: the story, the parity asked, how many numbers to circle, then each number's
    digits, first to last;
  - missing digit: the parity asked, with choices the right digit;
  - story: the story.
- ``random.sample`` returns the samples listed, in order, the first being the dealing of names.
- ``random.randint`` returns the numbers drawn: a count's digits' number, a number in a
  question, how many wrong splits have more pairs than the right one.
- ``random.random`` decides, below the share a test names, whether a question's right number has
  the other digits of the other parity (below a half), whether a number is 0 (below a third),
  whether a story asks "any left?" (below a half), whether a story's choices are yes or no with
  the reason (below a half), and whether a wrong split drops the one left over (below a half).
- ``random.randrange`` returns the position 0 takes.

``test_questions_meet_the_rules`` runs the generator for real and checks every question against
the rules it promises.
"""

from collections.abc import Sequence
from typing import Any

import pytest

from core.drawn_objects import DrawnObject
from core.odd_even.contexts import NUMBERED_STORIES, PAIR_STORIES, NumberedStory
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    OddEvenQuestion,
    PairsAnswer,
    Parity,
    ParityAnswer,
    QuestionType,
    RowQuestionData,
    Statement,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
    Wording,
    parity,
)
from core.odd_even.generator import (
    _digit_count,
    _number,
    _of_parity,
    _ones_digits,
    _wrong_lists,
    generate_odd_even_questions,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.data import NAMES
from tests.helpers import (
    choice_returns,
    randint_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_returns,
)

EVEN, ODD = Parity
PARITY, DIVISIBLE, DIVIDED = Wording
(
    PAIR_UP,
    IN_PAIRS,
    DRAW,
    BLOCKS,
    WHICH_PICTURE,
    ROW,
    STATEMENT,
    WHICH_NUMBER,
    WHICH_LIST,
    MISSING_DIGIT,
    STORY,
) = QuestionType
JERSEYS = NUMBERED_STORIES[-1]  # largest 99, can carry 0
CLASS = PAIR_STORIES[-1]  # "{name}'s class has {n} students. They pair up for a game."; up to 40
DEALT = list(NAMES)  # the first sample: how the names are dealt, so "Ana" comes first


@pytest.mark.parametrize(
    (
        "question_types",
        "count",
        "largest_number",
        "include_zero",
        "multiple_choice",
        "chosen",
        "sampled",
        "drawn",
        "randoms",
        "ranged",
        "expected",
    ),
    [
        (
            # loose objects, written: the count and the kind
            [PAIR_UP],
            1,
            999,
            False,
            False,
            [7, DrawnObject.TRUCK],
            [DEALT],
            [],
            [],
            [],
            [
                Question(
                    CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # objects in two rows
            [IN_PAIRS],
            1,
            999,
            False,
            False,
            [14, DrawnObject.CAR],
            [DEALT],
            [],
            [],
            [],
            [
                Question(
                    CountPictureQuestionData(DrawnObject.CAR, 14, True, (14, EVEN)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # draw a number of counters; with choices ticked it is the same
            [DRAW],
            1,
            999,
            False,
            True,
            [15, DrawnObject.COUNTER],
            [DEALT],
            [],
            [],
            [],
            [Question(DrawQuestionData(DrawnObject.COUNTER, 15, ODD), FreeResponse())],
        ),
        (
            # base-ten blocks
            [BLOCKS],
            1,
            999,
            False,
            False,
            [],
            [DEALT],
            [37],
            [],
            [],
            [Question(BlocksQuestionData(37, (37, ODD)), FreeResponse())],
        ),
        (
            # four types of 4 problems, shared evenly and dealt from the last ticked: blocks,
            # draw, blocks, draw
            [DRAW, BLOCKS],
            4,
            999,
            False,
            False,
            [12, DrawnObject.COUNTER, 15, DrawnObject.STAR],
            [DEALT],
            [37, 52],
            [],
            [],
            [
                Question(BlocksQuestionData(37, (37, ODD)), FreeResponse()),
                Question(DrawQuestionData(DrawnObject.COUNTER, 12, EVEN), FreeResponse()),
                Question(BlocksQuestionData(52, (52, EVEN)), FreeResponse()),
                Question(DrawQuestionData(DrawnObject.STAR, 15, ODD), FreeResponse()),
            ],
        ),
        (
            # a question that repeats one on the sheet is drawn again
            [BLOCKS],
            2,
            999,
            False,
            False,
            [],
            [DEALT],
            [37, 37, 52],
            [],
            [],
            [
                Question(BlocksQuestionData(37, (37, ODD)), FreeResponse()),
                Question(BlocksQuestionData(52, (52, EVEN)), FreeResponse()),
            ],
        ),
        (
            # after 50 draws that repeat it, the repeat stays: the numbers leave no other
            [BLOCKS],
            2,
            10,
            False,
            False,
            [],
            [DEALT],
            [10] * 52,
            [],
            [],
            [
                Question(BlocksQuestionData(10, (10, EVEN)), FreeResponse()),
                Question(BlocksQuestionData(10, (10, EVEN)), FreeResponse()),
            ],
        ),
        (
            # which picture, lettered: one odd count among three even, none of them in two rows
            [WHICH_PICTURE],
            1,
            999,
            False,
            True,
            [ODD, DrawnObject.STAR],
            [DEALT, [5], [8, 12, 20]],
            [],
            [0.9],
            [],
            [
                Question(
                    WhichPictureQuestionData(DrawnObject.STAR, (20, 12, 8, 5), False, ODD, (3,)),
                    MultipleChoice((20, 12, 8, 5), frozenset({3})),
                )
            ],
        ),
        (
            # lettered, in two rows, asking for the even one of three odd counts
            [WHICH_PICTURE],
            1,
            999,
            False,
            True,
            [EVEN, DrawnObject.HOUSE],
            [DEALT, [6], [3, 11, 25]],
            [],
            [0.1],
            [],
            [
                Question(
                    WhichPictureQuestionData(DrawnObject.HOUSE, (25, 11, 3, 6), True, EVEN, (3,)),
                    MultipleChoice((25, 11, 3, 6), frozenset({3})),
                )
            ],
        ),
        (
            # written: two of the four pictures to circle
            [WHICH_PICTURE],
            1,
            999,
            False,
            False,
            [EVEN, 2, DrawnObject.STAR],
            [DEALT, [4, 18], [7, 9]],
            [],
            [0.9],
            [],
            [
                Question(
                    WhichPictureQuestionData(DrawnObject.STAR, (9, 7, 18, 4), False, EVEN, (2, 3)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # a row of ten numbers, with 0 not allowed
            [ROW],
            1,
            999,
            False,
            False,
            [],
            [DEALT, [305, 18, 7, 640, 91, 52, 8, 777, 400, 3]],
            [],
            [],
            [],
            [
                Question(
                    RowQuestionData(
                        (305, 18, 7, 640, 91, 52, 8, 777, 400, 3),
                        (ODD, EVEN, ODD, EVEN, ODD, EVEN, EVEN, ODD, EVEN, ODD),
                    ),
                    FreeResponse(),
                )
            ],
        ),
        (
            # 0 allowed and drawn: it takes the place of the fifth number
            [ROW],
            1,
            999,
            True,
            False,
            [],
            [DEALT, [305, 18, 7, 640, 91, 52, 8, 777, 400, 3]],
            [],
            [0.1],
            [4],
            [
                Question(
                    RowQuestionData(
                        (305, 18, 7, 640, 0, 52, 8, 777, 400, 3),
                        (ODD, EVEN, ODD, EVEN, EVEN, EVEN, EVEN, ODD, EVEN, ODD),
                    ),
                    FreeResponse(),
                )
            ],
        ),
        (
            # 0 allowed but not drawn
            [ROW],
            1,
            999,
            True,
            False,
            [],
            [DEALT, [305, 18, 7, 640, 91, 52, 8, 777, 400, 3]],
            [],
            [0.9],
            [],
            [
                Question(
                    RowQuestionData(
                        (305, 18, 7, 640, 91, 52, 8, 777, 400, 3),
                        (ODD, EVEN, ODD, EVEN, ODD, EVEN, EVEN, ODD, EVEN, ODD),
                    ),
                    FreeResponse(),
                )
            ],
        ),
        (
            # a statement, written
            [STATEMENT],
            1,
            9999,
            False,
            False,
            [],
            [DEALT],
            [4137],
            [],
            [],
            [Question(StatementQuestionData(4137, ODD), FreeResponse())],
        ),
        (
            # a statement for 125, lettered, as an exam's: the true one, a false reason for odd,
            # divisible by 5, a rule's false fact, a hundreds digit that agrees, a tens digit that
            # doesn't, and a true tens digit for even. Two choices say even and two say odd.
            [STATEMENT],
            1,
            999,
            False,
            True,
            [
                Statement(ODD, 0, 2, False, PARITY),
                Statement(ODD, None, 2, True, DIVIDED),
                5,
                DIVISIBLE,
                Statement(EVEN, 0, 2, True, PARITY),
                Statement(EVEN, None, 2, False, DIVISIBLE),
                2,
                DIVISIBLE,
                1,
                PARITY,
                1,
                DIVISIBLE,
                Statement(ODD, 2, 2, False, DIVISIBLE),
            ],
            [
                DEALT,
                [
                    Statement(EVEN, None, 5, True, DIVISIBLE),
                    Statement(EVEN, None, 2, False, DIVISIBLE),
                ],
            ],
            [125],
            [],
            [],
            [
                Question(
                    StatementQuestionData(125, ODD),
                    MultipleChoice(
                        (
                            Statement(EVEN, None, 2, False, DIVISIBLE),
                            Statement(EVEN, None, 5, True, DIVISIBLE),
                            Statement(ODD, 2, 2, False, DIVISIBLE),
                            Statement(ODD, 0, 2, False, PARITY),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # 11 has no other digit of the other parity, and no divisor of 3, 5, 9 or 10, so a
            # divisor claim names any of them
            [STATEMENT],
            1,
            999,
            False,
            True,
            [
                Statement(ODD, 0, 2, False, DIVISIBLE),
                Statement(ODD, None, 2, True, DIVIDED),
                3,
                DIVIDED,
                Statement(EVEN, None, 2, True, DIVISIBLE),
                Statement(EVEN, 0, 2, False, DIVISIBLE),
                1,
                PARITY,
                Statement(ODD, None, 2, True, DIVIDED),
            ],
            [
                DEALT,
                [Statement(EVEN, None, 3, True, DIVIDED), Statement(EVEN, 0, 2, False, DIVISIBLE)],
            ],
            [11],
            [],
            [],
            [
                Question(
                    StatementQuestionData(11, ODD),
                    MultipleChoice(
                        (
                            Statement(EVEN, 0, 2, False, DIVISIBLE),
                            Statement(EVEN, None, 3, True, DIVIDED),
                            Statement(ODD, None, 2, True, DIVIDED),
                            Statement(ODD, 0, 2, False, DIVISIBLE),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # 27 has no other digit of its own parity, so the one wrong statement with its parity
            # is the tens digit: false for odd, true for even
            [STATEMENT],
            1,
            999,
            False,
            True,
            [
                Statement(ODD, 0, 2, False, DIVISIBLE),
                Statement(ODD, 0, 2, True, DIVISIBLE),
                9,
                DIVIDED,
                Statement(EVEN, None, 2, True, DIVIDED),
                Statement(EVEN, 0, 2, False, PARITY),
                1,
                PARITY,
                1,
                PARITY,
                Statement(ODD, 1, 2, False, PARITY),
            ],
            [
                DEALT,
                [Statement(EVEN, None, 9, True, DIVIDED), Statement(EVEN, 1, 2, True, PARITY)],
            ],
            [27],
            [],
            [],
            [
                Question(
                    StatementQuestionData(27, ODD),
                    MultipleChoice(
                        (
                            Statement(EVEN, 1, 2, True, PARITY),
                            Statement(EVEN, None, 9, True, DIVIDED),
                            Statement(ODD, 1, 2, False, PARITY),
                            Statement(ODD, 0, 2, False, DIVISIBLE),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # which number, lettered, as an exam's: 205 has even other digits and is the one odd
            # number, 350 has odd digits like the wrong numbers' first digit
            [WHICH_NUMBER],
            1,
            999,
            False,
            True,
            [ODD, 2, 0, 5, 3, 5, 0, 1, 6, 8, 5, 1, 4],
            [DEALT, [5], [0, 8, 4]],
            [205],
            [0.0],
            [0],
            [
                Question(
                    WhichNumberQuestionData((514, 168, 350, 205), ODD, (205,)),
                    MultipleChoice((514, 168, 350, 205), frozenset({3})),
                )
            ],
        ),
        (
            # written: two of six even numbers to circle, the first right number free in its
            # digits, the second with odd tens; two wrong numbers with even tens
            [WHICH_NUMBER],
            1,
            99,
            False,
            False,
            [EVEN, 2, 2, 6, 4, 7, 0, 8, 1, 2, 3, 4, 5, 1, 9],
            [DEALT, [4, 0], [1, 3, 5, 9]],
            [37],
            [0.9, 0.0],
            [3],
            [
                Question(
                    WhichNumberQuestionData((19, 45, 23, 81, 70, 64), EVEN, (70, 64)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # 0 allowed and drawn: it takes the place of 46, an even number
            [WHICH_NUMBER],
            1,
            99,
            True,
            True,
            [EVEN, 4, 6, 2, 1, 5, 3, 9, 7],
            [DEALT, [6], [1, 3, 7]],
            [37],
            [0.9, 0.1],
            [3],
            [
                Question(
                    WhichNumberQuestionData((97, 53, 21, 0), EVEN, (0,)),
                    MultipleChoice((97, 53, 21, 0), frozenset({3})),
                )
            ],
        ),
        (
            # 0 allowed and drawn, but the place it would take holds an odd number
            [WHICH_NUMBER],
            1,
            99,
            True,
            True,
            [EVEN, 4, 6, 2, 1, 5, 3, 9, 7],
            [DEALT, [6], [1, 3, 7]],
            [37],
            [0.9, 0.1],
            [0],
            [
                Question(
                    WhichNumberQuestionData((97, 53, 21, 46), EVEN, (46,)),
                    MultipleChoice((97, 53, 21, 46), frozenset({3})),
                )
            ],
        ),
        (
            # a list of jerseys, written: the numbers on them reversed, the right ones ascending
            [WHICH_LIST],
            1,
            99,
            False,
            False,
            [JERSEYS, ODD, 3, 2, 1, 2, 5, 3, 3, 1, 0, 5, 2, 7, 8],
            [DEALT, [1, 5, 3], [0, 2, 8]],
            [21, 25, 33, 5, 52, 78],
            [],
            [],
            [
                Question(
                    WhichListQuestionData(
                        JERSEYS, "Ana", (78, 52, 10, 33, 25, 21), ODD, (21, 25, 33)
                    ),
                    FreeResponse(),
                )
            ],
        ),
        (
            # lettered, as an exam's: the right three and a trap, one right and two traps,
            # and every trap
            [WHICH_LIST],
            1,
            99,
            False,
            True,
            [JERSEYS, ODD, 3, 2, 1, 2, 5, 3, 3, 1, 0, 5, 2, 7, 8],
            [
                DEALT,
                [1, 5, 3],
                [0, 2, 8],
                [25, 21, 33],
                [52, 10, 78],
                [(21, 25, 33, 52), (21, 33), (10, 52, 78)],
            ],
            [21, 25, 33, 5, 52, 78],
            [],
            [],
            [
                Question(
                    WhichListQuestionData(
                        JERSEYS, "Ana", (78, 52, 10, 33, 25, 21), ODD, (21, 25, 33)
                    ),
                    MultipleChoice(
                        ((10, 52, 78), (21, 33), (21, 25, 33, 52), (21, 25, 33)), frozenset({3})
                    ),
                )
            ],
        ),
        (
            # 0 allowed and drawn, for even: it takes the first right number's place
            [WHICH_LIST],
            1,
            99,
            True,
            False,
            [JERSEYS, EVEN, 2, 4, 2, 7, 6, 2, 1, 4, 3, 6, 7, 8, 9],
            [DEALT, [2, 6], [1, 3, 7, 9]],
            [40, 71, 12, 34, 56, 78],
            [0.1],
            [],
            [
                Question(
                    WhichListQuestionData(JERSEYS, "Ana", (89, 67, 43, 21, 76, 0), EVEN, (0, 76)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # for odd: it takes the last wrong number's place
            [WHICH_LIST],
            1,
            99,
            True,
            False,
            [JERSEYS, ODD, 2, 2, 1, 3, 3, 1, 0, 3, 2, 5, 4, 7, 8],
            [DEALT, [1, 3], [0, 2, 4, 8]],
            [25, 38, 5, 33, 71, 66],
            [0.1],
            [],
            [
                Question(
                    WhichListQuestionData(JERSEYS, "Ana", (0, 54, 32, 10, 33, 21), ODD, (21, 33)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # 0 allowed but not drawn
            [WHICH_LIST],
            1,
            99,
            True,
            False,
            [JERSEYS, ODD, 2, 2, 1, 3, 3, 1, 0, 3, 2, 5, 4, 7, 8],
            [DEALT, [1, 3], [0, 2, 4, 8]],
            [25, 38, 5, 33, 71, 66],
            [0.9],
            [],
            [
                Question(
                    WhichListQuestionData(JERSEYS, "Ana", (78, 54, 32, 10, 33, 21), ODD, (21, 33)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # a missing digit, written: the answer is every digit of the parity
            [MISSING_DIGIT],
            1,
            999,
            False,
            False,
            [ODD],
            [DEALT],
            [52],
            [],
            [],
            [
                Question(
                    MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)),
                    FreeResponse(),
                )
            ],
        ),
        (
            # lettered: 7 and three even digits, ascending
            [MISSING_DIGIT],
            1,
            999,
            False,
            True,
            [ODD, 7],
            [DEALT, [6, 0, 4]],
            [52],
            [],
            [],
            [
                Question(
                    MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)),
                    MultipleChoice((0, 4, 6, 7), frozenset({3})),
                )
            ],
        ),
        (
            # for even, with the right digit among the odd ones
            [MISSING_DIGIT],
            1,
            999,
            False,
            True,
            [EVEN, 4],
            [DEALT, [9, 1, 5]],
            [7],
            [],
            [],
            [
                Question(
                    MissingDigitQuestionData(7, EVEN, (0, 2, 4, 6, 8)),
                    MultipleChoice((1, 4, 5, 9), frozenset({1})),
                )
            ],
        ),
        (
            # a story, written: asking whether every one has a partner, of 23
            [STORY],
            1,
            999,
            False,
            False,
            [CLASS],
            [DEALT],
            [23],
            [0.9],
            [],
            [Question(StoryQuestionData(CLASS, "Ana", 23, False, False), FreeResponse())],
        ),
        (
            # asking whether any is left over
            [STORY],
            1,
            999,
            False,
            False,
            [CLASS],
            [DEALT],
            [23],
            [0.1],
            [],
            [Question(StoryQuestionData(CLASS, "Ana", 23, True, True), FreeResponse())],
        ),
        (
            # lettered, yes or no with a parity: three wrong choices, each other pair
            [STORY],
            1,
            999,
            False,
            True,
            [CLASS],
            [DEALT],
            [23],
            [0.1, 0.1],
            [],
            [
                Question(
                    StoryQuestionData(CLASS, "Ana", 23, True, True),
                    MultipleChoice(
                        (
                            ParityAnswer(False, ODD),
                            ParityAnswer(False, EVEN),
                            ParityAnswer(True, EVEN),
                            ParityAnswer(True, ODD),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # lettered, yes or no with how the group splits: one wrong split with more pairs, two
            # with fewer
            [STORY],
            1,
            999,
            False,
            True,
            [CLASS],
            [DEALT, [(12, 0)], [(10, 3), (10, 0)]],
            [23, 1],
            [0.9, 0.9, 0.9],
            [],
            [
                Question(
                    StoryQuestionData(CLASS, "Ana", 23, False, False),
                    MultipleChoice(
                        (
                            PairsAnswer(True, 10, 0),
                            PairsAnswer(False, 10, 3),
                            PairsAnswer(True, 12, 0),
                            PairsAnswer(False, 11, 1),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # a split that drops the one left over takes the place of the second wrong split
            [STORY],
            1,
            999,
            False,
            True,
            [CLASS],
            [DEALT, [(12, 0)], [(10, 3), (10, 0)]],
            [23, 1],
            [0.9, 0.9, 0.1],
            [1],
            [
                Question(
                    StoryQuestionData(CLASS, "Ana", 23, False, False),
                    MultipleChoice(
                        (
                            PairsAnswer(True, 10, 0),
                            PairsAnswer(True, 11, 0),
                            PairsAnswer(True, 12, 0),
                            PairsAnswer(False, 11, 1),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
    ],
)
def test_questions(
    monkeypatch: pytest.MonkeyPatch,
    question_types: list[QuestionType],
    count: int,
    largest_number: int,
    include_zero: bool,
    multiple_choice: bool,
    chosen: list[Any],
    sampled: list[list[Any]],
    drawn: list[int],
    randoms: list[float],
    ranged: list[int],
    expected: list[OddEvenQuestion],
) -> None:
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    reverse_shuffle(monkeypatch)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    randint_returns(monkeypatch, drawn)
    random_returns(monkeypatch, randoms)
    randrange_returns(monkeypatch, ranged)
    questions = generate_odd_even_questions(
        count,
        question_types,
        largest_number=largest_number,
        include_zero=include_zero,
        multiple_choice=multiple_choice,
    )
    assert questions == expected


@pytest.mark.parametrize(
    ("question_type", "largest_number", "expected"),
    [
        (PAIR_UP, 10, range(2, 11)),
        (IN_PAIRS, 20, range(2, 21)),
        (DRAW, 40, range(2, 41)),
        (PAIR_UP, 999, range(2, 41)),
        (IN_PAIRS, 1_000_000, range(2, 41)),
    ],
)
def test_picture_counts_stop_at_the_smaller_of_the_largest_number_and_40(
    monkeypatch: pytest.MonkeyPatch,
    question_type: QuestionType,
    largest_number: int,
    expected: range,
) -> None:
    """
    The count of objects is drawn from 2 up to the largest number, or 40, the most a picture
    shows.
    """
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    offered = choice_returns(monkeypatch, [2, DrawnObject.BALL])
    sample_returns(monkeypatch, [DEALT])

    generate_odd_even_questions(1, [question_type], largest_number=largest_number)

    assert offered[0] == expected


@pytest.mark.parametrize(
    ("question_type", "multiple_choice", "chosen", "sampled", "randoms"),
    [
        (PAIR_UP, False, [7, DrawnObject.TRUCK], [DEALT], []),
        (IN_PAIRS, False, [14, DrawnObject.CAR], [DEALT], []),
        (WHICH_PICTURE, True, [ODD, DrawnObject.STAR], [DEALT, [5], [8, 12, 20]], [0.9]),
    ],
)
def test_pictures_offer_every_kind_of_object(
    monkeypatch: pytest.MonkeyPatch,
    question_type: QuestionType,
    multiple_choice: bool,
    chosen: list[Any],
    sampled: list[list[Any]],
    randoms: list[float],
) -> None:
    """
    A picture to count or choose from draws its kind from every ``DrawnObject``, in the enum's
    order.

    - ``random.choice``: the count or the parity asked, then the kind; records what it was offered.
    - ``random.sample``: the names dealt, then for which picture its counts.
    - ``random.random``: for which picture, loose rather than in two rows.
    """
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    offered = choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, sampled)
    random_returns(monkeypatch, randoms)

    generate_odd_even_questions(
        1, [question_type], largest_number=999, multiple_choice=multiple_choice
    )

    assert offered[-1] == tuple(DrawnObject)


@pytest.mark.parametrize(
    ("question_type", "largest_number", "chosen", "drawn", "expected"),
    [
        (BLOCKS, 10, [], [10], [(10, 10)]),
        (BLOCKS, 500, [], [500], [(10, 500)]),
        (BLOCKS, 1_000_000, [], [999], [(10, 999)]),
        (STATEMENT, 10, [], [10], [(10, 10)]),
        (STATEMENT, 1_000_000, [], [999_999], [(10, 1_000_000)]),
        (MISSING_DIGIT, 19, [ODD], [1], [(1, 1)]),
        (MISSING_DIGIT, 1_000_000, [ODD], [99_999], [(1, 99_999)]),
        # the class story's group is at most 40; the school band's, 999
        (STORY, 999, [CLASS], [40], [(6, 40)]),
        (STORY, 10, [CLASS], [10], [(6, 10)]),
        (STORY, 1_000_000, [PAIR_STORIES[-4]], [999], [(6, 999)]),
    ],
)
def test_numbers_are_drawn_between_the_limits(
    monkeypatch: pytest.MonkeyPatch,
    question_type: QuestionType,
    largest_number: int,
    chosen: list[Any],
    drawn: list[int],
    expected: list[tuple[int, int]],
) -> None:
    """
    Blocks go from 10 up to the largest number or 999, statements from 10 up to the largest
    number, a missing digit's other digits from 1 up to the number that leaves room for any ones
    digit, and a story's group from 6 up to the largest number or the story's own limit.
    """
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    choice_returns(monkeypatch, chosen)
    sample_returns(monkeypatch, [DEALT])
    random_returns(monkeypatch, [0.9])
    bounds = randint_returns(monkeypatch, drawn)

    generate_odd_even_questions(1, [question_type], largest_number=largest_number)

    assert bounds == expected


@pytest.mark.parametrize(
    ("story", "largest_number", "expected"),
    [
        # goodie bags carry class numbers, at most 40
        (NUMBERED_STORIES[-5], 1_000_000, [(1, 40)] * 6),
        # theater seats go up to 60, so the sheet's 50 is the limit
        (NUMBERED_STORIES[-17], 50, [(1, 50)] * 6),
    ],
)
def test_a_list_keeps_to_the_smaller_of_its_storys_and_the_sheets_largest_number(
    monkeypatch: pytest.MonkeyPatch,
    story: NumberedStory,
    largest_number: int,
    expected: list[tuple[int, int]],
) -> None:
    """
    Each of a numbered story's six numbers draws its digit count from 1 up to the smaller of the
    story's ``largest`` and the sheet's largest number.

    - ``random.choice``: the story, odd, three right numbers, then each number's tens digit and
      its ones digit, giving 21, 35, 13, 30, 12 and 38.
    - ``random.sample``: the names dealt, then the right numbers' ones digits and the others'.
    - ``random.randint``: each number's digit count, two digits each; records the bounds.
    - ``random.shuffle``: reverses.
    """
    monkeypatch.setattr("core.odd_even.generator.NAMES", NAMES)
    reverse_shuffle(monkeypatch)
    choice_returns(monkeypatch, [story, ODD, 3, 2, 1, 3, 5, 1, 3, 3, 0, 1, 2, 3, 8])
    sample_returns(monkeypatch, [DEALT, [1, 5, 3], [0, 2, 8]])
    bounds = randint_returns(monkeypatch, [21, 35, 13, 30, 12, 38])

    generate_odd_even_questions(1, [WHICH_LIST], largest_number=largest_number)

    assert bounds == expected


@pytest.mark.parametrize(
    ("largest", "drawn", "expected"),
    [
        (999, 205, 3),
        (999, 7, 1),
        (999, 99, 2),
        (999, 100, 3),
        # a 2-digit number up to 19 can end in each digit; a 3-digit number up to 100 can't
        (19, 15, 2),
        (18, 15, 1),
        (10, 10, 1),
        (100, 100, 2),
        (1_000_000, 1_000_000, 6),
    ],
)
def test_digit_count(
    monkeypatch: pytest.MonkeyPatch, largest: int, drawn: int, expected: int
) -> None:
    """
    A number drawn from 1 to the largest has its digit count, one fewer when fewer than 10
    numbers up to the largest have that many.
    """
    randint_returns(monkeypatch, [drawn])
    assert _digit_count(largest) == expected


@pytest.mark.parametrize(
    ("numbers", "kind", "expected"),
    [
        (range(2, 41), EVEN, range(2, 41, 2)),
        (range(2, 41), ODD, range(3, 41, 2)),
        (range(3, 41), ODD, range(3, 41, 2)),
        (range(3, 41), EVEN, range(4, 41, 2)),
    ],
)
def test_of_parity(numbers: range, kind: Parity, expected: range) -> None:
    """The numbers of a range with the parity, as a range in steps of 2."""
    assert _of_parity(numbers, kind) == expected


@pytest.mark.parametrize(
    ("kind", "digits", "expected"),
    [
        (EVEN, 1, (2, 4, 6, 8)),
        (EVEN, 2, (0, 2, 4, 6, 8)),
        (ODD, 1, (1, 3, 5, 7, 9)),
        (ODD, 3, (1, 3, 5, 7, 9)),
    ],
)
def test_ones_digits(kind: Parity, digits: int, expected: tuple[int, ...]) -> None:
    """A number can end in each digit of its parity, but 0 ends only a longer number."""
    assert _ones_digits(kind, digits) == expected


@pytest.mark.parametrize(
    ("digits", "ones", "largest", "others", "chosen", "expected"),
    [
        # the digits before the ones all even
        (3, 5, 999, EVEN, [2, 0, 5], 205),
        (3, 0, 999, ODD, [3, 5, 0], 350),
        (1, 7, 999, None, [7], 7),
        (2, 5, 25, None, [2, 5], 25),
        (6, 4, 1_000_000, None, [9, 9, 9, 9, 9, 4], 999_994),
        # no 2-digit number up to 19 has an even first digit, so any first digit will do
        (2, 3, 19, EVEN, [1, 3], 13),
    ],
)
def test_number(
    monkeypatch: pytest.MonkeyPatch,
    digits: int,
    ones: int,
    largest: int,
    others: Parity | None,
    chosen: list[int],
    expected: int,
) -> None:
    """
    A number of the digit count ending in the ones digit, up to the largest, with the others'
    parity in its other digits if a number that size has them, else any digits.
    """
    choice_returns(monkeypatch, chosen)
    assert _number(digits, ones, largest, others) == expected


@pytest.mark.parametrize(
    ("digits", "ones", "largest", "message"),
    [
        (3, 5, 99, "No 3-digit number up to 99 ends in 5."),
        (2, 9, 18, "No 2-digit number up to 18 ends in 9."),
    ],
)
def test_number_errors(digits: int, ones: int, largest: int, message: str) -> None:
    with pytest.raises(ValueError) as error:
        _number(digits, ones, largest)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("rights", "traps", "sampled", "lists", "expected"),
    [
        (
            # three right numbers and three wrong, as an exam's
            [21, 25, 33],
            [10, 52, 78],
            [[25, 21, 33], [52, 10, 78], [(21, 25, 33, 52), (21, 33), (10, 52, 78)]],
            [
                (21, 25, 33, 52),
                (10, 25, 52),
                (10, 25, 52, 78),
                (21, 33),
                (21, 33, 52),
                (10, 52, 78),
            ],
            ((21, 25, 33, 52), (21, 33), (10, 52, 78)),
        ),
        (
            # four right and two wrong: one right with two traps is the same list as one right
            # with every trap, and offered once
            [21, 25, 33, 41],
            [10, 52],
            [[25, 21, 33, 41], [52, 10], [(10, 25, 52), (21, 33, 41), (10, 52)]],
            [(21, 25, 33, 41, 52), (10, 25, 52), (21, 33, 41), (21, 33, 41, 52), (10, 52)],
            ((10, 25, 52), (21, 33, 41), (10, 52)),
        ),
        (
            # two right and four wrong
            [21, 25],
            [10, 52, 78, 34],
            [[25, 21], [52, 10, 78, 34], [(21,), (10, 34, 52, 78), (21, 25, 52)]],
            [
                (21, 25, 52),
                (10, 25, 52),
                (10, 25, 34, 52, 78),
                (21,),
                (21, 52),
                (10, 34, 52, 78),
            ],
            ((21,), (10, 34, 52, 78), (21, 25, 52)),
        ),
    ],
)
def test_wrong_lists(
    monkeypatch: pytest.MonkeyPatch,
    rights: list[int],
    traps: list[int],
    sampled: list[list[Any]],
    lists: list[tuple[int, ...]],
    expected: tuple[tuple[int, ...], ...],
) -> None:
    """
    Three wrong lists are chosen from: the right numbers and a trap; one right number and two
    traps; one right number and every trap; the right numbers but one; and a trap; every trap.
    Each ascends, and a list that two of those make is offered once.
    """
    populations = sample_returns(monkeypatch, sampled)
    assert (_wrong_lists(rights, traps), populations[2]) == (expected, lists)


@pytest.mark.parametrize(
    ("question_types", "largest_number", "message"),
    [
        ([], 999, "At least one question type is needed."),
        ([BLOCKS], 9, "The largest number must be at least 10, not 9."),
        (
            [BLOCKS, MISSING_DIGIT],
            18,
            "A missing digit needs a largest number of at least 19, so that every digit can go in "
            "the box, not 18.",
        ),
    ],
)
def test_generate_odd_even_questions_errors(
    question_types: list[QuestionType], largest_number: int, message: str
) -> None:
    with pytest.raises(ValueError) as error:
        generate_odd_even_questions(1, question_types, largest_number=largest_number)
    assert str(error.value) == message


def test_a_sheet_of_every_type_has_each_type_equally_often() -> None:
    """Twenty-two questions of the 11 types are two of each, in some order."""
    questions = generate_odd_even_questions(22, list(QuestionType))
    kinds = [type(each.data).__name__ for each in questions]
    assert {name: kinds.count(name) for name in sorted(set(kinds))} == {
        "BlocksQuestionData": 2,
        "CountPictureQuestionData": 4,
        "DrawQuestionData": 2,
        "MissingDigitQuestionData": 2,
        "RowQuestionData": 2,
        "StatementQuestionData": 2,
        "StoryQuestionData": 2,
        "WhichListQuestionData": 2,
        "WhichNumberQuestionData": 2,
        "WhichPictureQuestionData": 2,
    }


def _marked(each: OddEvenQuestion) -> list[Any]:
    """Return the options a multiple-choice question marks right."""
    response = each.response
    assert isinstance(response, MultipleChoice)
    return [response.options[index] for index in sorted(response.correct_indexes)]


def _true_statement(statement: Statement, number: int) -> bool:
    """Return whether a statement is a right answer for ``number``: its conclusion is true, and it
    is because of the ones digit or the number, divisible by 2 or not, as it truly is."""
    return (
        statement.says is parity(number)
        and statement.divisor == 2
        and statement.place in (0, None)
        and statement.divisible == (number % 2 == 0)
    )


def _statement_rules(data: StatementQuestionData, options: Sequence[Statement]) -> list[str]:
    """Return the rules broken by a lettered statement question's options."""
    broken = []
    if len(set(options)) != 4:
        broken.append("four different statements")
    if [statement.says for statement in options].count(Parity.EVEN) != 2:
        broken.append("two say even and two say odd")
    if [_true_statement(statement, data.number) for statement in options].count(True) != 1:
        broken.append("exactly one statement is right")
    if any(
        (statement.place is not None and statement.place >= len(str(data.number)))
        or (statement.place is None and statement.wording is Wording.PARITY)
        or (statement.place is not None and statement.divisor != 2)
        for statement in options
    ):
        broken.append("a reason about a place the number has, worded for it")
    return broken


def _story_rules(data: StoryQuestionData, options: Sequence[Any]) -> list[str]:
    """Return the rules broken by a lettered story question's options."""
    broken = []
    if len(set(options)) != 4 or len({type(each) for each in options}) != 1:
        broken.append("four different options of one kind")
    split = divmod(data.number, 2)
    for option in options:
        if isinstance(option, ParityAnswer):
            right = option.yes == data.answer and option.parity is parity(data.number)
        else:
            gives = (option.left_over > 0) == data.left_over
            if option.yes != gives or option.pairs < 0 or option.left_over < 0:
                broken.append("each split's yes or no follows from the split")
            right = (option.pairs, option.left_over) == split
        if right != (option in _marked_options(options, data)):
            broken.append("only the right option is marked")
    return broken


def _marked_options(options: Sequence[Any], data: StoryQuestionData) -> list[Any]:
    """Return the options that are the story's right answer."""
    split = divmod(data.number, 2)
    return [
        option
        for option in options
        if (
            isinstance(option, ParityAnswer)
            and option.yes == data.answer
            and option.parity is parity(data.number)
        )
        or (isinstance(option, PairsAnswer) and (option.pairs, option.left_over) == split)
    ]


def _broken_rules(each: OddEvenQuestion, largest: int, zero: bool, choices: bool) -> list[str]:
    """Return the rules a generated question breaks: its numbers within the limits, its answer
    right for what it shows, and for lettered choices, four different options with the right
    one, and only it, marked."""
    data = each.data
    lettered = isinstance(each.response, MultipleChoice)
    broken: list[str] = []
    match data:
        case CountPictureQuestionData() | DrawQuestionData():
            if not 2 <= data.count <= min(largest, 40):
                broken.append("count from 2 to 40, and the largest number")
            if lettered:
                broken.append("a picture to count is written")
        case BlocksQuestionData():
            if not 10 <= data.number <= min(largest, 999):
                broken.append("number from 10 to 999, and the largest number")
            if data.answer != (data.number, parity(data.number)) or lettered:
                broken.append("the number and its parity, written")
        case RowQuestionData():
            if len(set(data.numbers)) != 10 or not all(0 <= n <= largest for n in data.numbers):
                broken.append("ten different numbers up to the largest")
            if 0 in data.numbers and not zero:
                broken.append("0 only when allowed")
            if data.answer != tuple(parity(n) for n in data.numbers) or lettered:
                broken.append("each number's parity, written")
        case StatementQuestionData():
            if not 10 <= data.number <= largest or data.answer is not parity(data.number):
                broken.append("number from 10 to the largest, and its parity")
            if lettered != choices:
                broken.append("lettered as asked")
            if isinstance(each.response, MultipleChoice):
                options = each.response.options
                broken += _statement_rules(data, options)
                if [options[i] for i in each.response.correct_indexes] != [
                    s for s in options if _true_statement(s, data.number)
                ]:
                    broken.append("the right statement marked")
        case WhichPictureQuestionData():
            if len(set(data.counts)) != 4 or not all(
                2 <= count <= min(largest, 40) for count in data.counts
            ):
                broken.append("four different counts from 2 to 40, and the largest number")
            shown = tuple(i for i, count in enumerate(data.counts) if parity(count) is data.asked)
            asked = 1 if choices else 3
            if data.answer != shown or lettered != choices or not 1 <= len(shown) <= asked:
                broken.append("the pictures of the asked parity, one when lettered, up to 3")
            if choices and (len(shown) != 1 or _marked(each) != [data.counts[shown[0]]]):
                broken.append("the one right picture marked")
        case WhichNumberQuestionData():
            _which_number_rules(each, data, largest, zero, choices, broken)
        case WhichListQuestionData():
            _which_list_rules(each, data, largest, zero, choices, broken)
        case MissingDigitQuestionData():
            if not (data.prefix >= 1 and data.prefix * 10 + 9 <= largest):
                broken.append("prefix leaves room for every ones digit")
            if data.answer != tuple(d for d in range(10) if parity(d) is data.asked):
                broken.append("every digit of the asked parity")
            if lettered != choices:
                broken.append("lettered as asked")
            if isinstance(each.response, MultipleChoice):
                options = each.response.options
                if list(options) != sorted(set(options)) or len(options) != 4:
                    broken.append("four different digits, ascending")
                if (
                    _marked(each) != [d for d in options if parity(d) is data.asked]
                    or len(_marked(each)) != 1
                ):
                    broken.append("the one right digit marked")
        case StoryQuestionData():
            if not 6 <= data.number <= min(largest, data.story.largest):
                broken.append("group from 6 to the story's limit, and the largest number")
            if data.answer != ((parity(data.number) is Parity.ODD) == data.left_over):
                broken.append("the right yes or no")
            if lettered != choices:
                broken.append("lettered as asked")
            if isinstance(each.response, MultipleChoice):
                broken += _story_rules(data, each.response.options)
                if len(_marked(each)) != 1:
                    broken.append("one option marked")
    return broken


def _which_number_rules(
    each: OddEvenQuestion,
    data: WhichNumberQuestionData,
    largest: int,
    zero: bool,
    choices: bool,
    broken: list[str],
) -> None:
    """Add the rules a which-number question breaks to ``broken``."""
    numbers = data.numbers
    asked = [n for n in numbers if parity(n) is data.asked]
    if len(numbers) != (4 if choices else 6) or len(set(numbers)) != len(numbers):
        broken.append("four or six different numbers")
    if not all(0 <= n <= largest for n in numbers) or (0 in numbers and not zero):
        broken.append("numbers up to the largest, 0 only when allowed")
    if len({len(str(n)) for n in numbers if n}) != 1:
        broken.append("the same number of digits")
    if data.answer != tuple(asked) or not (1 if choices else 2) <= len(asked) <= (
        1 if choices else 4
    ):
        broken.append("the numbers of the asked parity, one when lettered, 2 to 4 written")
    response = each.response
    if isinstance(response, MultipleChoice) != choices:
        broken.append("lettered as asked")
    if isinstance(response, MultipleChoice) and (
        _marked(each) != asked or response.options != numbers
    ):
        broken.append("the right number marked")


def _which_list_rules(
    each: OddEvenQuestion,
    data: WhichListQuestionData,
    largest: int,
    zero: bool,
    choices: bool,
    broken: list[str],
) -> None:
    """Add the rules a which-list question breaks to ``broken``."""
    limit = min(largest, data.story.largest)
    numbers = data.numbers
    asked = tuple(sorted(n for n in numbers if parity(n) is data.asked))
    if len(numbers) != 6 or len(set(numbers)) != 6 or not all(0 <= n <= limit for n in numbers):
        broken.append("six different numbers up to the limit")
    if 0 in numbers and not (zero and data.story.zero):
        broken.append("0 only when allowed and the object carries it")
    if data.answer != asked or not 2 <= len(asked) <= 4:
        broken.append("the numbers of the asked parity, 2 to 4, ascending")
    if limit >= 99 and any(
        parity(n) is not data.asked
        and n
        and not all(parity(int(d)) is data.asked for d in str(n)[:-1])
        for n in numbers
    ):
        broken.append("a wrong number's other digits have the asked parity")
    response = each.response
    if isinstance(response, MultipleChoice) != choices:
        broken.append("lettered as asked")
    if isinstance(response, MultipleChoice):
        options = response.options
        if len(set(options)) != 4 or any(list(o) != sorted(o) for o in options):
            broken.append("four different ascending lists")
        if _marked(each) != [data.answer]:
            broken.append("the right list marked")


@pytest.mark.parametrize("largest_number", [19, 99, 999, 1_000_000])
@pytest.mark.parametrize("include_zero", [False, True])
@pytest.mark.parametrize("multiple_choice", [False, True])
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_questions_meet_the_rules(
    question_type: QuestionType, multiple_choice: bool, include_zero: bool, largest_number: int
) -> None:
    questions = generate_odd_even_questions(
        40,
        [question_type],
        largest_number=largest_number,
        include_zero=include_zero,
        multiple_choice=multiple_choice,
    )
    broken = [
        (each, rule)
        for each in questions
        for rule in _broken_rules(each, largest_number, include_zero, multiple_choice)
    ]
    assert broken == []


@pytest.mark.parametrize("include_zero", [False, True])
@pytest.mark.parametrize("multiple_choice", [False, True])
@pytest.mark.parametrize(
    "question_type",
    [
        PAIR_UP,
        IN_PAIRS,
        DRAW,
        BLOCKS,
        WHICH_PICTURE,
        ROW,
        STATEMENT,
        WHICH_NUMBER,
        WHICH_LIST,
        STORY,
    ],
)
def test_questions_meet_the_rules_at_the_smallest_largest_number(
    question_type: QuestionType, multiple_choice: bool, include_zero: bool
) -> None:
    questions = generate_odd_even_questions(
        40,
        [question_type],
        largest_number=10,
        include_zero=include_zero,
        multiple_choice=multiple_choice,
    )
    broken = [
        (each, rule)
        for each in questions
        for rule in _broken_rules(each, 10, include_zero, multiple_choice)
    ]
    assert broken == []
