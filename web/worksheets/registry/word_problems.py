"""Options and PDF adapter for the ``word_problems`` kind."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, BinaryIO, Self

from ninja import Field
from pydantic import model_validator

from core.base_ten_blocks import (
    LARGEST_BLOCKS_OPERAND,
)
from core.basic_operations.data import Operation, TwoStepShape
from core.basic_operations.generator import (
    LARGEST_GROUP_SIZE,
    LARGEST_WORD_PROBLEM_NUMBER,
    WORD_PROBLEM_GROUP_SIZES,
    WORD_PROBLEM_GROUPS,
    WORD_PROBLEM_LARGEST_GROUPS,
    WORD_PROBLEM_STRIP_LARGEST_GROUPS,
    count_possible_equation_choice_problems,
    count_possible_mixed_word_problems,
    count_possible_number_line_choice_problems,
    count_possible_two_step_equation_choice_problems,
    count_possible_two_step_problems,
    count_possible_word_problems,
    generate_equation_choice_problems,
    generate_mixed_word_problems,
    generate_number_line_choice_problems,
    generate_two_step_equation_choice_problems,
    generate_two_step_problems,
    generate_word_problems,
)
from core.basic_operations.representation import (
    CHOICE_NAMES,
    COMPARISON_REPRESENTATIONS,
    REPRESENTATION_NAMES,
    REPRESENTATION_OPERATIONS,
    STRIP_TWO_STEP_SHAPES,
    TWO_STEP_REPRESENTATIONS,
    WORD_PROBLEMS_NAME,
    Representation,
    Response,
    WordProblemKind,
    WordProblemQuestion,
    operations_name,
    word_problem_kinds,
    word_problems_title,
)
from render.pdf.word_problems_worksheet import render_word_problems_worksheet

from .common import (
    AnswerKey,
    Choice,
    HeaderOptions,
    JoinMenus,
    LargestGroupSize,
    Mixed,
    OperationChoice,
    Operations,
    Problems,
    SelfCheckTiles,
    StepsChoice,
    TilePattern,
    TilePatternChoice,
    Title,
    WordProblemLargestNumber,
    at_most_one_question_per_tile,
    listed,
    smallest_raise,
    ticked_operations,
    tile_slots,
    too_many_problems,
    two_steps_can_be_made,
)


class RepresentationChoice(Choice, names=REPRESENTATION_NAMES):
    """The representations: the Representation dropdown's, and the ones mixed can pick."""

    core: Representation
    STRIP = "strip", Representation.STRIP
    NONE = "none", Representation.NONE
    NUMBER_LINE = "number_line", Representation.NUMBER_LINE
    BLOCKS = "blocks", Representation.BLOCKS
    EQUATION = "equation", Representation.EQUATION


# The Representation dropdown: a representation, or mixed
RepresentationOrMixed = Annotated[RepresentationChoice | Mixed, JoinMenus("Mixed")]


class ResponseChoice(Choice):
    """The Response radio buttons but mixed, which answers about half the problems each way."""

    core: Response
    FREE_RESPONSE = "free_response", Response.FREE_RESPONSE, "Free response"
    MULTIPLE_CHOICE = "multiple_choice", Response.MULTIPLE_CHOICE, "Multiple choice"


# The Response radio buttons: a way of answering, or mixed
ResponseOrMixed = Annotated[ResponseChoice | Mixed, JoinMenus("Mixed")]


class AnswerTypeChoice(Choice):
    """
    What multiple choice chooses: a representation in CHOICE_NAMES, or the answer from numbers,
    which no representation stands for.
    """

    core: Representation | None
    NUMBER_LINE = "number_line", Representation.NUMBER_LINE, "Number line"
    EQUATION = "equation", Representation.EQUATION, "Equation"
    NUMBER = "number", None, "Number"


