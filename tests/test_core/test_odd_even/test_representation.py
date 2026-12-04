"""
Tests for what an odd and even question shows: its question, the wording of its options and the
answer key's entry.

The questions are built by hand. Stories are taken from the end of their banks, so new stories at
the top leave these as they are.
"""

import pytest

from core.drawn_objects import DrawnObject
from core.odd_even.contexts import NUMBERED_STORIES, PAIR_STORIES
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    PairsAnswer,
    Parity,
    ParityAnswer,
    RowQuestionData,
    Statement,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
    Wording,
)
from core.odd_even.representation import (
    OddEvenQuestionData,
    list_text,
    missing_digit_text,
    question,
    solution,
    statement_text,
    story_answer_text,
)

EVEN, ODD = Parity
PARITY, DIVISIBLE, DIVIDED = Wording
JERSEYS = NUMBERED_STORIES[-1]  # "These six basketball jerseys are hanging on a wall."
HOUSES = NUMBERED_STORIES[-2]  # "These six houses are on one street."
CARS = NUMBERED_STORIES[-3]  # "Six race cars are lined up at the start."
CLASS = PAIR_STORIES[-1]  # "{name}'s class has {n} students. They pair up for a game."
SOCKS = PAIR_STORIES[-2]  # "{name} has {n} socks and puts them together in pairs."
FOUR_PICTURES = (5, 8, 12, 20)


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (
            CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)),
            False,
            "Loop the trucks in pairs. How many trucks? Circle even or odd.",
        ),
        (
            CountPictureQuestionData(DrawnObject.CAR, 12, True, (12, EVEN)),
            False,
            "How many cars? Circle even or odd.",
        ),
        (
            DrawQuestionData(DrawnObject.COUNTER, 15, ODD),
            False,
            "Draw 15 counters in pairs. Is 15 even or odd?",
        ),
        (
            BlocksQuestionData(37, (37, ODD)),
            False,
            "What number do the base-ten blocks show? Circle even or odd.",
        ),
        (
            WhichPictureQuestionData(DrawnObject.STAR, FOUR_PICTURES, False, ODD, (0,)),
            True,
            "Which picture shows an odd number of stars?",
        ),
        (
            WhichPictureQuestionData(DrawnObject.STAR, FOUR_PICTURES, True, EVEN, (1, 2, 3)),
            False,
            "Circle each picture that shows an even number of stars.",
        ),
        (
            RowQuestionData((23, 1000, 8), (ODD, EVEN, EVEN)),
            False,
            "Circle even or odd under each number.",
        ),
        (
            StatementQuestionData(4137, ODD),
            True,
            "Which statement about the number 4,137 is true?",
        ),
        (
            StatementQuestionData(4137, ODD),
            False,
            "Is 4,137 even or odd? Explain how you know.",
        ),
        (
            WhichNumberQuestionData((514, 168, 350, 205), ODD, (205,)),
            True,
            "Which number is odd?",
        ),
        (
            WhichNumberQuestionData((21, 10, 25, 52, 50, 1033), EVEN, (10, 52, 50)),
            False,
            "Circle the even numbers.",
        ),
        (
            WhichListQuestionData(JERSEYS, "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)),
            True,
            "These six basketball jerseys are hanging on a wall. Ana's favorite players each have "
            "an odd number on their jerseys. Which list shows only the numbers of Ana's "
            "favorite players?",
        ),
        (
            WhichListQuestionData(JERSEYS, "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)),
            False,
            "These six basketball jerseys are hanging on a wall. Ana's favorite players each have "
            "an odd number on their jerseys. Write the numbers of Ana's favorite players.",
        ),
        (
            WhichListQuestionData(HOUSES, "Cy", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)),
            False,
            "These six houses are on one street. The houses on Cy's side of the street have even "
            "numbers. Write the numbers of the houses on Cy's side of the street.",
        ),
        (
            WhichListQuestionData(CARS, "Ben", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)),
            True,
            "Six race cars are lined up at the start. Ben is cheering for each car with an even "
            "number. Which list shows only the numbers of the cars Ben is cheering for?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-17], "Ana", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            True,
            "These six seats are in one row of a theater. Seats with even numbers are on the left "
            "side of the theater. Which list shows only the numbers of the seats on the left side?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-16], "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            False,
            "Six tents are set up at a campground. Tents with odd numbers are on the lake side of "
            "the camp. Write the numbers of the tents on the lake side.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-15], "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            True,
            "Six rubber ducks are floating in a duck race. Every duck with an odd number wins a "
            "prize. Which list shows only the numbers of the ducks that win a prize?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-14], "Ben", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            False,
            "Six gifts are on the raffle table. Ben wins every gift with an even number. Write the "
            "numbers of the gifts Ben wins.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-13], "Ana", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            True,
            "Six library books are on a cart. Books with even numbers go on the shelf by the "
            "window. Which list shows only the numbers of the books for the shelf by the window?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-12], "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            False,
            "Six balloons are tied up at a fair game. Popping a balloon with an odd number wins a "
            "prize. Write the numbers of the balloons that win a prize.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-11], "Cy", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            True,
            "Six fish are in the fishing game at the fair. Cy catches every fish with an odd "
            "number. Which list shows only the numbers of the fish Cy catches?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-10], "Dot", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            False,
            "Six delivery trucks are parked at the warehouse. Trucks with even numbers deliver on "
            "Dot's street today. Write the numbers of the trucks that deliver on Dot's street.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-9], "Ben", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            True,
            "Ben has six number blocks. Ben stacks every block with an even number. Which list "
            "shows only the numbers of the blocks Ben stacks?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-8], "Cy", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            False,
            "Six cupcakes at the bake sale have number flags. Cy buys every cupcake with an odd "
            "number. Write the numbers of the cupcakes Cy buys.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-7], "Ana", (21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)
            ),
            True,
            "Six turtles are in a turtle race. The turtles with odd numbers race first. Which list "
            "shows only the numbers of the turtles that race first?",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-6], "Ana", (12, 7, 30, 2, 41, 8), EVEN, (2, 8, 12, 30)
            ),
            False,
            "Six race trophies are ready for the trophy case. Each shows a runner's place. "
            "Trophies for even places go on the top shelf. Write the numbers of the trophies for "
            "the top shelf.",
        ),
        (
            WhichListQuestionData(
                NUMBERED_STORIES[-5], "Ana", (21, 10, 25, 32, 30, 33), ODD, (21, 25, 33)
            ),
            True,
            "Six goodie bags are ready to hand out. Each has a student's class number. Students "
            "with odd numbers get their bags first. Which list shows only the numbers of the bags "
            "handed out first?",
        ),
        (
            MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)),
            True,
            "Which digit can go in the box to make 52□ odd?",
        ),
        (
            MissingDigitQuestionData(100, EVEN, (0, 2, 4, 6, 8)),
            False,
            "Write a digit in the box to make 1,00□ even.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 23, False, False),
            True,
            "Ana's class has 23 students. They pair up for a game. Will every student have a "
            "partner?",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 24, True, False),
            False,
            "Ana's class has 24 students. They pair up for a game. Will any student be left "
            "without a partner? Explain how you know.",
        ),
        (
            StoryQuestionData(SOCKS, "Dot", 25, False, False),
            True,
            "Dot has 25 socks and puts them together in pairs. Will every sock be in a pair?",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-13], "Ana", 23, False, False),
            True,
            "After the party, 23 shoes are in a pile by the door. Does every shoe have a match?",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-12], "Ana", 24, True, False),
            True,
            "On a field trip to the zoo, 24 students each need a buddy. Will any student be left "
            "without a buddy?",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-11], "Ana", 23, False, False),
            False,
            "In science class, 23 students work with lab partners. Will every student have a lab "
            "partner? Explain how you know.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-10], "Ana", 24, True, False),
            True,
            "At summer camp, 24 campers ride 2 to a canoe. Will any camper paddle alone?",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-9], "Ana", 23, False, False),
            True,
            "At the pet store, 23 rabbits share cages, 2 to a cage. Will every rabbit share a "
            "cage?",
        ),
    ],
)
def test_question(data: OddEvenQuestionData, choices: bool, expected: str) -> None:
    """
    The question is worded as written for a free response, or for lettered choices where the
    type has them, with the number grouped by commas, a story's slots filled, and a missing
    digit's box where its digit goes.
    """
    assert question(data, choices) == expected


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        (1, "1□"),
        (52, "52□"),
        (100, "1,00□"),
        (1000, "10,00□"),
        (99_999, "999,99□"),
    ],
)
def test_missing_digit_text(prefix: int, expected: str) -> None:
    """The number is its prefix's digits and a box, with commas where a number has them."""
    assert missing_digit_text(prefix) == expected


