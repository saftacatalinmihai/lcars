#!/usr/bin/env python3
"""The Code view in Chromium (docs/design/code-pairing.md, slice 1) against a
scratch server, engineer.py's real code-* verbs on a scratch worktree, and a
stand-in for the rest (the list, the poll, say).

    python3 test/code_ui.py [--shots DIR]     (~1 min; LCARS_TEST_BIN skips the build)

Number One's review (`run_review`): the band from a no1_review row, a commit
behind, the view pinned to it and back, a verdict landing, a rebased hash, a
`<name>:path:line` in a question. Follow (`run_follow`): an edit's chip to its file, a hunk compared and lit,
scrolled to, one with no chip by git alone, paused by a tap or the wheel and
counted, the jump to the latest, kept across a reload, the key and the orders.
The Commits tab, a commit's files and their diffs; the Tour tab, None yet and
its ordinary say, the stops walked; links in an answer into the view at a line
and Back to the thread. A phone's 393x852 with touch: the list, a row to its diff and Back, a line
tapped, - and +, Ask and Change through the sheet to the say's text (the
reference first, the two words of the protocol), a failed say's Retry with the
words back, the seat's wait; a file in windows (3500 lines, go to line, only
chunks near the screen in the DOM); a file of markup drawn inert; refusals in
words; the connection cut; the poll's rev moving the list on; nothing of it in
localStorage, IndexedDB or Cache Storage; no page wider than the screen at 393
and 320. A desk's 1280: the three columns, and the thread's own box taking the
quote. Escape and Back through the steps.
"""
import http.client
import json
import os
import pathlib
import shutil
import subprocess
import sys

import killclean  # its scratch and servers go when the run is killed
import features as F

UI = F.UI
REPO = pathlib.Path(__file__).resolve().parents[2]
KEY = "codeKEY1234567890abcdef"
NAME = "tester-c1"
TITLE = "Lt. Tester"
PLANT = "PLANTED-WORDS-of-the-file-9f3c"
check, fails, checks = F.check, F.fails, F.checks

# The rest of engineer.py: the code verbs are the real file's, run with the
# scratch repository's paths; the poll carries their rev, as the real one does
STAND_IN = r'''
import json, os, subprocess, sys, time
REAL, SAID, MODE = %(real)r, %(said)r, %(mode)r
ENV = dict(os.environ, LCARS_LIVE=%(live)r, LCARS_ENG_ROOT=%(root)r, LCARS_ENG_STATE=%(state)r, LCARS_URL="http://127.0.0.1:9")
def out(o, code=0):
    print(json.dumps(o)); sys.exit(code)
a = sys.argv[1:]
if a[:1] and a[0].startswith("code-"):
    p = subprocess.run([sys.executable, REAL, *a], env=ENV, capture_output=True)
    sys.stdout.buffer.write(p.stdout); sys.exit(p.returncode)
ENGS = [{"name": "number-one", "title": "Number One", "status": "idle", "active": 1},
        {"name": %(name)r, "title": %(title)r, "status": "idle", "active": 3, "git": {"ahead": 1, "dirty": 2}},
        {"name": "idle-c2", "title": "Ensign Idle", "status": "idle", "active": 2, "git": {"ahead": 0, "dirty": 0}}]
if a[:1] == ["list"]:
    out({"engineers": ENGS, "deploy": {}, "seat": {"holder": %(name)r, "queue": []}})
if a[:1] in (["queue-pair"], ["queue-unpair"]):
    open(SAID, "a").write(json.dumps({"name": a[1], "op": a[0]}) + "\n")
    if a[0] == "queue-unpair":
        open(SAID + ".unpaired", "w").close()
    time.sleep(0.3)
    out({"ok": True, "held": a[0] == "queue-pair"})
if a[:1] == ["queue"]:
    h = {"name": %(name)r, "title": %(title)r, "task": "t", "since": 1793900000, "idle": 1793900000}
    if not os.path.exists(SAID + ".unpaired"):
        h["pair"] = {"until": 1793900600, "last": 1793903600}
    out({"seat": {"holder": h, "queue": [{"name": "other-c9", "title": "Lt. Other", "task": "", "t": 1793900000, "by": "no1"}], "waiting": [],
                  "jobs": {"running": None, "runs": [], "queue": [], "recent": [], "limit": {"n": 1, "max": 1}}},
         "deploys": [], "live": [], "deploy": {}, "now": 1793900100})
if a[:1] == ["say"]:
    text = sys.stdin.read()
    open(SAID, "a").write(json.dumps({"name": a[1], "text": text}) + "\n")
    mode = open(MODE).read().strip()
    time.sleep(0.2)
    if mode == "fail":
        out({"error": "the engineer is waiting on a question on their screen"}, 3)
    if mode == "queued":
        out({"ok": True, "queued": True, "seat": {"position": 2, "holder": "other-c9"}})
    out({"ok": True})
rev = json.loads(subprocess.run([sys.executable, REAL, "code-changes", %(name)r], env=ENV, capture_output=True).stdout or "{}").get("rev", "")
status = "working" if open(MODE).read().strip() == "working" else "idle"
first = len(a) < 3 or a[2] in ("-1", "0")
events = json.loads(open(%(events)r).read()) if first and os.path.exists(%(events)r) else []
if not first and os.path.exists(%(events)r + ".more"):   # what landed since: said once
    events = json.loads(open(%(events)r + ".more").read()); os.remove(%(events)r + ".more")
out({"ok": True, "name": a[1] if len(a) > 1 else "", "title": %(title)r, "status": status, "events": events, "next": 1, "first": 0, "session": "s", "past": [],
     "git": {"branch": "eng/" + %(name)r, "base": "main", "ahead": 1, "dirty": 2, "last": "x", "rev": rev}, "deploy": {}})
'''


def git(*a, cwd):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)


def scratch_repo(d):
    live, root, state = d / "live", d / "eng", d / "state"
    for x in (live, root, state):
        x.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=live)
    git("config", "user.email", "t@example.org", cwd=live)
    git("config", "user.name", "T", cwd=live)
    (live / ".gitignore").write_text(".env\n")
    (live / "app.js").write_text("".join(f"const line{i} = {i}; // the line {i}\n" for i in range(1, 41)))
    (live / "big.c").write_text("/* a long file */\n" + "".join(f"int v{i} = {i};\n" for i in range(1, 3500)))
    (live / "keep.txt").write_text("kept\n")
    git("add", "-A", cwd=live)
    git("commit", "-qm", "base", cwd=live)
    wt = root / NAME
    git("worktree", "add", "-q", "-b", "eng/" + NAME, str(wt), cwd=live)
    (state / (NAME + ".json")).write_text(json.dumps({"title": TITLE, "session": "0" * 36}))
    app = (wt / "app.js").read_text().replace("const line20 = 20;", f"const line20 = 'twenty'; /* {PLANT} */")
    (wt / "app.js").write_text(app)
    git("add", "-A", cwd=wt)
    git("commit", "-qm", "line twenty in words", cwd=wt)
    (wt / "app.js").write_text(app.replace("const line30 = 30;", "const line30 = 'thirty';"))
    (wt / "wide.txt").write_text(("x" * 500 + "\n") * 1000)
    (wt / "evil.html").write_text('<img src=x onerror="window.__pwned=1">\n<script>window.__pwned=2</script>\n'
                                  '<b onclick="window.__pwned=3">bold</b>\n')
    (wt / ".env").write_text("A=the-secret\n")
    return live, root, state, wt


