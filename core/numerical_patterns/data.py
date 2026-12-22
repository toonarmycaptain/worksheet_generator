"""
Data for numerical patterns: number pairs (x, y) made by a rule, y = x + a, y = x - a, y = ax or
y = x / a; questions that give the rule and ask for its pairs; questions that show the pairs and
ask whether the pattern is additive or multiplicative; and questions that show a story's pairs and
ask for the number in its rule.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from core.basic_operations.data import Operation
from core.question import FreeResponse, MultipleChoice, Question, QuestionData
from core.table_contexts import TableContext

# A table's number pairs, in order, each as (x, y)
type NumberPairs = tuple[tuple[Decimal, Decimal], ...]


class QuestionType(StrEnum):
    """
    What a question asks about a rule's pairs. Values are stable identifiers for the API and
    storage.
    """

    TABLE = "table"  # a table to complete, or tables to choose from
    GRAPH = "graph"  # points to plot on a blank grid, or graphs to choose from
    # Whether a pattern shown without its rule is additive or multiplicative, and why; a table to
    # complete to show a named kind; or which table or graph shows a named kind
    KIND = "kind"
    # A story's table, diagram or graph, asking for the number in its rule
    RULE_NUMBER = "rule_number"


# The types a self-check tile can ask, whose answer is a single number: one left out of a table,
# or the rule's
TILE_TYPES = frozenset({QuestionType.TABLE, QuestionType.KIND, QuestionType.RULE_NUMBER})


class RuleGiven(StrEnum):
    """How a question gives its rule. Values are stable identifiers for the API and storage."""

    EQUATION = "equation"  # the equation alone: y = 4.8x
    # A real situation with its equation: "... y = 9x, where x is ... and y is ..."
    STORY = "story"
    GRAPH = "graph"  # a graph of a few of the rule's points, with the equation
    # A real situation's graph, its axes titled with the quantities, without the equation
    STORY_GRAPH = "story_graph"


# The ways of giving a rule that draw it as a graph, so a question that asks for a graph can't
# give its rule so
GRAPH_GIVENS = frozenset({RuleGiven.GRAPH, RuleGiven.STORY_GRAPH})


class TableForm(StrEnum):
    """How a table's pairs are set out. Values are stable identifiers for the API and storage."""

    DOWN = "down"  # two columns, x and y, a pair in each row
    ACROSS = "across"  # two rows, x and y, a pair in each column
    # A mapping diagram: two lists, List X and List Y, each x level with its y and an arrow from
    # x to y; never for a table whose headings alone name a story's quantities
    LISTS = "lists"


@dataclass(frozen=True)
class QuadrantGrid:
    """
    A first-quadrant grid: x from 0 to ``x_step`` times ``x_lines``, with a gridline every
    ``x_step``, and y likewise, each axis counting on its own.
    """

    x_step: int
    x_lines: int
    y_step: int
    y_lines: int


class Blanks(StrEnum):
    """
    The cells a table to complete leaves out. Values are stable identifiers for the API and
    storage.
    """

    Y = "y"  # some y-values
    X = "x"  # some x-values
    X_AND_Y = "x_and_y"  # some of each, never both of one pair
    EVERY_Y = "every_y"  # every y-value: the pattern made from the rule and the x-values


@dataclass(frozen=True)
class ChoiceRule:
    """
    The rule a table or graph to choose follows, each y x ``operation`` ``number``, or for one
    that follows none, the rule its mistake was made from, and the
    story it shows, ``context`` with ``name`` in its ``{name}`` slot, or ``None`` without one;
    under one of ``DECREASING_OPERATIONS``, x is the story's larger quantity.
    """

    operation: Operation
    number: Decimal
    context: TableContext | None = None
    name: str | None = None


