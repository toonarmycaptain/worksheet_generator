"""
Generate questions on a numerical pattern's kind: a table made by a rule, y = x + a or y = ax,
shown without its rule, for the student to say whether the pattern is additive or
multiplicative, and why.
"""

import random
from collections.abc import Sequence
from decimal import Decimal
from itertools import pairwise
from math import gcd

from core.basic_operations.data import Operation
from core.names import NAMES
from core.numerical_patterns.data import (
    CIRCLE_WORDINGS,
    SENTENCE_WORDINGS,
    KindForm,
    LabelColumn,
    NumberPairs,
    PatternKindQuestion,
    PatternKindQuestionData,
    PatternShown,
    Reason,
    Rule,
    Statement,
    TableForm,
    Wording,
)
from core.numerical_patterns.generator import (
    _OTHERS,
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_PLACES,
    OPERATIONS,
    ROWS,
    RULE_PLACES,
    _fits,
    _increasing,
    _Limits,
    _nearby_numbers,
    _next_context,
    _pairs,
    _rule_kinds,
    _rule_number,
    _spread,
    _x_places,
    _x_units,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice
from core.table_contexts import TableContext

# How questions ask, with even chance: statements to choose most often, as exams ask
CHOICE_FORMS = (KindForm.STATEMENT, KindForm.STATEMENT, KindForm.SENTENCE)
WRITTEN_FORMS = (KindForm.SENTENCE, KindForm.CIRCLE, KindForm.EXPLAIN)
# A table's x-values, with even chance: increasing most often; decreasing; or in no order, a
# story table's only, beside a first column naming each pair, which a table without a story
# takes as increasing
ROW_ORDERS = ("increasing", "increasing", "increasing", "increasing", "decreasing", "labelled")
INPUT_OUTPUT_SHARE = 0.25  # of tables without a story, those headed Input and Output
# Statements to choose: the three wrong ones beside the true one, with even chance among those
# the table allows, each from an exam's choices
STATEMENT_SETS = ("both kinds", "x facts", "greater", "greater and less")
BANK_RULES = 4  # rules in a sentence's bank beside the two kinds, half of each operation
CIRCLE_BANK_NUMBERS = 4  # numbers in a circled sentence's bank


def generate_pattern_kind_questions(
    count: int,
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    shown: Sequence[PatternShown] = tuple(PatternShown),
    forms: Sequence[TableForm] = (TableForm.DOWN, TableForm.ACROSS),
    multiple_choice: bool = False,
    number_bank: bool = True,
    decimal_x: bool = False,
    any_hundredths: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
) -> list[PatternKindQuestion]:
    """
    Generate ``count`` questions asking whether a pattern is additive or multiplicative: with
    ``multiple_choice``, statements to choose from, or lettered completions of a sentence; else a
    sentence to complete, with or without a bank, a sentence to circle words in, or the kind to
    write and explain. Each form is drawn at random from ``CHOICE_FORMS`` or ``WRITTEN_FORMS``.

    The rules are as ``generate_pattern_table_questions`` draws them from ``operations``,
    ``rule_places`` and the limits, but each operation left takes an even share of the
    questions, so the two kinds are answers equally often. Each table has 3 to 5 pairs, drawn as
    ``_pairs`` draws them, holding a pair that also fits a rule of the other operation where
    ``_planted`` can find one, set out in an order drawn from ``ROW_ORDERS``. ``shown`` and
    ``forms`` are shared evenly among the questions, then shuffled; a story takes the next
    context from a shuffled deck of its operation's contexts that fits its numbers, as
    ``_next_context`` describes.

    With ``number_bank``, a sentence to complete has a bank of words, and a sentence to circle
    words in a bank of numbers for its blank, as ``_sentence_bank`` and ``_circle_bank`` make
    them.

    Raises ``ValueError`` if ``operations``, ``rule_places`` or ``shown`` is empty; if ``forms``
    holds neither ``TableForm.DOWN`` nor ``TableForm.ACROSS``; if a place in ``rule_places`` is
    past ``places``; or if the limits leave no rule, as ``_rule_kinds`` describes.
    """
    if not operations:
        raise ValueError("At least one operation is needed.")
    if not rule_places:
        raise ValueError("At least one kind of rule number is needed.")
    if not shown:
        raise ValueError("At least one way to show the pattern is needed.")
    forms = [form for form in forms if form is not TableForm.LISTS]
    if not forms:
        raise ValueError("Tables down or across are needed to show a pattern.")
    if any(not 0 <= rule_place <= places for rule_place in rule_places):
        raise ValueError(f"A rule's number has 0 to {places} decimal places.")
    limits = _Limits(largest_number, largest_addend, largest_factor, places, False, any_hundredths)
    kinds = _rule_kinds(operations, rule_places, decimal_x, limits)
    kind_operations = list(dict.fromkeys(operation for operation, _ in kinds))
    question_operations = _spread(kind_operations, count)
    shown_as = _spread(shown, count)
    table_forms = _spread(forms, count)
    decks: dict[Operation, list[TableContext]] = {}
    questions: list[PatternKindQuestion] = []
    for index in range(count):
        operation = question_operations[index]
        rule_place = random.choice([place for each, place in kinds if each is operation])
        questions.append(
            _kind_question(
                operation,
                rule_place,
                shown_as[index],
                table_forms[index],
                decks,
                limits,
                decimal_x=decimal_x,
                number_bank=number_bank,
                multiple_choice=multiple_choice,
            )
        )
    return questions


def _kind_question(
    operation: Operation,
    rule_place: int,
    shown: PatternShown,
    table_form: TableForm,
    decks: dict[Operation, list[TableContext]],
    limits: _Limits,
    *,
    decimal_x: bool,
    number_bank: bool,
    multiple_choice: bool,
) -> PatternKindQuestion:
    """
    Return a question on the kind of a pattern made by a rule of ``operation``, its number with
    ``rule_place`` decimal places, shown as ``shown`` with its pairs set out in ``table_form``.
    """
    x_places = _x_places(operation, rule_place, limits) if decimal_x else 0
    number = _rule_number(operation, rule_place, limits)
    pairs = _pairs(operation, number, x_places, random.choice(ROWS), limits)
    pairs = _planted(operation, number, pairs, x_places, limits)
    context: TableContext | None = None
    name: str | None = None
    input_output = False
    if shown is PatternShown.STORY_TABLE:
        decimal_rule = rule_place > 0
        context = _next_context(
            decks,
            operation,
            smaller_decimals=decimal_x or (decimal_rule and operation is Operation.ADD),
            larger_decimals=decimal_x or decimal_rule,
        )
        texts = (
            context.title,
            context.smaller,
            context.larger,
            context.smaller_noun,
            context.larger_noun,
        )
        name = random.choice(NAMES) if any("{name}" in text for text in texts) else None
    else:
        input_output = random.random() < INPUT_OUTPUT_SHARE
    label_column: LabelColumn | None = None
    row_names: tuple[str, ...] = ()
    order = random.choice(ROW_ORDERS)
    if order == "decreasing":
        pairs = pairs[::-1]
    elif order == "labelled" and context is not None:
        pairs = _unordered(pairs)
        # a story naming one person takes days, so no other name stands beside it
        label_column = LabelColumn.DAY if name is not None else random.choice(tuple(LabelColumn))
        if label_column is LabelColumn.NAME:
            row_names = tuple(random.sample(NAMES, len(pairs)))
    form = random.choice(CHOICE_FORMS if multiple_choice else WRITTEN_FORMS)
    if form is KindForm.SENTENCE:
        wording = random.choice(SENTENCE_WORDINGS)
    elif form is KindForm.CIRCLE:
        wording = random.choice(CIRCLE_WORDINGS)
    else:
        wording = random.choice(tuple(Wording))
    answer = Statement(operation, Reason.RULE, operation, number)
    response: FreeResponse | MultipleChoice[Statement] = FreeResponse()
    bank: tuple[Rule, ...] = ()
    if form is KindForm.STATEMENT:
        response = _statement_choices(operation, number, pairs, limits)
    elif form is KindForm.SENTENCE and multiple_choice:
        response = _completion_choices(operation, number, pairs, limits)
    elif form is KindForm.SENTENCE and number_bank:
        bank = _sentence_bank(operation, number, pairs, limits)
    elif form is KindForm.CIRCLE and number_bank:
        bank = _circle_bank(operation, number, pairs, limits)
    data = PatternKindQuestionData(
        operation,
        number,
        answer,
        pairs,
        form,
        wording,
        shown,
        table_form,
        input_output,
        context,
        name,
        label_column,
        row_names,
        bank,
    )
    return Question(data, response)


def _planted(
    operation: Operation, number: Decimal, pairs: NumberPairs, x_places: int, limits: _Limits
) -> NumberPairs:
    """
    Return ``pairs`` holding a pair that also fits a rule of the other operation, as
    ``_one_pair_rules`` finds them, so the student checks every pair and not one. Every pair
    under y = ax, a above 1, fits one; under y = x + a, ``pairs`` is returned as it is if one of
    its pairs fits, else with one pair, drawn at random, given an x that fits instead, drawn
    from the whole x-values the limits allow, the pairs then in increasing order of x. Where no
    whole x fits, or x-values are decimals, ``pairs`` is returned as it is.
    """
    if (
        operation is not Operation.ADD
        or x_places
        or _one_pair_rules(operation, number, pairs, limits)
    ):
        return pairs
    low, high = _x_units(operation, number, 1, 1, limits)
    taken = {x for x, _ in pairs}
    fitting = [
        Decimal(x)
        for x in range(low, high + 1)
        if Decimal(x) not in taken and _fits_multiplying(Decimal(x), Decimal(x) + number, limits)
    ]
    if not fitting:
        return pairs
    row = random.randrange(len(pairs))
    x = random.choice(fitting)
    replaced = [*pairs[:row], (x, x + number), *pairs[row + 1 :]]
    return tuple(sorted(replaced))


def _one_pair_rules(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> list[Rule]:
    """
    Return the rules of the other operation that each fit one of ``pairs``, in its order: under
    y = x + a, y = (y / x)x for a pair whose y / x is whole or ends in .5, as ``_fits_multiplying``
    keeps (6 → 24 under y = x + 18 fits y = 4x); under y = ax, y = x + (y - x) for a pair whose y
    is above its x (6 → 30 under y = 5x fits y = x + 24). Each has at most the places allowed.
    """
    if operation is Operation.ADD:
        return [
            (Operation.MULTIPLY, y / x)
            for x, y in pairs
            if x > 0 and _fits_multiplying(x, y, limits)
        ]
    return [(Operation.ADD, y - x) for x, y in pairs if y > x and _fits(y - x, limits.places)]


def _fits_multiplying(x: Decimal, y: Decimal, limits: _Limits) -> bool:
    """
    Return whether y = (y / x)x is a rule a student might read from the one pair: y / x above 1,
    whole or ending in .5, as exams' wrong reasons have them (4, 3, 1.5), with at most the places
    allowed.
    """
    if x <= 0:
        return False
    ratio = y / x
    return ratio > 1 and (ratio * 2) % 1 == 0 and _fits(ratio, limits.places)


def _unordered(pairs: NumberPairs) -> NumberPairs:
    """Return ``pairs`` shuffled, their x-values neither increasing nor decreasing."""
    shuffled = random.sample(pairs, len(pairs))
    xs = [x for x, _ in shuffled]
    if _increasing(xs) or _increasing(xs[::-1]):
        shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
    return tuple(shuffled)


def _x_step(pairs: NumberPairs) -> Decimal | None:
    """Return the step from each x-value to the next as shown, or ``None`` if they differ."""
    steps = {after - before for (before, _), (after, _) in pairwise(pairs)}
    if len(steps) != 1:
        return None
    (step,) = steps
    return step or None


def _x_factor(pairs: NumberPairs) -> Decimal | None:
    """
    Return the greatest whole number above 1 that every x-value is a multiple of, or ``None``
    if there is none or an x-value is a decimal.
    """
    if any(x % 1 != 0 for x, _ in pairs):
        return None
    factor = gcd(*(int(x) for x, _ in pairs))
    return Decimal(factor) if factor > 1 else None


def _statement_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> MultipleChoice[Statement]:
    """
    Return four statements to choose from, the true one and three from a set drawn from
    ``STATEMENT_SETS``, among those the table allows. Each set, as an exam's choices, names each
    kind twice, and gives exactly two statements a rule of their own kind as a reason, the true
    one and one whose rule is false:

    - "both kinds": the true rule and a rule fitting one pair, as ``_one_pair_rules`` finds one,
      each with each kind;
    - "x facts": the true kind because of x's step, which isn't the rule's number; the other kind
      because of the other operation with the rule's number; the other kind because every x is a
      multiple of a number. Only where the x-values are evenly spaced and share a factor;
    - "greater": each kind because each y is greater than its x; the other kind because of a
      rule fitting one pair;
    - "greater and less": the other kind because each y is greater than its x; the true kind
      because each x is less than its y; the other kind because of the other operation with
      the rule's number.
    """
    other = _OTHERS[operation]
    right = Statement(operation, Reason.RULE, operation, number)
    same_number = Statement(other, Reason.RULE, other, number)
    sets: list[tuple[Statement, ...]] = []
    if one_pair := _one_pair_rules(operation, number, pairs, limits):
        rule_operation, rule_number = random.choice(one_pair)
        sets.append(
            (
                Statement(operation, Reason.RULE, rule_operation, rule_number),
                Statement(other, Reason.RULE, rule_operation, rule_number),
                Statement(other, Reason.RULE, operation, number),
            )
        )
        sets.append(
            (
                Statement(other, Reason.GREATER),
                Statement(operation, Reason.GREATER),
                Statement(other, Reason.RULE, rule_operation, rule_number),
            )
        )
    step = _x_step(pairs)
    factor = _x_factor(pairs)
    if step is not None and step != number and factor is not None:
        sets.append(
            (
                Statement(operation, Reason.X_STEP, number=step),
                same_number,
                Statement(other, Reason.X_MULTIPLE, number=factor),
            )
        )
    sets.append((Statement(other, Reason.GREATER), Statement(operation, Reason.LESS), same_number))
    return multiple_choice((right,), random.choice(sets))


def _completion_choices(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> MultipleChoice[Statement]:
    """
    Return four completions of a sentence to choose from, each a kind and a rule: each kind with
    the true rule, and with a false rule of the other operation, one fitting one pair as
    ``_one_pair_rules`` finds it, or with none, the other operation with the rule's number.
    """
    other = _OTHERS[operation]
    one_pair = _one_pair_rules(operation, number, pairs, limits)
    wrong_operation, wrong_number = random.choice(one_pair) if one_pair else (other, number)
    return multiple_choice(
        (Statement(operation, Reason.RULE, operation, number),),
        (
            Statement(operation, Reason.RULE, wrong_operation, wrong_number),
            Statement(other, Reason.RULE, wrong_operation, wrong_number),
            Statement(other, Reason.RULE, operation, number),
        ),
    )


def _sentence_bank(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> tuple[Rule, ...]:
    """
    Return the rules a sentence's bank offers, ``BANK_RULES`` of them, half of each operation,
    as an exam's bank has them, sorted by operation, addition first, then by number: the true
    rule and one with a nearby number; and of the other operation, rules fitting one pair, as
    ``_one_pair_rules`` finds them, drawn at random, then the rule's number, then nearby ones.
    Fewer only if too few such rules can be written.
    """
    other = _OTHERS[operation]
    half = BANK_RULES // 2
    nearby = _usable(operation, _shuffled(_nearby_numbers(number)), limits)
    same = [number, *(each for each in nearby if each != number)][:half]
    one_pair = _one_pair_rules(operation, number, pairs, limits)
    other_numbers = [rule_number for _, rule_number in _shuffled(one_pair)]
    other_numbers += [number, *_shuffled(_nearby_numbers(number))]
    others = list(dict.fromkeys(_usable(other, other_numbers, limits)))[:half]
    rules = [(operation, each) for each in same] + [(other, each) for each in others]
    return tuple(sorted(rules, key=lambda rule: (rule[0] is not Operation.ADD, rule[1])))


def _circle_bank(
    operation: Operation, number: Decimal, pairs: NumberPairs, limits: _Limits
) -> tuple[Rule, ...]:
    """
    Return the rules whose numbers a circled sentence's bank offers, ``CIRCLE_BANK_NUMBERS`` of
    them, each number different, in increasing order of number: the true rule, then rules of the
    other operation fitting one pair, as ``_one_pair_rules`` finds them, drawn at random, then
    the true operation with nearby numbers. Fewer only if too few such numbers can be written.
    """
    one_pair = _one_pair_rules(operation, number, pairs, limits)
    candidates = [(operation, number), *_shuffled(one_pair)]
    nearby = _shuffled(_nearby_numbers(number))
    candidates += [(operation, each) for each in _usable(operation, nearby, limits)]
    rules: dict[Decimal, Rule] = {}
    for rule in candidates:
        rules.setdefault(rule[1], rule)
    chosen = list(rules.values())[:CIRCLE_BANK_NUMBERS]
    return tuple(sorted(chosen, key=lambda rule: rule[1]))


def _shuffled[Item](items: Sequence[Item]) -> list[Item]:
    """Return ``items`` in a random order."""
    return random.sample(items, len(items))


def _usable(operation: Operation, numbers: Sequence[Decimal], limits: _Limits) -> list[Decimal]:
    """
    Return those of ``numbers``, in their order, that a rule of ``operation`` can use: above 0,
    with at most the places allowed, and for multiplying, not 1.
    """
    return [
        number
        for number in numbers
        if number > 0
        and _fits(number, limits.places)
        and not (operation is Operation.MULTIPLY and number == 1)
    ]
