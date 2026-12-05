"""Date and day-count conventions used by the pricing engine."""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from enum import Enum


class DayCount(str, Enum):
    ACT_ACT_ISDA = "ACT/ACT-ISDA"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    THIRTY_360_US = "30/360-US"


def add_months(d: date, months: int, *, preserve_eom: bool = False) -> date:
    """Add whole months, clipping the day to the target month's last day."""
    month_index = d.year * 12 + d.month - 1 + months
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    last = monthrange(year, month)[1]
    day = last if preserve_eom and d.day == monthrange(d.year, d.month)[1] else min(d.day, last)
    return date(year, month, day)


def year_fraction(start: date, end: date, convention: DayCount) -> float:
    """Return a signed year fraction for a supported market convention."""
    if end < start:
        return -year_fraction(end, start, convention)
    if end == start:
        return 0.0
    if convention == DayCount.ACT_360:
        return (end - start).days / 360.0
    if convention == DayCount.ACT_365F:
        return (end - start).days / 365.0
    if convention == DayCount.ACT_ACT_ISDA:
        total = 0.0
        cursor = start
        while cursor < end:
            boundary = date(cursor.year + 1, 1, 1)
            segment_end = min(end, boundary)
            denominator = 366.0 if _is_leap(cursor.year) else 365.0
            total += (segment_end - cursor).days / denominator
            cursor = segment_end
        return total
    if convention == DayCount.THIRTY_360_US:
        d1, d2 = start.day, end.day
        start_is_feb_eom = start.month == 2 and d1 == monthrange(start.year, 2)[1]
        end_is_feb_eom = end.month == 2 and d2 == monthrange(end.year, 2)[1]
        if start_is_feb_eom:
            d1 = 30
        if end_is_feb_eom and start_is_feb_eom:
            d2 = 30
        if d2 == 31 and d1 >= 30:
            d2 = 30
        return ((end.year - start.year) * 360 + (end.month - start.month) * 30 + d2 - d1) / 360.0
    raise ValueError(f"Unsupported day-count convention: {convention}")


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
