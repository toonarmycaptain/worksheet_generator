"""
The context bank for tables of number pairs: real situations that relate two quantities, shared
by input-output tables and numerical patterns.

In every context, the larger quantity is the smaller one plus a number, n, or the smaller one
times n. ``CONTEXTS`` holds the contexts under that operation, ``Operation.ADD`` or
``Operation.MULTIPLY``. A table can take either quantity as its input, so each context serves
two operations: addition or subtraction, or multiplication or division.

A context's text takes these slots:
- ``{name}``: a person's name, from ``core.names``, in the ``title``, the ``rule`` or a noun;
- ``{n}``: the rule's number, in the ``rule``;
- ``{n:point|points}``: any word in the ``rule`` or ``comparisons`` that agrees with n, singular
  first. Addition contexts use it wherever n meets a noun, since their n can be 1;
  multiplication's n is never 1: a whole n starts at 2, and a decimal one isn't whole;
- ``{more|fewer}``: in an addition context's ``comparisons``, the word saying the subject is the
  larger quantity, then the one saying it is the smaller.

A multiplication context's ``comparisons``, for those comparing two counts in one place, say
"{n} times as many": the first with the larger quantity as subject, the true one, then the
second with the two swapped, a wrong answer, as "times as many" has no word for fewer.

The headings take no slots. A new context is one more entry in its tuple; the tests use contexts
of their own, so it changes none of them.
"""

import re
from dataclasses import dataclass

from core.basic_operations.data import Operation

# A word agreeing with the rule's number, singular first: {n:point|points}
_AGREEING = re.compile(r"\{n:([^|}]*)\|([^}]*)\}")


def fill_slots(text: str, number: int | str, name: str | None) -> str:
    """
    Fill the slots of a context's text: the words agreeing with ``number``, then the rest.
    ``number`` can be written out, "0.25", or be a blank; the words take their singular only
    beside 1.
    """
    singular = str(number) == "1"
    agreeing = _AGREEING.sub(lambda match: match[1] if singular else match[2], text)
    return agreeing.format(n=number, name=name)


@dataclass(frozen=True)
class TableContext:
    """
    A real situation relating a smaller quantity to a larger one, worded for a table.

    ``smaller_decimals`` and ``larger_decimals`` say whether each quantity can be a decimal: a
    measure, such as miles or cups, can; a count, such as socks, can't. ``money`` says the larger
    quantity is an amount of money, written with cents; an addition context's two quantities
    share a unit, so its smaller quantity is money too.
    """

    title: str  # "Packages of Socks", above the table
    smaller: str  # "Number of Packages", heading the smaller quantity's column or row
    larger: str  # "Number of Socks"
    smaller_noun: str  # "the number of packages", naming the smaller quantity in a sentence
    larger_noun: str  # "the number of socks"
    rule: str  # "There are {n} socks in each package.", stating how the two are related
    # The quantities compared, the larger as subject and then the smaller: ("Each garden has {n}
    # {more|fewer} spinach {n:plant|plants} than tomato plants.", ...), or ("Each vase has {n}
    # times as many yellow flowers as red flowers.", ...); empty for contexts with none
    comparisons: tuple[str, ...] = ()
    smaller_decimals: bool = False
    larger_decimals: bool = False
    money: bool = False


