"""
The word-problem bank: the objects and templates that word a basic-operation question. The names
come from ``core.names``.

Every template takes the same slots, and may use any of them:
- ``{n1}`` and ``{n2}``: two different names;
- ``{a}`` and ``{b}``: the operands in presentation order;
- ``{obj}``: the object, plural, as in "How many {obj} are left?";
- ``{a_obj}`` and ``{b_obj}``: the object agreeing with ``{a}`` or ``{b}``, as in "{a} {a_obj}",
  which reads "1 sticker" or "5 stickers";
- ``{a:was|were}``, ``{b:page|pages}``: any other word that agrees with ``{a}`` or ``{b}``,
  singular first.

Addition and subtraction operands can be 1, so their templates use the agreeing slots wherever a
number meets a noun or a verb. Multiplication and division operands start at 2, so their
templates use ``{obj}``. A new template is one more string in its operation's tuple, and a new
operation is one more entry in ``TEMPLATES``.

New templates and objects go at the top of their tuples, and new names at the end of ``NAMES``.
The tests script ``random`` to take each tuple's templates from the end, the last object and the
first two names, so their wording stays the same. With comparisons on, the tests take them first,
and use no more problems of their operation than there are comparisons, so a new comparison
leaves them alone too. Other tests word every story, the new ones included, with a 1 wherever a
problem can give one, and fail on a plural word or verb beside it, as in "1 marbles".

Comparisons, which ask how many more one has than another, are kept apart in
``COMPARISON_TEMPLATES``: a part-part-whole representation, such as the strip diagram, can't show
them.

Two-step problems have their own templates, in ``TWO_STEP_TEMPLATES``, keyed by their shape. They
take the same slots, with ``{a}`` and ``{b}`` as the first step's operands, plus ``{c}``,
``{c_obj}`` and ``{c:...}`` for the second step's other operand. The first step's answer, which
the second step also uses, is never stated. Each of the 16 orders of two operations has an entry
for each place the first answer can take in the second step: its first number, as in
(a - b) ÷ c, or its second, as in c - (a + b), 32 in all. Where the second step multiplies or
divides, those places are the size of each group and the number of groups. An equation writes the
first step in brackets, so for any two operations some story puts the brackets on the first two
numbers and some on the last two. Text only and equations show them all, and a strip diagram the
five that one bar can show (``STRIP_TWO_STEP_SHAPES`` in
``core.basic_operations.representation``). Every two-step template ends by asking "how many
...?", and the word after it, or after "how many more", gives the letter that stands for the
answer in an equation (``unknown_letter``).
"""

import random
import re
from collections.abc import Sequence

from core.basic_operations.data import (
    BasicOperationQuestionData,
    Operation,
    TwoStepQuestionData,
    TwoStepShape,
    Unknown,
)
from core.names import NAMES

# Each object, singular and plural
OBJECTS = (
    ("eraser", "erasers"),
    ("toy car", "toy cars"),
    ("paper clip", "paper clips"),
    ("postcard", "postcards"),
    ("seed", "seeds"),
    ("magnet", "magnets"),
    ("sticker", "stickers"),
    ("marble", "marbles"),
    ("seashell", "seashells"),
    ("button", "buttons"),
    ("bead", "beads"),
    ("crayon", "crayons"),
    ("stamp", "stamps"),
    ("acorn", "acorns"),
    ("penny", "pennies"),
    ("book", "books"),
    ("apple", "apples"),
    ("pencil", "pencils"),
    ("bottle cap", "bottle caps"),
    ("leaf", "leaves"),
    ("coin", "coins"),
    ("block", "blocks"),
    ("card", "cards"),
)

