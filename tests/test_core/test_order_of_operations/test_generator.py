"""
Tests for generating order of operations questions: the rules every question keeps, over many
real draws, as written, as multiple choice and on a self-check tiles sheet, and the requests the
generator refuses.
"""

from collections import Counter
from dataclasses import replace

import pytest

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    GroupSymbols,
    Number,
    NumberValue,
    Variable,
)
from core.arithmetic_expressions.evaluation import (
    Path,
    allowed_paths,
    at,
    calculate,
    calculation_paths,
    replaced,
    value,
    worked,
)
from core.arithmetic_expressions.mistakes import Mistake, mistaken_values
from core.arithmetic_expressions.random_expressions import (
    SHAPE_TRIES,
    ExpressionLimits,
    NumberKind,
    numbers_in,
    written_levels,
)
from core.arithmetic_expressions.representation import expression_text, is_grouped, parse
from core.order_of_operations import generator
from core.order_of_operations.data import (
    ALL_HAVE,
    NONE_HAVE,
    TILE_TYPES,
    BothReasons,
    BracketsQuestionData,
    ErrorChoice,
    ErrorReason,
    FindErrorQuestionData,
    FirstChoice,
    FirstOperationQuestionData,
    FirstResultQuestionData,
    HasValueQuestionData,
    NextStepQuestionData,
    NumberAndGroup,
    Order,
    OrderOfOperationsQuestion,
    Pair,
    PairValue,
    ParenthesesQuestionData,
    QuestionType,
    SheetSettings,
    StepBlankQuestionData,
    Then,
    Timing,
    ValueCountQuestionData,
    ValueQuestionData,
    WholeGroup,
)
from core.order_of_operations.generator import (
    generate_order_of_operations_questions,
    tile_answers_limit,
)
from core.order_of_operations.representation import option_pieces, question, solution, tile_answer
from core.question import (
    ALL_OF_THESE,
    NONE_OF_THESE,
    FreeResponse,
    MultipleChoice,
    QuestionData,
)
from core.written_numbers import inline
from tests.data import MINUS, TIMES
from tests.helpers import (
    choose_last,
    marks_right,
    randint_returns,
    randint_returns_low,
    random_always_returns,
    random_returns,
    reverse_shuffle,
    sample_last,
)

DRAWS = 60  # questions of each type in each case
LAST_CHOICE_DRAWS = 20  # each ending in a last choice, where one fits
SETTINGS = [
    SheetSettings(),
    SheetSettings(levels=(0, 1, 2), numbers=(NumberKind.DECIMAL,)),
    SheetSettings(numbers=(NumberKind.FRACTION,)),
    SheetSettings(levels=(0,), largest_number=10, largest_multiplier=2),
]
WHOLE, DECIMAL, FRACTION = NumberKind
NO_QUESTION = "No question of this type fits these settings."


def _options(each: OrderOfOperationsQuestion) -> tuple[list[object], list[object]]:
    """Return a question's lettered choices and its correct ones, or none if it's written."""
    if not isinstance(each.response, MultipleChoice):
        return [], []
    options = list(each.response.options)
    return options, [options[index] for index in sorted(each.response.correct_indexes)]


def _first_pair(expression: Expression) -> Pair:
    """Return the only operation that may be worked first in ``expression``, as a pair."""
    (path,) = allowed_paths(expression)
    return _pair(at(expression, path))


def _indicated(expression: Expression) -> Order:
    """
    Return what the outermost group in ``expression`` indicates: its operation before the one
    beside it. The group is two numbers, or a number and the only other group, of two numbers.
    """
    group, *inner = [part for part in _parts(expression) if is_grouped(part)]
    (parent,) = [
        part
        for part in _parts(expression)
        if isinstance(part, Calculation) and (part.left is group or part.right is group)
    ]
    beside = parent.right if parent.left is group else parent.left
    assert isinstance(group, Calculation) and isinstance(beside, Number)
    first: Pair | NumberAndGroup
    if not inner:
        first = _pair(group)
    elif group.left is inner[0]:
        assert isinstance(group.right, Number)
        first = NumberAndGroup(_pair(inner[0]), group.operation, group.right.value)
    else:
        assert isinstance(group.left, Number) and inner == [group.right]
        first = NumberAndGroup(group.left.value, group.operation, _pair(inner[0]))
    return Order(first, Then(parent.operation, beside.value, result_left=parent.left is group))


def _inner_statement(expression: Expression) -> Order:
    """Return what the group inside ``expression``'s brackets indicates on its own."""
    brackets = _indicated(expression).first
    if isinstance(brackets.left, Pair):
        assert not isinstance(brackets.right, Pair)
        return Order(brackets.left, Then(brackets.operation, brackets.right, result_left=True))
    assert isinstance(brackets.right, Pair)
    return Order(brackets.right, Then(brackets.operation, brackets.left, result_left=False))


def _pair(calculation: Expression) -> Pair:
    """Return ``calculation``, of two numbers, as a pair."""
    assert isinstance(calculation, Calculation)
    assert isinstance(calculation.left, Number) and isinstance(calculation.right, Number)
    return Pair(calculation.left.value, calculation.operation, calculation.right.value)


def _unnamed[Choice](choice: Choice) -> Choice | Order:
    """Return ``choice``, or a statement of an order without its first result named."""
    if isinstance(choice, Order) and isinstance(choice.then, Then):
        return replace(choice, then=replace(choice.then, names_result=False))
    return choice


def _said(each: OrderOfOperationsQuestion) -> list[str]:
    """
    Return what a question's lettered choices say, as written without a first result named: two
    that differ only in that, "before adding 5" and "before adding 5 to the sum", say the same.
    """
    if not isinstance(each.response, MultipleChoice):
        return []
    return [inline(option_pieces(each.data, _unnamed(option))) for option in each.response.options]


def _texts(each: OrderOfOperationsQuestion) -> list[str]:
    """Return a question's lettered choices as written."""
    if not isinstance(each.response, MultipleChoice):
        return []
    return [inline(option_pieces(each.data, option)) for option in each.response.options]


def _parts(expression: Expression) -> list[Expression]:
    """Return every part of ``expression``, itself included."""
    if isinstance(expression, Calculation):
        return [expression, *_parts(expression.left), *_parts(expression.right)]
    return [expression]


def _right(each: OrderOfOperationsQuestion) -> bool:
    """
    Return whether a question's answer is the one its expressions give, and its lettered choices
    are right or wrong as marked.
    """
    data = each.data
    options, correct = _options(each)
    shown = [option for option in options if not isinstance(option, str)]
    match data:
        case ValueQuestionData():
            right = [option for option in options if option == data.answer]
            return data.answer == value(data.expression) and (
                not options or marks_right(correct, right, shown)
            )
        case NextStepQuestionData():
            same = [
                option
                for option in shown
                if isinstance(option, Number | Calculation)
                and value(option) == value(data.expression)
            ]
            lines_right = all(value(line) == value(data.expression) for line in data.answer)
            # select TWO marks both of its steps
            return lines_right and (same == correct or marks_right(correct, same, shown))
        case StepBlankQuestionData():
            part = at(data.step, data.blank)
            return isinstance(part, Number) and (part.value, value(data.step)) == (
                data.answer,
                value(data.expression),
            )
        case HasValueQuestionData():
            having = [each for each in data.expressions if value(each) == data.target]
            if not options:
                chosen = having == [data.answer] if data.has else data.answer not in having
                lacking = len(data.expressions) - len(having)
                return chosen and lacking == (3 if data.has else 1)
            lacking = [each for each in data.expressions if each not in having]
            return (
                (value(data.answer) == data.target) == data.has
                and list(data.expressions) == shown
                and (
                    marks_right(correct, having, shown)
                    if data.has
                    else marks_right(correct, lacking, shown, (NONE_HAVE, ALL_HAVE))
                )
            )
        case ValueCountQuestionData():
            return data.answer == sum(value(each) == data.target for each in data.expressions)
        case FirstOperationQuestionData():
            others = [
                option.pair
                for option in options
                if isinstance(option, FirstChoice) and option != data.answer
            ]
            first = _first_pair(data.expression)
            right = [option for option in shown if option == data.answer]
            return (
                data.answer.pair == first
                and first not in others
                and (not options or marks_right(correct, right, shown))
            )
        case FirstResultQuestionData():
            first = _first_pair(data.expression)
            return (data.pair, data.answer) == (
                first,
                calculate(first.operation, first.left, first.right),
            )
        case ParenthesesQuestionData() | BracketsQuestionData():
            indicated: Order | Timing = _indicated(data.expression)
            if isinstance(data.answer, Timing):
                assert isinstance(indicated.first, Pair)
                indicated = Timing(indicated.first, first=True)
            says = inline(option_pieces(data, indicated))
            right = [
                option for option, said in zip(options, _said(each), strict=True) if said == says
            ]
            return _unnamed(data.answer) == indicated and (
                not options or marks_right(correct, right, shown)
            )
        case FindErrorQuestionData():
            values = [value(line) for line in (data.expression, *data.steps)]
            changed = [step for step in range(1, len(values)) if values[step] != values[step - 1]]
            right = [option for option in shown if option == data.answer]
            return (
                changed[0] == data.answer.step
                and isinstance(data.steps[-1], Number)
                and (not options or marks_right(correct, right, shown))
            )


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("multiple_choice", [False, True])
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_every_question_s_answer_is_right(
    question_type: QuestionType, multiple_choice: bool, settings: SheetSettings
) -> None:
    """
    Every question's answer is the one its expressions give, and its lettered choices are right
    or wrong as marked: one value, step, expression, operation or statement right, or two steps
    for select TWO; in a worked simplification, the first change of value is at its error.
    """
    questions = generate_order_of_operations_questions(
        DRAWS, [question_type], settings, multiple_choice=multiple_choice
    )
    assert [each for each in questions if not _right(each)] == []