@pytest.mark.parametrize(
    ("statement", "expected"),
    [
        (
            Statement(ODD, 0, 2, False, PARITY),
            "It is odd because the digit in the ones place is odd.",
        ),
        (
            Statement(EVEN, 0, 2, True, PARITY),
            "It is even because the digit in the ones place is even.",
        ),
        (
            Statement(ODD, 2, 2, False, DIVISIBLE),
            "It is odd because the digit in the hundreds place is not divisible by 2.",
        ),
        (
            Statement(EVEN, 1, 2, True, DIVISIBLE),
            "It is even because the digit in the tens place is divisible by 2.",
        ),
        (
            Statement(EVEN, 3, 2, True, PARITY),
            "It is even because the digit in the thousands place is even.",
        ),
        (
            Statement(ODD, 4, 2, False, PARITY),
            "It is odd because the digit in the ten thousands place is odd.",
        ),
        (
            Statement(ODD, 5, 2, False, PARITY),
            "It is odd because the digit in the hundred thousands place is odd.",
        ),
        (
            Statement(EVEN, 6, 2, True, PARITY),
            "It is even because the digit in the millions place is even.",
        ),
        (
            Statement(ODD, None, 2, False, DIVISIBLE),
            "It is odd because it is not divisible by 2.",
        ),
        (
            Statement(EVEN, None, 5, True, DIVISIBLE),
            "It is even because it is divisible by 5.",
        ),
        (
            Statement(EVEN, None, 2, True, DIVIDED),
            "It is even because it can be divided by 2 evenly.",
        ),
        (
            Statement(ODD, None, 3, False, DIVIDED),
            "It is odd because it cannot be divided by 3 evenly.",
        ),
    ],
)
def test_statement_text(statement: Statement, expected: str) -> None:
    """
    A statement says even or odd, because of a place's digit, as its parity or its divisibility
    by 2, or because of the number, divisible by its divisor or divided by it evenly, or not.
    """
    assert statement_text(statement) == expected


