"""
Tests for generating equations for multi-step problems questions: the rules every question keeps
over many real draws, as written, as multiple choice and on a self-check tiles sheet; the story
bank's numbers; the wrong equations, signs and values mistakes make; and the requests the
generator refuses.
"""

import random
from collections.abc import Iterator
from decimal import Decimal

import pytest

from core.arithmetic_expressions.data import (
    Calculation,
    Expression,
    GroupSymbols,
    Number,
    NumberValue,
    Variable,
)
from core.arithmetic_expressions.evaluation import value
from core.arithmetic_expressions.representation import parse
from core.basic_operations.data import Operation
from core.question import FreeResponse, MultipleChoice
from core.word_problem_equations import generator
from core.word_problem_equations.data import (
    CENTS_TYPES,
    TILE_TYPES,
    Equation,
    EquationQuestionData,
    NumberKind,
    OperationBoxesQuestionData,
    QuestionType,
    ResultExpressionQuestionData,
    SheetSettings,
    StoryValueQuestionData,
    ValueQuestionData,
    VariablePlace,
    WordedStory,
    WordProblemEquationsQuestion,
    WriteAndSolveQuestionData,
)
from core.word_problem_equations.generator import generate_word_problem_equation_questions
from core.word_problem_equations.representation import (
    EQUALS,
    equation_text,
    filled_text,
    number_text,
    option_text,
    tile_answer,
)
from core.word_problem_equations.stories import STORIES, Story, count
from tests.helpers import (
    choose_last,
    randint_returns,
    randint_returns_low,
    random_always_returns,
    random_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
)

ADD, SUBTRACT, MULTIPLY, DIVIDE = Operation
DRAWS = 40  # questions of each type in each case
SETTINGS = [
    SheetSettings(),
    SheetSettings(
        operations=(2,),
        variable_places=(VariablePlace.INSIDE,),
        symbols=GroupSymbols.PARENTHESES,
        largest_number=100,
    ),
    SheetSettings(
        operations=(4,),
        variable_places=(VariablePlace.ALONE,),
        symbols=GroupSymbols.MIXED,
        largest_number=9_999_999,
    ),
    SheetSettings(operations=(3,), numbers=(NumberKind.WHOLE,), largest_number=50),
]
CENTS_ONLY = SheetSettings(numbers=(NumberKind.CENTS,))


def equation(left: str, right: str) -> Equation:
    """Return the equation ``left`` = ``right``, each side read by ``parse``."""
    return Equation(parse(left), parse(right))


def _shown(question: WordProblemEquationsQuestion) -> Equation | None:
    """Return the equation a question shows or asks for; ``None`` for the result expression."""
    data = question.data
    match data:
        case EquationQuestionData():
            return data.answer
        case ResultExpressionQuestionData():
            return None
        case _:
            return data.equation


def _solution(question: WordProblemEquationsQuestion) -> NumberValue:
    """
    Return the value a question's answer comes to: the variable's value, or for the result
    expression, the expression's.
    """
    data = question.data
    match data:
        case ResultExpressionQuestionData():
            return value(data.answer)
        case EquationQuestionData(answer=shown) | OperationBoxesQuestionData(equation=shown):
            solved = generator._variable_value(shown)
            assert solved is not None
            return solved
        case _:
            return data.answer


def _holds(shown: Equation, variable_value: NumberValue) -> bool:
    """Return whether ``shown`` holds at ``variable_value``; ``False`` if it divides by 0."""
    try:
        return value(shown.left, variable_value) == value(shown.right, variable_value)
    except ZeroDivisionError:
        return False


def _calculations(expression: Expression) -> Iterator[Calculation]:
    """Yield every calculation in ``expression``."""
    if isinstance(expression, Calculation):
        yield expression
        yield from _calculations(expression.left)
        yield from _calculations(expression.right)


def _numbers(expression: Expression) -> Iterator[NumberValue]:
    """Yield every number written in ``expression``."""
    match expression:
        case Number(value=number):
            yield number
        case Calculation(left=left, right=right):
            yield from _numbers(left)
            yield from _numbers(right)


def _sides(question: WordProblemEquationsQuestion) -> tuple[Expression, ...]:
    """Return the expressions a question's answer is written in."""
    shown = _shown(question)
    if shown is None:
        assert isinstance(question.data, ResultExpressionQuestionData)
        return (question.data.answer,)
    return (shown.left, shown.right)


def _with_signs(shown: Equation, signs: tuple[Operation, ...]) -> Equation:
    """Return ``shown`` with ``signs`` written in its boxes, read by the order of operations."""
    left, right = filled_text(shown, signs, brackets=True).split(EQUALS)
    return equation(left, right)


def _wrong_is_wrong(question: WordProblemEquationsQuestion, option: object) -> bool:
    """Return whether a wrong choice of a lettered question doesn't come to its solution."""
    solution = _solution(question)
    data = question.data
    match data:
        case EquationQuestionData():
            assert isinstance(option, Equation)
            return not _holds(option, solution)
        case OperationBoxesQuestionData():
            assert isinstance(option, tuple)
            return not _holds(_with_signs(data.equation, option), solution)
        case ResultExpressionQuestionData():
            assert isinstance(option, Calculation)
            try:
                return value(option) != solution
            except ZeroDivisionError:
                return True
        case _:
            assert isinstance(option, int | Decimal)
            return option != solution and option > 0


