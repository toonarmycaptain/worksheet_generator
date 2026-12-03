"""Options and PDF adapter for the ``strip_choice`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO, Literal, Self

from ninja import Field
from pydantic import JsonValue, model_validator

from core.basic_operations.data import Operation
from core.basic_operations.generator import (
    LARGEST_GROUP_SIZE,
    LARGEST_WORD_PROBLEM_NUMBER,
    STRIP_CHOICE_LARGEST_GROUPS,
    STRIP_CHOICE_LARGEST_NUMBER,
    WORD_PROBLEM_GROUP_SIZES,
    WORD_PROBLEM_GROUPS,
    count_possible_strip_choice_problems,
    count_possible_two_step_problems,
    generate_strip_choice_problems,
    generate_two_step_strip_choice_problems,
)
from core.basic_operations.representation import (
    STRIP_CHOICE_NAME,
    STRIP_TWO_STEP_SHAPES,
    Prompt,
    StripChoiceQuestion,
    TwoStepStripChoiceQuestion,
)
from render.pdf.strip_choice_worksheet import render_strip_choice_worksheet

from .common import (
    STEPS_LABELS,
    AnswerKey,
    HeaderOptions,
    LargestGroupSize,
    Operations,
    Problems,
    StepsChoice,
    Title,
    WordProblemLargestNumber,
    listed,
    smallest_raise,
    ticked_operations,
    too_many_problems,
    two_steps_can_be_made,
)

PromptChoice = Literal["word_problem", "equation", "both"]  # a Prompt value


# Show radio labels
PROMPT_LABELS: dict[str, JsonValue] = {
    Prompt.WORD_PROBLEM.value: "Word problem",
    Prompt.EQUATION.value: "Equation",
    Prompt.BOTH.value: "Both",
}


class StripChoiceOptions(HeaderOptions):
    """
    Options for the kind where each problem's strip diagram is chosen from lettered strips, built
    on the core. There is no seed: every sheet is new.
    """

    title: Title = STRIP_CHOICE_NAME
    problems: Problems = 4
    # Each problem's operation is drawn at random from those ticked.
    operations: Operations = Field(["add", "subtract", "multiply", "divide"])
    # Every number in a problem, its answer included: a multiplication's product and a
    # division's dividend too, unlike on word problems
    max_number: WordProblemLargestNumber = STRIP_CHOICE_LARGEST_NUMBER
    steps: StepsChoice = Field(
        "one", title="Steps", json_schema_extra={"input": "radio", "labels": STEPS_LABELS}
    )
    # Every strip's equal groups: a multiplication's, a division's, and the smaller number of an
    # addition or subtraction, which its wrong choices multiply and divide by
    max_groups: int = Field(
        STRIP_CHOICE_LARGEST_GROUPS,
        ge=WORD_PROBLEM_GROUPS[0],
        le=STRIP_CHOICE_LARGEST_GROUPS,
        title="Largest number of groups",
    )
    # A multiplication's or division's equal groups: the size of each
    max_group_size: LargestGroupSize = WORD_PROBLEM_GROUP_SIZES[1]
    prompt: PromptChoice = Field(
        Prompt.WORD_PROBLEM.value,
        title="Show",
        json_schema_extra={"input": "radio", "labels": PROMPT_LABELS},
    )
    answer_key: AnswerKey = False

    @model_validator(mode="after")
    def _enough_different_problems(self) -> Self:
        # Any one operation, or with two steps any one shape, may be drawn for every problem.
        operations = ticked_operations(self.operations)
        two_steps = self.steps == "two"
        if two_steps:
            two_steps_can_be_made(operations, STRIP_TWO_STEP_SHAPES)

        def possible_with(largest: int, groups: int, size: int) -> int:
            if two_steps:
                return count_possible_two_step_problems(
                    operations,
                    up_to=self.problems,
                    largest_number=largest,
                    largest_groups=groups,
                    largest_size=size,
                    split_evenly=True,
                    shapes=STRIP_TWO_STEP_SHAPES,
                )
            return count_possible_strip_choice_problems(
                operations,
                up_to=self.problems,
                largest_number=largest,
                largest_groups=groups,
                largest_size=size,
            )

        largest, groups, size = self.max_number, self.max_groups, self.max_group_size
        possible = possible_with(largest, groups, size)
        if self.problems <= possible:
            return self
        # Every count depends on the largest number. With one step, every operation's but
        # subtraction's depends on the number of groups too, and with two steps, multiplication's
        # and division's. Only multiplication's and division's depend on the group size.
        equal_groups = not {Operation.MULTIPLY, Operation.DIVIDE}.isdisjoint(operations)
        raises: dict[str, int | None] = {
            "largest number": smallest_raise(
                lambda each: possible_with(each, groups, size),
                self.problems,
                largest,
                LARGEST_WORD_PROBLEM_NUMBER,
            )
        }
        if equal_groups if two_steps else not {Operation.SUBTRACT}.issuperset(operations):
            raises["largest number of groups"] = smallest_raise(
                lambda each: possible_with(largest, each, size),
                self.problems,
                groups,
                STRIP_CHOICE_LARGEST_GROUPS,
            )
        if equal_groups:
            raises["largest group size"] = smallest_raise(
                lambda each: possible_with(largest, groups, each),
                self.problems,
                size,
                LARGEST_GROUP_SIZE,
            )
        raise too_many_problems(possible, "repeats", listed(list(raises)), raises)


def draw(options: StripChoiceOptions, out: BinaryIO) -> None:
    questions: Sequence[StripChoiceQuestion | TwoStepStripChoiceQuestion]
    if options.steps == "two":
        questions = generate_two_step_strip_choice_problems(
            options.problems,
            ticked_operations(options.operations),
            largest_number=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
    else:
        questions = generate_strip_choice_problems(
            options.problems,
            ticked_operations(options.operations),
            largest_number=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
    render_strip_choice_worksheet(
        questions=questions,
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        prompt=Prompt(options.prompt),
    )
