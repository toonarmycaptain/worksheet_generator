"""
Wording for numerical patterns: the rule as an equation, a story or a graph, each question's
prompt, the table's headings and numbers, the graph's titles, the bank, the answer key's entry
and the self-check tile.
"""

from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal

from core.arithmetic_expressions.representation import value_pieces
from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    ADDITIVE_OPERATIONS,
    DECREASING_OPERATIONS,
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestionData,
    PatternNumberQuestionData,
    PatternQuestionData,
    PatternTableQuestionData,
    QuestionType,
    Reason,
    RuleGiven,
    Statement,
    TableForm,
    Wording,
)
from core.self_check_tiles import TileQuestion
from core.table_contexts import TableContext, fill_slots
from core.written_numbers import MINUS, Pieces, VariableFraction, inline, merge_pieces

NUMERICAL_PATTERNS_NAME = "Numerical Patterns"
PATTERN_RULES_NAME = "Finding a Pattern's Rule"
QUESTION_TYPE_NAMES = {
    QuestionType.TABLE: "Tables",
    QuestionType.GRAPH: "Graphs",
    QuestionType.KIND: "Additive or multiplicative",
    QuestionType.RULE_NUMBER: "Find the rule's number",
}
X_HEADING, Y_HEADING = "x", "y"  # an equation's table, given without a story
LIST_HEADINGS = ("List X", "List Y")  # a mapping diagram's, whatever gives the rule
COMPLETE_PROMPT = "Complete the table."
BANK_PROMPT = "Complete the table with numbers from the number bank. Not every number is used."
COMPLETE_DIAGRAM_PROMPT = "Complete the diagram."
DIAGRAM_BANK_PROMPT = (
    "Complete the diagram with numbers from the number bank. Not every number is used."
)
BANK_HEADING = "Number bank"
CHOOSE_GRAPH_PROMPT = "Which graph shows only points that follow the rule?"