def _questions(
    question_type: QuestionType, settings: SheetSettings, multiple_choice: bool
) -> list[WordProblemEquationsQuestion]:
    """Return ``DRAWS`` real questions of ``question_type``."""
    return generate_word_problem_equation_questions(
        DRAWS, [question_type], settings, multiple_choice=multiple_choice
    )


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("multiple_choice", [False, True])
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_every_answer_holds_at_a_value_above_0(
    question_type: QuestionType, multiple_choice: bool, settings: SheetSettings
) -> None:
    """
    Every question's equation holds at its variable's value, which is above 0: the answer for
    the value types, or the value that solves the equation asked for or shown with its signs;
    the result expression's value is above 0.
    """
    questions = _questions(question_type, settings, multiple_choice)
    wrong = [
        each
        for each in questions
        if _solution(each) <= 0
        or ((shown := _shown(each)) is not None and not _holds(shown, _solution(each)))
    ]
    assert wrong == []


def _unstated(questions: list[WordProblemEquationsQuestion]) -> list[WordProblemEquationsQuestion]:
    """
    Return the questions whose story has a result that doesn't state the value the answer comes
    to, written as money where the variable is money.
    """
    unstated = []
    for each in questions:
        data = each.data
        if isinstance(data, ValueQuestionData) or data.story.result is None:
            continue
        if number_text(_solution(each), money=data.story.money) not in data.story.result:
            unstated.append(each)
    return unstated


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_a_story_s_result_states_the_value_its_answer_comes_to(
    question_type: QuestionType, settings: SheetSettings
) -> None:
    """
    A story whose variable is alone says what it comes to: its result holds the value the
    question's answer comes to.
    """
    assert _unstated(_questions(question_type, settings, multiple_choice=False)) == []


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_every_wrong_choice_comes_to_another_value(
    question_type: QuestionType, settings: SheetSettings
) -> None:
    """
    No wrong choice is right: a wrong equation or wrong signs don't hold at the variable's
    value, a wrong expression has another value, and a wrong value is another number above 0.
    """
    questions = _questions(question_type, settings, multiple_choice=True)
    right = []
    for each in questions:
        assert isinstance(each.response, MultipleChoice)
        correct = each.response.correct_indexes
        wrong = [
            option for index, option in enumerate(each.response.options) if index not in correct
        ]
        right += [option for option in wrong if not _wrong_is_wrong(each, option)]
    assert right == []


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_lettered_choices_are_four_written_differently_one_right(
    question_type: QuestionType, settings: SheetSettings
) -> None:
    """
    Each lettered question has four choices, no two written alike, and one marked right: the
    question's answer.
    """
    questions = _questions(question_type, settings, multiple_choice=True)
    shapes = set()
    for each in questions:
        assert isinstance(each.response, MultipleChoice)
        brackets = each.data.brackets
        written = {option_text(option, brackets=brackets) for option in each.response.options}
        right = [each.response.options[index] for index in each.response.correct_indexes]
        shapes.add((len(each.response.options), len(written), right == [each.data.answer]))
    assert shapes == {(4, 4, True)}


@pytest.mark.parametrize("question_type", list(QuestionType))
def test_written_questions_have_no_choices(question_type: QuestionType) -> None:
    """Questions asked without ``multiple_choice`` are written: free response."""
    questions = _questions(question_type, SheetSettings(), multiple_choice=False)
    assert {type(each.response) for each in questions} == {FreeResponse}


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("question_type", list(QuestionType))
def test_questions_keep_the_settings(question_type: QuestionType, settings: SheetSettings) -> None:
    """
    Each question keeps its sheet's settings: its equation has a ticked number of operations
    and its variable a ticked place (the result expression's story has it alone, outside the
    expression asked for); every number written and every value in the working at the answer is
    above 0 and at most the largest number, and whole where cents aren't ticked; and a group with
    a group inside is in brackets for brackets, in parentheses for parentheses.
    """
    questions = _questions(question_type, settings, multiple_choice=False)
    broken = []
    for each in questions:
        sides = _sides(each)
        solution = _solution(each)
        count = sum(len(list(_calculations(side))) for side in sides)
        variables = [side for side in sides if isinstance(side, Variable)]
        place = VariablePlace.ALONE if variables or len(sides) == 1 else VariablePlace.INSIDE
        values = [
            *(number for side in sides for number in _numbers(side)),
            *(
                value(calculation, solution)
                for side in sides
                for calculation in _calculations(side)
            ),
            solution,
        ]
        kept = (
            count in settings.operations
            and (
                place in settings.variable_places or question_type is QuestionType.RESULT_EXPRESSION
            )
            and all(0 < each_value <= settings.largest_number for each_value in values)
            and (
                NumberKind.CENTS in settings.numbers
                or all(isinstance(each_value, int) for each_value in values)
            )
            and (
                settings.symbols is GroupSymbols.MIXED
                or each.data.brackets is (settings.symbols is GroupSymbols.BRACKETS)
            )
        )
        if not kept:
            broken.append(each)
    assert broken == []


@pytest.mark.parametrize("multiple_choice", [False, True])
@pytest.mark.parametrize("question_type", CENTS_TYPES)
def test_with_cents_alone_every_story_has_an_amount_with_cents(
    question_type: QuestionType, multiple_choice: bool
) -> None:
    """
    With only cents ticked, the types that may have cents tell every story with an amount of
    money with cents, and a story's result states its answer's value as money.
    """
    questions = _questions(question_type, CENTS_ONLY, multiple_choice)
    whole = [
        each
        for each in questions
        if not any(
            isinstance(number, Decimal) and number != int(number)
            for side in _sides(each)
            for number in _numbers(side)
        )
    ]
    assert (whole, _unstated(questions)) == ([], [])


@pytest.mark.parametrize(
    "question_type", [each for each in QuestionType if each not in CENTS_TYPES]
)
def test_types_without_cents_stay_whole_with_both_kinds_ticked(question_type: QuestionType) -> None:
    """
    With whole numbers and cents both ticked, the types that may not have cents write only whole
    numbers.
    """
    questions = _questions(question_type, SheetSettings(), multiple_choice=True)
    numbers = {
        type(number) for each in questions for side in _sides(each) for number in _numbers(side)
    }
    assert numbers == {int}


