"""
Random generation of odd and even questions: counting and pairing pictures, base-ten blocks, and
exams' ways of asking about numbers, each written or with lettered choices whose wrong answers
come from the mistakes students make.
"""

import random
from collections.abc import Sequence

from core.base_ten_blocks import LARGEST_BLOCKS_NUMBER
from core.drawn_objects import DrawnObject
from core.names import NAMES, NameDealer
from core.odd_even.contexts import NUMBERED_STORIES, PAIR_STORIES
from core.odd_even.data import (
    BlocksQuestionData,
    CountPictureQuestionData,
    DrawQuestionData,
    MissingDigitQuestionData,
    OddEvenQuestion,
    PairsAnswer,
    Parity,
    ParityAnswer,
    QuestionType,
    RowQuestionData,
    Statement,
    StatementQuestionData,
    StoryQuestionData,
    WhichListQuestionData,
    WhichNumberQuestionData,
    WhichPictureQuestionData,
    Wording,
    parity,
)
from core.question import FreeResponse, MultipleChoice, Question, multiple_choice

LARGEST_NUMBER = 999  # the default largest number on a sheet
# The smallest largest number a sheet takes: a statement's number needs a tens digit for its
# wrong reasons, and base-ten blocks a rod
SMALLEST_LARGEST = 10
# The smallest largest number a missing digit allows, so that every digit can go in the box
MISSING_DIGIT_LARGEST = 19
PICTURE_COUNTS = (2, 40)  # the fewest and most objects in a picture, as a page fits them
SMALLEST_BLOCKS = 10  # base-ten blocks show at least one rod
SMALLEST_STORY = 6  # the smallest group in a pair story
WRONG_OPTIONS = 3  # beside the right option, in a multiple-choice question
PICTURES = 4  # the pictures to choose from
WRITTEN_PICTURES_ASKED = (1, 2, 3)  # of a written question's pictures, those to circle
ROW_LENGTH = 10  # the numbers in a row to circle even or odd under
WRITTEN_NUMBERS = 6  # the numbers a written "which number" question shows
WRITTEN_ASKED = (2, 3, 4)  # of those, the ones to circle
LIST_LENGTH = 6  # the numbered objects in a picture, as every numbered story's "six" says
LIST_ASKED = (2, 3, 4)  # of those, the ones with the asked parity
PAIRED_SHARE = 0.5  # of "which picture" questions, those with every picture in two rows
DISGUISED_SHARE = 0.5  # of right numbers, those whose other digits all have the other parity
ZERO_SHARE = 1 / 3  # of rows, number questions and lists, those with 0 in, when 0 is allowed
# A number's digit count is one fewer when fewer numbers than this up to the largest have it,
# so that every ones digit can end a number of that many digits
SAME_DIGITS = 10
DIVISORS = (3, 5, 9, 10)  # the other divisors a wrong statement's reason names
DISTINCT_TRIES = 50  # draws for a question that doesn't repeat one already on the sheet

ASKED = tuple(Parity)  # what a question asks for, each with even chance
DIGITS = {Parity.EVEN: (0, 2, 4, 6, 8), Parity.ODD: (1, 3, 5, 7, 9)}
OTHER = {Parity.EVEN: Parity.ODD, Parity.ODD: Parity.EVEN}
# Objects to count, one kind to a picture: every kind
PICTURE_KINDS = tuple(DrawnObject)
# Objects to draw: simple shapes a student can draw
DRAW_KINDS = (DrawnObject.COUNTER, DrawnObject.BALL, DrawnObject.STAR)


