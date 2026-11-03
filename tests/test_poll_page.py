"""Tarea 7 — la página de la encuesta renderiza título, nombre y controles de voto."""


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