@pytest.mark.parametrize("settings", [*SETTINGS, CENTS_ONLY])
def test_a_tiles_sheet_asks_tiles_forms_with_different_answers(settings: SheetSettings) -> None:
    """
    With ``distinct_answers``, every question is written, of a type with a tiles form, and no
    two tile answers are the same.
    """
    question_types = [QuestionType.STORY_VALUE] if settings is CENTS_ONLY else list(TILE_TYPES)
    questions = generate_word_problem_equation_questions(
        12, question_types, settings, distinct_answers=True
    )
    answers = set()
    for each in questions:
        assert isinstance(each.response, FreeResponse)
        assert isinstance(
            each.data, ValueQuestionData | StoryValueQuestionData | WriteAndSolveQuestionData
        )
        answers.add(tile_answer(each.data))
    assert len(answers) == 12


# A story whose counts are too large for its product to fit a largest number of 100
TWO_COUNTS = Story("", "x = a * b", "p", "", (("a", count(20, 30)), ("b", count(20, 30))), "x")
# A story whose divisor's working can come to 0
DIFFERENCE_DIVISOR = Story(
    "",
    "x = a ÷ (b - c)",
    "p",
    "",
    (("a", count(2, 9)), ("b", count(2, 9)), ("c", count(2, 9))),
    "x",
)
WORDED = WordedStory("", None, "p", "", None, False)
# (2 + 3) x 4 with no grouping: its text, 2 + 3 x 4, reads back as another expression
UNREADABLE = Equation(
    Variable("p"),
    Calculation(MULTIPLY, Calculation(ADD, Number(2), Number(3)), Number(4)),
)
WHOLE_INSIDE_2 = SheetSettings(
    operations=(2,),
    variable_places=(VariablePlace.INSIDE,),
    numbers=(NumberKind.WHOLE,),
    largest_number=100,
)


def _plain(text: str) -> str:
    """Return ``text`` with its minus and multiplication signs written as - and *."""
    return text.replace("\N{MINUS SIGN}", "-").replace("\N{MULTIPLICATION SIGN}", "*")


def _written(shown: Equation) -> str:
    """Return ``shown`` written with brackets for a group with a group inside, by ``_plain``."""
    return _plain(equation_text(shown, brackets=True))


def _scripted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Script every random call the generator makes with the low, first and last draws."""
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    choose_last(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randint_returns_low(monkeypatch)


@pytest.mark.parametrize(
    ("count", "question_types", "settings", "multiple_choice", "distinct_answers", "message"),
    [
        (3, [], SheetSettings(), False, False, "At least one question type is needed."),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(operations=()),
            False,
            False,
            "At least one number of operations, one place for the variable and one kind of number "
            "are needed.",
        ),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(variable_places=()),
            False,
            False,
            "At least one number of operations, one place for the variable and one kind of number "
            "are needed.",
        ),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(numbers=()),
            False,
            False,
            "At least one number of operations, one place for the variable and one kind of number "
            "are needed.",
        ),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(),
            True,
            True,
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            3,
            [QuestionType.EQUATION, QuestionType.VALUE, QuestionType.RESULT_EXPRESSION],
            SheetSettings(),
            False,
            True,
            "These question types have no self-check tiles form: equation, result_expression.",
        ),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(numbers=(NumberKind.CENTS,)),
            False,
            False,
            "Questions of type value have whole numbers only: tick Whole numbers.",
        ),
        (
            3,
            [QuestionType.VALUE],
            SheetSettings(
                operations=(4,), variable_places=(VariablePlace.ALONE,), largest_number=10
            ),
            False,
            False,
            "Too few stories fit these settings for questions of type value: raise the largest "
            "number.",
        ),
        (
            3,
            [QuestionType.RESULT_EXPRESSION],
            SheetSettings(operations=(4,), numbers=(NumberKind.CENTS,)),
            False,
            False,
            "Too few stories fit these settings for questions of type result_expression: tick "
            "Whole numbers or more numbers of operations.",
        ),
        (
            3,
            [QuestionType.STORY_VALUE],
            SheetSettings(
                operations=(4,),
                variable_places=(VariablePlace.INSIDE,),
                numbers=(NumberKind.CENTS,),
            ),
            False,
            False,
            "Too few stories fit these settings for questions of type story_value: tick Whole "
            "numbers, more numbers of operations or another place for the variable.",
        ),
        (
            51,
            [QuestionType.VALUE],
            SheetSettings(
                operations=(2,), variable_places=(VariablePlace.INSIDE,), largest_number=50
            ),
            False,
            True,
            "Cannot make questions with different answers for these settings: raise the largest "
            "number.",
        ),
    ],
)
def test_generate_word_problem_equation_questions_errors(
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    question_types: list[QuestionType],
    settings: SheetSettings,
    multiple_choice: bool,
    distinct_answers: bool,
    message: str,
) -> None:
    """
    Each request the generator refuses raises ``ValueError`` with the whole message, naming the
    fix; 51 different answers from 2 to 50 can't be made.

    - ``generator.TILE_TRIES``: 5, so drawing for a new answer gives up quickly.
    """
    monkeypatch.setattr(generator, "TILE_TRIES", 5)
    with pytest.raises(ValueError) as error:
        generate_word_problem_equation_questions(
            count,
            question_types,
            settings,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("question_type", "settings", "counts"),
    [
        (QuestionType.EQUATION, SheetSettings(), (46, 46)),
        (QuestionType.RESULT_EXPRESSION, SheetSettings(), (29, 29)),
        (
            QuestionType.RESULT_EXPRESSION,
            SheetSettings(
                operations=(2,), variable_places=(VariablePlace.INSIDE,), largest_number=100
            ),
            (16, 15),
        ),
        (QuestionType.STORY_VALUE, SheetSettings(numbers=(NumberKind.CENTS,)), (11, 11)),
        (QuestionType.VALUE, SheetSettings(operations=(4,), largest_number=50), (9, 8)),
        (
            QuestionType.VALUE,
            SheetSettings(
                operations=(4,), variable_places=(VariablePlace.ALONE,), largest_number=10
            ),
            (6, 1),
        ),
    ],
)
def test_story_counts_are_the_ticked_stories_and_those_suiting_the_largest_number(
    question_type: QuestionType, settings: SheetSettings, counts: tuple[int, int]
) -> None:
    """
    ``story_counts`` returns how many stories the ticks allow, the result expression always with
    the variable alone, and how many of those suit the largest number.
    """
    assert generator.story_counts(question_type, settings) == counts


@pytest.mark.parametrize(
    ("story", "largest_number", "suited"),
    [
        (STORIES[-40], 50, False),
        (STORIES[-40], 100, False),
        (STORIES[-40], 2000, True),
        (TWO_COUNTS, 100, False),
    ],
)
def test_a_story_suits_a_largest_number_its_middle_counts_leave_room_under(
    story: Story, largest_number: int, suited: bool
) -> None:
    """``suits`` is true only where the story's counts at their middle leave its sizes room."""
    assert generator.suits(story, largest_number) is suited


