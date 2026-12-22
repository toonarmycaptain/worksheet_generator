"""Test data shared by more than one test module."""

from decimal import Decimal

from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.discrete_data.topics import FriendsTopic, NumberListTopic, SurveyTopic
from core.figures.flat import CutFigure, LatticePolygon
from core.numerical_patterns.data import (
    ChoiceRule,
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestionData,
    PatternNumberQuestionData,
    PatternQuestion,
    PatternShown,
    PatternTableQuestionData,
    QuadrantGrid,
    Reason,
    RuleGiven,
    Statement,
    TableForm,
    Wording,
)
from core.placevalue.data import PlaceValueForm
from core.question import MultipleChoice, Question
from core.table_contexts import TableContext
from core.word_problem_equations.data import (
    Equation,
    EquationQuestionData,
    StoryValueQuestionData,
    ValueQuestionData,
    WordedStory,
)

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
    situations=("Each package has the same number of socks.",),
    question="How many socks are in each package?",
    amount="{n} {n:sock|socks}",
)
ORANGES = TableContext(
    title="Oranges",
    smaller="Number of Bags",
    larger="Number of Oranges",
    smaller_noun="the number of bags",
    larger_noun="the number of oranges",
    rule="There are {n} oranges in each bag.",
    situations=("Each bag has the same number of oranges.",),
    question="How many oranges are in each bag?",
    amount="{n} {n:orange|oranges}",
)
READING = TableContext(
    title="{name}'s Reading",
    smaller="Number of Months",
    larger="Books Read",
    smaller_noun="the number of months",
    larger_noun="the number of books {name} reads",
    rule="{name} reads {n} books every month.",
    situations=("{name} reads the same number of books every month.",),
    question="How many books does {name} read every month?",
    amount="{n} {n:book|books}",
)
SALE = TableContext(
    title="Book Sale",
    smaller="Sale Price ($)",
    larger="Regular Price ($)",
    smaller_noun="the sale price",
    larger_noun="the regular price",
    rule="The sale price of each book is ${n} less than the regular price.",
    situations=("The sale price of each book is the same amount less than the regular price.",),
    question="How much less than the regular price is each sale price?",
    amount="${n}",
)
GIFTS = TableContext(
    title="{name}'s Orders",
    smaller="Items Ordered",
    larger="Items Sent",
    smaller_noun="the number of items ordered",
    larger_noun="the number of items sent",
    rule="{name} sends {n} free {n:gift|gifts} with each order.",
    situations=("{name} sends the same number of free gifts with each order.",),
    question="How many free gifts does {name} send with each order?",
    amount="{n} {n:gift|gifts}",
)
TABLE_CONTEXTS = {Operation.ADD: (SALE, GIFTS), Operation.MULTIPLY: (SOCKS, ORANGES, READING)}
# A context whose larger quantity grows from a starting amount, told in two wordings
PARTY = TableContext(
    title="Class Party",
    smaller="Students Who Have Arrived",
    larger="Cookies at the Party",
    smaller_noun="the number of students who have arrived",
    larger_noun="the number of cookies at the party",
    rule="A party had {n} {n:cookie|cookies} before students arrived with 1 cookie each.",
    situations=(
        "There were some cookies at a party before any students arrived. Each student brings the "
        "same number of cookies.",
        "There were some cookies at a party before any students arrived. Each student brings 1 "
        "cookie.",
    ),
    question="How many cookies were there before any students arrived?",
    amount="{n} {n:cookie|cookies}",
    labelled=False,
)

