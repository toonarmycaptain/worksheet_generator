"""
The story bank for equations for word problems: multi-step stories, each with the equation that
represents it.

A story's ``equation`` is written with a variable for each of its numbers, as ``parse`` reads it:
``x`` is the unknown, and ``a`` to ``f`` and ``t`` the story's numbers. One side is a single
variable. When it is ``x``, the unknown is alone, as in ``x = (a - b) ÷ c``; otherwise the unknown
is inside the other side, as in ``a * x - b = t``. A number may appear twice, as in
``x = a + (a + b)`` for "b more pages than last week".

``text`` takes the same names as slots, ``{a}`` for a number and ``{x}`` for the variable, plus
``{n1}``, ``{n2}`` and ``{n3}``: different names. ``result`` takes ``{r}``, the unknown's value.
A ``$`` before a slot is written in the text; its number is one of ``money``.

Each number but one is drawn from its ``Range`` in ``ranges``: a count (boxes, people, rows) has
the same range whatever the sheet's largest number; a size or price (per box, each) grows with
it, as high as the numbers already drawn leave room for; an amount ($55 spent, 127 books) is up
to a share of it. A basket's points stay a count, 2 or 3, as the game's rules set them. A
number in ``multiples`` is drawn as a multiple of another, a count, so a division comes out
whole. The ``derived`` number is then worked out from the rest, so the
equation holds: a total, or the unknown itself. Every number is at least 2, so every noun beside
a number is plural.

New stories go at the top of ``STORIES``, so tests that script ``random`` to take the last keep
their wording.
"""

from dataclasses import dataclass
from enum import Enum, auto

from core.word_problem_equations.data import StoryTable

UNKNOWN = "x"  # the name a story's equation and text give its unknown


class Kind(Enum):
    """The kind of number a story's ``Range`` is for, which decides how high it is drawn."""

    COUNT = auto()  # boxes, people, rows: up to the range's own highest
    SIZE = auto()  # per box, each: as high as the largest number leaves room for
    AMOUNT = auto()  # $55 spent, 127 books: up to a share of the largest number


@dataclass(frozen=True)
class Range:
    """
    The range a story's number is drawn from: its ``kind``, its lowest, ``low``, and for a count
    its highest, ``high``.
    """

    kind: Kind
    low: int
    high: int | None = None


def count(low: int, high: int) -> Range:
    """Return the range of a count from ``low`` to ``high``."""
    return Range(Kind.COUNT, low, high)


def size(low: int) -> Range:
    """Return the range of a size or price from ``low``."""
    return Range(Kind.SIZE, low)


def amount(low: int) -> Range:
    """Return the range of an amount from ``low``."""
    return Range(Kind.AMOUNT, low)


@dataclass(frozen=True)
class Story:
    """
    A story and the equation that represents it, as the module describes. ``variable`` stands for
    the unknown, ``unknown`` says what it means, and ``result`` says what the story comes to, for
    a story whose unknown is alone.
    """

    text: str
    equation: str
    variable: str
    unknown: str
    ranges: tuple[tuple[str, Range], ...]
    derived: str
    result: str | None = None
    money: frozenset[str] = frozenset()
    multiples: tuple[tuple[str, str], ...] = ()
    table: StoryTable | None = None


def _ranges(**ranges: Range) -> tuple[tuple[str, Range], ...]:
    """Return ``ranges`` as a story keeps them."""
    return tuple(ranges.items())