@pytest.mark.parametrize(
    ("story", "largest_number", "numbers"),
    [
        (STORIES[-1], 100, {"b": 2, "x": 2, "a": 2, "c": 2, "d": 2, "t": 4}),
        (STORIES[-30], 100, {"a": 5, "b": 2, "c": 2, "d": 2, "x": 3}),
        (STORIES[-40], 100, {"a": 5, "b": 4, "c": 2, "x": 10}),
        (STORIES[-45], 100, {"x": 2, "b": 2, "c": 2, "a": 6}),
        (TWO_COUNTS, 100, None),
    ],
)
def test_lowest_numbers_raise_only_the_first_number_that_must_grow(
    story: Story, largest_number: int, numbers: dict[str, int] | None
) -> None:
    """
    ``lowest_numbers`` returns every number at its lowest but the first that must be raised to
    fit, such as the amount a product is taken from in x = a - b * c + d; ``None`` where none fit.
    """
    assert generator.lowest_numbers(story, largest_number) == numbers


@pytest.mark.parametrize(
    ("story", "drawn", "numbers", "bounds"),
    [
        (
            STORIES[-1],
            [4, 2, 4, 12, 7],
            {"b": 4, "c": 2, "d": 4, "a": 12, "x": 7, "t": 68},
            [(2, 6), (2, 3), (2, 7), (2, 23), (2, 13)],
        ),
        (
            STORIES[-46],
            [7, 7, 8],
            {"a": 7, "c": 7, "b": 8, "x": 49},
            [(2, 12), (2, 13), (2, 14)],
        ),
    ],
)
def test_draw_numbers_draws_counts_then_the_rest_within_their_room(
    monkeypatch: pytest.MonkeyPatch,
    story: Story,
    drawn: list[int],
    numbers: dict[str, int],
    bounds: list[tuple[int, int]],
) -> None:
    """
    ``draw_numbers`` draws the counts first, then the other numbers in the reversed order, each
    within the room the numbers drawn so far leave it, and works out the derived number.

    - ``random.randint``: returns ``drawn``.
    - ``random.shuffle``: reverses.
    """
    calls = randint_returns(monkeypatch, drawn)
    reverse_shuffle(monkeypatch)
    assert (generator.draw_numbers(story, 100), calls) == (numbers, bounds)


def test_draw_numbers_takes_the_lowest_numbers_when_no_draw_fits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With no draws left, ``draw_numbers`` returns the story's lowest numbers.

    - ``generator.DRAW_TRIES``: 0.
    """
    monkeypatch.setattr(generator, "DRAW_TRIES", 0)
    assert generator.draw_numbers(STORIES[-1], 100) == {
        "b": 2,
        "x": 2,
        "a": 2,
        "c": 2,
        "d": 2,
        "t": 4,
    }


@pytest.mark.parametrize(
    ("story", "largest_number", "message"),
    [(TWO_COUNTS, 100, "No numbers up to 100 fit the story 'x = a * b'.")],
)
def test_draw_numbers_errors(story: Story, largest_number: int, message: str) -> None:
    """``draw_numbers`` raises ``ValueError`` where even the lowest numbers don't fit."""
    with pytest.raises(ValueError) as error:
        generator.draw_numbers(story, largest_number)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("drawn", "numbers"),
    [
        ([0.4, 0.4], {"a": 3, "x": Decimal("20.95"), "b": Decimal("8.95")}),
        ([0.9, 0.4], {"a": 3, "x": 20, "b": Decimal("8.95")}),
        ([0.4, 0.9], {"a": 3, "x": Decimal("20.95"), "b": Decimal("8.95")}),
        ([0.9, 0.9], {"a": 3, "x": 20, "b": Decimal("8.95")}),
    ],
)
def test_amounts_of_money_get_cents_at_the_share_and_the_last_if_none_does(
    monkeypatch: pytest.MonkeyPatch, drawn: list[float], numbers: dict[str, NumberValue]
) -> None:
    """
    ``_with_cents`` gives each amount of money cents where its draw is under the share, and the
    last amount the story writes cents where none of those draws is, even with cents on the
    unknown, which the story doesn't write; a count stays whole.

    - ``random.random``: returns ``drawn``.
    - ``random.randrange``: returns 95 for (5, 100, 5).
    """
    random_returns(monkeypatch, drawn)

    def randrange(start: int, stop: int, step: int) -> int:
        assert (start, stop, step) == (5, 100, 5)
        return 95

    monkeypatch.setattr(random, "randrange", randrange)
    whole = {"a": 3, "x": 20, "b": 8}
    assert generator._with_cents(STORIES[-17], whole) == numbers


