import pytest

from preprocessing.classes.parsers import (
    parse_day,
    parse_time,
    parse_weeks,
)


def test_parse_day():
    assert parse_day(2) == 2
    assert parse_day(8) == 8

    with pytest.raises(ValueError):
        parse_day(9)


def test_parse_time():
    assert parse_time("0825-1145") == (505, 705)
    assert parse_time("1505-1805") == (905, 1085)

    with pytest.raises(ValueError):
        parse_time("2500-2600")

    with pytest.raises(ValueError):
        parse_time("1145-0825")

    with pytest.raises(ValueError):
        parse_time("08:25-11:45")


def test_parse_weeks():
    assert parse_weeks("2-9,11-18") == [
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        11,
        12,
        13,
        14,
        15,
        16,
        17,
        18,
    ]

    assert parse_weeks("2,3,4,5,6") == [
        2,
        3,
        4,
        5,
        6,
    ]

    assert parse_weeks("1,10,19") == [1, 10, 19]

    with pytest.raises(ValueError):
        parse_weeks("2-5,4-8")

    with pytest.raises(ValueError):
        parse_weeks("9-2")

    with pytest.raises(ValueError):
        parse_weeks("2,,4")


def test_parse_weeks_whitespace():
    assert parse_weeks(" 2 - 4, 7, 9 - 10 ") == [
        2,
        3,
        4,
        7,
        9,
        10,
    ]