# A pattern's kind, by the operation of its rule, alone and after an article
KIND_WORDS = {
    Operation.ADD: "additive",
    Operation.SUBTRACT: "additive",
    Operation.MULTIPLY: "multiplicative",
    Operation.DIVIDE: "multiplicative",
}
KIND_ARTICLES = {
    Operation.ADD: "an additive",
    Operation.SUBTRACT: "an additive",
    Operation.MULTIPLY: "a multiplicative",
    Operation.DIVIDE: "a multiplicative",
}
INPUT_OUTPUT_HEADINGS = ("Input", "Output")
LABEL_HEADINGS = {LabelColumn.DAY: "Day", LabelColumn.NAME: "Name"}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
ANSWER_BANK_HEADING = "Answer bank"
WRITE_IN_BLANK = "_" * 16  # where the student writes a kind, or a rule's words
CHOICE_BLANK = "______"  # where a lettered completion's words go, or a number is written
# What values a table without a story calls its x and y, as exams do, headed x and y, or Input
# and Output
VALUE_NOUNS = ("x-value", "y-value")
INPUT_OUTPUT_NOUNS = ("input value", "output value")
COORDINATE_NOUNS = ("x-coordinate", "y-coordinate")  # a graph's, without a story
# The words before a statement's reason, with {kind} for the kind; "The pattern is {kind}
# because" for the wordings not here. Exams that word a rule so put the kind after an article.
_LEADS = {
    Wording.CREATE: "The relationship shown is {kind} pattern because",
    Wording.PATTERN_TO: "The relationship is {kind} because",
}
_LEAD = "The pattern is {kind} because"
_ARTICLE_LEADS = frozenset({Wording.CREATE})  # the leads with an article before the kind
# Each wording's reason with {rule} where the rule's words go: for values, with {x} and {y} the
# singular nouns, then for a story, with {x} and {y} its quantities
_FRAMES = {
    Wording.MORE_THAN: ("the {y}s are {rule} the corresponding {x}s", "{y} is {rule} {x}"),
    Wording.CREATE: (
        "each {x} is {rule} in order to create the corresponding {y}",
        "{x} is {rule} in order to get {y}",
    ),
    Wording.SUM_PRODUCT: ("the {y} is {rule} the {x}", "{y} is {rule} {x}"),
}
# Wording.SUM_PRODUCT's reason for a difference or a quotient, x first as order matters, with
# {op} for the operation's word and {n} for the number, for values, then for a story
_X_FIRST_FRAMES = ("the {y} is the {op} of the {x} and {n}", "{y} is the {op} of {x} and {n}")
# The rule's words in its wording's frame, with {op} for the operation's word and {n} for the
# number, then each operation's word. Wording.MORE_THAN has none for dividing: _WHOLE_REASONS
# gives its reason
_RULE_WORDS = {
    Wording.MORE_THAN: (
        "{n} {op}",
        {Operation.ADD: "more than", Operation.SUBTRACT: "less than", Operation.MULTIPLY: "times"},
    ),
    Wording.CREATE: (
        "{op} by {n}",
        {
            Operation.ADD: "increased",
            Operation.SUBTRACT: "decreased",
            Operation.MULTIPLY: "multiplied",
            Operation.DIVIDE: "divided",
        },
    ),
    Wording.SUM_PRODUCT: (
        "the {op} of {n} and",
        {
            Operation.ADD: "sum",
            Operation.SUBTRACT: "difference",
            Operation.MULTIPLY: "product",
            Operation.DIVIDE: "quotient",
        },
    ),
}
# The reasons that differ from their wording's frame past one word: by wording, then
# operation, the reason for values, then for a story, as _FRAMES has them, with {n} for the
# number
_WHOLE_REASONS = {
    Wording.MORE_THAN: {
        Operation.DIVIDE: (
            "the {y}s are the corresponding {x}s divided by {n}",
            "{y} is {x} divided by {n}",
        ),
    },
    Wording.DETERMINED: {
        Operation.ADD: (
            "each {y} is determined by adding {n} to the corresponding {x}",
            "{y} is determined by adding {n} to {x}",
        ),
        Operation.SUBTRACT: (
            "each {y} is determined by subtracting {n} from the corresponding {x}",
            "{y} is determined by subtracting {n} from {x}",
        ),
        Operation.MULTIPLY: (
            "each {y} is determined by multiplying the corresponding {x} by {n}",
            "{y} is determined by multiplying {x} by {n}",
        ),
        Operation.DIVIDE: (
            "each {y} is determined by dividing the corresponding {x} by {n}",
            "{y} is determined by dividing {x} by {n}",
        ),
    },
    Wording.PATTERN_TO: {
        Operation.ADD: (
            "the pattern is to add {n} to each {x} in order to get the corresponding {y}",
            "the pattern is to add {n} to {x} in order to get {y}",
        ),
        Operation.SUBTRACT: (
            "the pattern is to subtract {n} from each {x} in order to get the corresponding {y}",
            "the pattern is to subtract {n} from {x} in order to get {y}",
        ),
        Operation.MULTIPLY: (
            "the pattern is to multiply each {x} by {n} in order to get the corresponding {y}",
            "the pattern is to multiply {x} by {n} in order to get {y}",
        ),
        Operation.DIVIDE: (
            "the pattern is to divide each {x} by {n} in order to get the corresponding {y}",
            "the pattern is to divide {x} by {n} in order to get {y}",
        ),
    },
}
# The reasons other than a rule, for values, then for a story, as _FRAMES has them: {n} the
# number, {change} "increases" or "decreases"
_FACTS = {
    Reason.GREATER: (
        "each {y} is greater than the corresponding {x}",
        "{y} is always greater than {x}",
    ),
    Reason.LESS: ("each {x} is less than the corresponding {y}", "{x} is always less than {y}"),
    Reason.X_STEP: ("each {x} {change} by {n}", "{x} {change} by {n} each time"),
    Reason.X_MULTIPLE: ("each {x} is a multiple of {n}", "{x} is always a multiple of {n}"),
}
# Reason.GREATER's and Reason.LESS's facts in a table whose y is less than its x, under a rule
# of DECREASING_OPERATIONS, as _FACTS has them
_DECREASING_FACTS = {
    Reason.GREATER: ("each {y} is less than the corresponding {x}", "{y} is always less than {x}"),
    Reason.LESS: (
        "each {x} is greater than the corresponding {y}",
        "{x} is always greater than {y}",
    ),
}
# The facts of _FACTS and _DECREASING_FACTS in their longer wordings, as they have them: {where}
# "in the table", "in the diagram" or "on the graph", {item} what shows a pair there, as
# _PAIR_ITEMS names it, or "point", {every} "in every row of the table", "in every pair of the
# diagram" or "at every point on the graph"
_LONGER_FACTS = {
    Reason.GREATER: (
        "each {y} is greater than the corresponding {x} {every}",
        "{y} is greater than {x} {every}",
    ),
    Reason.LESS: (
        "each {x} is less than the corresponding {y} {every}",
        "{x} is less than {y} {every}",
    ),
    Reason.X_STEP: (
        "each {x} {where} {change} by {n} from one {item} to the next",
        "{x} {where} {change} by {n} from one {item} to the next",
    ),
    Reason.X_MULTIPLE: (
        "each {x} {where} can be divided by {n} with no remainder",
        "{x} {where} can always be divided by {n} with no remainder",
    ),
}
_LONGER_DECREASING_FACTS = {
    Reason.GREATER: (
        "each {y} is less than the corresponding {x} {every}",
        "{y} is less than {x} {every}",
    ),
    Reason.LESS: (
        "each {x} is greater than the corresponding {y} {every}",
        "{x} is greater than {y} {every}",
    ),
}
# What shows one pair, by how a table is set out
_PAIR_ITEMS = {TableForm.DOWN: "row", TableForm.ACROSS: "column", TableForm.LISTS: "pair"}


def value_text(value: Decimal, money: bool = False) -> str:
    """
    Return ``value`` written with commas and no trailing zeros, 1,368 and 2.5, or in ``money``
    with cents when it isn't whole: 2.50, but 4.
    """
    return inline(value_pieces(value, money=money and value % 1 != 0))