@pytest.mark.parametrize(
    ("question_type", "expected"),
    [
        (QuestionType.VALUE, {NONE_OF_THESE}),
        # "All of these" from the other accepted step and the lines after it
        (QuestionType.NEXT_STEP, {ALL_OF_THESE, NONE_OF_THESE}),
        # asking which does NOT, its own words
        (QuestionType.HAS_VALUE, {ALL_OF_THESE, NONE_OF_THESE, ALL_HAVE, NONE_HAVE}),
        (QuestionType.FIRST_OPERATION, {NONE_OF_THESE}),
        (QuestionType.PARENTHESES, {NONE_OF_THESE}),
        (QuestionType.FIND_ERROR, {NONE_OF_THESE}),
    ],
)
def test_last_choices(
    question_type: QuestionType, expected: set[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    With a last choice wherever one fits, in every setting, every question but select TWO ends
    in one of its type's, and every choice is right or wrong as marked: "All of these" beside
    only right ones, "None of these" beside only wrong ones.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)

    broken, lasts = [], set()
    for settings in SETTINGS:
        questions = generate_order_of_operations_questions(
            LAST_CHOICE_DRAWS, [question_type], settings, multiple_choice=True
        )
        for each in questions:
            options, correct = _options(each)
            ends = isinstance(options[-1], str)
            if not _right(each) or ends != (len(correct) == 1):
                broken.append(each)
            if ends:
                lasts.add(options[-1])

    assert (broken, lasts) == ([], expected)


def test_has_a_value_without_more_expressions_never_ends_in_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    When no more expressions with the value are found, a question asking which has it ends in
    "None of these", never "All of these". Here every expression after a question's first with
    the value raises, so only questions asking which has it can be made.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    real = generator.random_expression
    found: list[int] = []

    def first_only(
        limits: ExpressionLimits, target: NumberValue | None = None, tries: int = SHAPE_TRIES
    ) -> Expression:
        if target is None:  # a new question's value
            found.clear()
            return real(limits)
        found.append(1)
        if len(found) > 1:
            raise ValueError("no expression found")
        return real(limits, target, tries)

    monkeypatch.setattr(generator, "random_expression", first_only)

    questions = generate_order_of_operations_questions(
        LAST_CHOICE_DRAWS, [QuestionType.HAS_VALUE], multiple_choice=True
    )

    assert {(each.data.has, _options(each)[0][-1]) for each in questions} == {(True, NONE_OF_THESE)}


@pytest.mark.parametrize(
    ("question_type", "expected"),
    [
        (QuestionType.VALUE, {(4, 1)}),
        # one equivalent expression, or two of five
        (QuestionType.NEXT_STEP, {(4, 1), (5, 2)}),
        (QuestionType.HAS_VALUE, {(4, 1)}),
        (QuestionType.FIRST_OPERATION, {(4, 1)}),
        (QuestionType.PARENTHESES, {(4, 1)}),
        (QuestionType.FIND_ERROR, {(4, 1)}),
    ],
)
def test_lettered_choices(question_type: QuestionType, expected: set[tuple[int, int]]) -> None:
    """Each lettered question has its number of different choices, and of correct ones."""
    questions = generate_order_of_operations_questions(DRAWS, [question_type], multiple_choice=True)
    shapes = set()
    for each in questions:
        options, correct = _options(each)
        shapes.add((len(set(options)), len(correct)))
    assert shapes == expected


@pytest.mark.parametrize(
    ("level", "asks_about_groups"), [(1, ParenthesesQuestionData), (2, BracketsQuestionData)]
)
def test_written_questions_have_no_choices(
    level: int, asks_about_groups: type[QuestionData[object]]
) -> None:
    """
    Without multiple choice, every question is written, each of its type's written form: what the
    groups show asks about the parentheses with one level of grouping, and the brackets with two.
    """
    questions = generate_order_of_operations_questions(
        12, list(QuestionType), SheetSettings(levels=(level,))
    )
    assert Counter(
        (type(each.data), isinstance(each.response, FreeResponse)) for each in questions
    ) == {
        (ValueQuestionData, True): 2,
        (NextStepQuestionData, True): 2,
        (HasValueQuestionData, True): 2,
        (FirstOperationQuestionData, True): 2,
        (asks_about_groups, True): 2,
        (FindErrorQuestionData, True): 2,
    }


@pytest.mark.parametrize(
    ("level", "numbers"),
    [(1, WHOLE), (1, DECIMAL), (1, FRACTION), (2, WHOLE), (2, DECIMAL), (2, FRACTION)],
)
@pytest.mark.parametrize("multiple_choice", [False, True])
def test_the_groups_asked_about_change_the_value(
    multiple_choice: bool, level: int, numbers: NumberKind
) -> None:
    """
    Without the parentheses asked about, or without the brackets, the parentheses inside them
    kept, the expression has a different value.
    """
    settings = SheetSettings(levels=(level,), numbers=(numbers,), implied=False)
    questions = generate_order_of_operations_questions(
        DRAWS, [QuestionType.PARENTHESES], settings, multiple_choice=multiple_choice
    )
    same = []
    for each in questions:
        assert isinstance(each.data, ParenthesesQuestionData | BracketsQuestionData)
        text = expression_text(each.data.expression)
        for symbol in "()" if level == 1 else "[]":
            text = text.replace(symbol, "")
        if value(parse(text)) == value(each.data.expression):
            same.append(text)
    assert same == []


@pytest.mark.parametrize("settings", SETTINGS)
def test_statements_differ_in_length_from_the_answer(settings: SheetSettings) -> None:
    """
    No two statements of an order say the same, and none is the length of the answer, so the
    answer has a rank among them. In words, the answer about the brackets, which names three
    numbers, is never the shortest.
    """
    questions = generate_order_of_operations_questions(
        DRAWS, [QuestionType.PARENTHESES], settings, multiple_choice=True
    )
    broken = []
    for each in questions:
        data, texts = each.data, _texts(each)
        assert isinstance(data, ParenthesesQuestionData | BracketsQuestionData)
        if NONE_OF_THESE in texts or isinstance(data.answer, Timing):
            continue
        assert isinstance(each.response, MultipleChoice)
        (right,) = each.response.correct_indexes
        others = [len(text) for index, text in enumerate(texts) if index != right]
        in_words = isinstance(data, BracketsQuestionData) and not data.symbols
        if (
            len(set(_said(each))) < 4
            or len(texts[right]) in others
            or (in_words and len(texts[right]) < min(others))
        ):
            broken.append(texts)
    assert broken == []


def _script_group_question(
    monkeypatch: pytest.MonkeyPatch,
    text: str,
    symbols: bool,
    shared: bool,
    regroups: bool,
    last: bool | None,
    shorter: int,
) -> None:
    """
    Make one lettered question about the parentheses or brackets from the expression ``text``:

    - ``random_expression`` returns ``text``, and one try is made
    - ``random.random`` puts it in symbols with ``symbols``, else in words
    - a wrong choice has the answer's second operation with ``shared``, and has the parentheses
      around the wrong two numbers with ``regroups``
    - "None of these" is the last choice if ``last`` isn't ``None``, right if it's ``True``
    - ``random.randint`` returns the error's step, not used here, and ``shorter``, how many wrong
      choices are shorter than the answer
    - ``random.choice`` and ``random.sample`` return the last items, and ``random.shuffle``
      reverses, so the answer is the last statement
    """
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse(text))
    monkeypatch.setattr(generator, "RARE_TRIES", 1)
    random_always_returns(monkeypatch, 0.0 if symbols else 0.9)
    monkeypatch.setattr(generator, "SHARED_SECOND_SHARE", 1.0 if shared else 0.0)
    monkeypatch.setattr(generator, "REGROUPED_SHARE", 1.0 if regroups else 0.0)
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0 if last is None else 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", 1.0 if last else 0.0)
    randint_returns(monkeypatch, [1, shorter])
    choose_last(monkeypatch)
    sample_last(monkeypatch)
    reverse_shuffle(monkeypatch)


