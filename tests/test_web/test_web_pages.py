"""Tests for the site's pages: every link works, and each sheet's page has its form."""

import json
import re

import pytest
from django.test import Client

from core.basic_operations.representation import TWO_STEP_REPRESENTATIONS
from tests.data import MINUS, TIMES


def get_links(content: bytes) -> list[str]:
    return re.findall(r'<a href="([^"]+)"', content.decode())


def test_pages(client: Client) -> None:
    """
    Recursively fetch pages, ensuring every link in the site works

    External links are skipped, since the test client only reaches this site.

    run with uv run pytest -s test_web_pages.py to see successful output
    """
    home = client.get("/")
    assert home.status_code == 200
    links = get_links(home.content)

    for link in links:
        if not link.startswith("/"):
            continue
        page = client.get(link)
        assert page.status_code == 200, link
        print(f"successfully reached {link=}")
        links += [url for url in get_links(page.content) if url not in links]


@pytest.mark.parametrize(
    ("url", "actions", "fields"),
    [
        (
            "/worksheets/basic-operations/arithmetic/",
            [b"/api/worksheets/basic_operations.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"operations",  # a checkbox for each operation
                b"operations",
                b"operations",
                b"operations",
                b"addition_x",
                b"addition_y",
                b"addition_sum_range",
                b"addition_mix_xy_yx",
                b"addition_regrouping",  # a radio button for each choice
                b"addition_regrouping",
                b"addition_regrouping",
                b"subtraction_x",
                b"subtraction_y",
                b"subtraction_allow_negative_answers",
                b"subtraction_regrouping",
                b"subtraction_regrouping",
                b"subtraction_regrouping",
                b"multiplication_x",
                b"multiplication_y",
                b"multiplication_product_range",
                b"multiplication_mix_xy_yx",
                b"multiplication_regrouping",  # a radio button for each choice
                b"multiplication_regrouping",
                b"multiplication_regrouping",
                b"division_x",
                b"division_y",
                b"missing_number",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/basic-operations/word-problems/",
            [b"/api/worksheets/word_problems.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"operations",  # a checkbox for each operation
                b"operations",
                b"operations",
                b"operations",
                b"max_number",
                b"max_groups",
                b"max_group_size",
                b"representation",
                b"representation_mix",  # a checkbox for each representation, under it
                b"representation_mix",
                b"representation_mix",
                b"representation_mix",
                b"representation_mix",
                b"steps",  # a radio button for each choice
                b"steps",
                b"no_hints",
                b"black_and_white",
                b"response",  # a radio button for each choice
                b"response",
                b"response",
                b"answer_types",  # a checkbox for each answer type, under the response
                b"answer_types",
                b"answer_types",
                b"work_box",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/basic-operations/strip-choice/",
            [b"/api/worksheets/strip_choice.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"operations",  # a checkbox for each operation
                b"operations",
                b"operations",
                b"operations",
                b"max_number",
                b"steps",  # a radio button for each choice
                b"steps",
                b"max_groups",
                b"max_group_size",
                b"prompt",  # a radio button for each choice
                b"prompt",
                b"prompt",
                b"answer_key",
            ],
        ),
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            [b"/api/worksheets/base_ten_blocks.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"questions",  # a checkbox for each type of question
                b"questions",
                b"questions",
                b"min_number",
                b"max_number",
                b"regrouping",  # a radio button for each choice
                b"regrouping",
                b"regrouping",
                b"black_and_white",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/basic-operations/multiplication-models/",
            [b"/api/worksheets/multiplication_models.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"max_factor",
                b"max_product",
                b"no_jump_labels",
                b"answer_key",
            ],
        ),
        (
            "/worksheets/place-value/",
            [b"/api/worksheets/place_value.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"given",
                b"given_mix",  # a checkbox for each form, under From
                b"given_mix",
                b"given_mix",
                b"given_mix",
                b"given_mix",
                b"asked",
                b"asked_mix",  # a checkbox for each form, under To
                b"asked_mix",
                b"asked_mix",
                b"asked_mix",
                b"asked_mix",
                b"min_number",
                b"max_number",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/data-and-graphs/",
            [b"/api/worksheets/data_graphs.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"displays",  # a checkbox for each display
                b"displays",
                b"displays",
                b"displays",
                b"displays",
                b"displays",
                b"questions",  # a checkbox for each question
                b"questions",
                b"questions",
                b"questions",
                b"questions",
                b"questions",
                b"list_style",  # a radio button for each style
                b"list_style",
                b"list_style",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            [b"/api/worksheets/input_output_tables.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"operations",  # a checkbox for each operation
                b"operations",
                b"operations",
                b"operations",
                b"largest_addend",
                b"largest_smaller_factor",
                b"largest_number",
                b"blanks",  # a radio button for each choice
                b"blanks",
                b"blanks",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            [b"/api/worksheets/numerical_patterns.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",
                b"question_types",
                b"given",
                b"given",
                b"given",
                b"given",
                b"forms",
                b"forms",
                b"forms",
                b"operations",
                b"operations",
                b"operations",
                b"operations",
                b"largest_addend",
                b"largest_factor",
                b"division",
                b"division",
                b"rule_places",
                b"rule_places",
                b"rule_places",
                b"any_hundredths",
                b"decimal_x",
                b"blanks",
                b"blanks",
                b"blanks",
                b"blanks",
                b"number_bank",
                b"largest_number",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            [b"/api/worksheets/pattern_rules.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",
                b"question_types",
                b"shown",
                b"shown",
                b"shown",
                b"shown",
                b"forms",
                b"forms",
                b"forms",
                b"operations",
                b"operations",
                b"operations",
                b"operations",
                b"largest_addend",
                b"largest_factor",
                b"division",
                b"division",
                b"rule_places",
                b"rule_places",
                b"rule_places",
                b"any_hundredths",
                b"decimal_x",
                b"blanks",
                b"blanks",
                b"blanks",
                b"blanks",
                b"number_bank",
                b"largest_number",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            [b"/api/worksheets/slope_and_intercepts.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"given",  # a checkbox for each form
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"blank_grids",
                b"asked",  # a checkbox for each question
                b"asked",
                b"asked",
                b"asked",
                b"asked",
                b"asked",
                b"intercept_answers",  # a checkbox for each shape
                b"intercept_answers",
                b"largest_coordinate",
                b"largest_denominator",
                b"whole_intercepts",
                b"number_styles",  # a checkbox for each style
                b"number_styles",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            [b"/api/worksheets/writing_linear_equations.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"given",  # a checkbox for each given
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"blank_grids",
                b"asked",  # a checkbox for each form
                b"asked",
                b"asked",
                b"asked",
                b"asked",
                b"statements",
                b"largest_coordinate",
                b"largest_denominator",
                b"whole_intercepts",
                b"number_styles",  # a checkbox for each style
                b"number_styles",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            [b"/api/worksheets/graphing_linear_equations.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"given",  # a checkbox for each given
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"given",
                b"asked",  # a checkbox for each question
                b"asked",
                b"largest_coordinate",
                b"largest_denominator",
                b"whole_intercepts",
                b"number_styles",  # a checkbox for each style
                b"number_styles",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            [b"/api/worksheets/order_of_operations.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"grouping",  # a checkbox for each level
                b"grouping",
                b"grouping",
                b"group_symbols",  # a radio button for each way of writing them
                b"group_symbols",
                b"group_symbols",
                b"implied",
                b"numbers",  # a checkbox for each kind
                b"numbers",
                b"numbers",
                b"largest_number",
                b"largest_multiplier",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            [b"/api/worksheets/word_problem_equations.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"operations",  # a checkbox for each number of operations
                b"operations",
                b"operations",
                b"variable_places",  # a checkbox for each place
                b"variable_places",
                b"group_symbols",  # a radio button for each way of writing groups
                b"group_symbols",
                b"group_symbols",
                b"numbers",  # a checkbox for each kind
                b"numbers",
                b"largest_number",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            [b"/api/worksheets/prime_composite.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"largest_number",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/factors-and-primes/odd-and-even-numbers/",
            [b"/api/worksheets/odd_even.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 11,  # a checkbox for each type
                b"largest_number",
                b"include_zero",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
            ],
        ),
        (
            "/worksheets/fractions/naming-fractions/",
            [b"/api/worksheets/naming_fractions.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"question_types",
                b"representations",  # a checkbox for each representation
                b"representations",
                b"representations",
                b"representations",
                b"representations",
                b"denominators",
                b"fraction_styles",  # a checkbox for each style
                b"fraction_styles",
                b"fraction_styles",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/fractions/fractions-on-a-number-line/",
            [b"/api/worksheets/fraction_number_lines.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                b"question_types",  # a checkbox for each type
                b"question_types",
                b"question_types",
                b"question_types",
                b"question_types",
                b"denominators",
                b"fraction_styles",  # a checkbox for each style
                b"fraction_styles",
                b"fraction_styles",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/fractions/comparing-fractions/",
            [b"/api/worksheets/comparing_fractions.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 6,  # a checkbox for each type
                *[b"representations"] * 8,  # and each representation
                b"shared",  # the same numerator, the same denominator
                b"shared",
                b"denominators",
                b"fraction_styles",  # a checkbox for each style
                b"fraction_styles",
                b"fraction_styles",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/fractions/equivalent-fractions/",
            [b"/api/worksheets/equivalent_fractions.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 5,  # a checkbox for each type
                *[b"representations"] * 8,  # and each representation
                b"denominators",
                b"fraction_styles",  # a checkbox for each style
                b"fraction_styles",
                b"fraction_styles",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/fractions/unit-fractions/",
            [b"/api/worksheets/unit_fractions.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 5,  # a checkbox for each type
                *[b"representations"] * 6,  # and each representation
                b"denominators",
                b"fraction_styles",  # a checkbox for each style
                b"fraction_styles",
                b"fraction_styles",
                b"black_and_white",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            [b"/api/worksheets/sorting_figures.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 14,  # a checkbox for each type
                *[b"drawn"] * 3,  # a checkbox for each kind of figure
                b"turn_figures",
                b"word_list",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
        (
            "/worksheets/geometry/quadrilaterals/",
            [b"/api/worksheets/quadrilaterals.pdf"],
            [
                b"title",
                b"label",
                b"name_line",
                b"problems",
                *[b"question_types"] * 9,  # a checkbox for each type
                b"turn_figures",
                b"word_list",
                b"multiple_choice",
                b"answer_key",
                b"self_check_tiles",
                b"tile_pattern",  # a radio button for each pattern
                b"tile_pattern",
            ],
        ),
    ],
)
def test_builder_page(url: str, actions: list[bytes], fields: list[bytes], client: Client) -> None:
    """
    A sheet's page has its kind's form, the top bar, the catalogue sidebar, the feedback link,
    toonarmycaptain.com, the Buy Me a Coffee link and no seed field.

    The form targets its kind's PDF endpoint, with a field for each option and none for a seed,
    since every sheet of a core kind is new. The fields come in the page's order: the header,
    the questions, then the answers.
    """
    content = client.get(url).content

    assert re.findall(rb'action="([^"]+)"', content) == actions
    assert re.findall(rb'<(?:input|select) [^>]*?name="([^"]+)"', content) == fields
    assert get_links(content) == [
        # the top bar
        "/",
        "/worksheets/",
        # the sidebar
        "/worksheets/basic-operations/arithmetic/",
        "/worksheets/basic-operations/word-problems/",
        "/worksheets/basic-operations/strip-choice/",
        "/worksheets/basic-operations/base-ten-blocks/",
        "/worksheets/basic-operations/multiplication-models/",
        "/worksheets/place-value/",
        "/worksheets/data-and-graphs/",
        "/worksheets/algebra-and-functions/input-output-tables/",
        "/worksheets/algebra-and-functions/numerical-patterns/",
        "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
        "/worksheets/algebra-and-functions/slope-and-intercepts/",
        "/worksheets/algebra-and-functions/writing-linear-equations/",
        "/worksheets/algebra-and-functions/graphing-linear-equations/",
        "/worksheets/algebra-and-functions/order-of-operations/",
        "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
        "/worksheets/factors-and-primes/prime-and-composite-numbers/",
        "/worksheets/factors-and-primes/odd-and-even-numbers/",
        "/worksheets/fractions/naming-fractions/",
        "/worksheets/fractions/fractions-on-a-number-line/",
        "/worksheets/fractions/unit-fractions/",
        "/worksheets/fractions/equivalent-fractions/",
        "/worksheets/fractions/comparing-fractions/",
        "/worksheets/geometry/sorting-shapes-and-solids/",
        "/worksheets/geometry/quadrilaterals/",
        # the footer
        f"/feedback/?from={url}",
        "https://toonarmycaptain.com",
        "https://buymeacoffee.com/toonarmycaptain",
    ]


@pytest.mark.parametrize(
    ("url", "name", "expected"),
    [
        # simple by default, on each sheet with tiles
        (
            "/worksheets/basic-operations/arithmetic/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/basic-operations/word-problems/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/place-value/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        # the order of operations form's Groups inside groups: brackets by default, as in exams
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            "group_symbols",
            [
                (b"brackets", b" checked", f"Brackets: [(9 {MINUS} 5) {TIMES} (3 + 7)]".encode()),
                (b"parentheses", b"", f"Parentheses: ((9 {MINUS} 5) {TIMES} (3 + 7))".encode()),
                (b"mixed", b"", b"Mixed"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            "group_symbols",
            [
                (b"brackets", b" checked", f"Brackets: [(9 {MINUS} 5) {TIMES} (3 + 7)]".encode()),
                (b"parentheses", b"", f"Parentheses: ((9 {MINUS} 5) {TIMES} (3 + 7))".encode()),
                (b"mixed", b"", b"Mixed"),
            ],
        ),
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/fractions/naming-fractions/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/fractions/fractions-on-a-number-line/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/fractions/comparing-fractions/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/fractions/equivalent-fractions/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/fractions/unit-fractions/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        (
            "/worksheets/geometry/quadrilaterals/",
            "tile_pattern",
            [(b"simple", b" checked", b"simple"), (b"complex", b"", b"complex")],
        ),
        # the input-output tables form's Missing table values: inputs and outputs by default
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            "blanks",
            [
                (b"inputs", b"", b"Inputs"),
                (b"outputs", b"", b"Outputs"),
                (b"inputs_and_outputs", b" checked", b"Inputs and outputs"),
            ],
        ),
        # none, some, all, with mixed by default
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            "regrouping",
            [
                (b"never", b"", b"Never"),
                (b"mixed", b" checked", b"Mixed"),
                (b"always", b"", b"Always"),
            ],
        ),
        # the word problems form's Response: free response by default
        (
            "/worksheets/basic-operations/word-problems/",
            "response",
            [
                (b"free_response", b" checked", b"Free response"),
                (b"multiple_choice", b"", b"Multiple choice"),
                (b"mixed", b"", b"Mixed"),
            ],
        ),
        # the strip choice form's Show: the wording by default
        (
            "/worksheets/basic-operations/strip-choice/",
            "prompt",
            [
                (b"word_problem", b" checked", b"Word problem"),
                (b"equation", b"", b"Equation"),
                (b"both", b"", b"Both"),
            ],
        ),
        # one step by default, on the word problems and strip choice forms
        (
            "/worksheets/basic-operations/word-problems/",
            "steps",
            [(b"one", b" checked", b"One step"), (b"two", b"", b"Two steps")],
        ),
        (
            "/worksheets/basic-operations/strip-choice/",
            "steps",
            [(b"one", b" checked", b"One step"), (b"two", b"", b"Two steps")],
        ),
        # a grid by default
        (
            "/worksheets/data-and-graphs/",
            "list_style",
            [(b"grid", b" checked", b"Grid"), (b"commas", b"", b"Commas"), (b"mixed", b"", b"Mix")],
        ),
    ],
)
def test_radio_buttons_send_each_choice_s_id_and_show_its_name(
    url: str, name: str, expected: list[tuple[bytes, bytes, bytes]], client: Client
) -> None:
    """Each radio button sends its ID when chosen and displays its name, with the default chosen."""
    content = client.get(url).content
    assert (
        re.findall(
            rb'<input type="radio" name="'
            + name.encode()
            + rb'" value="(\w+)"( checked)?> ([^<]+)<',
            content,
        )
        == expected
    )


@pytest.mark.parametrize(
    ("url", "name", "expected"),
    [
        (
            "/worksheets/basic-operations/word-problems/",
            "representation",
            [
                (b"strip", b"", b"Strip Diagrams"),
                (b"none", b" selected", b"Text Only"),
                (b"number_line", b"", b"Number Lines"),
                (b"blocks", b"", b"Base-Ten Blocks"),
                (b"equation", b"", b"Equations"),
                (b"mixed", b"", b"Mixed"),
            ],
        ),
        (
            "/worksheets/place-value/",
            "given",
            [
                (b"standard", b" selected", b"standard form"),
                (b"expanded", b"", b"expanded form"),
                (b"unit", b"", b"unit form"),
                (b"expanded_notation", b"", b"expanded notation"),
                (b"word", b"", b"word form"),
                (b"mixed", b"", b"mixed"),
            ],
        ),
        (
            "/worksheets/place-value/",
            "asked",
            [
                (b"standard", b"", b"standard form"),
                (b"expanded", b" selected", b"expanded form"),
                (b"unit", b"", b"unit form"),
                (b"expanded_notation", b"", b"expanded notation"),
                (b"word", b"", b"word form"),
                (b"mixed", b"", b"mixed"),
            ],
        ),
    ],
)
def test_a_dropdown_sends_each_choice_s_id_and_shows_its_name(
    url: str, name: str, expected: list[tuple[bytes, bytes, bytes]], client: Client
) -> None:
    """
    Each dropdown option sends its ID and displays its name, with the expected default selected.

    Representation defaults to text only, and also offers strip diagrams and mixed. From defaults
    to standard and To to expanded, and each also offers mixed.
    """
    content = client.get(url).content
    select = re.search(
        rb'<select name="' + name.encode() + rb'"[^>]*>(.*?)</select>', content, re.S
    )

    assert select is not None
    assert (
        re.findall(rb'<option value="(\w+)"( selected)?>([^<]+)</option>', select.group(1))
        == expected
    )


@pytest.mark.parametrize(
    ("url", "action", "name", "expected", "all_box"),
    [
        # addition by default, with an All box for the four
        (
            "/worksheets/basic-operations/arithmetic/",
            b"/api/worksheets/basic_operations.pdf",
            "operations",
            [
                (b"add", b" checked", b"Addition"),
                (b"subtract", b"", b"Subtraction"),
                (b"multiply", b"", b"Multiplication"),
                (b"divide", b"", b"Division"),
            ],
            True,
        ),
        # addition and subtraction by default, with an All box for the four
        (
            "/worksheets/basic-operations/word-problems/",
            b"/api/worksheets/word_problems.pdf",
            "operations",
            [
                (b"add", b" checked", b"Addition"),
                (b"subtract", b" checked", b"Subtraction"),
                (b"multiply", b"", b"Multiplication"),
                (b"divide", b"", b"Division"),
            ],
            True,
        ),
        # all four by default on the strip choice form, with an All box
        (
            "/worksheets/basic-operations/strip-choice/",
            b"/api/worksheets/strip_choice.pdf",
            "operations",
            [
                (b"add", b" checked", b"Addition"),
                (b"subtract", b" checked", b"Subtraction"),
                (b"multiply", b" checked", b"Multiplication"),
                (b"divide", b" checked", b"Division"),
            ],
            True,
        ),
        # every representation by default for mixed on the word problems form, with an All box
        (
            "/worksheets/basic-operations/word-problems/",
            b"/api/worksheets/word_problems.pdf",
            "representation_mix",
            [
                (b"strip", b" checked", b"Strip Diagrams"),
                (b"none", b" checked", b"Text Only"),
                (b"number_line", b" checked", b"Number Lines"),
                (b"blocks", b" checked", b"Base-Ten Blocks"),
                (b"equation", b" checked", b"Equations"),
            ],
            True,
        ),
        # every answer type by default for multiple choice on the word problems form, with an All
        # box
        (
            "/worksheets/basic-operations/word-problems/",
            b"/api/worksheets/word_problems.pdf",
            "answer_types",
            [
                (b"number_line", b" checked", b"Number line"),
                (b"equation", b" checked", b"Equation"),
                (b"number", b" checked", b"Number"),
            ],
            True,
        ),
        # all four by default on the input-output tables form, with an All box
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            b"/api/worksheets/input_output_tables.pdf",
            "operations",
            [
                (b"add", b" checked", b"Addition"),
                (b"subtract", b" checked", b"Subtraction"),
                (b"multiply", b" checked", b"Multiplication"),
                (b"divide", b" checked", b"Division"),
            ],
            True,
        ),
        # every question type by default, with an All box for the three
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            b"/api/worksheets/input_output_tables.pdf",
            "question_types",
            [
                (b"table", b" checked", b"Find the table that follows a rule"),
                (b"sentence", b" checked", b"Complete a sentence about a table"),
                (b"statement", b" checked", b"Give a true statement about a table"),
            ],
            True,
        ),
        # both question types by default on each pattern page: two, so no All box
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "question_types",
            [
                (b"table", b" checked", b"Tables"),
                (b"graph", b" checked", b"Graphs"),
            ],
            False,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "question_types",
            [
                (b"kind", b" checked", b"Additive or multiplicative"),
                (b"rule_number", b" checked", b"Find the rule&#x27;s number"),
            ],
            False,
        ),
        # every way the rule is given by default, with an All box
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "given",
            [
                (b"equation", b" checked", b"Equation"),
                (b"story", b" checked", b"Story and equation"),
                (b"graph", b" checked", b"Graph and equation"),
                (b"story_graph", b" checked", b"Graph of a story"),
            ],
            True,
        ),
        # every way a pattern is shown by default, with an All box
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "shown",
            [
                (b"table", b" checked", b"Table"),
                (b"story_table", b" checked", b"Table from a story"),
                (b"graph", b" checked", b"Graph"),
                (b"story_graph", b" checked", b"Graph of a story"),
            ],
            True,
        ),
        # every table form by default, with an All box
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "forms",
            [
                (b"down", b" checked", b"Down the page"),
                (b"across", b" checked", b"Across the page"),
                (b"lists", b" checked", b"Mapping diagram"),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "forms",
            [
                (b"down", b" checked", b"Down the page"),
                (b"across", b" checked", b"Across the page"),
                (b"lists", b" checked", b"Mapping diagram"),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "operations",
            [
                (b"multiply", b" checked", b"y = ax"),
                (b"add", b" checked", b"y = x + a"),
                (b"subtract", b" checked", "y = x \N{MINUS SIGN} a".encode()),
                (b"divide", b" checked", "y = x ÷ a".encode()),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "operations",
            [
                (b"multiply", b" checked", b"y = ax"),
                (b"add", b" checked", b"y = x + a"),
                (b"subtract", b" checked", "y = x \N{MINUS SIGN} a".encode()),
                (b"divide", b" checked", "y = x ÷ a".encode()),
            ],
            True,
        ),
        # the division sign by default
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "division",
            [
                (b"sign", b" checked", "÷".encode()),
                (b"fraction_bar", b"", b"Fraction bar"),
            ],
            False,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "division",
            [
                (b"sign", b" checked", "÷".encode()),
                (b"fraction_bar", b"", b"Fraction bar"),
            ],
            False,
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "rule_places",
            [
                (b"whole", b" checked", b"Whole numbers"),
                (b"tenths", b" checked", b"Tenths"),
                (b"hundredths", b" checked", b"Hundredths"),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "rule_places",
            [
                (b"whole", b" checked", b"Whole numbers"),
                (b"tenths", b" checked", b"Tenths"),
                (b"hundredths", b" checked", b"Hundredths"),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b"/api/worksheets/numerical_patterns.pdf",
            "blanks",
            [
                (b"y", b" checked", b"Some y-values"),
                (b"x", b" checked", b"Some x-values"),
                (b"x_and_y", b" checked", b"Some of each"),
                (b"every_y", b" checked", b"Every y-value"),
            ],
            True,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            b"/api/worksheets/pattern_rules.pdf",
            "blanks",
            [
                (b"y", b" checked", b"Some y-values"),
                (b"x", b" checked", b"Some x-values"),
                (b"x_and_y", b" checked", b"Some of each"),
                (b"every_y", b" checked", b"Every y-value"),
            ],
            True,
        ),
        # every form by default, with an All box
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            b"/api/worksheets/slope_and_intercepts.pdf",
            "given",
            [
                (b"slope_intercept", b" checked", b"Slope-intercept form (y = mx + b)"),
                (b"standard", b" checked", b"Standard form (Ax + By = C)"),
                (
                    b"point_slope",
                    b" checked",
                    "Point-slope form (y \N{MINUS SIGN} y\N{SUBSCRIPT ONE} = "
                    "m(x \N{MINUS SIGN} x\N{SUBSCRIPT ONE}))".encode(),
                ),
                (b"point_and_slope", b" checked", b"A point and the slope"),
                (b"two_points", b" checked", b"Two points"),
                (b"vertical", b" checked", b"Vertical lines (x = a)"),
                (b"horizontal", b" checked", b"Horizontal lines (y = b)"),
                (b"table", b" checked", b"A table"),
                (b"graph", b" checked", b"A graph"),
            ],
            True,
        ),
        # every question by default, with an All box
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            b"/api/worksheets/slope_and_intercepts.pdf",
            "asked",
            [
                (b"slope", b" checked", b"Slope"),
                (b"rate_of_change", b" checked", b"Rate of change"),
                (b"y_intercept", b" checked", b"y-intercept"),
                (b"x_intercept", b" checked", b"x-intercept"),
                (b"zero", b" checked", b"Zero"),
                (b"slope_and_y_intercept", b" checked", b"Slope and y-intercept"),
            ],
            True,
        ),
        # numbers and ordered pairs by default: two, so no All box
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            b"/api/worksheets/slope_and_intercepts.pdf",
            "intercept_answers",
            [
                (b"number", b" checked", b"Numbers (2)"),
                (b"point", b" checked", b"Ordered pairs ((0, 2))"),
            ],
            False,
        ),
        # fractions and decimals by default: two, so no All box
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            b"/api/worksheets/slope_and_intercepts.pdf",
            "number_styles",
            [
                (b"fraction", b" checked", b"Fractions (5/2)"),
                (b"decimal", b" checked", b"Decimals (2.5)"),
            ],
            False,
        ),
        # every given by default, with an All box
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            b"/api/worksheets/writing_linear_equations.pdf",
            "given",
            [
                (b"slope_intercept", b" checked", b"Slope-intercept form (y = mx + b)"),
                (b"standard", b" checked", b"Standard form (Ax + By = C)"),
                (
                    b"point_slope",
                    b" checked",
                    "Point-slope form (y \N{MINUS SIGN} y\N{SUBSCRIPT ONE} = "
                    "m(x \N{MINUS SIGN} x\N{SUBSCRIPT ONE}))".encode(),
                ),
                (b"point_and_slope", b" checked", b"A point and the slope"),
                (b"two_points", b" checked", b"Two points"),
                (b"table", b" checked", b"A table"),
                (b"graph", b" checked", b"A graph"),
                (b"parallel", b" checked", b"A point and a parallel line"),
                (b"perpendicular", b" checked", b"A point and a perpendicular line"),
            ],
            True,
        ),
        # every form by default, with an All box
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            b"/api/worksheets/writing_linear_equations.pdf",
            "asked",
            [
                (b"slope_intercept", b" checked", b"Slope-intercept form (y = mx + b)"),
                (b"standard", b" checked", b"Standard form (Ax + By = C)"),
                (
                    b"point_slope",
                    b" checked",
                    "Point-slope form (y \N{MINUS SIGN} y\N{SUBSCRIPT ONE} = "
                    "m(x \N{MINUS SIGN} x\N{SUBSCRIPT ONE}))".encode(),
                ),
                (b"vertical", b" checked", b"Vertical lines (x = a)"),
                (b"horizontal", b" checked", b"Horizontal lines (y = b)"),
            ],
            True,
        ),
        # two, so no All box
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            b"/api/worksheets/writing_linear_equations.pdf",
            "number_styles",
            [
                (b"fraction", b" checked", b"Fractions (5/2)"),
                (b"decimal", b" checked", b"Decimals (2.5)"),
            ],
            False,
        ),
        # every given by default, with an All box
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            b"/api/worksheets/graphing_linear_equations.pdf",
            "given",
            [
                (b"slope_intercept", b" checked", b"Slope-intercept form (y = mx + b)"),
                (b"standard", b" checked", b"Standard form (Ax + By = C)"),
                (
                    b"point_slope",
                    b" checked",
                    "Point-slope form (y \N{MINUS SIGN} y\N{SUBSCRIPT ONE} = "
                    "m(x \N{MINUS SIGN} x\N{SUBSCRIPT ONE}))".encode(),
                ),
                (b"slope_and_intercept", b" checked", b"The slope and y-intercept"),
                (b"intercepts", b" checked", b"The x- and y-intercepts"),
                (b"point_and_slope", b" checked", b"A point and the slope"),
                (b"two_points", b" checked", b"Two points"),
                (b"vertical", b" checked", b"Vertical lines (x = a)"),
                (b"horizontal", b" checked", b"Horizontal lines (y = b)"),
                (b"graph", b" checked", b"A graph"),
            ],
            True,
        ),
        # both by default: two, so no All box
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            b"/api/worksheets/graphing_linear_equations.pdf",
            "asked",
            [
                (b"graph", b" checked", b"Graph the line"),
                (b"table", b" checked", b"Complete the table"),
            ],
            False,
        ),
        # every type by default, with an All box
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            b"/api/worksheets/order_of_operations.pdf",
            "question_types",
            [
                (b"value", b" checked", b"Find the value"),
                (b"next_step", b" checked", b"Choose the next step"),
                (b"has_value", b" checked", b"Which has the value?"),
                (b"first_operation", b" checked", b"Which operation first?"),
                (b"parentheses", b" checked", b"What the parentheses and brackets show"),
                (b"find_error", b" checked", b"Find the error"),
            ],
            True,
        ),
        # one and two levels by default, as exams' are, with an All box for the three
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            b"/api/worksheets/order_of_operations.pdf",
            "grouping",
            [
                (b"none", b"", f"No grouping: 20 {MINUS} 3 {TIMES} 4 + 6".encode()),
                (b"one", b" checked", f"One level: 8 {TIMES} (3.8 + 13.2) {MINUS} 6".encode()),
                (b"two", b" checked", f"Two levels: [45 {MINUS} (6 + 3)] {TIMES} 27".encode()),
            ],
            True,
        ),
        # every kind by default
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            b"/api/worksheets/order_of_operations.pdf",
            "numbers",
            [
                (b"whole", b" checked", b"Whole numbers"),
                (b"decimal", b" checked", b"Decimals"),
                (b"fraction", b" checked", b"Fractions"),
            ],
            True,
        ),
        # every type by default, with an All box
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b"/api/worksheets/word_problem_equations.pdf",
            "question_types",
            [
                (b"equation", b" checked", b"Equation for a story"),
                (b"operation_boxes", b" checked", b"Missing signs in an equation"),
                (b"value", b" checked", b"Value of the unknown in an equation"),
                (b"story_value", b" checked", b"Value of the unknown, with its story"),
                (b"write_and_solve", b" checked", b"Write an equation and solve it"),
                # the apostrophe, as HTML writes it
                (b"result_expression", b" checked", b"Expression for a story&#x27;s result"),
            ],
            True,
        ),
        # every number of operations by default, with an All box
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b"/api/worksheets/word_problem_equations.pdf",
            "operations",
            [
                (b"2", b" checked", b"2"),
                (b"3", b" checked", b"3"),
                (b"4", b" checked", b"4"),
            ],
            True,
        ),
        # both places by default: two, so no All box of their own
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b"/api/worksheets/word_problem_equations.pdf",
            "variable_places",
            [
                (
                    b"alone",
                    b" checked",
                    f"Alone on one side: c = 45 {MINUS} (5 {TIMES} 3) + 17".encode(),
                ),
                (
                    b"inside",
                    b" checked",
                    f"Inside the equation: 3 {TIMES} p {MINUS} 10 = 47".encode(),
                ),
            ],
            False,
        ),
        # both kinds by default: two, so no All box
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b"/api/worksheets/word_problem_equations.pdf",
            "numbers",
            [
                (b"whole", b" checked", b"Whole numbers"),
                (b"cents", b" checked", b"Money with cents"),
            ],
            False,
        ),
        # every type by default, with an All box
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            b"/api/worksheets/prime_composite.pdf",
            "question_types",
            [
                (b"factor_pairs", b" checked", b"Factor pairs with only composite numbers"),
                (b"count", b" checked", b"Count the primes or composites in a list"),
                (b"choose_two", b" checked", b"Choose the two primes or composites"),
                (b"between", b" checked", b"Primes between two numbers"),
                (b"whose_number", b" checked", b"Whose number is prime or composite"),
                (b"who_is_correct", b" checked", b"Who is correct?"),
                (b"each_number", b" checked", b"Prime, composite or neither for each number"),
                (b"list_factors", b" checked", b"List the factors, then decide"),
            ],
            True,
        ),
        (
            "/worksheets/factors-and-primes/odd-and-even-numbers/",
            b"/api/worksheets/odd_even.pdf",
            "question_types",
            [
                (b"pair_up", b" checked", b"Loop objects in pairs"),
                (b"in_pairs", b" checked", b"Count objects shown in pairs"),
                (b"draw", b" checked", b"Draw a number in pairs"),
                (b"blocks", b" checked", b"Read base-ten blocks"),
                (b"which_picture", b" checked", b"Find the picture with an even or odd count"),
                (b"row", b" checked", b"Circle even or odd under each number"),
                (b"statement", b" checked", b"Explain why a number is even or odd"),
                (b"which_number", b" checked", b"Find the even or odd numbers"),
                (b"which_list", b" checked", b"Find the even or odd numbers in a picture"),
                (b"missing_digit", b" checked", b"Find a missing ones digit"),
                (b"story", b" checked", b"Decide whether a group pairs up"),
            ],
            True,
        ),
        # every type and representation by default, with an All box
        (
            "/worksheets/fractions/naming-fractions/",
            b"/api/worksheets/naming_fractions.pdf",
            "question_types",
            [
                (b"name", b" checked", b"Name the fraction"),
                (b"shade", b" checked", b"Shade the fraction"),
                (b"share", b" checked", b"Share equally"),
                (b"draw_shares", b" checked", b"Draw the shares"),
            ],
            True,
        ),
        (
            "/worksheets/fractions/naming-fractions/",
            b"/api/worksheets/naming_fractions.pdf",
            "representations",
            [
                (b"strip", b" checked", b"Strips"),
                (b"grid", b" checked", b"Grids"),
                (b"circle", b" checked", b"Circles"),
                (b"other_shape", b" checked", b"Other shapes"),
                (b"group", b" checked", b"Groups of objects"),
            ],
            True,
        ),
        # every type by default, with an All box
        (
            "/worksheets/fractions/fractions-on-a-number-line/",
            b"/api/worksheets/fraction_number_lines.pdf",
            "question_types",
            [
                (b"name", b" checked", b"Name the point"),
                (b"mark", b" checked", b"Mark the point"),
                (b"distance", b" checked", b"Distance stories"),
                (b"divide", b" checked", b"Divide the line"),
                (b"compare", b" checked", b"Compare distances"),
            ],
            True,
        ),
        # every type, representation and kind of sharing by default, each with an All box
        (
            "/worksheets/fractions/comparing-fractions/",
            b"/api/worksheets/comparing_fractions.pdf",
            "question_types",
            [
                (b"compare", b" checked", b"Compare"),
                (b"explain", b" checked", b"Compare and explain"),
                (b"word", b" checked", b"Word problems"),
                (b"less_greater", b" checked", b"Less or greater than a model"),
                (b"draw", b" checked", b"Draw and compare"),
                (b"greatest", b" checked", b"Greatest and least"),
            ],
            True,
        ),
        (
            "/worksheets/fractions/comparing-fractions/",
            b"/api/worksheets/comparing_fractions.pdf",
            "representations",
            [
                (b"strip", b" checked", b"Strips"),
                (b"grid", b" checked", b"Grids"),
                (b"circle", b" checked", b"Circles"),
                (b"other_shape", b" checked", b"Other shapes"),
                (b"group", b" checked", b"Groups of objects"),
                (b"line", b" checked", b"Number lines"),
                (b"wall", b" checked", b"Fraction strip charts"),
                (b"none", b" checked", b"No picture"),
            ],
            True,
        ),
        (
            "/worksheets/fractions/comparing-fractions/",
            b"/api/worksheets/comparing_fractions.pdf",
            "shared",
            [
                (b"numerator", b" checked", b"Same numerator"),
                (b"denominator", b" checked", b"Same denominator"),
            ],
            False,
        ),
        # every type and representation by default, each with an All box
        (
            "/worksheets/fractions/equivalent-fractions/",
            b"/api/worksheets/equivalent_fractions.pdf",
            "question_types",
            [
                (b"show", b" checked", b"Show an equivalent fraction"),
                (b"models", b" checked", b"Find two equivalent models"),
                (b"find", b" checked", b"Find an equivalent fraction"),
                (b"two", b" checked", b"Two fractions for one picture"),
                (b"explain", b" checked", b"Explain equivalence"),
            ],
            True,
        ),
        (
            "/worksheets/fractions/equivalent-fractions/",
            b"/api/worksheets/equivalent_fractions.pdf",
            "representations",
            [
                (b"strip", b" checked", b"Strips"),
                (b"grid", b" checked", b"Grids"),
                (b"circle", b" checked", b"Circles"),
                (b"other_shape", b" checked", b"Other shapes"),
                (b"group", b" checked", b"Groups of objects"),
                (b"line", b" checked", b"Number lines"),
                (b"wall", b" checked", b"Fraction strip charts"),
                (b"none", b" checked", b"No picture"),
            ],
            True,
        ),
        # every type and representation by default, each with an All box
        (
            "/worksheets/fractions/unit-fractions/",
            b"/api/worksheets/unit_fractions.pdf",
            "question_types",
            [
                (b"one_part", b" checked", b"Name one part"),
                (b"claim", b" checked", b"Check a claim"),
                (b"statement", b" checked", b"Choose the true statement"),
                (b"sum", b" checked", b"Sums of unit fractions"),
                (b"equal_shares", b" checked", b"Equal shares of shapes"),
            ],
            True,
        ),
        (
            "/worksheets/fractions/unit-fractions/",
            b"/api/worksheets/unit_fractions.pdf",
            "representations",
            [
                (b"strip", b" checked", b"Strips"),
                (b"grid", b" checked", b"Grids"),
                (b"circle", b" checked", b"Circles"),
                (b"other_shape", b" checked", b"Other shapes"),
                (b"group", b" checked", b"Groups of objects"),
                (b"none", b" checked", b"No picture"),
            ],
            True,
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            b"/api/worksheets/sorting_figures.pdf",
            "question_types",
            [
                (b"name", b" checked", b"Name the figure"),
                (b"lists", b" checked", b"Group the figures"),
                (b"how_many", b" checked", b"Count figures with an attribute"),
                (b"statements", b" checked", b"True statements about a group"),
                (b"which_fits", b" checked", b"Fit two sets, or not a prism"),
                (b"objects", b" checked", b"Classify real objects"),
                (b"count_parts", b" checked", b"Count faces, edges, and vertices"),
                (b"flat_or_solid", b" checked", b"Two- or three-dimensional"),
                # the multiplication sign, in UTF-8
                (b"table", b" checked", b"Sort into a 2\xc3\x972 table"),
                (b"checks", b" checked", b"Tick attributes in a table"),
                (b"sorting_rule", b" checked", b"Find the sorting rule"),
                (b"sort", b" checked", b"Sort the figures"),
                (b"cut", b" checked", b"Shapes in a cut figure"),
                (b"groups", b" checked", b"Groups by attributes"),
            ],
            True,
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            b"/api/worksheets/sorting_figures.pdf",
            "drawn",
            [
                (b"flat", b" checked", b"Flat shapes"),
                (b"solids", b" checked", b"Solids"),
                (b"objects", b" checked", b"Real objects"),
            ],
            True,
        ),
        (
            "/worksheets/geometry/quadrilaterals/",
            b"/api/worksheets/quadrilaterals.pdf",
            "question_types",
            [
                (b"find", b" checked", b"Find the quadrilaterals"),
                (b"best_name", b" checked", b"Best name for a shape"),
                (b"group_name", b" checked", b"Best word for a group"),
                (b"not_named", b" checked", b"Figures none of the names fit"),
                (b"all_named", b" checked", b"Set the names all fit"),
                (b"cut", b" checked", b"Quadrilaterals in a cut figure"),
                (b"groups", b" checked", b"Groups by attributes"),
                (b"draw", b" checked", b"Draw a quadrilateral"),
                (b"clues", b" checked", b"Riddles and statements"),
            ],
            True,
        ),
        # every type of question by default, with an All box for the three
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            b"/api/worksheets/base_ten_blocks.pdf",
            "questions",
            [
                (b"write_number", b" checked", b"Write the number"),
                (b"add", b" checked", b"Add"),
                (b"subtract", b" checked", b"Subtract"),
            ],
            True,
        ),
        # every question form and answer form by default, under From and To, each with an All box
        (
            "/worksheets/place-value/",
            b"/api/worksheets/place_value.pdf",
            "given_mix",
            [
                (b"standard", b" checked", b"standard form"),
                (b"expanded", b" checked", b"expanded form"),
                (b"unit", b" checked", b"unit form"),
                (b"expanded_notation", b" checked", b"expanded notation"),
                (b"word", b" checked", b"word form"),
            ],
            True,
        ),
        (
            "/worksheets/place-value/",
            b"/api/worksheets/place_value.pdf",
            "asked_mix",
            [
                (b"standard", b" checked", b"standard form"),
                (b"expanded", b" checked", b"expanded form"),
                (b"unit", b" checked", b"unit form"),
                (b"expanded_notation", b" checked", b"expanded notation"),
                (b"word", b" checked", b"word form"),
            ],
            True,
        ),
    ],
)
def test_a_checkbox_group_sends_each_ticked_choice_s_id_and_shows_its_name(
    url: str,
    action: bytes,
    name: str,
    expected: list[tuple[bytes, bytes, bytes]],
    all_box: bool,
    client: Client,
) -> None:
    """
    Each checkbox in a group sends its ID when ticked and displays its name, with the defaults
    ticked.

    A group of more than two also has an All box, which has no name, so it is never sent.
    Whether its script works is checked manually in a browser.
    """
    content = client.get(url).content
    form = re.search(rb'<form [^>]*?action="' + action + rb'".*?</form>', content, re.S)
    assert form is not None
    # the group's own div: another group on the form may have an All box
    group = re.search(
        rb'<div class="choices" role="group"(?:(?!</div>).)*?name="'
        + name.encode()
        + rb'"(?:(?!</div>).)*</div>',
        form.group(),
        re.S,
    )

    assert group is not None
    assert (
        re.findall(
            rb'<input type="checkbox" name="'
            + name.encode()
            + rb'" value="(\w+)"( checked)?> ([^<]+)<',
            group.group(),
        )
        == expected
    )
    assert (b"data-all" in group.group()) is all_box


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", True),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_place_value_page_keeps_from_and_to_different(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the place-value page includes the script that disables the button while From equals To.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"function blockSameForms()" in content) is script


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", True),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_input_output_tables_page_shows_missing_table_values_only_for_tables_to_fill_in(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the input-output tables page includes the script that shows the Missing table values
    radio buttons only while the table type is ticked and multiple choice, which shows complete
    tables, is not.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"function showBlanks()" in content) is script


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", True),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", True),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_number_pattern_pages_show_table_settings_only_while_tables_are_asked(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the numerical patterns and finding a pattern's rule pages include the script that shows
    the table settings only while a table is asked.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"input[name=blanks][value=every_y]" in content) is script


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", True),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_slope_and_intercepts_page_shows_intercepts_as_only_for_an_intercept(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the slope and intercepts page includes the script that shows the Intercepts as
    checkboxes while the y- or x-intercept is ticked, and hides them otherwise.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"function showInterceptAnswers()" in content) is script


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", True),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", True),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_line_pages_show_blank_grids_only_with_two_points(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the two line pages include the script that shows the Blank grid beside two points
    checkbox while Two points is ticked, and hides it otherwise.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"function showBlankGrids()" in content) is script


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", True),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_writing_page_shows_statements_only_with_vertical_or_horizontal_lines(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the writing linear equations page includes the script that shows the Also ask for the
    slope or direction checkbox while Vertical lines or Horizontal lines is ticked, and hides it
    otherwise.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (b"function showStatements()" in content) is script


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/worksheets/basic-operations/arithmetic/", None),
        ("/worksheets/basic-operations/word-problems/", None),
        ("/worksheets/basic-operations/strip-choice/", None),
        ("/worksheets/basic-operations/base-ten-blocks/", None),
        ("/worksheets/basic-operations/multiplication-models/", None),
        ("/worksheets/place-value/", None),
        ("/worksheets/data-and-graphs/", None),
        (
            # tables to complete only
            "/worksheets/algebra-and-functions/input-output-tables/",
            b'<script id="tile-types" type="application/json">["table"]</script>',
        ),
        (
            # tables to complete only
            "/worksheets/algebra-and-functions/numerical-patterns/",
            b'<script id="tile-types" type="application/json">["table"]</script>',
        ),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", None),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", None),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", None),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", None),
        (
            # the types with a form whose answer is a number the question doesn't print
            "/worksheets/algebra-and-functions/order-of-operations/",
            b'<script id="tile-types" type="application/json">'
            b'["value", "next_step", "has_value", "first_operation"]</script>',
        ),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", None),
        (
            # the types with a counting form, whose answer the question doesn't print
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            b'<script id="tile-types" type="application/json">'
            b'["factor_pairs", "count", "between", "each_number"]</script>',
        ),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", None),
        ("/worksheets/fractions/naming-fractions/", None),
        (
            # every type but dividing a line, which has no single answer
            "/worksheets/fractions/fractions-on-a-number-line/",
            b'<script id="tile-types" type="application/json">'
            b'["name", "mark", "distance", "compare"]</script>',
        ),
        (
            # comparing, word problems, and the greatest and least: the types with one answer
            "/worksheets/fractions/comparing-fractions/",
            b'<script id="tile-types" type="application/json">'
            b'["compare", "word", "greatest"]</script>',
        ),
        (
            # showing, finding, and two fractions for one picture: the types with one answer
            "/worksheets/fractions/equivalent-fractions/",
            b'<script id="tile-types" type="application/json">["show", "find", "two"]</script>',
        ),
        (
            # one part, sums and equal shares: the types with one answer
            "/worksheets/fractions/unit-fractions/",
            b'<script id="tile-types" type="application/json">'
            b'["one_part", "sum", "equal_shares"]</script>',
        ),
        (
            # a figure's name, how many have an attribute, how many parts, how many figures are
            # two- or three-dimensional, a cut figure's how many, and a groups question's groups:
            # the types with one answer
            "/worksheets/geometry/sorting-shapes-and-solids/",
            b'<script id="tile-types" type="application/json">'
            b'["name", "how_many", "count_parts", "flat_or_solid", "cut", "groups"]</script>',
        ),
        (
            # how many, a shape's best name, a group's, a cut figure's how many, and a groups
            # question: the types with one answer
            "/worksheets/geometry/quadrilaterals/",
            b'<script id="tile-types" type="application/json">'
            b'["find", "best_name", "group_name", "cut", "groups"]</script>',
        ),
        ("/worksheets/legacy/", None),
    ],
)
def test_the_tile_types_script_greys_out_types_tiles_cant_ask(
    client: Client, url: str, expected: bytes | None
) -> None:
    """
    Only the input-output tables, numerical patterns, prime and composite, order of operations,
    fractions on a number line, comparing, equivalent and unit fractions, sorting shapes and
    solids, and quadrilaterals pages include the script that greys out, while self-check tiles
    are ticked, the question types a tiles sheet can't ask, with the data of those it keeps: for
    input-output tables and numerical patterns, every type but tables to complete goes; prime and
    composite and order of operations drop those with no form whose answer the question doesn't
    print; the others drop the types with no single answer, such as dividing a line.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    found = re.search(rb'<script id="tile-types".*?</script>', content)
    assert (found.group() if found else None, b"function greyOutTypes()" in content) == (
        expected,
        expected is not None,
    )


@pytest.mark.parametrize(
    ("url", "tiles_script", "titles_script", "representation_script"),
    [
        ("/worksheets/basic-operations/arithmetic/", True, True, False),
        ("/worksheets/basic-operations/word-problems/", True, False, True),
        ("/worksheets/basic-operations/strip-choice/", False, False, False),
        ("/worksheets/basic-operations/base-ten-blocks/", True, False, False),
        ("/worksheets/basic-operations/multiplication-models/", False, False, False),
        ("/worksheets/place-value/", True, False, False),
        ("/worksheets/data-and-graphs/", False, False, False),
        ("/worksheets/algebra-and-functions/input-output-tables/", True, False, False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", True, False, False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", True, False, False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", True, False, False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", True, False, False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", True, False, False),
        ("/worksheets/algebra-and-functions/order-of-operations/", True, False, False),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            True,
            False,
            False,
        ),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", True, False, False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False, False, False),
        ("/worksheets/fractions/naming-fractions/", True, False, False),
        ("/worksheets/fractions/fractions-on-a-number-line/", True, False, False),
        ("/worksheets/fractions/comparing-fractions/", True, False, False),
        ("/worksheets/fractions/equivalent-fractions/", True, False, False),
        ("/worksheets/fractions/unit-fractions/", True, False, False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", True, False, False),
        ("/worksheets/geometry/quadrilaterals/", True, False, False),
        ("/worksheets/legacy/", False, False, False),
    ],
)
def test_ticking_self_check_tiles_asks_for_12_questions(
    client: Client, url: str, tiles_script: bool, titles_script: bool, representation_script: bool
) -> None:
    """
    The arithmetic, word problems, base-ten blocks, place-value, input-output tables, numerical
    patterns, finding a pattern's rule, the three line pages, the order of operations page, the
    prime and composite page, the five fractions pages, the sorting shapes and solids page and the
    quadrilaterals page include the script that sets problems to 12 for tiles.

    The other pages have no self-check tiles box, and so no script. Whether the script works is
    checked manually in a browser. Only the arithmetic page has the operation names that its other
    script puts in the title, and only the word problems page has the titles that its
    representation script puts in the title (that script also hides "Leave out the hints" for
    text only).
    """
    content = client.get(url).content
    assert (b"selfCheckTiles.checked ? 12 : problems.defaultValue" in content) is tiles_script
    assert (b'id="operation-titles"' in content) is titles_script
    assert (b'id="representation-titles"' in content) is representation_script


@pytest.mark.parametrize(
    ("url", "script_id", "expected"),
    [
        # the operations each representation can show, for the script to grey out the others
        (
            "/worksheets/basic-operations/word-problems/",
            "representation-operations",
            b'<script id="representation-operations" type="application/json">'
            b'{"strip": ["add", "subtract", "multiply", "divide"], '
            b'"none": ["add", "subtract", "multiply", "divide"], '
            b'"number_line": ["add", "subtract"], '
            b'"blocks": ["add", "subtract"], '
            b'"equation": ["add", "subtract", "multiply", "divide"]}</script>',
        ),
        # the title of a sheet choosing each representation offered as multiple choice
        (
            "/worksheets/basic-operations/word-problems/",
            "choice-titles",
            b'<script id="choice-titles" type="application/json">'
            b'{"number_line": "Word Problems \\u2014 Number Line multiple choice", '
            b'"equation": "Word Problems \\u2014 Equation multiple choice"}</script>',
        ),
        ("/worksheets/basic-operations/arithmetic/", "representation-operations", None),
        ("/worksheets/basic-operations/arithmetic/", "choice-titles", None),
        ("/worksheets/basic-operations/strip-choice/", "representation-operations", None),
        ("/worksheets/basic-operations/strip-choice/", "choice-titles", None),
        ("/worksheets/basic-operations/base-ten-blocks/", "representation-operations", None),
        ("/worksheets/basic-operations/base-ten-blocks/", "choice-titles", None),
        ("/worksheets/basic-operations/multiplication-models/", "representation-operations", None),
        ("/worksheets/basic-operations/multiplication-models/", "choice-titles", None),
        ("/worksheets/place-value/", "representation-operations", None),
        ("/worksheets/place-value/", "choice-titles", None),
        ("/worksheets/data-and-graphs/", "representation-operations", None),
        ("/worksheets/data-and-graphs/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/input-output-tables/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            "representation-operations",
            None,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/numerical-patterns/", "choice-titles", None),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            "representation-operations",
            None,
        ),
        ("/worksheets/algebra-and-functions/order-of-operations/", "choice-titles", None),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            "representation-operations",
            None,
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            "choice-titles",
            None,
        ),
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            "representation-operations",
            None,
        ),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", "representation-operations", None),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", "choice-titles", None),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", "choice-titles", None),
        ("/worksheets/fractions/naming-fractions/", "representation-operations", None),
        ("/worksheets/fractions/naming-fractions/", "choice-titles", None),
        ("/worksheets/fractions/fractions-on-a-number-line/", "representation-operations", None),
        ("/worksheets/fractions/fractions-on-a-number-line/", "choice-titles", None),
        ("/worksheets/fractions/comparing-fractions/", "representation-operations", None),
        ("/worksheets/fractions/equivalent-fractions/", "representation-operations", None),
        ("/worksheets/fractions/comparing-fractions/", "choice-titles", None),
        ("/worksheets/fractions/equivalent-fractions/", "choice-titles", None),
        ("/worksheets/fractions/unit-fractions/", "representation-operations", None),
        ("/worksheets/fractions/unit-fractions/", "choice-titles", None),
        ("/worksheets/geometry/sorting-shapes-and-solids/", "representation-operations", None),
        ("/worksheets/geometry/sorting-shapes-and-solids/", "choice-titles", None),
        ("/worksheets/geometry/quadrilaterals/", "representation-operations", None),
        ("/worksheets/geometry/quadrilaterals/", "choice-titles", None),
    ],
)
def test_the_representation_script_s_data(
    client: Client, url: str, script_id: str, expected: bytes | None
) -> None:
    """
    The word problems page has the data its representation script needs: the operations each
    representation can show, to grey out the others, and the title of a sheet choosing each
    representation offered as multiple choice. Whether the scripts work is checked manually in a
    browser.
    """
    found = re.search(
        rb'<script id="' + script_id.encode() + rb'".*?</script>', client.get(url).content
    )
    assert (found.group() if found else None) == expected


@pytest.mark.parametrize(
    ("url", "forms"),
    [
        (
            "/worksheets/basic-operations/arithmetic/",
            [(b"/api/worksheets/basic_operations.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/basic-operations/word-problems/",
            [(b"/api/worksheets/word_problems.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/basic-operations/strip-choice/",
            [(b"/api/worksheets/strip_choice.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            [(b"/api/worksheets/base_ten_blocks.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/basic-operations/multiplication-models/",
            [(b"/api/worksheets/multiplication_models.pdf", b" data-check-first")],
        ),
        ("/worksheets/place-value/", [(b"/api/worksheets/place_value.pdf", b" data-check-first")]),
        (
            "/worksheets/data-and-graphs/",
            [(b"/api/worksheets/data_graphs.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            [(b"/api/worksheets/input_output_tables.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            [(b"/api/worksheets/numerical_patterns.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            [(b"/api/worksheets/pattern_rules.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            [(b"/api/worksheets/slope_and_intercepts.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            [(b"/api/worksheets/writing_linear_equations.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            [(b"/api/worksheets/graphing_linear_equations.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            [(b"/api/worksheets/order_of_operations.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            [(b"/api/worksheets/word_problem_equations.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            [(b"/api/worksheets/prime_composite.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/factors-and-primes/odd-and-even-numbers/",
            [(b"/api/worksheets/odd_even.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/fractions/naming-fractions/",
            [(b"/api/worksheets/naming_fractions.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/fractions/fractions-on-a-number-line/",
            [(b"/api/worksheets/fraction_number_lines.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/fractions/comparing-fractions/",
            [(b"/api/worksheets/comparing_fractions.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/fractions/equivalent-fractions/",
            [(b"/api/worksheets/equivalent_fractions.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/fractions/unit-fractions/",
            [(b"/api/worksheets/unit_fractions.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            [(b"/api/worksheets/sorting_figures.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/geometry/quadrilaterals/",
            [(b"/api/worksheets/quadrilaterals.pdf", b" data-check-first")],
        ),
        (
            "/worksheets/legacy/",
            [
                (b"/api/worksheets/block.pdf", b""),
                (b"/api/worksheets/word.pdf", b""),
                (b"/api/worksheets/strip.pdf", b""),
                (b"/api/worksheets/number_line.pdf", b""),
                (b"/api/worksheets/number_line_mc.pdf", b""),
                (b"/api/worksheets/multiplication_mc.pdf", b""),
                (b"/api/worksheets/data_graph.pdf", b""),
                (b"/api/worksheets/data_graph_mc.pdf", b""),
                (b"/api/worksheets/worksheet.pdf", b""),
            ],
        ),
    ],
)
def test_only_core_forms_check_their_options_before_opening_a_tab(
    client: Client, url: str, forms: list[tuple[bytes, bytes]]
) -> None:
    """
    Only core kinds' forms are marked to have their options checked before a tab opens.

    The server rejects invalid options before drawing anything, so the check costs nothing for a
    core kind. A legacy kind draws its PDF immediately, so checking first would draw it twice,
    and its forms are not marked. Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert re.findall(rb'<form [^>]*?action="([^"]+)"[^>]*?( data-check-first)?>', content) == forms


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "/worksheets/basic-operations/arithmetic/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"addition_x", b"Addition x"),
                (b"addition_y", b"Addition y"),
                (b"addition_sum_range", b"Addition Sum range"),
                (b"addition_mix_xy_yx", b"Addition Mix x+y, y+x"),
                (b"subtraction_x", b"Subtraction x"),
                (b"subtraction_y", b"Subtraction y"),
                (
                    b"subtraction_allow_negative_answers",
                    b"Subtraction Allow negative answers",
                ),
                (b"multiplication_x", b"Multiplication x"),
                (b"multiplication_y", b"Multiplication y"),
                (b"multiplication_product_range", b"Multiplication Product range"),
                (
                    b"multiplication_mix_xy_yx",
                    "Multiplication Mix x\N{DOT OPERATOR}y, y\N{DOT OPERATOR}x".encode(),
                ),
                (b"division_x", b"Division x"),
                (b"division_y", b"Division y"),
                (b"missing_number", b"Missing number"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/basic-operations/word-problems/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"max_number", b"Largest number in addition and subtraction"),
                (b"max_groups", b"Largest number of groups"),
                (b"max_group_size", b"Largest group size"),
                (b"representation", b"Representation"),
                (b"no_hints", b"Leave out the hints"),
                (b"black_and_white", b"Black and white blocks"),
                (b"work_box", b"Include working out space"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/basic-operations/strip-choice/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"max_number", b"Largest number"),
                (b"max_groups", b"Largest number of groups"),
                (b"max_group_size", b"Largest group size"),
                (b"answer_key", b"Add an answer key page"),
            ],
        ),
        (
            "/worksheets/basic-operations/base-ten-blocks/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"min_number", b"Smallest number"),
                (b"max_number", b"Largest number"),
                (b"black_and_white", b"Black and white blocks"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/basic-operations/multiplication-models/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"max_factor", b"Largest factor"),
                (b"max_product", b"Largest product"),
                (b"no_jump_labels", b"Leave the number-line jumps unnumbered"),
                (b"answer_key", b"Add an answer key page"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/input-output-tables/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_addend", b"Largest number added/subtracted"),
                (b"largest_smaller_factor", b"Largest smaller factor or divisor"),
                (b"largest_number", b"Largest number"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_addend", b"Largest number added or subtracted"),
                (b"largest_factor", b"Largest multiplier or divisor"),
                (b"any_hundredths", b"Any hundredths"),
                (b"decimal_x", b"Decimal x-values"),
                (b"number_bank", b"Answer bank"),
                (b"largest_number", b"Largest number"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_addend", b"Largest number added or subtracted"),
                (b"largest_factor", b"Largest multiplier or divisor"),
                (b"any_hundredths", b"Any hundredths"),
                (b"decimal_x", b"Decimal x-values"),
                (b"number_bank", b"Answer bank"),
                (b"largest_number", b"Largest number"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/slope-and-intercepts/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"blank_grids", b"Blank grid beside two points"),
                (b"largest_coordinate", b"Largest number in a point"),
                (b"largest_denominator", b"Largest denominator"),
                (b"whole_intercepts", b"Whole-number intercepts only"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/writing-linear-equations/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"blank_grids", b"Blank grid beside two points"),
                (b"statements", b"Also ask for the slope or direction"),
                (b"largest_coordinate", b"Largest number in a point"),
                (b"largest_denominator", b"Largest denominator"),
                (b"whole_intercepts", b"Whole-number intercepts only"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/graphing-linear-equations/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_coordinate", b"Largest number in a point"),
                (b"largest_denominator", b"Largest denominator"),
                (b"whole_intercepts", b"Whole-number intercepts only"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"implied", b"Multiplication without a sign: 3(25 + 19)"),
                (b"largest_number", b"Largest number in an expression"),
                (b"largest_multiplier", b"Largest multiplier or divisor"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_number", b"Largest number"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_number", b"Largest number"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/fractions/naming-fractions/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"denominators", b"Denominators"),
                (b"black_and_white", b"Black and white pictures"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/fractions/fractions-on-a-number-line/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"denominators", b"Denominators"),
                (b"black_and_white", b"Black and white pictures"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/factors-and-primes/odd-and-even-numbers/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"largest_number", b"Largest number"),
                (b"include_zero", b"Include 0"),
                (b"black_and_white", b"Black and white blocks"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
            ],
        ),
        (
            "/worksheets/geometry/sorting-shapes-and-solids/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"turn_figures", b"Turn flat shapes"),
                (b"word_list", b"Word list"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
        (
            "/worksheets/geometry/quadrilaterals/",
            [
                (b"title", b"Title"),
                (b"label", b"Label"),
                (b"name_line", b"Add Name/Date blanks"),
                (b"problems", b"Problems"),
                (b"turn_figures", b"Turn figures"),
                (b"word_list", b"Word list"),
                (b"multiple_choice", b"Multiple choice"),
                (b"answer_key", b"Add an answer key page"),
                (b"self_check_tiles", b"Self-check tile answers"),
            ],
        ),
    ],
)
def test_each_field_carries_its_label_for_the_check_first_messages(
    client: Client, url: str, expected: list[tuple[bytes, bytes]]
) -> None:
    """
    Each field's data-label supplies the label that begins a rejected option's message.

    The tile pattern's radio buttons and the operations' checkboxes have none, as no message
    names them.
    """
    content = client.get(url).content
    assert re.findall(rb'name="(\w+)" data-label="([^"]+)"', content) == expected


@pytest.mark.parametrize(
    ("url", "name", "expected"),
    [
        # a label plain enough: its description is a mouseover, not a hint under the field
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            "largest_number",
            (
                f"Answers and later steps can be larger: 25(5) {TIMES} 12 = 1,500.".encode(),
                b"Largest number in an expression",
                None,
            ),
        ),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            "largest_multiplier",
            (
                b"The smaller number in each multiplication, and every divisor, is at most this.",
                b"Largest multiplier or divisor",
                None,
            ),
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            "largest_number",
            (
                b"Every number in a story, its equation and the working is at most this.",
                b"Largest number",
                None,
            ),
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            "largest_number",
            (
                b"Every x and y in every table and graph is at most this; a wrong choice&#x27;s "
                b"may be a little more.",
                b"Largest number",
                None,
            ),
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            "largest_number",
            (
                b"Every x and y in every table and graph is at most this; a wrong choice&#x27;s "
                b"may be a little more.",
                b"Largest number",
                None,
            ),
        ),
        # a field whose description is a hint has no mouseover
        (
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
            "largest_number",
            (
                None,
                b"Largest number",
                b"No number to judge prime or composite is larger. A number whose factor pairs "
                b"are asked for can be up to twice it.",
            ),
        ),
        # a checkbox's hint names what its own page's question types leave out or offer
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            "number_bank",
            (
                None,
                b"Answer bank",
                b"The missing numbers to choose from, with a few wrong ones.",
            ),
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            "number_bank",
            (
                None,
                b"Answer bank",
                b"The missing numbers or words to choose from, with a few wrong ones.",
            ),
        ),
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            "multiple_choice",
            (
                None,
                b"Multiple choice",
                b"Multiple choice: tables or graphs to choose from, instead of tables to complete "
                b"and points to plot.",
            ),
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            "multiple_choice",
            (
                None,
                b"Multiple choice",
                b"Multiple choice: tables, graphs, sentences or numbers to choose from, instead of "
                b"tables and sentences to complete, and numbers to write.",
            ),
        ),
        (
            "/worksheets/factors-and-primes/odd-and-even-numbers/",
            "largest_number",
            (
                None,
                b"Largest number",
                b"No number on the sheet is larger. Pictures to count show at most 40 objects, "
                b"and base-ten blocks at most 999.",
            ),
        ),
    ],
)
def test_a_description_is_a_mouseover_or_a_hint(
    client: Client, url: str, name: str, expected: tuple[bytes | None, bytes, bytes | None]
) -> None:
    """
    A field's label carries its description as a mouseover (its title) when the options class
    marks it so, and otherwise shows it as a hint under the field.

    A number field's name comes before its box, and a checkbox's after it.
    """
    content = client.get(url).content
    found = re.search(
        rb'<label(?: title="([^"]*)")?>([^<]*?)\s*<input type="(?:number|checkbox)" name="'
        + name.encode()
        + rb'"[^>]*>([^<]*)(?:<small class="hint">([^<]*)</small>)?',
        content,
    )
    assert found is not None
    title, before, after, hint = found.groups()
    assert (title, before or after.strip(), hint) == expected