TEMPLATES: dict[Operation, tuple[str, ...]] = {
    Operation.ADD: (
        "A school collected {a} {a:can|cans} of food on Monday and {b} {b:can|cans} on Tuesday. "
        "How many cans of food did the school collect in all?",
        "A parking lot had {a} {a:car|cars}. Then {b} more {b:car|cars} parked there. "
        "How many cars are in the parking lot now?",
        "A farm has {a} {a:cow|cows} and {b} {b:horse|horses}. How many animals are on the farm?",
        "The school play sold {a} {a:ticket|tickets} on Friday and {b} {b:ticket|tickets} on "
        "Saturday. How many tickets did the play sell in all?",
        "{n1} took {a} {a:step|steps} before lunch and {b} {b:step|steps} after lunch. "
        "How many steps did {n1} take in all?",
        "A museum had {a} {a:visitor|visitors} on Saturday and {b} {b:visitor|visitors} on "
        "Sunday. How many visitors did the museum have in all?",
        "The library had {a} {a:book|books}. It received {b} more {b:book|books}. "
        "How many books does the library have now?",
        "A farm picked {a} {a:apple|apples} and then picked {b} more. "
        "How many apples were picked in all?",
        "{n1} collected {a} {a_obj}. {n2} collected {b} {b_obj}. "
        "How many {obj} did they collect altogether?",
        "There {a:was|were} {a} {a_obj} in the bin. {n1} put in {b} more. "
        "How many {obj} are in the bin now?",
        "{n1} had {a} {a_obj} and found {b} more. How many {obj} does {n1} have now?",
        "{n1} read {a} {a:page|pages} on Monday and {b} {b:page|pages} on Tuesday. "
        "How many pages in all?",
        "{n1} scored {a} {a:point|points}, then scored {b} more {b:point|points}. "
        "How many points in all?",
        "A basket held {a} {a_obj}. {n1} added {b} more. How many {obj} are in the basket now?",
    ),
    Operation.SUBTRACT: (
        "The theater has {a} {a:seat|seats}. {b} of them {b:is|are} filled. "
        "How many seats are empty?",
        "A bus had {a} {a:passenger|passengers}. At the first stop, {b} {b:passenger|passengers} "
        "got off. How many passengers are on the bus now?",
        "{n1} had {a} {a_obj} and put {b} of them in a box. How many {obj} are not in the box?",
        "A store had {a} {a:bottle|bottles} of water and sold {b} of them. "
        "How many bottles of water does the store have left?",
        "A tree had {a} {a:leaf|leaves}. {b} {b:leaf|leaves} fell off. "
        "How many leaves are still on the tree?",
        "{n1} had {a} {a:dollar|dollars} and spent {b} {b:dollar|dollars}. "
        "How many dollars does {n1} have left?",
        "{n1} had {a} {a_obj}. {n1} gave away {b} of them. How many {obj} does {n1} have left?",
        "There {a:was|were} {a} {a_obj} on the shelf. {b} of them {b:was|were} sold. "
        "How many {obj} are left?",
        "{n1} had {a} {a_obj} and used {b}. How many {obj} are left?",
        "A book has {a} {a:page|pages}. {n1} has read {b} {b:page|pages}. "
        "How many pages are left to read?",
        "{n1} had {a} {a:point|points} and lost {b} {b:point|points}. "
        "How many points does {n1} have now?",
        "{n1} needs {a} {a_obj} in all and has {b} so far. How many more {obj} are needed?",
    ),
    # {a} groups of {b}: the whole is to find
    Operation.MULTIPLY: (
        "A frog hops {b} spaces each time it jumps. It jumps {a} times. "
        "How many spaces does the frog move in all?",
        "There are {a} tables in the classroom. {b} students sit at each table. "
        "How many students are there in all?",
        "A classroom has {a} rows of desks with {b} desks in each row. "
        "How many desks are in the classroom?",
        "{n1} reads {b} pages each day for {a} days. How many pages does {n1} read in all?",
        "There are {a} teams with {b} players on each team. How many players are there in all?",
        "{n1} puts {b} {obj} in each of {a} jars. How many {obj} are in the jars?",
        "{n1} saves {b} dollars each week for {a} weeks. How many dollars does {n1} save in all?",
        "{a} tables each have {b} {obj} on them. How many {obj} are on the tables?",
        "{n1} has {a} bags with {b} {obj} in each bag. How many {obj} are there in all?",
        "There are {a} boxes. Each box holds {b} {obj}. How many {obj} altogether?",
        "{n1} plants {a} rows with {b} flowers in each row. How many flowers did {n1} plant?",
        "Each basket has {b} {obj}. How many {obj} are in {a} baskets?",
        "{n1} buys {a} packs of {obj} with {b} in each pack. How many {obj} in all?",
        "{a} friends each have {b} {obj}. How many {obj} do they have together?",
    ),
    # {a} shared equally into {b} groups (partitive division): the size of each group is to find
    Operation.DIVIDE: (
        "A coach puts {a} players into {b} teams with the same number on each team. "
        "How many players are on each team?",
        "{n1} reads {a} pages in {b} days, the same number each day. "
        "How many pages does {n1} read each day?",
        "{a} students sit at {b} tables, with the same number at each table. "
        "How many students sit at each table?",
        "{n1} packs {a} {obj} equally into {b} boxes. How many {obj} go in each box?",
        "{n1} saved {a} dollars in {b} weeks, the same amount each week. "
        "How many dollars did {n1} save each week?",
        "A baker puts {a} muffins on {b} trays with the same number on each tray. "
        "How many muffins are on each tray?",
        "{n1} shares {a} {obj} equally among {b} friends. How many {obj} does each friend get?",
        "{a} {obj} are put into {b} equal groups. How many {obj} are in each group?",
        "{n1} puts {a} {obj} into {b} baskets with the same number in each. "
        "How many {obj} per basket?",
        "{b} students share {a} {obj} equally. How many {obj} does each student get?",
        "{a} {obj} are placed in {b} equal rows. How many {obj} are in each row?",
        "{n1} divides {a} {obj} into {b} equal piles. How many {obj} are in each pile?",
    ),
}

