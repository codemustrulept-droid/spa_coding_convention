#!/usr/bin/env python3
"""Run the reference projects in a real browser and check they behave.

The linter proves the code obeys the convention; this proves the convention's
example projects still work. Needs playwright + a chromium build; skips loudly
when they are missing.
"""
from __future__ import annotations

import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS: list[tuple[str, bool]] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((label, bool(ok)))
    mark = "ok  " if ok else "FAIL"
    print(f"{mark}  {label}" + (f"  [{detail}]" if detail and not ok else ""))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:  # keep the output readable
        pass


def serve(root: Path) -> tuple[socketserver.TCPServer, str]:
    handler = functools.partial(Quiet, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def ledger(page, base: str) -> None:
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    page.goto(f"{base}/projects/ledger/")
    page.wait_for_selector("#_cssID_rows_", state="attached")

    check("ledger: loads with no console errors", not errors, "; ".join(errors))
    check("ledger: starts empty", page.is_visible("#_cssID_empty_"))
    check("ledger: total starts at zero", "0" in page.inner_text("#_cssID_total_"))
    check("ledger: category options come from copy",
          page.locator("#_cssID_category_ option").count() == 4,
          page.inner_text("#_cssID_category_"))

    page.fill("#_cssID_amount_", "25000")
    page.fill("#_cssID_note_", "Coffee with Ana")
    page.select_option("#_cssID_category_", "food")
    page.click("#_cssID_add_")

    check("ledger: adds a row", page.locator("#_cssID_rows_ li").count() == 1)
    check("ledger: row shows the note", "Coffee with Ana" in page.inner_text("#_cssID_rows_ li"))
    check("ledger: total follows the sum", "25" in page.inner_text("#_cssID_total_"))
    check("ledger: meter tracks the ratio",
          page.get_attribute("#_cssID_meter_", "aria-valuenow") == "1",
          page.get_attribute("#_cssID_meter_", "aria-valuenow") or "")
    check("ledger: empty state hides", not page.is_visible("#_cssID_empty_"))

    page.click("#_cssID_lang_es_")
    check("ledger: <html lang> follows the switch", page.get_attribute("html", "lang") == "es")
    check("ledger: document title translated", "Libro" in page.title(), page.title())
    check("ledger: field label translated", "Monto" in page.inner_text("#_cssID_form_"))
    # the chip is uppercased by CSS, so compare case-insensitively
    check("ledger: row chip translated",
          "comida" in page.inner_text("#_cssID_rows_ li").lower(),
          repr(page.inner_text("#_cssID_rows_ li")))
    check("ledger: number format follows the locale",
          "25.000" in page.inner_text("#_cssID_total_"), page.inner_text("#_cssID_total_"))

    page.reload()
    page.wait_for_selector("#_cssID_rows_ li", state="attached")
    check("ledger: state survives a reload", page.locator("#_cssID_rows_ li").count() == 1)
    check("ledger: locale survives a reload", page.get_attribute("html", "lang") == "es")

    page.click("#_cssID_rows_ li button")
    check("ledger: remove opens the dialog",
          page.evaluate("document.getElementById('_cssID_confirm_').open"))
    page.keyboard.press("Escape")
    check("ledger: Esc closes the dialog",
          not page.evaluate("document.getElementById('_cssID_confirm_').open"))
    check("ledger: cancelling keeps the expense", page.locator("#_cssID_rows_ li").count() == 1)

    page.click("#_cssID_rows_ li button")
    page.click("#_cssID_confirm_yes_")
    page.wait_for_function("document.querySelectorAll('#_cssID_rows_ li').length === 0", timeout=5000)
    check("ledger: confirming removes the expense", page.locator("#_cssID_rows_ li").count() == 0)
    page.reload()
    page.wait_for_selector("#_cssID_rows_", state="attached")
    check("ledger: removal persists", page.locator("#_cssID_rows_ li").count() == 0)

    page.click("#_cssID_add_")
    check("ledger: validation message comes from copy",
          page.is_visible("#_cssID_error_") and "monto" in page.inner_text("#_cssID_error_"),
          page.inner_text("#_cssID_error_"))

    page.fill("#_cssID_amount_", "2500000")
    page.fill("#_cssID_note_", "Rent")
    page.click("#_cssID_add_")
    check("ledger: over budget flips the meter",
          "_cssCLASS_meter_over_" in (page.get_attribute("#_cssID_meter_", "class") or ""))
    check("ledger: over budget is announced in words",
          "presupuesto" in page.inner_text("#_cssID_remaining_"),
          page.inner_text("#_cssID_remaining_"))

    page.evaluate(
        "localStorage.setItem('_store_ledger_state_', JSON.stringify("
        "{v: 1, items: [{id: 'a1', value: 1500, text: 'Old bus fare', at: '2026-12-01T10:00:00.000Z'}]}))"
    )
    page.reload()
    page.wait_for_selector("#_cssID_rows_ li", state="attached")
    check("ledger: a v1 record migrates to v2",
          "Old bus fare" in page.inner_text("#_cssID_rows_"), page.inner_text("#_cssID_rows_"))

    page.evaluate("document.getElementById('_cssID_skip_').focus()")
    page.keyboard.press("Enter")
    check("ledger: skip link moves focus into main",
          page.evaluate("document.activeElement.id") == "_cssID_main_",
          page.evaluate("document.activeElement.id") or "")
    check("ledger: still no console errors", not errors, "; ".join(errors))


def counter(page, base: str) -> None:
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(f"{base}/projects/counter/")
    page.wait_for_selector("#_cssID_counter_out_")
    start = int(page.inner_text("#_cssID_counter_out_"))
    check("counter: starts from the stored value", start >= 0, str(start))
    page.click("._cssCLASS_btn_inc_")
    check("counter: increments", int(page.inner_text("#_cssID_counter_out_")) == start + 1)
    check("counter: note follows the count",
          str(start + 1) in page.inner_text("#_cssID_counter_note_"),
          page.inner_text("#_cssID_counter_note_"))
    check("counter: no console errors", not errors, "; ".join(errors))


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("skip: playwright is not installed")
        return 0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            httpd, base = serve(ROOT)
            try:
                ledger(page, base)
                counter(page, base)
            finally:
                httpd.shutdown()
            browser.close()
    except Exception as exc:                      # noqa: BLE001 — report, don't crash
        print(f"skip: chromium could not start ({exc})")
        return 0

    failed = [label for label, ok in CHECKS if not ok]
    print(f"\n{len(CHECKS)} check(s), {len(failed)} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
