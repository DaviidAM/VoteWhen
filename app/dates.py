"""Date option generation for a poll."""

from datetime import date, timedelta

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]


def generate_options(weekdays: list[int], start_date: date, end_date: date) -> list[date]:
    """One date for each matching weekday within the range.

    0=Monday .. 6=Sunday. Both ``start_date`` and ``end_date`` are inclusive.
    A reversed range returns [].
    """
    if end_date < start_date:
        return []
    wanted = {int(w) for w in weekdays if 0 <= int(w) <= 6}
    if not wanted:
        return []
    out, cur = [], start_date
    while cur <= end_date:
        if cur.weekday() in wanted:
            out.append(cur)
        cur += timedelta(days=1)
    return out


def format_date_label(d: date) -> str:
    """English label independent of the system locale. E.g. 'Sat 07 Nov 2026'."""
    return f"{WEEKDAYS[d.weekday()]} {d.day:02d} {MONTHS[d.month - 1]} {d.year}"