def money_columns(data: PatternTableQuestionData) -> tuple[bool, bool]:
    """
    Return whether the x-values, then the y-values, are written as money with cents: those of
    a money context's money quantity, when any of them isn't whole, so 9.00 stands beside 13.50.
    The larger quantity is the money: y, or x under y = x / a; under adding or subtracting, the
    other shares its unit.
    """
    return _money_columns(data.context, data.operation, data.answer)


def _money_columns(
    context: TableContext | None, operation: Operation, pairs: NumberPairs
) -> tuple[bool, bool]:
    """
    Return ``money_columns`` for a table of ``pairs`` with ``context`` under ``operation``: the
    x-values are money unless the rule multiplies, the y-values unless it divides.
    """
    if context is None or not context.money:
        return False, False
    return (
        operation is not Operation.MULTIPLY and any(x % 1 != 0 for x, _ in pairs),
        operation is not Operation.DIVIDE and any(y % 1 != 0 for _, y in pairs),
    )


def _ordered[Noun](operation: Operation, smaller: Noun, larger: Noun) -> tuple[Noun, Noun]:
    """
    Return a story's quantity, or its noun, as x, then as y: the smaller as x, or under a rule
    of ``DECREASING_OPERATIONS``, whose y is less than its x, the larger.
    """
    if operation in DECREASING_OPERATIONS:
        return larger, smaller
    return smaller, larger


def _quantities(context: TableContext, operation: Operation, name: str | None) -> tuple[str, str]:
    """Return a story's quantities as headings, x's then y's, as ``_ordered`` orders them."""
    return _ordered(
        operation, fill_slots(context.smaller, "", name), fill_slots(context.larger, "", name)
    )


def _quantity_nouns(
    context: TableContext, operation: Operation, name: str | None
) -> tuple[str, str]:
    """
    Return a story's quantities as a sentence names them, "the number of packages", x's then
    y's, as ``_ordered`` orders them.
    """
    return _ordered(
        operation,
        fill_slots(context.smaller_noun, "", name),
        fill_slots(context.larger_noun, "", name),
    )


def _row_texts(
    context: TableContext | None, operation: Operation, pairs: NumberPairs
) -> tuple[tuple[str, str], ...]:
    """Return ``pairs`` written out, each column as ``_money_columns`` says of them."""
    xs_money, ys_money = _money_columns(context, operation, pairs)
    return tuple((_column_text(x, xs_money), _column_text(y, ys_money)) for x, y in pairs)


def pair_texts(
    data: PatternTableQuestionData, pairs: NumberPairs | None = None
) -> tuple[tuple[str, str], ...]:
    """
    Return the complete table's pairs, or ``pairs``, such as a table to choose's, written out,
    each column as ``money_columns`` says of the complete table.
    """
    xs_money, ys_money = money_columns(data)
    shown = data.answer if pairs is None else pairs
    return tuple((_column_text(x, xs_money), _column_text(y, ys_money)) for x, y in shown)


def point_text(point: tuple[Decimal, Decimal]) -> str:
    """Return a point written as an ordered pair, "(2, 6.5)"."""
    x, y = point
    return f"({value_text(x)}, {value_text(y)})"


def equation(data: PatternQuestionData) -> str:
    """Return the rule as an equation on one line, as ``equation_pieces`` writes it: "y = x/4"
    with ``fraction_bar``."""
    return inline(equation_pieces(data))


def equation_pieces(data: PatternQuestionData) -> Pieces:
    """
    Return the rule as an equation: "y = 4.8x", "y = x + 2.05", "y = x - 3" (with a minus
    sign) or "y = x ÷ 4", or with ``fraction_bar``, "y = " and x over 4 as a
    ``VariableFraction``, drawn stacked.

    Raises ``ValueError`` for a fraction bar over a divisor that isn't whole.
    """
    return _equation_pieces(data.operation, data.number, data.fraction_bar)


def _equation_pieces(operation: Operation, number: Decimal, fraction_bar: bool) -> Pieces:
    """Return the rule y = x ``operation`` ``number`` as ``equation_pieces`` writes it."""
    written = value_text(number)
    match operation:
        case Operation.ADD:
            return (f"y = x + {written}",)
        case Operation.SUBTRACT:
            return (f"y = x {MINUS} {written}",)
        case Operation.MULTIPLY:
            return (f"y = {written}x",)
        case Operation.DIVIDE:
            if not fraction_bar:
                return (f"y = x \N{DIVISION SIGN} {written}",)
            if number != number.to_integral_value():
                raise ValueError(f"A fraction bar takes a whole divisor, not {written}.")
            return ("y = ", VariableFraction("x", int(number)))


def rule_text(data: PatternQuestionData) -> str:
    """Return the rule as the question gives it on one line, as ``rule_pieces`` writes it."""
    return inline(rule_pieces(data))