@pytest.mark.parametrize(
    ("text", "numbers", "symbols", "regroups", "last", "shorter", "options", "right"),
    [
        # what the parentheses indicate, the parentheses around the wrong two numbers, the
        # brackets ignored, and the answer
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            False,
            True,
            None,
            1,
            [
                "Add 6 and 3 before subtracting the sum from 45",
                "Add 3 to the difference of 45 and 6 before multiplying the result by 27",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "Subtract the sum of 6 and 3 from 45 before multiplying by 27",
            ],
            3,
        ),
        # beside a right "None of these", only the brackets' number multiplied, not what the
        # parentheses indicate
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            False,
            True,
            True,
            1,
            [
                "Multiply 45 by 27 before subtracting the sum of 6 and 3",
                "Add 3 to the difference of 45 and 6 before multiplying the result by 27",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "None of these",
            ],
            3,
        ),
        # beside a wrong one, what the parentheses indicate may stay, and the brackets ignored
        # always does
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            False,
            True,
            False,
            1,
            [
                "Add 6 and 3 before subtracting the sum from 45",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "Subtract the sum of 6 and 3 from 45 before multiplying by 27",
                "None of these",
            ],
            2,
        ),
        # the parentheses ignored
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            False,
            False,
            None,
            2,
            [
                "Add 6 and 3 before subtracting the sum from 45",
                "Subtract 6 from 45 before adding 3 to the difference",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "Subtract the sum of 6 and 3 from 45 before multiplying by 27",
            ],
            3,
        ),
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            False,
            False,
            True,
            1,
            [
                "Subtract 6 from 45 before adding 3 to the difference",
                "Multiply 45 by 27 before subtracting the sum of 6 and 3 from the product",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "None of these",
            ],
            3,
        ),
        # in symbols, the answer the second shortest, then naming its first result, the third
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            True,
            False,
            None,
            1,
            [
                "The brackets indicate that 6 + 3 should be solved before subtracting the sum "
                "from 45.",
                f"The brackets indicate that 45 {MINUS} 6 should be solved before adding 3.",
                f"The brackets indicate that (6 + 3) {TIMES} 27 should be solved before "
                "subtracting the result from 45.",
                f"The brackets indicate that 45 {MINUS} (6 + 3) should be solved before "
                "multiplying by 27.",
            ],
            3,
        ),
        (
            "[45 - (6 + 3)] * 27",
            WHOLE,
            True,
            False,
            None,
            2,
            [
                "The brackets indicate that 6 + 3 should be solved before subtracting the sum "
                "from 45.",
                f"The brackets indicate that 45 {MINUS} 6 should be solved before adding 3 to the "
                "difference.",
                f"The brackets indicate that (6 + 3) {TIMES} 27 should be solved before "
                "subtracting the result from 45.",
                f"The brackets indicate that 45 {MINUS} (6 + 3) should be solved before "
                "multiplying the result by 27.",
            ],
            3,
        ),
        # brackets after the number beside them, their parentheses first
        (
            "5 * [(20 - 6) + 2]",
            WHOLE,
            False,
            True,
            None,
            2,
            [
                "Subtract 6 from 20 before adding 2 to the difference",
                "Subtract the sum of 6 and 2 from 20 before multiplying 5 by the result",
                "Multiply 5 by the difference of 20 and 6 before adding 2",
                "Add 2 to the difference of 20 and 6 before multiplying by 5",
            ],
            3,
        ),
        (
            "5 * [(20 - 6) + 2]",
            WHOLE,
            False,
            True,
            None,
            3,
            [
                "Subtract 6 from 20 before adding 2 to the difference",
                "Subtract the sum of 6 and 2 from 20 before multiplying by 5",
                "Multiply 5 by the difference of 20 and 6 before adding 2",
                "Add 2 to the difference of 20 and 6 before multiplying 5 by the result",
            ],
            3,
        ),
        # a division by the brackets, which always names the result
        (
            "60 ÷ [(2 * 5) - 4]",
            WHOLE,
            False,
            True,
            None,
            2,
            [
                "Multiply 2 by 5 before subtracting 4 from the product",
                "Multiply 2 by the difference of 5 and 4 before dividing 60 by the result",
                "Divide 60 by the product of 2 and 5 before subtracting 4",
                "Subtract 4 from the product of 2 and 5 before dividing 60 by the result",
            ],
            3,
        ),
        # an operation outside the brackets first
        (
            "[45 - (6 + 3)] * 27 + 8",
            WHOLE,
            False,
            False,
            None,
            2,
            [
                "Add 27 and 8 before subtracting the sum of 6 and 3 from 45",
                "Add 6 and 3 before subtracting the sum from 45",
                "Multiply the sum of 6 and 3 by 27 before subtracting the result from 45",
                "Subtract the sum of 6 and 3 from 45 before multiplying by 27",
            ],
            3,
        ),
        # two products, so the first is "the result"
        (
            "[45 - (6 * 3)] * 27",
            WHOLE,
            False,
            False,
            None,
            1,
            [
                "Multiply 6 by 3 before subtracting the product from 45",
                "Multiply 45 by 27 before subtracting the product of 6 and 3 from the result",
                "Multiply the product of 6 and 3 by 27 before subtracting the result from 45",
                "Subtract the product of 6 and 3 from 45 before multiplying by 27",
            ],
            3,
        ),
        # not "3 + 4 should be solved before adding 2", which comes to the same value
        (
            "[3 + (4 + 2)] * 5",
            WHOLE,
            True,
            False,
            None,
            2,
            [
                "The brackets indicate that 4 + 2 should be solved before adding 3 to the sum.",
                f"The brackets indicate that 3 {TIMES} 5 should be solved before adding the sum "
                "of 4 and 2 to the product.",
                f"The brackets indicate that (4 + 2) {TIMES} 5 should be solved before adding 3 "
                "to the result.",
                "The brackets indicate that 3 + (4 + 2) should be solved before multiplying the "
                "result by 5.",
            ],
            3,
        ),
        # 1.5 ÷ 2 = 0.75, two decimal places
        (
            "[7.5 - (1.2 + 0.3)] ÷ 2",
            DECIMAL,
            False,
            True,
            None,
            1,
            [
                "Add 1.2 and 0.3 before subtracting the sum from 7.5",
                "Add 0.3 to the difference of 7.5 and 1.2 before dividing the result by 2",
                "Divide the sum of 1.2 and 0.3 by 2 before subtracting the result from 7.5",
                "Subtract the sum of 1.2 and 0.3 from 7.5 before dividing by 2",
            ],
            3,
        ),
        # where all there is to offer is what the parentheses indicate, with no last choice
        (
            "30 ÷ [11 - (3 * 2)]",
            WHOLE,
            False,
            True,
            None,
            1,
            [
                "Multiply 3 by 2 before subtracting the product from 11",
                "Multiply the difference of 11 and 3 by 2 before dividing 30 by the result",
                "Divide 30 by the product of 3 and 2 before subtracting the result from 11",
                "Subtract the product of 3 and 2 from 11 before dividing 30 by the result",
            ],
            3,
        ),
    ],
)
def test_choices_about_the_brackets(
    text: str,
    numbers: NumberKind,
    symbols: bool,
    regroups: bool,
    last: bool | None,
    shorter: int,
    options: list[str],
    right: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The lettered choices about an expression's brackets, as written, and the index of the right
    one, with ``shorter`` of the wrong ones shorter than the answer: always the brackets ignored,
    and with ``regroups`` the parentheses around the wrong two numbers. The draws are scripted
    by ``_script_group_question``.
    """
    _script_group_question(monkeypatch, text, symbols, False, regroups, last, shorter)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.PARENTHESES],
        SheetSettings(levels=(2,), numbers=(numbers,)),
        multiple_choice=True,
    )
    assert isinstance(made.response, MultipleChoice)
    assert (_texts(made), made.response.correct_indexes) == (options, {right})


@pytest.mark.parametrize(
    ("text", "numbers", "symbols", "shared", "shorter", "options"),
    [
        (
            "10 ÷ 5 + 4(72 - 6)",
            WHOLE,
            False,
            True,
            0,
            [
                "Add 5 and 4 before multiplying the sum by 72",
                "Divide 10 by 5 before subtracting 6 from 72",
                "Divide 10 by 5 before adding 4 to the quotient",
                "Subtract 6 from 72 before multiplying by 4",
            ],
        ),
        (
            "10 ÷ 5 + 4(72 - 6)",
            WHOLE,
            False,
            True,
            2,
            [
                "Add 5 and 4 before subtracting 6 from 72",
                "Add 5 and 4 before multiplying by 72",
                "Divide 10 by 5 before subtracting 6 from 72",
                "Subtract 6 from 72 before multiplying by 4",
            ],
        ),
        (
            "10 ÷ 5 + 4(72 - 6)",
            WHOLE,
            False,
            False,
            2,
            [
                "Add 5 and 4 before subtracting 6 from 72",
                "Divide 10 by 5 before subtracting 6 from 72",
                "Divide 10 by 5 before adding 4",
                "Subtract 6 from 72 before multiplying by 4",
            ],
        ),
        # the longest, naming its first result
        (
            "10 ÷ 5 + 4(72 - 6)",
            WHOLE,
            False,
            False,
            3,
            [
                "Add 5 and 4 before subtracting 6 from 72",
                "Divide 10 by 5 before subtracting 6 from 72",
                "Divide 10 by 5 before adding 4 to the quotient",
                "Subtract 6 from 72 before multiplying 4 by the difference",
            ],
        ),
        # not both "Divide 20 by 5 before adding 20", with the 20 beside it, and "...adding 20 to
        # the quotient", with the other 20
        (
            "20 ÷ 5 + (20 + 20) ÷ 5",
            WHOLE,
            False,
            False,
            3,
            [
                "Divide 20 by 5 before adding 20 and 20",
                "Divide 20 by 5 before adding 20",
                "Add 5 and 20 before adding 20 to the sum",
                "Add 20 and 20 before dividing the sum by 5",
            ],
        ),
        # nor "Add 5 and 6 before adding 5 and 6"
        (
            "(5 + 6) * 2 * 5 + 6",
            WHOLE,
            False,
            False,
            1,
            [
                "Multiply 2 by 5 before adding 5 and 6",
                "Multiply 2 by 5 before adding 6 to the product",
                "Multiply 6 by 2 before adding 5 to the product",
                "Add 5 and 6 before multiplying the sum by 2",
            ],
        ),
        # 6 ÷ 1.6 = 3.75, two decimal places
        (
            "5 + 6 ÷ (1.6 + 1.4)",
            DECIMAL,
            False,
            True,
            3,
            [
                "Add 5 and 6 before adding 1.6 and 1.4",
                "Add 5 and 6 before dividing the sum by 1.6",
                "Divide 6 by 1.6 before adding 1.4",
                "Add 1.6 and 1.4 before dividing 6 by the sum",
            ],
        ),
        # which statement is true, another pair first and last
        (
            "10 ÷ 5 + 4(72 - 6)",
            WHOLE,
            True,
            False,
            1,
            [
                "The parentheses indicate that 10 ÷ 5 should be solved first.",
                "The parentheses indicate that 5 + 4 should be solved last.",
                "The parentheses indicate that 5 + 4 should be solved first.",
                f"The parentheses indicate that 72 {MINUS} 6 should be solved first.",
            ],
        ),
        # 9 ÷ 1.6 has more than two decimal places, so 5 + 9 is the only other pair
        (
            "5 + 9 ÷ (1.6 + 1.4)",
            DECIMAL,
            True,
            False,
            1,
            [
                "The parentheses indicate that 1.6 + 1.4 should be solved last.",
                "The parentheses indicate that 5 + 9 should be solved last.",
                "The parentheses indicate that 5 + 9 should be solved first.",
                "The parentheses indicate that 1.6 + 1.4 should be solved first.",
            ],
        ),
    ],
)
def test_choices_about_the_parentheses(
    text: str,
    numbers: NumberKind,
    symbols: bool,
    shared: bool,
    shorter: int,
    options: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The lettered choices about an expression's parentheses, as written, the right one last, with
    ``shorter`` of the wrong ones shorter than it. With ``shared``, one has its second operation,
    and otherwise none does. The draws are scripted by ``_script_group_question``.
    """
    _script_group_question(monkeypatch, text, symbols, shared, False, None, shorter)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.PARENTHESES],
        SheetSettings(levels=(1,), numbers=(numbers,)),
        multiple_choice=True,
    )
    assert isinstance(made.response, MultipleChoice)
    assert (_texts(made), made.response.correct_indexes) == (options, {3})


