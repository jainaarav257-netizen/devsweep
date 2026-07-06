import pytest

from devsweep.tui import parse_selection


def test_all_and_a():
    assert parse_selection("all", 5) == {0, 1, 2, 3, 4}
    assert parse_selection("a", 5) == {0, 1, 2, 3, 4}
    assert parse_selection("ALL", 5) == {0, 1, 2, 3, 4}


@pytest.mark.parametrize("text", ["", "n", "none", "q", "quit"])
def test_empty_selection_variants(text):
    assert parse_selection(text, 5) == set()


def test_single_index():
    assert parse_selection("1", 5) == {0}
    assert parse_selection("5", 5) == {4}


def test_range():
    assert parse_selection("2-4", 5) == {1, 2, 3}


def test_mixed_list_and_range():
    assert parse_selection("1,3-5", 5) == {0, 2, 3, 4}


def test_whitespace_is_tolerated():
    assert parse_selection(" 1 , 3 - 5 ", 5) == {0, 2, 3, 4}


@pytest.mark.parametrize("text", ["0", "6", "3-10", "5-1"])
def test_out_of_range_raises(text):
    with pytest.raises(ValueError):
        parse_selection(text, 5)


@pytest.mark.parametrize("text", ["abc", "1-abc", "1,,3"])
def test_malformed_input_raises_or_ignores_gracefully(text):
    if text == "1,,3":
        # A stray empty segment between commas is just skipped.
        assert parse_selection(text, 5) == {0, 2}
    else:
        with pytest.raises(ValueError):
            parse_selection(text, 5)


def test_zero_count_all_is_empty():
    assert parse_selection("all", 0) == set()
