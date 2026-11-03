"""Tarea 8 — contrato del frontend: `/` tiene el formulario, `/p/{id}` tiene título y nombre."""


def test_index_tiene_formulario(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert 'name="title"' in html
    assert html.count('name="weekdays"') == 7
    assert 'name="max_date"' in html


def test_index_lunes_a_viernes_precargados(client):
    html = client.get("/").text
    assert html.count("checked") == 5


def test_index_tiene_estilos_y_js(client):
    html = client.get("/").text
    assert "/static/app.css" in html
    assert "/static/app.js" in html


def test_static_css_servido(client):
    r = client.get("/static/app.css")
    assert r.status_code == 200
    assert "#0A0A0F" in r.text


def test_poll_page_muestra_titulo(client, poll):
    r = client.get(f"/p/{poll['id']}")
    assert r.status_code == 200
    html = r.text
    assert "Quedada" in html
    assert 'id="voter-name"' in html
    assert 'id="submit-vote"' in html
    assert 'id="delete-vote"' in html
    assert 'id="edit-vote"' in html


def test_poll_page_oculta_opciones_hasta_tener_nombre(client, poll):
    html = client.get(f"/p/{poll['id']}").text
    # El listado de opciones se inyecta por JS tras escribir el nombre:
    # en el HTML inicial no hay checkboxes de opción.
    assert 'name="option"' not in html
    assert 'id="voting-step"' in html
    assert "hidden" in html


def test_poll_page_404_si_no_existe(client):
    r = client.get("/p/xxxxxxx")
    assert r.status_code == 404
    assert "No encontramos" in r.text