def rule_pieces(data: PatternQuestionData) -> Pieces:
    """
    Return the rule as the question gives it: the equation alone; the story's rule with its
    number and any name filled in, then the equation, naming what x and y stand for; for a
    graph, what the graph shows, with the equation; or for a story's graph, which shows the
    rule without its number or equation, the quantities the graph relates. With
    ``kind_named``, only the rule's kind: "The pattern in the table is multiplicative.", or "in
    the diagram" for ``TableForm.LISTS``.
    """
    context = data.context
    if data.kind_named:
        lists = isinstance(data, PatternTableQuestionData) and data.form is TableForm.LISTS
        shown = "diagram" if lists else "table"
        return (f"The pattern in the {shown} is {KIND_WORDS[data.operation]}.",)
    if data.given is RuleGiven.GRAPH:
        return merge_pieces(
            ("The graph shows points that follow the rule ", *equation_pieces(data), ".")
        )
    if data.given is RuleGiven.EQUATION or context is None:
        return equation_pieces(data)
    if data.given is RuleGiven.STORY_GRAPH:
        x, y = _quantity_nouns(context, data.operation, data.name)
        return (f"The graph shows the relationship between {x}, x, and {y}, y.",)
    number = value_text(data.number, money=context.money)
    story = fill_slots(context.rule, number, data.name)
    x, y = _quantity_nouns(context, data.operation, data.name)
    return merge_pieces(
        (f"{story} In the equation ", *equation_pieces(data), f", x is {x} and y is {y}.")
    )


def title(data: PatternQuestionData) -> str | None:
    """Return the story's title, with any name filled in, or ``None`` for an equation alone."""
    if data.given is RuleGiven.EQUATION or data.context is None:
        return None
    return fill_slots(data.context.title, "", data.name)


def headings(data: PatternTableQuestionData) -> tuple[str, str]:
    """
    Return the headings of the x-values, then the y-values: "List X" and "List Y" for
    ``TableForm.LISTS``, else "x" and "y", or a story's quantities with their letters, "Number
    of Laps, x" and "Miles Run, y"; with ``kind_named``, which gives no equation to name them,
    a story's quantities without their letters.
    """
    if data.form is TableForm.LISTS:
        return LIST_HEADINGS
    smaller, larger = axis_titles(data)
    if smaller is None or larger is None:
        return X_HEADING, Y_HEADING
    if data.kind_named:
        return smaller, larger
    return f"{smaller}, {X_HEADING}", f"{larger}, {Y_HEADING}"


def axis_titles(data: PatternQuestionData) -> tuple[str | None, str | None]:
    """
    Return what the x-axis, then the y-axis, counts: a story's quantities, "Number of Laps" and
    "Miles Run", the larger first under y = x - a and y = x / a, or ``None`` for each without
    a story.
    """
    if data.given in (RuleGiven.EQUATION, RuleGiven.GRAPH) or data.context is None:
        return None, None
    return _quantities(data.context, data.operation, data.name)


def choice_prompt(data: PatternTableQuestionData) -> str:
    """
    Return what a table to choose asks: which table follows the rule, or which does NOT; with
    ``kind_named``, which shows a pattern of the rule's kind; or for ``TableForm.LISTS``, which
    diagram.
    """
    if data.kind_named:
        kind = KIND_ARTICLES[data.operation]
        if data.form is TableForm.LISTS:
            return f"In which diagram do List X and List Y show {kind} pattern?"
        return f"Which table shows {kind} pattern?"
    if data.form is TableForm.LISTS:
        if data.does_not:
            return "In which diagram do List X and List Y NOT follow the rule?"
        return "In which diagram do List X and List Y follow the rule?"
    if data.does_not:
        return "Which table does NOT follow the rule?"
    return "Which table follows the rule?"


def choose_graph_prompt(data: PatternGraphQuestionData) -> str:
    """
    Return what a graph to choose asks: which graph shows only points that follow the rule, or
    with ``kind_named``, which shows a pattern of the rule's kind.
    """
    if data.kind_named:
        return f"Which graph shows {KIND_ARTICLES[data.operation]} pattern?"
    return CHOOSE_GRAPH_PROMPT


def choice_data[Data: (PatternTableQuestionData, PatternGraphQuestionData)](
    data: Data, index: int, pairs: NumberPairs
) -> Data:
    """
    Return the data a table or graph to choose, the one at ``index`` of the choices, with
    ``pairs``, is written from: where ``choice_rules`` gives it a story, ``data`` with that
    choice's rule, its story given as ``RuleGiven.STORY`` and its pairs as ``answer``, so its
    headings, titles and money columns are its own; else ``data``.
    """
    if not data.choice_rules or data.choice_rules[index].context is None:
        return data
    choice = data.choice_rules[index]
    return replace(
        data,
        operation=choice.operation,
        number=choice.number,
        answer=pairs,
        given=RuleGiven.STORY,
        context=choice.context,
        name=choice.name,
    )


def complete_prompt(data: PatternTableQuestionData) -> str:
    """
    Return what a table to complete asks, or a mapping diagram, naming the number bank when it
    has one.
    """
    if data.form is TableForm.LISTS:
        return DIAGRAM_BANK_PROMPT if data.bank else COMPLETE_DIAGRAM_PROMPT
    return BANK_PROMPT if data.bank else COMPLETE_PROMPT