# How many more {n1} has than {n2}: {a} is the larger amount
COMPARISON_TEMPLATES: dict[Operation, tuple[str, ...]] = {
    Operation.SUBTRACT: (
        "{n1} scored {a} {a:point|points} and {n2} scored {b} {b:point|points}. "
        "How many more points did {n1} score than {n2}?",
        "{n1} has {a} {a_obj}. {n2} has {b} {b_obj}. "
        "How many fewer {obj} does {n2} have than {n1}?",
        "A school sold {a} {a:ticket|tickets} on Friday and {b} {b:ticket|tickets} on Saturday. "
        "How many more tickets were sold on Friday than on Saturday?",
        "{n1} has {a} {a_obj} and {n2} has {b} {b_obj}. "
        "How many more {obj} does {n1} have than {n2}?",
    ),
}

# {a} and {b} make the first step's answer, which the second step uses with {c}
TWO_STEP_TEMPLATES: dict[TwoStepShape, tuple[str, ...]] = {
    # ({a} + {b}) + {c}
    (Operation.ADD, Operation.ADD, Unknown.FIRST): (
        "A school sold {a} {a:ticket|tickets} on Friday, {b} on Saturday and {c} on Sunday. "
        "How many tickets did the school sell in all?",
        "{n1} had {a} {a_obj}. {n1} found {b} more on Monday and {c} more on Tuesday. "
        "How many {obj} does {n1} have now?",
        "A jar held {a} {a_obj}. {n1} added {b} more, and then {n2} added {c} more. "
        "How many {obj} are in the jar now?",
    ),
    # ({a} + {b}) - {c}
    (Operation.ADD, Operation.SUBTRACT, Unknown.FIRST): (
        "{n1} had {a} {a_obj} and found {b} more. Then {n1} gave {c} to {n2}. "
        "How many {obj} does {n1} have now?",
        "There {a:was|were} {a} {a_obj} in a box. {n1} put in {b} more, and then {n2} took out "
        "{c}. How many {obj} are in the box now?",
    ),
    # {c} groups of ({a} + {b})
    (Operation.ADD, Operation.MULTIPLY, Unknown.SECOND): (
        "{n1} puts {a} {a_obj} and then {b} more into each of {c} boxes. "
        "How many {obj} did {n1} pack?",
        "Each of {c} bags has {a} {a_obj} from {n1} and {b} from {n2}. "
        "How many {obj} are in the bags altogether?",
    ),
    # ({a} + {b}) groups of {c}
    (Operation.ADD, Operation.MULTIPLY, Unknown.FIRST): (
        "{n1} has {a} red {a:bag|bags} and {b} blue {b:bag|bags}, with {c} {obj} in each bag. "
        "How many {obj} does {n1} have in all?",
        "A shop put out {a} {a:box|boxes} of {obj} in the morning and {b} more {b:box|boxes} in "
        "the afternoon. Each box holds {c} {obj}. How many {obj} did the shop put out?",
    ),
    # ({a} + {b}) shared equally into {c} groups
    (Operation.ADD, Operation.DIVIDE, Unknown.FIRST): (
        "{n1} had {a} {a_obj} and got {b} more. {n1} shares them all equally among {c} friends. "
        "How many {obj} does each friend get?",
        "{n1} collected {a} {a_obj} and {n2} collected {b} {b_obj}. They put them all into {c} "
        "equal piles. How many {obj} are in each pile?",
    ),
    # {c} shared equally into ({a} + {b}) groups
    (Operation.ADD, Operation.DIVIDE, Unknown.SECOND): (
        "{n1} shares {c} {c_obj} equally among {a} {a:boy|boys} and {b} {b:girl|girls}. "
        "How many {obj} does each child get?",
        "{c} {c_obj} are put into {a} red {a:box|boxes} and {b} blue {b:box|boxes}, with the same "
        "number in each box. How many {obj} are in each box?",
    ),
    # ({a} - {b}) + {c}
    (Operation.SUBTRACT, Operation.ADD, Unknown.FIRST): (
        "{n1} had {a} {a_obj} and gave away {b}. Then {n1} found {c} more. "
        "How many {obj} does {n1} have now?",
        "There {a:was|were} {a} {a_obj} on the shelf. {b} {b:was|were} sold, and then {c} more "
        "{c:was|were} put out. How many {obj} are on the shelf now?",
    ),
    # ({a} - {b}) - {c}
    (Operation.SUBTRACT, Operation.SUBTRACT, Unknown.FIRST): (
        "A bus had {a} {a:passenger|passengers}. {b} got off at the first stop, and {c} got off "
        "at the second stop. How many passengers are still on the bus?",
        "{n1} had {a} {a_obj}. {n1} gave {b} to {n2} and then lost {c}. "
        "How many {obj} does {n1} have left?",
        "A box held {a} {a_obj}. {n1} took out {b}, and then {n2} took out {c}. "
        "How many {obj} are left in the box?",
    ),
    # {c} groups of ({a} - {b})
    (Operation.SUBTRACT, Operation.MULTIPLY, Unknown.SECOND): (
        "Each of {c} bags had {a} {obj}. {n1} took {b} out of each bag. "
        "How many {obj} are left in the bags altogether?",
        "There are {c} boxes with {a} {obj} in each box. {n1} takes {b} out of every box. "
        "How many {obj} are left in the boxes?",
    ),
    # ({a} - {b}) groups of {c}
    (Operation.SUBTRACT, Operation.MULTIPLY, Unknown.FIRST): (
        "{n1} had {a} boxes with {c} {obj} in each box, and gave {b} of the boxes to {n2}. "
        "How many {obj} does {n1} have left?",
        "{n1} filled {a} bags with {c} {obj} each, then gave away {b} of the bags. "
        "How many {obj} are in the bags {n1} kept?",
    ),
    # ({a} - {b}) shared equally into {c} groups
    (Operation.SUBTRACT, Operation.DIVIDE, Unknown.FIRST): (
        "A baker made {a} {a:muffin|muffins} and sold {b}. The baker put the rest on {c} trays "
        "with the same number on each tray. How many muffins are on each tray?",
        "{n1} has {a} {a_obj}. {n1} gives {b} to {n2} and then shares the rest equally among {c} "
        "friends. How many {obj} does each friend get?",
        "{n1} had {a} {a_obj} and used {b}. {n1} put the rest into {c} equal groups. "
        "How many {obj} are in each group?",
        "{n1} has {a} {a_obj}. {b} {b:is|are} in a box, and the rest are in {c} bags with the same "
        "number in each bag. How many {obj} are in each bag?",
    ),
    # {c} shared equally into ({a} - {b}) groups
    (Operation.SUBTRACT, Operation.DIVIDE, Unknown.SECOND): (
        "{n1} has {c} {c_obj} to share equally among {a} friends, but {b} of them {b:goes|go} "
        "home. How many {obj} does each friend who stayed get?",
        "{n1} had {a} boxes and gave away {b} of them. {n1} puts {c} {c_obj} equally into the "
        "boxes that are left. How many {obj} are in each box?",
    ),
    # ({a} groups of {b}) + {c}
    (Operation.MULTIPLY, Operation.ADD, Unknown.FIRST): (
        "{n1} bought {a} packs of {obj} with {b} in each pack. {n2} gave {n1} {c} more {c_obj}. "
        "How many {obj} does {n1} have now?",
        "{n1} has {a} bags with {b} {obj} in each bag, and {c} more {c_obj} on the table. "
        "How many {obj} does {n1} have in all?",
        "There are {a} boxes with {b} {obj} in each box. {n1} brings {c} more. "
        "How many {obj} are there now?",
    ),
    # {c} - ({a} groups of {b})
    (Operation.MULTIPLY, Operation.SUBTRACT, Unknown.SECOND): (
        "{n1} had {c} {c_obj} and put {b} in each of {a} boxes. How many {obj} are not in a box?",
        "{n1} had {c} {c_obj}. {n1} gave {a} friends {b} {obj} each. "
        "How many {obj} does {n1} have left?",
        "A store had {c} {c_obj}. It sold {a} packs with {b} {obj} in each pack. "
        "How many {obj} does the store have left?",
    ),
    # {c} groups of ({a} groups of {b})
    (Operation.MULTIPLY, Operation.MULTIPLY, Unknown.SECOND): (
        "There are {c} boxes. Each box holds {a} bags, and each bag holds {b} {obj}. "
        "How many {obj} are in the boxes altogether?",
        "{n1} buys {c} cartons. Each carton has {a} packs with {b} {obj} in each pack. "
        "How many {obj} did {n1} buy?",
    ),
    # ({a} groups of {b}) groups of {c}
    (Operation.MULTIPLY, Operation.MULTIPLY, Unknown.FIRST): (
        "There are {a} shelves with {b} boxes on each shelf, and each box holds {c} {obj}. "
        "How many {obj} are on the shelves?",
        "{n1} stacks {a} rows of boxes with {b} boxes in each row. Each box has {c} {obj} in it. "
        "How many {obj} are in the boxes?",
    ),
    # ({a} groups of {b}) shared equally into {c} groups
    (Operation.MULTIPLY, Operation.DIVIDE, Unknown.FIRST): (
        "{n1} buys {a} boxes of {obj} with {b} in each box, and shares them equally among {c} "
        "friends. How many {obj} does each friend get?",
        "There are {a} bags with {b} {obj} in each bag. The {obj} are put into {c} equal piles. "
        "How many {obj} are in each pile?",
    ),
    # {c} shared equally into ({a} groups of {b})
    (Operation.MULTIPLY, Operation.DIVIDE, Unknown.SECOND): (
        "{c} {c_obj} are shared equally among {a} tables with {b} students at each table. "
        "How many {obj} does each student get?",
        "{n1} has {a} bags with {b} pockets in each bag, and puts {c} {c_obj} equally into all the "
        "pockets. How many {obj} are in each pocket?",
    ),
    # ({a} shared equally into {b} groups) + {c}
    (Operation.DIVIDE, Operation.ADD, Unknown.FIRST): (
        "{n1} shares {a} {obj} equally among {b} friends. Then one friend finds {c} more. "
        "How many {obj} does that friend have now?",
        "{a} {obj} are put into {b} equal piles. {n1} adds {c} more to one pile. "
        "How many {obj} are in that pile now?",
    ),
    # ({a} shared equally into {b} groups) - {c}
    (Operation.DIVIDE, Operation.SUBTRACT, Unknown.FIRST): (
        "{n1} shares {a} {obj} equally among {b} friends. One friend loses {c} of them. "
        "How many {obj} does that friend have left?",
        "{a} {obj} are put into {b} equal boxes. {n1} takes {c} out of one box. "
        "How many {obj} are left in that box?",
    ),
    # {c} groups of ({a} shared equally into {b} groups)
    (Operation.DIVIDE, Operation.MULTIPLY, Unknown.SECOND): (
        "{n1} collects {a} {obj} in {b} days, the same number each day. At that rate, how many "
        "{obj} will {n1} collect in {c} days?",
        "{a} {obj} fill {b} boxes, with the same number in each box. "
        "How many {obj} would fill {c} boxes?",
    ),
    # ({a} shared equally into {b} groups) groups of {c}
    (Operation.DIVIDE, Operation.MULTIPLY, Unknown.FIRST): (
        "{a} boxes are shared equally among {b} friends. Each box holds {c} {obj}. "
        "How many {obj} does each friend get?",
        "{n1} sorts {a} bags equally onto {b} shelves. Each bag has {c} {obj} in it. "
        "How many {obj} are on each shelf?",
    ),
    # ({a} shared equally into {b} groups) shared equally into {c} groups
    (Operation.DIVIDE, Operation.DIVIDE, Unknown.FIRST): (
        "{a} {obj} are shared equally among {b} classes. Each class shares its {obj} equally "
        "among {c} tables. How many {obj} does each table get?",
        "{n1} puts {a} {obj} into {b} equal boxes, then splits each box's {obj} equally into {c} "
        "bags. How many {obj} are in each bag?",
    ),
    # {c} shared equally into ({a} shared equally into {b} groups)
    (Operation.DIVIDE, Operation.DIVIDE, Unknown.SECOND): (
        "{a} students are put into {b} equal teams. {n1} shares {c} {c_obj} equally among the "
        "students on one team. How many {obj} does each of them get?",
        "{n1} puts {a} boxes equally onto {b} shelves, and then shares {c} {c_obj} equally among "
        "the boxes on one shelf. How many {obj} are in each of those boxes?",
    ),
    # The other place of the first answer, for the orders that have only one above: kept last, so
    # the shapes above keep their order
    # {c} + ({a} + {b})
    (Operation.ADD, Operation.ADD, Unknown.SECOND): (
        "{n1} had {c} {c_obj}. Then {n1} got {a} from {n2} and {b} from a cousin. "
        "How many {obj} does {n1} have now?",
        "A shelf has {c} {c_obj}. {n1} brings {a} more, and {n2} brings {b} more. "
        "How many {obj} are on the shelf now?",
    ),
    # {c} - ({a} + {b})
    (Operation.ADD, Operation.SUBTRACT, Unknown.SECOND): (
        "{n1} had {c} {c_obj}. {n1} gave {a} to {n2} and {b} to a cousin. "
        "How many {obj} does {n1} have left?",
        "A box held {c} {c_obj}. {n1} took {a} and {n2} took {b}. "
        "How many {obj} are left in the box?",
    ),
    # {c} + ({a} - {b})
    (Operation.SUBTRACT, Operation.ADD, Unknown.SECOND): (
        "{n1} has {c} {c_obj}. {n2} had {a} {a_obj} and lost {b}. "
        "How many {obj} do they have together now?",
        "There {c:is|are} {c} {c_obj} in the red box. The blue box had {a} {a_obj}, and {b} "
        "{b:was|were} taken out. How many {obj} are in the two boxes now?",
    ),
    # {c} - ({a} - {b})
    (Operation.SUBTRACT, Operation.SUBTRACT, Unknown.SECOND): (
        "{n1} needs {c} {c_obj}. {n1} bought {a} and then gave {b} to {n2}. "
        "How many more {obj} does {n1} need?",
        "A class wants to collect {c} {c_obj}. They collected {a}, but {b} {b:was|were} lost. "
        "How many more {obj} do they need?",
    ),
    # {c} + ({a} groups of {b})
    (Operation.MULTIPLY, Operation.ADD, Unknown.SECOND): (
        "{n1} had {c} {c_obj} and bought {a} packs with {b} {obj} in each pack. "
        "How many {obj} does {n1} have now?",
        "A shelf has {c} loose {c_obj} and {a} boxes with {b} {obj} in each box. "
        "How many {obj} are on the shelf?",
    ),
    # ({a} groups of {b}) - {c}
    (Operation.MULTIPLY, Operation.SUBTRACT, Unknown.FIRST): (
        "{n1} bought {a} packs with {b} {obj} in each pack. {n1} used {c} {c_obj}. "
        "How many {obj} does {n1} have left?",
        "There are {a} rows with {b} {obj} in each row. {n1} takes away {c} {c_obj}. "
        "How many {obj} are left?",
    ),
    # {c} + ({a} shared equally into {b} groups)
    (Operation.DIVIDE, Operation.ADD, Unknown.SECOND): (
        "{n1} had {c} {c_obj}. Then {n1} got one equal share of {a} {obj} shared among {b} "
        "friends. How many {obj} does {n1} have now?",
        "A jar has {c} {c_obj}. {n1} splits {a} {obj} equally into {b} piles and adds one pile "
        "to the jar. How many {obj} are in the jar now?",
    ),
    # {c} - ({a} shared equally into {b} groups)
    (Operation.DIVIDE, Operation.SUBTRACT, Unknown.SECOND): (
        "A bus has {c} seats. {a} students split into {b} equal groups, and one group gets on. "
        "How many seats are empty?",
        "A store had {c} {c_obj}. A school ordered {a} {obj} in {b} equal boxes, and the store "
        "sent the first box. How many {obj} does the store have left?",
    ),
}