@pytest.mark.parametrize("shorter", [1, 2, 3])
@pytest.mark.parametrize(
    ("text", "level", "numbers", "symbols", "regroups", "last"),
    [
        # the brackets ignored: 9 ÷ 2 has a remainder, 5 - 7 is below 0, and 1.5 ÷ 8 has more
        # than two decimal places
        ("[45 - (6 + 3)] ÷ 2", 2, WHOLE, False, True, None),
        ("5 - [10 - (4 + 3)]", 2, WHOLE, False, True, None),
        ("[9.5 - (1.2 + 0.3)] ÷ 8", 2, DECIMAL, False, True, None),
        # the parentheses around the wrong two numbers: the same value, (3 + 4) + 2, 10 - 12
        # below 0, 12 ÷ (3 - 3), and 12 ÷ (3 + 5) with a remainder
        ("[3 + (4 + 2)] * 5", 2, WHOLE, False, True, None),
        ("[10 - (12 - 4)] * 3", 2, WHOLE, False, True, None),
        ("[(12 ÷ 3) - 3] * 5", 2, WHOLE, False, True, None),
        ("4 * [(12 ÷ 3) + 5]", 2, WHOLE, False, True, None),
        # the brackets ignored reads as the answer does
        ("28 ÷ [28 ÷ (20 ÷ 5)]", 2, WHOLE, False, False, None),
        # beside a right "None of these", all that's left to offer is true of the parentheses,
        # as 30 ÷ 11 has a remainder
        ("30 ÷ [11 - (3 * 2)]", 2, WHOLE, False, True, True),
        # 9 ÷ 1.6 has more than two decimal places, which leaves two wrong choices
        ("5 + 9 ÷ (1.6 + 1.4)", 1, DECIMAL, False, False, None),
        # the last 5 + 6 "before multiplying by 2" is as right as the answer, and nothing else
        # shares its second operation
        ("(5 + 6) * 2 * 5 + 6", 1, WHOLE, False, False, None),
        # no other pair of numbers can be worked: 9 ÷ 5 has a remainder, and 2 - 3 is below 0
        ("9 ÷ (5 - 2) - 3", 1, WHOLE, True, False, None),
    ],
)
def test_expressions_without_the_choices_make_no_question(
    text: str,
    level: int,
    numbers: NumberKind,
    symbols: bool,
    regroups: bool,
    last: bool | None,
    shorter: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    An expression without three wrong choices a student could work out, each meaning something
    else, makes no lettered question, however many of them should be shorter than the answer.
    The draws are scripted by ``_script_group_question``.
    """
    shared = level == 1
    _script_group_question(monkeypatch, text, symbols, shared, regroups, last, shorter)
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(
            1,
            [QuestionType.PARENTHESES],
            SheetSettings(levels=(level,), numbers=(numbers,)),
            multiple_choice=True,
        )
    assert str(refused.value) == NO_QUESTION


@pytest.mark.parametrize(
    ("level", "text"),
    [
        # brackets around two groups, or around a group of three numbers
        (2, "6[(1 * 2) + (4 * 2)]"),
        (2, "[45 - (6 + 3 + 1)] * 27"),
        # two groups side by side, or a multiplication beside the brackets or inside them
        (2, "(45 - 6) * (2 + 1)"),
        (2, "4 * 3 ÷ [9 - (2 + 1)]"),
        (2, "[45 - 2 * (6 + 3)] * 27"),
        # no group inside
        (2, "(45 - 6) * 27"),
        # the same value without the brackets, though not without the parentheses
        (2, "[24 ÷ (4 * 3)] + 30"),
        # the same value without the parentheses
        (1, "30 + (4 * 3) - 6"),
    ],
)
def test_expressions_whose_groups_cannot_be_asked_about_make_no_question(
    level: int, text: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    An expression whose groups aren't of the shape asked about, or don't change its value, makes
    no question, here a written one, with ``random_expression`` returning only ``text``.
    """
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse(text))
    settings = SheetSettings(levels=(level,), numbers=(WHOLE,))
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(1, [QuestionType.PARENTHESES], settings)
    assert str(refused.value) == NO_QUESTION


@pytest.mark.parametrize(
    "settings",
    [
        SheetSettings(levels=(2,)),
        SheetSettings(levels=(2,), numbers=(DECIMAL,)),
        SheetSettings(levels=(2,), numbers=(FRACTION,)),
        SheetSettings(levels=(2,), largest_number=10, largest_multiplier=2, implied=False),
    ],
)
def test_a_right_none_of_these_is_never_beside_what_the_parentheses_indicate(
    settings: SheetSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    When "None of these" is right about the brackets, as it is here in every question, no choice
    says what the parentheses inside them indicate, which is true of the parentheses.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 1.0)
    monkeypatch.setattr("core.question.EVERY_RIGHT_SHARE", 1.0)
    questions = generate_order_of_operations_questions(
        DRAWS, [QuestionType.PARENTHESES], settings, multiple_choice=True
    )
    broken = []
    for each in questions:
        assert isinstance(each.data, BracketsQuestionData)
        options, correct = _options(each)
        true_inside = _inner_statement(each.data.expression)
        if correct != [NONE_OF_THESE] or true_inside in map(_unnamed, options):
            broken.append(_texts(each))
    assert broken == []


def test_a_right_none_of_these_stays_right_when_an_expression_is_drawn_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Whether "None of these" is right is drawn once for a question about the brackets, not again
    for each expression, so it's no rarer for being harder to ask: 30 ÷ [11 - (3 x 2)] can't, and
    the next expression drawn does.

    - ``random_expression`` returns the two in turn
    - ``random.random`` returns only one question's draws: in words, whether the parentheses
      question's choices share an operation, not used here, the parentheses around the wrong two
      numbers, a last choice, and that it's right
    """
    drawn = iter(["30 ÷ [11 - (3 * 2)]", "[45 - (6 + 3)] * 27"])
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse(next(drawn)))
    random_returns(monkeypatch, [0.9, 0.9, 0.0, 0.0, 0.0])
    randint_returns(monkeypatch, [1, 1])

    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.PARENTHESES],
        SheetSettings(levels=(2,), numbers=(WHOLE,)),
        multiple_choice=True,
    )

    assert isinstance(made.data, BracketsQuestionData)
    assert (expression_text(made.data.expression), _options(made)[1]) == (
        f"[45 {MINUS} (6 + 3)] {TIMES} 27",
        [NONE_OF_THESE],
    )


@pytest.mark.parametrize(
    ("symbols", "drawn", "expected"),
    [
        (GroupSymbols.BRACKETS, 0.9, "What do the brackets tell you to do in this expression?"),
        (
            GroupSymbols.PARENTHESES,
            0.0,
            "What do the outer parentheses tell you to do in this expression?",
        ),
        (GroupSymbols.MIXED, 0.0, "What do the brackets tell you to do in this expression?"),
        (
            GroupSymbols.MIXED,
            0.9,
            "What do the outer parentheses tell you to do in this expression?",
        ),
    ],
)
def test_the_question_names_the_symbols_the_settings_write(
    symbols: GroupSymbols, drawn: float, expected: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    With two levels of grouping, the question asks about the brackets, or the outer parentheses
    where the settings write those instead, half the time with both. ``random_expression``
    returns one expression, and ``random.random`` ``drawn``.
    """
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse("[45 - (6 + 3)] * 27"))
    random_always_returns(monkeypatch, drawn)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.PARENTHESES],
        SheetSettings(levels=(2,), numbers=(WHOLE,), symbols=symbols),
    )
    assert question(made.data, choices=False) == expected


def test_a_simplification_misread_as_dividing_by_0_makes_no_question(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A worked simplification that can't be worked with a multiplication without its sign misread,
    left to right, makes no question: 30 ÷ [8 - 12 ÷ 3(1 + 1)] is 5, but misread, 30 ÷ [8 - 8].

    - ``random_expression`` returns that expression
    - ``random.choice`` returns the last item, so there are four steps, and ``random.randint``
      the first of them for the error
    """
    monkeypatch.setattr(
        generator, "random_expression", lambda limits: parse("30 ÷ [8 - 12 ÷ 3(1 + 1)]")
    )
    choose_last(monkeypatch)
    randint_returns_low(monkeypatch)
    settings = SheetSettings(levels=(2,), numbers=(WHOLE,))
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(1, [QuestionType.FIND_ERROR], settings)
    assert str(refused.value) == NO_QUESTION


@pytest.mark.parametrize("total", [3, 4])
def test_a_simplification_finished_before_its_error_makes_no_question(
    total: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A worked simplification that comes to a number before the step to hold the error, the last,
    makes no question: (2 + 3) x (4 + 5) - 6 goes to 5 x 9 - 6, then 39.

    - ``random_expression`` returns that expression
    - there are ``total`` steps, and ``random.randint`` returns the last for the error
    - a step works every operation that may be worked next, and finishes a line of two
    """
    monkeypatch.setattr(
        generator, "random_expression", lambda limits: parse("(2 + 3) * (4 + 5) - 6")
    )
    monkeypatch.setattr(generator, "STEP_COUNTS", (total,))
    randint_returns(monkeypatch, [total, 1])
    monkeypatch.setattr(generator, "TOGETHER_SHARE", 1.0)
    monkeypatch.setattr(generator, "FINISH_SHARE", 1.0)
    settings = SheetSettings(levels=(1,), numbers=(WHOLE,))
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(1, [QuestionType.FIND_ERROR], settings)
    assert str(refused.value) == NO_QUESTION


def _script_find_error(
    monkeypatch: pytest.MonkeyPatch, texts: list[str], total: int, error: int
) -> None:
    """
    Script a worked simplification in ``total`` steps, ``error`` the wrong one.

    - ``random_expression`` returns ``texts`` in turn, one a try
    - ``random.randint`` returns the error's step, then a number another type uses
    - ``random.choice`` returns the last item, so the last mistake, and the last reason offered
    - each right step works one operation
    """
    drawn = iter(texts)
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse(next(drawn)))
    monkeypatch.setattr(generator, "RARE_TRIES", len(texts))
    monkeypatch.setattr(generator, "STEP_COUNTS", (total,))
    randint_returns(monkeypatch, [error, 1])
    choose_last(monkeypatch)
    monkeypatch.setattr(generator, "FINISH_SHARE", 0.0)
    monkeypatch.setattr(generator, "TOGETHER_SHARE", 0.0)


def _script_mistake(monkeypatch: pytest.MonkeyPatch, mistake: Mistake, wrong: str) -> None:
    """
    Script the wrong step as ``wrong``, or for a last step, its value, written with ``mistake``.

    - ``mistake`` is the only one, among the order mistakes or the slips
    - ``mistaken_steps`` returns ``wrong``, and ``mistaken_values`` its value
    """
    line = parse(wrong)
    is_slip = mistake is Mistake.DECIMAL_PARTS_LEFT_OUT
    monkeypatch.setattr(generator, "ORDER_MISTAKES", () if is_slip else (mistake,))
    monkeypatch.setattr(generator, "SLIPS", (mistake,) if is_slip else ())
    monkeypatch.setattr(generator, "mistaken_steps", lambda before, by: (line,))
    monkeypatch.setattr(generator, "mistaken_values", lambda before, by: (value(line),))