CONTEXTS: dict[Operation, tuple[TableContext, ...]] = {
    Operation.ADD: (
        TableContext(
            title="Plant Heights",
            smaller="Start of Month (cm)",
            larger="End of Month (cm)",
            smaller_noun="the height at the start of the month",
            larger_noun="the height at the end of the month",
            rule="Each plant grows {n} {n:centimeter|centimeters} in a month.",
            comparisons=(
                "At the end of the month, each plant is {n} {n:centimeter|centimeters} "
                "{taller|shorter} than at the start.",
                "At the start of the month, each plant is {n} {n:centimeter|centimeters} "
                "{taller|shorter} than at the end.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
        ),
        TableContext(
            title="Book Sale",
            smaller="Sale Price ($)",
            larger="Regular Price ($)",
            smaller_noun="the sale price",
            larger_noun="the regular price",
            rule="The sale price of each book is ${n} less than the regular price.",
            comparisons=(
                "Each book's regular price is ${n} {more|less} than its sale price.",
                "Each book's sale price is ${n} {more|less} than its regular price.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            money=True,
        ),
        TableContext(
            title="Muffins and Cookies",
            smaller="Number of Muffins",
            larger="Number of Cookies",
            smaller_noun="the number of muffins",
            larger_noun="the number of cookies",
            rule="Each day, a bakery makes {n} more {n:cookie|cookies} than muffins.",
            comparisons=(
                "Each day, the bakery makes {n} {more|fewer} {n:cookie|cookies} than muffins.",
                "Each day, the bakery makes {n} {more|fewer} {n:muffin|muffins} than cookies.",
            ),
        ),
        TableContext(
            title="Canoes and Paddleboats",
            smaller="Number of Paddleboats",
            larger="Number of Canoes",
            smaller_noun="the number of paddleboats",
            larger_noun="the number of canoes",
            rule="Each week, campers rent {n} more {n:canoe|canoes} than paddleboats.",
            comparisons=(
                "Each week, campers rent {n} {more|fewer} {n:canoe|canoes} than paddleboats.",
                "Each week, campers rent {n} {more|fewer} {n:paddleboat|paddleboats} than canoes.",
            ),
        ),
        TableContext(
            title="Test Scores",
            smaller="Score Before Bonus",
            larger="Score After Bonus",
            smaller_noun="the score before the bonus",
            larger_noun="the score after the bonus",
            rule="A teacher adds {n} bonus {n:point|points} to each test score.",
            comparisons=(
                "Each score after the bonus is {n} {n:point|points} {higher|lower} "
                "than the score before it.",
                "Each score before the bonus is {n} {n:point|points} {higher|lower} "
                "than the score after it.",
            ),
        ),
        TableContext(
            title="Weights in Ounces",
            smaller="Working Scale",
            larger="Broken Scale",
            smaller_noun="the weight on the working scale",
            larger_noun="the weight on the broken scale",
            rule="A broken scale always shows {n} more {n:ounce|ounces} than a working scale.",
            comparisons=(
                "The broken scale always shows {n} {more|fewer} {n:ounce|ounces} "
                "than the working scale.",
                "The working scale always shows {n} {more|fewer} {n:ounce|ounces} "
                "than the broken scale.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
        ),
        TableContext(
            title="Temperatures",
            smaller="Morning (°F)",
            larger="Afternoon (°F)",
            smaller_noun="the morning temperature",
            larger_noun="the afternoon temperature",
            rule="Each afternoon is {n} {n:degree|degrees} warmer than that morning.",
            comparisons=(
                "Each afternoon is {n} {n:degree|degrees} {warmer|cooler} than that morning.",
                "Each morning is {n} {n:degree|degrees} {warmer|cooler} than that afternoon.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
        ),
        TableContext(
            title="{name}'s Orders",
            smaller="Items Ordered",
            larger="Items Sent",
            smaller_noun="the number of items ordered",
            larger_noun="the number of items sent",
            rule="{name} sends {n} free {n:gift|gifts} with each order.",
            comparisons=(
                "For each order, {name} sends {n} {more|fewer} {n:item|items} than were ordered.",
                "For each order, {n} {more|fewer} {n:item|items} are ordered than {name} sends.",
            ),
        ),
        TableContext(
            title="Toy Prices",
            smaller="Price Paid ($)",
            larger="Selling Price ($)",
            smaller_noun="the price the store paid",
            larger_noun="the selling price",
            rule="A toy store sells each toy for ${n} more than it paid for the toy.",
            comparisons=(
                "Each toy's selling price is ${n} {more|less} than the price the store paid.",
                "The price the store paid for each toy is ${n} {more|less} than its selling price.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            money=True,
        ),
        TableContext(
            title="Garden Plants",
            smaller="Tomato Plants",
            larger="Spinach Plants",
            smaller_noun="the number of tomato plants",
            larger_noun="the number of spinach plants",
            rule="Each garden has {n} more spinach {n:plant|plants} than tomato plants.",
            comparisons=(
                "Each garden has {n} {more|fewer} spinach {n:plant|plants} than tomato plants.",
                "Each garden has {n} {more|fewer} tomato {n:plant|plants} than spinach plants.",
            ),
        ),
        TableContext(
            title="Classroom Chairs",
            smaller="Number of Students",
            larger="Number of Chairs",
            smaller_noun="the number of students",
            larger_noun="the number of chairs",
            rule="Each classroom has {n} more {n:chair|chairs} than students.",
            comparisons=(
                "Each classroom has {n} {more|fewer} {n:chair|chairs} than students.",
                "Each classroom has {n} {more|fewer} {n:student|students} than chairs.",
            ),
        ),
    ),
    Operation.MULTIPLY: (
        TableContext(
            title="{name}'s Laps",
            smaller="Number of Laps",
            larger="Miles Run",
            smaller_noun="the number of laps",
            larger_noun="the number of miles {name} runs",
            rule="{name} runs {n} {n:mile|miles} for each lap.",
            larger_decimals=True,
        ),
        TableContext(
            title="Cooking Rice",
            smaller="Cups of Rice",
            larger="Cups of Water",
            smaller_noun="the number of cups of rice",
            larger_noun="the number of cups of water",
            rule="A recipe uses {n} {n:cup|cups} of water for each cup of rice.",
            smaller_decimals=True,
            larger_decimals=True,
        ),
        TableContext(
            title="Apples by the Pound",
            smaller="Pounds of Apples",
            larger="Cost ($)",
            smaller_noun="the number of pounds of apples",
            larger_noun="the cost in dollars",
            rule="Apples cost ${n} per pound.",
            smaller_decimals=True,
            larger_decimals=True,
            money=True,
        ),
        TableContext(
            title="Ribbon Bows",
            smaller="Number of Bows",
            larger="Feet of Ribbon",
            smaller_noun="the number of bows",
            larger_noun="the number of feet of ribbon",
            rule="{name} uses {n} {n:foot|feet} of ribbon for each bow.",
            larger_decimals=True,
        ),
        TableContext(
            title="Packages of Socks",
            smaller="Number of Packages",
            larger="Number of Socks",
            smaller_noun="the number of packages",
            larger_noun="the number of socks",
            rule="There are {n} socks in each package.",
        ),
        TableContext(
            title="Oranges",
            smaller="Number of Bags",
            larger="Number of Oranges",
            smaller_noun="the number of bags",
            larger_noun="the number of oranges",
            rule="There are {n} oranges in each bag.",
        ),
        TableContext(
            title="{name}'s Reading",
            smaller="Number of Months",
            larger="Books Read",
            smaller_noun="the number of months",
            larger_noun="the number of books {name} reads",
            rule="{name} reads {n} books every month.",
        ),
        TableContext(
            title="Amusement Park Rides",
            smaller="Number of Rides",
            larger="Number of Tickets",
            smaller_noun="the number of rides",
            larger_noun="the number of tickets",
            rule="Each ride at an amusement park costs {n} tickets.",
        ),
        TableContext(
            title="Pet Store Fish",
            smaller="Number of Aquariums",
            larger="Number of Fish",
            smaller_noun="the number of aquariums",
            larger_noun="the number of fish",
            rule="Each aquarium at a pet store has {n} fish.",
        ),
        TableContext(
            title="Boxes of Crayons",
            smaller="Number of Boxes",
            larger="Number of Crayons",
            smaller_noun="the number of boxes",
            larger_noun="the number of crayons",
            rule="There are {n} crayons in each box.",
        ),
        TableContext(
            title="Cafeteria Tables",
            smaller="Number of Tables",
            larger="Number of Chairs",
            smaller_noun="the number of tables",
            larger_noun="the number of chairs",
            rule="Each table in the cafeteria has {n} chairs.",
        ),
        TableContext(
            title="{name}'s Dog Walking",
            smaller="Dogs Walked",
            larger="Dollars Earned",
            smaller_noun="the number of dogs {name} walks",
            larger_noun="the number of dollars {name} earns",
            rule="{name} earns ${n} for walking each dog.",
            larger_decimals=True,
            money=True,
        ),
        TableContext(
            title="Soccer Teams",
            smaller="Number of Teams",
            larger="Number of Players",
            smaller_noun="the number of teams",
            larger_noun="the number of players",
            rule="Each soccer team has {n} players.",
        ),
        TableContext(
            title="Flowers in Vases",
            smaller="Number of Vases",
            larger="Number of Flowers",
            smaller_noun="the number of vases",
            larger_noun="the number of flowers",
            rule="Each vase holds {n} flowers.",
        ),
        TableContext(
            title="Burritos Made",
            smaller="Pounds of Meat",
            larger="Number of Burritos",
            smaller_noun="the number of pounds of meat",
            larger_noun="the number of burritos",
            rule="A chef makes {n} burritos with every pound of meat.",
            smaller_decimals=True,
        ),
        TableContext(
            title="Sticker Packs",
            smaller="Number of Packs",
            larger="Number of Stickers",
            smaller_noun="the number of packs",
            larger_noun="the number of stickers",
            rule="Each pack of stickers has {n} stickers.",
        ),
        TableContext(
            title="Garden Rows",
            smaller="Number of Rows",
            larger="Number of Plants",
            smaller_noun="the number of rows",
            larger_noun="the number of plants",
            rule="A garden has {n} plants in each row.",
        ),
        TableContext(
            title="{name}'s Savings",
            smaller="Number of Weeks",
            larger="Dollars Saved",
            smaller_noun="the number of weeks",
            larger_noun="the number of dollars {name} saves",
            rule="{name} saves ${n} every week.",
            larger_decimals=True,
            money=True,
        ),
        TableContext(
            title="Bracelets Sold",
            smaller="Number of Dollars",
            larger="Number of Bracelets",
            smaller_noun="the number of dollars",
            larger_noun="the number of bracelets {name} sells",
            rule="{name} sells {n} bracelets for 1 dollar.",
        ),
        TableContext(
            title="Red and Yellow Flowers",
            smaller="Red Flowers",
            larger="Yellow Flowers",
            smaller_noun="the number of red flowers",
            larger_noun="the number of yellow flowers",
            rule="Each vase has {n} times as many yellow flowers as red flowers.",
            comparisons=(
                "Each vase has {n} times as many yellow flowers as red flowers.",
                "Each vase has {n} times as many red flowers as yellow flowers.",
            ),
        ),
        TableContext(
            title="Bags of Marbles",
            smaller="Blue Marbles",
            larger="Red Marbles",
            smaller_noun="the number of blue marbles",
            larger_noun="the number of red marbles",
            rule="Each bag has {n} times as many red marbles as blue marbles.",
            comparisons=(
                "Each bag has {n} times as many red marbles as blue marbles.",
                "Each bag has {n} times as many blue marbles as red marbles.",
            ),
        ),
        TableContext(
            title="Farm Animals",
            smaller="Number of Horses",
            larger="Number of Cows",
            smaller_noun="the number of horses",
            larger_noun="the number of cows",
            rule="Each farm has {n} times as many cows as horses.",
            comparisons=(
                "Each farm has {n} times as many cows as horses.",
                "Each farm has {n} times as many horses as cows.",
            ),
        ),
        TableContext(
            title="Pencil Cases",
            smaller="Number of Pens",
            larger="Number of Pencils",
            smaller_noun="the number of pens",
            larger_noun="the number of pencils",
            rule="Each pencil case has {n} times as many pencils as pens.",
            comparisons=(
                "Each pencil case has {n} times as many pencils as pens.",
                "Each pencil case has {n} times as many pens as pencils.",
            ),
        ),
        TableContext(
            title="Birds at Feeders",
            smaller="Number of Cardinals",
            larger="Number of Sparrows",
            smaller_noun="the number of cardinals",
            larger_noun="the number of sparrows",
            rule="Each bird feeder has {n} times as many sparrows as cardinals.",
            comparisons=(
                "Each bird feeder has {n} times as many sparrows as cardinals.",
                "Each bird feeder has {n} times as many cardinals as sparrows.",
            ),
        ),
        TableContext(
            title="{name}'s Sticker Book",
            smaller="Heart Stickers",
            larger="Star Stickers",
            smaller_noun="the number of heart stickers",
            larger_noun="the number of star stickers",
            rule="Each page of {name}'s sticker book has {n} times as many star stickers as heart "
            "stickers.",
            comparisons=(
                "Each page of {name}'s sticker book has {n} times as many star stickers as "
                "heart stickers.",
                "Each page of {name}'s sticker book has {n} times as many heart stickers as "
                "star stickers.",
            ),
        ),
    ),
}