class WordProblemOptions(HeaderOptions):
    """
    Options for the word problems kind, built on the core. There is no seed: every sheet is new.
    """

    # the representation's title by default
    title: Title = word_problems_title(Representation.NONE)
    problems: Problems = 4
    # Each problem's operation is drawn at random from those ticked.
    operations: Operations = Field([OperationChoice.ADD, OperationChoice.SUBTRACT])
    # The numbers an addition or subtraction gives, not its answer. With two steps, also the
    # whole a division shares, and the page's label drops "in addition and subtraction"; the first
    # step's answer isn't given, so nothing caps it. It's at least the smallest sum, which leaves
    # room for a subtraction too.
    max_number: WordProblemLargestNumber = Field(
        LARGEST_WORD_PROBLEM_NUMBER, title="Largest number in addition and subtraction"
    )
    # Multiplication and division: the number of equal groups and the size of each, where the
    # problem gives them, and the size of each when it's the answer. The product, or the total
    # shared, is whatever they make. A strip diagram has room for fewer groups than the most, so
    # the page lowers the field's limit for strip diagrams.
    max_groups: int = Field(
        WORD_PROBLEM_GROUPS[1],
        ge=WORD_PROBLEM_GROUPS[0],
        le=WORD_PROBLEM_LARGEST_GROUPS,
        title="Largest number of groups",
        json_schema_extra={"operations": ["multiply", "divide"]},
    )
    max_group_size: LargestGroupSize = WORD_PROBLEM_GROUP_SIZES[1]
    representation: RepresentationOrMixed = Field(RepresentationChoice.NONE, title="Representation")
    # The representations mixed draws from, every one ticked to start with. Used only while the
    # representation is mixed, and the page shows it under the dropdown only then, greying out
    # those that can't show any ticked operation, two steps, or multiple choice when that's the
    # only response (see builder.html).
    representation_mix: list[RepresentationChoice] = Field(
        list(RepresentationChoice),
        min_length=1,
        title="Representations",
        json_schema_extra={"under": "representation"},
    )
    # Multiple choice chooses each problem's answer from lettered numbers, or for the
    # representations in CHOICE_NAMES its representation from lettered ones, as the answer types
    # say. Mixed answers about half the problems each way.
    response: ResponseOrMixed = Field(
        ResponseChoice.FREE_RESPONSE, title="Response", json_schema_extra={"input": "radio"}
    )
    # What multiple choice chooses, every one ticked to start with, the problems shared evenly
    # among them: a number line or an equation, while the representations include it, or the
    # answer from numbers, under any representation. The page shows them under the response radios
    # while multiple choice, alone or mixed, is picked, only those the representations offer, and
    # only when that's more than the answer alone (see builder.html).
    answer_types: list[AnswerTypeChoice] = Field(
        list(AnswerTypeChoice),
        min_length=1,
        title="Answer types",
        json_schema_extra={"under": "response"},
    )
    # Strip diagrams, text only and equations: with strip diagrams, two steps draw one bar, the
    # whole over its parts.
    steps: StepsChoice = Field(StepsChoice.ONE, title="Steps", json_schema_extra={"input": "radio"})
    no_hints: bool = Field(False, title="Leave out the hints")  # text only has none
    work_box: bool = Field(False, title="Include working out space")  # text only
    black_and_white: bool = Field(False, title="Black and white blocks")  # for photocopying
    answer_key: AnswerKey = False
    # Tiles replace the answer lines with an answer bank page.
    self_check_tiles: SelfCheckTiles = False
    tile_pattern: TilePattern = TilePatternChoice.SIMPLE

    @property
    def mixed(self) -> bool:
        """
        Whether the sheet is made as one that mixes kinds of problem: it mixes representations or
        ways of answering, or has answers to choose from numbers, which only a mixed sheet makes.
        """
        responses = self.responses
        return (
            self.representation is Mixed.MIXED
            or len(responses) > 1
            or Response.NUMBER_CHOICE in responses
        )

    @property
    def representations(self) -> list[Representation]:
        """The representations the problems are drawn with: those ticked for mixed, or the one."""
        if self.representation is Mixed.MIXED:
            return [each.core for each in self.representation_mix]
        return [self.representation.core]

    @property
    def responses(self) -> list[Response]:
        """
        The ways the problems are answered: in writing, by multiple choice, or both for mixed.
        Multiple choice chooses a representation if a representation it offers is picked and its
        answer type ticked, and an answer from numbers if that's ticked.
        """
        written = (
            [] if self.response is ResponseChoice.MULTIPLE_CHOICE else [Response.FREE_RESPONSE]
        )
        if self.response is ResponseChoice.FREE_RESPONSE:
            return written
        chosen = []
        if any(
            each in CHOICE_NAMES and each.value in self.answer_types
            for each in self.representations
        ):
            chosen.append(Response.MULTIPLE_CHOICE)
        if "number" in self.answer_types:
            chosen.append(Response.NUMBER_CHOICE)
        return written + chosen

    @property
    def kinds(self) -> list[WordProblemKind]:
        """
        The kinds of problem a mixed sheet draws, as ``word_problem_kinds`` returns them, without
        a representation chosen whose answer type isn't ticked.
        """
        kinds = word_problem_kinds(self.representations, self.responses, self.steps.core)
        return [
            (representation, response)
            for representation, response in kinds
            if response is not Response.MULTIPLE_CHOICE or representation.value in self.answer_types
        ]

    @property
    def largest_operand(self) -> int:
        """
        The largest operand the representation can show: base-ten blocks show at most 599. A mixed
        sheet's kinds keep their own limits (see ``generate_mixed_word_problems``).
        """
        if self.representation is RepresentationChoice.BLOCKS:
            return LARGEST_BLOCKS_OPERAND
        return LARGEST_WORD_PROBLEM_NUMBER

    @property
    def shapes(self) -> frozenset[TwoStepShape] | None:
        """
        The shapes of two-step problem the representations can show between them: strip diagrams
        alone, their five, or with text only or equations, all of them.
        """
        if self.representations == [Representation.STRIP]:
            return STRIP_TWO_STEP_SHAPES
        return None

    @property
    def most_groups(self) -> int:
        """
        The most equal groups the representations can show: a strip diagram has room for 12.
        """
        if Representation.STRIP in self.representations:
            return WORD_PROBLEM_STRIP_LARGEST_GROUPS
        return WORD_PROBLEM_LARGEST_GROUPS

    @property
    def choices(self) -> bool:
        """Whether every problem's representation is chosen from lettered ones."""
        return self.responses == [Response.MULTIPLE_CHOICE]

    @model_validator(mode="after")
    def _choices_are_available(self) -> Self:
        # Multiple choice needs an answer type ticked that each representation picked offers: the
        # answer, or its own if it's in CHOICE_NAMES. The page shows only the answer types offered,
        # and with multiple choice alone greys out the representations to mix that have none.
        if self.response is ResponseChoice.FREE_RESPONSE:
            return self
        without = [
            each
            for each in self.representations
            if "number" not in self.answer_types and each.value not in self.answer_types
        ]
        if not without:
            return self
        names = listed([REPRESENTATION_NAMES[each] for each in without])
        if len(without) == len(self.representations):
            raise ValueError(f"answer_types: none ticked that {names} can have")
        if self.response is ResponseChoice.MULTIPLE_CHOICE:
            raise ValueError(f"representation_mix: multiple choice needs Number ticked for {names}")
        return self

    @model_validator(mode="after")
    def _title_follows_the_representation(self) -> Self:
        # The default is the default representation's title. A request that picks another, or
        # multiple choice of its representation, and gives no title gets its title.
        if "title" not in self.model_fields_set:
            if self.representation is Mixed.MIXED:
                self.title = WORD_PROBLEMS_NAME
            else:
                representation = self.representation.core
                chosen = (
                    self.response is ResponseChoice.MULTIPLE_CHOICE
                    and representation in CHOICE_NAMES
                    and representation.value in self.answer_types
                )
                self.title = word_problems_title(representation, chosen)
        return self

    @model_validator(mode="after")
    def _representation_shows_the_operations(self) -> Self:
        # Mixed: every ticked operation needs a representation to show it, and the page greys
        # out a representation that shows none of them, such as blocks with only multiplication.
        operations = ticked_operations(self.operations)
        for representation in self.representations:
            shown = REPRESENTATION_OPERATIONS[representation]
            names = operations_name([operation for operation in Operation if operation in shown])
            name = REPRESENTATION_NAMES[representation]
            if self.representation is not Mixed.MIXED and not shown.issuperset(operations):
                raise ValueError(f"operations: {name} show only {names.lower()}")
            if self.representation is Mixed.MIXED and shown.isdisjoint(operations):
                raise ValueError(f"representation_mix: {name} show only {names.lower()}")
        shown_by_any = {
            operation
            for representation in self.representations
            for operation in REPRESENTATION_OPERATIONS[representation]
        }
        if not shown_by_any.issuperset(operations):
            missing = [operation for operation in operations if operation not in shown_by_any]
            raise ValueError(
                f"operations: no representation ticked shows {operations_name(missing).lower()}"
            )
        return self

    @model_validator(mode="after")
    def _groups_fit_the_representation(self) -> Self:
        # The page lowers the field's limit for strip diagrams.
        if self.max_groups > self.most_groups:
            name = REPRESENTATION_NAMES[Representation.STRIP]
            raise ValueError(f"max_groups: at most {self.most_groups} with {name}")
        return self

    @model_validator(mode="after")
    def _two_steps_are_available(self) -> Self:
        # Only strip diagrams, text only and equations show two steps. The page hides the steps
        # for the others.
        # With mixed, the page greys out the representations that can't.
        without = [each for each in self.representations if each not in TWO_STEP_REPRESENTATIONS]
        if self.steps.core and without:
            field = "representation_mix" if self.representation is Mixed.MIXED else "steps"
            names = listed([REPRESENTATION_NAMES[each] for each in without])
            raise ValueError(f"{field}: two steps not available with {names}")
        if self.mixed and any(
            not any(kind[1] is response for kind in self.kinds) for response in self.responses
        ):
            # only with mixed responses and two steps: of those, only equations are chosen
            raise ValueError("response: multiple choice with two steps is only for equations")
        return self

    @model_validator(mode="after")
    def _tiles_are_available(self) -> Self:
        # Not built for multiple choice: each choice's letter would need coding as a number. The
        # page greys each out while the other is picked.
        if self.self_check_tiles and self.response is not ResponseChoice.FREE_RESPONSE:
            raise ValueError("self_check_tiles: not available with multiple choice")
        return self

    @model_validator(mode="after")
    def _enough_different_problems(self) -> Self:
        if self.self_check_tiles:
            at_most_one_question_per_tile(self.problems)
        # Any one operation may be drawn for every problem, and with tiles each tile needs a
        # distinct answer. Equations to choose from split the operations, or with two steps the
        # shapes, evenly.
        operations = ticked_operations(self.operations)
        if self.steps.core:
            two_steps_can_be_made(operations, self.shapes)

        def possible_with(largest: int, groups: int, size: int) -> int:
            if self.mixed:
                return count_possible_mixed_word_problems(
                    operations,
                    self.kinds,
                    up_to=self.problems,
                    two_steps=self.steps.core,
                    distinct_answers=self.self_check_tiles,
                    largest_number=largest,
                    largest_groups=groups,
                    largest_size=size,
                )
            if self.steps.core and self.choices:
                return count_possible_two_step_equation_choice_problems(
                    operations,
                    up_to=self.problems,
                    largest_number=largest,
                    largest_groups=groups,
                    largest_size=size,
                )
            if self.steps.core:
                return count_possible_two_step_problems(
                    operations,
                    distinct_answers=self.self_check_tiles,
                    up_to=self.problems,
                    largest_number=None,
                    largest_given=largest,
                    largest_groups=groups,
                    largest_size=size,
                    shapes=self.shapes,
                )
            if self.choices and self.representations == [Representation.NUMBER_LINE]:
                return count_possible_number_line_choice_problems(
                    operations, up_to=self.problems, largest_number=largest
                )
            if self.choices:
                return count_possible_equation_choice_problems(
                    operations,
                    up_to=self.problems,
                    largest_number=largest,
                    largest_groups=groups,
                    largest_size=size,
                )
            return count_possible_word_problems(
                operations,
                distinct_answers=self.self_check_tiles,
                up_to=self.problems,
                largest_number=None,
                largest_operand=min(largest, self.largest_operand),
                largest_groups=groups,
                largest_size=size,
            )

        largest, groups, size = self.max_number, self.max_groups, self.max_group_size
        possible = possible_with(largest, groups, size)
        if self.problems <= possible:
            return self
        repeats = "repeated answers" if self.self_check_tiles else "repeats"
        # The limits the count depends on: the largest number for addition and subtraction, and
        # with two steps for division's whole too; the groups' number and size for multiplication
        # and division.
        raises: dict[str, int | None] = {}
        two_step_division = self.steps.core and Operation.DIVIDE in operations
        if two_step_division or not {Operation.ADD, Operation.SUBTRACT}.isdisjoint(operations):
            raises["largest number"] = smallest_raise(
                lambda each: possible_with(each, groups, size),
                self.problems,
                largest,
                LARGEST_WORD_PROBLEM_NUMBER,
            )
        if not {Operation.MULTIPLY, Operation.DIVIDE}.isdisjoint(operations):
            raises["largest number of groups"] = smallest_raise(
                lambda each: possible_with(largest, each, size),
                self.problems,
                groups,
                self.most_groups,
            )
            raises["largest group size"] = smallest_raise(
                lambda each: possible_with(largest, groups, each),
                self.problems,
                size,
                LARGEST_GROUP_SIZE,
            )
        raise too_many_problems(possible, repeats, listed(list(raises)), raises)