@pytest.mark.parametrize(
    ("text", "symbols", "total", "error", "expected"),
    [
        # a group multiplied: 180 ÷ (2 x 2) + 7, with a group inside it, in brackets or not
        (
            "5[36 ÷ (2 * 2) + 7]",
            GroupSymbols.BRACKETS,
            4,
            1,
            "Step 1, because the whole expression in the brackets needs to be multiplied by 5. "
            f"Step 1 should be 5 {TIMES} 36 ÷ 4 + 5 {TIMES} 7, or 5[36 ÷ 4 + 7].",
        ),
        (
            "5[36 ÷ (2 * 2) + 7]",
            GroupSymbols.PARENTHESES,
            4,
            1,
            "Step 1, because the whole expression in the outer parentheses needs to be multiplied "
            f"by 5. Step 1 should be 5 {TIMES} 36 ÷ 4 + 5 {TIMES} 7, or 5(36 ÷ 4 + 7).",
        ),
        # the group inside, divided by: [9 + 5 + 2] ÷ 2
        (
            "[36 ÷ (4 + 5) + 2] ÷ 2",
            GroupSymbols.PARENTHESES,
            4,
            1,
            "Step 1, because 36 needs to be divided by the whole expression in the inner "
            "parentheses. Step 1 should be (36 ÷ 9 + 2) ÷ 2.",
        ),
        # 28 + 84 - 4; its terms multiplied would need symbols if 28 were taken from
        (
            "28 + 7 * (12 - 4)",
            GroupSymbols.BRACKETS,
            3,
            1,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 7. "
            f"Step 1 should be 28 + 7 {TIMES} 8.",
        ),
        # divided: 12 + 2 + 1; the only group, so neither outer nor inner
        (
            "(12 + 8) ÷ 4 + 1",
            GroupSymbols.PARENTHESES,
            3,
            1,
            "Step 1, because the whole expression in the parentheses needs to be divided by 4. "
            "Step 1 should be 3 + 8 ÷ 4 + 1, or 20 ÷ 4 + 1.",
        ),
        # taken from a number: 30 - 9 + 6 + 8
        (
            "30 - (9 + 6) + 4 * 2",
            GroupSymbols.BRACKETS,
            4,
            1,
            "Step 1, because the whole expression in the parentheses needs to be subtracted from "
            f"30. Step 1 should be 30 {MINUS} 15 + 4 {TIMES} 2.",
        ),
        # beside another group, named in words: 15 ÷ 3 + 2
        (
            "(9 + 6) ÷ (3 + 2)",
            GroupSymbols.BRACKETS,
            3,
            1,
            "Step 1, because the sum of 9 and 6 needs to be divided by the whole expression in "
            "the parentheses. Step 1 should be (9 + 6) ÷ 5.",
        ),
        # no group: 7 x 6 - 5, then the first x of a row, 7 x 6 ÷ 2
        (
            "3 + 4 * 6 - 5",
            GroupSymbols.BRACKETS,
            3,
            1,
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3. Step 1 should be "
            f"3 + 24 {MINUS} 5.",
        ),
        (
            "3 + 4 * 6 ÷ 2",
            GroupSymbols.BRACKETS,
            3,
            1,
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3. Step 1 should be "
            "3 + 24 ÷ 2.",
        ),
        # a x on a group, kept whole: 35 x (3 x 4)
        (
            "28 + 7 * (3 * 4)",
            GroupSymbols.BRACKETS,
            3,
            1,
            f"Step 1, because 7 {TIMES} (3 {TIMES} 4) should be simplified before adding 28. "
            f"Step 1 should be 28 + 7 {TIMES} 12.",
        ),
        # the x left out, as in the line: 24(49 - 41)
        (
            "27 - 3(49 - 41)",
            GroupSymbols.BRACKETS,
            3,
            1,
            f"Step 1, because 3(49 {MINUS} 41) should be simplified before subtracting the result "
            f"from 27. Step 1 should be 27 {MINUS} 3(8).",
        ),
        # the last step, from 3 + 12 x 2 to 30
        (
            "3 + 4 * (5 - 2) * 2",
            GroupSymbols.BRACKETS,
            3,
            3,
            f"Step 3, because 12 {TIMES} 2 should be simplified before adding 3. Step 3 should be "
            "27.",
        ),
    ],
)
def test_the_reason_is_the_part_the_step_broke_up(
    text: str,
    symbols: GroupSymbols,
    total: int,
    error: int,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The answer key names the group that should have been worked with as a whole, or the x or ÷
    that should have come first, then the step's right versions. Scripted by
    ``_script_find_error``.
    """
    _script_find_error(monkeypatch, [text], total, error)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.FIND_ERROR],
        SheetSettings(numbers=(WHOLE,), largest_number=200, largest_multiplier=50, symbols=symbols),
    )
    assert solution(made.data) == expected


@pytest.mark.parametrize(
    ("text", "numbers", "symbols", "mistake", "wrong", "total", "expected"),
    [
        # one group, and what's done with its product too: 900 - (42 + 6)
        (
            "900 - 2(21 + 3)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "900 - 42 + 3",
            3,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2 "
            f"and subtracted from 900. Step 1 should be 900 {MINUS} 2(24).",
        ),
        # the same thing done twice, and three times
        (
            "(5.9 + 0.6) * 14 * 8",
            DECIMAL,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "5.9 + 8.4 * 8",
            3,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 14 "
            f"and by 8. Step 1 should be 6.5 {TIMES} 14 {TIMES} 8.",
        ),
        (
            "(1 + 4) * 19 * 3 * 8",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "19 + 4 * 3 * 8",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 19, "
            f"by 3, and by 8. Step 1 should be 5 {TIMES} 19 {TIMES} 3 {TIMES} 8.",
        ),
        # by 3 without its sign, and by 5: a product comes to the same in any order, so the order
        # isn't an error though the 5 is multiplied first, 5 x 8 - 6 x 3
        (
            "5 * (8 - 6)3",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "40 - 6 * 3",
            3,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 3 "
            f"and by 5. Step 1 should be 5 {TIMES} 2(3).",
        ),
        # three different things
        (
            "38 - 7 * (4 + 6) ÷ 2",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "38 - 28 + 6 ÷ 2",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 7, "
            f"divided by 2, and subtracted from 38. Step 1 should be 38 {MINUS} 7 {TIMES} 10 ÷ 2.",
        ),
        # a number divided by the group's product, and by the group, then multiplied
        (
            "48 ÷ 2(4 + 2) + 1",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "48 ÷ 8 + 2 + 1",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2, "
            "and 48 needs to be divided by the result. Step 1 should be 48 ÷ 2(6) + 1.",
        ),
        (
            "36 ÷ (4 + 5) * 2",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "9 + 5 * 2",
            3,
            "Step 1, because 36 needs to be divided by the whole expression in the parentheses "
            f"and then multiplied by 2. Step 1 should be 36 ÷ 9 {TIMES} 2.",
        ),
        (
            "50 - 36 ÷ (4 + 5) * 2",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "50 - 9 + 5 * 2",
            4,
            "Step 1, because 36 needs to be divided by the whole expression in the parentheses, "
            f"then multiplied by 2, and then subtracted from 50. Step 1 should be 50 {MINUS} 36 ÷ "
            f"9 {TIMES} 2.",
        ),
        (
            "48 ÷ 2(4 + 2) * 5",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "48 ÷ 8 + 2 * 5",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2, "
            "and 48 needs to be divided by the result and then multiplied by 5. Step 1 should be "
            f"48 ÷ 2(6) {TIMES} 5.",
        ),
        # what's before the product added too early, so the order is an error of its own
        (
            "28 + 7 * (12 - 4)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "35 * 12 - 4",
            3,
            f"Step 1, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28, and "
            "the whole expression in the parentheses needs to be multiplied by 7. Step 1 should be "
            f"28 + 7 {TIMES} 8.",
        ),
        (
            "28 + 7 * (12 - 4) ÷ 2",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "35 * 12 - 4 ÷ 2",
            4,
            f"Step 1, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28, and "
            "the whole expression in the parentheses needs to be multiplied by 7 and divided by 2. "
            f"Step 1 should be 28 + 7 {TIMES} 8 ÷ 2.",
        ),
        # the group and an order inside it, with the group's two right versions
        (
            "(2 + 5 * 3 + 6) * 4",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "7 * 3 + 6 * 4",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 4, "
            f"and 5 {TIMES} 3 should be simplified before adding 2. Step 1 should be "
            f"8 + 5 {TIMES} 3 {TIMES} 4 + 6 {TIMES} 4, or (2 + 15 + 6) {TIMES} 4.",
        ),
        # two groups in the same symbols, each named by what's in it: 25 - 10 x 2 + 7
        (
            "(25 - 10)(2 + 7)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "12",
            1,
            f"Step 1, because the whole expression 25 {MINUS} 10 needs to be multiplied by the sum "
            "of 2 and 7, and the whole expression 2 + 7 needs to be multiplied by the difference "
            "of 25 and 10. Step 1 should be 135.",
        ),
        # where that says the same of both, only one reason
        (
            "(1 + 2)(1 + 2)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "5",
            1,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by the "
            "sum of 1 and 2. Step 1 should be 9.",
        ),
        # two groups in different symbols, or one inside the other: 100 - 4 - 3 - 2
        (
            "100 - [4 - (3 - 2)]",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "91",
            1,
            "Step 1, because the whole expression in the brackets needs to be subtracted from 100, "
            "and the whole expression in the parentheses needs to be subtracted from 4. Step 1 "
            "should be 97.",
        ),
        (
            "100 - [4 - (3 - 2)]",
            WHOLE,
            GroupSymbols.PARENTHESES,
            Mistake.GROUPS_IGNORED,
            "91",
            1,
            "Step 1, because the whole expression in the outer parentheses needs to be subtracted "
            "from 100, and the whole expression in the inner parentheses needs to be subtracted "
            "from 4. Step 1 should be 97.",
        ),
        # the 14s cancel, so the wrong step has the value of one error, but makes two
        (
            "47.1[31 - (14 + 14)]",
            DECIMAL,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "1460.1 - 14 + 14",
            3,
            "Step 1, because the whole expression in the brackets needs to be multiplied by 47.1, "
            "and the whole expression in the parentheses needs to be subtracted from 31. Step 1 "
            f"should be 47.1[31 {MINUS} 28].",
        ),
        # a slip: its pair is worked, first in the line or not
        (
            "(5 + 1.2) * 2 + 3",
            DECIMAL,
            GroupSymbols.BRACKETS,
            Mistake.DECIMAL_PARTS_LEFT_OUT,
            "6 * 2 + 3",
            3,
            f"Step 1, because 5 + 1.2 = 6.2. Step 1 should be 6.2 {TIMES} 2 + 3.",
        ),
        (
            "(37 + 17.5) - (16.8 + 2.2)",
            DECIMAL,
            GroupSymbols.BRACKETS,
            Mistake.DECIMAL_PARTS_LEFT_OUT,
            "(37 + 17.5) - 18",
            3,
            f"Step 1, because 16.8 + 2.2 = 19. Step 1 should be (37 + 17.5) {MINUS} 19.",
        ),
        # an order: the operation named is worked, not a group before it or after it
        (
            "(4 + 5) + (7 + 2 * 3)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.LEFT_TO_RIGHT,
            "(4 + 5) + (9 * 3)",
            4,
            f"Step 1, because 2 {TIMES} 3 should be simplified before adding 7. Step 1 should be "
            "(4 + 5) + (7 + 6).",
        ),
        (
            "3 + 4 * 6 ÷ (5 - 3)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.LEFT_TO_RIGHT,
            "7 * 6 ÷ (5 - 3)",
            4,
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3. Step 1 should be "
            f"3 + 24 ÷ (5 {MINUS} 3).",
        ),
        # a group: worked itself, though another comes before it
        (
            "(2 + 2)(22 + 35)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "4 * 22 + 35",
            3,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by the "
            "sum of 2 and 2. Step 1 should be (2 + 2)57.",
        ),
        # in two versions, both at the group, though another comes after it or before it
        (
            "(50 - 20) ÷ 5 + (48 ÷ 12)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "50 - 20 ÷ 5 + 4",
            4,
            "Step 1, because the whole expression in the parentheses needs to be divided by 5. "
            f"Step 1 should be 10 {MINUS} 20 ÷ 5 + (48 ÷ 12), or 30 ÷ 5 + (48 ÷ 12).",
        ),
        (
            "(37 - 35) + [15 * (2 + 2)]",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "(37 - 35) + [30 + 2]",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 15. "
            f"Step 1 should be (37 {MINUS} 35) + [30 + 15 {TIMES} 2], or (37 {MINUS} 35) + "
            f"[15 {TIMES} 4].",
        ),
        # the same with two errors in one sentence, in one version and in two
        (
            "(6 * 21) - (20 + 48) ÷ 2",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED,
            "126 - 20 + 48 ÷ 2",
            4,
            "Step 1, because the whole expression in the parentheses needs to be divided by 2 and "
            "subtracted from the product of 6 and 21. Step 1 should be "
            f"(6 {TIMES} 21) {MINUS} 68 ÷ 2.",
        ),
        (
            "(47 * 7) - [(46 - 33)2]",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "329 - 46 - 33 * 2",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by 2 "
            f"and subtracted from the product of 47 and 7. Step 1 should be (47 {TIMES} 7) {MINUS} "
            f"[92 {MINUS} 33 {TIMES} 2], or (47 {TIMES} 7) {MINUS} [13(2)].",
        ),
        # the second group of a row
        (
            "(5 + 1) * (3 + 4) * 5",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "6 * 3 + 4 * 5",
            4,
            "Step 1, because the whole expression in the parentheses needs to be multiplied by the "
            f"sum of 5 and 1 and by 5. Step 1 should be (5 + 1) {TIMES} 7 {TIMES} 5.",
        ),
        # two errors in two sentences: the order is named first, so it's worked in both versions
        (
            "3 + 4 * 6 ÷ (2 + 4)",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "7 * 6 ÷ 2 + 4",
            4,
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3, and the product of "
            "4 and 6 needs to be divided by the whole expression in the parentheses. Step 1 should "
            "be 3 + 24 ÷ (2 + 4).",
        ),
        (
            "3 + 4 * 6 + [2(5 + 3)]",
            WHOLE,
            GroupSymbols.BRACKETS,
            Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT,
            "7 * 6 + 2 * 5 + 3",
            5,
            f"Step 1, because 4 {TIMES} 6 should be simplified before adding 3, and the whole "
            "expression in the parentheses needs to be multiplied by 2. Step 1 should be "
            f"3 + 24 + [2 {TIMES} 5 + 2 {TIMES} 3], or 3 + 24 + [2(5 + 3)].",
        ),
    ],
)
def test_the_key_names_every_error_and_works_the_first(
    text: str,
    numbers: NumberKind,
    symbols: GroupSymbols,
    mistake: Mistake,
    wrong: str,
    total: int,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The answer key for a wrong first step: all that needs to be done with one group in one
    sentence, or two reasons where it makes two errors, then the step's right versions, each with
    an operation worked in what's named first, wherever that is in the line. Scripted by
    ``_script_find_error`` and ``_script_mistake``.
    """
    _script_find_error(monkeypatch, [text], total, error=1)
    _script_mistake(monkeypatch, mistake, wrong)
    settings = SheetSettings(
        numbers=(numbers,), largest_number=2000, largest_multiplier=100, symbols=symbols
    )
    (made,) = generate_order_of_operations_questions(1, [QuestionType.FIND_ERROR], settings)
    assert solution(made.data) == expected


@pytest.mark.parametrize(
    ("text", "numbers", "total", "error", "right_step_twice", "gives_values", "expected"),
    [
        # the third choice at the error's step, false of 28 + 7 x 8; step 3, from 35 x 8, has no
        # reason of its own and takes step 1's
        (
            "28 + 7 * (12 - 4)",
            WHOLE,
            3,
            2,
            1.0,
            1.0,
            [
                "Step 3, because the whole expression in the parentheses needs to be multiplied "
                "by 7",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 7",
                "Step 2, because 28 + 7 should be simplified before multiplying by 8",
                f"Step 2, because 7 {TIMES} 8 should be simplified before adding 28",
            ],
        ),
        # at step 3 instead, which takes step 1's and the answer's
        (
            "28 + 7 * (12 - 4)",
            WHOLE,
            3,
            2,
            0.0,
            1.0,
            [
                f"Step 3, because 7 {TIMES} 8 should be simplified before adding 28",
                "Step 3, because the whole expression in the parentheses needs to be multiplied "
                "by 7",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 7",
                f"Step 2, because 7 {TIMES} 8 should be simplified before adding 28",
            ],
        ),
        # steps 3 and 4, 88 + 19 and 107, have none; with the answer's given twice, a wrong value
        (
            "(2 + 5 * 2)39 + 19",
            WHOLE,
            4,
            1,
            0.0,
            1.0,
            [
                "Step 3, because 88 + 19 = 97",
                "Step 4, because 88 + 19 = 97",
                "Step 4, because the whole expression in the parentheses needs to be multiplied "
                "by 39",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 39",
            ],
        ),
        # the x left out in each reason whose line leaves it out: 7(6) - 5
        (
            "3 + 4(6) - 5",
            WHOLE,
            3,
            1,
            1.0,
            1.0,
            [
                "Step 3, because 7(6) should be simplified before subtracting 5",
                "Step 2, because 7(6) should be simplified before subtracting 5",
                f"Step 1, because 6 {MINUS} 5 should be simplified before multiplying by 4",
                "Step 1, because 4(6) should be simplified before adding 3",
            ],
        ),
        # a slip: at its step, a value the pair doesn't come to, or an operation's order
        (
            "8 * (3.8 + 13.2) - 6",
            DECIMAL,
            3,
            1,
            1.0,
            1.0,
            [
                f"Step 3, because 8 {TIMES} 16 should be simplified before subtracting 6",
                f"Step 2, because 8 {TIMES} 16 should be simplified before subtracting 6",
                "Step 1, because 3.8 + 13.2 = 16",
                "Step 1, because 3.8 + 13.2 = 17",
            ],
        ),
        (
            "8 * (3.8 + 13.2) - 6",
            DECIMAL,
            3,
            1,
            1.0,
            0.0,
            [
                f"Step 3, because 8 {TIMES} 16 should be simplified before subtracting 6",
                f"Step 2, because 8 {TIMES} 16 should be simplified before subtracting 6",
                f"Step 1, because 8 {TIMES} 3.8 should be simplified before adding 13.2",
                "Step 1, because 3.8 + 13.2 = 17",
            ],
        ),
    ],
)
def test_wrong_reasons_for_an_error(
    text: str,
    numbers: NumberKind,
    total: int,
    error: int,
    right_step_twice: float,
    gives_values: float,
    expected: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Two wrong choices name other steps, with a reason true of the line before, and the third
    names one of the three steps again, with a reason false of its line. The answer is last.

    - the simplification is scripted by ``_script_find_error``
    - the shares are 0 or 1, that of a wrong choice naming two errors 0, and there is no written
      last choice
    - ``random.shuffle`` reverses
    """
    _script_find_error(monkeypatch, [text], total, error)
    monkeypatch.setattr(generator, "RIGHT_STEP_TWICE_SHARE", right_step_twice)
    monkeypatch.setattr(generator, "VALUE_CLAIM_SHARE", gives_values)
    monkeypatch.setattr(generator, "TWO_BESIDE_ONE_SHARE", 0.0)
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0)
    reverse_shuffle(monkeypatch)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.FIND_ERROR],
        SheetSettings(numbers=(numbers,), largest_number=200, largest_multiplier=50),
        multiple_choice=True,
    )
    assert (_texts(made), _options(made)[1]) == (expected, [made.data.answer])


@pytest.mark.parametrize(
    ("text", "mistake", "wrong", "total", "error", "right_step_twice", "two_sentences", "expected"),
    [
        # beside an answer naming two, the first line's, 900 - 42 + 3 being the second: in one
        # sentence, then in two
        (
            "(880 + 20) - 2(21 + 3)",
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "900 - 42 + 3",
            4,
            2,
            0.0,
            0.0,
            [
                "Step 4, because the whole expression in the parentheses needs to be multiplied "
                "by 2 and subtracted from the sum of 880 and 20",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 2 and subtracted from the sum of 880 and 20",
                f"Step 1, because 2 {TIMES} 21 should be simplified before adding 3",
                "Step 2, because the whole expression in the parentheses needs to be multiplied "
                "by 2 and subtracted from 900",
            ],
        ),
        (
            "(880 + 20) - 2(21 + 3)",
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "900 - 42 + 3",
            4,
            2,
            0.0,
            1.0,
            [
                "Step 4, because 2(21 + 3) should be simplified before subtracting the result from "
                "the sum of 880 and 20, and the whole expression in the parentheses needs to be "
                "multiplied by 2",
                "Step 1, because 2(21 + 3) should be simplified before subtracting the result from "
                "the sum of 880 and 20, and the whole expression in the parentheses needs to be "
                "multiplied by 2",
                f"Step 1, because 2 {TIMES} 21 should be simplified before adding 3",
                "Step 2, because the whole expression in the parentheses needs to be multiplied "
                "by 2 and subtracted from 900",
            ],
        ),
        # beside an answer naming one: 35 x 8
        (
            "28 + 7 * (12 - 4)",
            Mistake.LEFT_TO_RIGHT,
            "35 * 8",
            3,
            2,
            0.0,
            0.0,
            [
                "Step 3, because the whole expression in the parentheses needs to be multiplied "
                "by 7 and added to 28",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 7 and added to 28",
                f"Step 1, because 7 {TIMES} 12 should be simplified before subtracting 4",
                f"Step 2, because 7 {TIMES} 8 should be simplified before adding 28",
            ],
        ),
        (
            "28 + 7 * (12 - 4)",
            Mistake.LEFT_TO_RIGHT,
            "35 * 8",
            3,
            2,
            0.0,
            1.0,
            [
                f"Step 3, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28, "
                "and the whole expression in the parentheses needs to be multiplied by 7",
                f"Step 1, because 7 {TIMES} (12 {MINUS} 4) should be simplified before adding 28, "
                "and the whole expression in the parentheses needs to be multiplied by 7",
                f"Step 1, because 7 {TIMES} 12 should be simplified before subtracting 4",
                f"Step 2, because 7 {TIMES} 8 should be simplified before adding 28",
            ],
        ),
        # a line whose two errors can only be put in two sentences, whichever is asked for
        (
            "(25 - 10)(2 + 7)",
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "30 + 7",
            3,
            2,
            0.0,
            0.0,
            [
                f"Step 3, because the whole expression 25 {MINUS} 10 needs to be multiplied by the "
                "sum of 2 and 7, and the whole expression 2 + 7 needs to be multiplied by the "
                "difference of 25 and 10",
                f"Step 1, because the whole expression 25 {MINUS} 10 needs to be multiplied by the "
                "sum of 2 and 7, and the whole expression 2 + 7 needs to be multiplied by the "
                "difference of 25 and 10",
                f"Step 1, because 10 {TIMES} 2 should be simplified before adding 7",
                "Step 2, because the whole expression in the parentheses needs to be multiplied "
                "by 15",
            ],
        ),
        # a line that gives none, as both groups read the same
        (
            "(9 - 1)(9 - 1)",
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "72 - 1",
            3,
            2,
            0.0,
            1.0,
            [
                "Step 3, because the whole expression in the parentheses needs to be multiplied "
                "by 8",
                "Step 3, because the whole expression in the parentheses needs to be multiplied "
                "by the difference of 9 and 1",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by the difference of 9 and 1",
                "Step 2, because the whole expression in the parentheses needs to be multiplied "
                "by 8",
            ],
        ),
        # the error in the only line with groups: its own step gives only a false reason
        (
            "900 - 2(21 + 3)",
            Mistake.FIRST_NUMBER_MULTIPLIED,
            "900 - 42 + 3",
            3,
            1,
            1.0,
            0.0,
            [
                f"Step 3, because 900 {MINUS} 42 should be simplified before adding 3",
                f"Step 2, because 900 {MINUS} 42 should be simplified before adding 3",
                f"Step 1, because 2 {TIMES} 21 should be simplified before adding 3",
                "Step 1, because the whole expression in the parentheses needs to be multiplied "
                "by 2 and subtracted from 900",
            ],
        ),
    ],
)
def test_a_wrong_reason_for_an_error_can_name_two(
    text: str,
    mistake: Mistake,
    wrong: str,
    total: int,
    error: int,
    right_step_twice: float,
    two_sentences: float,
    expected: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    One of the two wrong choices naming other steps than the error's names two errors, where its
    line has two that a mistake could make together, in one sentence or in two. A step with no
    reason of its own takes the same one. The answer is last.

    - the simplification is scripted by ``_script_find_error`` and ``_script_mistake``
    - a wrong choice names two errors whenever it can, and the other shares are 0 or 1, with no
      written last choice
    - ``random.randrange`` returns 0, so it's the first of the two
    - ``random.shuffle`` reverses
    """
    _script_find_error(monkeypatch, [text], total, error)
    _script_mistake(monkeypatch, mistake, wrong)
    monkeypatch.setattr(generator, "RIGHT_STEP_TWICE_SHARE", right_step_twice)
    monkeypatch.setattr(generator, "VALUE_CLAIM_SHARE", 0.0)
    monkeypatch.setattr(generator, "TWO_BESIDE_TWO_SHARE", 1.0)
    monkeypatch.setattr(generator, "TWO_BESIDE_ONE_SHARE", 1.0)
    monkeypatch.setattr(generator, "TWO_SENTENCES_SHARE", two_sentences)
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0)
    monkeypatch.setattr("random.randrange", lambda stop: 0)
    reverse_shuffle(monkeypatch)
    (made,) = generate_order_of_operations_questions(
        1,
        [QuestionType.FIND_ERROR],
        SheetSettings(numbers=(WHOLE,), largest_number=2000, largest_multiplier=100),
        multiple_choice=True,
    )
    assert (_texts(made), _options(made)[1]) == (expected, [made.data.answer])


def test_reasons_that_read_the_same_are_not_given_three_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    4 x 6 before adding the 4 on its right, true of the first line of 8 ÷ 2 + 4 x 6 + 4, reads
    the same as the answer, 4 x 6 before adding the 4 on its left. So step 4, which has no reason
    of its own, takes neither, but a value its pair doesn't come to.

    - the simplification is scripted by ``_script_find_error``: 4 + 4 x 6 + 4, 8 x 6 + 4, 48 + 4
    - ``random.shuffle`` moves the last item to the front, so the steps named are 4 and 1
    """
    _script_find_error(monkeypatch, ["8 ÷ 2 + 4 * 6 + 4"], total=4, error=2)
    monkeypatch.setattr(generator, "RIGHT_STEP_TWICE_SHARE", 0.0)
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0)
    monkeypatch.setattr("random.shuffle", lambda items: items.insert(0, items.pop()))
    (made,) = generate_order_of_operations_questions(
        1, [QuestionType.FIND_ERROR], SheetSettings(numbers=(WHOLE,)), multiple_choice=True
    )
    assert _texts(made) == [
        "Step 4, because 48 + 4 = 62",
        f"Step 2, because 4 {TIMES} 6 should be simplified before adding 4",
        f"Step 1, because 4 {TIMES} 6 should be simplified before adding 4",
        "Step 4, because 48 + 4 = 42",
    ]


@pytest.mark.parametrize("settings", SETTINGS)
def test_reasons_for_an_error_keep_the_rules(
    settings: SheetSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Of the four choices, two name the same step, and no reason is given three times. At the
    error's step, no wrong choice says a group should be worked with as a whole, names two
    errors, or gives a pair's right value. A slip's answer is its pair's value. There is no written
    last choice.
    """
    monkeypatch.setattr("core.question.EVERY_SHARE", 0.0)
    broken = []
    for each in generate_order_of_operations_questions(
        DRAWS, [QuestionType.FIND_ERROR], settings, multiple_choice=True
    ):
        data = each.data
        assert isinstance(data, FindErrorQuestionData)
        answer, choices = data.answer, _options(each)[0]
        wrong = [choice for choice in choices if choice != answer]
        assert all(isinstance(choice, ErrorChoice) for choice in choices)
        beside = [
            choice.reason
            for choice in wrong
            if isinstance(choice, ErrorChoice) and choice.step == answer.step
        ]
        texts = _texts(each)
        steps_named = Counter(text.split(", because ")[0] for text in texts)
        reasons = Counter(text.split(", because ")[1] for text in texts)
        if not (
            sorted(steps_named.values()) == [1, 1, 2]
            and max(reasons.values()) <= 2
            and not any(
                isinstance(reason, WholeGroup | BothReasons) or _is_true(reason)
                for reason in beside
            )
            and (not isinstance(answer.reason, PairValue) or _is_true(answer.reason))
        ):
            broken.append(texts)
    assert broken == []


@pytest.mark.parametrize("settings", [*SETTINGS, SheetSettings(levels=(2,))])
def test_the_corrected_step_works_what_the_reason_names_first(settings: SheetSettings) -> None:
    """
    Each right version of a wrong step has the value of the line before it. The last version is
    that line with one operation on two numbers worked, inside what the reason names first, or in
    the last step, its value. The first of two changes only that group and the number beside it,
    unless an order is named before the group.
    """
    broken = []
    for each in generate_order_of_operations_questions(
        2 * DRAWS, [QuestionType.FIND_ERROR], settings
    ):
        data = each.data
        assert isinstance(data, FindErrorQuestionData)
        reason = data.answer.reason
        order_first = isinstance(reason, BothReasons) and isinstance(reason.first, Order)
        before = (data.expression, *data.steps)[data.answer.step - 1]
        named = _named_first(reason, before)
        *spread, right = data.corrected
        works_named = any(
            worked(before, path) == right
            for path in calculation_paths(before)
            if len(numbers_in(at(before, path))) == 2
            and any(path[: len(part)] == part for part in named)
        )
        others_kept = any(
            all(_without(line, part[:-1]) == _without(before, part[:-1]) for line in spread)
            for part in named
        )
        if not (
            all(value(line) == value(before) for line in data.corrected)
            and (isinstance(right, Number) if data.answer.step == len(data.steps) else works_named)
            and (others_kept or order_first)
        ):
            broken.append(solution(data))
    assert broken == []


def _named_first(reason: ErrorReason, line: Expression) -> list[Path]:
    """
    Return the paths in ``line`` of what ``reason`` names first: a calculation on the numbers it
    gives, or a group with that operation and those numbers beside it.
    """
    first = reason.first if isinstance(reason, BothReasons) else reason
    found: list[Path] = []
    for path in calculation_paths(line):
        part = at(line, path)
        assert isinstance(part, Calculation)
        if isinstance(first, WholeGroup):
            if not path or not is_grouped(part):
                continue
            around, other = at(line, path[:-1]), at(line, (*path[:-1], 1 - path[-1]))
            assert isinstance(around, Calculation)
            said = (first.then.operation, _numbers(first.then.number), first.then.result_left)
            if said == (around.operation, _numbers(other), path[-1] == 0):
                found.append(path)
        else:
            pair = first.first if isinstance(first, Order) else first.pair
            if (pair.operation, _numbers(pair)) == (part.operation, _numbers(part)):
                found.append(path)
    return found


def _numbers(part: Expression | NumberValue | Pair | NumberAndGroup) -> list[NumberValue]:
    """Return the numbers of a part of a line, or of what a reason says of it, as written."""
    assert not isinstance(part, Variable)
    if isinstance(part, Number | Calculation):
        return [number.value for _, number in numbers_in(part)]
    if isinstance(part, Pair | NumberAndGroup):
        return [*_numbers(part.left), *_numbers(part.right)]
    return [part]


def _without(line: Expression, part: Path) -> Expression:
    """Return ``line`` with 1 in place of its part at ``part``."""
    return replaced(line, part, Number(1))


def _is_true(reason: ErrorReason) -> bool:
    """Return whether ``reason`` gives the value its pair comes to."""
    return isinstance(reason, PairValue) and reason.value == calculate(
        reason.pair.operation, reason.pair.left, reason.pair.right
    )


@pytest.mark.parametrize(
    ("text", "mistake", "wrong", "total", "error"),
    [
        # the group beside 4 + 5 has three numbers
        ("(6 + 2 + 1) * (4 + 5)", Mistake.GROUPS_IGNORED, "(8 + 1) * 4 + 5", 4, 1),
        # so has the group that 4 multiplies
        ("3 + 4 * (5 * 6 * 2)", Mistake.LEFT_TO_RIGHT, "7 * (5 * 6 * 2)", 4, 1),
        # 4 x 3 comes first, but isn't what's subtracted from 30
        ("30 - 4 * 3 * 2 + 1", Mistake.LEFT_TO_RIGHT, "26 * 3 * 2 + 1", 4, 1),
        # nor is 2 x 3 what 36 is divided by
        ("36 ÷ 2(3)(2) + 1", Mistake.LEFT_TO_RIGHT, "18(3)(2) + 1", 4, 1),
        # 6 + 24 ÷ 2(2)(2), 6 + 24 ÷ 4(2), 15: misread from left to right, the second changes the
        # value too, 54 to 18, so the error would first appear there
        ("6 + 24 ÷ 2(1 + 1)(2)", Mistake.LEFT_TO_RIGHT, "15", 3, 3),
        # two errors, one of them that 5 x 2 comes after what's before it, 2 + 3 x 4
        ("2 + 3 * 4 + 5 * 2", Mistake.LEFT_TO_RIGHT, "50", 1, 1),
        # 2 x 3 + 4 x 5 + 6: the group 5 + 6 is multiplied by 2 x (3 + 4)
        ("2 * (3 + 4) * (5 + 6)", Mistake.GROUPS_IGNORED, "32", 1, 1),
        # (5 x 8 - 6) x 3 from left to right: only that 5 multiplies 8 - 6 is broken, not an order
        ("5 * (8 - 6)3", Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT, "102", 1, 1),
        # 6 x 18 ÷ 9(2): nor is it one that 6 x 2 comes before the last x
        ("6[18 ÷ 9](2)", Mistake.GROUPS_IGNORED, "6", 1, 1),
        # 40 - 6 - 2 + 30 - 5 - 1: three errors or more, a sentence for each of the four groups
        ("2[20 - (6 - 2)] + 3[10 - (5 - 1)]", Mistake.GROUPS_IGNORED, "56", 1, 1),
    ],
)
def test_an_error_that_cannot_be_explained_makes_no_question(
    text: str,
    mistake: Mistake,
    wrong: str,
    total: int,
    error: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A step with an error that can't be put as one operation before another, or as what a group
    needs, with a number or two on each side, makes no question, nor does one with errors that
    need three reasons, or a simplification whose error is in another step with its
    multiplications without their signs misread. Scripted by ``_script_find_error`` and
    ``_script_mistake``.
    """
    _script_find_error(monkeypatch, [text], total, error)
    _script_mistake(monkeypatch, mistake, wrong)
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(
            1, [QuestionType.FIND_ERROR], SheetSettings(numbers=(WHOLE,), largest_multiplier=50)
        )
    assert str(refused.value) == NO_QUESTION


def test_an_error_only_1_expression_in_1000_fits_is_still_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The 1,000th expression drawn still makes a question, after 999 worked before their error's
    step, the third: 2 + 3 comes to 5 in the first. Scripted by ``_script_find_error``, but with
    the tries left as they are.
    """
    tries = generator.RARE_TRIES
    _script_find_error(monkeypatch, [*["2 + 3"] * 999, "3 + 4 * (5 - 2) * 2"], total=3, error=3)
    monkeypatch.setattr(generator, "RARE_TRIES", tries)
    (made,) = generate_order_of_operations_questions(
        1, [QuestionType.FIND_ERROR], SheetSettings(numbers=(WHOLE,))
    )
    assert isinstance(made.data, FindErrorQuestionData)
    assert expression_text(made.data.expression) == f"3 + 4 {TIMES} (5 {MINUS} 2) {TIMES} 2"


@pytest.mark.parametrize("settings", SETTINGS)
def test_a_tiles_sheet_asks_tiles_forms_with_different_answers(settings: SheetSettings) -> None:
    """
    On a tiles sheet, the 12 questions are tiles forms, shared evenly among the types, written,
    and no two answers are the same.
    """
    questions = generate_order_of_operations_questions(
        12, list(TILE_TYPES), settings, distinct_answers=True
    )
    answers = {tile_answer(each.data) for each in questions}
    forms = Counter(type(each.data) for each in questions)
    assert (len(answers), forms) == (
        12,
        {
            ValueQuestionData: 3,
            StepBlankQuestionData: 3,
            ValueCountQuestionData: 3,
            FirstResultQuestionData: 3,
        },
    )


def test_how_many_have_the_value_alone_counts_0_to_4() -> None:
    """Alone on a tiles sheet, "How many have the value?" asks for each count once."""
    questions = generate_order_of_operations_questions(
        5, [QuestionType.HAS_VALUE], distinct_answers=True
    )
    assert sorted(tile_answer(each.data) for each in questions) == ["0", "1", "2", "3", "4"]


def test_how_many_have_the_value_gives_its_place_to_the_next_type() -> None:
    """
    On a tiles sheet of 12, half to ask how many have the value, only 5 can, its counts 0 to 4,
    and the other type asks the rest.
    """
    questions = generate_order_of_operations_questions(
        12, [QuestionType.HAS_VALUE, QuestionType.VALUE], distinct_answers=True
    )
    assert Counter(type(each.data) for each in questions) == {
        ValueCountQuestionData: 5,
        ValueQuestionData: 7,
    }


def test_a_tiles_sheet_that_cannot_differ_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A tiles sheet whose settings can't give different answers is refused: here
    ``random_expression`` returns only one expression.
    """
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse("2 + 3 * 4"))
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(2, [QuestionType.VALUE], distinct_answers=True)
    assert str(refused.value) == "Cannot make questions with different answers for these settings."


@pytest.mark.parametrize("multiple_choice", [False, True])
def test_wrong_expressions_reach_the_value_by_a_mistake(multiple_choice: bool) -> None:
    """
    Each expression without the value comes to it with its groups ignored, or worked left to
    right with its groups ignored.
    """
    questions = generate_order_of_operations_questions(
        DRAWS, [QuestionType.HAS_VALUE], multiple_choice=multiple_choice
    )
    misled = [
        target in mistaken_values(each, Mistake.GROUPS_IGNORED)
        or target in mistaken_values(each, Mistake.GROUPS_IGNORED_LEFT_TO_RIGHT)
        for question in questions
        if isinstance(question.data, HasValueQuestionData)
        for target in [question.data.target]
        for each in question.data.expressions
        if value(each) != target
    ]
    assert all(misled)


def test_a_wrong_next_step_that_cannot_be_written_is_not_offered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    4(18 ÷ 2)(3) + 5 without its parentheses is 72 ÷ 2(3) + 5, a ÷ just before a multiplication
    without its sign, so the wrong choices are other mistakes' steps.
    """
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse("4(18 ÷ 2)(3) + 5"))
    [asked] = generate_order_of_operations_questions(
        1, [QuestionType.NEXT_STEP], SheetSettings(numbers=(WHOLE,)), multiple_choice=True
    )
    assert isinstance(asked.response, MultipleChoice)
    assert parse("72 ÷ 2(3) + 5") not in asked.response.options


@pytest.mark.parametrize("settings", SETTINGS)
def test_expressions_keep_the_settings(settings: SheetSettings) -> None:
    """
    Each value question's expression nests its groups as deep as one of the levels ticked, and
    no number written in it is larger than the largest number.
    """
    questions = generate_order_of_operations_questions(DRAWS, [QuestionType.VALUE], settings)
    limits = ExpressionLimits(0, range(1, 6))
    kept = []
    for each in questions:
        assert isinstance(each.data, ValueQuestionData)
        numbers = [number.value for _, number in numbers_in(each.data.expression)]
        level = written_levels(each.data.expression, limits)
        kept.append(level in settings.levels and max(numbers) <= settings.largest_number)
    assert all(kept)


def test_every_step_can_hold_the_error() -> None:
    """Over many draws, each step of three or four, the last included, holds the error."""
    questions = generate_order_of_operations_questions(200, [QuestionType.FIND_ERROR])
    places = {
        (len(each.data.steps), each.data.answer.step)
        for each in questions
        if isinstance(each.data, FindErrorQuestionData)
    }
    assert places == {(3, 1), (3, 2), (3, 3), (4, 1), (4, 2), (4, 3), (4, 4)}


def test_a_sheet_repeats_no_question() -> None:
    """No two questions on a sheet are the same."""
    questions = generate_order_of_operations_questions(20, list(QuestionType))
    assert len({each.data for each in questions}) == 20


@pytest.mark.parametrize(
    ("drawn", "expected"),
    [
        (["2 + 3 * 4", "2 + 3 * 4", "5 + 6 * 2"], [14, 17]),
        # the settings leave no other
        (["2 + 3 * 4", "2 + 3 * 4", "2 + 3 * 4", "2 + 3 * 4"], [14, 14]),
    ],
)
def test_a_repeated_question_is_drawn_again(
    drawn: list[str], expected: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A question already on the sheet is drawn again, here up to twice, then kept.
    ``random_expression`` returns ``drawn`` in turn.
    """
    expressions = iter(drawn)
    monkeypatch.setattr(generator, "random_expression", lambda limits: parse(next(expressions)))
    monkeypatch.setattr(generator, "DISTINCT_TRIES", 2)
    questions = generate_order_of_operations_questions(2, [QuestionType.VALUE])
    assert [each.data.answer for each in questions] == expected


@pytest.mark.parametrize(
    ("question_types", "expected"),
    [
        ([QuestionType.HAS_VALUE], 5),
        ([QuestionType.HAS_VALUE, QuestionType.VALUE], None),
        (list(TILE_TYPES), None),
        # a type with no tiles form adds nothing
        ([QuestionType.HAS_VALUE, QuestionType.FIND_ERROR], 5),
    ],
)
def test_tile_answers_limit(question_types: list[QuestionType], expected: int | None) -> None:
    """Only "How many have the value?" alone limits a tiles sheet, to its counts 0 to 4."""
    assert tile_answers_limit(question_types) == expected


@pytest.mark.parametrize(
    ("question_types", "settings", "multiple_choice", "distinct_answers", "count", "message"),
    [
        ([], SheetSettings(), False, False, 1, "At least one question type is needed."),
        (
            [QuestionType.VALUE],
            SheetSettings(levels=()),
            False,
            False,
            1,
            "At least one level of grouping and one kind of number are needed.",
        ),
        (
            [QuestionType.VALUE],
            SheetSettings(),
            True,
            True,
            1,
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            [QuestionType.VALUE, QuestionType.FIND_ERROR],
            SheetSettings(),
            False,
            True,
            1,
            "These question types have no self-check tiles form: find_error.",
        ),
        (
            [QuestionType.HAS_VALUE],
            SheetSettings(),
            False,
            True,
            6,
            "Cannot make 6 questions with different answers: only 5 possible.",
        ),
    ],
)
def test_refused_requests(
    question_types: list[QuestionType],
    settings: SheetSettings,
    multiple_choice: bool,
    distinct_answers: bool,
    count: int,
    message: str,
) -> None:
    """A request the generator can't make is refused, saying why."""
    with pytest.raises(ValueError) as refused:
        generate_order_of_operations_questions(
            count,
            question_types,
            settings,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
    assert str(refused.value) == message
