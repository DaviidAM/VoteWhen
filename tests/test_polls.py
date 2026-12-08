from datetime import date, timedelta

from tests.conftest import make_poll


def test_create_poll(client):
    start_date = (date.today() + timedelta(days=1)).isoformat()
    end_date = (date.today() + timedelta(days=30)).isoformat()
    r = client.post(
        "/api/polls",
        json={
            "title": "Saturday hangout",
            "weekdays": [5, 6],
            "start_date": start_date,
            "end_date": end_date,
        },
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert len(data["id"]) == 10
    assert data["url"].endswith(f"/p/{data['id']}")
    assert data["option_count"] > 0
    assert data["start_date"] == start_date
    assert data["end_date"] == end_date


def test_unique_id(client):
    ids = {make_poll(client, title="t")["id"] for _ in range(20)}
    assert len(ids) == 20


def test_title_required(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "  ",
            "weekdays": [5],
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_no_days_selected(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "t",
            "weekdays": [],
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_start_date_not_in_past(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "t",
            "weekdays": [5],
            "start_date": "2020-01-01",
            "end_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_end_date_before_start_date(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "t",
            "weekdays": [5],
            "start_date": (date.today() + timedelta(days=10)).isoformat(),
            "end_date": (date.today() + timedelta(days=5)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_range_too_far(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "t",
            "weekdays": [5],
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=366)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_invalid_weekday(client):
    r = client.post(
        "/api/polls",
        json={
            "title": "t",
            "weekdays": [9],
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=30)).isoformat(),
        },
    )
    assert r.status_code == 422


def test_options_stay_inside_the_range(client):
    start = date.today() + timedelta(days=1)
    end = date.today() + timedelta(days=10)
    created = make_poll(
        client,
        weekdays=range(7),
        start_date=start.isoformat(),
        end_date=end.isoformat(),
    )
    data = client.get(f"/api/polls/{created['id']}/results").json()
    dates = [o["date"] for o in data["options"]]
    assert len(dates) == 10
    assert dates[0] == start.isoformat()
    assert dates[-1] == end.isoformat()