def plot_prompt(data: PatternGraphQuestionData) -> str:
    """Return what points to plot ask: as many points as the answer key shows."""
    return f"Plot {len(data.answer)} points on the grid that follow the rule."


def plot_solution(data: PatternGraphQuestionData) -> str:
    """Return the answer key's entry for points to plot on one line, as
    ``plot_solution_pieces`` writes it."""
    return inline(plot_solution_pieces(data))


def plot_solution_pieces(data: PatternGraphQuestionData) -> Pieces:
    """
    Return the answer key's entry for points to plot: the equation, then the answer's points
    as examples, "y = x + 6: any 3 points that follow it, such as (1, 7), (2, 8), (3, 9)".
    """
    points = ", ".join(point_text(point) for point in data.answer)
    count = len(data.answer)
    return merge_pieces(
        (*equation_pieces(data), f": any {count} points that follow it, such as {points}")
    )


def missing_numbers(data: PatternTableQuestionData) -> tuple[Decimal, ...]:
    """Return the numbers left out of the table, in the order of its pairs, x before y."""
    return tuple(
        value
        for index, (x, y) in enumerate(data.answer)
        for value, blanks in ((x, data.blank_x), (y, data.blank_y))
        if index in blanks
    )


def bank_texts(data: PatternTableQuestionData) -> tuple[str, ...]:
    """
    Return the bank's numbers written out, in its order: as money with cents when every number
    left out is in a money column, else as ``value_text`` writes them.
    """
    xs_money, ys_money = money_columns(data)
    money = (xs_money or not data.blank_x) and (ys_money or not data.blank_y)
    return tuple(_column_text(value, money) for value in data.bank)


def solution(data: PatternTableQuestionData) -> str:
    """Return the answer key's entry as text, as ``solution_pieces`` writes it."""
    return inline(solution_pieces(data))


def solution_pieces(data: PatternTableQuestionData) -> Pieces:
    """
    Return the answer key's entry: the equation, then after a newline each pair with a number
    left out, completed, as in "y = 0.25x" and "x = 7, y = 1.75; x = 17, y = 4.25".
    """
    texts = pair_texts(data)
    rows = sorted({*data.blank_x, *data.blank_y})
    pairs = "; ".join(f"x = {texts[row][0]}, y = {texts[row][1]}" for row in rows)
    return merge_pieces((*equation_pieces(data), f"\n{pairs}")) if pairs else equation_pieces(data)


def numerical_patterns_tile_question(data: PatternTableQuestionData) -> TileQuestion:
    """
    Convert a table with one number left out to a ``TileQuestion`` for the self-check tiles
    sheet: the prompt is the rule as given, the answer is the missing number as ``value_text``
    writes it, 3.3 where the table writes 3.30, as cents would match a tile to a question about
    money with no maths, and the solution is the answer key's entry.

    Raises ``ValueError`` if the table leaves out other than one number.
    """
    missing = len(data.blank_x) + len(data.blank_y)
    if missing != 1:
        raise ValueError(f"A tile question needs one number left out, not {missing}.")
    answer = data.answer[data.blank_x[0]][0] if data.blank_x else data.answer[data.blank_y[0]][1]
    return TileQuestion(
        prompt=rule_text(data), answer=value_text(answer), solution=solution_pieces(data)
    )


def kind_title(data: PatternKindQuestionData) -> str | None:
    """Return a story table's title, with any name filled in, or ``None`` without a story."""
    if data.context is None:
        return None
    return fill_slots(data.context.title, "", data.name)


def kind_headings(data: PatternKindQuestionData) -> tuple[str, ...]:
    """
    Return the table's headings: a first column's, "Day" or "Name", if it has one; then the
    x-values', then the y-values': "List X" and "List Y" for ``TableForm.LISTS``; "x" and "y",
    "Input" and "Output", or a story's quantities, "Number of Packages" and "Number of Socks",
    without letters, as no rule names them, the larger first under y = x - a and y = x / a.
    """
    if data.table_form is TableForm.LISTS:
        return LIST_HEADINGS
    first = () if data.label_column is None else (LABEL_HEADINGS[data.label_column],)
    if data.context is not None:
        return *first, *_quantities(data.context, data.operation, data.name)
    return *first, *(INPUT_OUTPUT_HEADINGS if data.input_output else (X_HEADING, Y_HEADING))


def kind_rows(data: PatternKindQuestionData) -> tuple[tuple[str, ...], ...]:
    """
    Return the table's rows in the order shown, each as ``kind_headings`` heads them: a day or
    a name if the table has a first column, then x and y written out, as ``money_columns`` says
    of a table.
    """
    labels: tuple[str, ...] = ()
    if data.label_column is LabelColumn.DAY:
        labels = DAYS[: len(data.pairs)]
    elif data.label_column is LabelColumn.NAME:
        labels = data.row_names
    texts = _row_texts(data.context, data.operation, data.pairs)
    if not labels:
        return texts
    return tuple((label, *pair) for label, pair in zip(labels, texts, strict=True))