STORIES = (
    # Unknown alone, two operations
    Story(
        "{n1} ordered {a} boxes of baseballs with {b} baseballs in each box. {n1} used {c} of "
        "the baseballs during a game.",
        "x = a * b - c",
        "b",
        "the number of baseballs not used",
        _ranges(a=count(2, 12), b=size(2), c=amount(2)),
        "x",
        result="{r} baseballs were not used",
    ),
    Story(
        "{n1} had {a} stickers and gave {b} of them to {n2}. {n1} put the rest into {c} equal "
        "piles.",
        "x = (a - b) ÷ c",
        "s",
        "the number of stickers in each pile",
        _ranges(x=size(2), b=amount(2), c=count(2, 9)),
        "a",
        result="there are {r} stickers in each pile",
    ),
    Story(
        "{n1} packed {a} red apples and {b} green apples into each of {c} boxes.",
        "x = (a + b) * c",
        "n",
        "the number of apples {n1} packed",
        _ranges(a=size(2), b=size(2), c=count(2, 12)),
        "x",
        result="{n1} packed {r} apples",
    ),
    Story(
        "{n1} rode a bike {a} kilometers. {n2} rode {b} kilometers less than {n1}. {n3} rode {c} "
        "times as far as {n2}.",
        "x = (a - b) * c",
        "d",
        "the distance {n3} rode, in kilometers",
        _ranges(a=size(2), b=amount(2), c=count(2, 5)),
        "x",
        result="{n3} rode {r} kilometers",
    ),
    Story(
        "{a} students are going on a field trip in {b} vans, with the same number of students in "
        "each van. Each van also carries {c} adults.",
        "x = a ÷ b + c",
        "p",
        "the number of people in each van",
        _ranges(x=size(2), b=count(2, 9), c=size(2)),
        "a",
        result="there are {r} people in each van",
    ),
    Story(
        "{n1} buys one pack of {a} baseball cards and {b} more packs that each have {c} baseball "
        "cards.",
        "x = a + b * c",
        "h",
        "the total number of baseball cards {n1} buys",
        _ranges(a=size(2), b=count(2, 9), c=size(2)),
        "x",
        result="{n1} buys {r} baseball cards in all",
    ),
    Story(
        "A school had {a} boxes of glue sticks with {b} glue sticks in each box. Teachers put {c} "
        "glue sticks into each bag.",
        "x = a * b ÷ c",
        "b",
        "the number of bags",
        _ranges(a=count(5, 60), b=size(2), c=count(2, 8)),
        "x",
        result="the teachers filled {r} bags",
        multiples=(("b", "c"),),
    ),
    Story(
        "{n1} is putting a fence {a} feet long around a garden. Each section of the fence is {b} "
        "feet long and costs ${c}.",
        "x = (a ÷ b) * c",
        "c",
        "the cost of the sections, in dollars",
        _ranges(a=size(2), b=count(4, 8), c=size(2)),
        "x",
        result="the sections cost ${r}",
        money=frozenset("cx"),
        multiples=(("a", "b"),),
    ),
    Story(
        "{n1} gave {c} friends ${a} to buy a game that cost ${b}. The friends split the change "
        "equally.",
        "x = (a - b) ÷ c",
        "s",
        "the amount of change each friend got, in dollars",
        _ranges(x=size(2), b=size(2), c=count(2, 4)),
        "a",
        result="each friend got ${r} in change",
        money=frozenset("abx"),
    ),
    Story(
        "{n1} has a string that is {a} inches long. {n1} cuts {b} pieces from the string that "
        "are each {c} inches long.",
        "x = a - b * c",
        "z",
        "the length of the leftover string, in inches",
        _ranges(x=size(2), b=count(2, 6), c=size(2)),
        "a",
        result="{r} inches of string are left over",
    ),
    Story(
        "A basketball team made {a} baskets worth {b} points each and scored {c} points from "
        "free throws.",
        "x = a * b + c",
        "p",
        "the total number of points the team scored",
        _ranges(a=count(5, 30), b=count(2, 3), c=amount(2)),
        "x",
        result="the team scored {r} points",
    ),
    Story(
        "A library had {a} books. It got {b} new books and then gave away {c} old books.",
        "x = a + b - c",
        "k",
        "the number of books the library has now",
        _ranges(a=amount(2), b=amount(2), c=amount(2)),
        "x",
        result="the library has {r} books now",
    ),
    Story(
        "{n1} bought {a} air filters for ${b} each and used a coupon for ${c} off the total cost.",
        "x = a * b - c",
        "d",
        "the amount {n1} paid, in dollars",
        _ranges(a=count(2, 9), b=size(2), c=amount(2)),
        "x",
        result="{n1} paid ${r}",
        money=frozenset("bcx"),
    ),
    Story(
        "{n1} earned ${t} selling food. {n1} earned ${a} from nachos and the rest from hot dogs "
        "that sold for ${b} each.",
        "x = (t - a) ÷ b",
        "h",
        "the number of hot dogs {n1} sold",
        _ranges(x=amount(2), a=amount(2), b=size(2)),
        "t",
        result="{n1} sold {r} hot dogs",
        money=frozenset("abt"),
    ),
    Story(
        "{n1} read {a} pages last week. This week {n1} read {b} more pages than last week.",
        "x = a + (a + b)",
        "p",
        "the number of pages {n1} read in the two weeks",
        _ranges(a=amount(2), b=amount(2)),
        "x",
        result="{n1} read {r} pages in the two weeks",
    ),
    Story(
        "A red rope is {a} feet long. A blue rope is {b} times as long as the red rope. A green "
        "rope is {c} feet shorter than the blue rope.",
        "x = b * a - c",
        "g",
        "the length of the green rope, in feet",
        _ranges(a=size(2), b=count(2, 5), c=amount(2)),
        "x",
        result="the green rope is {r} feet long",
    ),
    # Unknown alone, three operations
    Story(
        "A car rental business had {a} cars in the morning. It rented out {b} cars during each "
        "of the first {c} hours. Then customers brought back {d} cars.",
        "x = a - b * c + d",
        "c",
        "the number of cars the business has now",
        _ranges(a=amount(2), b=size(2), c=count(2, 6), d=amount(2)),
        "x",
        result="the business has {r} cars now",
    ),
    Story(
        "{n1} earned ${t} selling jewelry. {n1} sold {a} necklaces for ${b} each and {c} rings. "
        "Each ring sold for the same price.",
        "x = (t - a * b) ÷ c",
        "r",
        "the amount {n1} earned for each ring sold, in dollars",
        _ranges(a=count(2, 9), b=size(2), c=count(2, 9), x=size(2)),
        "t",
        result="each ring sold for ${r}",
        money=frozenset("btx"),
    ),
    Story(
        "{n1} opened a case of lightbulbs. The case held {a} boxes with {b} lightbulbs in each "
        "box. {n1} threw away {c} lightbulbs that were broken. Then {n1} took {d} lightbulbs out "
        "of the case.",
        "x = a * b - (c + d)",
        "n",
        "the number of lightbulbs still in the case",
        _ranges(a=count(2, 6), b=size(2), c=amount(2), d=amount(2)),
        "x",
        result="there are {r} lightbulbs still in the case",
    ),
    Story(
        "The table shows the number of cans four classes collected for a food drive.",
        "x = a + b + c + d",
        "c",
        "the number of cans the four classes collected in all",
        _ranges(a=amount(2), b=amount(2), c=amount(2), d=amount(2)),
        "x",
        result="the four classes collected {r} cans in all",
        table=StoryTable(
            ("Class", "Cans Collected"),
            (("Room 101", "a"), ("Room 102", "b"), ("Room 103", "c"), ("Room 104", "d")),
        ),
    ),
    Story(
        "The table shows the number of tickets a school sold for a play on three days. Each "
        "ticket cost ${d}.",
        "x = (a + b + c) * d",
        "m",
        "the money the school collected for the tickets, in dollars",
        _ranges(a=size(2), b=size(2), c=size(2), d=size(2)),
        "x",
        result="the school collected ${r} for the tickets",
        money=frozenset("dx"),
        table=StoryTable(
            ("Day", "Tickets Sold"), (("Thursday", "a"), ("Friday", "b"), ("Saturday", "c"))
        ),
    ),
    Story(
        "Each of {c} classes has {a} girls and {b} boys. {d} students are absent today.",
        "x = (a + b) * c - d",
        "s",
        "the number of students at school today",
        _ranges(a=size(2), b=size(2), c=count(2, 6), d=amount(2)),
        "x",
        result="{r} students are at school today",
    ),
    Story(
        "{n1} rode a bike {a} kilometers. {n2} rode {b} kilometers less than {n1}. {n3} rode {c} "
        "times as far as {n2}.",
        "x = a + (a - b) * c",
        "k",
        "the distance {n1} and {n3} rode altogether, in kilometers",
        _ranges(a=size(2), b=amount(2), c=count(2, 5)),
        "x",
        result="{n1} and {n3} rode {r} kilometers altogether",
    ),
    # Unknown alone, four operations
    Story(
        "A car rental business had {a} cars in the morning. It rented out {b} cars during each "
        "of the first {c} hours and {d} cars during each of the next {e} hours.",
        "x = a - b * c - d * e",
        "c",
        "the number of cars the business has left",
        _ranges(a=amount(2), b=size(2), c=count(2, 6), d=size(2), e=count(2, 4)),
        "x",
        result="the business has {r} cars left",
    ),
    Story(
        "A basketball team made {a} baskets worth {b} points each, {c} baskets worth {d} points "
        "each, and {e} points from free throws.",
        "x = a * b + c * d + e",
        "p",
        "the total number of points the team scored",
        _ranges(a=count(2, 12), b=count(3, 3), c=count(5, 25), d=count(2, 2), e=amount(2)),
        "x",
        result="the team scored {r} points",
    ),
    Story(
        "A teacher has a bag with {a} unbroken pencils and {b} boxes with {c} pencils in each "
        "box. There are {d} broken pencils in each box. The teacher puts half of all the "
        "unbroken pencils in a cabinet.",
        "x = (a + b * (c - d)) ÷ e",
        "p",
        "the number of pencils the teacher puts in the cabinet",
        _ranges(a=size(2), b=count(2, 6), c=size(2), d=size(2), e=count(2, 2)),
        "x",
        result="the teacher puts {r} pencils in the cabinet",
    ),
    Story(
        "{n1} bought {a} shirts for ${b} each and {c} pairs of jeans for ${d} each. {n1} used a "
        "coupon for ${e} off the total.",
        "x = a * b + c * d - e",
        "t",
        "the total {n1} paid, in dollars",
        _ranges(a=count(2, 5), b=size(2), c=count(2, 4), d=size(2), e=amount(2)),
        "x",
        result="{n1} paid ${r} in all",
        money=frozenset("bdex"),
    ),
    Story(
        "A theater has {c} rows with {a} seats in each row. In each row, {b} seats are broken. "
        "The theater also has {d} boxes with {e} seats in each box.",
        "x = (a - b) * c + d * e",
        "s",
        "the number of seats that are not broken",
        _ranges(a=size(2), b=size(2), c=count(5, 20), d=count(2, 6), e=size(2)),
        "x",
        result="{r} seats are not broken",
    ),
    Story(
        "{n1} sold {a} bracelets for ${b} each and {c} necklaces for ${d} each. {n1} shared all "
        "the money equally among {e} friends.",
        "x = (a * b + c * d) ÷ e",
        "m",
        "the amount each friend got, in dollars",
        _ranges(a=count(2, 9), b=size(2), c=count(2, 9), d=size(2), e=count(2, 4)),
        "x",
        result="each friend got ${r}",
        money=frozenset("bdx"),
    ),
    # Unknown inside, two operations
    Story(
        "{n1} bought {a} shirts that each had a price of {x} dollars. {n1} had a coupon for ${b} "
        "off the total cost of the {a} shirts. The total cost after the coupon was ${t}.",
        "a * x - b = t",
        "p",
        "the price of each shirt, in dollars",
        _ranges(a=count(2, 6), x=size(2), b=amount(2)),
        "t",
        money=frozenset("btx"),
    ),
    Story(
        "{n1} spends ${t} at the store. {n1} spends ${a} on a remote-control car, ${b} on "
        "headphones, and the rest on a video game.",
        "t = a + b + x",
        "m",
        "the amount {n1} spent on the video game, in dollars",
        _ranges(a=amount(2), b=amount(2), x=amount(2)),
        "t",
        money=frozenset("abtx"),
    ),
    Story(
        "{n1} has a string that is {t} inches long. {n1} cuts {a} pieces from the string that "
        "are each {b} inches long.",
        "t = a * b + x",
        "z",
        "the length of the leftover string, in inches",
        _ranges(a=count(2, 6), b=size(2), x=size(2)),
        "t",
    ),
    Story(
        "{n1} rents {x} booths at a market. Each booth costs ${a} to rent. {n1} pays an "
        "additional ${b} in fees, for a total of ${t}.",
        "t = a * x + b",
        "b",
        "the number of booths {n1} rents",
        _ranges(a=size(2), x=count(2, 9), b=amount(2)),
        "t",
        money=frozenset("abt"),
    ),
    Story(
        "{n1} shared {t} stickers equally among {x} friends. Each friend gave away {a} stickers "
        "and had {b} stickers left.",
        "t ÷ x - a = b",
        "f",
        "the number of friends",
        _ranges(x=count(2, 9), a=size(2), b=size(2)),
        "t",
    ),
    Story(
        "A baker made {x} muffins. The baker sold {a} of the muffins and put the rest into boxes "
        "of {b}. The baker filled {c} boxes.",
        "(x - a) ÷ b = c",
        "m",
        "the number of muffins the baker made",
        _ranges(a=amount(2), b=size(2), c=count(2, 12)),
        "x",
    ),
    Story(
        "The table shows how far {n1} ran on three days. {n1} ran {t} miles in all on these days.",
        "t = a + x + b",
        "m",
        "the number of miles {n1} ran on Tuesday",
        _ranges(a=amount(2), x=amount(2), b=amount(2)),
        "t",
        table=StoryTable(("Day", "Miles"), (("Monday", "a"), ("Tuesday", "x"), ("Wednesday", "b"))),
    ),
    Story(
        "Each of {b} vans carried {x} students and {a} teachers. There were {t} people in the "
        "vans in all.",
        "(x + a) * b = t",
        "s",
        "the number of students in each van",
        _ranges(b=count(2, 6), x=size(2), a=size(2)),
        "t",
    ),
    # Unknown inside, three operations
    Story(
        "The table shows the number of hats a factory made in the first three weeks of a month. "
        "The factory made {t} hats in all that month, in four weeks.",
        "t = a + b + c + x",
        "n",
        "the number of hats made in week 4",
        _ranges(a=amount(2), b=amount(2), c=amount(2), x=amount(2)),
        "t",
        table=StoryTable(
            ("Week", "Number of Hats"), (("1", "a"), ("2", "b"), ("3", "c"), ("4", "x"))
        ),
    ),
    Story(
        "{n1} bought {a} notebooks for {x} dollars each and {b} pens for ${c} each. {n1} spent "
        "${t} in all.",
        "a * x + b * c = t",
        "n",
        "the price of each notebook, in dollars",
        _ranges(a=count(2, 6), x=size(2), b=count(2, 8), c=size(2)),
        "t",
        money=frozenset("ctx"),
    ),
    Story(
        "{n1} spent ${t} at a fair. {n1} went on {a} rides that cost ${b} each, spent ${c} on "
        "food, and spent the rest on games.",
        "t = a * b + c + x",
        "g",
        "the amount {n1} spent on games, in dollars",
        _ranges(a=count(2, 8), b=size(2), c=amount(2), x=amount(2)),
        "t",
        money=frozenset("bctx"),
    ),
    Story(
        "A farmer picked {t} apples, kept {a} of them and gave {c} to a neighbor. The farmer put "
        "the rest into {x} crates with {b} apples in each crate.",
        "(t - a - c) ÷ x = b",
        "c",
        "the number of crates",
        _ranges(a=amount(2), c=amount(2), x=count(2, 9), b=size(2)),
        "t",
    ),
    Story(
        "{n1} bought {a} tickets that each cost {x} dollars, with ${b} off each ticket. {n1} also "
        "paid a ${c} fee. {n1} paid ${t} in all.",
        "a * (x - b) + c = t",
        "p",
        "the price of each ticket before the discount, in dollars",
        _ranges(a=count(2, 6), x=size(2), b=size(2), c=amount(2)),
        "t",
        money=frozenset("bctx"),
    ),
    Story(
        "A store had {t} toys. It sold {a} boxes with {b} toys in each box. It put the rest on {x} "
        "shelves, with {c} toys on each shelf.",
        "(t - a * b) ÷ x = c",
        "s",
        "the number of shelves",
        _ranges(a=count(2, 5), b=size(2), x=count(2, 8), c=size(2)),
        "t",
    ),
    # Unknown inside, four operations
    Story(
        "{n1} spent ${t} on a party. {n1} bought {a} pizzas for ${b} each, {c} drinks for ${d} "
        "each, and spent the rest on a cake.",
        "t = a * b + c * d + x",
        "k",
        "the amount {n1} spent on the cake, in dollars",
        _ranges(a=count(2, 6), b=size(2), c=count(5, 20), d=size(2), x=amount(2)),
        "t",
        money=frozenset("bdtx"),
    ),
    Story(
        "{n1} bought {a} movie tickets that each cost {x} dollars, with ${b} off each ticket. "
        "{n1} also bought {c} snacks for ${d} each. {n1} paid ${t} in all.",
        "a * (x - b) + c * d = t",
        "p",
        "the price of each ticket before the discount, in dollars",
        _ranges(a=count(2, 6), x=size(2), b=size(2), c=count(2, 5), d=size(2)),
        "t",
        money=frozenset("bdtx"),
    ),
    Story(
        "A camp has {b} cabins with {x} campers and {a} counselors in each cabin. On a trip, {c} "
        "vans each carried {d} of these people. {t} people stayed at camp.",
        "(x + a) * b - c * d = t",
        "c",
        "the number of campers in each cabin",
        _ranges(b=count(2, 6), x=size(2), a=size(2), c=count(2, 3), d=size(2)),
        "t",
    ),
)
