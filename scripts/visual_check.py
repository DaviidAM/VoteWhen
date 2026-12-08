#!/usr/bin/env python3
"""Visual verification with Playwright + screenshots.

Usage:  python scripts/visual_check.py [--base http://127.0.0.1:8520]
Requires Playwright installed in the interpreter running the script.
Generates screenshots in docs/screenshots/ (mobile 375x812 and desktop 1280x800).
"""

import argparse
import os
import subprocess
import sys
import time
from datetime import date, timedelta

from playwright.sync_api import sync_playwright

BASE = os.environ.get("VOTEWHEN_BASE", "http://127.0.0.1:8520")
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
    start_date = date.today().isoformat()
    end_date = (date.today() + timedelta(days=30)).isoformat()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for label, viewport in (("mobile", mobile), ("desktop", desktop)):
            ctx = browser.new_context(
                viewport={"width": viewport["width"], "height": viewport["height"]},
                locale="en-US",
                color_scheme="light",
            )
            page = ctx.new_page()

            # 1. Creation form
            page.goto(base + "/", wait_until="networkidle")
            page.screenshot(path=f"{SHOTS}/{label}-1-form.png", full_page=True)

            # 2. Create poll
            page.fill("#title", "Visual test hangout")
            page.fill("#start_date", start_date)
            page.fill("#end_date", end_date)
            page.click("#create-form button[type=submit]")
            page.wait_for_selector("#create-result:not(.hidden)", timeout=15000)
            page.screenshot(path=f"{SHOTS}/{label}-2-share.png", full_page=True)

            share = page.input_value("#share-link")
            poll_url = share if share.startswith("http") else base + share

            # 3. Poll page asking for a name
            page.goto(poll_url, wait_until="networkidle")
            # AC-15: without a name in localStorage the options are not shown.
            assert page.is_hidden("#voting-step"), "voting-step must be hidden without a name"
            assert page.query_selector_all("#options-list .option") == [], (
                "there must be no options before entering a name"
            )
            selected_emoji = (page.text_content("#selected-emoji") or "").strip()
            assert selected_emoji, "an emoji must be selected when the poll URL opens"
            page.screenshot(path=f"{SHOTS}/{label}-3-enter-name.png", full_page=True)

            # 4. Enter name -> see options
            page.fill("#voter-name", "Ana")
            page.click("#name-continue")
            page.wait_for_selector("#voting-step:not(.hidden)", timeout=15000)
            page.wait_for_selector("#options-list .option", timeout=15000)
            page.screenshot(path=f"{SHOTS}/{label}-4-voting.png", full_page=True)

            # 5. Vote
            boxes = page.query_selector_all("#options-list input[type=checkbox]")
            for b in boxes[:2]:
                b.check()
            page.click("#submit-vote")
            page.wait_for_timeout(900)
            assert "saved" in (page.text_content("#vote-status") or "").lower(), (
                "the status must confirm the saved vote"
            )
            assert "already voted" in (page.text_content("#vote-notice") or "").lower(), (
                "the ballot must be locked after voting"
            )
            assert page.text_content("#total-voters") == "1", "1 participant must be shown"
            chips = page.query_selector_all("#options-list .voter-chip")
            assert selected_emoji in [c.text_content() for c in chips], (
                "the selected emoji must appear in the results"
            )
            page.screenshot(path=f"{SHOTS}/{label}-5-results.png", full_page=True)

            # 6. Second voter (separate context: its own localStorage)
            ctx2 = browser.new_context(
                viewport={"width": viewport["width"], "height": viewport["height"]},
                locale="en-US",
                color_scheme="light",
            )
            page2 = ctx2.new_page()
            page2.goto(poll_url, wait_until="networkidle")
            assert (page2.text_content("#selected-emoji") or "").strip(), (
                "the second voter must also get an emoji on page load"
            )
            page2.fill("#voter-name", "Beto")
            page2.click("#name-continue")
            page2.wait_for_selector("#options-list .option", timeout=15000)
            boxes2 = page2.query_selector_all("#options-list input[type=checkbox]")
            for b in boxes2[:3]:
                b.check()
            page2.click("#submit-vote")
            page2.wait_for_timeout(900)

            # A second ballot for the same name must be blocked.
            page2.reload(wait_until="networkidle")
            page2.wait_for_selector("#options-list .option", timeout=15000)
            assert "already voted" in (page2.text_content("#vote-notice") or "").lower(), (
                "the same name must not be able to vote twice"
            )
            page2.close()
            ctx2.close()

            page.reload(wait_until="networkidle")
            page.wait_for_selector("#options-list .option", timeout=15000)
            page.wait_for_timeout(500)
            assert page.text_content("#total-voters") == "2", "2 participants must be shown"
            page.screenshot(path=f"{SHOTS}/{label}-5-results.png", full_page=True)

            ctx.close()
        browser.close()

    print("Screenshots in", SHOTS)
    for f in sorted(os.listdir(SHOTS)):
        print(" -", f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args()
    if not wait_for_health(args.base):
        sys.exit(f"the app is not responding at {args.base}/api/health")
    run(args.base)
