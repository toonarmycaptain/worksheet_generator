"""
The context bank for tables of number pairs: real situations that relate two quantities, shared
by input-output tables and numerical patterns.

In every context, the larger quantity is the smaller one plus a number, n, or the smaller one
times n. ``CONTEXTS`` holds the contexts under that operation, ``Operation.ADD`` or
``Operation.MULTIPLY``. A table can take either quantity as its input, so each context serves
two operations: addition or subtraction, or multiplication or division.

A context's text takes these slots:
- ``{name}``: a person's name, from ``core.names``, in the ``title``, the ``rule``, a noun, or
  the ``situations``, ``question`` and ``amount``;
- ``{n}``: the rule's number, in the ``rule``, ``comparisons`` and ``amount``;
- ``{n:point|points}``: any word in those that agrees with n, singular first. Every ``amount``
  uses it, since a wrong answer can be 1. Elsewhere addition contexts use it wherever n meets a
  noun, since their n can be 1; multiplication's n is never 1: a whole n starts at 2, and a
  decimal one isn't whole;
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

    ``situations``, ``question`` and ``amount`` ask for the rule's number instead of stating it.
    ``labelled`` says whether each pair can belong to its own day or person, so that a table can
    name them in a first column, in any order. It is false where one quantity grows through the
    story, such as the guests who have arrived: its pairs are moments of one story, in order.
    """

    title: str  # "Packages of Socks", above the table
    smaller: str  # "Number of Packages", heading the smaller quantity's column or row
    larger: str  # "Number of Socks"
    smaller_noun: str  # "the number of packages", naming the smaller quantity in a sentence
    larger_noun: str  # "the number of socks"
    rule: str  # "There are {n} socks in each package.", stating how the two are related
    # The rule without its number, "Each package has the same number of socks.", in one wording
    # or more, any of which can stand before the question
    situations: tuple[str, ...]
    question: str  # "How many socks are in each package?", asking for the rule's number
    amount: str  # "{n} {n:sock|socks}", the rule's number with its unit, answering the question
    # The quantities compared, the larger as subject and then the smaller: ("Each garden has {n}
    # {more|fewer} spinach {n:plant|plants} than tomato plants.", ...), or ("Each vase has {n}
    # times as many yellow flowers as red flowers.", ...); empty for contexts with none
    comparisons: tuple[str, ...] = ()
    smaller_decimals: bool = False
    larger_decimals: bool = False
    money: bool = False
    labelled: bool = True