def test_legacy_page(client: Client) -> None:
    """
    The legacy page has a form for each of the nine imported scripts, the top bar, the catalogue
    sidebar, the feedback link, toonarmycaptain.com and the Buy Me a Coffee link.

    The form actions are compared as a whole, in order, so an omitted script, or the basic
    operations form appearing here, makes them differ.
    """
    content = client.get("/worksheets/legacy/").content

    assert re.findall(rb'action="([^"]+)"', content) == [
        b"/api/worksheets/block.pdf",
        b"/api/worksheets/word.pdf",
        b"/api/worksheets/strip.pdf",
        b"/api/worksheets/number_line.pdf",
        b"/api/worksheets/number_line_mc.pdf",
        b"/api/worksheets/multiplication_mc.pdf",
        b"/api/worksheets/data_graph.pdf",
        b"/api/worksheets/data_graph_mc.pdf",
        b"/api/worksheets/worksheet.pdf",
    ]
    assert get_links(content) == [
        # the top bar
        "/",
        "/worksheets/",
        # the sidebar
        "/worksheets/basic-operations/arithmetic/",
        "/worksheets/basic-operations/word-problems/",
        "/worksheets/basic-operations/strip-choice/",
        "/worksheets/basic-operations/base-ten-blocks/",
        "/worksheets/basic-operations/multiplication-models/",
        "/worksheets/place-value/",
        "/worksheets/data-and-graphs/",
        "/worksheets/algebra-and-functions/input-output-tables/",
        "/worksheets/algebra-and-functions/numerical-patterns/",
        "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
        "/worksheets/algebra-and-functions/slope-and-intercepts/",
        "/worksheets/algebra-and-functions/writing-linear-equations/",
        "/worksheets/algebra-and-functions/graphing-linear-equations/",
        "/worksheets/algebra-and-functions/order-of-operations/",
        "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
        "/worksheets/factors-and-primes/prime-and-composite-numbers/",
        "/worksheets/factors-and-primes/odd-and-even-numbers/",
        "/worksheets/fractions/naming-fractions/",
        "/worksheets/fractions/fractions-on-a-number-line/",
        "/worksheets/fractions/unit-fractions/",
        "/worksheets/fractions/equivalent-fractions/",
        "/worksheets/fractions/comparing-fractions/",
        "/worksheets/geometry/sorting-shapes-and-solids/",
        "/worksheets/geometry/quadrilaterals/",
        # the footer
        "/feedback/?from=/worksheets/legacy/",
        "https://toonarmycaptain.com",
        "https://buymeacoffee.com/toonarmycaptain",
    ]