def generate_odd_even_questions(
    count: int,
    question_types: Sequence[QuestionType],
    *,
    largest_number: int = LARGEST_NUMBER,
    include_zero: bool = False,
    multiple_choice: bool = False,
) -> list[OddEvenQuestion]:
    """
    Generate ``count`` questions, shared evenly among ``question_types``, then shuffled. Every
    number is at most ``largest_number``, and each picture keeps to its own limit below it: at
    most ``PICTURE_COUNTS``' largest objects, and base-ten blocks up to
    ``LARGEST_BLOCKS_NUMBER``. With ``include_zero``, ``ZERO_SHARE`` of rows, number questions
    and lists of numbers on objects that can carry it have 0 in them. No question repeats one
    already on the sheet unless the numbers leave no other.

    Each is written, or with ``multiple_choice``, has lettered choices where its type has them,
    as each type's function describes.

    Raises ``ValueError`` if ``question_types`` is empty, if ``largest_number`` is below
    ``SMALLEST_LARGEST``, or below ``MISSING_DIGIT_LARGEST`` with missing digits asked.
    """
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if largest_number < SMALLEST_LARGEST:
        raise ValueError(
            f"The largest number must be at least {SMALLEST_LARGEST}, not {largest_number}."
        )
    if QuestionType.MISSING_DIGIT in question_types and largest_number < MISSING_DIGIT_LARGEST:
        raise ValueError(
            f"A missing digit needs a largest number of at least {MISSING_DIGIT_LARGEST}, so "
            f"that every digit can go in the box, not {largest_number}."
        )
    names = NameDealer(NAMES)
    types = [question_types[index % len(question_types)] for index in range(count)]
    random.shuffle(types)
    questions: list[OddEvenQuestion] = []
    for question_type in types:
        args = (question_type, largest_number, include_zero, multiple_choice, names)
        question = _question(*args)
        for _ in range(DISTINCT_TRIES):
            if question.data not in (each.data for each in questions):
                break
            question = _question(*args)
        questions.append(question)
    return questions


def _question(
    question_type: QuestionType, largest: int, zero: bool, choices: bool, names: NameDealer
) -> OddEvenQuestion:
    """Make a question of ``question_type``, with lettered choices if ``choices`` is set."""
    match question_type:
        case QuestionType.PAIR_UP:
            return _count_picture_question(largest, paired=False)
        case QuestionType.IN_PAIRS:
            return _count_picture_question(largest, paired=True)
        case QuestionType.DRAW:
            return _draw_question(largest)
        case QuestionType.BLOCKS:
            return _blocks_question(largest)
        case QuestionType.WHICH_PICTURE:
            return _which_picture_question(largest, choices)
        case QuestionType.ROW:
            return _row_question(largest, zero)
        case QuestionType.STATEMENT:
            return _statement_question(largest, choices)
        case QuestionType.WHICH_NUMBER:
            return _which_number_question(largest, zero, choices)
        case QuestionType.WHICH_LIST:
            return _which_list_question(largest, zero, choices, names)
        case QuestionType.MISSING_DIGIT:
            return _missing_digit_question(largest, choices)
        case QuestionType.STORY:
            return _story_question(largest, choices, names)


def _picture_counts(largest: int) -> range:
    """Return the counts a picture can show: ``PICTURE_COUNTS``, at most ``largest``."""
    fewest, most = PICTURE_COUNTS
    return range(fewest, min(largest, most) + 1)


def _count_picture_question(largest: int, paired: bool) -> OddEvenQuestion:
    """Make a picture of objects of one kind, loose or ``paired``, to count and call even or
    odd."""
    count = random.choice(_picture_counts(largest))
    kind = random.choice(PICTURE_KINDS)
    data = CountPictureQuestionData(kind, count, paired, (count, parity(count)))
    return Question(data, FreeResponse())


def _draw_question(largest: int) -> OddEvenQuestion:
    """Ask for a number of counters, or of a simple object, drawn in pairs."""
    count = random.choice(_picture_counts(largest))
    data = DrawQuestionData(random.choice(DRAW_KINDS), count, parity(count))
    return Question(data, FreeResponse())


def _blocks_question(largest: int) -> OddEvenQuestion:
    """Show a number as base-ten blocks, from ``SMALLEST_BLOCKS`` up to the blocks' limit."""
    number = random.randint(SMALLEST_BLOCKS, min(largest, LARGEST_BLOCKS_NUMBER))
    return Question(BlocksQuestionData(number, (number, parity(number))), FreeResponse())