@dataclass(frozen=True)
class PatternTableQuestionData(QuestionData[NumberPairs]):
    """
    A table of number pairs made by a rule: each y is x ``operation`` ``number``, any of the four
    operations; a divisor is whole. ``answer`` holds the complete table's pairs, x increasing.
    ``given`` is how the question gives the rule; a story's ``context`` relates x, its smaller
    quantity, to y, its larger, even when a number below 1 makes y the smaller number; under
    one of ``DECREASING_OPERATIONS``, x is its larger quantity and y its smaller. ``context``
    is ``None`` without a story, and ``name`` fills the context's
    ``{name}`` slot, ``None`` when it has none. A rule given as a graph, one of
    ``GRAPH_GIVENS``, shows the points ``graph``, x whole and increasing, on ``grid``, each
    coordinate on a gridline or halfway between two; else ``graph`` is empty and ``grid``
    ``None``. ``form`` is how the table, and each table to choose, sets out its pairs. With
    ``fraction_bar``, a division rule is written with a fraction bar, y = x/4, else with a
    division sign.

    ``blank_x`` and ``blank_y`` hold the indexes, in ascending order, of the pairs whose x or y
    is left out for the student to fill in; no pair has both left out. ``bank`` holds the
    numbers to fill them in from, in ascending order: each number left out, once, and numbers
    that come from mistakes; empty for no bank.

    A table to choose leaves nothing out and has no bank. With ``does_not`` it asks which table
    does NOT follow the rule: three tables follow it, each with x-values of its own, and
    ``answer`` is one of them; else ``answer`` is the one table that follows it.

    With ``kind_named``, the question names the rule's kind, additive for one of
    ``ADDITIVE_OPERATIONS`` and multiplicative for the others, instead of giving the rule,
    ``given`` either ``RuleGiven.EQUATION`` or ``RuleGiven.STORY``: a table to complete leaves
    at least two pairs whole, so the kind and either pair give the rule; a table to choose,
    given as ``RuleGiven.EQUATION`` without a ``context``, asks which table shows that kind,
    the others each following a rule of the other kind, or made from a rule of the named kind
    to follow no rule. ``choice_rules`` holds each choice's rule, the one it follows or is made
    from, and story if the tables show one each, in the choices' order; empty for other
    questions.
    """

    operation: Operation
    number: Decimal
    answer: NumberPairs
    given: RuleGiven = RuleGiven.EQUATION
    context: TableContext | None = None
    name: str | None = None
    blank_x: tuple[int, ...] = ()
    blank_y: tuple[int, ...] = ()
    bank: tuple[Decimal, ...] = ()
    does_not: bool = False
    graph: NumberPairs = ()
    grid: QuadrantGrid | None = None
    form: TableForm = TableForm.DOWN
    kind_named: bool = False
    fraction_bar: bool = False
    choice_rules: tuple[ChoiceRule, ...] = ()


# A table to complete, written in, or a table to choose, the last choice perhaps "None of these"
type PatternTableQuestion = Question[
    PatternTableQuestionData, FreeResponse | MultipleChoice[NumberPairs | str]
]


@dataclass(frozen=True)
class PatternGraphQuestionData(QuestionData[NumberPairs]):
    """
    Points (x, y) made by a rule, each y x ``operation`` ``number``, on ``grid``; every
    coordinate lies on a gridline or halfway between two. For a graph to choose, ``answer``
    holds the right graph's points, x increasing, and every choice's points fit ``grid``. For
    points to plot, the grid is blank and ``answer`` holds points that follow the rule, as the
    answer key shows them. ``given``, never one of ``GRAPH_GIVENS``, ``context``, ``name`` and
    ``fraction_bar`` are as ``PatternTableQuestionData`` has them. With ``kind_named``, a graph
    to choose, given as ``RuleGiven.EQUATION`` without a ``context``, names the rule's kind
    instead of giving the rule, and asks which graph shows that kind, the others each following
    a rule of the other kind, or made from a rule of the named kind to follow no rule, all on
    ``grid``; ``choice_rules`` is as
    ``PatternTableQuestionData`` has it, a story's graph titled, its axes too.
    """

    operation: Operation
    number: Decimal
    answer: NumberPairs
    grid: QuadrantGrid
    given: RuleGiven = RuleGiven.EQUATION
    context: TableContext | None = None
    name: str | None = None
    kind_named: bool = False
    fraction_bar: bool = False
    choice_rules: tuple[ChoiceRule, ...] = ()


# Points to plot on a blank grid, or a graph to choose
type PatternGraphQuestion = Question[
    PatternGraphQuestionData, FreeResponse | MultipleChoice[NumberPairs]
]

# A rule as an operation and its number: (Operation.ADD, 18) for y = x + 18
type Rule = tuple[Operation, Decimal]

