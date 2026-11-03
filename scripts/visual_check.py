#!/usr/bin/env python3
"""Verificación visual con Playwright + screenshots.

Uso:  python scripts/visual_check.py [--base http://127.0.0.1:8520]
Requiere Playwright instalado en el interprete que ejecuta el script.
Genera screenshots en docs/screenshots/ (movil 375x812 y escritorio 1280x800).
"""

import argparse
import os
import subprocess
import sys
import time
from datetime import date, timedelta

from playwright.sync_api import sync_playwright

BASE = os.environ.get("QUEDADAS_BASE", "http://127.0.0.1:8520")
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(REPO_DIR, "docs", "screenshots")


def wait_for_health(base, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            out = subprocess.run(
                ["curl", "-sf", base + "/api/health"], capture_output=True, text=True, timeout=5
            )
            if out.returncode == 0 and '"ok"' in out.stdout:
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def run(base):
    os.makedirs(SHOTS, exist_ok=True)
    mobile = {"width": 375, "height": 812}
    desktop = {"width": 1280, "height": 800}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, viewport in (("movil", mobile), ("escritorio", desktop)):
            ctx = browser.new_context(
                viewport={"width": viewport["width"], "height": viewport["height"]},
                locale="es-ES",
            )
            page = ctx.new_page()

            # 1. Formulario de creación
            page.goto(base + "/", wait_until="networkidle")
            page.screenshot(path=f"{SHOTS}/{label}-1-form.png", full_page=True)

            # 2. Crear encuesta
            page.fill("#title", "Quedada de prueba visual")
            max_date = (date.today() + timedelta(days=30)).isoformat()
            page.fill("#max_date", max_date)
            page.click("#create-form button[type=submit]")
            page.wait_for_selector("#create-result:not(.hidden)", timeout=15000)
            page.screenshot(path=f"{SHOTS}/{label}-2-compartir.png", full_page=True)

            share = page.input_value("#share-link")
            poll_url = share if share.startswith("http") else base + share

            # 3. Página de la encuesta pidiendo nombre
            page.goto(poll_url, wait_until="networkidle")
            # AC-15: sin nombre en localStorage no se muestran las opciones.
            assert page.is_hidden("#voting-step"), "voting-step debe estar oculto sin nombre"
            assert page.query_selector_all("#options-list .option") == [], (
                "no debe haber opciones antes de escribir el nombre"
            )
            page.screenshot(path=f"{SHOTS}/{label}-3-pedir-nombre.png", full_page=True)

            # 4. Escribir nombre -> ver opciones
            page.fill("#voter-name", "Ana")
            page.click("#name-continue")
            page.wait_for_selector("#voting-step:not(.hidden)", timeout=15000)
            page.wait_for_selector("#options-list .option", timeout=15000)
            page.screenshot(path=f"{SHOTS}/{label}-4-votacion.png", full_page=True)

            # 5. Votar
            boxes = page.query_selector_all("#options-list input[type=checkbox]")
            for b in boxes[:2]:
                b.check()
            page.click("#submit-vote")
            page.wait_for_timeout(800)
            # AC-16: los resultados se refrescan sin recargar la pagina.
            assert "guardado" in (page.text_content("#vote-status") or ""), (
                "el estado debe confirmar el voto guardado"
            )
            assert page.text_content("#total-voters") == "1", "debe verse 1 participante"
            page.screenshot(path=f"{SHOTS}/{label}-5-resultados.png", full_page=True)

            # 6. Segundo votante (contexto aparte: su propio localStorage)
            ctx2 = browser.new_context(
                viewport={"width": viewport["width"], "height": viewport["height"]},
                locale="es-ES",
            )
            page2 = ctx2.new_page()
            page2.goto(poll_url, wait_until="networkidle")
            page2.fill("#voter-name", "Beto")
            page2.click("#name-continue")
            page2.wait_for_selector("#options-list .option", timeout=15000)
            boxes2 = page2.query_selector_all("#options-list input[type=checkbox]")
            for b in boxes2[:3]:
                b.check()
            page2.click("#submit-vote")
            page2.wait_for_timeout(800)
            page2.close()
            ctx2.close()

            page.reload(wait_until="networkidle")
            page.wait_for_selector("#options-list .option", timeout=15000)
            page.screenshot(path=f"{SHOTS}/{label}-5-resultados.png", full_page=True)

            ctx.close()
        browser.close()

    print("Screenshots en", SHOTS)
    for f in sorted(os.listdir(SHOTS)):
        print(" -", f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args()
    if not wait_for_health(args.base):
        sys.exit(f"la app no responde en {args.base}/api/health")
    run(args.base)