@pytest.mark.parametrize(
    ("url", "location"),
    [
        # a group of several sheets sends its own path on to its first sheet
        ("/worksheets/basic-operations/", "/worksheets/basic-operations/arithmetic/"),
        (
            "/worksheets/algebra-and-functions/",
            "/worksheets/algebra-and-functions/input-output-tables/",
        ),
        ("/worksheets/fractions/", "/worksheets/fractions/naming-fractions/"),
        # a group of several sheets
        (
            "/worksheets/factors-and-primes/",
            "/worksheets/factors-and-primes/prime-and-composite-numbers/",
        ),
        # where input-output tables were before their group had a second sheet
        (
            "/worksheets/input-output-tables/",
            "/worksheets/algebra-and-functions/input-output-tables/",
        ),
    ],
)
def test_group_and_old_paths_redirect(client: Client, url: str, location: str) -> None:
    """A group's own path, and a sheet's old one, redirect to the sheet's page."""
    response = client.get(url)
    assert (response.status_code, response["Location"]) == (302, location)


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", True),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", False),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_data_graphs_page_greys_out_questions_and_sets_its_tiles(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the data and graphs page includes its script, with the questions each set of graphs and
    tables can make: it greys out the questions the ticked ones can't make, with a note, and
    with tiles, sets the problems to the tiles the ticked word problems take.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (
        b"function greyQuestions()" in content,
        b"function limitProblems(reset)" in content,
        b'<script id="question-availability"' in content,
    ) == (script, script, script)


def test_the_data_graphs_script_s_data(client: Client) -> None:
    """
    The question availability the data and graphs script reads: for each of the 64 sets of
    graphs and tables, their values joined by commas in the order of the boxes, the questions
    they can make.
    """
    content = client.get("/worksheets/data-and-graphs/").content
    found = re.search(
        rb'<script id="question-availability" type="application/json">(.*?)</script>', content
    )
    assert found is not None
    availability = json.loads(found.group(1))
    assert (
        len(availability),
        availability[""],
        availability["table"],
        availability["pictograph"],
        availability["table,tally_table"],
        availability["table,tally_table,pictograph,bar_graph,dot_plot,list"],
    ) == (
        64,
        [],
        ["one_step", "two_step"],
        ["read_counts", "find_error", "doesnt_match", "one_step", "two_step"],
        ["another_display", "read_counts", "find_error", "one_step", "two_step"],
        [
            "another_display",
            "read_counts",
            "find_error",
            "doesnt_match",
            "one_step",
            "two_step",
        ],
    )


@pytest.mark.parametrize(
    ("url", "expected", "strip_limit"),
    [
        # the largest number of groups and largest group size, for multiplication and division
        (
            "/worksheets/basic-operations/word-problems/",
            [(b"multiply divide", b"max_groups"), (b"multiply divide", b"max_group_size")],
            True,
        ),
        # Strip Diagram multiple choice's number of groups caps addition and subtraction too
        (
            "/worksheets/basic-operations/strip-choice/",
            [(b"multiply divide", b"max_group_size")],
            False,
        ),
        # the largest number added or subtracted, or multiplier or divisor, for the rule's
        # operation
        (
            "/worksheets/algebra-and-functions/numerical-patterns/",
            [(b"add subtract", b"largest_addend"), (b"multiply divide", b"largest_factor")],
            False,
        ),
        (
            "/worksheets/algebra-and-functions/finding-a-patterns-rule/",
            [(b"add subtract", b"largest_addend"), (b"multiply divide", b"largest_factor")],
            False,
        ),
        # the arithmetic page's division fields have a script of their own
        ("/worksheets/basic-operations/arithmetic/", [], False),
    ],
)
def test_fields_for_some_operations_name_them(
    client: Client, url: str, expected: list[tuple[bytes, bytes]], strip_limit: bool
) -> None:
    """
    A field for some operations only names them on its label, for the script that shows it only
    while one of them is ticked. The word problems page's script also lowers the largest number
    of groups to the 12 a strip diagram has room for.

    Whether the scripts work is checked manually in a browser.
    """
    content = client.get(url).content
    labels = rb'<label data-operations="([^"]+)">[^<]*<input type="number" name="([^"]+)"'
    assert re.findall(labels, content) == expected
    assert (b'drawn().includes("strip") ? 12 : mostGroups' in content) is strip_limit


def test_the_steps_radios_show_for_the_representations_with_two_steps(client: Client) -> None:
    """
    The word problems page's script shows the Steps radios only while a representation that can
    show two steps, one of ``TWO_STEP_REPRESENTATIONS``, is picked. Whether the script works is
    checked manually in a browser.
    """
    content = client.get("/worksheets/basic-operations/word-problems/").content
    found = re.search(rb"const twoStepRepresentations = \[([^\]]*)\]", content)
    shown = set(re.findall(rb'"([a-z_]+)"', found.group(1))) if found else set()
    assert shown == {representation.value.encode() for representation in TWO_STEP_REPRESENTATIONS}


@pytest.mark.parametrize(
    "url",
    [
        "/worksheets/fractions/naming-fractions/",
        "/worksheets/fractions/fractions-on-a-number-line/",
        "/worksheets/fractions/comparing-fractions/",
        "/worksheets/fractions/equivalent-fractions/",
        "/worksheets/fractions/unit-fractions/",
    ],
)
def test_fraction_style_labels_show_each_fraction_drawn(client: Client, url: str) -> None:
    """
    A fractions page's Fraction style checkboxes show each style's fraction as it looks, as
    markup: stacked, with a slash, and slanted, each ticked by default.
    """
    content = client.get(url).content
    assert re.findall(
        rb'<input type="checkbox" name="fraction_styles" value="(\w+)"( checked)?> (.+?)</label>',
        content,
    ) == [
        (
            b"stacked",
            b" checked",
            b'<span class="stacked-fraction" aria-label="3 over 4"><span>3</span><span>4</span>'
            b"</span>",
        ),
        (b"slash", b" checked", b"3/4"),
        (
            b"slanted",
            b" checked",
            b'<span class="slanted-fraction" aria-label="3 slash 4"><sup>3</sup>&frasl;<sub>4</sub>'
            b"</span>",
        ),
    ]


@pytest.mark.parametrize(
    ("url", "script"),
    [
        ("/worksheets/basic-operations/arithmetic/", False),
        ("/worksheets/basic-operations/word-problems/", False),
        ("/worksheets/basic-operations/strip-choice/", False),
        ("/worksheets/basic-operations/base-ten-blocks/", False),
        ("/worksheets/basic-operations/multiplication-models/", False),
        ("/worksheets/place-value/", False),
        ("/worksheets/data-and-graphs/", False),
        ("/worksheets/algebra-and-functions/input-output-tables/", False),
        ("/worksheets/algebra-and-functions/numerical-patterns/", False),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", False),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", False),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", False),
        ("/worksheets/algebra-and-functions/order-of-operations/", False),
        ("/worksheets/algebra-and-functions/equations-for-multi-step-problems/", False),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", False),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", True),
        ("/worksheets/fractions/naming-fractions/", False),
        ("/worksheets/fractions/fractions-on-a-number-line/", False),
        ("/worksheets/fractions/comparing-fractions/", False),
        ("/worksheets/fractions/equivalent-fractions/", False),
        ("/worksheets/fractions/unit-fractions/", False),
        ("/worksheets/geometry/sorting-shapes-and-solids/", False),
        ("/worksheets/geometry/quadrilaterals/", False),
        ("/worksheets/legacy/", False),
    ],
)
def test_the_odd_and_even_page_greys_out_missing_digits_below_its_smallest_largest_number(
    client: Client, url: str, script: bool
) -> None:
    """
    Only the odd and even page includes the script that disables the Find a missing ones digit box
    while Largest number is below 19, with a note saying why, so the box isn't sent; the number
    19 and the note's text come from the page's script data.

    Whether the script works is checked manually in a browser.
    """
    content = client.get(url).content
    assert (
        b"function greyMissingDigit()" in content,
        b"Number(largest.value) < 19" in content,
        b"Find a missing ones digit needs a largest number of 19 or more." in content,
    ) == (script, script, script)