def page_for(b, srv, phone=True, width=int(os.environ.get("CODE_UI_WIDTH", 393)), height=852):
    if phone:
        ctx = b.new_context(viewport={"width": width, "height": height}, device_scale_factor=3, has_touch=True, is_mobile=True)
    else:
        ctx = b.new_context(viewport={"width": 1280, "height": 800})
    ctx.add_init_script(f"localStorage.setItem('lcars.cfg', JSON.stringify({{base: 'http://127.0.0.1:{srv.port}', user: '{F.USER}', pass: '{F.PASS}'}}));"
                        f"localStorage.setItem('lcars.deck.engkey', JSON.stringify('{KEY}'));")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.errs = errs
    return ctx, pg


def goto(pg, srv, rel):
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/{rel}")
    pg.wait_for_selector(".codview, #codpick", timeout=15000)


def said_all(path):
    p = pathlib.Path(path)
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def said(path):
    return [x for x in said_all(path) if "text" in x]


def wide(pg):
    return pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1")


def run_phone(b, srv, ctl, wt, shots):
    print("a phone")
    ctx, pg = page_for(b, srv)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    rows = pg.eval_on_selector_all(".codrow", "e => e.map(x => x.dataset.path)")
    check(set(rows) == {"app.js", "evil.html", "wide.txt"}, f"the changes: {rows}, .env not named")
    check(pg.inner_text("#codcount") == "3", "the Changes tab counts them")
    check("not committed" in pg.inner_text(".codrow[data-path='app.js']"), "app.js says not committed")
    check(not wide(pg), "the list is no wider than the screen")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-list.png"))

    print("a diff, and Back")
    pg.tap(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    check("code/%s/diff" % NAME in pg.url and "f=app.js" in pg.url, f"the url names it: {pg.url}")
    check(pg.locator(".codl.coda").count() == 2 and pg.locator(".codl.codd").count() == 2, "two lines added, two removed")
    check(pg.locator(".codsk").count() > 0 and pg.locator(".codss").count() > 0, "in colour")
    check(pg.locator(".codview .codstep .chback").count() == 0, "one back on the step, the head's")
    check(pg.evaluate("$('.codl.coda .codg').getBoundingClientRect().height <= $('.codl.coda .codt').getBoundingClientRect().height"), "the gutter's mark on one line")
    check(not wide(pg), "a diff is no wider than the screen")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-diff.png"))
    pg.go_back()
    pg.wait_for_function("!document.querySelector('#dlg').classList.contains('step')")
    check(pg.locator(".codrow").count() == 3 and "diff" not in pg.url, "Back is the list")
    pg.tap(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")

    print("a line, a range, Ask")
    check(pg.locator("#codfoot").is_hidden(), "no bar before a tap")
    pg.locator(".codl.coda").first.tap()
    check(pg.locator("#codfoot").is_visible(), "the bar up on a tap")
    check(pg.locator(".codl.on").count() == 1, "the line lit")
    pg.tap("#codmore")
    check(pg.locator(".codl.on").count() == 2 and pg.inner_text("#codrange").lower().startswith("lines"), "+ takes a line more")
    pg.tap("#codless")
    check(pg.locator(".codl.on").count() == 1, "- takes one off")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-line.png"))
    pg.tap("#codaskb")
    check(pg.locator("#codbox").is_visible(), "Ask opens the sheet")
    check("app.js:" in pg.inner_text(".codq") and PLANT in pg.inner_text(".codq"), "the quote on the sheet")
    pg.fill("#codbox", "Why words?")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-sheet.png"))
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('With')", timeout=8000)
    m = said(ctl["said"])[-1]["text"]
    first = m.split("\n")[0]
    check(first.startswith("> app.js:20") and "at " in first and "not committed" in first, f"the reference first: {first}")
    check("\n\nA question: answer it, change nothing. Why words?" in m, "Ask's two words, then the captain's")

    print("Change, the seat, a failure")
    ctl["mode"].write_text("queued")
    pg.locator(".codl.coda").first.tap()
    pg.tap("#codchgb")
    pg.fill("#codbox", "Keep the number.")
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('Waiting')", timeout=8000)
    check("Change this: Keep the number." in said(ctl["said"])[-1]["text"], "Change's two words")
    check("in line" in pg.inner_text("#codstrip"), f"the seat's wait said: {pg.inner_text('#codstrip')}")
    ctl["mode"].write_text("fail")
    pg.locator(".codl.coda").first.tap()
    pg.tap("#codaskb")
    pg.fill("#codbox", "Second try.")
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('Not sent')", timeout=8000)
    ctl["mode"].write_text("ok")
    pg.tap("#codstrip")
    check(pg.input_value("#codbox") == "Second try.", "Retry gives the words back")
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('With')", timeout=8000)
    check("Second try." in said(ctl["said"])[-1]["text"], "and sends them")

    print("the poll moves the list on")
    (wt / "fresh.txt").write_text("a new file\n")
    pg.wait_for_function("window.cod ? true : typeof cod !== 'undefined' && !!cod.ch && cod.ch.files.some(r => r.path === 'fresh.txt')", timeout=15000)
    check(True, "a new file in the changes with no tap")
    (wt / "fresh.txt").unlink()

    print("markup in a file")
    pg.evaluate("codOpenDiff('evil.html')")
    pg.wait_for_selector(".codl.coda")
    pg.wait_for_timeout(300)
    check(pg.evaluate("window.__pwned === undefined"), "nothing in it ran")
    check("<img src=x" in pg.inner_text("#codcode"), "shown as text")
    check(pg.locator("#codcode img, #codcode script, #codcode b[onclick]").count() == 0, "no element of it in the page")

    print("a file in windows")
    pg.evaluate("codOpenFile('big.c')")
    pg.wait_for_selector(".codl")
    check(pg.locator(".codck").count() == 35, "35 chunks of a 3500-line file")
    check("3500" in pg.inner_text("#codfacts"), "its length said")
    pg.evaluate("codGoto(3210)")
    pg.wait_for_selector(".codl[data-i='3209']", timeout=8000)
    pg.wait_for_timeout(300)
    check(pg.evaluate("(() => { const r = document.querySelector(\".codl[data-i='3209']\").getBoundingClientRect(), s = $('#codcode').getBoundingClientRect(); return r.top >= s.top && r.bottom <= s.bottom; })()"),
          "go to line lands on it")
    n = pg.locator(".codl").count()
    check(n <= 1500, f"only what is near the screen is in the DOM: {n} rows")
    check("int v3209" in pg.inner_text(".codl[data-i='3209']"), "the right line")
    check("l=3210" in pg.url, f"the url names the line: {pg.url}")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-file.png"))
    url = pg.url
    pg.goto(url)
    pg.wait_for_selector(".codl[data-i='3209']", timeout=15000)
    check(True, "a cold link lands on the file and the line")
    check(pg.locator(".codl.on").count() == 1, "the line lit")

    print("a window that came short of 1000 lines")
    pg.evaluate("codOpenFile('wide.txt')")
    pg.wait_for_selector(".codl")
    held = pg.evaluate("cod.view.rows.filter(Boolean).length")
    check(0 < held < 1000, f"the 256 KB cap cut the first window at {held} lines")
    pg.evaluate("codGoto(990)")
    pg.wait_for_selector(".codl[data-i='989']", timeout=8000)
    check(True, "the lines after it are fetched from where it stopped")

    print("a window that fails")
    seen = []
    ctx.route("**/engineer/*/file**", lambda r: (seen.append(1), r.abort()))
    pg.evaluate("codOpenFile('big.c')")
    pg.wait_for_function("cod.view && (cod.view.rows || cod.view.err)", timeout=8000)
    ctx.unroute("**/engineer/*/file**")
    pg.evaluate("codOpenFile('big.c')")
    pg.wait_for_selector(".codl")
    # the windows only: the names' list=1 from the open above may still be on
    # its way, and is the same route
    ctx.route("**/engineer/*/file**", lambda r: (seen.append(r.request.url) if "list=1" not in r.request.url else None, r.abort()))
    seen.clear()
    pg.evaluate("codGoto(3100)")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.includes('Retry')", timeout=8000)
    pg.wait_for_timeout(1000)
    # two neighbouring windows may both be near the line: each once, no more
    check(seen and len(seen) == len(set(seen)), f"each window asked once, not again by the scroll ({seen})")
    ctx.unroute("**/engineer/*/file**")
    pg.tap("#codstrip")
    pg.wait_for_selector(".codl[data-i='3099']", timeout=8000)
    check(True, "a tap on Retry reads it")

    print("refusals in words")
    pg.evaluate("codOpenFile('.env')")
    pg.wait_for_function("document.querySelector('#codcode').textContent.includes('no such file')")
    check(pg.locator("#codcode [data-retry]").count() == 0, "a refused file offers no Retry")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-refused.png"))

    print("the connection cut")
    pg.evaluate("codOpenFile('app.js')")
    pg.wait_for_selector(".codl")
    ctx.set_offline(True)
    pg.evaluate("codOpenFile('big.c')")
    pg.wait_for_function("document.querySelector('#codcode').textContent.includes('needs the connection')", timeout=15000)
    check(pg.locator("#codcode [data-retry]").count() == 1, "with Retry")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-offline.png"))
    ctx.set_offline(False)
    pg.tap("#codcode [data-retry]")
    pg.wait_for_selector(".codl")
    check(True, "Retry reads it")

    print("nothing kept")
    pg.evaluate("codOpenDiff('app.js')")
    pg.wait_for_selector(".codl.coda")
    kept = pg.evaluate("""async (w) => {
      const found = [];
      for (const k of Object.keys(localStorage)) if (String(localStorage.getItem(k)).includes(w)) found.push('ls:' + k);
      for (const k of Object.keys(sessionStorage)) if (String(sessionStorage.getItem(k)).includes(w)) found.push('ss:' + k);
      for (const d of await indexedDB.databases()) {
        const db = await new Promise(r => { const o = indexedDB.open(d.name); o.onsuccess = () => r(o.result); o.onerror = () => r(null); });
        if (!db) continue;
        for (const s of db.objectStoreNames) {
          const all = await new Promise(r => { const q = db.transaction(s).objectStore(s).getAll(); q.onsuccess = () => r(q.result); q.onerror = () => r([]); });
          if (JSON.stringify(all).includes(w)) found.push('idb:' + d.name + '/' + s);
        }
        db.close();
      }
      if (window.caches) for (const n of await caches.keys()) {
        const c = await caches.open(n);
        for (const q of await c.keys()) { if (q.url.includes('/engineer/')) found.push('cache:' + q.url); }
      }
      return found;
    }""", PLANT)
    check(not kept, f"the planted words in no store: {kept}")
    pg.evaluate("closeOv()")
    check(pg.evaluate("cod.ch === null && cod.view === null"), "closing lets go of it")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")
    ctx.close()

    ctx, pg = page_for(b, srv, width=320, height=640)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.tap(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    pg.locator(".codl.coda").first.tap()
    check(not wide(pg), "320px: no sideways scroll, the bar up")
    ctx.close()


def run_desk(b, srv, ctl, shots):
    print("a desk")
    ctx, pg = page_for(b, srv, phone=False)
    goto(pg, srv, "code")
    pg.wait_for_selector("#codpick .codrow")
    names = pg.eval_on_selector_all("#codpick .codrow", "e => e.map(x => x.dataset.who)")
    check(names == [NAME], f"the picker: who has anything to show: {names}")
    pg.click("#codpick .codrow")
    pg.wait_for_selector(".codview .codrow")
    pg.click(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    vis = pg.evaluate("[...document.querySelectorAll('.codlist,.codstep,.codview .chth')].map(e => e.getBoundingClientRect().width > 100)")
    check(vis == [True, True, True], "three columns: the list, the code, the thread")
    check(pg.evaluate("getComputedStyle($('#codcode')).fontSize") == "16px", "the code at the body's size")
    check(pg.evaluate("getComputedStyle($('.codt')).whiteSpace") == "pre", "unwrapped, on a desk")
    pg.locator(".codl.coda").first.click()
    pg.click("#codchgb")
    box = pg.eval_on_selector(".codview .chbox", "b => b.value")
    check(box.startswith("> app.js:20") and box.endswith("Change this: "), f"the thread's box takes the quote: {box[:40]!r}")
    check(pg.evaluate("document.activeElement === document.querySelector('.codview .chbox')"), "and the focus")
    if shots:
        pg.screenshot(path=str(shots / "code-desk.png"))
    pg.fill(".codview .chbox", "My draft.")
    pg.locator(".codl.coda").nth(1).click()
    pg.locator(".codl.coda").nth(1).click()
    pg.locator(".codl.coda").first.click()
    pg.click("#codaskb")
    check(pg.eval_on_selector(".codview .chbox", "b => b.value").startswith("My draft.\n\n> app.js"), "what was being typed stays")
    pg.fill(".codview .chbox", "")

    print("keys, and Escape")
    pg.evaluate("$('#codcode').focus()")
    pg.keyboard.press("2")
    pg.wait_for_function("cod.tab === 'file'")
    pg.keyboard.press("1")
    pg.wait_for_function("cod.tab === 'changes'")
    pg.click(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    pg.evaluate("$('#codcode').focus()")
    pg.keyboard.press("]")
    pg.wait_for_function("cod.path !== 'app.js'")
    pg.keyboard.press("[")
    pg.wait_for_function("cod.path === 'app.js'")
    pg.wait_for_selector(".codl.coda")
    pg.locator(".codl.coda").first.click()
    pg.keyboard.press("Shift+ArrowDown")
    check(pg.locator(".codl.on").count() == 2, "Shift+Down takes a line more")
    pg.keyboard.press("Escape")
    check(pg.locator(".codl.on").count() == 0 and pg.evaluate("codUp()"), "Escape lets go of the lines first")
    pg.keyboard.press("Escape")
    pg.wait_for_function("!$('#ov').classList.contains('on')")
    check(True, "then the view")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")
    ctx.close()


def run_commits(b, srv, shots):
    print("the commits")
    ctx, pg = page_for(b, srv)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    check(pg.inner_text("#codcommits") == "1", "the Commits tab counts them")
    pg.tap("#codtabs [data-tab='commits']")
    pg.wait_for_selector(".codrow[data-commit]")
    check("line twenty in words" in pg.inner_text("#codrows"), "a commit by its subject")
    pg.wait_for_url("**/code/%s/commits*" % NAME, timeout=5000)
    if shots:
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(shots / "code-phone-commits.png"))
    pg.tap(".codrow[data-commit]")
    check(pg.locator("#codrows [data-commits]").count() == 1, "its files under a way back, in the same frame")
    pg.wait_for_selector(".codrow[data-path='app.js']")
    check(pg.locator(".codrow[data-path]").count() == 1, "only that commit's file")
    pg.wait_for_url("**/code/%s/commit?*" % NAME, timeout=5000)
    pg.go_back()
    pg.wait_for_selector(".codrow[data-commit]")
    check(True, "the phone's Back: a commit's files to All commits")
    pg.tap(".codrow[data-commit]")
    pg.wait_for_selector(".codrow[data-path='app.js']")
    pg.tap(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    check("c=" in pg.url, f"the diff's url names the commit: {pg.url}")
    check(pg.locator(".codl.coda").count() == 1, "that commit's line alone")
    check(pg.locator("#codflip").is_hidden(), "no Whole file: its numbers are the commit's")
    pg.reload()
    pg.wait_for_selector(".codl.coda")
    check(pg.locator(".codl.coda").count() == 1 and pg.evaluate("cod.tab") == "commits", "a cold link is the same diff")
    pg.tap("#codback")
    pg.wait_for_selector(".codrow[data-path='app.js']")
    check(pg.locator("#codrows [data-commits]").count() == 1, "Back: the commit's files")
    pg.tap("#codback")
    pg.wait_for_selector(".codrow[data-commit]")
    check(not wide(pg), "no wider than the screen")
    ctx.close()
    ctx, pg = page_for(b, srv, width=320)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.evaluate("$('#codcount').textContent = '12'; $('#codcommits').textContent = '12'")
    check(pg.evaluate("[...document.querySelectorAll('#codtabs .pill')].every(b => b.scrollWidth <= b.clientWidth + 1)") and not wide(pg),
          "four tabs with two-digit counts fit 320")
    ctx.close()
    ctx, pg = page_for(b, srv, phone=False)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.locator("#dlgh").focus()
    pg.keyboard.press("3")
    pg.wait_for_selector(".codrow[data-commit]")
    check(pg.evaluate("cod.tab") == "commits", "the key 3")
    if shots:
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(shots / "code-desk-commits.png"))
    # a desk keeps the open file beside Commits; a commit tapped closes it, or
    # Ask would quote the worktree's lines "at" that commit
    pg.evaluate("codTab('changes')")
    pg.click(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    pg.keyboard.press("3")
    pg.click(".codrow[data-commit]")
    pg.wait_for_selector(".codrow[data-path='app.js']")
    check(pg.evaluate("!cod.path && !cod.view"), "a commit tapped closes the worktree's file")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()


TOUR = ("Report: done.\n\nTour:\n1. `app.js:20-21` - the line in words, read first.\n"
        "2. big.c:3000 - why the far end moved.\n")


def transcript(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "assistant", "timestamp": "2026-11-05T10:00:00Z",
                                "message": {"content": [{"type": "text", "text": text}]}}) + "\n")


def run_tour(b, srv, ctl, shots):
    print("the tour")
    ctx, pg = page_for(b, srv)
    goto(pg, srv, f"code/{NAME}/tour")
    pg.wait_for_selector("[data-tourask]")
    check("No tour yet" in pg.inner_text("#codrows"), "none yet, and says so")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-no-tour.png"))
    before = len(said(ctl["said"]))
    now = pg.evaluate("(() => { document.querySelector('[data-tourask]').click(); return document.querySelector('#codrows').innerText; })()")
    check("Asking" in now.title(), "the button says so in the same frame")
    pg.wait_for_function("document.querySelector('#codrows').innerText.includes('Asked')")
    check(len(said(ctl["said"])) == before + 1 and "Tour:" in said(ctl["said"])[-1]["text"], "an ordinary say")
    transcript(ctl["transcript"], "Report: other work, no tour in it.")
    pg.evaluate("cod.tourAsk = ''; codTourFetch()")
    pg.wait_for_function("document.querySelector('#codrows').innerText.includes('has none')")
    check(pg.locator("[data-stop]").count() == 0, "a report with none has none")
    transcript(ctl["transcript"], TOUR)
    pg.tap("#codtabs [data-tab='tour']")
    pg.wait_for_selector("[data-stop]")
    check(pg.locator("[data-stop]").count() == 2, "the stops")
    check("read first" in pg.inner_text("[data-stop='0']"), "each with its sentence")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-tour.png"))
    pg.tap("[data-stop='0']")
    pg.wait_for_selector(".codl.on")
    check(pg.locator(".codl.on").count() == 2, "the stop's lines lit")
    check(pg.inner_text("#codstopn") == "Stop 1 of 2" and "read first" in pg.inner_text("#codstopt"), "the band: where, and why")
    check(pg.locator("#codsprev").is_disabled(), "no stop before the first")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-stop.png"))
    pg.tap("#codsnext")
    pg.wait_for_function("document.querySelector('#codname').textContent === 'big.c' && document.querySelector('.codl.on')")
    check("3000" in pg.inner_text(".codl.on .codg"), "the next stop, far down a file, by its window")
    check(pg.locator("#codsnext").is_disabled(), "no stop after the last")
    check(not wide(pg), "no wider than the screen")
    pg.tap("#codback")
    pg.wait_for_selector("[data-stop]")
    check(pg.evaluate("cod.tab") == "tour", "Back: the tour")
    ctx.close()
    ctx, pg = page_for(b, srv, phone=False)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.locator("#dlgh").focus()
    pg.keyboard.press("4")
    pg.wait_for_selector("[data-stop]")
    pg.keyboard.press(".")
    pg.wait_for_selector(".codl.on")
    check(pg.evaluate("cod.stop") == 0 and pg.evaluate("cod.tab") == "tour", "the keys 4 and .")
    pg.wait_for_function("document.querySelectorAll('.codl.on').length === 2")
    if shots:
        pg.screenshot(path=str(shots / "code-desk-stop.png"))
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()


def run_suggest(b, srv, ctl, shots):
    print("a suggested change, the captain's")
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof openCode === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"openCode({NAME!r}, {{step: 'file', f: 'app.js', l: 20}})")
    pg.wait_for_selector(".codl.on")
    before = len(said(ctl["said"]))
    pg.tap("#codsugb")
    check(pg.locator("#codbox").is_visible() and pg.input_value("#codbox").startswith("const line20"), "Suggest: the lines, in the box")
    check(pg.evaluate("getComputedStyle(document.querySelector('#codbox')).fontSize") == "16px", "16px in the box: no zoom on iOS")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-suggest.png"))
    pg.tap("#codsend")
    check(pg.locator("#codbox").is_visible() and len(said(ctl["said"])) == before, "nothing changed, nothing sent")
    pg.fill("#codbox", "  const line20 = 'XX';")
    ctl["mode"].write_text("fail")
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('Not sent')", timeout=8000)
    ctl["mode"].write_text("ok")
    pg.tap("#codstrip")
    check(pg.input_value("#codbox") == "  const line20 = 'XX';", "Retry gives the lines back, their indent kept")
    pg.tap("#codsend")
    pg.wait_for_function("document.querySelector('#codstrip').textContent.startsWith('With')", timeout=8000)
    m = said(ctl["said"])[-1]["text"]
    check(m.startswith("> app.js:20") and "\n\nA suggested change: make these lines read as below, by the usual rules.\n```suggestion\n  const line20 = 'XX';\n```" in m, f"the say: {m[-120:]!r}")
    pg.evaluate("codTab('changes')")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()

    print("a suggestion over a hunk")
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof openCode === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"openCode({NAME!r})")
    pg.wait_for_selector(".codrow")
    pg.locator(".codrow", has_text="app.js").first.tap()
    pg.wait_for_selector(".codl.coda")
    pg.evaluate("{const r = cod.view.rows, h = r.findIndex((x, i) => i > 3 && x.k === 'h'); cod.sel = {a: h - 1, b: h + 1}; codSelPaint(); codChrome();}")
    pg.tap("#codsugb")
    check(pg.locator("#codbox").count() == 0, "a range over a hunk's header is refused: it spans lines not shown")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()

    print("the pair hold")
    pairs = [x for x in said_all(ctl["said"]) if x.get("op") == "queue-pair"]
    check(len(pairs) >= 2 and pairs[0]["name"] == NAME, f"each send renews the hold: {len(pairs)}")
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof openQueue === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate("openQueue()")
    pg.wait_for_selector("[data-qunpair]")
    check("Held for pairing until" in pg.inner_text("#qtl"), "Queue says why the line is not moving")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-hold.png"))
    check(":" in pg.inner_text("#qtl") and " PM" not in pg.inner_text("#qtl") and " AM" not in pg.inner_text("#qtl"), "the page's own clock")
    pg.tap("[data-qunpair]")
    check("ending" in pg.inner_text("[data-qunpair]") and pg.locator("[data-qunpair]").is_disabled(), "End hold shows at once")
    pg.wait_for_function("!document.querySelector('[data-qunpair]')", timeout=8000)
    check(said_all(ctl["said"])[-1] == {"name": NAME, "op": "queue-unpair"}, "End hold: the route")
    pg.evaluate("queueUnpairSaid()")
    pg.wait_for_timeout(100)
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()

    print("a suggested change, a desk's")
    ctx, pg = page_for(b, srv, phone=False)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof openCode === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"openCode({NAME!r}, {{step: 'file', f: 'app.js', l: 20}})")
    pg.wait_for_selector(".codl.on")
    pg.locator("#dlgh").focus()
    pg.keyboard.press("s")
    check(pg.locator("#codbox").is_visible() and pg.input_value("#codbox").startswith("const line20"), "the key s: the sheet, a desk's too")
    if shots:
        pg.screenshot(path=str(shots / "code-desk-suggest.png"))
    pg.keyboard.press("Escape")
    check(pg.locator("#codbox").count() == 0, "Escape lets it go")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()

    print("a suggested change, theirs")
    fence = "A smaller way:\n\n````suggestion app.js:20-21\nconst line20 = '<b>x</b>';\n```\nmore\n````\n\nAnd then the rest."
    ctl["events"].write_text(json.dumps([{"r": "them", "t": fence, "k": "s:1", "at": 1793900000}]))
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof engThread === 'function' && typeof chatsOpen === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"chatsOpen(engThread({NAME!r}, {TITLE!r}).id)")
    pg.wait_for_selector(".codsugc")
    check(pg.inner_text(".codsugt") == "const line20 = '<b>x</b>';\n```\nmore" and pg.locator(".codsugt b").count() == 0, "their lines drawn inert")
    check(pg.inner_text(".codsugh a.codref") == "app.js:20-21", "the card's reference is a link")
    check("And then the rest." in pg.inner_text(".chlog"), "the words after the fence kept")
    h = pg.evaluate("[...document.querySelectorAll('.codsugc .pill')].map(b => b.offsetHeight)")
    check(len(h) == 2 and min(h) >= 44, f"Approve and Not this 44px: {h}")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-theirs.png"))
    pg.tap(".codsugc [data-sugact=no]")
    check(pg.evaluate("chatEl('box').value") == "Not your suggestion for app.js:20-21: ", "Not this: the box, sending nothing")
    check("turned down" in pg.inner_text(".codsugc .codacts") and pg.locator(".codsugc [data-sugact]").count() == 0, "Not this: the card says so, its buttons gone")
    pg.evaluate("chatEl('box').value = ''; document.querySelector('.codsugc .codacts').innerHTML = `<button type=button class='pill go' data-sugact=ok>Approve</button>`")
    ctl["mode"].write_text("fail")
    pg.tap(".codsugc [data-sugact=ok]")
    check("sending" in pg.inner_text(".codsugc .codacts"), "the tap shows at once")
    pg.wait_for_selector(".codsugc .chmark.fail", timeout=8000)
    check(pg.locator(".codsugc [data-sugact=ok]").count() == 1, "a failure gives Approve back")
    ctl["mode"].write_text("ok")
    pg.evaluate("codSugOrder('ok')")
    pg.wait_for_function("document.querySelector('.codsugc').textContent.includes('approved')", timeout=8000)
    check(said(ctl["said"])[-1]["text"] == "Approved: apply your suggestion for app.js:20-21.", "Approve is a say")
    check(pg.locator(".codsugc [data-sugact]").count() == 0, "approved: no more buttons")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()
    # a cold load reads it off the thread, and only for a message after the card
    ctl["events"].write_text(json.dumps([{"r": "them", "t": fence, "k": "s:1", "at": 1793900000},
                                         {"r": "me", "t": "Approved: apply your suggestion for app.js:20-21.", "k": "u:1", "at": 1793900001},
                                         {"r": "them", "t": fence, "k": "s:2", "at": 1793900002}]))
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof engThread === 'function' && typeof chatsOpen === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"chatsOpen(engThread({NAME!r}, {TITLE!r}).id)")
    pg.wait_for_function("document.querySelectorAll('.codsugc').length === 2")
    check("approved" in pg.locator(".codsugc").nth(0).inner_text(), "cold: the first approved")
    check(pg.locator(".codsugc").nth(1).locator("[data-sugact=ok]").count() == 1, "cold: the same lines suggested again are open")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()
    ctl["events"].unlink()


