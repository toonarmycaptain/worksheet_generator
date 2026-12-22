"""
Generate a numerical patterns sheet: its questions shared among the ticked types, tables,
graphs and questions on a pattern's kind, each made by its own generator.
"""

from collections.abc import Iterator, Sequence
from decimal import Decimal

from core.basic_operations.data import Operation
from core.numerical_patterns.data import (
    Blanks,
    PatternQuestion,
    PatternShown,
    QuestionType,
    RuleGiven,
    TableForm,
)
from core.numerical_patterns.generator import (
    DEFAULT_DECIMAL_DIVISORS,
    DEFAULT_LARGEST_ADDEND,
    DEFAULT_LARGEST_FACTOR,
    DEFAULT_LARGEST_NUMBER,
    DEFAULT_PLACES,
    OPERATIONS,
    RULE_PLACES,
    _spread,
    generate_pattern_graph_questions,
    generate_pattern_table_questions,
)
from core.numerical_patterns.kinds import generate_pattern_kind_questions


def generate_numerical_patterns_questions(
    count: int,
    question_types: Sequence[QuestionType] = (
        QuestionType.TABLE,
        QuestionType.GRAPH,
        QuestionType.KIND,
    ),
    *,
    operations: Sequence[Operation] = OPERATIONS,
    rule_places: Sequence[int] = RULE_PLACES,
    given: Sequence[RuleGiven] = tuple(RuleGiven),
    shown: Sequence[PatternShown] = tuple(PatternShown),
    blanks: Sequence[Blanks] = tuple(Blanks),
    forms: Sequence[TableForm] = tuple(TableForm),
    multiple_choice: bool = False,
    number_bank: bool = True,
    decimal_x: bool = False,
    any_hundredths: bool = False,
    distinct_answers: bool = False,
    largest_number: int = DEFAULT_LARGEST_NUMBER,
    largest_addend: int = DEFAULT_LARGEST_ADDEND,
    largest_factor: int = DEFAULT_LARGEST_FACTOR,
    places: int = DEFAULT_PLACES,
    decimal_divisors: bool = DEFAULT_DECIMAL_DIVISORS,
    fraction_bars: Sequence[bool] = (False,),
) -> list[PatternQuestion]:
    """
    Generate a sheet's ``count`` questions, shared as evenly as can be among
    ``question_types``, in shuffled order: tables as ``generate_pattern_table_questions`` makes
    them, graphs as ``generate_pattern_graph_questions`` does, and questions on a pattern's
    kind as ``generate_pattern_kind_questions`` does, each given the settings it takes. Each
    ticked type's generator runs even when it gets no question, so its refusals don't depend on
    how the questions were shared; with ``count`` 0, nothing is drawn but every refusal is
    checked. With ``distinct_answers``, tables and questions on a kind share one set of the
    numbers left out, so no two tiles have the same answer.

    Raises ``ValueError`` if ``question_types`` is empty; if ``distinct_answers`` is asked with
    ``QuestionType.GRAPH``, which has no single number to answer; or as a generator does.
    """
    if not question_types:
        raise ValueError("At least one question type is needed.")
    if distinct_answers and QuestionType.GRAPH in question_types:
        raise ValueError("Different answers are for tables to complete, not graphs.")
    types = _spread(list(dict.fromkeys(question_types)), count)
    used: set[Decimal] = set()
    made: dict[QuestionType, Iterator[PatternQuestion]] = {}
    if QuestionType.TABLE in question_types:
        made[QuestionType.TABLE] = iter(
            generate_pattern_table_questions(
                types.count(QuestionType.TABLE),
                operations=operations,
                rule_places=rule_places,
                given=given,
                blanks=blanks,
                forms=forms,
                multiple_choice=multiple_choice,
                number_bank=number_bank,
                decimal_x=decimal_x,
                any_hundredths=any_hundredths,
                distinct_answers=distinct_answers,
                used=used,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
                decimal_divisors=decimal_divisors,
                fraction_bars=fraction_bars,
            )
        )
    if QuestionType.GRAPH in question_types:
        made[QuestionType.GRAPH] = iter(
            generate_pattern_graph_questions(
                types.count(QuestionType.GRAPH),
                operations=operations,
                rule_places=rule_places,
                given=given,
                multiple_choice=multiple_choice,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
                fraction_bars=fraction_bars,
            )
        )
    if QuestionType.KIND in question_types:
        made[QuestionType.KIND] = iter(
            generate_pattern_kind_questions(
                types.count(QuestionType.KIND),
                operations=operations,
                rule_places=rule_places,
                shown=shown,
                blanks=blanks,
                forms=forms,
                multiple_choice=multiple_choice,
                number_bank=number_bank,
                decimal_x=decimal_x,
                any_hundredths=any_hundredths,
                distinct_answers=distinct_answers,
                used=used,
                largest_number=largest_number,
                largest_addend=largest_addend,
                largest_factor=largest_factor,
                places=places,
                decimal_divisors=decimal_divisors,
                fraction_bars=fraction_bars,
            )
        )
    return [next(made[kind]) for kind in types]