def kind_prompt(data: PatternKindQuestionData, lettered: bool = False) -> str:
    """
    Return what a question on a pattern's kind asks: which statement is true; with
    ``lettered``, which completion completes the sentence; to complete a sentence, from the
    answer bank if it has one; to circle words in a sentence and write its number, from the
    answer bank if it has one; or whether the pattern is additive or multiplicative, and why.
    Each names the pattern by what shows it, "the pattern in the table", "in the diagram" or "in
    the graph".
    """
    shown = f"the pattern in the {_shown_as(data)}"
    if data.form is KindForm.STATEMENT:
        return f"Which statement about {shown} is true?"
    if data.form is KindForm.EXPLAIN:
        return f"Is {shown} additive or multiplicative? Explain how you know."
    if data.form is KindForm.CIRCLE:
        if data.bank:
            return (
                "Circle the words, and write a number from the answer bank, to complete the"
                f" sentence about {shown}. Not every number is used."
            )
        return f"Circle the words, and write the number, to complete the sentence about {shown}."
    if lettered:
        return f"Which words complete the sentence about {shown} so that it is true?"
    if data.bank:
        return (
            f"Complete the sentence about {shown} with words from the answer bank. Not every"
            " answer is used."
        )
    return f"Complete the sentence about {shown}."


def _shown_as(data: PatternKindQuestionData) -> str:
    """Return what shows the pattern: "graph", "diagram" for ``TableForm.LISTS``, or "table"."""
    if data.grid is not None:
        return "graph"
    return "diagram" if data.table_form is TableForm.LISTS else "table"


def statement_text(data: PatternKindQuestionData, statement: Statement) -> str:
    """
    Return ``statement`` in full, in the question's wording, as in "The pattern is additive
    because the y-values are 6 more than the corresponding x-values." or "The relationship shown
    is a multiplicative pattern because each x-value is multiplied by 4 in order to create the
    corresponding y-value."
    """
    return f"{_lead(data, _kind_text(data, statement.kind))} {reason_text(data, statement)}."


def reason_text(data: PatternKindQuestionData, statement: Statement) -> str:
    """
    Return ``statement``'s reason in the question's wording, its nouns the values a table
    without a story shows, "x-value" or "input value", or a story's quantities: a rule, as in
    "each y-value is determined by adding 17 to the corresponding x-value"; or a fact, as in
    "each x-value increases by 5" or "the number of socks is always greater than the number of
    packages". A difference or a quotient as the sum or product's wording takes it names x
    first, "the y-value is the quotient of the x-value and 4"; a table whose y is less than its
    x, under a rule of ``DECREASING_OPERATIONS``, compares them as "each y-value is less than
    the corresponding x-value". A reason in its longer wording says where it holds, as in "each
    x-value in the table increases by 5 from one row to the next", or "from one column to the
    next" for ``TableForm.ACROSS``.

    Raises ``ValueError`` for a rule without its operation and number, or a step or multiple
    without its number.
    """
    x, y, story = _nouns(data)
    shown_as = _shown_as(data)
    if data.grid is not None:
        where, item, every = "on the graph", "point", "at every point on the graph"
    else:
        item = _PAIR_ITEMS[data.table_form]
        where, every = f"in the {shown_as}", f"in every {item} of the {shown_as}"
    if statement.reason is Reason.RULE:
        operation = statement.operation
        if operation is None or statement.number is None:
            raise ValueError("A rule as a reason needs its operation and number.")
        number = _rule_number_text(data, operation, statement.number)
        if whole := _WHOLE_REASONS.get(data.wording, {}).get(operation):
            reason = whole[story].format(x=x, y=y, n=number)
        elif data.wording is Wording.SUM_PRODUCT and operation in DECREASING_OPERATIONS:
            words = _RULE_WORDS[Wording.SUM_PRODUCT][1]
            reason = _X_FIRST_FRAMES[story].format(x=x, y=y, op=words[operation], n=number)
        else:
            rule = _rule_words(data, operation, number)
            reason = _FRAMES[data.wording][story].format(x=x, y=y, rule=rule)
        # a rule's longer wording ends as a comparison's does, so no ending marks a wrong reason
        return f"{reason} {every}" if statement.longer else reason
    facts = _LONGER_FACTS if statement.longer else _FACTS
    decreasing_facts = _LONGER_DECREASING_FACTS if statement.longer else _DECREASING_FACTS
    if data.operation in DECREASING_OPERATIONS and statement.reason in decreasing_facts:
        fact = decreasing_facts[statement.reason][story]
    else:
        fact = facts[statement.reason][story]
    if statement.reason in (Reason.GREATER, Reason.LESS):
        return fact.format(x=x, y=y, every=every)
    if statement.number is None:
        raise ValueError("A step or a multiple as a reason needs its number.")
    change = "increases" if statement.number > 0 else "decreases"
    if statement.reason is Reason.X_STEP:
        number = _rule_number_text(data, Operation.ADD, abs(statement.number))
    else:
        number = value_text(statement.number)
    return fact.format(x=x, y=y, n=number, change=change, where=where, item=item)


