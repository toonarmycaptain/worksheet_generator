"""
Tests for the menus the page and API offer, each a ``Choice`` in the registry.

A menu's members are written by hand beside the core member each means, and its ``core``
annotation states their type; mypy can't check one against the other, so these tests do, for
every menu the registry defines.
"""

import importlib
from collections.abc import Callable
from typing import get_origin, get_type_hints

import pytest
from worksheets.registry.common import Choice

# every kind's module, so each menu is defined before the menus are listed
importlib.import_module("worksheets.registry")


def _menus(menu: type[Choice]) -> list[type[Choice]]:
    # every subclass of the menu, at any depth
    return [each for sub in menu.__subclasses__() for each in (sub, *_menus(sub))]


@pytest.mark.parametrize("menu", _menus(Choice), ids=lambda menu: menu.__name__)
def test_each_choice_means_a_core_value_of_its_menus_declared_type(menu: type[Choice]) -> None:
    """
    Every member's ``core`` is an instance of the type the menu's ``core`` annotation states (for a
    callable with a signature, a callable).
    """
    declared = get_type_hints(menu)["core"]
    core_type = Callable if get_origin(declared) is Callable else declared

    assert [choice for choice in menu if not isinstance(choice.core, core_type)] == []


@pytest.mark.parametrize("menu", _menus(Choice), ids=lambda menu: menu.__name__)
def test_each_choice_has_a_label(menu: type[Choice]) -> None:
    """
    Every member has a label: its own, or the name the menu's table of core names gives its core
    value.
    """
    assert [choice for choice in menu if not choice.label] == []
