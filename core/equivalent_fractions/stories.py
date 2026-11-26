"""
The stories equivalent fractions questions tell: two people each with a fraction of a whole the
same size, or each going a distance, for the student to say whether the two are the same.

New stories go at the top of each bank. Tests script ``random`` to take stories from the end of
a bank, so their wording stays the same.
"""

from dataclasses import dataclass

from core.drawn_objects import DrawnObject
from core.fraction_models.number_lines import LengthUnit
from core.fraction_models.pictures import Representation

MILES = (LengthUnit.MILE, LengthUnit.KILOMETER)
SHORT = (LengthUnit.FOOT, LengthUnit.METER, LengthUnit.YARD)
SMALL = (LengthUnit.INCH, LengthUnit.FOOT, LengthUnit.METER)


@dataclass(frozen=True)
class Story:
    """
    A story of two people. Each has a sentence, ``sentence`` with ``{name}``, ``{fraction}``,
    ``{size}`` and ``{unit}`` filled in: "Ana ate 2/4 of a pizza." The second person's
    ``{size}`` is " the same size", for a whole; a distance is in one of ``units``.

    The question asks whether ``both``, with ``{first}`` and ``{second}`` filled in, ``base``
    ``amount``: "Did Ana and Ben eat the same amount?". ``theirs`` names both in a statement
    ("They ate the same amount."); in a claim, ``ours`` is both and ``mine`` one, who ``past``
    ``more``: "I ate more", "My frog jumped farther".

    A whole is drawn as ``representation``, as ``look`` or as a plain shape; a distance, with
    ``units``, on a number line.
    """

    sentence: str
    both: str
    past: str
    base: str
    amount: str
    more: str
    mine: str
    ours: str
    theirs: str
    units: tuple[LengthUnit, ...] = ()
    representation: Representation | None = None
    look: DrawnObject | None = None


def _whole(
    sentence: str,
    past: str,
    base: str,
    representation: Representation,
    look: DrawnObject | None = None,
) -> Story:
    """Return a story of two wholes the same size, each person's fraction of theirs."""
    return Story(
        sentence=sentence,
        both="{first} and {second}",
        past=past,
        base=base,
        amount="the same amount",
        more="more",
        mine="I",
        ours="We",
        theirs="They",
        representation=representation,
        look=look,
    )


def _distance(
    sentence: str, past: str, base: str, units: tuple[LengthUnit, ...], thing: str | None = None
) -> Story:
    """Return a story of two distances, each person's own, or with ``thing``, of the person's
    thing: "Ana's frog"."""
    if thing is None:
        return Story(
            sentence=sentence,
            both="{first} and {second}",
            past=past,
            base=base,
            amount="the same distance",
            more="farther",
            mine="I",
            ours="We",
            theirs="They",
            units=units,
        )
    return Story(
        sentence=sentence,
        both=f"{{first}}'s {thing} and {{second}}'s {thing}",
        past=past,
        base=base,
        amount="the same distance",
        more="farther",
        mine=f"My {thing}",
        ours=f"Our {thing}s",
        theirs=f"The {thing}s",
        units=units,
    )


# Two wholes the same size, a fraction of each
WHOLE_STORIES = (
    _whole("{name} ate {fraction} of a tortilla{size}.", "ate", "eat", Representation.CIRCLE),
    _whole("{name} painted {fraction} of a fence{size}.", "painted", "paint", Representation.STRIP),
    _whole(
        "{name} planted flowers in {fraction} of a garden{size}.",
        "planted",
        "plant",
        Representation.GRID,
    ),
    _whole(
        "{name} colored {fraction} of a banner{size}.", "colored", "color", Representation.STRIP
    ),
    _whole("{name} ate {fraction} of a pan of brownies{size}.", "ate", "eat", Representation.GRID),
    _whole("{name} sewed {fraction} of a quilt{size}.", "sewed", "sew", Representation.GRID),
    _whole(
        "{name} ate {fraction} of a chocolate bar{size}.",
        "ate",
        "eat",
        Representation.GRID,
        DrawnObject.CHOCOLATE_BAR,
    ),
    _whole("{name} ate {fraction} of a pie{size}.", "ate", "eat", Representation.CIRCLE),
    _whole(
        "{name} ate {fraction} of a pizza{size}.",
        "ate",
        "eat",
        Representation.CIRCLE,
        DrawnObject.PIZZA,
    ),
    _whole("{name} colored {fraction} of a poster{size}.", "colored", "color", Representation.GRID),
)

# Two distances, in a unit, each drawn on a number line
DISTANCE_STORIES = (
    _distance("{name}'s toy car rolled {fraction} {unit}.", "rolled", "roll", SHORT, "toy car"),
    _distance("{name}'s snail crawled {fraction} {unit}.", "crawled", "crawl", SMALL, "snail"),
    _distance("{name}'s frog jumped {fraction} {unit}.", "jumped", "jump", SHORT, "frog"),
    _distance(
        "{name}'s paper airplane flew {fraction} {unit}.",
        "flew",
        "fly",
        SHORT,
        "paper airplane",
    ),
    _distance("{name} skated {fraction} {unit}.", "skated", "skate", MILES),
    _distance("{name} hiked {fraction} {unit} on a trail.", "hiked", "hike", MILES),
    _distance("{name} swam {fraction} {unit}.", "swam", "swim", (LengthUnit.KILOMETER,)),
    _distance("{name} rode a bike {fraction} {unit}.", "rode", "ride", MILES),
    _distance("{name} ran {fraction} {unit}.", "ran", "run", MILES),
    _distance("{name} walked {fraction} {unit}.", "walked", "walk", MILES),
)