def sentence_with_blanks(data: PatternKindQuestionData, blank: str = WRITE_IN_BLANK) -> str:
    """
    Return the sentence to complete, ``blank`` where the kind and the rule's words go, as in
    "The relationship shown is ______ pattern because each x-value is ______ in order to create
    the corresponding y-value."

    Raises ``KeyError`` for ``Wording.DETERMINED`` and ``Wording.PATTERN_TO``, which split a rule's
    words around x, so no one blank takes them.
    """
    x, y, story = _nouns(data)
    reason = _FRAMES[data.wording][story].format(x=x, y=y, rule=blank)
    return f"{_lead(data, blank)} {reason}."


def circle_sentence(data: PatternKindQuestionData, blank: str = CHOICE_BLANK) -> str:
    """
    Return the sentence whose words the student circles, each pair of words in brackets, with
    ``blank`` where the number goes, as in "The pattern is (additive / multiplicative) because
    the output value is the (sum / product) of ______ and the input value." A table whose y is
    less than its x, under a rule of ``DECREASING_OPERATIONS``, offers the words of subtracting
    and dividing, x first where the wording takes an operation's result: "the output value is
    the (difference / quotient) of the input value and ______".

    Raises ``KeyError`` for a wording that isn't one of ``CIRCLE_WORDINGS``, or under
    ``DECREASING_OPERATIONS``, ``DECREASING_CIRCLE_WORDINGS``.
    """
    x, y, story = _nouns(data)
    template, words = _RULE_WORDS[data.wording]
    decreasing = data.operation in DECREASING_OPERATIONS
    additive, multiplicative = (
        (Operation.SUBTRACT, Operation.DIVIDE)
        if decreasing
        else (Operation.ADD, Operation.MULTIPLY)
    )
    operation_words = f"({words[additive]} / {words[multiplicative]})"
    kinds = KIND_ARTICLES if data.wording in _ARTICLE_LEADS else KIND_WORDS
    lead = _lead(data, f"({kinds[Operation.ADD]} / {kinds[Operation.MULTIPLY]})")
    if decreasing and data.wording is Wording.SUM_PRODUCT:
        reason = _X_FIRST_FRAMES[story].format(x=x, y=y, op=operation_words, n=blank)
    else:
        rule = template.format(op=operation_words, n=blank)
        reason = _FRAMES[data.wording][story].format(x=x, y=y, rule=rule)
    return f"{lead} {reason}."


def completion_text(data: PatternKindQuestionData, statement: Statement) -> str:
    """
    Return how ``statement`` completes the sentence: its kind, then its rule's words, as in
    "an additive; increased by 18".

    Raises ``ValueError`` for a statement whose reason isn't a rule.
    """
    if statement.operation is None or statement.number is None:
        raise ValueError("A sentence is completed with a rule.")
    number = _rule_number_text(data, statement.operation, statement.number)
    rule = _rule_words(data, statement.operation, number)
    return f"{_kind_text(data, statement.kind)}; {rule}"


def kind_bank_texts(data: PatternKindQuestionData) -> tuple[str, ...]:
    """
    Return the answer bank's entries, in its order: for a sentence to complete, the two kinds,
    additive first, as the sentence takes them, then each rule's words; for a sentence to
    circle words in, each rule's number. Empty without a bank.
    """
    if not data.bank:
        return ()
    if data.form is KindForm.CIRCLE:
        return tuple(value_text(number) for _, number in data.bank)
    kinds = tuple(_kind_text(data, kind) for kind in (Operation.ADD, Operation.MULTIPLY))
    rules = tuple(
        _rule_words(data, operation, _rule_number_text(data, operation, number))
        for operation, number in data.bank
    )
    return kinds + rules


def kind_solution(data: PatternKindQuestionData) -> str:
    """
    Return the answer key's entry: the true statement, which completes any sentence, and is
    a model answer where the student explains.
    """
    return statement_text(data, data.answer)


def number_title(data: PatternNumberQuestionData) -> str:
    """Return the title of the story's table or graph, with any name filled in."""
    return fill_slots(data.context.title, "", data.name)


def number_headings(data: PatternNumberQuestionData) -> tuple[str, str]:
    """
    Return the headings of the x-values, then the y-values, which also title a graph's axes:
    "List X" and "List Y" for ``TableForm.LISTS``, else the story's quantities, the larger first
    under y = x - a and y = x / a.
    """
    if data.table_form is TableForm.LISTS:
        return LIST_HEADINGS
    return _quantities(data.context, data.operation, data.name)


def number_rows(data: PatternNumberQuestionData) -> tuple[tuple[str, str], ...]:
    """Return the pairs written out, x then y, as ``money_columns`` says of a table."""
    return _row_texts(data.context, data.operation, data.pairs)


