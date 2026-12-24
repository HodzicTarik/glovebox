"""Today's date and calculations with months.

Call these functions as dates.today() and dates.add_months(), so the tests can
set the day for the whole app in one place.
"""

from calendar import monthrange
from datetime import date, datetime
from zoneinfo import ZoneInfo

# Every rule uses the date in this time zone, no matter where the user is.
TIME_ZONE = ZoneInfo("Europe/Sarajevo")


def today() -> date:
    return datetime.now(TIME_ZONE).date()


def add_months(day: date, months: int) -> date:
    """Add whole months, or go back if the number is negative.

    A day like the 31st moves to the last day of a shorter month.
    """
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    last_day = monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last_day))
