"""Generación de las opciones de fecha de una encuesta."""

from datetime import date, timedelta

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES = [
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]


def generar_options(weekdays: list[int], today: date, max_date: date) -> list[date]:
    """Una fecha por cada día dentro del rango que coincide en weekday.

    0=lunes .. 6=domingo. ``max_date`` es inclusivo. Rango invertido -> [].
    """
    if max_date < today:
        return []
    wanted = {int(w) for w in weekdays if 0 <= int(w) <= 6}
    if not wanted:
        return []
    out, cur = [], today
    while cur <= max_date:
        if cur.weekday() in wanted:
            out.append(cur)
        cur += timedelta(days=1)
    return out


def label_fecha(d: date) -> str:
    """Etiqueta en español sin depender del locale del sistema. Ej: 'Sáb 07 Nov 2026'."""
    return f"{DIAS[d.weekday()]} {d.day:02d} {MESES[d.month - 1]} {d.year}"
