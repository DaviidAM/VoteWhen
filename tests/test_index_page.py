"""Tarea 6 — el formulario de creación se renderiza en `/`."""


def test_index_tiene_formulario(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert 'name="title"' in html
    assert html.count('name="weekdays"') == 7
    assert 'name="max_date"' in html


def test_index_lunes_a_viernes_precargados(client):
    html = client.get("/").text
    checked = html.count("checked")
    assert checked == 5


def test_index_tiene_estilos_y_js(client):
    html = client.get("/").text
    assert "/static/app.css" in html
    assert "/static/app.js" in html


def test_static_css_servido(client):
    r = client.get("/static/app.css")
    assert r.status_code == 200
    assert "#0A0A0F" in r.text
