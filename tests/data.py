"""Test data shared by more than one test module."""

from core.basic_operations.data import Operation
from core.discrete_data.topics import FriendsTopic, NumberListTopic, SurveyTopic
from core.figures.flat import CutFigure, LatticePolygon
from core.input_output_tables.contexts import TableContext
from core.placevalue.data import PlaceValueForm

STANDARD, EXPANDED, UNIT, EXPANDED_NOTATION, WORD, BLOCKS = PlaceValueForm  # in the enum's order

TIMES = "\N{MULTIPLICATION SIGN}"
MINUS = "\N{MINUS SIGN}"
DIVIDED_BY = "\N{DIVISION SIGN}"

# Table contexts standing in for the bank's, which grows, so that a new context doesn't change
# what a test expects
SOCKS = TableContext(
    title="Packages of Socks",
    smaller="Number of Packages",
    larger="Number of Socks",
    smaller_noun="the number of packages",
    larger_noun="the number of socks",
    rule="There are {n} socks in each package.",
)
ORANGES = TableContext(
    title="Oranges",
    smaller="Number of Bags",
    larger="Number of Oranges",
    smaller_noun="the number of bags",
    larger_noun="the number of oranges",
    rule="There are {n} oranges in each bag.",
)
READING = TableContext(
    title="{name}'s Reading",
    smaller="Number of Months",
    larger="Books Read",
    smaller_noun="the number of months",
    larger_noun="the number of books {name} reads",
    rule="{name} reads {n} books every month.",
)
SALE = TableContext(
    title="Book Sale",
    smaller="Sale Price ($)",
    larger="Regular Price ($)",
    smaller_noun="the sale price",
    larger_noun="the regular price",
    rule="The sale price of each book is ${n} less than the regular price.",
)
GIFTS = TableContext(
    title="{name}'s Orders",
    smaller="Items Ordered",
    larger="Items Sent",
    smaller_noun="the number of items ordered",
    larger_noun="the number of items sent",
    rule="{name} sends {n} free {n:gift|gifts} with each order.",
)
TABLE_CONTEXTS = {Operation.ADD: (SALE, GIFTS), Operation.MULTIPLY: (SOCKS, ORANGES, READING)}

# Data-set topics and names standing in for the banks', which grow, so that a new topic or name
# doesn't change what a test expects
FRUIT = SurveyTopic(
    title="Favorite Fruit",
    category_header="Fruit",
    favorite="fruit",
    categories=("apples", "bananas", "grapes", "pears", "plums"),
)
CANS = FriendsTopic(
    title="Cans Collected",
    unit="cans",
    unit_singular="can",
    verb="collect",
    verb_past="collected",
    intro="{count} friends collected cans for a food drive.",
)
CLASSES = NumberListTopic(
    title="Students in Each Class",
    axis_title="Number of Students",
    ticks=range(15, 31),
    unit="classes",
    unit_singular="class",
    phrase="have {amount}",
    amount_singular="student",
    amount_plural="students",
    intro="The list shows how many students are in each class at {person}'s school.",
)
COINS = NumberListTopic(
    title="Coins in a Piggy Bank",
    axis_title="Value of Coin (cents)",
    ticks=range(0, 31, 5),
    unit="coins",
    unit_singular="coin",
    phrase="are worth {amount}",
    amount_singular="cent",
    amount_plural="cents",
    intro="{person} emptied a piggy bank. The list shows the value of each coin in cents.",
    possible_values=(5, 10, 25),
)
NAMES = ("Ana", "Ben", "Cy", "Dot", "Eve")

# the complex pattern's slots when a test makes ``random.shuffle`` reverse its list: L to A
REVERSED_SLOTS = (11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0)
# the slots of a real case (tile 1 in H, tile 2 in J, tile 3 in K, ...): three clean blocks
REAL_CASE_SLOTS = (7, 9, 10, 6, 4, 8, 0, 3, 11, 1, 5, 2)

SIX_SQUARE = LatticePolygon(((0, 0), (6, 0), (6, 6), (0, 6)))
# the 6 by 6 square cut into a 2 by 6 rectangle, a 4 by 4 square and two triangles
RECTANGLE_SQUARE_CUT = CutFigure(
    SIX_SQUARE,
    (
        ((0, 0), (2, 0), (2, 6), (0, 6)),
        ((2, 0), (6, 0), (6, 4), (2, 4)),
        ((2, 4), (6, 4), (6, 6)),
        ((2, 4), (6, 6), (2, 6)),
    ),
)
