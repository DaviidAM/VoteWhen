"""Frontend contract: form fields, poll page, and static assets."""


def test_index_has_form(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert 'name="title"' in html
    assert html.count('name="weekdays"') == 7
    assert 'name="start_date"' in html
    assert 'name="end_date"' in html


def test_index_monday_to_friday_prechecked(client):
    html = client.get("/").text
    assert html.count("checked") == 5


def test_index_has_styles_and_js(client):
    html = client.get("/").text
    assert "/static/app.css" in html
    assert "/static/app.js" in html


def test_static_css_served(client):
    r = client.get("/static/app.css")
    assert r.status_code == 200
    assert "#f7f8fa" in r.text


def test_poll_page_shows_title(client, poll):
    r = client.get(f"/p/{poll['id']}")
    assert r.status_code == 200
    html = r.text
    assert "Hangout" in html
    assert 'id="voter-name"' in html
    assert 'id="submit-vote"' in html
    assert 'id="copy-poll-link"' in html
    assert 'id="selected-emoji"' in html
    assert 'id="shuffle-emoji"' in html
    assert "VOTEWHEN_EMOJIS" in html
    assert 'id="delete-vote"' not in html
    assert 'id="edit-vote"' not in html


def test_poll_page_hides_options_until_name(client, poll):
    html = client.get(f"/p/{poll['id']}").text
    # The option list is injected by JS after entering a name:
    # there are no option checkboxes in the initial HTML.
    assert 'name="option"' not in html
    assert 'id="voting-step"' in html
    assert "hidden" in html


def test_poll_page_404_when_missing(client):
    r = client.get("/p/xxxxxxx")
    assert r.status_code == 404
    assert "couldn't find" in r.text