@pytest.mark.parametrize(
    ("story", "equation_text_", "place", "operations", "cents"),
    [
        (STORIES[-1], "(x + a) * b - c * d = t", VariablePlace.INSIDE, 4, False),
        (STORIES[-17], "a * x - b = t", VariablePlace.INSIDE, 2, True),
        (STORIES[-46], "x = a * b - c", VariablePlace.ALONE, 2, False),
        (STORIES[-45], STORIES[-45].equation, VariablePlace.ALONE, 2, False),
    ],
)
def test_a_story_s_shape_comes_from_its_equation(
    story: Story, equation_text_: str, place: VariablePlace, operations: int, cents: bool
) -> None:
    """
    A story's variable place, number of operations and whether it can have cents (money and no
    division) are read from its equation.
    """
    left, right = equation_text_.split("=")
    assert (
        generator.equation_sides(story),
        generator.variable_place(story),
        generator.operation_count(story),
        generator.can_have_cents(story),
    ) == ((parse(left), parse(right)), place, operations, cents)


@pytest.mark.parametrize(
    ("numbers", "completed"),
    [
        ({"a": 6, "b": 3, "c": 3}, None),
        ({"a": 6, "b": 3}, None),
        ({"a": 6, "b": 5, "c": 3}, {"a": 6, "b": 5, "c": 3, "x": 3}),
    ],
)
def test_completed_works_out_the_derived_number_or_refuses(
    numbers: dict[str, NumberValue], completed: dict[str, NumberValue] | None
) -> None:
    """
    ``_completed`` adds the derived number, or returns ``None`` for a division by 0 or a missing
    number.
    """
    assert generator._completed(DIFFERENCE_DIVISOR, numbers, 100, cents=False) == completed


@pytest.mark.parametrize(
    ("numbers", "within"),
    [({"a": 6, "b": 3, "c": 3}, False), ({"a": 6, "b": 5, "c": 3}, True)],
)
def test_within_is_false_for_a_division_by_0(numbers: dict[str, NumberValue], within: bool) -> None:
    """``_within`` is false where the working divides by 0, true where every value fits."""
    assert generator._within(DIFFERENCE_DIVISOR, numbers, 100) is within


@pytest.mark.parametrize(
    ("expression", "numbers", "trivial"),
    [
        ("a ÷ b", {"a": 5, "b": 5}, True),
        ("a * b ÷ c", {"a": 54, "b": 8, "c": 8}, True),
        ("(a ÷ b) * c", {"a": 35, "b": 7, "c": 7}, True),
        ("c * (a ÷ b)", {"a": 35, "b": 7, "c": 7}, True),
        ("a + b ÷ c", {"a": 2, "b": 6, "c": 6}, True),
        ("a * b - c", {"a": 3, "b": 4, "c": 5}, False),
        ("a * b ÷ c", {"a": 54, "b": 8, "c": 4}, False),
        ("a", {"a": 2}, False),
    ],
)
def test_a_step_is_trivial_when_a_division_comes_to_1_or_undoes_a_multiplication(
    expression: str, numbers: dict[str, NumberValue], trivial: bool
) -> None:
    """
    ``_trivial`` is true for a division coming to 1 or undoing a multiplication by the same
    number, anywhere in the expression.
    """
    assert generator._trivial(parse(expression), numbers) is trivial


def test_filled_puts_numbers_and_the_story_s_variable_in() -> None:
    """``_filled`` writes each slot's number and the story's variable for the unknown."""
    assert generator._filled(parse("2 * a - x"), "p", {"a": 5}) == parse("2 * 5 - p")


@pytest.mark.parametrize(
    ("left", "right", "kinds"),
    [
        (
            "3 * p - 10",
            "47",
            [
                [],
                ["3 * (p - 10) = 47"],
                ["(3 + p) - 10 = 47"],
                ["3 * p + 10 = 47"],
                ["3 ÷ p - 10 = 47"],
                ["10 * p - 3 = 47"],
                ["p = 3 * 47 - 10"],
            ],
        ),
        (
            "127",
            "55 + 31 + m",
            [
                ["127 = 55 + 31 - m"],
                ["127 = 55 + (31 + m)"],
                [],
                ["127 = 55 + 31 - m"],
                ["127 = 55 - 31 + m"],
                ["127 = 31 + 55 + m"],
                ["m = 55 + 31 + 127"],
            ],
        ),
        (
            "s",
            "(95 - 15) ÷ 4",
            [
                [],
                ["s = 95 - 15 ÷ 4"],
                [],
                ["s = (95 - 15) * 4"],
                ["s = (95 + 15) ÷ 4"],
                ["s = (95 - 4) ÷ 15", "s = (4 - 15) ÷ 95", "s = (15 - 95) ÷ 4"],
            ],
        ),
    ],
)
def test_mistaken_equations_are_the_mistakes_students_make_by_kind(
    monkeypatch: pytest.MonkeyPatch, left: str, right: str, kinds: list[list[str]]
) -> None:
    """
    ``_mistaken_equations`` returns, by kind: the sign at the variable flipped, the grouping
    moved, + for x grouped, the last sign flipped, another sign flipped, two numbers swapped,
    and for a total alone, the variable and the total swapped.

    - ``random.shuffle``: reverses.
    """
    reverse_shuffle(monkeypatch)
    mistaken = generator._mistaken_equations(equation(left, right))
    assert [[_written(each) for each in kind] for kind in mistaken] == kinds