CONTEXTS: dict[Operation, tuple[TableContext, ...]] = {
    Operation.ADD: (
        TableContext(
            title="Class Party",
            smaller="Students Who Have Arrived",
            larger="Cookies at the Party",
            smaller_noun="the number of students who have arrived",
            larger_noun="the number of cookies at the party",
            rule="A party had {n} {n:cookie|cookies} before students arrived with 1 cookie each.",
            situations=(
                "There were some cookies at a party before any students arrived. Each student "
                "brings the same number of cookies.",
                "There were some cookies at a party before any students arrived. Each student "
                "brings 1 cookie.",
            ),
            question="How many cookies were there before any students arrived?",
            amount="{n} {n:cookie|cookies}",
            comparisons=(
                "The party always has {n} {more|fewer} {n:cookie|cookies} than students.",
                "The party always has {n} {more|fewer} {n:student|students} than cookies.",
            ),
            labelled=False,
        ),
        TableContext(
            title="Food Drive",
            smaller="Families Who Have Given",
            larger="Cans Collected",
            smaller_noun="the number of families who have given",
            larger_noun="the number of cans collected",
            rule="A food drive had {n} {n:can|cans} before families gave 1 can each.",
            situations=(
                "A food drive had some cans before any families gave. Each family gives the same "
                "number of cans.",
                "A food drive had some cans before any families gave. Each family gives 1 can.",
            ),
            question="How many cans were there before any families gave?",
            amount="{n} {n:can|cans}",
            comparisons=(
                "The number of cans collected is always {n} {more|less} than the number of "
                "families who have given.",
                "The number of families who have given is always {n} {more|less} than the number "
                "of cans collected.",
            ),
            labelled=False,
        ),
        TableContext(
            title="Potluck Dinner",
            smaller="Guests Who Have Arrived",
            larger="Dishes on the Table",
            smaller_noun="the number of guests who have arrived",
            larger_noun="the number of dishes on the table",
            rule="A table had {n} {n:dish|dishes} on it before guests arrived with 1 dish each.",
            situations=(
                "There were some dishes on a table before any guests arrived. Each guest brings "
                "the same number of dishes.",
                "There were some dishes on a table before any guests arrived. Each guest brings "
                "1 dish.",
            ),
            question="How many dishes were on the table before any guests arrived?",
            amount="{n} {n:dish|dishes}",
            comparisons=(
                "The dinner always has {n} {more|fewer} {n:dish|dishes} than guests.",
                "The dinner always has {n} {more|fewer} {n:guest|guests} than dishes.",
            ),
            labelled=False,
        ),
        TableContext(
            title="{name}'s Money Jar",
            smaller="Money Added ($)",
            larger="Money in the Jar ($)",
            smaller_noun="the amount of money added",
            larger_noun="the amount of money in the jar",
            rule="{name}'s jar had ${n} in it before {name} added any money.",
            situations=("There was already some money in {name}'s jar before {name} added any.",),
            question="How much money was in the jar before {name} added any?",
            amount="${n}",
            comparisons=(
                "The amount of money in the jar is always ${n} {more|less} than the amount added.",
                "The amount of money added is always ${n} {more|less} than the amount in the jar.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            money=True,
            labelled=False,
        ),
        TableContext(
            title="{name}'s Stickers",
            smaller="Stickers Bought",
            larger="Stickers in All",
            smaller_noun="the number of stickers {name} buys",
            larger_noun="the number of stickers {name} has in all",
            rule="{name} had {n} {n:sticker|stickers} before buying more.",
            situations=("{name} had some stickers, then bought more.",),
            question="How many stickers did {name} have before buying more?",
            amount="{n} {n:sticker|stickers}",
            comparisons=(
                "The number of stickers {name} has in all is always {n} {more|less} than the "
                "number bought.",
                "The number of stickers {name} buys is always {n} {more|less} than the number in "
                "all.",
            ),
            labelled=False,
        ),
        TableContext(
            title="Filling a Tank",
            smaller="Gallons Added",
            larger="Gallons in the Tank",
            smaller_noun="the number of gallons added",
            larger_noun="the number of gallons in the tank",
            rule="A tank had {n} {n:gallon|gallons} of water in it before more was added.",
            situations=("A tank had some water in it before more was added.",),
            question="How many gallons were in the tank before more was added?",
            amount="{n} {n:gallon|gallons}",
            comparisons=(
                "The number of gallons in the tank is always {n} {more|less} than the number "
                "added.",
                "The number of gallons added is always {n} {more|less} than the number in the "
                "tank.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            labelled=False,
        ),
        TableContext(
            title="Basketball Game",
            smaller="Second-Half Points",
            larger="Total Score",
            smaller_noun="the number of second-half points",
            larger_noun="the total score",
            rule="A basketball team scored {n} {n:point|points} in the first half of a game.",
            situations=(
                "A basketball team scored some points in the first half of a game, then more in "
                "the second half.",
            ),
            question="How many points did the team score in the first half?",
            amount="{n} {n:point|points}",
            comparisons=(
                "The total score is always {n} {n:point|points} {higher|lower} than the "
                "second-half score.",
                "The second-half score is always {n} {n:point|points} {higher|lower} than the "
                "total score.",
            ),
            labelled=False,
        ),
        TableContext(
            title="An Aunt and Her Nephew",
            smaller="Nephew's Age (years)",
            larger="Aunt's Age (years)",
            smaller_noun="the nephew's age",
            larger_noun="the aunt's age",
            rule="An aunt was {n} {n:year|years} old when her nephew was born.",
            situations=("An aunt is older than her nephew.",),
            question="How old was the aunt when her nephew was born?",
            amount="{n} {n:year|years} old",
            comparisons=(
                "The aunt is always {n} {n:year|years} {older|younger} than her nephew.",
                "The nephew is always {n} {n:year|years} {older|younger} than his aunt.",
            ),
            labelled=False,
        ),
        TableContext(
            title="Car Odometer",
            smaller="Miles Driven on the Trip",
            larger="Miles on the Odometer",
            smaller_noun="the number of miles driven on the trip",
            larger_noun="the number of miles on the odometer",
            rule="A car's odometer showed {n} {n:mile|miles} before a trip.",
            situations=(
                "A car's odometer, which counts every mile the car is driven, already showed "
                "some miles before a trip.",
            ),
            question="How many miles did the odometer show before the trip?",
            amount="{n} {n:mile|miles}",
            comparisons=(
                "The number of miles on the odometer is always {n} {more|less} than the number "
                "driven on the trip.",
                "The number of miles driven on the trip is always {n} {more|less} than the "
                "number on the odometer.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            labelled=False,
        ),
        TableContext(
            title="{name}'s Book",
            smaller="Pages Read This Week",
            larger="Pages Read in All",
            smaller_noun="the number of pages {name} reads this week",
            larger_noun="the number of pages {name} has read in all",
            rule="{name} had read {n} {n:page|pages} of a book before this week.",
            situations=("{name} had read some pages of a book before this week.",),
            question="How many pages had {name} read before this week?",
            amount="{n} {n:page|pages}",
            comparisons=(
                "The number of pages {name} has read in all is always {n} {more|less} than the "
                "number read this week.",
                "The number of pages {name} reads this week is always {n} {more|less} than the "
                "number read in all.",
            ),
            labelled=False,
        ),
        TableContext(
            title="Mountain Trail",
            smaller="Feet Climbed",
            larger="Feet Above Sea Level",
            smaller_noun="the number of feet climbed",
            larger_noun="the number of feet above sea level",
            rule="A mountain trail starts {n} {n:foot|feet} above sea level.",
            situations=("A mountain trail starts above sea level and only climbs.",),
            question="How many feet above sea level does the trail start?",
            amount="{n} {n:foot|feet}",
            comparisons=(
                "The number of feet above sea level is always {n} {more|less} than the number of "
                "feet climbed.",
                "The number of feet climbed is always {n} {more|less} than the number of feet "
                "above sea level.",
            ),
            smaller_decimals=True,
            larger_decimals=True,
            labelled=False,
        ),
        TableContext(
            title="Plant Heights",
            smaller="Start of Month (cm)",
            larger="End of Month (cm)",
            smaller_noun="the height at the start of the month",
            larger_noun="the height at the end of the month",
            rule="Each plant grows {n} {n:centimeter|centimeters} in a month.",
            situations=("Each plant grows the same number of centimeters in a month.",),
            question="How many centimeters does each plant grow in a month?",
            amount="{n} {n:centimeter|centimeters}",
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
            situations=(
                "The sale price of each book is the same amount less than the regular price.",
            ),
            question="How much less than the regular price is each sale price?",
            amount="${n}",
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
            situations=(
                "Each day, a bakery makes more cookies than muffins, always by the same number.",
            ),
            question="How many more cookies than muffins does the bakery make each day?",
            amount="{n} more {n:cookie|cookies}",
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
            situations=(
                "Each week, campers rent more canoes than paddleboats, always by the same number.",
            ),
            question="How many more canoes than paddleboats do campers rent each week?",
            amount="{n} more {n:canoe|canoes}",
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
            situations=("A teacher adds the same number of bonus points to each test score.",),
            question="How many bonus points does the teacher add to each score?",
            amount="{n} {n:point|points}",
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
            situations=(
                "A broken scale shows more ounces than a working scale, always by the same number.",
            ),
            question="How many more ounces does the broken scale show than the working scale?",
            amount="{n} more {n:ounce|ounces}",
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
            situations=("Each afternoon is the same number of degrees warmer than that morning.",),
            question="How many degrees warmer is each afternoon than that morning?",
            amount="{n} {n:degree|degrees}",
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
            situations=("{name} sends the same number of free gifts with each order.",),
            question="How many free gifts does {name} send with each order?",
            amount="{n} {n:gift|gifts}",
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
            situations=(
                "A toy store sells each toy for the same amount more than it paid for the toy.",
            ),
            question="How much more than the store paid is each selling price?",
            amount="${n}",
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
            situations=(
                "Each garden has more spinach plants than tomato plants, always by the "
                "same number.",
            ),
            question="How many more spinach plants than tomato plants does each garden have?",
            amount="{n} more spinach {n:plant|plants}",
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
            situations=(
                "Each classroom has more chairs than students, always by the same number.",
            ),
            question="How many more chairs than students does each classroom have?",
            amount="{n} more {n:chair|chairs}",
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
            situations=("{name} runs the same number of miles for each lap.",),
            question="How many miles does {name} run for each lap?",
            amount="{n} {n:mile|miles}",
            larger_decimals=True,
        ),
        TableContext(
            title="Cooking Rice",
            smaller="Cups of Rice",
            larger="Cups of Water",
            smaller_noun="the number of cups of rice",
            larger_noun="the number of cups of water",
            rule="A recipe uses {n} {n:cup|cups} of water for each cup of rice.",
            situations=("A recipe uses the same amount of water for each cup of rice.",),
            question="How many cups of water does the recipe use for each cup of rice?",
            amount="{n} {n:cup|cups} of water",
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
            situations=("Each pound of apples costs the same amount.",),
            question="How much does each pound of apples cost?",
            amount="${n}",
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
            situations=("{name} uses the same length of ribbon for each bow.",),
            question="How many feet of ribbon does {name} use for each bow?",
            amount="{n} {n:foot|feet} of ribbon",
            larger_decimals=True,
        ),
        TableContext(
            title="Packages of Socks",
            smaller="Number of Packages",
            larger="Number of Socks",
            smaller_noun="the number of packages",
            larger_noun="the number of socks",
            rule="There are {n} socks in each package.",
            situations=("Each package has the same number of socks.",),
            question="How many socks are in each package?",
            amount="{n} {n:sock|socks}",
        ),
        TableContext(
            title="Oranges",
            smaller="Number of Bags",
            larger="Number of Oranges",
            smaller_noun="the number of bags",
            larger_noun="the number of oranges",
            rule="There are {n} oranges in each bag.",
            situations=("Each bag has the same number of oranges.",),
            question="How many oranges are in each bag?",
            amount="{n} {n:orange|oranges}",
        ),
        TableContext(
            title="{name}'s Reading",
            smaller="Number of Months",
            larger="Books Read",
            smaller_noun="the number of months",
            larger_noun="the number of books {name} reads",
            rule="{name} reads {n} books every month.",
            situations=("{name} reads the same number of books every month.",),
            question="How many books does {name} read every month?",
            amount="{n} {n:book|books}",
            labelled=False,
        ),
        TableContext(
            title="Amusement Park Rides",
            smaller="Number of Rides",
            larger="Number of Tickets",
            smaller_noun="the number of rides",
            larger_noun="the number of tickets",
            rule="Each ride at an amusement park costs {n} tickets.",
            situations=("Each ride at an amusement park costs the same number of tickets.",),
            question="How many tickets does each ride cost?",
            amount="{n} {n:ticket|tickets}",
        ),
        TableContext(
            title="Pet Store Fish",
            smaller="Number of Aquariums",
            larger="Number of Fish",
            smaller_noun="the number of aquariums",
            larger_noun="the number of fish",
            rule="Each aquarium at a pet store has {n} fish.",
            situations=("Each aquarium at a pet store has the same number of fish.",),
            question="How many fish are in each aquarium?",
            amount="{n} fish",
        ),
        TableContext(
            title="Boxes of Crayons",
            smaller="Number of Boxes",
            larger="Number of Crayons",
            smaller_noun="the number of boxes",
            larger_noun="the number of crayons",
            rule="There are {n} crayons in each box.",
            situations=("Each box has the same number of crayons.",),
            question="How many crayons are in each box?",
            amount="{n} {n:crayon|crayons}",
        ),
        TableContext(
            title="Cafeteria Tables",
            smaller="Number of Tables",
            larger="Number of Chairs",
            smaller_noun="the number of tables",
            larger_noun="the number of chairs",
            rule="Each table in the cafeteria has {n} chairs.",
            situations=("Each table in the cafeteria has the same number of chairs.",),
            question="How many chairs does each table have?",
            amount="{n} {n:chair|chairs}",
        ),
        TableContext(
            title="{name}'s Dog Walking",
            smaller="Dogs Walked",
            larger="Dollars Earned",
            smaller_noun="the number of dogs {name} walks",
            larger_noun="the number of dollars {name} earns",
            rule="{name} earns ${n} for walking each dog.",
            situations=("{name} earns the same amount for walking each dog.",),
            question="How much does {name} earn for walking each dog?",
            amount="${n}",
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
            situations=("Each soccer team has the same number of players.",),
            question="How many players are on each team?",
            amount="{n} {n:player|players}",
        ),
        TableContext(
            title="Flowers in Vases",
            smaller="Number of Vases",
            larger="Number of Flowers",
            smaller_noun="the number of vases",
            larger_noun="the number of flowers",
            rule="Each vase holds {n} flowers.",
            situations=("Each vase holds the same number of flowers.",),
            question="How many flowers does each vase hold?",
            amount="{n} {n:flower|flowers}",
        ),
        TableContext(
            title="Burritos Made",
            smaller="Pounds of Meat",
            larger="Number of Burritos",
            smaller_noun="the number of pounds of meat",
            larger_noun="the number of burritos",
            rule="A chef makes {n} burritos with every pound of meat.",
            situations=("A chef makes the same number of burritos with every pound of meat.",),
            question="How many burritos does the chef make with every pound of meat?",
            amount="{n} {n:burrito|burritos}",
            smaller_decimals=True,
        ),
        TableContext(
            title="Sticker Packs",
            smaller="Number of Packs",
            larger="Number of Stickers",
            smaller_noun="the number of packs",
            larger_noun="the number of stickers",
            rule="Each pack of stickers has {n} stickers.",
            situations=("Each pack of stickers has the same number of stickers.",),
            question="How many stickers are in each pack?",
            amount="{n} {n:sticker|stickers}",
        ),
        TableContext(
            title="Garden Rows",
            smaller="Number of Rows",
            larger="Number of Plants",
            smaller_noun="the number of rows",
            larger_noun="the number of plants",
            rule="A garden has {n} plants in each row.",
            situations=("Each row of a garden has the same number of plants.",),
            question="How many plants are in each row?",
            amount="{n} {n:plant|plants}",
        ),
        TableContext(
            title="{name}'s Savings",
            smaller="Number of Weeks",
            larger="Dollars Saved",
            smaller_noun="the number of weeks",
            larger_noun="the number of dollars {name} saves",
            rule="{name} saves ${n} every week.",
            situations=("{name} saves the same amount every week.",),
            question="How much does {name} save every week?",
            amount="${n}",
            larger_decimals=True,
            money=True,
            labelled=False,
        ),
        TableContext(
            title="Bracelets Sold",
            smaller="Number of Dollars",
            larger="Number of Bracelets",
            smaller_noun="the number of dollars",
            larger_noun="the number of bracelets {name} sells",
            rule="{name} sells {n} bracelets for 1 dollar.",
            situations=("{name} sells the same number of bracelets for every dollar.",),
            question="How many bracelets does {name} sell for 1 dollar?",
            amount="{n} {n:bracelet|bracelets}",
        ),
        TableContext(
            title="Red and Yellow Flowers",
            smaller="Red Flowers",
            larger="Yellow Flowers",
            smaller_noun="the number of red flowers",
            larger_noun="the number of yellow flowers",
            rule="Each vase has {n} times as many yellow flowers as red flowers.",
            situations=(
                "The number of yellow flowers in each vase is always the same number of "
                "times the number of red flowers.",
            ),
            question="How many times as many yellow flowers as red flowers are in each vase?",
            amount="{n} {n:time|times} as many",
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
            situations=(
                "The number of red marbles in each bag is always the same number of times "
                "the number of blue marbles.",
            ),
            question="How many times as many red marbles as blue marbles are in each bag?",
            amount="{n} {n:time|times} as many",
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
            situations=(
                "The number of cows on each farm is always the same number of times the "
                "number of horses.",
            ),
            question="How many times as many cows as horses does each farm have?",
            amount="{n} {n:time|times} as many",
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
            situations=(
                "The number of pencils in each pencil case is always the same number of "
                "times the number of pens.",
            ),
            question="How many times as many pencils as pens are in each pencil case?",
            amount="{n} {n:time|times} as many",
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
            situations=(
                "The number of sparrows at each bird feeder is always the same number of "
                "times the number of cardinals.",
            ),
            question="How many times as many sparrows as cardinals are at each bird feeder?",
            amount="{n} {n:time|times} as many",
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
            situations=(
                "The number of star stickers on each page of {name}'s sticker book is "
                "always the same number of times the number of heart stickers.",
            ),
            question="How many times as many star stickers as heart stickers are on each page?",
            amount="{n} {n:time|times} as many",
            comparisons=(
                "Each page of {name}'s sticker book has {n} times as many star stickers as "
                "heart stickers.",
                "Each page of {name}'s sticker book has {n} times as many heart stickers as "
                "star stickers.",
            ),
        ),
    ),
}
