#!/usr/bin/env python3
"""The chat redesign's evidence (docs/features/chat-redesign): the same
pictures and the same two films, before and after, from a made-up journal.

    python3 test/chatshots.py OUT_DIR [--no-film] [--only NAME,...] [--list] [--rooms] [--media] [--crew] [--ui DIR]
    LCARS_TEST_BIN=<binary> skips the build of the scratch server.

A heavy run (Chromium, two films): through the job line. Its rig is
qa_chat.py's: a scratch server with an empty journal, the chats seeded into
localStorage, /engineer* and /chat answered in the browser (Fake), nothing
said to a real engineer, nothing read from lcars.db. The pictures are
OUT_DIR/<name>-<phone|desk|wide|split>.png (wide: a desk at 1440); the films phone.webm and desk.webm
(and .mp4 beside them when ffmpeg is there). The walk is fixed, so the after
set is taken by running this again on the changed page.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import killclean  # noqa: E402
import offline as rig  # noqa: E402
import qa_chat as qa  # noqa: E402

MS, NOW = qa.MS, qa.NOW
PHONE = dict(viewport={"width": 393, "height": 852}, is_mobile=True, has_touch=True, device_scale_factor=2,
             user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
                        "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
DESK = dict(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
WIDE = dict(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
SPLIT = dict(viewport={"width": 669, "height": 867}, is_mobile=True, has_touch=True, device_scale_factor=2,
             user_agent=PHONE["user_agent"])
# a 4x3 picture, drawn as a png by hand (no PIL needed): a blue field, a bar
PNG = None


def png(w=320, h=240):
    import struct
    import zlib
    rows = b""
    for y in range(h):
        row = bytearray(b"\x00")
        for x in range(w):
            row += bytes((255, 153, 0) if 90 < y < 150 and 40 < x < 280 else (40, 70, 140))
        rows += bytes(row)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


MD = ("Three entries matched **the bike** this month:\n\n"
      "- #{a} *Tuesday's ride*, 42 km\n- #{b} the chain, cleaned\n\n"
      "| week | km |\n|---|---|\n| 1 | 42 |\n| 2 | 18 |\n\n"
      "```\nkind: ride  count: 2\n```\nAsk again with a date range for more.")


# three orders waiting for reyes-a1's seat: Number One's, the ship's (long:
# folded) and his own just sent (drawn once with its bubble)
INBOX_JS = """() => {
  const rows = [[1, 'No.1', '[No.1] fix the valve on the rail\\nand test it on the phone', 20],
                [2, 'ship', '[job] the suite finished: 3 failures\\nline 2\\nline 3\\nline 4\\nline 5', 6],
                [3, 'captain', 'check the boiler before the weekend', 0]];
  for (const [n, from, c, ago] of rows) {
    const at = new Date(Date.now() - ago * 60000).toISOString().slice(0, 19).replace('T', ' ');
    const r = { id: 980000 + n, kind: 'crew_inbox', title: 'reyes-a1 ← ' + from + ': ' + c.split('\\n')[0], content: c,
                created_at_utc: at, last_modified_at_utc: at, deleted: 0, done_bool: 0, content_length: c.length };
    st.all.unshift(r); st.byId.set(r.id, r);
  }
  engInboxFollow(); chatDraw();
  const log = document.querySelector('.chth .chlog'); log.scrollTop = log.scrollHeight;
}"""

STACK_JS = """() => {
  for (const [n, c] of [[4, 'and when that is done, look at why the rail jumps on a day with no entries, on the phone and on the desk, before Friday'],
                        [5, 'and the tests']]) {
    const at = new Date(Date.now()).toISOString().slice(0, 19).replace('T', ' ');
    const r = { id: 980000 + n, kind: 'crew_inbox', title: 'reyes-a1 ← captain: ' + c, content: c,
                created_at_utc: at, last_modified_at_utc: at, deleted: 0, done_bool: 0, content_length: c.length };
    st.all.unshift(r); st.byId.set(r.id, r);
  }
  engInboxFollow(); chatDraw();
}"""
STACK_STATES_JS = """() => {
  const ws = chat.eng.waits;
  const wb = chat.eng.wb = new Map(), holder = (eng.seat || {}).holder || '';
  wb.set(ws[0].inbox, { s: 'taking back…', busy: true });
  wb.set(ws[1].inbox, { s: 'delivered already', lm: st.byId.get(ws[1].inbox).last_modified_at_utc, holder });
  chatDraw();
  const l = document.querySelector('.chth .chlog'); l.scrollTop = 0;
  chatJumpPaint(l, l.children.length, l.children.length - 2);
  toast('taken back: your words are in the box', false, { label: 'Undo', fn: () => {} });
}"""

# their plan (chat.md 2.15): a TodoWrite list over the stack, folded or open
PLAN_JS = """(open) => {
  hideToast(); chat.eng.wb.clear();
  engFold(chat.eng, [{ r: 'tool', t: 'TodoWrite', n: 'TodoWrite', plan: [['c', 'Read the rail code'],
    ['c', 'Find why a day with no entries jumps'], ['i', 'Fix the jump on the phone and the desk'],
    ['p', 'Run the behaviour suite'], ['p', 'Write the changelog fragment']] }]);
  engPlanFold(open); chatDraw();
  const l = document.querySelector('.chth .chlog'); l.scrollTop = l.scrollHeight;
}"""


def threads(ids):
    ls = [{"id": "computer-1", "at": MS - 300e3, "unread": 1, "model": "sonnet",
           "msgs": [{"role": "user", "text": "what did I log about the bike this month?"},
                    {"role": "asst", "parts": [{"t": "tool", "name": "Bash", "input": {"command": "lcars-cli list --kind ride"}, "state": "ok", "ms": 820},
                                               {"t": "tool", "name": "Bash", "input": {"command": "lcars-cli search bike"}, "state": "ok", "ms": 1340},
                                               {"t": "text", "s": MD.format(**ids)}],
                     "meta": "sonnet · 4.2s · $0.01"},
                    {"role": "user", "text": "and the week before?"},
                    {"role": "asst", "parts": [{"t": "text", "s": "Nothing logged that week: the last ride before it was #{a}.".format(**ids)}],
                     "meta": "sonnet · 2.1s · $0.01"}]},
          {"id": "computer-err", "at": MS - 7200e3, "model": "sonnet",
           "msgs": [{"role": "user", "text": "summarize last week"},
                    {"role": "asst", "parts": [{"t": "text", "s": "Reading the week"}], "err": "the computer stopped: exit 1 (no answer)"},
                    {"role": "user", "text": "try again", "state": "failed", "why": "offline"}]},
          {"id": "role-crew_ops", "at": MS - 5400e3, "role": {"kind": "crew_ops", "title": "Operations Officer"},
           "msgs": [{"role": "user", "text": "why is the disk filling?"}]}]
    for i in range(4):
        ls.append({"id": f"computer-{10 + i}", "at": MS - (2 + i) * 86400e3,
                   "msgs": [{"role": "user", "text": ["plan the week", "the boiler's service date", "log a run", "what is due"][i]}]})
    return {"seq": 30, "model": "sonnet", "list": ls}


def fake():
    f = qa.Fake()
    att = ("Attached file: /srv/media/media/chat/2026/11/sketch.png (sketch.png, image/png, 12 KB) - Read that path\n"
           "Attached file: /srv/media/media/chat/2026/11/notes.pdf (notes.pdf, application/pdf, 88 KB) - Read that path")
    f.eng = {
        "number-one": {"title": "Number One", "status": "blocked", "task": "watching the seat", "session": "s-no1", "past": [],
                       "poll": {"status": "blocked", "ask": qa_ask()}},
        "reyes-a1": {"title": "Lt. Reyes", "status": "idle", "task": "fix the rail", "session": "s-r", "past": []},
        "mendez-b2": {"title": "Lt. Mendez", "status": "working", "task": "the reports page", "session": "s-m", "past": []},
    }
    f.trans = {
        "s-no1": [{"r": "me", "t": "what is on the seat?"},
                  {"r": "tool", "t": "$ engineer.py jobs"},
                  {"r": "them", "t": "Lt. Mendez holds it; two wait. One question for you below."}],
        "s-r": [{"r": "me", "t": "> the rail jumps when a day has no entries\n\nCan you fix this? Here is what I see:\n" + att},
                {"r": "tool", "t": "Read lcars-ui/index.html"},
                {"r": "tool", "t": "$ make check"},
                {"r": "tool", "t": "Edit lcars-ui/index.html"},
                {"r": "them", "t": "Found it: the rail measured an **empty day** as zero high. The picture shows the jump:"},
                {"r": "img", "img": "k1", "w": 320, "h": 240},
                {"r": "them", "t": "Fixed in `rail.js` - the day keeps its 8px. Tests pass; ready to deploy."}],
        "s-m": [{"r": "me", "t": "make the reports page load faster"},
                {"r": "tool", "t": "$ python3 test/perf.py --profile reports"},
                {"r": "them", "t": "Profiling the cold load now"}],
    }
    return f


def qa_ask(kind="clarify"):
    d = json.loads((pathlib.Path(__file__).parent / "hermes_asks.json").read_text())
    return d["asks"][kind]


class Rig:
    def __init__(self, p, srv, out, film):
        self.p, self.srv, self.out, self.film = p, srv, out, film
        self.browser = p.chromium.launch(headless=True)
        self.ids = {}

    def ctx(self, kw, name=None, empty=False, video=False, nokey=False):
        f = fake()
        if empty:
            f.eng = {}
        extra = {}
        if video:
            vp = kw["viewport"]
            extra = dict(record_video_dir=str(self.out / ("film-" + name)), record_video_size=vp)
            kw = dict(kw, device_scale_factor=1)
        c = self.browser.new_context(service_workers="block", **kw, **extra)
        c.set_default_timeout(15000)
        cfg = {"base": self.srv.base, "user": rig.USER, "pass": rig.PASS}
        th = {"seq": 1, "model": "sonnet", "list": []} if empty else threads(self.ids)
        c.add_init_script("if (!localStorage.getItem('lcars.cfg')) {"
                          f"localStorage.setItem('lcars.cfg', {json.dumps(json.dumps(cfg))});"
                          f"localStorage.setItem('lcars.chats', {json.dumps(json.dumps(th))});"
                          + ("" if empty or nokey else "localStorage.setItem('lcars.deck.engkey', JSON.stringify('k'));") + "}")
        pg = c.new_page()
        pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.route("**/engineer**", f.engineer)
        pg.route(lambda u: "/image?" in u, lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
        pg.route(lambda u: "/media/chat/" in u, lambda r: r.fulfill(status=200, content_type="image/png", body=PNG)
                 if r.request.url.endswith(".png") else r.fulfill(status=200, content_type="application/pdf", body=b"%PDF-1.4"))
        pg.route(lambda u: u.endswith("/features"), qa.Browser.features)
        pg.route("**/chat", f.chat)
        pg.fake = f
        return c, pg

    def boot(self, pg, path="chats"):
        pg.goto(self.srv.base + "/ui/" + path, wait_until="domcontentloaded")
        pg.wait_for_function("typeof st !== 'undefined' && typeof chats !== 'undefined'")
        pg.wait_for_timeout(1200)

    def shot(self, pg, name):
        p = self.out / f"{name}.png"
        pg.screenshot(path=str(p))
        print("  " + p.name, flush=True)

    # ---------------- pictures ----------------
    def pictures(self, size, kw):
        c, pg = self.ctx(kw)
        b = self.boot
        b(pg, "chats")
        self.shot(pg, f"list-{size}")
        pg.evaluate("() => { const r = [...document.querySelectorAll('#chrows .chrow')].pop(); r && r.scrollIntoView({block: 'end'}); }")
        pg.wait_for_timeout(300)
        self.shot(pg, f"list-crew-{size}")
        if size == "split":
            b(pg, "chats/computer-1")
            self.shot(pg, f"thread-{size}")
            c.close()
            return
        b(pg, "chats/computer-1")
        self.shot(pg, f"computer-{size}")
        pg.click(".chth .chtools >> nth=0")
        pg.wait_for_timeout(300)
        self.shot(pg, f"computer-tools-{size}")
        b(pg, "chats/eng-reyes-a1")
        pg.wait_for_timeout(800)
        self.shot(pg, f"engineer-{size}")
        # his message queued for the seat, then orders waiting in their inbox
        # (chat-rebuild.md 5.3, F): Number One's, the ship's and his own
        pg.fake.say_queued = True
        pg.fill(".chth .chbox", "check the boiler before the weekend")
        pg.click(".chth .chsend")
        pg.wait_for_timeout(800)
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTop = l.scrollHeight; }")
        self.shot(pg, f"queued-{size}")
        pg.fake.say_queued = False
        pg.evaluate(INBOX_JS)
        pg.wait_for_timeout(500)
        self.shot(pg, f"inbox-{size}")
        # the stack's states (chat.md 2.14): three of his waiting (one long,
        # the list scrolling), taking back, not taken back with Retry, the
        # toast over it, Latest with it up; on a phone, a short screen too
        pg.evaluate(STACK_JS)
        pg.wait_for_timeout(300)
        self.shot(pg, f"stack-{size}")
        pg.evaluate(STACK_STATES_JS)
        pg.wait_for_timeout(400)
        self.shot(pg, f"stack-states-{size}")
        if size == "phone":
            vp = pg.viewport_size
            pg.set_viewport_size({"width": vp["width"], "height": 520})
            pg.wait_for_timeout(400)
            self.shot(pg, f"stack-short-{size}")
            pg.set_viewport_size(vp)
        pg.evaluate(PLAN_JS, False)
        pg.wait_for_timeout(300)
        self.shot(pg, f"plan-{size}")
        pg.evaluate(PLAN_JS, True)
        pg.wait_for_timeout(300)
        self.shot(pg, f"plan-open-{size}")
        if size == "phone":
            vp = pg.viewport_size
            pg.set_viewport_size({"width": vp["width"], "height": 520})
            pg.wait_for_timeout(400)
            self.shot(pg, f"plan-short-{size}")
            # the Duo's 594x368 with the plan open and the stack up: what the log keeps
            pg.set_viewport_size({"width": 594, "height": 368})
            pg.wait_for_timeout(400)
            self.shot(pg, f"plan-368-{size}")
            print("  the log at 594x368, the plan open and the stack up: %dpx" %
                  pg.evaluate("() => document.querySelector('.chth .chlog').clientHeight"), flush=True)
            pg.set_viewport_size(vp)
        pg.evaluate("() => { engFold(chat.eng, [{ r: 'tool', t: 'TodoWrite', n: 'TodoWrite', plan: [['c', 'done']] }]); engPlanFold(false); }")
        pg.evaluate("() => { chat.eng.wb.clear(); for (const n of [4, 5]) { const r = st.byId.get(980000 + n); r.done_bool = 1; } hideToast(); engInboxFollow(); chatDraw(); }")
        b(pg, "chats/eng-mendez-b2")
        pg.wait_for_timeout(500)
        self.shot(pg, f"engineer-working-{size}")
        b(pg, "chats/eng-number-one")
        pg.wait_for_timeout(800)
        self.shot(pg, f"question-{size}")
        # the composer while a question is up (chat-rebuild.md 5.4, 2): a
        # draft typed, then the question's own words - the card's field on a
        # page that has one, else Other… arming the box (the draft set aside)
        pg.fill(".chth .chbox", "and check the seat after")
        if pg.locator(".chth .chqcard textarea.oqa").count():
            pg.fill(".chth .chqcard textarea.oqa", "a release branch")
        else:
            pg.click(".chth .chqcard .oqc >> nth=-1")
            pg.fill(".chth .chbox", "a release branch")
        pg.wait_for_timeout(300)
        self.shot(pg, f"aside-{size}")
        pg.fake.eng["number-one"]["poll"]["ask"] = qa_ask("approval")
        b(pg, "chats/eng-number-one")
        pg.wait_for_timeout(800)
        self.shot(pg, f"approval-{size}")
        pg.fake.eng["number-one"]["poll"]["ask"] = qa_ask()
        # a toast with the thread up: clear of the composer and the last bubble
        b(pg, "chats/eng-reyes-a1")
        pg.wait_for_timeout(800)
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTop = l.scrollHeight;"
                    " toast('Number One is waiting on your answer', false, { label: 'Answer', fn() {} }); }")
        pg.wait_for_timeout(500)
        self.shot(pg, f"toast-{size}")
        b(pg, "chats/computer-err")
        self.shot(pg, f"error-{size}")
        # the composer with text, then sent: the working state and Stop
        b(pg, "chats/computer-1")
        pg.fake.hold = True
        pg.fill(".chth .chbox", "and how many rides in October? Compare them with September, by week")
        pg.wait_for_timeout(200)
        self.shot(pg, f"composer-{size}")
        pg.click(".chth .chsend")
        pg.wait_for_timeout(700)
        self.shot(pg, f"working-{size}")
        for r, body in pg.fake.held:
            qa.Fake.answer(r, body)
        pg.wait_for_timeout(600)
        if size in ("desk", "wide"):
            # the desk's door (chat-rebuild.md 5.1): the page, then the header's
            # Chats - the chats view, the list beside the thread, nothing floating
            b(pg, "")
            self.shot(pg, f"page-{size}")
            pg.click("#bChat")
            pg.wait_for_timeout(600)
            self.shot(pg, f"chats-door-{size}")
        if pg.errs:
            print("  page errors: " + "; ".join(pg.errs[:3]))
        c.close()
        c, pg = self.ctx(kw, empty=True)
        b(pg, "chats")
        self.shot(pg, f"empty-{size}")
        b(pg, "chats/computer-1")
        self.shot(pg, f"empty-thread-{size}")
        c.close()

    def list_set(self, size, kw):
        """The list alone (chat-rebuild.md 5.5, 6): the list and its crew,
        the + sheet with the key, no key, an empty journal, and a link to a
        thread not on this device."""
        c, pg = self.ctx(kw)
        b = self.boot
        b(pg, "chats")
        self.shot(pg, f"list-{size}")
        pg.evaluate("() => { const r = [...document.querySelectorAll('#chrows .chrow')].pop(); r && r.scrollIntoView({block: 'end'}); }")
        pg.wait_for_timeout(300)
        self.shot(pg, f"list-crew-{size}")
        # every section folded: the headings, their counts and marks
        if pg.evaluate("() => typeof chatFoldSaid === 'function' && (chatFoldSaid('all', false), true)"):
            pg.wait_for_timeout(300)
            self.shot(pg, f"list-folded-{size}")
            pg.evaluate("() => localStorage.removeItem('lcars.chats.folds')")
        b(pg, "chats")
        pg.click("#chnew")
        pg.wait_for_timeout(500)
        self.shot(pg, f"list-plus-{size}")
        pg.click("#chnewsc [data-new=eng]")
        pg.wait_for_timeout(300)
        self.shot(pg, f"list-neweng-{size}")
        pg.click("#lcNo")
        b(pg, "chats/computer-gone")
        pg.wait_for_timeout(500)
        self.shot(pg, f"list-missing-{size}")
        c.close()
        c, pg = self.ctx(kw, nokey=True)
        b(pg, "chats")
        self.shot(pg, f"list-nokey-{size}")
        c.close()
        c, pg = self.ctx(kw, empty=True)
        b(pg, "chats")
        self.shot(pg, f"list-empty-{size}")
        c.close()

    def crew_set(self, size, kw):
        """The Crew view (chat-rebuild.md 5.8, 8b): the view, an engineer's
        thread and its ⋯, and the rollback's sheet. The list and the line
        are made up here, with the branch and the estimate the cards draw;
        the same walk on main's page is the before."""
        c, pg = self.ctx(kw)
        now = NOW
        lst = {"engineers": [
            dict(name="number-one", title="Number One", status="idle", task="watching the seat", active=now - 60, ctx=90000),
            dict(name="mendez-b2", title="Lt. Mendez", status="working", task="the reports page", active=now - 30, ctx=121000,
                 git={"branch": "eng/mendez-b2", "ahead": 2, "last": "Cache the reports list", "base": "main"},
                 eta_min=20, task_started_at=now - 12 * 60, remote_name="Lt. Mendez · the reports page", pinned=now - 3600),
            dict(name="reyes-a1", title="Lt. Reyes", status="queued", task="fix the rail", active=now - 900, ctx=167000,
                 git={"branch": "eng/reyes-a1", "ahead": 1, "last": "The rail keeps an empty day", "base": "main"}),
            dict(name="kim-c3", title="Ens. Kim", status="off", task="", active=now - 86400, dismissed=now - 3600)],
            "deploy": {}, "seat": {"holder": "mendez-b2", "queue": ["reyes-a1"], "waiting": []}}
        q = {"live": {"version": "0.433.1"}, "seat": {
                "holder": {"name": "mendez-b2", "title": "Lt. Mendez", "task": "the reports page", "since": now - 12 * 60,
                           "eta_min": 20, "task_started_at": now - 12 * 60},
                "queue": [{"name": "reyes-a1", "title": "Lt. Reyes", "order": "fix the rail", "since": now - 600, "from": "No.1"}],
                "waiting": [], "jobs": {"runs": [], "queue": []}},
             "deploys": [{"name": "yar-d4", "title": "Lt. Yar", "ts": now - 3000, "verb": "deploy", "live": True, "c": False,
                          "versions": [{"v": "0.433.1", "head": "The crew's acts from one table"}]},
                         {"name": "reyes-a1", "title": "Lt. Reyes", "ts": now - 90000, "verb": "deploy",
                          "versions": [{"v": "0.433.0", "head": "The guard before stage 8a"}]}]}
        js = lambda o: (lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(o)))
        pg.route(lambda u: u.split("?")[0].endswith("/engineer"), js(lst))
        pg.route(lambda u: u.split("?")[0].endswith("/engineer/queue"), js(q))
        b = self.boot
        b(pg, "queue")
        pg.wait_for_timeout(800)
        self.shot(pg, f"crew-view-{size}")
        hs = pg.evaluate("() => [...document.querySelectorAll('#qtl .qacts')].map(r => [...r.querySelectorAll('.pill')]"
                         ".map(p => Math.round(p.getBoundingClientRect().height)).join('/'))")
        print(f"  the cards' pills, px tall: {hs}")
        pg.evaluate("() => { const l = document.querySelector('#qtl'); if (l) l.scrollTop = l.scrollHeight; }")
        pg.wait_for_timeout(300)
        self.shot(pg, f"crew-view-end-{size}")
        b(pg, "chats/eng-mendez-b2")
        pg.wait_for_timeout(800)
        self.shot(pg, f"crew-thread-{size}")
        pg.click(".chth .chmore")
        pg.wait_for_timeout(400)
        self.shot(pg, f"crew-more-{size}")
        b(pg, "chats/eng-mendez-b2")
        pg.wait_for_timeout(800)
        pg.evaluate("() => crewAct('rollback')")
        pg.wait_for_timeout(1200)
        self.shot(pg, f"crew-rollback-{size}")
        if pg.errs:
            print("  page errors: " + "; ".join(pg.errs[:3]))
        c.close()

    def rooms_set(self, size, kw):
        """The rooms (chat-rebuild.md 5.6, point 4), in the chats since 6b: the
        list with a project room and a crew room unread (its Rooms section),
        a project room (three senders, an addressed message, waiting,
        cancelled and misaddressed marks, a folded report and its More, the
        conversation link) with its To chip, the To sheet, the ⋯ sheet, a
        failed send with Retry, the + sheet and New room, Closed and Archived
        open, a crew room, the deck's talk sheet's room (solo, the phone),
        and the computer's thread beside them. Before 6a the Rooms page's
        (#rm* ids); the selectors below take either."""
        c, pg = self.ctx(kw)
        # no question of Number One's up: its toast would cover the rooms
        pg.fake.eng["number-one"].update(status="idle", poll={})
        c.add_init_script(f"localStorage.setItem('lcars.rooms.seen', {json.dumps(json.dumps(self.rooms_seen))});")
        b = self.boot
        new = "() => typeof rmOn === 'function'"
        log = "(document.querySelector('#rmlog') || document.querySelector('.chth .chlog'))"
        sel = lambda old, now: old if not pg.evaluate(new) else now
        b(pg, "rooms")
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const d = document.querySelector('#chrows details[data-fold=rmcrew]'); if (d) d.open = true;"
                    " const h = document.querySelector('#chrows [data-sec=rooms]'); h && h.scrollIntoView({block: 'start'}); }")
        pg.wait_for_timeout(300)
        self.shot(pg, f"rooms-list-{size}")
        b(pg, "rooms/deck")
        pg.wait_for_timeout(800)
        pg.evaluate(f"() => {{ const l = {log}; l.scrollTop = 0; }}")
        pg.wait_for_timeout(200)
        self.shot(pg, f"rooms-room-top-{size}")
        pg.evaluate(f"() => {{ const l = {log}; l.scrollTop = l.scrollHeight; }}")
        pg.wait_for_timeout(200)
        self.shot(pg, f"rooms-room-end-{size}")
        pg.evaluate(f"() => {log}.querySelector('[data-rmfold]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate(f"() => {{ const m = {log}.querySelector('[data-rmfold]'); m && m.scrollIntoView({{block: 'end'}}); }}")
        pg.wait_for_timeout(200)
        self.shot(pg, f"rooms-more-{size}")
        pg.click(sel("#rmto", ".chth .chtochip"))
        pg.wait_for_timeout(300)
        self.shot(pg, f"rooms-to-{size}")
        pg.click(sel("#rmtopick [data-rmto=no1]", ".chth .chsheet [data-rmto=no1]"))
        pg.wait_for_timeout(200)
        pg.click(sel("#rmmore", ".chth .chmore"))
        pg.wait_for_timeout(300)
        self.shot(pg, f"rooms-sheet-{size}")
        if pg.evaluate(new):
            # Rename's question (rooms polish 3: in the thread's sheet, the room under it)
            pg.click(".chth .chsheet [data-act=rename]")
            pg.wait_for_timeout(300)
            self.shot(pg, f"rooms-rename-{size}")
            pg.click("#lcNo")
            pg.wait_for_timeout(300)
            if pg.evaluate("() => !!document.querySelector('.chth .chscrim:not([hidden])')"):
                pg.keyboard.press("Escape")
        else:
            pg.click("#rmmore")
        pg.wait_for_timeout(200)
        # a send refused: its bubble, the words given back, Retry
        pg.route("**/engineer/*/say", lambda r: r.fulfill(status=500, content_type="application/json",
                                                         body=json.dumps({"error": "the seat is stopped"})))
        pg.fill(sel("#rmbox", ".chth .chbox"), "Can the lift wait a week?")
        pg.click(sel("#rmsend", ".chth .chsend"))
        pg.wait_for_timeout(800)
        pg.evaluate(f"() => {{ const l = {log}; l.scrollTop = l.scrollHeight; }}")
        pg.wait_for_timeout(200)
        self.shot(pg, f"rooms-failed-{size}")
        pg.unroute("**/engineer/*/say")
        b(pg, "rooms")
        pg.wait_for_timeout(500)
        if pg.evaluate(new):
            pg.click("#chnew")
            pg.wait_for_timeout(300)
            self.shot(pg, f"rooms-plus-{size}")
            pg.click("#chnewsc [data-new=room]")
        else:
            pg.click("#rmplus")
        pg.wait_for_timeout(300)
        self.shot(pg, f"rooms-new-{size}")
        if pg.evaluate(new):
            pg.click("#lcNo")
            pg.wait_for_timeout(300)
        else:
            pg.click("[data-rmnewno]")
        pg.evaluate("() => { for (const d of document.querySelectorAll('#rmlist details, #chrows details[data-fold=rmcrew], #chrows details[data-fold=rmclosed], "
                    "#chrows details[data-fold=rmarch]')) d.open = true; }")
        pg.wait_for_timeout(300)
        pg.evaluate("() => { const d = [...document.querySelectorAll('#rmlist details, #chrows details[data-fold=rmarch]')].pop(); d && d.scrollIntoView({block: 'end'}); }")
        pg.wait_for_timeout(200)
        self.shot(pg, f"rooms-folds-{size}")
        b(pg, "rooms/reyes-a1")
        pg.wait_for_timeout(800)
        self.shot(pg, f"rooms-crew-{size}")
        b(pg, "chats/computer-1")
        self.shot(pg, f"rooms-neighbour-computer-{size}")
        if size == "phone":
            # the deck's talk sheet: a solo thread, its ⋯ Rooms (chatSolo)
            pg.evaluate("() => { document.querySelector('#dlg').classList.add('solo'); CHAT_MORE.rooms.do(chat); }")
            pg.wait_for_timeout(600)
            pg.evaluate("() => typeof rmOn === 'function' ? openRooms('deck') : rmShow('deck')")
            pg.wait_for_timeout(600)
            self.shot(pg, f"rooms-solo-{size}")
        if pg.errs:
            print("  page errors: " + "; ".join(pg.errs[:3]))
        c.close()

    # the end held while pictures load (chat-rebuild.md 5.7, 2, TU-6): a
    # thread whose last three turns are his files, an engineer's picture and
    # his picture again, opened cold; the newest message's bottom against the
    # log's, every frame for 3 s, from the first frame the log is drawn
    # the brief's measure: at the first frame the thread is drawn, and in the
    # frame after each picture's load (not every frame: a toast arriving
    # lifts the log's end on purpose, which is not a picture's doing)
    HOLD_JS = """() => new Promise(done => {
      const offs = [], t0 = performance.now();
      let loads = 0, first = false;
      const off = () => {
        const log = document.querySelector('.chth .chlog'), last = log && log.lastElementChild;
        return last && last.classList.contains('chm') ? Math.round(log.getBoundingClientRect().bottom - last.getBoundingClientRect().bottom) : null;
      };
      document.addEventListener('load', ev => {
        if (ev.target.tagName !== 'IMG') return;
        loads++;
        requestAnimationFrame(() => { const o = off(); if (o !== null) offs.push(o); });
      }, true);
      const tick = () => {
        if (!first) { const o = off(); if (o !== null) { offs.push(o); first = true; } }
        if (performance.now() - t0 < 3000) requestAnimationFrame(tick); else done({ offs, loads });
      };
      chatsOpen('eng-reyes-a1');
      requestAnimationFrame(tick);
    })"""

    def media_set(self, size, kw):
        """The pictures and files (chat-rebuild.md 5.7, 5): his message with a
        picture, a document and a quote, an engineer's picture, the lightbox
        from each, Escape back; and the rig line, printed and returned."""
        c, pg = self.ctx(kw)
        png2 = ("Attached file: /srv/media/media/chat/2026/11/wide.png (wide.png, image/png, 9 KB) - Read that path")
        pg.fake.trans["s-r"] += [
            {"r": "me", "t": "> Tests pass; ready to deploy.\n\nAnd this one, from the phone?\n"
                             "Attached file: /srv/media/media/chat/2026/11/sketch.png (sketch.png, image/png, 12 KB) - Read that path\n"
                             "Attached file: /srv/media/media/chat/2026/11/notes.pdf (notes.pdf, application/pdf, 88 KB) - Read that path"},
            {"r": "them", "t": "The same jump, one day later:"},
            {"r": "img", "img": "k2", "w": 320, "h": 240},
            {"r": "me", "t": "and the wide one\n" + png2}]
        # no question of Number One's up: its toast lifts the log's end on
        # purpose, which is not what is measured here
        pg.fake.eng["number-one"].update(status="idle", poll={"status": "idle"})
        self.boot(pg, "chats")
        r = pg.evaluate(self.HOLD_JS)
        offs = r["offs"]
        drift = max(offs) - min(offs) if offs else -1
        line = f"rig line, {size}: the newest message's offset at the first frame and after each of {r['loads']} loads: " \
               f"min {min(offs) if offs else '-'} max {max(offs) if offs else '-'}, drift {drift}px - " + \
               ("PASS (at most 4px)" if 0 <= drift <= 4 else "FAIL (over 4px)")
        print("  " + line, flush=True)
        (self.out / f"rigline-{size}.txt").write_text(line + "\n" + json.dumps(offs) + "\n")
        pg.wait_for_timeout(300)
        self.shot(pg, f"media-thread-{size}")
        # his picture: the lightbox, a step, Escape back with the focus where
        his_ = ".chth .chm.me .chimg"
        pg.locator(his_).last.scroll_into_view_if_needed()
        self.tap(pg, his_ + " >> nth=-1") if kw.get("has_touch") else pg.click(his_ + " >> nth=-1")
        pg.wait_for_timeout(400)
        self.shot(pg, f"media-light-his-{size}")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        foc = pg.evaluate("() => { const a = document.activeElement; return a ? a.tagName + '.' + a.className : '' }")
        print(f"  after Escape the focus is on: {foc}", flush=True)
        # an engineer's picture
        eng_ = ".chth .chm.them .chimg"
        pg.locator(eng_).last.scroll_into_view_if_needed()
        self.tap(pg, eng_ + " >> nth=-1") if kw.get("has_touch") else pg.click(eng_ + " >> nth=-1")
        pg.wait_for_timeout(500)
        self.shot(pg, f"media-light-eng-{size}")
        pg.keyboard.press("Escape")
        # his files and quote, the bubble alone
        pg.evaluate("() => { const b = [...document.querySelectorAll('.chth .chm.me')].slice(-2)[0]; b && b.scrollIntoView({block: 'center'}); }")
        pg.wait_for_timeout(300)
        self.shot(pg, f"media-bubble-{size}")
        if pg.errs:
            print("  page errors: " + "; ".join(pg.errs[:3]))
        c.close()
        return drift

    def rooms_seed(self, srv):
        """The crew's rows on the scratch journal: three project rooms (one
        closed, one archived), a project room's talk, a crew room's."""
        at = lambda mins: time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(NOW - mins * 60))
        put = lambda kind, title, content, done=1, mins=0: srv.json("POST", "/entries", {
            "kind": kind, "title": title, "content": content, "done_bool": done, "created_at_utc": at(mins)})["id"]
        put("crew_room", "Deck redesign", "id:: deck\nby:: captain", 0, 300)
        put("crew_room", "Release notes", "id:: relnotes\nby:: no1", 0, 280)
        put("crew_room", "Old work", "id:: old\nby:: no1", 1, 270)
        put("crew_room", "Lift music", "id:: lift\nby:: captain", 0, 260)
        put("settings", "rooms", json.dumps({"v": 1, "archived": ["lift"]}), 0, 250)
        put("crew_msg", "captain → no1 #relnotes: Draft the notes for Friday", "room:: relnotes\nDraft the notes for Friday", 1, 200)
        put("crew_msg", "kim-x → #old: Closed out", "room:: old\nClosed out", 1, 190)
        put("crew_msg", "mendez-b2 → #lift: Three tracks to pick from", "room:: lift\nThree tracks to pick from", 1, 185)
        long = "\n".join(f"- step {i}: the panel checked" for i in range(1, 19))
        rows = [("captain → no1 #deck: How are the chairs?", "room:: deck\nHow are the chairs?", 1, 180),
                ("no1 → reyes-a1 #deck: [No.1] Fix the chairs", "to:: reyes-a1\n[No.1] Fix the chairs", 0, 170),
                ("reyes-a1 → #deck: Report: done", "room:: deck\nReport: done, the chairs are in.\n" + long, 1, 160),
                ("ship → no1 #deck: [deploy finished] reyes-a1: 0.1.2", "room:: deck\n[deploy finished] reyes-a1: 0.1.2", 1, 150),
                ("mendez-b2 → #deck: Misfiled", "room:: deck\nmisrouted:: room:: deck2\nThe lift's colours, misfiled", 1, 140),
                ("[cancelled] no1 → mendez-b2 #deck: [No.1] Never mind the lift", "to:: mendez-b2\n[No.1] Never mind the lift", 1, 130),
                # his turn with a file and a quote (8c: the thread's one bubble in a room too)
                ("captain → reyes-a1 #deck: And the table?", "to:: reyes-a1\n> The table too\n\nAnd the table?\n"
                 "Attached file: /srv/media/media/chat/2026/11/notes.pdf (notes.pdf, application/pdf, 88 KB) - Read that path", 1, 120),
                ("reyes-a1 → #deck: The table too", "room:: deck\nThe table too: done.", 1, 110)]
        for t, cont, done, mins in rows:
            last = put("crew_msg", t, cont, done, mins)
        self.rooms_seen = {"deck": last - 1}
        one = put("crew_msg", "captain → reyes-a1 #reyes-a1: One to one: the rail", "room:: reyes-a1\nOne to one: the rail", 1, 100)
        put("crew_msg", "reyes-a1 → #reyes-a1: On it", "room:: reyes-a1\nOn it", 1, 95)
        # and a crew room's news unseen (6b: on the Crew rooms fold)
        self.rooms_seen["reyes-a1"] = one

    # ---------------- films ----------------
    def tap(self, pg, sel):
        loc = pg.locator(sel).first
        loc.scroll_into_view_if_needed()
        bx = loc.bounding_box()
        pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        pg.wait_for_timeout(1400)

    def slow_type(self, pg, sel, text):
        pg.focus(sel)
        pg.keyboard.type(text, delay=70)
        pg.wait_for_timeout(700)

    def film_phone(self):
        c, pg = self.ctx(PHONE, "phone", video=True)
        self.boot(pg, "chats")
        pg.wait_for_timeout(2500)
        pg.mouse.wheel(0, 400)
        pg.evaluate("() => { const l = document.querySelector('#chrows'); l && l.scrollBy({top: 300, behavior: 'smooth'}); }")
        pg.wait_for_timeout(1500)
        pg.evaluate("() => { const l = document.querySelector('#chrows'); l && l.scrollTo({top: 0, behavior: 'smooth'}); }")
        pg.wait_for_timeout(1500)
        self.tap(pg, '#chrows .chrow[data-id="computer-1"]')
        pg.wait_for_timeout(1500)
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTo({top: 0, behavior: 'smooth'}); }")
        pg.wait_for_timeout(2000)
        self.tap(pg, ".chth .chtools")
        pg.wait_for_timeout(1000)
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTo({top: l.scrollHeight, behavior: 'smooth'}); }")
        pg.wait_for_timeout(1500)
        pg.fake.hold = True
        self.tap(pg, ".chth .chbox")
        self.slow_type(pg, ".chth .chbox", "and how many rides in October?")
        self.tap(pg, ".chth .chsend")
        pg.wait_for_timeout(3000)
        for r, body in pg.fake.held:
            qa.Fake.answer(r, body)
        pg.fake.held.clear()
        pg.fake.hold = False
        pg.wait_for_timeout(2500)
        pg.go_back()
        pg.wait_for_timeout(1800)
        self.tap(pg, '#chrows .chrow[data-eng="reyes-a1"]')
        pg.wait_for_timeout(2500)
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTo({top: 0, behavior: 'smooth'}); }")
        pg.wait_for_timeout(2500)
        self.tap(pg, ".chth .chtools")
        pg.evaluate("() => { const l = document.querySelector('.chth .chlog'); l.scrollTo({top: l.scrollHeight, behavior: 'smooth'}); }")
        pg.wait_for_timeout(2000)
        self.tap(pg, ".chth .chbox")
        self.slow_type(pg, ".chth .chbox", "Thanks, ship it")
        self.tap(pg, ".chth .chsend")
        pg.wait_for_timeout(2500)
        pg.go_back()
        pg.wait_for_timeout(1800)
        self.tap(pg, '#chrows .chrow[data-eng="number-one"]')
        pg.wait_for_timeout(3000)
        if pg.locator(".chth .chqcard button").count():
            self.tap(pg, ".chth .chqcard button")
            pg.wait_for_timeout(2500)
        pg.go_back()
        pg.wait_for_timeout(1800)
        self.tap(pg, '#chrows .chrow[data-id="computer-err"]')
        pg.wait_for_timeout(3000)
        pg.go_back()
        pg.wait_for_timeout(1500)
        self.finish(c, pg, "phone")

    def film_desk(self):
        c, pg = self.ctx(DESK, "desk", video=True)
        self.boot(pg, "")
        pg.wait_for_timeout(2500)
        pg.click("#bChat")
        pg.wait_for_timeout(2500)
        pg.locator('#chrows .chrow[data-id="computer-1"]').first.click(position={"x": 24, "y": 20})
        pg.wait_for_timeout(2500)
        pg.focus(".chth .chbox")
        pg.keyboard.type("and how many rides in October?", delay=60)
        pg.wait_for_timeout(500)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(3000)
        pg.locator('#chrows .chrow[data-eng="reyes-a1"]').first.click(position={"x": 24, "y": 20})
        pg.wait_for_timeout(3500)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(1500)
        self.finish(c, pg, "desk")

    def finish(self, c, pg, name):
        errs = pg.errs
        vid = pg.video
        c.close()
        src = pathlib.Path(vid.path())
        dst = self.out / f"{name}.webm"
        shutil.move(str(src), dst)
        shutil.rmtree(self.out / ("film-" + name), ignore_errors=True)
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(dst.with_suffix(".mp4"))], check=False)
        print(f"  {dst.name}" + (f"  page errors: {errs[:3]}" if errs else ""), flush=True)


