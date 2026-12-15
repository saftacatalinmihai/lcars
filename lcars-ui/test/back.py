#!/usr/bin/env python3
"""Back in the chats goes one step at a time: thread -> list -> out.

    python3 test/back.py            (~40s; a scratch server, an empty journal)

The captain's order (0.157.0): the back gesture in an open chat - the
iPhone's swipe from the left edge, Android's back, the browser's Back - goes
to the chat list, and from the list it leaves the chats. A swipe is the
browser's history.back(), which headless Chromium cannot swipe but can call,
so this walks the history at a phone's size, through every way into a
thread: the list's row, Ask, a voice order, a cold deep link (which also
needs the server to know ./chats as a page: lcars_ui_files.h), and checks
each step lands where it should and that a thread closed some other way
does not come back on the next Back. Threads are seeded into localStorage;
nothing here talks to /chat.
"""
import json
import os
import pathlib
import shutil
import sys
import killclean  # its scratch goes when the run is killed

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import offline as rig  # the scratch build and server  # noqa: E402

UI = rig.UI
check, fails, checks = rig.check, rig.fails, rig.checks

THREADS = {"seq": 3, "model": "sonnet", "list": [
    {"id": "computer-1", "at": 1, "msgs": [{"role": "user", "text": "first thread"}]},
    {"id": "computer-2", "at": 2, "msgs": [{"role": "user", "text": "second thread"}]},
    {"id": "role-crew_ops", "at": 3, "role": {"kind": "crew_ops", "title": "Operations Officer"},
     "msgs": [{"role": "user", "text": "why the disk?"}]},
]}