def _which_picture_question(largest: int, choices: bool) -> OddEvenQuestion:
    """
    Make ``PICTURES`` pictures of objects of one kind, with different counts, all loose or with
    chance ``PAIRED_SHARE`` all in two rows. With ``choices``, exactly one count is of the asked
    parity; written, ``WRITTEN_PICTURES_ASKED`` of them, each number with even chance. Counts
    are drawn at random, so the right picture's count is as likely as any to be the largest or
    the smallest.
    """
    counts = _picture_counts(largest)
    asked = random.choice(ASKED)
    right = 1 if choices else random.choice(WRITTEN_PICTURES_ASKED)
    shown = random.sample(_of_parity(counts, asked), right)
    shown += random.sample(_of_parity(counts, OTHER[asked]), PICTURES - right)
    random.shuffle(shown)
    answer = tuple(index for index, each in enumerate(shown) if parity(each) is asked)
    paired = random.random() < PAIRED_SHARE
    data = WhichPictureQuestionData(
        random.choice(PICTURE_KINDS), tuple(shown), paired, asked, answer
    )
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, MultipleChoice(data.counts, frozenset(answer)))


def _row_question(largest: int, zero: bool) -> OddEvenQuestion:
    """
    Make a row of ``ROW_LENGTH`` different numbers from 1 to ``largest``, drawn at random, with
    0 in place of one of them with chance ``ZERO_SHARE`` when ``zero`` is set.
    """
    numbers = random.sample(range(1, largest + 1), ROW_LENGTH)
    if zero and random.random() < ZERO_SHARE:
        numbers[random.randrange(ROW_LENGTH)] = 0
    row = tuple(numbers)
    return Question(RowQuestionData(row, tuple(parity(each) for each in row)), FreeResponse())


def _statement_question(largest: int, choices: bool) -> OddEvenQuestion:
    """
    Ask whether a number from 10 to ``largest`` is even or odd, and why. With ``choices``, the
    options are the true statement and three of ``_wrong_statements``, two of the four saying
    even and two odd, as exams' are.
    """
    number = random.randint(SMALLEST_LARGEST, largest)
    data = StatementQuestionData(number, parity(number))
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((_true_statement(number),), _wrong_statements(number)))


def _true_statement(number: int) -> Statement:
    """Return a true statement about ``number``: its parity, from its ones digit or from 2, in
    either wording."""
    kind = parity(number)
    even = kind is Parity.EVEN
    return random.choice(
        (
            Statement(kind, 0, 2, even, Wording.PARITY),
            Statement(kind, 0, 2, even, Wording.DIVISIBLE),
            Statement(kind, None, 2, even, Wording.DIVISIBLE),
            Statement(kind, None, 2, even, Wording.DIVIDED),
        )
    )


def _wrong_statements(number: int) -> tuple[Statement, ...]:
    """
    Return three wrong statements about ``number``, at least 10: one with its right parity, and
    two with the other, each kind drawn from those the number's digits allow.

    Saying the right parity:
    - the digit in another place, a true fact that agrees ("odd because the digit in the
      hundreds place is not divisible by 2", for 125);
    - the digit in another place, a false fact ("even because the digit in the tens place is
      even", for 34);
    - the ones digit or 2, a false fact ("odd because it can be divided by 2 evenly", for 27).

    Saying the other parity:
    - the digit in another place, a true fact ("odd because the digit in the hundreds place is
      odd", for 510);
    - another divisor, a true fact where one divides the number ("even because it is divisible
      by 5", for 125), else a false one;
    - the ones digit or 2, a false fact that agrees ("even because the digit in the ones place
      is even", for 27);
    - the ones digit or 2, a true fact read backwards ("even because it is not divisible by 2",
      for 27).

    So most questions have a wrong choice citing the ones digit or 2, as the right one does.
    """
    kind = parity(number)
    other = OTHER[kind]
    places = list(enumerate(map(int, reversed(str(number)))))[1:]
    same = [place for place, digit in places if parity(digit) is kind]
    different = [place for place, digit in places if parity(digit) is other]
    right_parity = [_rule_claim(kind, divisible=other is Parity.EVEN)]
    other_parity = [
        _divisor_claim(number, other),
        _rule_claim(other, divisible=other is Parity.EVEN),
        _rule_claim(other, divisible=kind is Parity.EVEN),
    ]
    if same:
        right_parity.append(_digit_claim(kind, random.choice(same), kind))
    if different:
        right_parity.append(_digit_claim(kind, random.choice(different), kind))
        other_parity.append(_digit_claim(other, random.choice(different), other))
    return (random.choice(right_parity), *random.sample(other_parity, 2))


