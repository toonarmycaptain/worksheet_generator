"""
Wording for numerical patterns: the rule as an equation, a story or a graph, each question's
prompt, the table's headings and numbers, the graph's titles, the bank, the answer key's entry
and the self-check tile.
"""

from decimal import Decimal

from core.arithmetic_expressions.representation import value_pieces
from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternGraphQuestionData,
    PatternKindQuestionData,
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
from core.written_numbers import inline

NUMERICAL_PATTERNS_NAME = "Numerical Patterns"
QUESTION_TYPE_NAMES = {
    QuestionType.TABLE: "Tables",
    QuestionType.GRAPH: "Graphs",
    QuestionType.KIND: "Additive or multiplicative",
}
X_HEADING, Y_HEADING = "x", "y"  # an equation's table, given without a story
LIST_HEADINGS = ("List X", "List Y")  # a List X and List Y diagram's, whatever gives the rule
COMPLETE_PROMPT = "Complete the table."
BANK_PROMPT = "Complete the table with numbers from the number bank. Not every number is used."
BANK_HEADING = "Number bank"
CHOOSE_GRAPH_PROMPT = "Which graph shows only points that follow the rule?"

# A pattern's kind, by the operation of its rule, alone and after an article
KIND_WORDS = {Operation.ADD: "additive", Operation.MULTIPLY: "multiplicative"}
KIND_ARTICLES = {Operation.ADD: "an additive", Operation.MULTIPLY: "a multiplicative"}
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
# The rule's words in its wording's frame, with {op} for the operation's word and {n} for the
# number, then each operation's word
_RULE_WORDS = {
    Wording.MORE_THAN: ("{n} {op}", {Operation.ADD: "more than", Operation.MULTIPLY: "times"}),
    Wording.CREATE: (
        "{op} by {n}",
        {Operation.ADD: "increased", Operation.MULTIPLY: "multiplied"},
    ),
    Wording.SUM_PRODUCT: (
        "the {op} of {n} and",
        {Operation.ADD: "sum", Operation.MULTIPLY: "product"},
    ),
}
# The wordings whose reason differs between the operations past one word: each operation's
# reason, for values, then for a story, as _FRAMES has them, with {n} for the number
_WHOLE_REASONS = {
    Wording.DETERMINED: {
        Operation.ADD: (
            "each {y} is determined by adding {n} to the corresponding {x}",
            "{y} is determined by adding {n} to {x}",
        ),
        Operation.MULTIPLY: (
            "each {y} is determined by multiplying the corresponding {x} by {n}",
            "{y} is determined by multiplying {x} by {n}",
        ),
    },
    Wording.PATTERN_TO: {
        Operation.ADD: (
            "the pattern is to add {n} to each {x} in order to get the corresponding {y}",
            "the pattern is to add {n} to {x} in order to get {y}",
        ),
        Operation.MULTIPLY: (
            "the pattern is to multiply each {x} by {n} in order to get the corresponding {y}",
            "the pattern is to multiply {x} by {n} in order to get {y}",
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
    The larger quantity, y, is the money; under an addition rule, x shares its unit.
    """
    return _money_columns(data.context, data.operation, data.answer)


def _money_columns(
    context: TableContext | None, operation: Operation, pairs: NumberPairs
) -> tuple[bool, bool]:
    """Return ``money_columns`` for a table of ``pairs`` with ``context`` under ``operation``."""
    if context is None or not context.money:
        return False, False
    xs_money = operation is Operation.ADD
    return (
        xs_money and any(x % 1 != 0 for x, _ in pairs),
        any(y % 1 != 0 for _, y in pairs),
    )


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
    """Return the rule as an equation: "y = 4.8x" or "y = x + 2.05"."""
    number = value_text(data.number)
    if data.operation is Operation.MULTIPLY:
        return f"y = {number}x"
    return f"y = x + {number}"


def rule_text(data: PatternQuestionData) -> str:
    """
    Return the rule as the question gives it: the equation alone; the story's rule with its
    number and any name filled in, then the equation, naming what x and y stand for; for a
    graph, what the graph shows, with the equation; or for a story's graph, which shows the
    rule without its number or equation, the quantities the graph relates.
    """
    context = data.context
    if data.given is RuleGiven.GRAPH:
        return f"The graph shows points that follow the rule {equation(data)}."
    if data.given is RuleGiven.EQUATION or context is None:
        return equation(data)
    if data.given is RuleGiven.STORY_GRAPH:
        smaller = fill_slots(context.smaller_noun, "", data.name)
        larger = fill_slots(context.larger_noun, "", data.name)
        return f"The graph shows the relationship between {smaller}, x, and {larger}, y."
    number = value_text(data.number, money=context.money)
    story = fill_slots(context.rule, number, data.name)
    smaller = fill_slots(context.smaller_noun, number, data.name)
    larger = fill_slots(context.larger_noun, number, data.name)
    return f"{story} In the equation {equation(data)}, x is {smaller} and y is {larger}."


def title(data: PatternQuestionData) -> str | None:
    """Return the story's title, with any name filled in, or ``None`` for an equation alone."""
    if data.given is RuleGiven.EQUATION or data.context is None:
        return None
    return fill_slots(data.context.title, "", data.name)


def headings(data: PatternTableQuestionData) -> tuple[str, str]:
    """
    Return the headings of the x-values, then the y-values: "List X" and "List Y" for
    ``TableForm.LISTS``, else "x" and "y", or a story's quantities with their letters, "Number
    of Laps, x" and "Miles Run, y".
    """
    if data.form is TableForm.LISTS:
        return LIST_HEADINGS
    smaller, larger = axis_titles(data)
    if smaller is None or larger is None:
        return X_HEADING, Y_HEADING
    return f"{smaller}, {X_HEADING}", f"{larger}, {Y_HEADING}"


def axis_titles(data: PatternQuestionData) -> tuple[str | None, str | None]:
    """
    Return what the x-axis, then the y-axis, counts: a story's quantities, "Number of Laps" and
    "Miles Run", or ``None`` for each without a story.
    """
    if data.given in (RuleGiven.EQUATION, RuleGiven.GRAPH) or data.context is None:
        return None, None
    return (
        fill_slots(data.context.smaller, "", data.name),
        fill_slots(data.context.larger, "", data.name),
    )


def choice_prompt(data: PatternTableQuestionData) -> str:
    """
    Return what a table to choose asks: which table follows the rule, or which does NOT, or for
    ``TableForm.LISTS``, which diagram.
    """
    if data.form is TableForm.LISTS:
        if data.does_not:
            return "In which diagram do List X and List Y NOT follow the rule?"
        return "In which diagram do List X and List Y follow the rule?"
    if data.does_not:
        return "Which table does NOT follow the rule?"
    return "Which table follows the rule?"


def complete_prompt(data: PatternTableQuestionData) -> str:
    """Return what a table to complete asks, naming the number bank when it has one."""
    return BANK_PROMPT if data.bank else COMPLETE_PROMPT


def plot_prompt(data: PatternGraphQuestionData) -> str:
    """Return what points to plot ask: as many points as the answer key shows."""
    return f"Plot {len(data.answer)} points on the grid that follow the rule."


def plot_solution(data: PatternGraphQuestionData) -> str:
    """
    Return the answer key's entry for points to plot: the equation, then the answer's points
    as examples, "y = x + 6: any 3 points that follow it, such as (1, 7), (2, 8), (3, 9)".
    """
    points = ", ".join(point_text(point) for point in data.answer)
    return f"{equation(data)}: any {len(data.answer)} points that follow it, such as {points}"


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
    """
    Return the answer key's entry: the equation, then on a new line each pair with a number
    left out, completed, as in "y = 0.25x" and "x = 7, y = 1.75; x = 17, y = 4.25".
    """
    texts = pair_texts(data)
    rows = sorted({*data.blank_x, *data.blank_y})
    pairs = "; ".join(f"x = {texts[row][0]}, y = {texts[row][1]}" for row in rows)
    return f"{equation(data)}\n{pairs}" if pairs else equation(data)


def numerical_patterns_tile_question(data: PatternTableQuestionData) -> TileQuestion:
    """
    Convert a table with one number left out to a ``TileQuestion`` for the self-check tiles
    sheet: the prompt is the rule as given, the answer is the missing number as the table writes
    it, and the solution is the answer key's entry.

    Raises ``ValueError`` if the table leaves out other than one number.
    """
    missing = len(data.blank_x) + len(data.blank_y)
    if missing != 1:
        raise ValueError(f"A tile question needs one number left out, not {missing}.")
    texts = pair_texts(data)
    answer = texts[data.blank_x[0]][0] if data.blank_x else texts[data.blank_y[0]][1]
    return TileQuestion(prompt=rule_text(data), answer=answer, solution=solution(data))


def kind_title(data: PatternKindQuestionData) -> str | None:
    """Return a story table's title, with any name filled in, or ``None`` without a story."""
    if data.context is None:
        return None
    return fill_slots(data.context.title, "", data.name)


def kind_headings(data: PatternKindQuestionData) -> tuple[str, ...]:
    """
    Return the table's headings: a first column's, "Day" or "Name", if it has one; then the
    x-values', then the y-values': "x" and "y", "Input" and "Output", or a story's quantities,
    "Number of Packages" and "Number of Socks", without letters, as no rule names them.
    """
    first = () if data.label_column is None else (LABEL_HEADINGS[data.label_column],)
    context = data.context
    if context is not None:
        smaller = fill_slots(context.smaller, "", data.name)
        larger = fill_slots(context.larger, "", data.name)
        return *first, smaller, larger
    return *first, *(INPUT_OUTPUT_HEADINGS if data.input_output else (X_HEADING, Y_HEADING))


def kind_rows(data: PatternKindQuestionData) -> tuple[tuple[str, ...], ...]:
    """
    Return the table's rows in the order shown, each as ``kind_headings`` heads them: a day or
    a name if the table has a first column, then x and y written out, as ``money_columns`` says
    of a table.
    """
    xs_money, ys_money = _money_columns(data.context, data.operation, data.pairs)
    labels: tuple[str, ...] = ()
    if data.label_column is LabelColumn.DAY:
        labels = DAYS[: len(data.pairs)]
    elif data.label_column is LabelColumn.NAME:
        labels = data.row_names
    texts = [(_column_text(x, xs_money), _column_text(y, ys_money)) for x, y in data.pairs]
    if not labels:
        return tuple(texts)
    return tuple((label, *pair) for label, pair in zip(labels, texts, strict=True))


def kind_prompt(data: PatternKindQuestionData, lettered: bool = False) -> str:
    """
    Return what a question on a pattern's kind asks: which statement is true; with
    ``lettered``, which completion completes the sentence; to complete a sentence, from the
    answer bank if it has one; to circle words in a sentence and write its number, from the
    answer bank if it has one; or whether the pattern is additive or multiplicative, and why.
    """
    shown = "the pattern in the table"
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
    packages".

    Raises ``ValueError`` for a rule without its operation and number, or a step or multiple
    without its number.
    """
    x, y, story = _nouns(data)
    if statement.reason is Reason.RULE:
        if statement.operation is None or statement.number is None:
            raise ValueError("A rule as a reason needs its operation and number.")
        number = _rule_number_text(data, statement.operation, statement.number)
        if data.wording in _WHOLE_REASONS:
            reason = _WHOLE_REASONS[data.wording][statement.operation][story]
            return reason.format(x=x, y=y, n=number)
        rule = _rule_words(data, statement.operation, number)
        return _FRAMES[data.wording][story].format(x=x, y=y, rule=rule)
    fact = _FACTS[statement.reason][story]
    if statement.reason in (Reason.GREATER, Reason.LESS):
        return fact.format(x=x, y=y)
    if statement.number is None:
        raise ValueError("A step or a multiple as a reason needs its number.")
    change = "increases" if statement.number > 0 else "decreases"
    if statement.reason is Reason.X_STEP:
        number = _rule_number_text(data, Operation.ADD, abs(statement.number))
    else:
        number = value_text(statement.number)
    return fact.format(x=x, y=y, n=number, change=change)


def sentence_with_blanks(data: PatternKindQuestionData, blank: str = WRITE_IN_BLANK) -> str:
    """
    Return the sentence to complete, ``blank`` where the kind and the rule's words go, as in
    "The relationship shown is ______ pattern because each x-value is ______ in order to create
    the corresponding y-value."

    Raises ``KeyError`` for a wording that isn't one of ``SENTENCE_WORDINGS``.
    """
    x, y, story = _nouns(data)
    reason = _FRAMES[data.wording][story].format(x=x, y=y, rule=blank)
    return f"{_lead(data, blank)} {reason}."


def circle_sentence(data: PatternKindQuestionData, blank: str = CHOICE_BLANK) -> str:
    """
    Return the sentence whose words the student circles, each pair of words in brackets, with
    ``blank`` where the number goes, as in "The pattern is (additive / multiplicative) because
    the output value is the (sum / product) of ______ and the input value."

    Raises ``KeyError`` for a wording that isn't one of ``CIRCLE_WORDINGS``.
    """
    x, y, story = _nouns(data)
    template, words = _RULE_WORDS[data.wording]
    operation_words = f"({words[Operation.ADD]} / {words[Operation.MULTIPLY]})"
    rule = template.format(op=operation_words, n=blank)
    kinds = KIND_ARTICLES if data.wording in _ARTICLE_LEADS else KIND_WORDS
    lead = _lead(data, f"({kinds[Operation.ADD]} / {kinds[Operation.MULTIPLY]})")
    return f"{lead} {_FRAMES[data.wording][story].format(x=x, y=y, rule=rule)}."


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


def _nouns(data: PatternKindQuestionData) -> tuple[str, str, int]:
    """
    Return what the question calls its x, then its y, and which of a wording's forms takes
    them, 0 for values and 1 for a story's quantities: "x-value", "input value", or "the number
    of packages".
    """
    context = data.context
    if context is not None:
        smaller = fill_slots(context.smaller_noun, "", data.name)
        larger = fill_slots(context.larger_noun, "", data.name)
        return smaller, larger, 1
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
    Return a number a reason adds, or multiplies by, written out: with a dollar sign and cents
    where both of a story's quantities are money and the reason adds, "$2.50"; else as
    ``value_text`` writes it.
    """
    context = data.context
    money_story = context is not None and context.money and data.operation is Operation.ADD
    if money_story and operation is Operation.ADD:
        return f"${value_text(number, money=True)}"
    return value_text(number)


def _column_text(value: Decimal, money: bool) -> str:
    """Return ``value`` written for a column: in ``money``, always with cents, as 9.00."""
    return inline(value_pieces(value, money=money))
