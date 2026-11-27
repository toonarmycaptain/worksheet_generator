"""
Small objects that pictures show, to count, to make a set, or to go with a story: their kinds,
their names for a question's wording ("How many trucks?"), and what stories they suit.
"""

from enum import StrEnum


class DrawnObject(StrEnum):
    """An object a picture can show. Values are stable identifiers for the API and storage."""

    AMERICAN_FOOTBALL = "american_football"  # oval, with laces
    ANT = "ant"
    APPLE = "apple"
    BAG = "bag"  # a shopping bag with a handle
    BALL = "ball"  # plain, with a curved stripe
    BALLOON = "balloon"
    BANANA = "banana"
    BASEBALL = "baseball"
    BASKETBALL = "basketball"
    BELL = "bell"  # a hand bell
    BIRD = "bird"
    BLOCK = "block"  # a cube
    BOOK = "book"
    BRICK = "brick"  # a box with three holes through it
    BUS = "bus"
    BUTTON = "button"
    CAN = "can"  # a cylinder, with a rim and a pull tab
    CANDLE = "candle"  # a tall cylinder, lit, wax dripping from its top
    CANDY_BAR = "candy_bar"  # lying tilted, its wrapper torn open at one end
    CAR = "car"
    CAT = "cat"  # its face
    CEREAL_BOX = "cereal_box"  # a tall box with a bowl drawn on it
    CHAIR = "chair"
    CHOCOLATE_BAR = "chocolate_bar"  # standing up, its wrapper torn open to show its squares
    CHOCOLATE_BOX = "chocolate_box"  # a triangular prism lying down, with a label round it
    COOKIE = "cookie"
    COUNTER = "counter"  # a plain circle
    CRAYON = "crayon"
    CUPCAKE = "cupcake"
    DOG = "dog"  # its face
    DRUM = "drum"  # with two drumsticks
    DUCK = "duck"
    ERASER = "eraser"  # a flat box, a paper sleeve round most of it
    FISH = "fish"
    FLOWER = "flower"
    FOOTBALL = "football"  # round, of pentagons and hexagons
    FROG = "frog"  # from the side, facing right
    GIFT = "gift"  # a present, with a ribbon and bow, wider than it's high
    GLOBE = "globe"  # a sphere on a stand, its axis tilted
    GRANOLA_BAR = "granola_bar"
    GUITAR = "guitar"
    HARD_CANDY = "hard_candy"  # a wrapped sweet
    HOUSE = "house"
    ICE_CREAM_CONE = "ice_cream_cone"  # empty, point down, its sides a waffle grid
    JERSEY = "jersey"
    JUICE_BOX = "juice_box"  # a box with a straw
    LEAF = "leaf"
    LOLLIPOP = "lollipop"
    MARACA = "maraca"
    MARBLE = "marble"  # a small sphere with a dark swirl inside
    MUSICAL_TRIANGLE = "musical_triangle"  # hung from a string, with its beater
    NUMBER_CUBE = "number_cube"  # a cube with one to six dots on its faces
    ORANGE = "orange"  # a sphere with a stem and a leaf
    PAPER_TOWEL_ROLL = "paper_towel_roll"  # a cylinder with a tube through it
    PARTY_HAT = "party_hat"  # a cone, point up, with dots and a pompom
    PENCIL = "pencil"
    PIZZA = "pizza"  # from above
    RABBIT = "rabbit"  # its face
    RIDGE_TENT = "ridge_tent"  # a triangular prism lying on a side face, a door at each end
    ROUND_CAKE = "round_cake"  # from the side, its top an oval
    SANDWICH = "sandwich"  # a square sandwich from above
    SEAT = "seat"  # a theater seat from the front; filled in, a child sits in it
    SNAIL = "snail"  # from the side, facing right
    SQUARE_CAKE = "square_cake"  # from above, with icing round its edge
    SQUARE_GIFT = "square_gift"  # a gift as high as it's wide
    STAR = "star"
    STONE_PYRAMID = "stone_pyramid"  # a square pyramid of stone blocks
    TALL_GIFT = "tall_gift"  # a gift higher than it's wide
    TAMBOURINE = "tambourine"
    TEDDY_BEAR = "teddy_bear"
    TENT = "tent"
    TOOLBOX = "toolbox"  # a box with a lid, a latch and a handle
    TREE = "tree"
    TROPHY = "trophy"
    TRUCK = "truck"
    TURTLE = "turtle"
    XYLOPHONE = "xylophone"  # with a mallet


