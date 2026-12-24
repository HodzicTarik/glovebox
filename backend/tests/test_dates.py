from datetime import UTC, date, datetime

import pytest

from app import dates


@pytest.mark.parametrize(
    ("utc", "expected"),
    [
        # In winter, Sarajevo is one hour ahead of UTC.
        (datetime(2026, 12, 23, 22, 30, tzinfo=UTC), date(2026, 12, 23)),
        (datetime(2026, 12, 23, 23, 30, tzinfo=UTC), date(2026, 12, 24)),
        # In summer, it is two hours ahead.
        (datetime(2026, 7, 1, 21, 30, tzinfo=UTC), date(2026, 7, 1)),
        (datetime(2026, 7, 1, 22, 30, tzinfo=UTC), date(2026, 7, 2)),
    ],
)
def test_today_is_the_date_in_sarajevo(monkeypatch, utc, expected):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            # Without a time zone, this would depend on the computer.
            return utc.astimezone(tz or UTC)

    monkeypatch.setattr("app.dates.datetime", FixedClock)

    assert dates.today() == expected


@pytest.mark.parametrize(
    ("day", "months", "expected"),
    [
        (date(2026, 1, 15), 1, date(2026, 2, 15)),
        (date(2026, 1, 15), 24, date(2028, 1, 15)),
        (date(2026, 11, 15), 1, date(2026, 12, 15)),
        (date(2026, 12, 15), 1, date(2027, 1, 15)),
        # A shorter month
        (date(2026, 8, 31), 6, date(2027, 2, 28)),
        (date(2027, 8, 31), 6, date(2028, 2, 29)),
        (date(2028, 2, 29), 12, date(2029, 2, 28)),
        # Back
        (date(2026, 1, 15), -1, date(2025, 12, 15)),
        (date(2026, 12, 24), -12, date(2025, 12, 24)),
        (date(2026, 3, 31), -1, date(2026, 2, 28)),
    ],
)
def test_adding_months(day, months, expected):
    assert dates.add_months(day, months) == expected