# The rules of an additive pattern, y = x + a and y = x - a; the others, y = ax and y = x / a,
# make a multiplicative one
ADDITIVE_OPERATIONS = frozenset({Operation.ADD, Operation.SUBTRACT})
# The rules whose y is less than x, y = x - a and y = x / a: each one's table is its inverse's
# read backwards, so its x is a story's larger quantity
DECREASING_OPERATIONS = frozenset({Operation.SUBTRACT, Operation.DIVIDE})


class Reason(StrEnum):
    """
    What a statement about a pattern gives as the reason for its kind. Values are stable
    identifiers for the API and storage.
    """

    RULE = "rule"  # each y is x plus, minus, times or divided by a number
    # y compared with x: each y-value is greater than its x-value, or less where the rule is one
    # of DECREASING_OPERATIONS
    GREATER = "greater"
    LESS = "less"  # x compared with y: each x-value is less than its y-value, or greater
    X_STEP = "x_step"  # each x-value increases, or decreases, by a number from the one before
    X_MULTIPLE = "x_multiple"  # each x-value is a multiple of a number


@dataclass(frozen=True)
class Statement:
    """
    A statement that a pattern is of the kind ``kind``, additive for one of
    ``ADDITIVE_OPERATIONS`` and multiplicative for the others, because of ``reason``. For
    ``Reason.RULE``, each y is x ``operation`` ``number``; for ``Reason.X_STEP``, ``number`` is
    the step, negative for a decrease; for ``Reason.X_MULTIPLE``, it is the factor every
    x-value shares. Other reasons have neither, and only ``Reason.RULE`` has an ``operation``.
    With ``longer``, the reason takes its longer wording, saying where in the table or graph it
    holds.
    """

    kind: Operation
    reason: Reason
    operation: Operation | None = None
    number: Decimal | None = None
    longer: bool = False


class KindForm(StrEnum):
    """
    How a question asks for a pattern's kind. Values are stable identifiers for the API and
    storage.
    """

    STATEMENT = "statement"  # statements to choose from, each a kind and a reason
    # A sentence with a blank for the kind and one for the rule's words: written in, from a
    # bank, or lettered completions to choose from
    SENTENCE = "sentence"
    # A sentence with the kind and the operation's word to circle, and the number written in or
    # from a bank
    CIRCLE = "circle"
    EXPLAIN = "explain"  # the kind written, and why


class Wording(StrEnum):
    """
    The words a statement gives a rule as its reason in, as exams word it. Values are stable
    identifiers for the API and storage.
    """

    MORE_THAN = "more_than"  # "the y-values are 6 more than the corresponding x-values"
    CREATE = "create"  # "each x-value is increased by 18 in order to create ..."
    SUM_PRODUCT = "sum_product"  # "the y-value is the product of 14 and the x-value"
    DETERMINED = "determined"  # "each y-value is determined by adding 17 to ..."
    PATTERN_TO = "pattern_to"  # "the pattern is to add 5 to ... in order to get ..."


# The wordings whose rule's words fill one blank, for adding and multiplying: "increased by 18"
# or "multiplied by 4"
SENTENCE_WORDINGS = (Wording.MORE_THAN, Wording.CREATE)
# The wordings whose rule's words are an operation's word and a number, for adding and
# multiplying, so a student can circle the word and write the number: "the (sum / product) of
# ______ and"
CIRCLE_WORDINGS = (Wording.MORE_THAN, Wording.CREATE, Wording.SUM_PRODUCT)
# Those wordings for a table whose y is less than its x, its sentence's rules subtracting and
# dividing: Wording.MORE_THAN has no words for dividing to fill its blank ("6 less than", but
# not "4 ___")
DECREASING_SENTENCE_WORDINGS = (Wording.CREATE,)
DECREASING_CIRCLE_WORDINGS = (Wording.CREATE, Wording.SUM_PRODUCT)


class PatternShown(StrEnum):
    """
    What a question shows a pattern as, without its rule. Values are stable identifiers for the
    API and storage.
    """

    TABLE = "table"  # a table headed x and y, or Input and Output
    STORY_TABLE = "story_table"  # a real situation's table, titled and headed with its quantities
    GRAPH = "graph"  # points on a grid, its axes x and y
    STORY_GRAPH = "story_graph"  # a real situation's points, titled, its axes titled likewise


