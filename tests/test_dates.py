from datetime import date

from app.dates import generar_options


def test_sabados_y_domingos_en_un_mes():
    opts = generar_options([5, 6], date(2026, 11, 1), date(2026, 11, 30))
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


def test_solo_lunes_a_viernes():
    opts = generar_options([0, 1, 2, 3, 4], date(2026, 11, 1), date(2026, 11, 30))
    assert all(d.weekday() < 5 for d in opts)
    assert len(opts) == 21


def test_lunes_a_viernes_excluye_sabado_y_domingo():
    opts = generar_options([0, 1, 2, 3, 4], date(2026, 11, 1), date(2026, 11, 30))
    assert not any(d.weekday() >= 5 for d in opts)
    assert len(opts) == 21


def test_max_date_inclusivo():
    opts = generar_options([0], date(2026, 11, 1), date(2026, 11, 30))
    assert opts[-1].isoformat() == "2026-11-30"


def test_rango_vacio():
    assert generar_options([0], date(2026, 11, 1), date(2026, 10, 1)) == []


def test_solo_dias_seleccionados():
    opts = generar_options([0], date(2026, 11, 1), date(2026, 11, 30))
    assert all(d.weekday() == 0 for d in opts)
    assert len(opts) == 5