@pytest.mark.parametrize(
    ("left", "right", "answer", "wrong"),
    [
        ("3 * p - 10", "47", 19, ["3 ÷ p - 10 = 47", "10 * p - 3 = 47", "10 ÷ p - 3 = 47"]),
        (
            "s",
            "(95 - 15) ÷ 4",
            20,
            ["s = (95 - 15) * 4", "s = (95 - 15) - 4", "s = (95 - 15) + 4"],
        ),
        (
            "c",
            "3 * 8 - (2 + 7)",
            15,
            ["c = 3 * 8 + (2 + 7)", "c = (3 + 8) - (2 + 7)", "c = (3 + 8) + (2 + 7)"],
        ),
    ],
)
def test_wrong_equations_are_a_square_of_mistakes_or_spares(
    monkeypatch: pytest.MonkeyPatch, left: str, right: str, answer: int, wrong: list[str]
) -> None:
    """
    ``_wrong_equations`` returns a square, a mistake in the signs, another elsewhere and both,
    or where none can be made, three from the spare mistakes.

    - ``random.shuffle``: reverses.
    - ``random.sample``: takes the first.
    """
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    problem = generator._Problem(WORDED, equation(left, right), answer)
    found = generator._wrong_equations(problem, generator._Style())
    assert [_written(each) for each in found] == wrong


@pytest.mark.parametrize(
    ("left", "right", "answer", "message"),
    [("x", "4 + 3", 7, "Too few wrong equations for x = 4 + 3.")],
)
def test_wrong_equations_errors(
    monkeypatch: pytest.MonkeyPatch, left: str, right: str, answer: int, message: str
) -> None:
    """
    ``_wrong_equations`` raises ``ValueError`` where too few wrong equations can be made.

    - ``random.shuffle``: reverses.
    - ``random.sample``: takes the first.
    """
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    problem = generator._Problem(WORDED, equation(left, right), answer)
    with pytest.raises(ValueError) as error:
        generator._wrong_equations(problem, generator._Style())
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("left", "right", "signs", "answer", "square"),
    [
        (
            "3 * p - 10",
            "47",
            (MULTIPLY, SUBTRACT),
            19,
            ((DIVIDE, SUBTRACT), (MULTIPLY, ADD), (DIVIDE, ADD)),
        ),
        (
            "c",
            "3 * 8 - (2 + 7)",
            (MULTIPLY, SUBTRACT, ADD),
            15,
            ((MULTIPLY, ADD, ADD), (MULTIPLY, SUBTRACT, SUBTRACT), (MULTIPLY, ADD, SUBTRACT)),
        ),
        ("x", "4 + 3", (ADD,), 7, None),
    ],
)
def test_sign_square_changes_one_sign_another_and_both(
    monkeypatch: pytest.MonkeyPatch,
    left: str,
    right: str,
    signs: tuple[Operation, ...],
    answer: int,
    square: tuple[tuple[Operation, ...], ...] | None,
) -> None:
    """
    ``_sign_square`` returns one sign changed, another and both, the changes students make
    first first; ``None`` with one sign.

    - ``random.shuffle``: reverses.
    - ``random.sample``: takes the first.
    """
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    assert generator._sign_square(equation(left, right), signs, answer) == square