def test_the_arithmetic_page_heads_each_operation_s_row_and_shows_it_while_the_operation_is_ticked(
    client: Client,
) -> None:
    """
    The arithmetic page has one row of boxes per operation, each in a fieldset whose
    ``data-operations`` names the operation that shows it and whose legend heads the row with the
    operation's name and its x and y.

    Whether the row is shown only while its operation is ticked is checked manually in a browser.
    """
    content = client.get("/worksheets/basic-operations/arithmetic/").content

    assert re.findall(
        rb'<fieldset class="operation-row" data-operations="([^"]*)" data-name="([^"]*)">\s*'
        rb"<legend>(.*?)</legend>",
        content,
        re.S,
    ) == [
        (b"add", b"Addition", b"Addition: x + y"),
        (b"subtract", b"Subtraction", "Subtraction: x \N{MINUS SIGN} y".encode()),
        (b"multiply", b"Multiplication", "Multiplication: x \N{DOT OPERATOR} y".encode()),
        (b"divide", b"Division", "Division: x \N{DIVISION SIGN} y".encode()),
    ]


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/worksheets/basic-operations/arithmetic/", None),
        ("/worksheets/basic-operations/word-problems/", None),
        ("/worksheets/basic-operations/strip-choice/", None),
        ("/worksheets/basic-operations/base-ten-blocks/", None),
        ("/worksheets/basic-operations/multiplication-models/", None),
        ("/worksheets/place-value/", None),
        ("/worksheets/data-and-graphs/", None),
        ("/worksheets/algebra-and-functions/input-output-tables/", None),
        ("/worksheets/algebra-and-functions/numerical-patterns/", None),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", None),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", None),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", None),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", None),
        ("/worksheets/algebra-and-functions/order-of-operations/", None),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b'<script id="equation-ticks" type="application/json">'
            b'{"tile_types": ["value", "story_value", "write_and_solve"], '
            b'"cents_types": ["story_value", "result_expression"], '
            b'"result_type": "result_expression"}</script>',
        ),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", None),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", None),
        ("/worksheets/fractions/naming-fractions/", None),
        ("/worksheets/fractions/fractions-on-a-number-line/", None),
        ("/worksheets/fractions/comparing-fractions/", None),
        ("/worksheets/fractions/equivalent-fractions/", None),
        ("/worksheets/fractions/unit-fractions/", None),
        ("/worksheets/geometry/sorting-shapes-and-solids/", None),
        ("/worksheets/geometry/quadrilaterals/", None),
        ("/worksheets/legacy/", None),
    ],
)
def test_the_equation_ticks_script_s_data(client: Client, url: str, expected: bytes | None) -> None:
    """
    The multi-step equations page has the data its script needs: the question types tiles can
    ask, the types that can use money with cents, and the type that shows no variable, whose
    being the only one ticked hides the Variable boxes. No other page includes the script.
    Whether the script works is checked manually in a browser.
    """
    found = re.search(rb'<script id="equation-ticks".*?</script>', client.get(url).content)
    assert (found.group() if found else None) == expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/worksheets/basic-operations/arithmetic/", None),
        ("/worksheets/basic-operations/word-problems/", None),
        ("/worksheets/basic-operations/strip-choice/", None),
        ("/worksheets/basic-operations/base-ten-blocks/", None),
        ("/worksheets/basic-operations/multiplication-models/", None),
        ("/worksheets/place-value/", None),
        ("/worksheets/data-and-graphs/", None),
        ("/worksheets/algebra-and-functions/input-output-tables/", None),
        ("/worksheets/algebra-and-functions/numerical-patterns/", None),
        ("/worksheets/algebra-and-functions/finding-a-patterns-rule/", None),
        ("/worksheets/algebra-and-functions/slope-and-intercepts/", None),
        ("/worksheets/algebra-and-functions/writing-linear-equations/", None),
        ("/worksheets/algebra-and-functions/graphing-linear-equations/", None),
        (
            "/worksheets/algebra-and-functions/order-of-operations/",
            b'<script id="nested-groups" type="application/json">'
            b'{"name": "grouping", "values": ["two"]}</script>',
        ),
        (
            "/worksheets/algebra-and-functions/equations-for-multi-step-problems/",
            b'<script id="nested-groups" type="application/json">'
            b'{"name": "operations", "values": ["3", "4"]}</script>',
        ),
        ("/worksheets/factors-and-primes/prime-and-composite-numbers/", None),
        ("/worksheets/factors-and-primes/odd-and-even-numbers/", None),
        ("/worksheets/fractions/naming-fractions/", None),
        ("/worksheets/fractions/fractions-on-a-number-line/", None),
        ("/worksheets/fractions/comparing-fractions/", None),
        ("/worksheets/fractions/equivalent-fractions/", None),
        ("/worksheets/fractions/unit-fractions/", None),
        ("/worksheets/geometry/sorting-shapes-and-solids/", None),
        ("/worksheets/geometry/quadrilaterals/", None),
        ("/worksheets/legacy/", None),
    ],
)
def test_the_nested_groups_script_s_data(client: Client, url: str, expected: bytes | None) -> None:
    """
    The pages whose expressions nest groups have the data their script needs: the option and the
    values of it that nest them, to show the choice of group symbols only then. No other page
    includes the script. Whether the script works is checked manually in a browser.
    """
    found = re.search(rb'<script id="nested-groups".*?</script>', client.get(url).content)
    assert (found.group() if found else None) == expected