def run(p, srv):
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 390, "height": 664}, is_mobile=True, has_touch=True)
    ctx.set_default_timeout(20000)
    cfg = {"base": srv.base, "user": rig.USER, "pass": rig.PASS}
    ctx.add_init_script("if (!localStorage.getItem('lcars.cfg')) {"
                        f"localStorage.setItem('lcars.cfg', {json.dumps(json.dumps(cfg))});"
                        f"localStorage.setItem('lcars.chats', {json.dumps(json.dumps(THREADS))}); }}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    base = srv.base + "/ui/"

    def boot(url=base):
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("typeof st !== 'undefined' && st.all.length >= 0 && typeof chats !== 'undefined'")
        page.wait_for_timeout(700)

    def where():
        """'out', 'list' or 'thread:<id>': what is on screen, and the url."""
        s = page.evaluate("""() => {
          if (!document.querySelector('#ov').classList.contains('on') || !document.querySelector('.chth')) return 'out';
          const p = document.querySelector('.chth');
          return document.querySelector('#dlg').classList.contains('th-open') ? 'thread:' + p.dataset.id : 'list'; }""")
        return s, page.url.replace(srv.base, "").split("?")[0]

    def back(what):
        page.go_back(wait_until="commit")
        page.wait_for_timeout(350)
        return where()

    def expect(got, screen, url, what):
        check(got == (screen, url), f"{what}: {screen} at {url}  (got {got[0]} at {got[1]})")

    boot()
    # the Chats button, a row, then Back twice
    if page.is_visible("#bChat"):
        page.click("#bChat")
    else:
        page.evaluate("chatsList()")
    page.wait_for_timeout(300)
    expect(where(), "list", "/ui/chats", "the Chats button")
    page.click('#chrows .chrow[data-id="computer-1"]')
    page.wait_for_timeout(300)
    expect(where(), "thread:computer-1", "/ui/chats/computer-1", "a row")
    expect(back("thread"), "list", "/ui/chats", "Back from a thread")
    expect(back("list"), "out", "/ui/", "Back from the list")

    # forward and back again, and the thread's own ‹
    page.go_forward(wait_until="commit"); page.wait_for_timeout(350)
    expect(where(), "list", "/ui/chats", "Forward into the list")
    page.go_forward(wait_until="commit"); page.wait_for_timeout(350)
    expect(where(), "thread:computer-1", "/ui/chats/computer-1", "Forward into the thread")
    page.click(".chth .chhdr .chback"); page.wait_for_timeout(350)
    expect(where(), "list", "/ui/chats", "the thread's ‹")
    page.click('#chrows .chrow[data-id="role-crew_ops"]'); page.wait_for_timeout(300)
    expect(where(), "thread:role-crew_ops", "/ui/chats/role-crew_ops", "a role's row")
    page.keyboard.press("Escape"); page.wait_for_timeout(350)
    expect(where(), "list", "/ui/chats", "Escape in a thread")
    page.click("#chclose"); page.wait_for_timeout(350)
    expect(where(), "out", "/ui/", "the list's ‹")

    # Ask and a voice order: the list is put under the thread
    boot()
    page.evaluate("openChat()"); page.wait_for_timeout(350)
    s = where()
    check(s[0].startswith("thread:computer-"), f"Ask opens a computer thread  (got {s})")
    expect(back("ask"), "list", "/ui/chats", "Back from Ask's thread")
    expect(back("ask list"), "out", "/ui/", "and Back from there leaves")
    page.evaluate("VCMDS.find(c => c.say === 'new chat').fn()"); page.wait_for_timeout(350)
    s = where()
    check(s[0].startswith("thread:computer-"), f"\"new chat\" opens a thread  (got {s})")
    expect(back("new chat"), "list", "/ui/chats", "Back from it")
    expect(back("new chat list"), "out", "/ui/", "then out")

    # a thread closed some other way (an entry opened from it): Back does
    # not bring the thread or the list back over the page
    page.evaluate("openChat()"); page.wait_for_timeout(350)
    page.evaluate("closeOv()"); page.wait_for_timeout(350)
    expect(where(), "out", "/ui/", "closing from a thread")
    # both its steps came off: what is under the page is the page before
    # the chats (Ask's "new chat" walk above left the stack there)
    check(page.evaluate("history.state && history.state.prev") in (None, "", "chats"),
          "closing from a thread takes its steps off the stack")

    # a cold deep link: the server has the page, and the list goes under it
    boot(base)
    boot(srv.base + "/ui/chats/computer-2")
    expect(where(), "thread:computer-2", "/ui/chats/computer-2", "a cold load of ./chats/computer-2")
    expect(back("deep"), "list", "/ui/chats", "Back from a deep-linked thread")
    page.go_back(wait_until="commit"); page.wait_for_timeout(900)
    page.wait_for_function("typeof st !== 'undefined'")
    check(page.url.replace(srv.base, "").split("?")[0] == "/ui/", f"and Back from its list leaves the chats  ({page.url})")
    boot(srv.base + "/ui/chats")
    expect(where(), "list", "/ui/chats", "a cold load of ./chats")
    for old in ("ask", "engineers/obrien-x", "crew/ops"):
        boot(srv.base + "/ui/" + old)
        expect(where(), "list", "/ui/chats", f"a cold load of the old ./{old}: the chats' list (the server's 301)")

    # Number One's conversation (its rooms are the Rooms page's, rooms.md):
    # Back is the list, then out.
    # The engineer routes are stood in for (the scratch server has none)
    no1 = {"name": "number-one", "title": "Number One", "status": "idle", "session": "s", "past": [], "git": {},
           "deploy": {}, "events": [], "next": 0, "first": 0,
           "threads": [{"id": "main", "name": "Main"}, {"id": "deck", "name": "Deck redesign"}]}
    page.route("**/engineer**", lambda r: r.fulfill(json=no1 if "/engineer/number-one?" in r.request.url else
                                                    {"engineers": [dict(no1, active=1)], "deploy": {}}))
    boot(base)
    page.evaluate("localStorage.setItem('lcars.deck.engkey', JSON.stringify('k-test-key-0123456789'))")
    page.evaluate("chatsList()"); page.wait_for_timeout(300)
    # opened as the list's row does (engNo1 asks /features first, which a bare server has off)
    page.evaluate("chatsOpen(engThread(NO1, NO1_TITLE).id)"); page.wait_for_timeout(900)
    expect(where(), "thread:eng-number-one", "/ui/chats/eng-number-one", "Number One's conversation")
    wide = page.evaluate("() => document.documentElement.scrollWidth")
    check(wide <= 390, f"his conversation never widens the page  ({wide})")
    expect(back("no1 thread"), "list", "/ui/chats", "Back from his conversation: the list")
    expect(back("no1 list"), "out", "/ui/", "then out")

    # A project room (chat-rebuild.md 5.6, point 2): Back from it is the
    # list, from the list out; a cold deep link the same. On 0.431.3 the
    # Rooms page's (./rooms, ./rooms/<id>); since 6b a thread of the chats
    # (./chats/room-<id>), the old urls still served and landing there.
    page.route("**/features", lambda r: r.fulfill(json={"features": [{"name": "engineers", "on": True, "needs": [], "note": ""}]}))
    made = page.evaluate("""async () => (await api('/entries', { method: 'POST', body: { kind: 'crew_room', title: 'Deck redesign',
                                                                    content: 'id:: deck\\nby:: captain' } })).id""")
    check(made, f"a project room's row made on the scratch journal  ({made})")
    page.evaluate("featLoad(true)"); page.wait_for_timeout(300)

    room = where

    page.evaluate("openRooms()"); page.wait_for_timeout(900)
    expect(room(), "list", "/ui/chats", "the rooms: the chats' list")
    check(page.evaluate("!!document.querySelector('#chrows [data-sec=rooms]')"), "with its Rooms section")
    page.click('#chrows [data-id="room-deck"]'); page.wait_for_timeout(400)
    expect(room(), "thread:room-deck", "/ui/chats/room-deck", "a project room by its row")
    page.go_back(wait_until="commit"); page.wait_for_timeout(350)
    expect(room(), "list", "/ui/chats", "Back from the room: the list")
    page.go_back(wait_until="commit"); page.wait_for_timeout(350)
    expect(room(), "out", "/ui/", "then out")
    boot(srv.base + "/ui/rooms/deck"); page.wait_for_timeout(900)
    expect(room(), "thread:room-deck", "/ui/chats/room-deck", "a cold load of the old ./rooms/deck")
    page.go_back(wait_until="commit"); page.wait_for_timeout(350)
    expect(room(), "list", "/ui/chats", "Back from the deep-linked room: the list")
    page.go_back(wait_until="commit"); page.wait_for_timeout(350)
    expect(room(), "out", "/ui/", "then out")
    page.unroute("**/features")
    page.unroute("**/engineer**")

    check(not page.query_selector("#dock"), "no chat dock at any size (chat-rebuild.md 5.1)")
    check(not errs, "no page error" + ("" if not errs else ": " + errs[0]))
    layouts(browser, srv, cfg)
    desk(browser, srv, cfg)
    browser.close()


def layouts(browser, srv, cfg):
    """rule:layouts. The pane's layout in the history, at a phone's size
    (docs/design/views-as-layouts.md 4.7): Tasks is one step over the list,
    an entry opened from it one step over Tasks, and each Back lands where
    it was; the entry's ‹ is the same step; a cold link to ./tasks?e=<id>
    is the entry over the board."""
    ids = [srv.json("POST", "/entries", {"kind": "task", "title": f"Errand {i}",
                                           "content": f"- TODO errand line {i}\n- DONE errand done {i}"})["id"]
           for i in range(3)]
    ctx = browser.new_context(viewport={"width": 390, "height": 664}, is_mobile=True, has_touch=True)
    ctx.set_default_timeout(20000)
    ctx.add_init_script("if (!localStorage.getItem('lcars.cfg')) {"
                        f"localStorage.setItem('lcars.cfg', {json.dumps(json.dumps(cfg))}); }}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))

    def boot(path):
        page.goto(srv.base + path, wait_until="domcontentloaded")
        page.wait_for_function("typeof st !== 'undefined' && st.all.length >= 3")
        page.wait_for_timeout(700)

    def where():
        s = page.evaluate("""() => [st.lay, st.sel ? st.sel.id : 0, document.body.dataset.pane,
          document.querySelector('#ov').classList.contains('on'), !!document.querySelector('#tkrows .tkrow')]""")
        u = page.url.replace(srv.base, "")
        return s, u.split("?")[0] + ("?e" if "e=" in u else "")

    def expect(lay, sel, pane, url, what):
        s, u = where()
        check(s[0] == lay and bool(s[1]) == sel and s[2] == pane and not s[3] and u == url and s[4] == (lay == "tasks"),
              f"{what}: {lay}, {'an entry' if sel else 'no entry'}, at {url}  (got {s} at {u})")

    def back():
        page.go_back(wait_until="commit")
        page.wait_for_timeout(400)

    boot("/ui/")
    # a phone upright draws the switch as its lit tab alone: the pill, then the pick
    page.tap("#laysw .on")
    check(page.is_visible('#laysw [data-v="tasks"]'), "a tap on the switch's pill shows its five tabs")
    page.tap('#laysw [data-v="tasks"]')
    page.wait_for_timeout(400)
    expect("tasks", False, "list", "/ui/tasks", "the switch's Tasks")
    page.evaluate("document.querySelector('#tkrows').scrollTop = 40")
    page.tap("#tkrows .tkrow .tkopen")
    page.wait_for_timeout(500)
    expect("tasks", True, "edit", "/ui/tasks?e", "a task's row: its entry over the board")
    check(page.inner_text("#bBack").strip().lower() == "‹ tasks", f"its ‹ is Tasks  ({page.inner_text('#bBack')})")
    back()
    expect("tasks", False, "list", "/ui/tasks", "Back from the entry: the board")
    back()
    expect("list", False, "list", "/ui/", "Back from the board: the list")
    page.go_forward(wait_until="commit"); page.wait_for_timeout(400)
    expect("tasks", False, "list", "/ui/tasks", "Forward: the board")
    page.go_forward(wait_until="commit"); page.wait_for_timeout(400)
    expect("tasks", True, "edit", "/ui/tasks?e", "Forward again: the entry over it")
    n = page.evaluate("history.length")
    page.tap("#bBack"); page.wait_for_timeout(500)
    expect("tasks", False, "list", "/ui/tasks", "the entry's ‹")
    check(page.evaluate("history.length") == n, "by the Back step, not a new one")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    expect("list", False, "list", "/ui/", "Escape from the board: the list")

    # a cold link: the entry over the board; its ‹ is the board, then Escape the list
    boot(f"/ui/tasks?e={ids[0]}")
    expect("tasks", True, "edit", "/ui/tasks?e", "a cold link to ./tasks?e=<id>")
    page.tap("#bBack"); page.wait_for_timeout(500)
    expect("tasks", False, "list", "/ui/tasks", "its ‹: the board")
    boot("/ui/tasks")
    expect("tasks", False, "list", "/ui/tasks", "a cold link to ./tasks")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)
    expect("list", False, "list", "/ui/", "and Escape: the list")
    check(not errs, "no page error in the layouts' walk" + ("" if not errs else ": " + errs[0]))
    ctx.close()


def desk(browser, srv, cfg):
    """A desk's chats (chat-rebuild.md 5.1): the header's Chats opens the
    chats view, the list beside the thread, nothing floating; a row is its
    thread at ./chats/<id>, Back the list, Back again the page under it."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx.set_default_timeout(20000)
    ctx.add_init_script("if (!localStorage.getItem('lcars.cfg')) {"
                        f"localStorage.setItem('lcars.cfg', {json.dumps(json.dumps(cfg))});"
                        f"localStorage.setItem('lcars.chats', {json.dumps(json.dumps(THREADS))}); }}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(srv.base + "/ui/", wait_until="domcontentloaded")
    page.wait_for_function("typeof st !== 'undefined' && st.all.length > 0")
    page.wait_for_timeout(700)
    rel = lambda: page.url.replace(srv.base, "").split("?")[0]
    page.click("#bChat"); page.wait_for_timeout(400)
    check(rel() == "/ui/chats" and page.is_visible("#dlg.chats .chlistp") and page.is_visible("#dlg.chats .chth"),
          f"the header's Chats: the chats view at ./chats, the list beside the thread  ({page.url})")
    check(not page.query_selector("#dock, .dkwin, .dklist"), "nothing floats over the journal")
    page.click('#dlg .chrow[data-id="computer-2"]'); page.wait_for_timeout(400)
    check(rel() == "/ui/chats/computer-2", f"a row: its thread at ./chats/computer-2  ({page.url})")
    page.go_back(wait_until="commit"); page.wait_for_timeout(400)
    check(rel() == "/ui/chats", f"Back from it: the list  ({page.url})")
    page.go_back(wait_until="commit"); page.wait_for_timeout(500)
    check(rel() == "/ui/" and not page.evaluate("chatUp()"), f"Back again: the page under it  ({page.url})")
    # a cold deep link to a room (6b), the list beside it; its Back the list
    page.route("**/features", lambda r: r.fulfill(json={"features": [{"name": "engineers", "on": True, "needs": [], "note": ""}]}))
    page.route("**/engineer**", lambda r: r.fulfill(json={"engineers": [], "deploy": {}}))
    page.evaluate("localStorage.setItem('lcars.deck.engkey', JSON.stringify('k-test-key-0123456789'))")
    page.goto(srv.base + "/ui/rooms/deck", wait_until="domcontentloaded")
    page.wait_for_function("typeof st !== 'undefined' && st.all.length > 0")
    page.wait_for_timeout(900)
    check(rel() == "/ui/chats/room-deck" and page.evaluate("rmOn()") == "deck" and page.is_visible("#dlg.chats .chlistp"),
          f"a desk's cold ./rooms/deck: the room, the list beside it  ({page.url})")
    page.go_back(wait_until="commit"); page.wait_for_timeout(400)
    check(rel() == "/ui/chats", f"Back from it: the list  ({page.url})")
    check(not errs, "no page error at a desk" + ("" if not errs else ": " + errs[0]))
    ctx.close()


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-back-", dir=os.path.expanduser("~/.cache")))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars-test"
        rig.build(binary)
    os.environ["LCARS_UI_DIR"] = str(UI)
    srv = rig.Server(binary, tmp)
    try:
        with sync_playwright() as p:
            run(p, srv)
    finally:
        srv.stop()
    print(f"\nback: {checks[0]} checks, {len(fails)} failures")
    for f in fails:
        print("  - " + f)
    if fails:
        print(f"server log kept in {tmp}")
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