def test_boxes_with_one_sign_take_the_one_sign_changes_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With one sign, no square: the wrong signs are the changes students make first (x and - for
    +), then the rest (÷), before the choices are shuffled.

    - ``random.shuffle``: reverses.
    - ``random.random``: always 0.99, so the sides aren't swapped and no groups added.
    """
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    problem = generator._Problem(WORDED, equation("x", "4 + 3"), 7)
    question = generator._boxes_question(problem, True, True)
    assert question.response == MultipleChoice(
        options=((DIVIDE,), (SUBTRACT,), (MULTIPLY,), (ADD,)), correct_indexes=frozenset({3})
    )


@pytest.mark.parametrize(
    ("left", "right", "signs", "answer", "holds"),
    [
        ("x", "8 ÷ (4 - 4)", (DIVIDE, SUBTRACT), 2, False),
        ("3 * p - 10", "47", (MULTIPLY, SUBTRACT), 19, True),
        ("3 * p - 10", "47", (MULTIPLY, ADD), 19, False),
    ],
)
def test_filled_holds_only_where_the_signs_solve_it(
    left: str, right: str, signs: tuple[Operation, ...], answer: int, holds: bool
) -> None:
    """``_filled_holds`` is true where the signs make it hold; false for a division by 0."""
    assert generator._filled_holds(equation(left, right), signs, answer) is holds


def test_with_signs_reads_the_new_signs_by_the_order_of_operations() -> None:
    """``_with_signs`` writes the new signs in and reads the text back: 47 x 7 + 211."""
    shown = generator._with_signs(equation("x", "47 + 7 * 211"), (MULTIPLY, ADD))
    assert shown == equation("x", "47 * 7 + 211")


@pytest.mark.parametrize(
    ("left", "right", "answer", "wrong"),
    [
        ("3 * p - 10", "47", 19, [131, 5, 54, 57]),
        ("c", "3 * 8 - (2 + 7)", 15, [33, 2, 24, 29, 11, 9, 51, 6]),
        ("127", "55 + 31 + m", 41, [213, 103]),
        (
            "t",
            "5 * 16.95 + 7.50",
            Decimal("92.25"),
            [
                Decimal("54.45"),
                Decimal("77.25"),
                Decimal("29.45"),
                Decimal("122.25"),
                Decimal("91.00"),
                Decimal("24.45"),
                Decimal("84.75"),
                Decimal("12.50"),
            ],
        ),
    ],
)
def test_wrong_values_are_the_values_mistakes_come_to(
    monkeypatch: pytest.MonkeyPatch,
    left: str,
    right: str,
    answer: NumberValue,
    wrong: list[NumberValue],
) -> None:
    """
    ``_wrong_values`` returns the values mistakes working out or backwards come to, then the
    mistaken equations' variable values, a kind at a time, each above 0, whole or in whole
    cents, and once.

    - ``random.shuffle``: reverses.
    """
    reverse_shuffle(monkeypatch)
    problem = generator._Problem(WORDED, equation(left, right), answer)
    assert generator._wrong_values(problem) == wrong


@pytest.mark.parametrize(
    ("answer", "wrong", "rank", "highest", "ranked"),
    [
        (20, [5, 30, 25, 10], 2, 100, (5, 10, 30)),
        (3, [10, 12, 14], 3, 100, (2, 1, 4)),
        (95, [], 0, 97, (96, 97, 94)),
    ],
)
def test_ranked_puts_rank_wrong_values_below_the_answer_filling_in_near_ones(
    monkeypatch: pytest.MonkeyPatch,
    answer: int,
    wrong: list[int],
    rank: int,
    highest: int,
    ranked: tuple[int, ...],
) -> None:
    """
    ``_ranked`` takes ``rank`` wrong values below the answer and the rest above; where a side is
    short, values near the answer fill in, below while above 0, above while within ``highest``.

    - ``random.sample``: takes the first, so the nearest fill in first.
    """
    sample_first(monkeypatch)
    assert generator._ranked(answer, wrong, rank, highest) == ranked


@pytest.mark.parametrize(
    ("left", "right", "swapped", "implied", "groups", "written"),
    [
        ("p", "6 * 3 + 5", False, True, False, "p = 6(3) + 5"),
        ("p", "6 * 3 + 5", False, False, True, "p = (6 * 3) + 5"),
        ("p", "6 * 3 + 5", True, False, False, "6 * 3 + 5 = p"),
        ("p", "6 * 3 + 5", True, True, True, "6(3) + 5 = p"),
        ("p", "3 * (47 - 31)", False, True, False, "p = 3(47 - 31)"),
        ("p", "(47 - 31) * 3", False, True, False, "p = (47 - 31) * 3"),
        ("3 * p - 10", "47", False, True, False, "3 * p - 10 = 47"),
        ("3 * p - 10", "47", False, False, True, "(3 * p) - 10 = 47"),
        ("p", "(c + 3) * 2 - 4", False, False, True, "p = [(c + 3) * 2] - 4"),
        ("z", "18 * 4 + 6 ÷ 2", False, False, True, "z = (18 * 4) + (6 ÷ 2)"),
        ("p", "18 * 4 * 2", False, True, False, "p = 18(4) * 2"),
    ],
)
def test_styled_writes_an_equation_in_the_question_s_style(
    left: str, right: str, swapped: bool, implied: bool, groups: bool, written: str
) -> None:
    """
    ``_styled`` swaps the sides, leaves out x before a group or between numbers (never after a
    group or beside a variable), and puts ( ) around a x or ÷ added or subtracted, as the style
    says.
    """
    style = generator._Style(swapped=swapped, implied=implied, groups=groups)
    styled = generator._styled(equation(left, right), style)
    assert styled is not None
    assert _written(styled) == written


def test_styled_is_none_for_an_equation_whose_text_reads_back_as_another() -> None:
    """``_styled`` returns ``None`` where the text wouldn't read back as the equation."""
    assert generator._styled(UNREADABLE, generator._Style()) is None


@pytest.mark.parametrize(
    ("shown", "message"),
    [(UNREADABLE, f"The equation {UNREADABLE} can't be written.")],
)
def test_styled_equation_errors(shown: Equation, message: str) -> None:
    """``_styled_equation`` raises ``ValueError`` where even the plain style can't write it."""
    with pytest.raises(ValueError) as error:
        generator._styled_equation(shown, generator._Style())
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("left", "right", "variable_value"),
    [
        ("3 * p - 10", "47", 19),
        ("47", "3 * p - 10", 19),
        ("c", "3 * 8 - (2 + 7)", 15),
        ("12", "3 * 4", None),
        ("12 ÷ p", "0", None),
    ],
)
def test_variable_value_solves_the_equation(
    left: str, right: str, variable_value: NumberValue | None
) -> None:
    """
    ``_variable_value`` returns the value that makes the equation hold, on either side; ``None``
    with no variable or a division by 0.
    """
    assert generator._variable_value(equation(left, right)) == variable_value


@pytest.mark.parametrize(
    ("left", "right", "message"),
    [("p", "4", "The equation has no operations.")],
)
def test_expression_side_errors(left: str, right: str, message: str) -> None:
    """``_expression_side`` raises ``ValueError`` for an equation with no operations."""
    with pytest.raises(ValueError) as error:
        generator._expression_side(equation(left, right))
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("wrong", "uncentred"),
    [
        (["9 + 3", "2 + 9", "2 - 3"], ["x = 9 + 3", "x = 2 + 9", "x = 2 - 3"]),
        (["9 + 3", "2 + 9", "2 - 3", "9"], ["x = 9 + 3", "x = 2 + 9", "x = 9"]),
    ],
)
def test_uncentred_takes_three_of_which_one_is_as_like_the_rest_as_the_answer(
    wrong: list[str], uncentred: list[str]
) -> None:
    """
    ``_uncentred`` takes the first three of which one is written as like the rest as x = 2 + 3
    is, else the first three.
    """
    found = generator._uncentred(equation("x", "2 + 3"), [equation("x", each) for each in wrong])
    assert [_written(each) for each in found] == uncentred