def run_links(b, srv, ctl, shots):
    print("an answer pointing at the code")
    ctl["events"].write_text(json.dumps([{"r": "them", "t": "The change is in `app.js:20` and big.c:3000-3001, not 10:30.", "k": "s:1", "at": 1793900000}]))
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof engThread === 'function' && typeof chatsOpen === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate(f"chatsOpen(engThread({NAME!r}, {TITLE!r}).id)")
    pg.wait_for_selector(".chlog a.codref")
    check(pg.locator(".chlog a.codref").count() == 2, "two links, and no time made one")
    if shots:
        pg.screenshot(path=str(shots / "code-phone-link.png"))
    pg.locator(".chlog a.codref").first.tap()
    pg.wait_for_selector(".codview .codl.on")
    check("f=app.js" in pg.url and "l=20" in pg.url, f"the view at that line: {pg.url}")
    check("20" in pg.inner_text(".codl.on .codg"), "the line lit")
    pg.tap("#codback")
    pg.wait_for_selector(".chlog a.codref")
    # the url follows the thread a moment after it is drawn (saveState)
    pg.wait_for_url("**/chats/**", timeout=5000)
    check(True, "Back: the thread, not the list")
    pg.locator(".chlog a.codref").nth(1).tap()
    pg.wait_for_function("document.querySelectorAll('.codview .codl.on').length === 2")
    check("h=3001" in pg.url, f"a range, in the url: {pg.url}")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()

    print("Number One's thread, and the deck's")
    ctl["events"].write_text(json.dumps([{"r": "them", "t": f"Read {NAME}:app.js:20, and not app.js:21.", "k": "s:1", "at": 1793900000}]))
    ctx, pg = page_for(b, srv)
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/chats")
    pg.wait_for_function("typeof engThread === 'function' && typeof chatsOpen === 'function'")
    pg.wait_for_timeout(500)
    pg.evaluate("chatsOpen(engThread(NO1).id)")
    pg.wait_for_selector(".chlog a.codref")
    check(pg.locator(".chlog a.codref").count() == 1, "Number One's: the long form alone")
    pg.locator(".chlog a.codref").first.tap()
    pg.wait_for_selector(".codview .codl.on")
    check("f=app.js" in pg.url, f"into the engineer it names: {pg.url}")
    pg.tap("#codback")
    pg.wait_for_selector(".chlog a.codref")
    check(pg.evaluate("chat.id === engThread(NO1).id"), "Back: Number One's thread, not the engineer's")
    pg.evaluate(f"chatsOpen(engThread({NAME!r}, {TITLE!r}).id)")
    pg.wait_for_selector(".chlog a.codref")
    pg.evaluate("document.querySelector('#dlg').classList.add('solo'); window.lcarsDeckCode = u => (window.__deck = u, true)")
    pg.locator(".chlog a.codref").first.tap()
    pg.wait_for_function("!!window.__deck")
    check(pg.evaluate("window.__deck").endswith(f"code/{NAME}/file?f=app.js&l=20"), f"the deck's frame: out to the console, at the line: {pg.evaluate('window.__deck')}")
    check(not pg.evaluate("cod.up") and pg.locator(".codview").count() == 0, "the view not opened in the frame")
    pg.evaluate(f"window.__deck = ''; openCode({NAME!r})")
    pg.wait_for_function("!!window.__deck")
    check(pg.evaluate("window.__deck").endswith(f"code/{NAME}"), "the Code button: out too")
    check(not pg.errs, f"no page error: {pg.errs}")
    ctx.close()
    ctl["events"].unlink()