# Contexts with comparisons: the quantities compared with the larger as subject, then the smaller
GARDEN = TableContext(
    title="Garden Plants",
    smaller="Tomato Plants",
    larger="Spinach Plants",
    smaller_noun="the number of tomato plants",
    larger_noun="the number of spinach plants",
    rule="Each garden has {n} more spinach {n:plant|plants} than tomato plants.",
    situations=(
        "Each garden has more spinach plants than tomato plants, always by the same number.",
    ),
    question="How many more spinach plants than tomato plants does each garden have?",
    amount="{n} more spinach {n:plant|plants}",
    comparisons=(
        "Each garden has {n} {more|fewer} spinach {n:plant|plants} than tomato plants.",
        "Each garden has {n} {more|fewer} tomato {n:plant|plants} than spinach plants.",
    ),
)
SCORES = TableContext(
    title="Test Scores",
    smaller="Score Before",
    larger="Score After",
    smaller_noun="the score before the bonus",
    larger_noun="the score after the bonus",
    rule="A teacher adds {n} bonus {n:point|points} to each test score.",
    situations=("A teacher adds the same number of bonus points to each test score.",),
    question="How many bonus points does the teacher add to each score?",
    amount="{n} {n:point|points}",
    comparisons=(
        "Each score after the bonus is {n} {n:point|points} {higher|lower}"
        " than the score before it.",
        "Each score before the bonus is {n} {n:point|points} {higher|lower}"
        " than the score after it.",
    ),
)
FLOWERS = TableContext(
    title="Red and Yellow Flowers",
    smaller="Red Flowers",
    larger="Yellow Flowers",
    smaller_noun="the number of red flowers",
    larger_noun="the number of yellow flowers",
    rule="Each vase has {n} times as many yellow flowers as red flowers.",
    situations=("Each vase has more yellow flowers than red flowers.",),
    question="How many times as many yellow flowers as red flowers are in each vase?",
    amount="{n} {n:time|times} as many",
    comparisons=(
        "Each vase has {n} times as many yellow flowers as red flowers.",
        "Each vase has {n} times as many red flowers as yellow flowers.",
    ),
)
MARBLES = TableContext(
    title="Bags of Marbles",
    smaller="Blue Marbles",
    larger="Red Marbles",
    smaller_noun="the number of blue marbles",
    larger_noun="the number of red marbles",
    rule="Each bag has {n} times as many red marbles as blue marbles.",
    situations=("Each bag has more red marbles than blue marbles.",),
    question="How many times as many red marbles as blue marbles are in each bag?",
    amount="{n} {n:time|times} as many",
    comparisons=(
        "Each bag has {n} times as many red marbles as blue marbles.",
        "Each bag has {n} times as many blue marbles as red marbles.",
    ),
)
STICKERS = TableContext(
    title="{name}'s Stickers",
    smaller="Heart Stickers",
    larger="Star Stickers",
    smaller_noun="the number of heart stickers",
    larger_noun="the number of star stickers",
    rule="Each page of {name}'s book has {n} times as many star stickers as heart stickers.",
    situations=("Each page of {name}'s book has more star stickers than heart stickers.",),
    question="How many times as many star stickers as heart stickers are on each page?",
    amount="{n} {n:time|times} as many",
    comparisons=(
        "Each page of {name}'s book has {n} times as many star stickers as heart stickers.",
        "Each page of {name}'s book has {n} times as many heart stickers as star stickers.",
    ),
)
COMPARISON_CONTEXTS = {
    Operation.ADD: (SALE, GARDEN, SCORES),
    Operation.MULTIPLY: (SOCKS, FLOWERS, MARBLES, ORANGES, STICKERS),
}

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


def equation(left: str, right: str) -> Equation:
    """Return the equation ``left`` = ``right``, each side read by ``parse``."""
    return Equation(parse(left), parse(right))


BASEBALLS = WordedStory(
    "Ava ordered 6 boxes of baseballs with 12 baseballs in each box. Ava used 15 of the "
    "baseballs during a game.",
    None,
    "b",
    "the number of baseballs not used",
    "57 baseballs were not used",
    False,
)
TICKETS = WordedStory(
    "Dev bought 3 tickets that each cost the same amount and paid $10 for parking. Dev spent "
    "$47 in all.",
    None,
    "p",
    "the price of each ticket, in dollars",
    None,
    True,
)
EQUATION_DATA = EquationQuestionData(BASEBALLS, True, equation("b", "6 * 12 - 15"))
VALUE_DATA = ValueQuestionData(equation("n", "1368 ÷ 18 + 1"), True, 77)
STORY_VALUE_DATA = StoryValueQuestionData(TICKETS, equation("3 * p + 10", "47"), True, 19)
EQUATION_CHOICE = Question(
    EQUATION_DATA,
    MultipleChoice(
        (
            equation("b", "6 + 12 - 15"),
            equation("b", "6 * 12 - 15"),
            equation("b", "6 * (12 - 15)"),
            equation("b", "6 * 12 + 15"),
        ),
        frozenset({1}),
    ),
)
VALUE_CHOICE = Question(VALUE_DATA, MultipleChoice((75, 77, 86, 81), frozenset({1})))