# The ways of showing a pattern as a table, as a graph, and from a story
TABLES_SHOWN = (PatternShown.TABLE, PatternShown.STORY_TABLE)
GRAPHS_SHOWN = (PatternShown.GRAPH, PatternShown.STORY_GRAPH)
STORIES_SHOWN = (PatternShown.STORY_TABLE, PatternShown.STORY_GRAPH)


class LabelColumn(StrEnum):
    """
    What a story table's first column names each pair by, before its x and y. Values are stable
    identifiers for the API and storage.
    """

    DAY = "day"  # the days of the week, from Monday
    NAME = "name"  # people's names


@dataclass(frozen=True)
class PatternKindQuestionData(QuestionData[Statement]):
    """
    A pattern made by a rule, each y x ``operation`` ``number``, shown as ``shown`` without its
    rule, for the student to say which kind it is, additive or multiplicative, and why.
    ``answer`` is the true statement, the kind ``operation`` with the rule as its reason.
    ``pairs`` holds the pairs in the order shown: x increasing, decreasing, or in no order in a
    story table with a ``label_column``, which names each pair by a day or by ``row_names``,
    empty for days. ``form`` is how the question asks, and ``wording`` the words its rule takes
    as a reason. A table headed Input and Output has ``input_output``. ``context`` and ``name``
    are as ``PatternTableQuestionData`` has them, a story only for ``PatternShown.STORY_TABLE``
    and ``PatternShown.STORY_GRAPH``. ``table_form`` is how a table is set out, ``TableForm.LISTS``
    only for ``PatternShown.TABLE``, whose diagram has neither ``input_output`` nor a
    ``label_column``.
    A pattern shown as a graph, one of ``GRAPHS_SHOWN``, has its points in ``pairs``, x whole and
    increasing, on ``grid``, each coordinate on a gridline or halfway between two; else ``grid``
    is ``None``.

    ``bank`` holds the rules a ``KindForm.SENTENCE`` sentence's bank offers beside the two kinds,
    the answer's rule among them; a ``KindForm.CIRCLE`` sentence's bank offers only their
    numbers, each different. Empty for no bank.
    """

    operation: Operation
    number: Decimal
    answer: Statement
    pairs: NumberPairs
    form: KindForm
    wording: Wording
    shown: PatternShown = PatternShown.TABLE
    table_form: TableForm = TableForm.DOWN
    input_output: bool = False
    context: TableContext | None = None
    name: str | None = None
    label_column: LabelColumn | None = None
    row_names: tuple[str, ...] = ()
    bank: tuple[Rule, ...] = ()
    grid: QuadrantGrid | None = None


# A statement or a sentence's completion to choose, or a sentence or reason written in
type PatternKindQuestion = Question[
    PatternKindQuestionData, FreeResponse | MultipleChoice[Statement]
]


@dataclass(frozen=True)
class PatternNumberQuestionData(QuestionData[Decimal]):
    """
    A story's number pairs, shown without their rule, each y x ``operation`` ``answer``, for the
    student to find the rule's number: how many cookies there were before any students arrived,
    or how many socks are in each package. ``pairs`` holds the pairs in the order shown, x
    increasing. The question gives ``situation``, one of ``context``'s, which doesn't state the
    number, and ``name`` fills any ``{name}`` slot.

    The pairs are shown as a table set out in ``table_form``, a mapping diagram for
    ``TableForm.LISTS``, or with ``grid``, as points on it. ``fraction_bar`` writes y = x / a in
    the answer key with a fraction bar.
    """

    operation: Operation
    answer: Decimal
    pairs: NumberPairs
    context: TableContext
    situation: str
    name: str | None = None
    table_form: TableForm = TableForm.DOWN
    grid: QuadrantGrid | None = None
    fraction_bar: bool = False


# An amount to choose, or a number written on a line beside its unit
type PatternNumberQuestion = Question[
    PatternNumberQuestionData, FreeResponse | MultipleChoice[Decimal]
]

# Any question on the sheet, and the data of a question with a rule, given or named by its kind
type PatternQuestion = (
    PatternTableQuestion | PatternGraphQuestion | PatternKindQuestion | PatternNumberQuestion
)
type PatternQuestionData = PatternTableQuestionData | PatternGraphQuestionData