def post_entry(srv, kind, title, content=""):
    c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=10)
    c.request("POST", "/entries", json.dumps({"kind": kind, "title": title, "content": content}),
              {"Authorization": F.auth(F.USER, F.PASS), "Content-Type": "application/json"})
    r = c.getresponse()
    r.read()
    c.close()
    assert r.status in (200, 201), r.status


def run_review(b, srv, ctl, wt, shots):
    print("the review")
    head = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=wt, capture_output=True, text=True).stdout.strip()
    # a commit past what was reviewed, and what is not committed
    keep = (wt / "keep.txt").read_text()
    (wt / "keep.txt").write_text(keep + "after the review\n")
    git("add", "keep.txt", cwd=wt)
    git("commit", "-qm", "after the review", cwd=wt)
    ctx, pg = page_for(b, srv)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    check(pg.locator("#codrev").is_hidden(), "no review, no band")
    post_entry(srv, "no1_review", f"Review of {NAME} at {head}", f"review:: {NAME} {head}")
    post_entry(srv, "task_no1", "Is this the right place?", f"Look at {NAME}:app.js:20 first.")
    pg.reload()
    pg.wait_for_selector(".codrow")
    pg.wait_for_function("cod.rev", timeout=10000)
    band = pg.inner_text("#codrevt")
    check("is reviewing " + head[:7] in band and "1 commit newer" in band, f"the band says it: {band}")
    check(not wide(pg), "no wider than the screen")
    if shots:
        pg.screenshot(path=str(shots / "review-band.png"))
    pg.tap("#codrevb")
    pg.wait_for_selector(".codrow[data-path='app.js']")
    check("at=1" in pg.url and "c=" + head in pg.url, f"the url names the pin: {pg.url}")
    check(pg.inner_text("#codrevb").lower() == "back to the latest", "the band offers the way back")
    rows = pg.evaluate("[...document.querySelectorAll('.codrow[data-path]')].map(r => r.dataset.path)")
    check("keep.txt" not in rows, f"the branch as it was: {rows}")
    pg.evaluate("cod.rev = { ...cod.rev, sha: 'abcdef0', newer: 0 }; codReviewPaint();")
    check(pg.inner_text("#codrevt") == "Reading " + head[:7], "a newer review does not name its hash over these lines")
    pg.evaluate("cod.rev = codReview(); codReviewPaint();")
    pg.tap(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    check(pg.evaluate("cod.view.rows.some(r => r.k === 'a' && r.t.includes('twenty'))"), "its diff at that commit")
    check(pg.evaluate("!cod.view.rows.some(r => r.t.includes('thirty'))"), "without what is not committed")
    if shots:
        pg.screenshot(path=str(shots / "review-pinned.png"))
    pg.reload()
    pg.wait_for_selector(".codl.coda")
    check(pg.inner_text("#codrevb").lower() == "back to the latest", "a reload keeps the pin")
    pg.tap("#codrevb")
    pg.wait_for_selector(".codrow[data-path='keep.txt']")
    pg.wait_for_function("!location.search.includes('at=1')", timeout=5000)
    check(pg.locator("#codrevb").inner_text().lower() == "read that", "back to the latest, the url with it")
    # the verdict lands in the same row, with no new request of the view's
    pg.evaluate(f"(() => {{ const r = st.all.find(x => x.kind === 'no1_review'); r.title += ': changes'; refresh(); }})()")
    check("reviewed " + head[:7] in pg.inner_text("#codrevt") and "changes" in pg.inner_text("#codrevt"), "a verdict lands in the band")
    pg.evaluate("(() => { const r = st.all.find(x => x.kind === 'no1_review'); r.title = r.title.replace(/at \\w+/, 'at 0000000'); refresh(); })()")
    check(pg.locator("#codrev").is_hidden(), "a hash no longer on the branch: no band")
    pg.evaluate("VCMDS.find(c => c.say === 'show the review').fn()")
    check(True, "the order with none open is said, not an error")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")

    print("a question pointing at the code")
    pg.evaluate("closeOv(); openQuestions()")
    pg.wait_for_selector("#oqrows [data-cref]")
    check(pg.inner_text("#oqrows [data-cref]") == f"{NAME}:app.js:20", "the long form is a link")
    pg.tap("#oqrows [data-cref]")
    pg.wait_for_selector(".codl.on")
    check(pg.evaluate("cod.name") == NAME and pg.evaluate("cod.path") == "app.js" and "l=20" in pg.url, f"into their code, at the line: {pg.url}")
    pg.tap("#codback")
    pg.wait_for_selector("#oqrows [data-cref]")
    check(True, "Back is the questions")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")
    ctx.close()


def edit(path, old, new):
    t = path.read_text()
    assert old in t, old
    path.write_text(t.replace(old, new, 1))


def chip(ctl, rel):
    """The poll's next events: an Edit of `rel`, as tool_line words it."""
    p = pathlib.Path(str(ctl["events"]) + ".more")
    p.write_text(json.dumps([{"r": "tool", "t": "Edit: " + rel, "n": "Edit", "a": rel.split("/")[-1], "p": rel, "k": "s:1:0"}]))


def run_follow(b, srv, ctl, wt, shots):
    print("follow")
    ctx, pg = page_for(b, srv)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    fb = pg.locator("#codfollow")
    check(fb.inner_text().lower() == "follow" and fb.get_attribute("aria-pressed") == "false", "Follow is off by default")
    check(not wide(pg), "the head with Follow is no wider than the screen")
    fb.tap()
    check(fb.inner_text().lower() == "following" and fb.get_attribute("aria-pressed") == "true", "a tap lights it in the same frame")
    check(pg.evaluate("localStorage.getItem('lcars.code')") == '{"follow":true}', "the preference alone is kept")
    # a long diff: hunks every 80 lines, so a late one is off the screen
    big = wt / "big.c"
    text = big.read_text()
    for i in range(80, 3400, 80):
        text = text.replace(f"int v{i} = {i};", f"int v{i} = {i} + 1;")
    big.write_text(text)
    chip(ctl, "big.c")
    pg.wait_for_function("cod.path === 'big.c' && cod.view && cod.view.rows && cod.view.rows.length > 100", timeout=15000)
    check(True, "an edit's chip goes to its file")
    check(pg.locator(".codjust").count() == 0, "a file first seen has nothing to compare: nothing lit")
    check(pg.evaluate("$('#dlg').classList.contains('step')"), "on the step, off the list")
    edit(big, "int v3350 = 3350;", "int v3350 = 3350 * 2;")
    pg.wait_for_selector(".codjust", timeout=15000)
    check(pg.evaluate("cod.view.rows.filter(r => r.k === 'h' && r.l).length") == 1, "one hunk landed, the others not")
    check("3350" in pg.evaluate("(() => { const v = cod.view, i = v.rows.findIndex(r => r.k === 'h' && r.l); return v.rows.slice(i, i + 8).map(r => r.t).join(' '); })()"), "the right one")
    pg.wait_for_function("(() => { const r = $('.codjust').getBoundingClientRect(), s = $('#codcode').getBoundingClientRect(); return r.top >= s.top && r.bottom <= s.bottom; })()", timeout=5000)
    check(True, "scrolled to it")
    check(fb.inner_text().lower() == "following", "the view's own scroll does not pause it")
    check(pg.locator(".codl.codnew").count() > 2, "a bar down the hunk")
    if shots:
        pg.screenshot(path=f"{shots}/follow-landed-{pg.viewport_size['width']}.png")
    # a line added at the top moves every number under it, and lands only there
    edit(big, "int v1 = 1;", "int v0 = 0;\nint v1 = 1;")
    pg.wait_for_function("cod.view.rows.some(r => r.k === 'h' && r.l && r.n < 10)", timeout=15000)
    check(pg.evaluate("cod.view.rows.filter(r => r.k === 'h' && r.l).length") == 1, "numbers moving light nothing: only the new hunk")
    # no chip: a sed through Bash is in none, and git still says
    edit(wt / "keep.txt", "kept", "kept still")
    pg.wait_for_function("cod.path === 'keep.txt' && cod.view && cod.view.rows", timeout=15000)
    check(True, "an edit with no chip is found by git")

    print("paused")
    pg.tap(".codl.coda")
    check(fb.inner_text().lower() == "paused" and fb.get_attribute("aria-pressed") == "false", f"a tap on a line pauses it: {fb.inner_text()}")
    edit(wt / "keep.txt", "kept still", "kept still more")
    pg.wait_for_function("/paused, 1 new/i.test($('#codfollow').textContent)", timeout=15000)
    check(pg.evaluate("cod.path") == "keep.txt" and pg.locator("#codfoot").is_visible(), "nothing moves, the selection held")
    pg.tap("#codless")
    pg.evaluate("cod.sel = null; codSelPaint(); codChrome()")
    edit(wt / "keep.txt", "kept still more", "kept still more yet")
    pg.wait_for_function("/paused, 2 new/i.test($('#codfollow').textContent)", timeout=15000)
    check(pg.evaluate("cod.view.rows.some(r => r.t === 'kept still')"), "the file on screen is not read again while paused")
    edit(wt / "app.js", "const line5 = 5;", "const line5 = 'five';")
    pg.wait_for_function("/paused, 3 new/i.test($('#codfollow').textContent)", timeout=15000)
    check(pg.evaluate("cod.path") == "keep.txt", "another file counted, not gone to")
    if shots:
        pg.screenshot(path=f"{shots}/follow-paused-{pg.viewport_size['width']}.png")
    fb.tap()
    check(fb.inner_text().lower() == "following", "a tap on Paused follows again")
    pg.wait_for_function("cod.path === 'app.js' && cod.view && cod.view.rows", timeout=5000)
    check(pg.locator("#codfoot").is_hidden(), "at the latest, the selection let go")
    pg.evaluate("$('#codcode').dispatchEvent(new WheelEvent('wheel', { deltaY: 40, bubbles: true }))")
    check(fb.inner_text().lower() == "paused", "the wheel pauses it")
    fb.tap()
    check(fb.inner_text().lower() == "following" and pg.evaluate("cod.path") == "app.js", "nothing new: on from where it is")
    # the thread on a phone is not left for an edit
    pg.evaluate("codTalk(true)")
    edit(wt / "keep.txt", "kept still more yet", "kept for good")
    chip(ctl, "keep.txt")
    pg.wait_for_function("cod.ch.files.some(r => r.path === 'keep.txt' && r.add === 1) && cod.ch.rev === cod.t.eng.st.git.rev", timeout=15000)
    pg.wait_for_timeout(300)
    check(pg.evaluate("cod.talk && cod.path === 'app.js'"), "reading the thread, the view stays put")
    edit(wt / "app.js", "const line5 = 'five';", "const line5 = 'cinco';")
    pg.wait_for_function("cod.view && cod.view.rows && cod.view.rows.some(r => r.t.includes('cinco'))", timeout=15000)
    check(pg.evaluate("cod.talk"), "the file under the thread read again, the thread stays up")
    pg.evaluate("codTalk(false)")
    pg.tap("#codback")
    check(pg.locator("#codfollow").inner_text().lower() == "paused", "Back pauses it")
    edit(wt / "app.js", "const line5 = 'cinco';", "const line5 = 'cinq';")
    pg.wait_for_function("/paused, 1 new/i.test($('#codfollow').textContent)", timeout=15000)
    check(pg.locator(".codrow").count() > 0 and pg.evaluate("cod.path") == "", "the list is kept")
    pg.tap("#codfollow")
    pg.wait_for_function("cod.path === 'app.js' && cod.view && cod.view.rows && cod.view.rows.some(r => r.l)", timeout=5000)
    check(True, "and the jump lights what landed in the pause")
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/code/{NAME}/file?f=app.js&l=12")
    pg.wait_for_selector(".codl.on, .codl")
    check(pg.locator("#codfollow").inner_text().lower() == "paused", "a link to a line starts paused, Follow kept on")
    pg.goto(f"http://127.0.0.1:{srv.port}/ui/code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.reload()
    pg.wait_for_selector(".codview")
    check(pg.locator("#codfollow").inner_text().lower() == "following", "the preference outlives a reload")
    pg.tap("#codfollow")
    check(pg.locator("#codfollow").inner_text().lower() == "follow", "a tap turns it off")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")
    ctx.close()

    ctx, pg = page_for(b, srv, width=320, height=640)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    pg.evaluate("codFollow(true); codFollowPause(); cod.fol.n = 128; codChrome();")
    check(not wide(pg), "Paused with three figures fits a 320px head")
    check(pg.evaluate("$('#dlgh').getBoundingClientRect().width") > 60, "and leaves the name room")
    if shots:
        pg.screenshot(path=f"{shots}/follow-paused-320.png")
    pg.evaluate("codFollow(false)")
    ctx.close()

    ctx, pg = page_for(b, srv, phone=False)
    goto(pg, srv, f"code/{NAME}")
    pg.wait_for_selector(".codrow")
    fb = pg.locator("#codfollow")
    check(fb.is_visible() and fb.bounding_box()["height"] >= 44, "Follow in the desk's head, 44px")
    pg.keyboard.press("f")
    check(fb.inner_text().lower() == "following", "f turns it on")
    pg.click(".codrow[data-path='app.js']")
    pg.wait_for_selector(".codl.coda")
    pg.keyboard.press("f")
    check(fb.inner_text().lower() == "following", "a click on a row paused it, f back on")
    edit(wt / "app.js", "const line25 = 25;", "const line25 = 'twenty-five';")
    pg.wait_for_selector(".codjust", timeout=15000)
    check(True, "a hunk lands on the desk's diff")
    if shots:
        pg.screenshot(path=f"{shots}/follow-landed-1280.png")
    pg.keyboard.press("]")
    check(fb.inner_text().lower() == "paused", "a key of the view pauses it")
    pg.evaluate("VCMDS.find(c => c.say === 'follow along').fn()")
    check(fb.inner_text().lower() == "following", "\"follow along\" from a pause")
    pg.evaluate("VCMDS.find(c => c.say === 'next file').fn()")
    check(fb.inner_text().lower() == "paused", "an order is a move too")
    pg.evaluate("VCMDS.find(c => c.say === 'stop following').fn()")
    check(fb.inner_text().lower() == "follow", "\"stop following\" turns it off")
    pg.evaluate("closeOv()")
    check(pg.evaluate("!cod.fol.on && !cod.fol.seen.size"), "closing lets go of it")
    check(not pg.errs, f"no page error: {pg.errs[:2]}")
    ctx.close()


def main():
    shots = None
    if "--shots" in sys.argv:
        shots = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1])
        shots.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("code_ui: playwright is not installed")
    tmp = pathlib.Path(killclean.mkdtemp("lcars-code-ui-"))
    try:
        binary = os.environ.get("LCARS_TEST_BIN")
        if not binary:
            binary = str(tmp / "lcars")
            F.build(binary)
        d = tmp / "srv"
        (d / "home").mkdir(parents=True)
        (d / "media" / "media").mkdir(parents=True)
        live, root, state, wt = scratch_repo(tmp / "repo")
        ctl = {"said": str(d / "said.jsonl"), "mode": d / "mode", "events": d / "events.json",
               "transcript": d / "home" / ".claude" / "projects" / "x" / ("0" * 36 + ".jsonl")}
        ctl["mode"].write_text("ok")
        script = d / "engineer.py"
        script.write_text(STAND_IN % {"real": str(REPO / "scripts" / "engineer.py"), "said": ctl["said"], "mode": str(ctl["mode"]),
                                      "live": str(live), "root": str(root), "state": str(state), "name": NAME, "title": TITLE,
                                      "events": str(d / "events.json")})
        env = {"HOME": str(d / "home"), "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "LCARS_EMBED": "0",
               "LCARS_CHAT": "0", "LCARS_ENGINEER": "1", "LCARS_ENGINEER_KEY": KEY, "LCARS_ENGINEER_SCRIPT": str(script),
               "LCARS_PYTHON": sys.executable, "LCARS_UI_DIR": str(UI), "LCARS_MEDIA_ROOT": str(d / "media"),
               "LCARS_MEDIA_CACHE": str(d / "cache")}
        srv = F.Server(binary, d, env)
        try:
            with sync_playwright() as pw:
                b = pw.chromium.launch()
                try:
                    run_phone(b, srv, ctl, wt, shots)
                    run_desk(b, srv, ctl, shots)
                    run_commits(b, srv, shots)
                    run_tour(b, srv, ctl, shots)
                    run_links(b, srv, ctl, shots)
                    run_suggest(b, srv, ctl, shots)
                    run_follow(b, srv, ctl, wt, shots)
                    run_review(b, srv, ctl, wt, shots)
                finally:
                    b.close()
        finally:
            srv.stop()
    finally:
        if not fails:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{checks[0] - len(fails)}/{checks[0]} checks passed")
    if fails:
        print("kept for a look:", tmp)
        sys.exit(1)


if __name__ == "__main__":
    main()