@pytest.mark.parametrize(
    ("numbers", "expected"),
    [
        ((), ""),
        ((7,), "7"),
        ((21, 25, 1033), "21, 25, 1033"),
        ([21, 25, 33], "21, 25, 33"),
    ],
)
def test_list_text(numbers: tuple[int, ...] | list[int], expected: str) -> None:
    """Numbers on objects are joined by commas, with no commas in the numbers, as the objects
    show them."""
    assert list_text(numbers) == expected


@pytest.mark.parametrize(
    ("data", "option", "expected"),
    [
        (
            StoryQuestionData(CLASS, "Ana", 23, False, False),
            ParityAnswer(False, ODD),
            "No, because 23 is odd.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 24, False, True),
            ParityAnswer(True, EVEN),
            "Yes, because 24 is even.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 23, False, False),
            PairsAnswer(False, 11, 1),
            "No: 11 pairs and 1 left over.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 24, False, True),
            PairsAnswer(True, 12, 0),
            "Yes: 12 pairs.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 23, True, True),
            PairsAnswer(True, 1, 1),
            "Yes: 1 pair and 1 left over.",
        ),
    ],
)
def test_story_answer_text(
    data: StoryQuestionData, option: ParityAnswer | PairsAnswer, expected: str
) -> None:
    """A pair story's option is yes or no, then the number's parity or how it splits into pairs
    and left over, with "pair" singular for one."""
    assert story_answer_text(data, option) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            CountPictureQuestionData(DrawnObject.TRUCK, 7, False, (7, ODD)),
            "7, odd: 3 pairs and 1 left over",
        ),
        (CountPictureQuestionData(DrawnObject.CAR, 12, True, (12, EVEN)), "12, even: 6 pairs"),
        (
            CountPictureQuestionData(DrawnObject.STAR, 3, True, (3, ODD)),
            "3, odd: 1 pair and 1 left over",
        ),
        (DrawQuestionData(DrawnObject.STAR, 9, ODD), "9 stars, odd: 4 pairs and 1 left over"),
        (
            BlocksQuestionData(37, (37, ODD)),
            "37, odd: the tens make pairs, and 7 ones make 3 pairs and 1 left over",
        ),
        (
            BlocksQuestionData(40, (40, EVEN)),
            "40, even: the tens make pairs, and there are no ones",
        ),
        (
            BlocksQuestionData(41, (41, ODD)),
            "41, odd: the tens make pairs, and 1 one is left over",
        ),
        (
            BlocksQuestionData(128, (128, EVEN)),
            "128, even: the hundreds and tens make pairs, and 8 ones make 4 pairs",
        ),
        (
            BlocksQuestionData(102, (102, EVEN)),
            "102, even: the hundreds and tens make pairs, and 2 ones make 1 pair",
        ),
        (
            WhichPictureQuestionData(DrawnObject.STAR, FOUR_PICTURES, False, ODD, (0,)),
            "5 stars",
        ),
        (
            WhichPictureQuestionData(DrawnObject.STAR, FOUR_PICTURES, True, EVEN, (1, 3)),
            "8 and 20 stars",
        ),
        (
            WhichPictureQuestionData(DrawnObject.STAR, FOUR_PICTURES, False, EVEN, (1, 2, 3)),
            "8, 12 and 20 stars",
        ),
        (
            RowQuestionData((23, 1000, 8), (ODD, EVEN, EVEN)),
            "23: odd, 1,000: even, 8: even",
        ),
        (
            StatementQuestionData(125, ODD),
            "odd: the digit in the ones place, 5, is odd",
        ),
        (
            StatementQuestionData(4138, EVEN),
            "even: the digit in the ones place, 8, is even",
        ),
        (WhichNumberQuestionData((514, 168, 350, 205), ODD, (205,)), "205"),
        (WhichNumberQuestionData((1205, 33, 350, 168), ODD, (33, 1205)), "33 and 1,205"),
        (
            WhichNumberQuestionData((21, 10, 25, 52, 50, 33), ODD, (21, 25, 33)),
            "21, 25 and 33",
        ),
        (
            WhichListQuestionData(JERSEYS, "Ana", (21, 10, 25, 52, 50, 1033), ODD, (21, 25, 1033)),
            "21, 25, 1033",
        ),
        (MissingDigitQuestionData(52, ODD, (1, 3, 5, 7, 9)), "any of 1, 3, 5, 7 or 9"),
        (MissingDigitQuestionData(52, EVEN, (0, 2, 4, 6, 8)), "any of 0, 2, 4, 6 or 8"),
        (
            StoryQuestionData(CLASS, "Ana", 23, False, False),
            "No: 23 is odd, so one student has no partner.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 24, False, True),
            "Yes: 24 is even, so every student has a partner.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 24, True, False),
            "No: 24 is even, so every student has a partner.",
        ),
        (
            StoryQuestionData(CLASS, "Ana", 23, True, True),
            "Yes: 23 is odd, so one student has no partner.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-13], "Ana", 23, False, False),
            "No: 23 is odd, so one shoe has no match.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-12], "Ana", 24, False, True),
            "Yes: 24 is even, so every student has a buddy.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-11], "Ana", 24, False, True),
            "Yes: 24 is even, so every student has a lab partner.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-10], "Ana", 23, True, True),
            "Yes: 23 is odd, so one camper paddles alone.",
        ),
        (
            StoryQuestionData(PAIR_STORIES[-9], "Ana", 24, True, False),
            "No: 24 is even, so every rabbit shares a cage.",
        ),
    ],
)
def test_solution(data: OddEvenQuestionData, expected: str) -> None:
    """
    The answer key's entry gives the answer with what shows it: the pairs, the tens making pairs
    and the ones deciding, the digit in the ones place, the numbers listed with commas where a
    number has them, the digits that fit a box, or a story's yes or no with its number's parity.
    """
    assert solution(data) == expected
