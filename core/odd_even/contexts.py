"""
The story banks for odd and even questions: groups that pair up, and objects with numbers on
them.

A story's text takes these slots:
- ``{name}``: a person's name, from ``core.names``;
- ``{n}``: how many are in the group, in a pair story's ``setup``;
- ``{asked}``: "even" or "odd", in a numbered story's ``rule``.

A new story is one more entry at the top of its tuple, so the tests, which take stories from the
end, keep their wording.
"""

from dataclasses import dataclass

from core.drawn_objects import DrawnObject


@dataclass(frozen=True)
class PairStory:
    """A group of people or things that pair up, worded for asking whether all of them can."""

    setup: str  # "{name}'s class has {n} students. They pair up for a game."
    everyone: str  # "Will every student have a partner?", one way of asking
    anyone_left: str  # "Will any student be left without a partner?", the other
    paired: str  # "every student has a partner", what happens when the group is even
    left: str  # "one student has no partner", what happens when it is odd
    largest: int  # the most the group can realistically hold


@dataclass(frozen=True)
class NumberedStory:
    """Six objects of one ``kind`` with numbers on them, and a rule picking the even or odd
    ones."""

    kind: DrawnObject
    setup: str  # "These six basketball jerseys are hanging on a wall."
    rule: str  # "{name}'s favorite players each have an {asked} number on their jerseys."
    question: str  # "Which list shows only the numbers of {name}'s favorite players?"
    instruction: str  # "Write the numbers of {name}'s favorite players.", the written form
    largest: int  # the largest number such an object realistically carries
    zero: bool  # whether such an object can carry 0


PAIR_STORIES = (
    PairStory(
        setup="After the party, {n} shoes are in a pile by the door.",
        everyone="Does every shoe have a match?",
        anyone_left="Is any shoe left without a match?",
        paired="every shoe has a match",
        left="one shoe has no match",
        largest=100,
    ),
    PairStory(
        setup="On a field trip to the zoo, {n} students each need a buddy.",
        everyone="Will every student have a buddy?",
        anyone_left="Will any student be left without a buddy?",
        paired="every student has a buddy",
        left="one student has no buddy",
        largest=200,
    ),
    PairStory(
        setup="In science class, {n} students work with lab partners.",
        everyone="Will every student have a lab partner?",
        anyone_left="Will any student be left without a lab partner?",
        paired="every student has a lab partner",
        left="one student has no lab partner",
        largest=40,
    ),
    PairStory(
        setup="At summer camp, {n} campers ride 2 to a canoe.",
        everyone="Will every canoe have 2 campers?",
        anyone_left="Will any camper paddle alone?",
        paired="every canoe has 2 campers",
        left="one camper paddles alone",
        largest=100,
    ),
    PairStory(
        setup="At the pet store, {n} rabbits share cages, 2 to a cage.",
        everyone="Will every rabbit share a cage?",
        anyone_left="Will any rabbit be alone in a cage?",
        paired="every rabbit shares a cage",
        left="one rabbit is alone in a cage",
        largest=40,
    ),
    PairStory(
        setup="A swimming class has {n} students. They are put into buddy pairs.",
        everyone="Will every student have a buddy?",
        anyone_left="Will any student be left without a buddy?",
        paired="every student has a buddy",
        left="one student has no buddy",
        largest=60,
    ),
    PairStory(
        setup="At tennis practice, {n} players play in pairs.",
        everyone="Will every player have a partner?",
        anyone_left="Will any player be left without a partner?",
        paired="every player has a partner",
        left="one player has no partner",
        largest=60,
    ),
    PairStory(
        setup="On the pond, {n} ducks swim in pairs.",
        everyone="Does every duck have a partner?",
        anyone_left="Is any duck swimming alone?",
        paired="every duck has a partner",
        left="one duck swims alone",
        largest=60,
    ),
    PairStory(
        setup="On a field trip, {n} students sit 2 to a seat on the bus.",
        everyone="Will every student share a seat?",
        anyone_left="Will any student sit alone?",
        paired="every student shares a seat",
        left="one student sits alone",
        largest=200,
    ),
    PairStory(
        setup="The school band has {n} members. They march in rows of 2.",
        everyone="Will every row have 2 members?",
        anyone_left="Will any member march alone?",
        paired="every row has 2 members",
        left="one member marches alone",
        largest=999,
    ),
    PairStory(
        setup="At a dance class, {n} dancers each need a partner.",
        everyone="Will every dancer have a partner?",
        anyone_left="Will any dancer be left without a partner?",
        paired="every dancer has a partner",
        left="one dancer has no partner",
        largest=200,
    ),
    PairStory(
        setup="{name} has {n} socks and puts them together in pairs.",
        everyone="Will every sock be in a pair?",
        anyone_left="Will any sock be left without a match?",
        paired="every sock is in a pair",
        left="one sock has no match",
        largest=100,
    ),
    PairStory(
        setup="{name}'s class has {n} students. They pair up for a game.",
        everyone="Will every student have a partner?",
        anyone_left="Will any student be left without a partner?",
        paired="every student has a partner",
        left="one student has no partner",
        largest=40,
    ),
)

