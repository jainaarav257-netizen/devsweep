import pytest

from devsweep.formatting import human_days, human_size, parse_duration_days, parse_size


@pytest.mark.parametrize(
    "num_bytes,expected",
    [
        (0, "0 B"),
        (500, "500 B"),
        (1023, "1023 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 * 1024, "1.0 MB"),
        (int(2.5 * 1024 * 1024), "2.5 MB"),
        (1024**3, "1.0 GB"),
        (1024**4, "1.0 TB"),
    ],
)
def test_human_size(num_bytes, expected):
    assert human_size(num_bytes) == expected


@pytest.mark.parametrize(
    "days,expected",
    [
        (None, "unknown"),
        (0, "today"),
        (0.5, "today"),
        (1.5, "yesterday"),
        (5, "5 days ago"),
        (29.9, "29 days ago"),
        (30, "1 month ago"),
        (60, "2 months ago"),
        (365, "1 year ago"),
        (800, "2 years ago"),
    ],
)
def test_human_days(days, expected):
    assert human_days(days) == expected


@pytest.mark.parametrize(
    "text,expected_bytes",
    [
        ("500", 500),
        ("1KB", 1024),
        ("1kb", 1024),
        ("10MB", 10 * 1024**2),
        ("1.5GB", int(1.5 * 1024**3)),
        ("2TB", 2 * 1024**4),
        (" 3 mb ", 3 * 1024**2),
    ],
)
def test_parse_size_valid(text, expected_bytes):
    assert parse_size(text) == expected_bytes


@pytest.mark.parametrize("text", ["", "abc", "MB", "10XB", "-5MB"])
def test_parse_size_invalid(text):
    with pytest.raises(ValueError):
        parse_size(text)


@pytest.mark.parametrize(
    "text,expected_days",
    [
        ("30", 30.0),
        ("30d", 30.0),
        ("2w", 14.0),
        ("6m", 180.0),
        ("1y", 365.0),
        ("1.5y", 547.5),
    ],
)
def test_parse_duration_days_valid(text, expected_days):
    assert parse_duration_days(text) == expected_days


@pytest.mark.parametrize("text", ["", "abc", "d", "-5d"])
def test_parse_duration_days_invalid(text):
    with pytest.raises(ValueError):
        parse_duration_days(text)
