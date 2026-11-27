"""
Tests for the choices every multiple-choice sheet shares: "All of these" and "None of these".

``random.shuffle`` reverses the list, so a question's correct option is last, its wrong options
in reverse; ``random.sample`` takes the first items; and ``random.random`` returns the case's
number, or its numbers in turn: 0.0 makes every "one time in n" happen, 0.99 none.
"""

import pytest

from core.question import MultipleChoice, with_every
from tests.helpers import random_always_returns, random_returns, reverse_shuffle, sample_first


@pytest.mark.parametrize(
    ("wrong", "drawn", "more_right", "last", "kept", "beside_all", "expected"),
    [
        # no last choice: the right one and every wrong one
        ([1, 2, 3], 0.99, [], None, [], [], MultipleChoice((3, 2, 1, 0), frozenset({3}))),
        # "None of these", right: three wrong ones before it
        (
            [1, 2, 3],
            0.0,
            [],
            None,
            [],
            [],
            MultipleChoice((3, 2, 1, "None of these"), frozenset({3})),
        ),
        # "All of these", right, with two more right choices
        (
            [1, 2, 3],
            0.0,
            [4, 5],
            None,
            [],
            [],
            MultipleChoice((5, 4, 0, "All of these"), frozenset({3})),
        ),
        # "None of these", wrong: the right one beside the first two wrong ones
        (
            [1, 2, 3],
            [0.0, 0.99],
            [],
            None,
            [],
            [],
            MultipleChoice((2, 1, 0, "None of these"), frozenset({2})),
        ),
        # "All of these", wrong
        (
            [1, 2, 3],
            [0.0, 0.0, 0.99],
            [4, 5],
            None,
            [],
            [],
            MultipleChoice((2, 1, 0, "All of these"), frozenset({2})),
        ),
        # a sheet's own words: the second, right when no choice is
        (
            [1, 2, 3],
            [0.0, 0.99, 0.0],
            [4, 5],
            ("None of them", "All of them"),
            [],
            [],
            MultipleChoice((3, 2, 1, "All of them"), frozenset({3})),
        ),
        # a kept wrong one stays beside the right one, and the first of the others is drawn
        (
            [1, 2, 3],
            [0.0, 0.99],
            [],
            None,
            [3],
            [],
            MultipleChoice((1, 3, 0, "None of these"), frozenset({2})),
        ),
        # a kept one changes nothing when every wrong one is shown
        (
            [1, 2, 3],
            0.0,
            [],
            None,
            [3],
            [],
            MultipleChoice((3, 2, 1, "None of these"), frozenset({3})),
        ),
        # "All of these", wrong, beside two wrong ones that look like the more right ones
        (
            [1, 2, 3],
            [0.0, 0.0, 0.99],
            [4, 5],
            None,
            [],
            [6, 7],
            MultipleChoice((7, 6, 0, "All of these"), frozenset({2})),
        ),
        # too few of them: wrong ones drawn as before
        (
            [1, 2, 3],
            [0.0, 0.0, 0.99],
            [4, 5],
            None,
            [],
            [6],
            MultipleChoice((2, 1, 0, "All of these"), frozenset({2})),
        ),
        # they're for "All of these" alone: "None of these", wrong, draws from the wrong ones
        (
            [1, 2, 3],
            [0.0, 0.99],
            [],
            None,
            [],
            [6, 7],
            MultipleChoice((2, 1, 0, "None of these"), frozenset({2})),
        ),
        # two wrong ones: three choices either way
        ([1, 2], 0.0, [], None, [], [], MultipleChoice((2, 1, "None of these"), frozenset({2}))),
        (
            [1, 2],
            [0.0, 0.99],
            [],
            None,
            [],
            [],
            MultipleChoice((1, 0, "None of these"), frozenset({1})),
        ),
        ([1, 2], 0.0, [4], None, [], [], MultipleChoice((4, 0, "All of these"), frozenset({2}))),
        # four wrong ones: five choices; two more right ones are too few for "All of these"
        (
            [1, 2, 3, 4],
            0.0,
            [5, 6],
            None,
            [],
            [],
            MultipleChoice((4, 3, 2, 1, "None of these"), frozenset({4})),
        ),
        (
            [1, 2, 3, 4],
            [0.0, 0.99],
            [],
            None,
            [],
            [],
            MultipleChoice((3, 2, 1, 0, "None of these"), frozenset({3})),
        ),
        # one wrong one or none: no last choice, and nothing drawn for it
        ([1], [], [], None, [], [], MultipleChoice((1, 0), frozenset({1}))),
        ([], [], [], None, [], [], MultipleChoice((0,), frozenset({0}))),
    ],
)
def test_with_every(
    wrong: list[int],
    drawn: float | list[float],
    more_right: list[int],
    last: tuple[str, str] | None,
    kept: list[int],
    beside_all: list[int],
    expected: MultipleChoice[int | str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A last choice comes now and then, and answers the question half the time."""
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    if isinstance(drawn, list):
        random_returns(monkeypatch, drawn)
    else:
        random_always_returns(monkeypatch, drawn)

    if last is None:
        assert with_every(0, wrong, more_right, kept=kept, beside_all=beside_all) == expected
    else:
        assert with_every(0, wrong, more_right, last, kept, beside_all) == expected