def number_prompt(data: PatternNumberQuestionData) -> str:
    """
    Return what a question asking for the rule's number says: the situation; what the table or
    graph relates, or what each list of a mapping diagram shows, as its headings don't; then the
    question, as in "Each package has the same number of socks. The table shows the relationship
    between the number of packages and the number of socks. How many socks are in each package?"
    """
    situation = fill_slots(data.situation, "", data.name)
    question = fill_slots(data.context.question, "", data.name)
    x, y = _quantity_nouns(data.context, data.operation, data.name)
    if data.grid is None and data.table_form is TableForm.LISTS:
        shown = f"{LIST_HEADINGS[0]} shows {x}, and {LIST_HEADINGS[1]} shows {y}."
    else:
        shown_as = "table" if data.grid is None else "graph"
        shown = f"The {shown_as} shows the relationship between {x} and {y}."
    return f"{situation} {shown} {question}"


def amount_line(data: PatternNumberQuestionData, blank: str = CHOICE_BLANK) -> str:
    """Return the line to write the answer on, ``blank`` beside its unit: "______ cookies"."""
    return fill_slots(data.context.amount, blank, data.name)


def number_choice_texts(
    data: PatternNumberQuestionData, options: Sequence[Decimal]
) -> tuple[str, ...]:
    """
    Return each of ``options`` as the amount it answers with, its unit agreeing with it, as in
    "12 cookies"; amounts of money all with cents if any of them isn't whole.
    """
    cents = data.context.money and any(option % 1 != 0 for option in options)
    return tuple(
        fill_slots(data.context.amount, _column_text(option, cents), data.name)
        for option in options
    )


def number_solution_pieces(data: PatternNumberQuestionData) -> Pieces:
    """
    Return the answer key's entry: the amount, then the rule it completes, as in "12 cookies;
    y = x + 12", a fraction bar as ``equation_pieces`` writes it.
    """
    amount = fill_slots(data.context.amount, _answer_text(data), data.name)
    equation = _equation_pieces(data.operation, data.answer, data.fraction_bar)
    return merge_pieces((f"{amount}; ", *equation))


def number_tile_question(data: PatternNumberQuestionData) -> TileQuestion:
    """
    Convert a question asking for the rule's number to a ``TileQuestion`` for the self-check
    tiles sheet: the answer is the number without its unit, or an amount of money's final zero,
    3.3 rather than 3.30, either of which would match a tile to its question with no maths, and
    the solution is the answer key's entry.
    """
    return TileQuestion(
        prompt=number_prompt(data),
        answer=value_text(data.answer),
        solution=number_solution_pieces(data),
    )


def _answer_text(data: PatternNumberQuestionData) -> str:
    """
    Return the rule's number written out: an amount of money with cents when it isn't whole, or
    when an amount shown isn't, so 9.00 answers a table holding 13.50.
    """
    cents = data.context.money and (
        data.answer % 1 != 0 or any(_money_columns(data.context, data.operation, data.pairs))
    )
    return _column_text(data.answer, cents)


def _nouns(data: PatternKindQuestionData) -> tuple[str, str, int]:
    """
    Return what the question calls its x, then its y, and which of a wording's forms takes
    them, 0 for values and 1 for a story's quantities: "x-value", "input value", "x-coordinate"
    on a graph, or "the number of packages", the larger quantity as x under y = x - a and
    y = x / a.
    """
    if data.context is not None:
        return *_quantity_nouns(data.context, data.operation, data.name), 1
    if data.grid is not None:
        x, y = COORDINATE_NOUNS
    else:
        x, y = INPUT_OUTPUT_NOUNS if data.input_output else VALUE_NOUNS
    return x, y, 0


def _lead(data: PatternKindQuestionData, kind: str) -> str:
    """Return the words before a statement's reason, with ``kind`` for its kind."""
    return _LEADS.get(data.wording, _LEAD).format(kind=kind)


def _kind_text(data: PatternKindQuestionData, kind: Operation) -> str:
    """Return the kind as the question's lead takes it: after an article where it has one."""
    return (KIND_ARTICLES if data.wording in _ARTICLE_LEADS else KIND_WORDS)[kind]


def _rule_words(data: PatternKindQuestionData, operation: Operation, number: str) -> str:
    """Return a rule's words in the question's wording's frame, the number written out."""
    template, words = _RULE_WORDS[data.wording]
    return template.format(op=words[operation], n=number)


def _rule_number_text(data: PatternKindQuestionData, operation: Operation, number: Decimal) -> str:
    """
    Return a number a reason adds, subtracts, multiplies or divides by, written out: with a
    dollar sign and cents where both of a story's quantities are money, as under adding or
    subtracting, and the reason adds or subtracts, "$2.50"; else as ``value_text`` writes it.
    """
    context = data.context
    money_story = context is not None and context.money and data.operation in ADDITIVE_OPERATIONS
    if money_story and operation in ADDITIVE_OPERATIONS:
        return f"${value_text(number, money=True)}"
    return value_text(number)


def _column_text(value: Decimal, money: bool) -> str:
    """Return ``value`` written for a column: in ``money``, always with cents, as 9.00."""
    return inline(value_pieces(value, money=money))