def pairs(*written: tuple[str, str]) -> NumberPairs:
    """Return number pairs written as strings, ("1", "4.8"), as ``Decimal`` pairs."""
    return tuple((Decimal(x), Decimal(y)) for x, y in written)


# Numerical patterns: one question of each kind, its numbers following its rule
PATTERN_SALE = TableContext(
    title="Book Sale",
    smaller="Sale Price ($)",
    larger="Regular Price ($)",
    smaller_noun="the sale price",
    larger_noun="the regular price",
    rule="The sale price of each book is ${n} less than the regular price.",
    situations=("The sale price of each book is the same amount less than the regular price.",),
    question="How much less than the regular price is each sale price?",
    amount="${n}",
    smaller_decimals=True,
    larger_decimals=True,
    money=True,
)
TEN_BY_TEN = QuadrantGrid(x_step=1, x_lines=10, y_step=1, y_lines=10)
# A table to complete from an equation, two y-values left out, with a bank
EQUATION_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("4.8"),
    pairs(("1", "4.8"), ("2", "9.6"), ("3", "14.4"), ("5", "24")),
    blank_y=(1, 3),
    bank=(Decimal("7.2"), Decimal("9.6"), Decimal("24"), Decimal("28.8"), Decimal("48")),
)
# A story's table across the page, an x and a y left out, no bank
STORY_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("9"),
    pairs(("2", "18"), ("3", "27"), ("4", "36"), ("6", "54")),
    given=RuleGiven.STORY,
    context=SOCKS,
    blank_x=(2,),
    blank_y=(0,),
    form=TableForm.ACROSS,
)
# A money story's table: whole x-values, y-values with cents, one left out
MONEY_TABLE = PatternTableQuestionData(
    Operation.ADD,
    Decimal("2.5"),
    pairs(("4", "6.5"), ("5", "7.5"), ("8", "10.5")),
    given=RuleGiven.STORY,
    context=PATTERN_SALE,
    blank_y=(1,),
)
# A table to complete with one y-value left out, from an equation
ONE_BLANK_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("7"),
    pairs(("3", "21"), ("4", "28"), ("6", "42")),
    blank_y=(2,),
)
# The rule given as a graph with its equation; every y-value left out
GRAPH_GIVEN_TABLE = PatternTableQuestionData(
    Operation.ADD,
    Decimal("3"),
    pairs(("0", "3"), ("5", "8"), ("6", "9")),
    given=RuleGiven.GRAPH,
    blank_y=(0, 1, 2),
    graph=pairs(("1", "4"), ("2", "5"), ("4", "7")),
    grid=TEN_BY_TEN,
)
# The rule given as a story's graph, without its equation; a named context
STORY_GRAPH_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("2"),
    pairs(("5", "10"), ("7", "14"), ("9", "18"), ("10", "20")),
    given=RuleGiven.STORY_GRAPH,
    context=READING,
    name="Ana",
    blank_x=(1,),
    blank_y=(3,),
    graph=pairs(("1", "2"), ("2", "4"), ("3", "6")),
    grid=TEN_BY_TEN,
)
# The same story across the page with five pairs: too wide to fit beside its graph
WIDE_STORY_GRAPH_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("2"),
    pairs(("4", "8"), ("5", "10"), ("7", "14"), ("9", "18"), ("10", "20")),
    given=RuleGiven.STORY_GRAPH,
    form=TableForm.ACROSS,
    context=READING,
    name="Ana",
    blank_y=(3,),
    graph=pairs(("1", "2"), ("2", "4"), ("3", "6")),
    grid=TEN_BY_TEN,
)
# A table to choose, the last choice "None of these"
CHOOSE_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY, Decimal("6"), pairs(("2", "12"), ("3", "18"), ("5", "30"))
)
CHOOSE_TABLE_QUESTION: PatternQuestion = Question(
    CHOOSE_TABLE,
    MultipleChoice(
        (
            pairs(("2", "8"), ("3", "9"), ("5", "11")),
            pairs(("2", "12"), ("3", "18"), ("5", "30")),
            pairs(("2", "12"), ("3", "18"), ("5", "31")),
            "None of these",
        ),
        frozenset({1}),
    ),
)
# Which List X and List Y diagram does NOT follow the rule
NOT_LISTS = PatternTableQuestionData(
    Operation.ADD,
    Decimal("0.5"),
    pairs(("1", "1.5"), ("2", "2.5"), ("3", "3.5")),
    does_not=True,
    form=TableForm.LISTS,
)
NOT_LISTS_QUESTION: PatternQuestion = Question(
    NOT_LISTS,
    MultipleChoice(
        (
            pairs(("1", "1.5"), ("2", "2.5"), ("3", "3.5")),
            pairs(("4", "4.5"), ("6", "6.5"), ("8", "8.5")),
            pairs(("5", "5.5"), ("7", "7.5"), ("9", "10")),
            pairs(("10", "10.5"), ("11", "11.5"), ("12", "12.5")),
        ),
        frozenset({2}),
    ),
)
# Points to plot, from a named story
PLOT_GRAPH = PatternGraphQuestionData(
    Operation.ADD,
    Decimal("6"),
    pairs(("1", "7"), ("2", "8"), ("3", "9")),
    TEN_BY_TEN,
    given=RuleGiven.STORY,
    context=GIFTS,
    name="Ben",
)
# A graph to choose, from an equation with a tenths number
CHOOSE_GRAPH = PatternGraphQuestionData(
    Operation.MULTIPLY, Decimal("1.5"), pairs(("2", "3"), ("4", "6")), TEN_BY_TEN
)
CHOOSE_GRAPH_QUESTION: PatternQuestion = Question(
    CHOOSE_GRAPH,
    MultipleChoice(
        (
            pairs(("2", "3.5"), ("4", "5.5")),
            pairs(("3", "2"), ("6", "4")),
            pairs(("2", "3"), ("4", "6")),
            pairs(("2", "4"), ("4", "6")),
        ),
        frozenset({2}),
    ),
)
# A mapping diagram to complete, an x and a y left out, with a bank
LISTS_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("3"),
    pairs(("2", "6"), ("5", "15"), ("7", "21"), ("9", "27")),
    blank_x=(1,),
    blank_y=(3,),
    bank=(Decimal("5"), Decimal("12"), Decimal("18"), Decimal("27")),
    form=TableForm.LISTS,
)
# A story's mapping diagram to complete, titled, one y left out
STORY_LISTS_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("9"),
    pairs(("2", "18"), ("3", "27"), ("5", "45")),
    given=RuleGiven.STORY,
    context=SOCKS,
    blank_y=(1,),
    form=TableForm.LISTS,
)
# A division rule written with a fraction bar
FRACTION_BAR_TABLE = PatternTableQuestionData(
    Operation.DIVIDE,
    Decimal("4"),
    pairs(("8", "2"), ("12", "3"), ("20", "5")),
    blank_y=(1,),
    fraction_bar=True,
)