class _Count(int):
    """
    A number in a template, which also gives the word that agrees with it: ``{a:was|were}`` is
    "was" when ``a`` is 1, and "were" otherwise. Any other format spec formats the number, and
    none writes it with a comma in 1,000 and up.
    """

    def __format__(self, spec: str) -> str:
        if "|" in spec:
            singular, plural = spec.split("|")
            return singular if self == 1 else plural
        return super().__format__(spec or ",")


def word_problem_texts(
    questions: Sequence[BasicOperationQuestionData], *, comparisons: bool | Sequence[bool] = False
) -> list[str]:
    """
    Word each question with a template for its operation, two different names and an object.

    With ``comparisons``, an operation's ``COMPARISON_TEMPLATES`` join its templates for every
    question, or given one for each question, for those it's true for, as on a sheet mixing
    representations. No template is used twice for the same operation until all of that
    operation's templates that fit have been used.
    """
    compared = (
        [comparisons] * len(questions) if isinstance(comparisons, bool) else list(comparisons)
    )
    unused: dict[Operation, list[str]] = {}
    texts = []
    for data, compare in zip(questions, compared, strict=True):
        pool = TEMPLATES[data.operation]
        if compare:
            pool += COMPARISON_TEMPLATES.get(data.operation, ())
        template = _next_template(unused.setdefault(data.operation, []), pool)
        texts.append(_fill(template, data.operands))
    return texts


