"""
Data for input-output tables: number pairs that follow a rule about a real situation, and
questions that ask for the table or for its rule.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.basic_operations.data import Operation
from core.input_output_tables.contexts import TableContext
from core.question import FreeResponse, MultipleChoice, Question, QuestionData

# A table's number pairs, in order, each as (input, output)
type NumberPairs = tuple[tuple[int, int], ...]
# A rule, as (operation, number): each output is its input operation number
type Rule = tuple[Operation, int]


class Blanks(StrEnum):
    """
    The cells a table to complete leaves out. Values are stable identifiers for the API and
    storage.
    """

    INPUTS = "inputs"  # inputs only
    OUTPUTS = "outputs"  # outputs only
    INPUTS_AND_OUTPUTS = "inputs_and_outputs"  # some of each


class QuestionType(StrEnum):
    """
    A kind of question, in any answer form. Values are stable identifiers for the API and storage.
    """

    TABLE = "table"  # the rule given: choose or complete the table that follows it
    SENTENCE = "sentence"  # the table given: complete a sentence with its rule
    STATEMENT = "statement"  # the table given: choose or complete a true statement of its rule


# The types a self-check tiles sheet asks: a sentence's answer is an operation and a number, not
# one number for the bank, and statements on tiles wait on their own giveaway check
TILE_TYPES = (QuestionType.TABLE,)


class RuleForm(StrEnum):
    """
    How a question asking for a table's rule shows it: as rules to choose from, or as a blank
    for the student to fill in. Values are stable identifiers for the API and storage.
    """

    SENTENCE = "sentence"  # one sentence, with its rule's operation and number chosen or written
    STATEMENT = "statement"  # lettered statements of the rules; multiple choice only
    # Facts, each with its rule as the reason: "..., because ...". Lettered, or with blanks
    EXPLAINED = "explained"
    # The context's comparison of its quantities alone, "... 9 more ... than ..." or "... 4 times
    # as many ... as ...", lettered, for a context with comparisons; multiple choice only
    COMPARISON = "comparison"
    FACT = "fact"  # the context's fact, its number left blank; free response only
    WRITTEN = "written"  # a true statement of the rule, written by the student; free response only


@dataclass(frozen=True)
class InputOutputTableQuestionData(QuestionData[NumberPairs]):
    """
    A table of number pairs that follow a rule about a real situation, ``context``: each output
    is its input ``operation`` ``number``. The rule is given, and ``answer`` holds the complete
    table's pairs.

    Addition and multiplication take the context's smaller quantity to its larger, so the smaller
    quantity is the input; subtraction and division take the larger to the smaller. ``name``
    fills the context's ``{name}`` slot, and is ``None`` when the context has none.

    ``blank_inputs`` and ``blank_outputs`` hold the indexes, in ascending order, of the pairs
    whose input or output is left out for the student to fill in. No pair has both left out. A
    multiple-choice question shows complete tables, so it leaves out none.
    """

    context: TableContext
    name: str | None
    operation: Operation
    number: int
    answer: NumberPairs
    blank_inputs: tuple[int, ...] = ()
    blank_outputs: tuple[int, ...] = ()


@dataclass(frozen=True)
class InputOutputRuleQuestionData(QuestionData[Rule]):
    """
    A complete table of number pairs, ``pairs``, about a real situation, ``context``, that asks
    for the rule they follow: ``answer``, each output being its input ``operation`` ``number``.
    ``form`` is how the rule is asked for. ``name`` is as for ``InputOutputTableQuestionData``.
    For ``RuleForm.COMPARISON``, ``larger_subject`` picks the context's comparison whose subject
    is the larger quantity, else the one whose subject is the smaller; for multiplication and
    division it is always ``True``, as "times as many" is said from the larger side only.
    """

    context: TableContext
    name: str | None
    pairs: NumberPairs
    answer: Rule
    form: RuleForm
    larger_subject: bool = True

    @property
    def operation(self) -> Operation:
        """The rule's operation, as ``InputOutputTableQuestionData`` has it."""
        return self.answer[0]

    @property
    def number(self) -> int:
        """The rule's number, as ``InputOutputTableQuestionData`` has it."""
        return self.answer[1]


# Either kind of question's data, for what both show: the rule's wording, the title, the headings
type InputOutputQuestionData = InputOutputTableQuestionData | InputOutputRuleQuestionData

# A table as presented: completed in writing, or chosen from lettered tables
type InputOutputTableQuestion = Question[
    InputOutputTableQuestionData, FreeResponse | MultipleChoice[NumberPairs | str]
]
# A table's rule as presented: written in blanks or as a statement, or chosen from rules
type InputOutputRuleQuestion = Question[
    InputOutputRuleQuestionData, FreeResponse | MultipleChoice[Rule | str]
]
# Any question on an input-output tables sheet
type InputOutputQuestion = InputOutputTableQuestion | InputOutputRuleQuestion