@pytest.mark.parametrize(
    ("symbols", "drawn", "brackets"),
    [
        (GroupSymbols.BRACKETS, 0.6, True),
        (GroupSymbols.PARENTHESES, 0.4, False),
        (GroupSymbols.MIXED, 0.4, True),
        (GroupSymbols.MIXED, 0.6, False),
    ],
)
def test_brackets_as_the_symbols_say_or_half_the_time_for_mixed(
    monkeypatch: pytest.MonkeyPatch, symbols: GroupSymbols, drawn: float, brackets: bool
) -> None:
    """
    ``_brackets`` is true for brackets, false for parentheses, and for mixed when the draw is
    under a half.

    - ``random.random``: returns ``drawn``.
    """
    random_always_returns(monkeypatch, drawn)
    assert generator._brackets(symbols) is brackets


@pytest.mark.parametrize(
    ("question_type", "multiple_choice", "text", "shown", "answer", "options", "correct"),
    [
        (
            QuestionType.EQUATION,
            False,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            None,
            "(s + 2) * 2 = 8",
            [],
            set(),
        ),
        (
            QuestionType.EQUATION,
            True,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            None,
            "(s + 2) * 2 = 8",
            ["s = (8 - 2) * 2", "s = (8 + 2) * 2", "(s - 2) * 2 = 8", "(s + 2) * 2 = 8"],
            {3},
        ),
        (
            QuestionType.OPERATION_BOXES,
            False,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "+, *",
            [],
            set(),
        ),
        (
            QuestionType.OPERATION_BOXES,
            True,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "+, *",
            ["-, ÷", "+, ÷", "-, *", "+, *"],
            {3},
        ),
        (
            QuestionType.RESULT_EXPRESSION,
            False,
            "A red rope is 2 feet long. A blue rope is 2 times as long as the red rope. A green "
            "rope is 2 feet shorter than the blue rope.",
            None,
            "2 * 2 - 2",
            [],
            set(),
        ),
        (
            QuestionType.RESULT_EXPRESSION,
            True,
            "A red rope is 2 feet long. A blue rope is 2 times as long as the red rope. A green "
            "rope is 2 feet shorter than the blue rope.",
            None,
            "2 * 2 - 2",
            ["2 ÷ 2 + 2", "2 * 2 * 2", "2 * 2 + 2", "2 * 2 - 2"],
            {3},
        ),
        (QuestionType.VALUE, False, None, "(s + 2) * 2 = 8", "2", [], set()),
        (QuestionType.VALUE, True, None, "(s + 2) * 2 = 8", "2", ["1", "6", "20", "2"], {3}),
        (
            QuestionType.STORY_VALUE,
            False,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "2",
            [],
            set(),
        ),
        (
            QuestionType.STORY_VALUE,
            True,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "2",
            ["1", "6", "20", "2"],
            {3},
        ),
        (
            QuestionType.WRITE_AND_SOLVE,
            False,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "2",
            [],
            set(),
        ),
        (
            QuestionType.WRITE_AND_SOLVE,
            True,
            "Each of 2 vans carried s students and 2 teachers. There were 8 people in the vans in "
            "all.",
            "(s + 2) * 2 = 8",
            "2",
            ["1", "6", "20", "2"],
            {3},
        ),
    ],
)
def test_a_scripted_question_tells_the_last_story_with_its_lowest_numbers(
    monkeypatch: pytest.MonkeyPatch,
    question_type: QuestionType,
    multiple_choice: bool,
    text: str | None,
    shown: str | None,
    answer: str,
    options: list[str],
    correct: set[int],
) -> None:
    """
    A question drawn under scripted draws tells the last story that fits two operations with the
    variable inside (the result expression's, alone), every drawn number 2, and its lettered
    choices are the wrong ones reversed, the answer last.

    - ``random.shuffle``: reverses.
    - ``random.sample``: takes the first.
    - ``random.choice``: takes the last.
    - ``random.random``: always 0.99: no cents, swaps, left-out x or added groups.
    - ``random.randint``: returns the low bound.
    - ``random.randrange``: returns 1, one wrong value below the answer.
    """
    _scripted(monkeypatch)
    randrange_returns(monkeypatch, [1])
    (question,) = generate_word_problem_equation_questions(
        1, [question_type], WHOLE_INSIDE_2, multiple_choice=multiple_choice
    )
    data = question.data
    response = question.response
    written = (
        None if isinstance(data, ValueQuestionData) else data.story.text,
        None
        if isinstance(data, EquationQuestionData | ResultExpressionQuestionData)
        else _written(data.equation),
        _plain(option_text(data.answer, brackets=True)),
        [_plain(option_text(each, brackets=True)) for each in getattr(response, "options", ())],
        set(getattr(response, "correct_indexes", ())),
    )
    assert written == (text, shown, answer, options, correct)


def test_a_sheet_tells_each_story_that_fits_before_telling_one_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Four questions on three stories that fit tell each once, then the first again.

    - ``random.shuffle``: reverses.
    - ``random.sample``: takes the first.
    - ``random.choice``: takes the last story not yet told, then the last.
    - ``random.random``: always 0.99.
    - ``random.randint``: returns the low bound.
    """
    _scripted(monkeypatch)
    questions = generate_word_problem_equation_questions(
        4,
        [QuestionType.VALUE],
        SheetSettings(operations=(4,), variable_places=(VariablePlace.INSIDE,)),
    )
    shown = [each.data for each in questions if isinstance(each.data, ValueQuestionData)]
    assert [_written(each.equation) for each in shown] == [
        "(c + 2) * 2 - 2 * 2 = 4",
        "2 * (p - 2) + 2 * 2 = 6",
        "16 = 2 * 2 + 5 * 2 + k",
        "(c + 2) * 2 - 2 * 2 = 4",
    ]