def two_step_texts(questions: Sequence[TwoStepQuestionData]) -> list[str]:
    """
    Word each two-step question with a template for its shape, two different names and an
    object.

    No template is used twice for the same shape until all of that shape's templates have been
    used.
    """
    unused: dict[TwoStepShape, list[str]] = {}
    texts = []
    for data in questions:
        template = _next_template(unused.setdefault(data.shape, []), TWO_STEP_TEMPLATES[data.shape])
        texts.append(_fill(template, data.given_numbers))
    return texts


# The first letter of the word after "how many", or "how many more", in any case: the question a
# two-step template ends with
_ASKED_LETTER = re.compile(r"how many (?:more )?(\w)", re.IGNORECASE)
# Letters that read as a digit or a sign: i and l as 1, o as 0, and x as the times sign
_LOOKALIKE_LETTERS = frozenset("ilox")
LOOKALIKE_STAND_IN = "n"  # the letter used instead of one of those


def unknown_letter(text: str) -> str:
    """
    Return the letter that stands for the number a worded problem asks for: the first letter of
    the word after its last "how many", or "how many more", in any case, as s for "How many
    stickers does each friend get?", "How many more stickers does Ana need?" or "At that rate,
    how many stickers...". A letter that reads as a digit or a sign gives ``LOOKALIKE_STAND_IN``
    instead: "How many leaves ..." gives n, not l. Raises ``ValueError`` if ``text`` doesn't ask
    "how many".
    """
    asked = _ASKED_LETTER.findall(text)
    if not asked:
        raise ValueError(f'No "how many" question in {text!r}.')
    letter = asked[-1].lower()
    return LOOKALIKE_STAND_IN if letter in _LOOKALIKE_LETTERS else letter


def _next_template(unused: list[str], pool: Sequence[str]) -> str:
    """
    Take the last template in ``unused`` that's in ``pool``, first adding ``pool`` shuffled to the
    end of ``unused`` if none is, as when it's empty.
    """
    fitting = [index for index, template in enumerate(unused) if template in pool]
    if not fitting:
        unused += random.sample(pool, len(pool))
        return unused.pop()
    return unused.pop(fitting[-1])


def _fill(template: str, numbers: Sequence[int]) -> str:
    """
    Fill ``template``'s slots with two different names, an object, and ``numbers`` in order as
    ``{a}``, ``{b}`` and ``{c}``, each with its agreeing object and words.
    """
    first_name, second_name = random.sample(NAMES, 2)
    singular, plural = random.choice(OBJECTS)
    slots: dict[str, object] = {}
    for slot, number in zip("abc", numbers, strict=False):
        slots[slot] = _Count(number)
        slots[f"{slot}_obj"] = singular if number == 1 else plural
    return template.format(n1=first_name, n2=second_name, obj=plural, **slots)