def draw(options: WordProblemOptions, out: BinaryIO) -> None:
    if options.mixed:
        mixed = generate_mixed_word_problems(
            options.problems,
            ticked_operations(options.operations),
            options.kinds,
            two_steps=options.steps.core,
            distinct_answers=options.self_check_tiles,
            largest_number=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
        _render_word_problems(
            options, [question for _, question in mixed], [each for each, _ in mixed], out
        )
        return
    (representation,) = options.representations
    questions: Sequence[WordProblemQuestion]
    if options.choices and representation is Representation.NUMBER_LINE:
        questions = generate_number_line_choice_problems(
            options.problems,
            ticked_operations(options.operations),
            largest_number=options.max_number,
        )
    elif options.choices and options.steps.core:
        questions = generate_two_step_equation_choice_problems(
            options.problems,
            ticked_operations(options.operations),
            largest_number=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
    elif options.choices:
        questions = generate_equation_choice_problems(
            options.problems,
            ticked_operations(options.operations),
            largest_number=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
    elif options.steps.core:
        questions = generate_two_step_problems(
            options.problems,
            ticked_operations(options.operations),
            distinct_answers=options.self_check_tiles,
            largest_number=None,
            largest_given=options.max_number,
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
            shapes=options.shapes,
        )
    else:
        questions = generate_word_problems(
            options.problems,
            ticked_operations(options.operations),
            distinct_answers=options.self_check_tiles,
            comparisons=representation in COMPARISON_REPRESENTATIONS,
            largest_number=None,
            largest_operand=min(options.max_number, options.largest_operand),
            largest_groups=options.max_groups,
            largest_size=options.max_group_size,
        )
    _render_word_problems(options, questions, representation, out)


def _render_word_problems(
    options: WordProblemOptions,
    questions: Sequence[WordProblemQuestion],
    representation: Representation | Sequence[Representation],
    out: BinaryIO,
) -> None:
    render_word_problems_worksheet(
        questions=questions,
        path=out,
        header=options.header(),
        answer_key=options.answer_key,
        representation=representation,
        hints=not options.no_hints,
        slot_of=tile_slots(options.tile_pattern, options.problems)
        if options.self_check_tiles
        else None,
        black_and_white=options.black_and_white,
        work_box=options.work_box,
    )