def main():
    global PNG
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--no-film", action="store_true")
    ap.add_argument("--only", default="", help="comma list: phone,desk,wide,split,filmphone,filmdesk")
    ap.add_argument("--list", action="store_true", help="the list's set alone (list-*), at the phone and the desk")
    ap.add_argument("--rooms", action="store_true", help="the Rooms page's set alone (rooms-*), at the phone and the desk")
    ap.add_argument("--crew", action="store_true", help="the Crew view's set alone (crew-*), at the phone and the desk")
    ap.add_argument("--media", action="store_true", help="the pictures' set alone (media-*) and the rig line, at the phone and the desk")
    ap.add_argument("--ui", default="", help="serve /ui/ from this directory (a copy of main's lcars-ui, for the before)")
    o = ap.parse_args()
    out = pathlib.Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    PNG = png()
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-qachat-", dir=os.path.expanduser("~/.cache")))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars-test"
        rig.build(binary)
    os.environ["LCARS_UI_DIR"] = o.ui or str(rig.UI)
    srv = rig.Server(binary, tmp)
    want = lambda n: not o.only or n in o.only.split(",")
    try:
        ids = {}
        for k, t, c in (("a", "Tuesday's ride", "42 km along the river"), ("b", "The chain, cleaned", "degreased and oiled")):
            ids[k] = srv.json("POST", "/entries", {"kind": "ride", "title": t, "content": c})["id"]
        srv.json("POST", "/entries", {"kind": "crew_ops", "title": "Disk at 81%",
                                      "content": "- the **media cache** grew 4 GB this week\n- nothing else moved"})
        with sync_playwright() as p:
            r = Rig(p, srv, out, not o.no_film)
            r.ids = ids
            for size, kw in (("phone", PHONE), ("desk", DESK)) if o.list else ():
                print(f"--- the list, {size}", flush=True)
                r.list_set(size, kw)
            if o.rooms:
                r.rooms_seed(srv)
            for size, kw in (("phone", PHONE), ("desk", DESK)) if o.rooms else ():
                print(f"--- the rooms, {size}", flush=True)
                r.rooms_set(size, kw)
            for size, kw in (("phone", PHONE), ("desk", DESK)) if o.crew else ():
                print(f"--- the Crew view, {size}", flush=True)
                r.crew_set(size, kw)
            for size, kw in (("phone", PHONE), ("desk", DESK)) if o.media else ():
                print(f"--- the pictures and files, {size}", flush=True)
                r.media_set(size, kw)
            for size, kw in () if o.list or o.rooms or o.media or o.crew else (("phone", PHONE), ("desk", DESK), ("wide", WIDE), ("split", SPLIT)):
                if want(size):
                    print(f"--- pictures, {size}", flush=True)
                    r.pictures(size, kw)
            if not o.no_film and not o.list and not o.rooms and not o.media and not o.crew:
                if want("filmphone"):
                    print("--- film, phone", flush=True)
                    r.film_phone()
                if want("filmdesk"):
                    print("--- film, desk", flush=True)
                    r.film_desk()
            r.browser.close()
    finally:
        srv.stop()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"chatshots: done in {time.time() - t0:.0f}s")