NUMBERED_STORIES = (
    NumberedStory(
        kind=DrawnObject.SEAT,
        setup="These six seats are in one row of a theater.",
        rule="Seats with {asked} numbers are on the left side of the theater.",
        question="Which list shows only the numbers of the seats on the left side?",
        instruction="Write the numbers of the seats on the left side.",
        largest=60,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.TENT,
        setup="Six tents are set up at a campground.",
        rule="Tents with {asked} numbers are on the lake side of the camp.",
        question="Which list shows only the numbers of the tents on the lake side?",
        instruction="Write the numbers of the tents on the lake side.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.DUCK,
        setup="Six rubber ducks are floating in a duck race.",
        rule="Every duck with an {asked} number wins a prize.",
        question="Which list shows only the numbers of the ducks that win a prize?",
        instruction="Write the numbers of the ducks that win a prize.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.GIFT,
        setup="Six gifts are on the raffle table.",
        rule="{name} wins every gift with an {asked} number.",
        question="Which list shows only the numbers of the gifts {name} wins?",
        instruction="Write the numbers of the gifts {name} wins.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.BOOK,
        setup="Six library books are on a cart.",
        rule="Books with {asked} numbers go on the shelf by the window.",
        question="Which list shows only the numbers of the books for the shelf by the window?",
        instruction="Write the numbers of the books for the shelf by the window.",
        largest=9999,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.BALLOON,
        setup="Six balloons are tied up at a fair game.",
        rule="Popping a balloon with an {asked} number wins a prize.",
        question="Which list shows only the numbers of the balloons that win a prize?",
        instruction="Write the numbers of the balloons that win a prize.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.FISH,
        setup="Six fish are in the fishing game at the fair.",
        rule="{name} catches every fish with an {asked} number.",
        question="Which list shows only the numbers of the fish {name} catches?",
        instruction="Write the numbers of the fish {name} catches.",
        largest=99,
        zero=True,
    ),
    NumberedStory(
        kind=DrawnObject.TRUCK,
        setup="Six delivery trucks are parked at the warehouse.",
        rule="Trucks with {asked} numbers deliver on {name}'s street today.",
        question="Which list shows only the numbers of the trucks that deliver on {name}'s street?",
        instruction="Write the numbers of the trucks that deliver on {name}'s street.",
        largest=999,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.BLOCK,
        setup="{name} has six number blocks.",
        rule="{name} stacks every block with an {asked} number.",
        question="Which list shows only the numbers of the blocks {name} stacks?",
        instruction="Write the numbers of the blocks {name} stacks.",
        largest=99,
        zero=True,
    ),
    NumberedStory(
        kind=DrawnObject.CUPCAKE,
        setup="Six cupcakes at the bake sale have number flags.",
        rule="{name} buys every cupcake with an {asked} number.",
        question="Which list shows only the numbers of the cupcakes {name} buys?",
        instruction="Write the numbers of the cupcakes {name} buys.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.TURTLE,
        setup="Six turtles are in a turtle race.",
        rule="The turtles with {asked} numbers race first.",
        question="Which list shows only the numbers of the turtles that race first?",
        instruction="Write the numbers of the turtles that race first.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.TROPHY,
        setup="Six race trophies are ready for the trophy case. Each shows a runner's place.",
        rule="Trophies for {asked} places go on the top shelf.",
        question="Which list shows only the numbers of the trophies for the top shelf?",
        instruction="Write the numbers of the trophies for the top shelf.",
        largest=99,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.BAG,
        setup="Six goodie bags are ready to hand out. Each has a student's class number.",
        rule="Students with {asked} numbers get their bags first.",
        question="Which list shows only the numbers of the bags handed out first?",
        instruction="Write the numbers of the bags handed out first.",
        largest=40,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.BUS,
        setup="Six buses are waiting at the bus station.",
        rule="{name} can take any bus with an {asked} number.",
        question="Which list shows only the numbers of the buses {name} can take?",
        instruction="Write the numbers of the buses {name} can take.",
        largest=999,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.CAR,
        setup="Six race cars are lined up at the start.",
        rule="{name} is cheering for each car with an {asked} number.",
        question="Which list shows only the numbers of the cars {name} is cheering for?",
        instruction="Write the numbers of the cars {name} is cheering for.",
        largest=99,
        zero=True,
    ),
    NumberedStory(
        kind=DrawnObject.HOUSE,
        setup="These six houses are on one street.",
        rule="The houses on {name}'s side of the street have {asked} numbers.",
        question="Which list shows only the numbers of the houses on {name}'s side?",
        instruction="Write the numbers of the houses on {name}'s side of the street.",
        largest=9999,
        zero=False,
    ),
    NumberedStory(
        kind=DrawnObject.JERSEY,
        setup="These six basketball jerseys are hanging on a wall.",
        rule="{name}'s favorite players each have an {asked} number on their jerseys.",
        question="Which list shows only the numbers of {name}'s favorite players?",
        instruction="Write the numbers of {name}'s favorite players.",
        largest=99,
        zero=True,
    ),
)