# A pattern's kind, additive or multiplicative: one question of each form
# Statements to choose from a table: a rule, a comparison, a step in its longer wording
KIND_STATEMENT = PatternKindQuestionData(
    Operation.ADD,
    Decimal("6"),
    Statement(Operation.ADD, Reason.RULE, Operation.ADD, Decimal("6")),
    pairs(("2", "8"), ("4", "10"), ("6", "12"), ("8", "14")),
    KindForm.STATEMENT,
    Wording.MORE_THAN,
)
KIND_STATEMENT_QUESTION: PatternQuestion = Question(
    KIND_STATEMENT,
    MultipleChoice(
        (
            Statement(Operation.MULTIPLY, Reason.GREATER),
            Statement(Operation.ADD, Reason.RULE, Operation.ADD, Decimal("6")),
            Statement(Operation.MULTIPLY, Reason.X_STEP, None, Decimal("2"), longer=True),
            Statement(Operation.MULTIPLY, Reason.RULE, Operation.MULTIPLY, Decimal("4")),
        ),
        frozenset({1}),
    ),
)
# Statements to choose from a story's graph, y less than x, the true one in its longer wording
KIND_STORY_GRAPH = PatternKindQuestionData(
    Operation.DIVIDE,
    Decimal("2"),
    Statement(Operation.DIVIDE, Reason.RULE, Operation.DIVIDE, Decimal("2"), longer=True),
    pairs(("2", "1"), ("6", "3"), ("8", "4")),
    KindForm.STATEMENT,
    Wording.PATTERN_TO,
    shown=PatternShown.STORY_GRAPH,
    context=ORANGES,
    grid=TEN_BY_TEN,
)
KIND_STORY_GRAPH_QUESTION: PatternQuestion = Question(
    KIND_STORY_GRAPH,
    MultipleChoice(
        (
            Statement(Operation.DIVIDE, Reason.RULE, Operation.DIVIDE, Decimal("2"), longer=True),
            Statement(Operation.SUBTRACT, Reason.GREATER, longer=True),
            Statement(Operation.SUBTRACT, Reason.RULE, Operation.SUBTRACT, Decimal("1")),
            Statement(Operation.SUBTRACT, Reason.X_MULTIPLE, None, Decimal("2")),
        ),
        frozenset({0}),
    ),
)
# Lettered completions of a sentence about a story's table across the page
KIND_COMPLETION = PatternKindQuestionData(
    Operation.MULTIPLY,
    Decimal("4"),
    Statement(Operation.MULTIPLY, Reason.RULE, Operation.MULTIPLY, Decimal("4")),
    pairs(("2", "8"), ("3", "12"), ("5", "20")),
    KindForm.SENTENCE,
    Wording.CREATE,
    shown=PatternShown.STORY_TABLE,
    table_form=TableForm.ACROSS,
    context=SOCKS,
)
KIND_COMPLETION_QUESTION: PatternQuestion = Question(
    KIND_COMPLETION,
    MultipleChoice(
        (
            Statement(Operation.ADD, Reason.RULE, Operation.ADD, Decimal("6")),
            Statement(Operation.ADD, Reason.RULE, Operation.MULTIPLY, Decimal("4")),
            Statement(Operation.MULTIPLY, Reason.RULE, Operation.ADD, Decimal("6")),
            Statement(Operation.MULTIPLY, Reason.RULE, Operation.MULTIPLY, Decimal("4")),
        ),
        frozenset({3}),
    ),
)
# A sentence to complete from a bank, about a money story's table with a Day column
KIND_SENTENCE = PatternKindQuestionData(
    Operation.ADD,
    Decimal("2.5"),
    Statement(Operation.ADD, Reason.RULE, Operation.ADD, Decimal("2.5")),
    pairs(("5", "7.5"), ("2", "4.5"), ("10", "12.5")),
    KindForm.SENTENCE,
    Wording.MORE_THAN,
    shown=PatternShown.STORY_TABLE,
    context=PATTERN_SALE,
    label_column=LabelColumn.DAY,
    bank=(
        (Operation.ADD, Decimal("2.5")),
        (Operation.ADD, Decimal("3.5")),
        (Operation.MULTIPLY, Decimal("1.5")),
        (Operation.MULTIPLY, Decimal("2.5")),
    ),
)
# A sentence to circle words in, its number from a bank, about a decreasing Input and Output table
KIND_CIRCLE = PatternKindQuestionData(
    Operation.DIVIDE,
    Decimal("4"),
    Statement(Operation.DIVIDE, Reason.RULE, Operation.DIVIDE, Decimal("4")),
    pairs(("24", "6"), ("16", "4"), ("8", "2")),
    KindForm.CIRCLE,
    Wording.SUM_PRODUCT,
    input_output=True,
    bank=(
        (Operation.DIVIDE, Decimal("2")),
        (Operation.DIVIDE, Decimal("4")),
        (Operation.SUBTRACT, Decimal("6")),
        (Operation.SUBTRACT, Decimal("18")),
    ),
)
# The kind to write and explain, from a graph
KIND_EXPLAIN = PatternKindQuestionData(
    Operation.SUBTRACT,
    Decimal("3"),
    Statement(Operation.SUBTRACT, Reason.RULE, Operation.SUBTRACT, Decimal("3")),
    pairs(("4", "1"), ("6", "3"), ("9", "6")),
    KindForm.EXPLAIN,
    Wording.DETERMINED,
    shown=PatternShown.GRAPH,
    grid=TEN_BY_TEN,
)
# A sentence to complete with no bank, about a mapping diagram
KIND_DIAGRAM = PatternKindQuestionData(
    Operation.SUBTRACT,
    Decimal("7"),
    Statement(Operation.SUBTRACT, Reason.RULE, Operation.SUBTRACT, Decimal("7")),
    pairs(("9", "2"), ("12", "5"), ("15", "8")),
    KindForm.SENTENCE,
    Wording.CREATE,
    table_form=TableForm.LISTS,
)
# A table to complete that names its rule's kind, with a bank
KIND_NAMED_TABLE = PatternTableQuestionData(
    Operation.MULTIPLY,
    Decimal("5"),
    pairs(("2", "10"), ("3", "15"), ("6", "30"), ("8", "40")),
    blank_y=(2,),
    bank=(Decimal("14"), Decimal("20"), Decimal("30")),
    kind_named=True,
)
# A story's table that names its rule's kind, one x-value left out, no bank
KIND_NAMED_STORY_TABLE = PatternTableQuestionData(
    Operation.SUBTRACT,
    Decimal("6"),
    pairs(("8", "2"), ("11", "5"), ("15", "9")),
    given=RuleGiven.STORY,
    context=GIFTS,
    name="Ben",
    blank_x=(1,),
    kind_named=True,
)
# Which table shows an additive pattern, one of the others following no rule
KIND_WHICH_TABLE_QUESTION: PatternQuestion = Question(
    PatternTableQuestionData(
        Operation.ADD,
        Decimal("4"),
        pairs(("1", "5"), ("3", "7"), ("6", "10")),
        kind_named=True,
        choice_rules=(
            ChoiceRule(Operation.MULTIPLY, Decimal("5")),
            ChoiceRule(Operation.DIVIDE, Decimal("2")),
            ChoiceRule(Operation.ADD, Decimal("4")),
            ChoiceRule(Operation.ADD, Decimal("4")),
        ),
    ),
    MultipleChoice(
        (
            pairs(("1", "5"), ("3", "15"), ("6", "30")),
            pairs(("4", "2"), ("6", "3"), ("10", "5")),
            pairs(("1", "5"), ("3", "7"), ("6", "10")),
            pairs(("1", "5"), ("3", "7"), ("6", "11")),
        ),
        frozenset({2}),
    ),
)
# Which table shows a multiplicative pattern, each table a story of its own
KIND_WHICH_STORY_TABLE_QUESTION: PatternQuestion = Question(
    PatternTableQuestionData(
        Operation.MULTIPLY,
        Decimal("3"),
        pairs(("2", "6"), ("4", "12"), ("5", "15")),
        kind_named=True,
        choice_rules=(
            ChoiceRule(Operation.ADD, Decimal("2.5"), PATTERN_SALE),
            ChoiceRule(Operation.MULTIPLY, Decimal("3"), READING, "Ana"),
            ChoiceRule(Operation.SUBTRACT, Decimal("5"), GARDEN),
            ChoiceRule(Operation.ADD, Decimal("4"), GIFTS, "Ben"),
        ),
    ),
    MultipleChoice(
        (
            pairs(("2", "4.5"), ("4", "6.5"), ("5", "7.5")),
            pairs(("2", "6"), ("4", "12"), ("5", "15")),
            pairs(("7", "2"), ("9", "4"), ("10", "5")),
            pairs(("2", "6"), ("4", "8"), ("5", "9")),
        ),
        frozenset({1}),
    ),
)
# Which graph shows a multiplicative pattern, each graph a story of its own
KIND_WHICH_GRAPH_QUESTION: PatternQuestion = Question(
    PatternGraphQuestionData(
        Operation.DIVIDE,
        Decimal("2"),
        pairs(("2", "1"), ("6", "3"), ("10", "5")),
        TEN_BY_TEN,
        kind_named=True,
        choice_rules=(
            ChoiceRule(Operation.DIVIDE, Decimal("2"), ORANGES),
            ChoiceRule(Operation.SUBTRACT, Decimal("1"), GARDEN),
            ChoiceRule(Operation.ADD, Decimal("3"), GIFTS, "Ben"),
            ChoiceRule(Operation.SUBTRACT, Decimal("4"), SCORES),
        ),
    ),
    MultipleChoice(
        (
            pairs(("2", "1"), ("6", "3"), ("10", "5")),
            pairs(("2", "1"), ("6", "5"), ("10", "9")),
            pairs(("1", "4"), ("3", "6"), ("7", "10")),
            pairs(("5", "1"), ("7", "3"), ("10", "6")),
        ),
        frozenset({0}),
    ),
)

