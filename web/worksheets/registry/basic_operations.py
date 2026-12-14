"""Options and PDF adapter for the ``basic_operations`` kind."""

from __future__ import annotations

from typing import Annotated, Any, BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.basic_operations.data import Operation, Unknown
from core.basic_operations.generator import (
    ANSWER_LIMIT_BOUNDS,
    DEFAULT_RANGES,
    MAXIMUM_OPERAND,
    OperandRanges,
    answer_bounds,
    count_possible_missing_number_questions,
    count_possible_questions,
    count_possible_sheet_questions,
    generate_basic_operation_questions,
    generate_missing_number_questions,
)
from core.basic_operations.regrouping import Regrouping
from core.basic_operations.representation import (
    OPERATION_NAMES,
    basic_operation_tile_question,
    missing_number_tile_question,
    number_range,
    number_text,
    operations_name,
    range_text,
)
from render.pdf.basic_operations_worksheet import (
    render_basic_operations_worksheet,
    render_missing_number_worksheet,
)
from render.pdf.self_check_tiles_worksheet import render_self_check_tiles_worksheet

from .common import (
    AnswerKey,
    Choice,
    HeaderOptions,
    JoinMenus,
    Mixed,
    OperationChoice,
    Operations,
    Problems,
    RegroupingChoice,
    SelfCheckTiles,
    TilePattern,
    TilePatternChoice,
    Title,
    at_most_one_question_per_tile,
    ticked_operations,
    tile_slots,
)


class MissingNumberChoice(Choice):
    """
    The Missing number dropdown's choices but mixed. Each means the operand left out, or none
    for the answer.
    """

    core: Unknown | None
    ANSWER = "answer", None, "answer"
    DIVIDEND = "dividend", Unknown.FIRST, "dividend"
    DIVISOR = "divisor", Unknown.SECOND, "divisor"


# the answer, an operand, or mixed, where each question leaves out one of the operands
MissingNumber = Annotated[MissingNumberChoice | Mixed, JoinMenus()]


# Each operation's row of fields on the page: its name, which leads its row's heading and names
# its fields in messages ("Multiplication y"), and what the heading shows after it
ROWS = {
    Operation.ADD: ("Addition", "x + y"),
    Operation.SUBTRACT: ("Subtraction", "x \N{MINUS SIGN} y"),
    # a dot, as a times sign beside the letter x is hard to tell from it; sheets keep the sign
    Operation.MULTIPLY: ("Multiplication", "x \N{DOT OPERATOR} y"),
    Operation.DIVIDE: ("Division", "x \N{DIVISION SIGN} y"),
}
# Each operation -> the names of its x and y fields, such as addition_x and addition_y
RANGE_FIELDS = {
    operation: (f"{name.lower()}_x", f"{name.lower()}_y") for operation, (name, _) in ROWS.items()
}
# Each operation with an answer limit -> what its answer is called, which names its field
# (addition_sum_range) and its label (Sum range)
ANSWER_NOUNS = {Operation.ADD: "sum", Operation.MULTIPLY: "product"}
LIMIT_FIELDS = {
    operation: f"{ROWS[operation][0].lower()}_{noun}_range"
    for operation, noun in ANSWER_NOUNS.items()
}


def _in_row(operation: Operation) -> dict[str, Any]:
    """Return the schema entries that put a field in ``operation``'s row (see views._forms)."""
    return {"row": list(ROWS[operation]), "operations": [operation.value]}


def _range_field(operation: Operation, side: str) -> Any:
    """Return the field for ``operation``'s x or y, by ``side``, with its default range."""
    default = DEFAULT_RANGES[operation]["xy".index(side)]
    return Field(
        range_text(default), max_length=20, title=side, json_schema_extra=_in_row(operation)
    )


def _limit_field(operation: Operation) -> Any:
    """
    Return the field for ``operation``'s answer limit, blank for none. A blank box shows, greyed,
    the answers the default x and y allow, which the page follows as they change (builder.html).
    """
    lowest, highest = answer_bounds(operation, DEFAULT_RANGES[operation])
    return Field(
        "",
        max_length=20,
        title=f"{ANSWER_NOUNS[operation].capitalize()} range",
        json_schema_extra=_in_row(operation)
        | {"placeholder": range_text(range(lowest, highest + 1))},
    )


def _regrouping_field(operation: Operation) -> Any:
    """Return the Regrouping radios for ``operation``'s row, Mixed unless chosen."""
    return Field(
        RegroupingChoice.MIXED,
        title="Regrouping",
        json_schema_extra=_in_row(operation) | {"input": "radio"},
    )