# Each object's name, singular and plural
OBJECT_NAMES: dict[DrawnObject, tuple[str, str]] = {
    DrawnObject.AMERICAN_FOOTBALL: ("American football", "American footballs"),
    DrawnObject.ANT: ("ant", "ants"),
    DrawnObject.APPLE: ("apple", "apples"),
    DrawnObject.BAG: ("bag", "bags"),
    DrawnObject.BALL: ("ball", "balls"),
    DrawnObject.BALLOON: ("balloon", "balloons"),
    DrawnObject.BANANA: ("banana", "bananas"),
    DrawnObject.BASEBALL: ("baseball", "baseballs"),
    DrawnObject.BASKETBALL: ("basketball", "basketballs"),
    DrawnObject.BELL: ("bell", "bells"),
    DrawnObject.BIRD: ("bird", "birds"),
    DrawnObject.BLOCK: ("block", "blocks"),
    DrawnObject.BOOK: ("book", "books"),
    DrawnObject.BRICK: ("brick", "bricks"),
    DrawnObject.BUS: ("bus", "buses"),
    DrawnObject.BUTTON: ("button", "buttons"),
    DrawnObject.CAN: ("can", "cans"),
    DrawnObject.CANDLE: ("candle", "candles"),
    DrawnObject.CANDY_BAR: ("candy bar", "candy bars"),
    DrawnObject.CAR: ("car", "cars"),
    DrawnObject.CAT: ("cat", "cats"),
    DrawnObject.CEREAL_BOX: ("cereal box", "cereal boxes"),
    DrawnObject.CHAIR: ("chair", "chairs"),
    DrawnObject.CHOCOLATE_BAR: ("chocolate bar", "chocolate bars"),
    DrawnObject.CHOCOLATE_BOX: ("chocolate box", "chocolate boxes"),
    DrawnObject.COOKIE: ("cookie", "cookies"),
    DrawnObject.COUNTER: ("counter", "counters"),
    DrawnObject.CRAYON: ("crayon", "crayons"),
    DrawnObject.CUPCAKE: ("cupcake", "cupcakes"),
    DrawnObject.DOG: ("dog", "dogs"),
    DrawnObject.DRUM: ("drum", "drums"),
    DrawnObject.DUCK: ("duck", "ducks"),
    DrawnObject.ERASER: ("eraser", "erasers"),
    DrawnObject.FISH: ("fish", "fish"),
    DrawnObject.FLOWER: ("flower", "flowers"),
    DrawnObject.FOOTBALL: ("football", "footballs"),
    DrawnObject.FROG: ("frog", "frogs"),
    DrawnObject.GIFT: ("gift", "gifts"),
    DrawnObject.GLOBE: ("globe", "globes"),
    DrawnObject.GRANOLA_BAR: ("granola bar", "granola bars"),
    DrawnObject.GUITAR: ("guitar", "guitars"),
    DrawnObject.HARD_CANDY: ("hard candy", "hard candies"),
    DrawnObject.HOUSE: ("house", "houses"),
    DrawnObject.ICE_CREAM_CONE: ("ice cream cone", "ice cream cones"),
    DrawnObject.JERSEY: ("jersey", "jerseys"),
    DrawnObject.JUICE_BOX: ("juice box", "juice boxes"),
    DrawnObject.LEAF: ("leaf", "leaves"),
    DrawnObject.LOLLIPOP: ("lollipop", "lollipops"),
    DrawnObject.MARACA: ("maraca", "maracas"),
    DrawnObject.MARBLE: ("marble", "marbles"),
    DrawnObject.MUSICAL_TRIANGLE: ("triangle", "triangles"),
    DrawnObject.NUMBER_CUBE: ("number cube", "number cubes"),
    DrawnObject.ORANGE: ("orange", "oranges"),
    DrawnObject.PAPER_TOWEL_ROLL: ("paper towel roll", "paper towel rolls"),
    DrawnObject.PARTY_HAT: ("party hat", "party hats"),
    DrawnObject.PENCIL: ("pencil", "pencils"),
    DrawnObject.PIZZA: ("pizza", "pizzas"),
    DrawnObject.RABBIT: ("rabbit", "rabbits"),
    DrawnObject.RIDGE_TENT: ("tent", "tents"),
    DrawnObject.ROUND_CAKE: ("cake", "cakes"),
    DrawnObject.SANDWICH: ("sandwich", "sandwiches"),
    DrawnObject.SEAT: ("seat", "seats"),
    DrawnObject.SNAIL: ("snail", "snails"),
    DrawnObject.SQUARE_CAKE: ("cake", "cakes"),
    DrawnObject.SQUARE_GIFT: ("gift", "gifts"),
    DrawnObject.STAR: ("star", "stars"),
    DrawnObject.STONE_PYRAMID: ("stone pyramid", "stone pyramids"),
    DrawnObject.TALL_GIFT: ("gift", "gifts"),
    DrawnObject.TAMBOURINE: ("tambourine", "tambourines"),
    DrawnObject.TEDDY_BEAR: ("teddy bear", "teddy bears"),
    DrawnObject.TENT: ("tent", "tents"),
    DrawnObject.TOOLBOX: ("toolbox", "toolboxes"),
    DrawnObject.TREE: ("tree", "trees"),
    DrawnObject.TROPHY: ("trophy", "trophies"),
    DrawnObject.TRUCK: ("truck", "trucks"),
    DrawnObject.TURTLE: ("turtle", "turtles"),
    DrawnObject.XYLOPHONE: ("xylophone", "xylophones"),
}

