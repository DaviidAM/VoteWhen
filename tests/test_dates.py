from datetime import date

from app.dates import generate_options


def test_saturdays_and_sundays_in_one_month():
    opts = generate_options([5, 6], date(2026, 11, 1), date(2026, 11, 30))
    assert [d.isoformat() for d in opts] == [
        "2026-11-01",
        "2026-11-07",
        "2026-11-08",
        "2026-11-14",
        "2026-11-15",
        "2026-11-21",
        "2026-11-22",
        "2026-11-28",
        "2026-11-29",
    ]
    assert len(opts) == 9


def test_weekdays_only():
    opts = generate_options([0, 1, 2, 3, 4], date(2026, 11, 1), date(2026, 11, 30))
    assert all(d.weekday() < 5 for d in opts)
    assert len(opts) == 21


def test_monday_to_friday_excludes_saturday_and_sunday():
    opts = generate_options([0, 1, 2, 3, 4], date(2026, 11, 1), date(2026, 11, 30))
    assert not any(d.weekday() >= 5 for d in opts)
    assert len(opts) == 21


def test_end_date_inclusive():
    opts = generate_options([0], date(2026, 11, 1), date(2026, 11, 30))
    assert opts[-1].isoformat() == "2026-11-30"


def test_empty_range():
    assert generate_options([0], date(2026, 11, 1), date(2026, 10, 1)) == []


def test_only_selected_days():
    opts = generate_options([0], date(2026, 11, 1), date(2026, 11, 30))
    assert all(d.weekday() == 0 for d in opts)
    assert len(opts) == 5
