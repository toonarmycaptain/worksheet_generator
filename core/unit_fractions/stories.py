"""
The bank of stories a sums question tells: the same unit fraction of one whole, taken some number
of times, together at most the whole.

New stories go at the end, so that a story's position, which a question keeps, still finds it.
"""

from dataclasses import dataclass

# The days a story that lists them names, in order
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass(frozen=True)
class SumStory:
    """
    A story of the same unit fraction of one whole taken some number of times. ``setup`` tells
    it, with ``{name}`` where a person's name goes, ``{unit}`` where the unit fraction goes, and
    ``{count}`` where the number of times goes, when it says it.

    When it doesn't, ``times`` (singular, plural) says what's counted, "for 3 days", or with
    ``days``, the days can be listed instead, "on Monday, Tuesday, and Wednesday". The question
    asks for the fraction of ``whole`` that ``done`` in all: "the fraction of a bale of hay that
    Ana gives the horse in all".
    """

    setup: str
    times: tuple[str, str] | None
    days: bool
    whole: str
    done: str


SUM_STORIES = (
    SumStory(
        "{name} gives a horse {unit} of a bale of hay each day",
        ("day", "days"),
        True,
        "a bale of hay",
        "{name} gives the horse",
    ),
    SumStory(
        "{name} reads {unit} of a book each night",
        ("night", "nights"),
        False,
        "the book",
        "{name} reads",
    ),
    SumStory(
        "{name} walks {unit} of a mile each morning",
        ("morning", "mornings"),
        False,
        "a mile",
        "{name} walks",
    ),
    SumStory(
        "{name} paints {unit} of a fence each day",
        ("day", "days"),
        True,
        "the fence",
        "{name} paints",
    ),
    SumStory(
        "A plant grows {unit} of an inch each week",
        ("week", "weeks"),
        False,
        "an inch",
        "the plant grows",
    ),
    SumStory(
        "{name} drinks {unit} of a bottle of water each hour",
        ("hour", "hours"),
        False,
        "the bottle of water",
        "{name} drinks",
    ),
    SumStory(
        "{name} practices the piano for {unit} of an hour each day",
        ("day", "days"),
        True,
        "an hour",
        "{name} practices",
    ),
    SumStory(
        "{name} uses {unit} of a cup of flour for each batch of muffins. "
        "{name} makes {count} batches",
        None,
        False,
        "a cup of flour",
        "{name} uses",
    ),
    SumStory(
        "{count} friends share a pizza. Each friend eats {unit} of the pizza",
        None,
        False,
        "the pizza",
        "the friends eat",
    ),
    SumStory(
        "{name} feeds a fish {unit} of a scoop of food each day",
        ("day", "days"),
        True,
        "a scoop of food",
        "{name} feeds the fish",
    ),
    SumStory(
        "A snail crawls {unit} of a meter each minute",
        ("minute", "minutes"),
        False,
        "a meter",
        "the snail crawls",
    ),
    SumStory(
        "{name} fills {unit} of a jar with marbles each day",
        ("day", "days"),
        True,
        "the jar",
        "{name} fills",
    ),
    SumStory(
        "{name} pours {unit} of a carton of milk into each of {count} glasses",
        None,
        False,
        "the carton of milk",
        "{name} pours",
    ),
    SumStory(
        "{name} knits {unit} of a scarf each day",
        ("day", "days"),
        True,
        "the scarf",
        "{name} knits",
    ),
    SumStory(
        "{name} swims {unit} of a mile each day", ("day", "days"), True, "a mile", "{name} swims"
    ),
    SumStory(
        "{name} colors {unit} of a poster each day",
        ("day", "days"),
        True,
        "the poster",
        "{name} colors",
    ),
    SumStory(
        "{name} runs {unit} of a kilometer each lap. {name} runs {count} laps",
        None,
        False,
        "a kilometer",
        "{name} runs",
    ),
    SumStory(
        "{count} students each plant {unit} of a garden",
        None,
        False,
        "the garden",
        "the students plant",
    ),
)
