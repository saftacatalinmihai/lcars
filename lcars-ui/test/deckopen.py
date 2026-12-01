#!/usr/bin/env python3
"""The Deck pill opens the deck at the first click, under the service worker.

    python3 test/deckopen.py      (~30s; LCARS_TEST_BIN=<binary> skips the build)

sw.js answered a navigation it had no copy of with "./", the console, so
that a deep route (/ui/tasks, /ui/entry/123) opens offline. deck.html is
not in its SHELL: until a first visit had cached it, the Deck pill
(openDeck: location.href = "./deck.html") was answered with the console at
the deck's url, and a second click got the deck (the captain, 11-03).
Every Update ("refresh" drops the cached pages outside SHELL) brought it
back. Here, in Chromium on a scratch server: a fresh worker, one click, the
deck; an Update, one click, the deck; and a deep route offline still the
console.

A scratch server is built from the lcars-release compile line (to a temp
path, never ./lcars), on an empty database. Nothing here touches lcars.db.
"""
import json
import os
import pathlib
import shutil
import sys

from playwright.sync_api import sync_playwright

import killclean  # its scratch goes when the run is killed
import offline
from offline import USER, PASS, build, check, checks, fails

DECK = "LCARS · Deck"


def one_click(page, origin, what):
    page.goto(origin)
    page.wait_for_function("navigator.serviceWorker.controller !== null && !st.loading",
                           timeout=20000)
    with page.expect_navigation(wait_until="domcontentloaded", timeout=20000):
        page.click("#bDeck")
    page.wait_for_load_state("domcontentloaded")
    title = page.title()
    check(title == DECK and page.url.endswith("/ui/deck.html"),
          "%s: one click on Deck is the deck (%r at %s)" % (what, title, page.url))


def page_checks(srv):
    cfg = json.dumps({"base": srv.base, "user": USER, "pass": PASS})
    origin = srv.base + "/ui/"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        ctx.add_init_script("if (!localStorage.getItem('lcars.cfg')) "
                            "localStorage.setItem('lcars.cfg', %s);" % json.dumps(cfg))
        page = ctx.new_page()

        print("-- a fresh service worker --")
        page.goto(origin)
        page.wait_for_function("!st.loading", timeout=20000)
        page.evaluate("navigator.serviceWorker.ready")
        page.reload()
        page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=15000)
        check(not page.evaluate("caches.match('./deck.html').then(r => !!r)"),
              "the deck is not in the worker's cache yet")
        one_click(page, origin, "first visit")

        print("-- after an Update --")
        page.goto(origin)
        page.wait_for_function("navigator.serviceWorker.controller !== null && !st.loading",
                               timeout=20000)
        ans = page.evaluate("""() => new Promise(res => {
            const ch = new MessageChannel(); ch.port1.onmessage = e => res(e.data);
            navigator.serviceWorker.controller.postMessage({ type: 'refresh' }, [ch.port2]); })""")
        check(ans == {"ok": True}, "the worker's refresh answers ok (%s)" % ans)
        check(not page.evaluate("caches.match('./deck.html').then(r => !!r)"),
              "and has dropped the cached deck")
        one_click(page, origin, "after the refresh")

        print("-- a deep route offline is still the console --")
        page.goto(origin)
        page.wait_for_function("navigator.serviceWorker.controller !== null && !st.loading",
                               timeout=20000)
        ctx.set_offline(True)
        page.goto(srv.base + "/ui/tasks")
        page.wait_for_load_state("domcontentloaded")
        check(page.evaluate("typeof APP_VERSION === 'string'"), "/ui/tasks offline: the console")
        ctx.set_offline(False)
        browser.close()


def main():
    scratch = pathlib.Path(os.environ.get("LCARS_TEST_TMP") or pathlib.Path.home() / ".cache")
    scratch.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-deckopen-", dir=scratch))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars-test"
        build(binary)
    os.environ["LCARS_UI_DIR"] = str(pathlib.Path(__file__).resolve().parent.parent)
    srv = offline.Server(binary, tmp)
    try:
        page_checks(srv)
    finally:
        srv.stop()
    print("\ndeckopen: %d checks, %d failures" % (checks[0], len(fails)))
    for f in fails:
        print("  - " + f)
    if fails:
        print("server log kept in", tmp)
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
