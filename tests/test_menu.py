import pytest
from src.errors import AppError
from src.menu import Menu


def test_items_are_always_legal() -> None:
    m = Menu()
    m.set_items([1, 2])
    assert m.allowed([]) == [1, 2]
    assert m.allowed([1]) == [1, 2]


def test_setters_accept_int_and_list() -> None:
    m = Menu()
    m.set_items(3)
    m.set_items([4, 5])
    assert m.allowed([]) == [3, 4, 5]


def test_starters_legal_only_as_first_token() -> None:
    m = Menu()
    m.set_items(1)
    m.set_starters(9)
    assert 9 in m.allowed([])
    assert 9 not in m.allowed([1])


def test_singles_not_reusable() -> None:
    m = Menu()
    m.set_items(1)
    m.set_single(7)
    assert 7 in m.allowed([])
    assert 7 not in m.allowed([7])
    assert m.allowed([7]) == [1]


def test_stoppers_legal_after_an_item() -> None:
    m = Menu()
    m.set_items(2)
    m.set_stoppers(9)
    assert 9 not in m.allowed([1])
    assert 9 in m.allowed([2])


def test_stoppers_not_legal_before_any_item() -> None:
    m = Menu()
    m.set_items(2)
    m.set_stoppers(9)
    assert 9 not in m.allowed([])


def test_empty_ballot_raises() -> None:
    m = Menu()
    with pytest.raises(AppError, match="no legal tokens"):
        m.allowed([])


def test_stoppers_are_readable() -> None:
    m = Menu()
    m.set_stoppers([5, 6])
    assert m.stoppers == [5, 6]
