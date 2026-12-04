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