def _digit_claim(says: Parity, place: int, digit_is: Parity) -> Statement:
    """Return a statement saying ``says``, because the digit in ``place`` is ``digit_is``, in
    either wording."""
    wording = random.choice((Wording.PARITY, Wording.DIVISIBLE))
    return Statement(says, place, 2, digit_is is Parity.EVEN, wording)


def _rule_claim(says: Parity, divisible: bool) -> Statement:
    """Return a statement saying ``says``, because the ones digit or the number is
    ``divisible`` by 2 or not, in any wording."""
    return random.choice(
        (
            Statement(says, 0, 2, divisible, Wording.PARITY),
            Statement(says, 0, 2, divisible, Wording.DIVISIBLE),
            Statement(says, None, 2, divisible, Wording.DIVISIBLE),
            Statement(says, None, 2, divisible, Wording.DIVIDED),
        )
    )


def _divisor_claim(number: int, says: Parity) -> Statement:
    """Return a statement saying ``says``, because ``number`` is divisible by one of
    ``DIVISORS`` that divides it, or when none does, by any of them."""
    dividing = [divisor for divisor in DIVISORS if number % divisor == 0]
    divisor = random.choice(dividing or DIVISORS)
    return Statement(says, None, divisor, True, random.choice((Wording.DIVISIBLE, Wording.DIVIDED)))


def _which_number_question(largest: int, zero: bool, choices: bool) -> OddEvenQuestion:
    """
    Ask which numbers are even, or odd. With ``choices``, four numbers, exactly one right;
    written, ``WRITTEN_NUMBERS``, ``WRITTEN_ASKED`` of them right. All have the same number of
    digits, as exams' do, and different ones digits.

    The right numbers' other digits all have the other parity with chance ``DISGUISED_SHARE``
    (205, for "which is odd?"); one wrong number, or written, one or two, has its other digits
    all of the asked parity (350), so the first digit doesn't decide. With ``zero``, and chance
    ``ZERO_SHARE``, 0 takes the place of a number drawn at random, if that number is even: so 0
    is right as often as any even number, not whenever it is shown.
    """
    digits = _digit_count(largest)
    asked = random.choice(ASKED)
    other = OTHER[asked]
    right = 1 if choices else random.choice(WRITTEN_ASKED)
    wrong = (1 + WRONG_OPTIONS if choices else WRITTEN_NUMBERS) - right
    traps = 1 if choices else random.choice((1, 2))
    rights = [
        _number(digits, ones, largest, other if random.random() < DISGUISED_SHARE else None)
        for ones in random.sample(_ones_digits(asked, digits), right)
    ]
    wrongs = [
        _number(digits, ones, largest, asked if index < traps else None)
        for index, ones in enumerate(random.sample(_ones_digits(other, digits), wrong))
    ]
    numbers = rights + wrongs
    random.shuffle(numbers)
    place = random.randrange(len(numbers))
    if zero and random.random() < ZERO_SHARE and parity(numbers[place]) is Parity.EVEN:
        numbers[place] = 0
    answer = tuple(number for number in numbers if parity(number) is asked)
    data = WhichNumberQuestionData(tuple(numbers), asked, answer)
    if not choices:
        return Question(data, FreeResponse())
    indexes = frozenset(index for index, number in enumerate(numbers) if parity(number) is asked)
    return Question(data, MultipleChoice(data.numbers, indexes))


def _which_list_question(
    largest: int, zero: bool, choices: bool, names: NameDealer
) -> OddEvenQuestion:
    """
    Make six numbered objects from a story, ``LIST_ASKED`` of them with the asked parity, each
    count with even chance; the others have every digit but the ones of the asked parity (10,
    52 and 50, for "odd"), so a student reading the tens digit picks them. The numbers have
    different ones digits, each its own number of digits, at most ``largest`` and the story's
    limit. With ``zero``, when the objects can carry it, and chance ``ZERO_SHARE``, 0 takes the
    place of a right number when even is asked, else of a wrong one.

    With ``choices``, the options are the right list and three wrong ones from
    ``_wrong_lists``.
    """
    story = random.choice(NUMBERED_STORIES)
    limit = min(largest, story.largest)
    asked = random.choice(ASKED)
    other = OTHER[asked]
    right = random.choice(LIST_ASKED)
    rights = [
        _number(_list_digits(limit, ones), ones, limit)
        for ones in random.sample(DIGITS[asked], right)
    ]
    traps = [
        _number(_list_digits(limit, ones), ones, limit, asked)
        for ones in random.sample(DIGITS[other], LIST_LENGTH - right)
    ]
    if zero and story.zero and random.random() < ZERO_SHARE:
        if asked is Parity.EVEN:
            rights[0] = 0
        else:
            traps[-1] = 0
    numbers = rights + traps
    random.shuffle(numbers)
    answer = tuple(sorted(rights))
    data = WhichListQuestionData(story, names.take(1)[0], tuple(numbers), asked, answer)
    if not choices:
        return Question(data, FreeResponse())
    return Question(data, multiple_choice((answer,), _wrong_lists(rights, traps)))