# Other names some objects go by, singular and plural, for a story to use instead
OTHER_NAMES: dict[DrawnObject, tuple[tuple[str, str], ...]] = {
    DrawnObject.HARD_CANDY: (("lolly", "lollies"),),
}


class ObjectUse(StrEnum):
    """What a story can do with an object. Values are stable identifiers for the API and
    storage."""

    SHARING = "sharing"  # a group of them shared out among people
    CUTTING = "cutting"  # one of them cut into equal parts and shared


# What each object suits, for objects that stories use: houses and animals aren't shared out
OBJECT_USES: dict[DrawnObject, frozenset[ObjectUse]] = {
    DrawnObject.APPLE: frozenset({ObjectUse.SHARING}),
    DrawnObject.BALL: frozenset({ObjectUse.SHARING}),
    DrawnObject.BALLOON: frozenset({ObjectUse.SHARING}),
    DrawnObject.BANANA: frozenset({ObjectUse.SHARING}),
    DrawnObject.BASEBALL: frozenset({ObjectUse.SHARING}),
    DrawnObject.BASKETBALL: frozenset({ObjectUse.SHARING}),
    DrawnObject.BLOCK: frozenset({ObjectUse.SHARING}),
    DrawnObject.BOOK: frozenset({ObjectUse.SHARING}),
    DrawnObject.BUTTON: frozenset({ObjectUse.SHARING}),
    DrawnObject.CANDLE: frozenset({ObjectUse.SHARING}),
    DrawnObject.CANDY_BAR: frozenset({ObjectUse.SHARING}),
    DrawnObject.CHOCOLATE_BAR: frozenset({ObjectUse.SHARING, ObjectUse.CUTTING}),
    DrawnObject.COOKIE: frozenset({ObjectUse.SHARING}),
    DrawnObject.CRAYON: frozenset({ObjectUse.SHARING}),
    DrawnObject.CUPCAKE: frozenset({ObjectUse.SHARING}),
    DrawnObject.ERASER: frozenset({ObjectUse.SHARING}),
    DrawnObject.FOOTBALL: frozenset({ObjectUse.SHARING}),
    DrawnObject.GIFT: frozenset({ObjectUse.SHARING}),
    DrawnObject.GRANOLA_BAR: frozenset({ObjectUse.SHARING}),
    DrawnObject.HARD_CANDY: frozenset({ObjectUse.SHARING}),
    DrawnObject.JUICE_BOX: frozenset({ObjectUse.SHARING}),
    DrawnObject.LOLLIPOP: frozenset({ObjectUse.SHARING}),
    DrawnObject.MARBLE: frozenset({ObjectUse.SHARING}),
    DrawnObject.ORANGE: frozenset({ObjectUse.SHARING}),
    DrawnObject.PENCIL: frozenset({ObjectUse.SHARING}),
    DrawnObject.PIZZA: frozenset({ObjectUse.CUTTING}),
    DrawnObject.ROUND_CAKE: frozenset({ObjectUse.CUTTING}),
    DrawnObject.SANDWICH: frozenset({ObjectUse.CUTTING}),
    DrawnObject.SQUARE_CAKE: frozenset({ObjectUse.CUTTING}),
    DrawnObject.TEDDY_BEAR: frozenset({ObjectUse.SHARING}),
    DrawnObject.TROPHY: frozenset({ObjectUse.SHARING}),
}


def objects_for(use: ObjectUse) -> tuple[DrawnObject, ...]:
    """Return the objects that suit ``use``, in the order of ``DrawnObject``."""
    return tuple(kind for kind in DrawnObject if use in OBJECT_USES.get(kind, frozenset()))