# A rule's number to find, from a story's pairs: one question of each way of showing them
NUMBER_TABLE = PatternNumberQuestionData(
    Operation.MULTIPLY,
    Decimal("8"),
    pairs(("3", "24"), ("5", "40"), ("9", "72")),
    SOCKS,
    "Each package has the same number of socks.",
)
NUMBER_TABLE_QUESTION: PatternQuestion = Question(
    NUMBER_TABLE,
    MultipleChoice((Decimal(21), Decimal(8), Decimal(16), Decimal(6)), frozenset({1})),
)
# A money story's table across the page, x the larger quantity: a whole number beside cents
NUMBER_ACROSS = PatternNumberQuestionData(
    Operation.SUBTRACT,
    Decimal("9"),
    pairs(("13.5", "4.5"), ("15", "6"), ("20.5", "11.5")),
    PATTERN_SALE,
    "The sale price of each book is the same amount less than the regular price.",
    table_form=TableForm.ACROSS,
)
NUMBER_ACROSS_QUESTION: PatternQuestion = Question(
    NUMBER_ACROSS,
    MultipleChoice((Decimal("13.5"), Decimal("1.5"), Decimal(7), Decimal(9)), frozenset({3})),
)
# A mapping diagram, the story in the second of its wordings
NUMBER_LISTS = PatternNumberQuestionData(
    Operation.ADD,
    Decimal("12"),
    pairs(("2", "14"), ("5", "17"), ("9", "21")),
    PARTY,
    "There were some cookies at a party before any students arrived. Each student brings 1 cookie.",
    table_form=TableForm.LISTS,
)
NUMBER_LISTS_QUESTION: PatternQuestion = Question(
    NUMBER_LISTS,
    MultipleChoice((Decimal(12), Decimal(3), Decimal(7), Decimal(14)), frozenset({0})),
)
# The same in the first wording, whose text would break a line inside "List Y"
NUMBER_LISTS_LONGER = PatternNumberQuestionData(
    Operation.ADD,
    Decimal("12"),
    pairs(("2", "14"), ("5", "17"), ("9", "21")),
    PARTY,
    "There were some cookies at a party before any students arrived. Each student brings the "
    "same number of cookies.",
    table_form=TableForm.LISTS,
)
# A named story's graph
NUMBER_GRAPH = PatternNumberQuestionData(
    Operation.MULTIPLY,
    Decimal("2"),
    pairs(("2", "4"), ("3", "6"), ("5", "10")),
    READING,
    "{name} reads the same number of books every month.",
    name="Ana",
    grid=TEN_BY_TEN,
)
NUMBER_GRAPH_QUESTION: PatternQuestion = Question(
    NUMBER_GRAPH,
    MultipleChoice((Decimal(4), Decimal(3), Decimal(2), Decimal(6)), frozenset({2})),
)
# A division rule, written with a fraction bar in the answer key
NUMBER_FRACTION_BAR = PatternNumberQuestionData(
    Operation.DIVIDE,
    Decimal("8"),
    pairs(("24", "3"), ("40", "5"), ("72", "9")),
    SOCKS,
    "Each package has the same number of socks.",
    fraction_bar=True,
)
NUMBER_FRACTION_BAR_QUESTION: PatternQuestion = Question(
    NUMBER_FRACTION_BAR,
    MultipleChoice((Decimal(2), Decimal(8), Decimal(16), Decimal(21)), frozenset({1})),
)
# An amount of money in tenths of a dollar: $3.30
NUMBER_CENTS = PatternNumberQuestionData(
    Operation.ADD,
    Decimal("3.3"),
    pairs(("4.5", "7.8"), ("6", "9.3"), ("10", "13.3")),
    PATTERN_SALE,
    "The sale price of each book is the same amount less than the regular price.",
)