class BasicOperationOptions(HeaderOptions):
    """
    Options for the basic operations kind, built on the core. There is no seed: every sheet is new.
    """

    title: Title = OPERATION_NAMES[Operation.ADD]  # the chosen operations' name by default
    problems: Problems = 8
    # Each question's operation is drawn at random from those ticked, or with tiles, dealt out
    # evenly among them.
    operations: Operations = Field([OperationChoice.ADD])
    # Each operation's x and y, as number_range reads them, in a row of its own on the page
    addition_x: str = _range_field(Operation.ADD, "x")
    addition_y: str = _range_field(Operation.ADD, "y")
    # Addition's and multiplication's answer limit, read as x and y are, or blank for none
    addition_sum_range: str = _limit_field(Operation.ADD)
    addition_mix_xy_yx: bool = Field(
        True, title="Mix x+y, y+x", json_schema_extra=_in_row(Operation.ADD)
    )
    addition_regrouping: RegroupingChoice = _regrouping_field(Operation.ADD)
    subtraction_x: str = _range_field(Operation.SUBTRACT, "x")
    subtraction_y: str = _range_field(Operation.SUBTRACT, "y")
    subtraction_allow_negative_answers: bool = Field(
        False,
        title="Allow negative answers",
        json_schema_extra=_in_row(Operation.SUBTRACT),
    )
    subtraction_regrouping: RegroupingChoice = _regrouping_field(Operation.SUBTRACT)
    multiplication_x: str = _range_field(Operation.MULTIPLY, "x")
    multiplication_y: str = _range_field(Operation.MULTIPLY, "y")
    multiplication_product_range: str = _limit_field(Operation.MULTIPLY)
    multiplication_mix_xy_yx: bool = Field(
        True,
        title="Mix x\N{DOT OPERATOR}y, y\N{DOT OPERATOR}x",
        json_schema_extra=_in_row(Operation.MULTIPLY),
    )
    multiplication_regrouping: RegroupingChoice = _regrouping_field(Operation.MULTIPLY)
    # division's x is the dividend and y the divisor; the quotient follows from them
    division_x: str = _range_field(Operation.DIVIDE, "x")
    division_y: str = _range_field(Operation.DIVIDE, "y")
    # Division alone: any value but answer produces fill-in equations, such as □ ÷ 4 = 7
    missing_number: MissingNumber = Field(
        MissingNumberChoice.ANSWER,
        title="Missing number",
        description="Can leave out the dividend or the divisor instead of the answer, as a "
        "square to write it in.",
    )
    answer_key: AnswerKey = False
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @property
    def chosen_operations(self) -> list[Operation]:
        """The ticked operations, each once, in the order of ``Operation``."""
        return ticked_operations(self.operations)

    @property
    def ranges(self) -> dict[Operation, OperandRanges]:
        """Each operation's x and y, read from their fields."""
        return {
            operation: (number_range(getattr(self, x)), number_range(getattr(self, y)))
            for operation, (x, y) in RANGE_FIELDS.items()
        }

    @property
    def answer_limits(self) -> dict[Operation, range]:
        """Each operation's answer limit, read from its field, if it has one and it isn't blank."""
        return {
            operation: number_range(getattr(self, name))
            for operation, name in LIMIT_FIELDS.items()
            if getattr(self, name).strip()
        }

    @property
    def regrouping(self) -> dict[Operation, Regrouping]:
        """Addition's, subtraction's and multiplication's Regrouping, read from their fields."""
        return {
            Operation.ADD: self.addition_regrouping.core,
            Operation.SUBTRACT: self.subtraction_regrouping.core,
            Operation.MULTIPLY: self.multiplication_regrouping.core,
        }

    @property
    def mixed_order(self) -> list[Operation]:
        """The operations whose x and y swap places half the time."""
        mixed = {
            Operation.ADD: self.addition_mix_xy_yx,
            Operation.MULTIPLY: self.multiplication_mix_xy_yx,
        }
        return [operation for operation, ticked in mixed.items() if ticked]

    def _row_problems(self) -> tuple[list[str], set[Operation]]:
        """
        Return a line for every problem with the operations' boxes, each led by its operation
        as the page shows it under that operation's row (builder.html), and the operations with
        one. Every box is read, ticked or not, as ``ranges`` reads them all; an operation whose
        boxes can't be read gets no further checks.
        """
        lines: list[str] = []
        unread: set[Operation] = set()

        def read(operation: Operation, box: str, text: str, bound: int) -> None:
            try:
                numbers = number_range(text)
            except ValueError as error:
                lines.append(f"{operation.value}: In {box}, {error}.")
                unread.add(operation)
                return
            if numbers[0] < -bound or numbers[-1] > bound:
                lowest = number_text(-bound, commas=False)
                lines.append(f"{operation.value}: Keep {box} between {lowest} and {bound}.")
                unread.add(operation)

        for operation, names in RANGE_FIELDS.items():
            for box, name in zip("xy", names, strict=True):
                read(operation, box, getattr(self, name), MAXIMUM_OPERAND)
        for operation, name in LIMIT_FIELDS.items():
            if getattr(self, name).strip():
                box = f"the {ANSWER_NOUNS[operation]} range"
                read(operation, box, getattr(self, name), ANSWER_LIMIT_BOUNDS[operation])
        troubled = set(unread)
        operations = [operation for operation in self.chosen_operations if operation not in unread]
        if Operation.DIVIDE in operations and number_range(self.division_y) == range(0, 1):
            lines.append("divide: Cannot divide by zero. Change y.")
            troubled.add(Operation.DIVIDE)
        if Operation.SUBTRACT in operations and not self.subtraction_allow_negative_answers:
            xs, ys = number_range(self.subtraction_x), number_range(self.subtraction_y)
            if ys[0] > xs[-1]:
                lines.append(
                    "subtract: Every y is larger than every x, so every answer would be "
                    "negative. Change x or y, or tick Allow negative answers."
                )
                troubled.add(Operation.SUBTRACT)
        for operation in operations:
            limit_field = LIMIT_FIELDS.get(operation)
            if limit_field is None or not getattr(self, limit_field).strip():
                continue
            limit = number_range(getattr(self, limit_field))
            x, y = RANGE_FIELDS[operation]
            pair = (number_range(getattr(self, x)), number_range(getattr(self, y)))
            if not count_possible_questions(operation, pair, answer_limit=limit, up_to=1):
                lines.append(_nothing_within(operation, pair, limit))
                troubled.add(operation)
        return lines, troubled

    @model_validator(mode="after")
    def _title_follows_the_operations(self) -> Self:
        # The default is the name of the default operation. A request that ticks others and
        # gives no title gets their name.
        if "title" not in self.model_fields_set:
            self.title = operations_name(self.chosen_operations)
        return self

    @model_validator(mode="after")
    def _enough_different_questions(self) -> Self:
        operations = self.chosen_operations
        if self.missing_number is not MissingNumberChoice.ANSWER and operations != [
            Operation.DIVIDE
        ]:
            if Operation.DIVIDE in operations:
                raise ValueError(
                    "missing_number: only division by itself has a missing dividend or divisor"
                )
            raise ValueError("missing_number: only division has a missing dividend or divisor")
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)

        def possible_with(
            ranges: dict[Operation, OperandRanges],
            limits: dict[Operation, range],
            negatives: bool = self.subtraction_allow_negative_answers,
        ) -> int:
            if self.missing_number is not MissingNumberChoice.ANSWER:
                # No fact family twice (28 ÷ 4 = 7 and 28 ÷ 7 = 4), and with tiles no answer
                # twice.
                return count_possible_missing_number_questions(
                    Operation.DIVIDE,
                    self.missing_number.core,
                    ranges[Operation.DIVIDE],
                    distinct_answers=self.self_check_tiles,
                    up_to=self.problems,
                )
            # A reversed pair counts as a repeat. Without tiles, any one operation may be drawn
            # for every question. With tiles, each tile needs a distinct answer, and the
            # operations are dealt out evenly.
            return count_possible_sheet_questions(
                operations,
                ranges,
                negative_differences=negatives,
                answer_limits=limits,
                regrouping=self.regrouping,
                distinct_answers=self.self_check_tiles,
                up_to=self.problems,
            )

        # Every problem shows at once: the boxes' own, then too few questions among the
        # operations without one.
        lines, troubled = self._row_problems()
        operations = [operation for operation in operations if operation not in troubled]
        if not operations:
            raise ValueError("\n".join(lines))
        ranges = {
            operation: (number_range(getattr(self, x)), number_range(getattr(self, y)))
            for operation, (x, y) in RANGE_FIELDS.items()
            if operation in operations
        }
        limits = {
            operation: number_range(getattr(self, name))
            for operation, name in LIMIT_FIELDS.items()
            if operation in operations and getattr(self, name).strip()
        }
        possible = possible_with(ranges, limits)
        if self.problems <= possible:
            if lines:
                raise ValueError("\n".join(lines))
            return self

        # The line under each short operation's row says what's short and which boxes are its,
        # never which to change or how: "subtract: Insufficient possible questions, try
        # changing x or y, or tick Allow negative answers." An operation is short if the sheet
        # can't be made with every other operation's x and y holding every number allowed and
        # no answer limit; if no one operation is, as when either of two could make up the
        # difference, each ticked one gets the line.
        full = range(-MAXIMUM_OPERAND, MAXIMUM_OPERAND + 1)

        def possible_without_limits_but(operation: Operation) -> int:
            wider = {other: (full, full) for other in operations} | {operation: ranges[operation]}
            kept = {operation: limits[operation]} if operation in limits else {}
            return possible_with(wider, kept)

        short = [
            operation
            for operation in operations
            if possible_without_limits_but(operation) < self.problems
        ] or operations
        for operation in short:
            boxes = ["x", "y"] + (
                [f"the {ANSWER_NOUNS[operation]} range"] if operation in limits else []
            )
            if self.regrouping.get(operation, Regrouping.MIXED) is not Regrouping.MIXED:
                boxes.append("regrouping")
            change = f"try changing {', '.join(boxes[:-1])} or {boxes[-1]}"
            if operation is Operation.SUBTRACT and not self.subtraction_allow_negative_answers:
                change += ", or tick Allow negative answers"
            lines.append(f"{operation.value}: Insufficient possible questions, {change}.")
        raise ValueError("\n".join(lines))


