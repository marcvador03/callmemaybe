import pytest
from src.errors import AppError
from src.trie import Trie


def test_empty_trie_allows_nothing() -> None:
    t = Trie()
    assert t.allowed([]) is None


def test_seeded_constructor_holds_one_row() -> None:
    t = Trie([1, 2, 3])
    assert t.allowed([]) == [1]
    assert t.allowed([1, 2]) == [3]
    assert t.allowed([1, 2, 3]) is None


def test_allowed_follows_emitted_prefix() -> None:
    t = Trie()
    t.add([4, 2])
    t.add([4, 3])
    assert t.allowed([4]) == [2, 3]


def test_allowed_returns_one_entry_per_matching_row() -> None:
    t = Trie()
    t.add([1, 2])
    t.add([1, 3])
    assert t.allowed([]) == [1, 1]


def test_prefix_mismatch_returns_none() -> None:
    t = Trie([1, 2])
    assert t.allowed([9]) is None


def test_row_shorter_than_prefix_returns_none() -> None:
    t = Trie([1])
    assert t.allowed([1, 2]) is None


def test_seeded_with_empty_row_is_rejected() -> None:
    with pytest.raises(AppError, match="empty"):
        Trie([])


def test_add_empty_list_is_rejected() -> None:
    t = Trie([1])
    with pytest.raises(AppError, match="empty"):
        t.add([])


def test_clear_removes_all_rows() -> None:
    t = Trie([1])
    t.add([2, 3])
    t.clear()
    assert t.allowed([]) is None