def _wrong_lists(rights: Sequence[int], traps: Sequence[int]) -> tuple[tuple[int, ...], ...]:
    """
    Return three different wrong lists from exams' models and their kin, each ascending: the
    right numbers and a trap; one right number and two traps; one right number and every trap;
    the right numbers but one; the right numbers but one, and a trap; every trap.
    """
    one, *rest = random.sample(list(rights), len(rights))
    first, second, *_ = random.sample(list(traps), len(traps))
    made = [
        (*rights, first),
        (one, first, second),
        (one, *traps),
        tuple(rest),
        (*rest, first),
        tuple(traps),
    ]
    lists = list(dict.fromkeys(tuple(sorted(each)) for each in made))
    return tuple(random.sample(lists, WRONG_OPTIONS))


def _missing_digit_question(largest: int, choices: bool) -> OddEvenQuestion:
    """
    Ask for a ones digit that makes a number even, or odd: the number's other digits are those of
    a number from 1 to the largest that leaves room for every ones digit. With ``choices``, the
    options are one right digit and three of the other parity, in ascending order.
    """
    prefix = random.randint(1, (largest - 9) // 10)
    asked = random.choice(ASKED)
    data = MissingDigitQuestionData(prefix, asked, DIGITS[asked])
    if not choices:
        return Question(data, FreeResponse())
    right = random.choice(DIGITS[asked])
    options = tuple(sorted([right, *random.sample(DIGITS[OTHER[asked]], WRONG_OPTIONS)]))
    return Question(data, MultipleChoice(options, frozenset({options.index(right)})))


def _story_question(largest: int, choices: bool, names: NameDealer) -> OddEvenQuestion:
    """
    Make a pair story about a group of ``SMALLEST_STORY`` up to the story's limit and
    ``largest``, asking whether every one has a partner, or with even chance, whether any is left
    without one.

    With ``choices``, the options are, with even chance, yes or no with each parity as the
    reason, or yes or no with how the group splits into pairs, as ``_pairs_answers`` gives them.
    """
    story = random.choice(PAIR_STORIES)
    number = random.randint(SMALLEST_STORY, min(largest, story.largest))
    left_over = random.random() < 0.5
    odd = parity(number) is Parity.ODD
    data = StoryQuestionData(story, names.take(1)[0], number, left_over, odd == left_over)
    if not choices:
        return Question(data, FreeResponse())
    if random.random() < 0.5:
        right = ParityAnswer(data.answer, parity(number))
        wrong = tuple(
            answer
            for answer in (ParityAnswer(yes, kind) for yes in (True, False) for kind in Parity)
            if answer != right
        )
        return Question(data, multiple_choice((right,), wrong))
    right_pairs, *wrong_pairs = _pairs_answers(number, left_over)
    return Question(data, multiple_choice((right_pairs,), tuple(wrong_pairs)))


def _pairs_answers(number: int, left_over: bool) -> list[PairsAnswer]:
    """
    Return the right split of ``number`` into pairs, then three wrong ones, each with the yes or
    no its own split gives the question, asking whether any is ``left_over`` or whether every
    one has a partner.

    How many wrong splits have more pairs than the right one is drawn from 0 to 3 with even
    chance, so the right split is as likely to have the most or fewest pairs as to sit in the
    middle. Fewer pairs: pairing stopped one or two pairs early, the count still right (10
    pairs and 3 left over, or 9 and 5, for 23); a pair too few; a pair too few and the one left
    over dropped or added. More pairs: a pair or two too many; the count rounded up to the next
    even number (12 pairs, for 23), or for an even count, a pair too many and one left over.
    Then, with even chance, the one left over dropped or added (11 pairs, none left over) takes
    one wrong split's place.
    """
    pairs, left = divmod(number, 2)
    fewer = [(pairs - 1, left + 2), (pairs - 2, left + 4), (pairs - 1, left), (pairs - 1, 1 - left)]
    more = [(pairs + 1, left), (pairs + 2, left), (pairs + 1, 1 - left)]
    above = random.randint(0, WRONG_OPTIONS)
    wrong = random.sample(more, above) + random.sample(fewer, WRONG_OPTIONS - above)
    if random.random() < 0.5:
        wrong[random.randrange(WRONG_OPTIONS)] = (pairs, 1 - left)
    splits = [(pairs, left), *wrong]
    return [PairsAnswer((count > 0) == left_over, made, count) for made, count in splits]


def _of_parity(numbers: range, kind: Parity) -> range:
    """Return those of ``numbers``, a range with step 1, that are of parity ``kind``."""
    start = numbers.start if parity(numbers.start) is kind else numbers.start + 1
    return range(start, numbers.stop, 2)


def _digit_count(largest: int) -> int:
    """
    Return how many digits a number from 1 to ``largest``, drawn at random, has, or one fewer if
    fewer than ``SAME_DIGITS`` numbers up to ``largest`` have that many.
    """
    digits = len(str(random.randint(1, largest)))
    return digits - 1 if largest - 10 ** (digits - 1) + 1 < SAME_DIGITS else digits


def _list_digits(limit: int, ones: int) -> int:
    """Return a digit count for a numbered object ending in ``ones``, as ``_digit_count`` draws
    it, but at least 2 for a 0, which alone would be the number 0."""
    return max(_digit_count(limit), 2 if ones == 0 else 1)


def _ones_digits(kind: Parity, digits: int) -> tuple[int, ...]:
    """Return the ones digits of parity ``kind`` a number of ``digits`` digits can end in: 0
    ends only a longer one, as alone it is the number 0."""
    return tuple(digit for digit in DIGITS[kind] if digits > 1 or digit)


def _number(digits: int, ones: int, largest: int, others: Parity | None = None) -> int:
    """
    Return a random number of ``digits`` digits ending in ``ones``, at most ``largest``, with its
    other digits all of parity ``others`` if given and some such number is at most ``largest``,
    else any. A number of more than one digit never starts with 0.

    Raises ``ValueError`` if no number of ``digits`` digits ending in ``ones`` is at most
    ``largest``.
    """
    free = [range(1, 10), *[range(10)] * (digits - 2), (ones,)][-digits:]
    shaped = free
    if others is not None:
        allowed = DIGITS[others]
        shaped = [[d for d in allowed if d], *[allowed] * (digits - 2), (ones,)][-digits:]
    for digit_sets in (shaped, free):
        found = _number_with(digit_sets, largest)
        if found is not None:
            return found
    raise ValueError(f"No {digits}-digit number up to {largest} ends in {ones}.")


def _number_with(digit_sets: Sequence[Sequence[int]], largest: int) -> int | None:
    """
    Return a random number with each digit, first to last, from its set in ``digit_sets``, at
    most ``largest``, or ``None`` if there is none. Each digit is drawn from those that leave a
    way to finish the number under ``largest``, so no draw is ever undone.
    """
    limit = str(largest)
    if len(digit_sets) > len(limit):
        return None
    tight = len(digit_sets) == len(limit)  # whether the digits so far are the largest's
    drawn = 0
    for place, allowed in enumerate(digit_sets):
        options = list(allowed)
        if tight:
            cap = int(limit[place])
            smallest_rest = int("".join(str(min(each)) for each in digit_sets[place + 1 :]) or 0)
            room = smallest_rest <= int(limit[place + 1 :] or 0)
            options = [digit for digit in options if digit < cap or (digit == cap and room)]
        if not options:
            return None
        digit = random.choice(options)
        tight = tight and digit == int(limit[place])
        drawn = drawn * 10 + digit
    return drawn