def _nothing_within(operation: Operation, ranges: OperandRanges, limit: range) -> str:
    """
    Return the line for an answer limit that no x and y of ``ranges`` meet, led by the
    operation: "multiply: Every product is larger than 3. Change x, y or the product range."
    """
    noun = ANSWER_NOUNS[operation]
    lowest, highest = answer_bounds(operation, ranges)
    change = f"Change x, y or the {noun} range."
    if limit[-1] < lowest:
        top = number_text(limit[-1], commas=False)
        return f"{operation.value}: Every {noun} is larger than {top}. {change}"
    if limit.start > highest:
        bottom = number_text(limit.start, commas=False)
        return f"{operation.value}: Every {noun} is smaller than {bottom}. {change}"
    # products can skip a range: 10 x 10 and 10 x 11 have none from 101 to 109
    return f"{operation.value}: No {noun} of those x and y is in {range_text(limit)}. {change}"


def draw(options: BasicOperationOptions, out: BinaryIO) -> None:
    if options.missing_number is not MissingNumberChoice.ANSWER:
        _missing_number(options, Operation.DIVIDE, out)
    elif options.self_check_tiles:
        # The answer bank replaces the options, so there are no wrong answers.
        questions = generate_basic_operation_questions(
            options.problems,
            options.chosen_operations,
            options.ranges,
            mixed_order=options.mixed_order,
            negative_differences=options.subtraction_allow_negative_answers,
            answer_limits=options.answer_limits,
            regrouping=options.regrouping,
            wrong_answer_count=0,
            distinct_answers=True,
        )
        render_self_check_tiles_worksheet(
            questions=[basic_operation_tile_question(question.data) for question in questions],
            slot_of=tile_slots(options.tile_pattern, options.problems),
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )
    else:
        questions = generate_basic_operation_questions(
            options.problems,
            options.chosen_operations,
            options.ranges,
            mixed_order=options.mixed_order,
            negative_differences=options.subtraction_allow_negative_answers,
            answer_limits=options.answer_limits,
            regrouping=options.regrouping,
        )
        render_basic_operations_worksheet(
            questions=questions,
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )


def _missing_number(options: BasicOperationOptions, operation: Operation, out: BinaryIO) -> None:
    """Render missing-number equations, as a fill-in sheet or a self-check tiles sheet."""
    questions = generate_missing_number_questions(
        options.problems,
        operation,
        options.missing_number.core,
        options.ranges[operation],
        distinct_answers=options.self_check_tiles,
    )
    if options.self_check_tiles:
        render_self_check_tiles_worksheet(
            questions=[missing_number_tile_question(question.data) for question in questions],
            slot_of=tile_slots(options.tile_pattern, options.problems),
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )
    else:
        render_missing_number_worksheet(
            questions=questions,
            path=out,
            header=options.header(),
            answer_key=options.answer_key,
        )
