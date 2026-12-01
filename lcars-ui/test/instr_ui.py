#!/usr/bin/env python3
# test/instr_ui.py (~30s, no server): a crew member's standing instructions
# (docs/design/crew-instructions.md) in headless Chromium at a phone and a desk,
# against perf.py's fake API with the journal's writes kept: the spoken "tell the
# counselor to ...", a new entry and an append, a line said twice, a 412, a refused
# write with Retry; typed to the computer; the card at the head of a member's
# thread, its Edit on the entry and on none; "show the counselor's instructions";
# the kind neither a report nor a person. `--shots DIR` keeps the pictures.
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

shots = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

class Fake:
    """The entries it is given, written as the server writes them."""
    def __init__(self, rows):
        self.base, self.rows, self.writes, self.fail, self.moved = perf.serve(rows), {r["id"]: r for r in rows}, [], 0, 0
        self.next = max(self.rows) + 1
    def __call__(self, route):
        rq = route.request
        m = re.search(r"/entries/(\d+)$", rq.url.split("?")[0])
        if rq.method in ("POST", "PATCH", "PUT") and "/entries" in rq.url:
            body = json.loads(rq.post_data or "{}")
            if self.fail:
                self.fail -= 1
                return route.fulfill(status=500, json={"error": "the disk is full", "status": 500})
            self.writes.append((rq.method, body, rq.headers.get("x-lcars-client")))
            if rq.method == "POST":
                nid, self.next = self.next, self.next + 1
                self.rows[nid] = dict(next(iter(self.rows.values())), id=nid, kind=body["kind"], title=body["title"], content=body["content"],
                                      created_at_utc="2026-11-07 10:00:00", last_modified_at_utc="2026-11-07 10:00:00", deleted=0, content_length=len(body["content"]))
                return route.fulfill(status=201, json={"id": nid})
            r = self.rows[int(m.group(1))]
            if self.moved:     # the editor saved in between
                self.moved -= 1
                self.writes.pop()
                r["content"] += "\nFrom the editor"
                r["last_modified_at_utc"] = "2026-11-07 11:00:00"
                return route.fulfill(status=412, json={"error": "changed", "status": 412})
            if "if_modified" in body and body["if_modified"] != r["last_modified_at_utc"]:
                return route.fulfill(status=412, json={"error": "changed", "status": 412})
            r["content"], r["last_modified_at_utc"] = body["content"], "2026-11-07 10:30:00"
            return route.fulfill(json={"ok": True})
        if rq.method == "GET" and m and int(m.group(1)) in self.rows:
            return route.fulfill(json=self.rows[int(m.group(1))])
        return self.base(route)

def extra(top):
    base = {"value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0, "start_date": "", "end_date": "", "classification": 0, "tags": "",
            "created_at_utc": "2026-11-01 05:00:00", "last_modified_at_utc": "2026-11-01 05:00:00"}
    return [dict(base, id=top + 1, kind="crew_counselor", title="The week, from the counselor", content="All quiet.", content_length=10),
            dict(base, id=top + 2, kind="crew_instruction", title="@crew", content="Say the date first", content_length=18)]

SAYS = "w => { const h = vMatch(vWords(w), 0); return h && h.cmd.fn(h.arg); }"
ORDER = "w => { const h = vMatch(vWords(w), 0); return h ? h.cmd.say : ''; }"
ENTRY = "m => { const e = instrEntry(m); return e ? { id: e.id, content: e.content, title: e.title, kind: e.kind } : null; }"
CARD = "() => { const c = [...document.querySelectorAll('.chinst')].find(x => !x.hidden); return c ? c.innerText : ''; }"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("desk", {"width": 1280, "height": 800}, False)):
        rows = perf.journal(200)
        top = max(r["id"] for r in rows)
        rows = rows + extra(top)
        fake = Fake(rows)
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
        ctx.route(perf.BASE + "/**", fake)
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading", timeout=120000)
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        say = lambda w: page.evaluate(SAYS, w)
        entry = lambda m: page.evaluate(ENTRY, m)

        # the order and its neighbours
        ok(page.evaluate(ORDER, "tell the counselor to stop mentioning sleep") == "tell the {*}", f"{size}: \"tell the counselor to ...\" is the order")
        ok(page.evaluate(ORDER, "tell the crew to keep it short") == "tell the {*}", f"{size}: and the crew")
        ok(page.evaluate(ORDER, "tell yeoman to log less") == "tell {*}", f"{size}: and a name alone, by the order the engineers share")
        ok(page.evaluate(ORDER, "tell the architect to paint it") != "tell the {*}", f"{size}: the architect stays the architect's")
        ok(page.evaluate(ORDER, "tell number one to wait") != "tell the {*}", f"{size}: and Number One Number One's")
        ok(page.evaluate(ORDER, "tell the qa to be quiet") != "tell the {*}", f"{size}: a script role is no member")
        ok(page.evaluate(ORDER, "show the counselor's instructions") == "show the {*} instructions", f"{size}: \"show the counselor's instructions\" is the order")

        # none yet: created, with the page's header, and read back
        say("show the counselor's instructions")
        ok("no standing instructions for" in page.evaluate("document.body.innerText"), f"{size}: none yet is said")
        say("tell the counselor to stop mentioning sleep")
        page.wait_for_function("!!instrEntry('counselor')")
        w = fake.writes[-1]
        ok(w[0] == "POST" and w[1] == {"kind": "crew_instruction", "title": "@counselor", "content": "Stop mentioning sleep"} and w[2], f"{size}: a first line makes the entry, from the page  ({w})")
        page.wait_for_function("document.body.innerText.includes('has one standing instruction: Stop mentioning sleep')")
        ok(True, f"{size}: and it is read back")

        # an append; "not to"; the same line twice
        n = len(fake.writes)
        say("tell the counselor not to mention the weather")
        page.wait_for_function("instrLines(instrEntry('counselor')).length === 2")
        e = entry("counselor")
        ok(e["content"] == "Stop mentioning sleep\nDo not mention the weather", f"{size}: the next line is appended  ({e['content']!r})")
        ok(fake.writes[-1][0] == "PATCH" and fake.writes[-1][1].get("if_modified"), f"{size}: by a guarded write")
        n = len(fake.writes)
        say("tell the counselor to stop mentioning sleep")
        page.wait_for_function("document.body.innerText.includes('has 2 standing instructions')")
        ok(len(fake.writes) == n, f"{size}: a line said twice is one order")

        # a write in between
        fake.moved = 1
        say("tell the counselor to keep it short")
        page.wait_for_function("instrLines(instrEntry('counselor')).length === 4")
        ok(entry("counselor")["content"].endswith("From the editor\nKeep it short"), f"{size}: a save in between is kept, and the line goes on it")

        # the card
        page.evaluate("openCrew('counselor')")
        page.wait_for_selector(".chinst:not([hidden]) button")
        # folded, it costs one row and says how much is in it
        head = page.evaluate(CARD)
        ok("4 lines" in head and "1 to the whole crew" in head and "Keep it short" not in head, f"{size}: folded to its counts  ({head!r})")
        tall = page.evaluate("[...document.querySelectorAll('.chinst')].find(x => !x.hidden).getBoundingClientRect().height")
        ok(tall <= 64, f"{size}: one row high  ({tall})")
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.wait_for_timeout(700)
            page.screenshot(path=str(shots / f"card-folded-{vp['width']}.png"))
        tap(".chinst:not([hidden]) [data-instr-fold]")
        page.wait_for_selector(".chinst:not([hidden]) .chinstb:not([hidden])")
        card = page.evaluate(CARD)
        ok("Stop mentioning sleep" in card and "Keep it short" in card, f"{size}: the card shows the entry's lines")
        ok("Say the date first" in card and "TO THE WHOLE CREW" in card.upper(), f"{size}: and the whole crew's")
        ok(not page.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{size}: nothing wider than the screen")
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.wait_for_timeout(700)      # the panel's way in, and the toast's way out
            page.screenshot(path=str(shots / f"card-{vp['width']}.png"))
        if mob:
            hit = page.evaluate("""() => [...document.querySelectorAll('.chinst button')].map(x => { const r = x.getBoundingClientRect(); return [r.width, r.height]; })""")
            ok(all(h >= 44 and w_ >= 44 for w_, h in hit), f"{size}: Edit is 44px each way  ({hit})")

        # refused: on the card, Retry there
        fake.fail = 1
        say("tell the counselor to name the source")
        page.wait_for_selector(".chinst li.bad")
        card = page.evaluate(CARD)
        ok("Name the source" in card and "not saved" in card, f"{size}: a refused line stays on the card, said")
        ok("not saved" not in page.evaluate("document.querySelector('#toast').textContent"), f"{size}: and said once, no toast beside it")
        if shots:
            page.screenshot(path=str(shots / f"card-failed-{vp['width']}.png"))
        tap(".chinst [data-instr-retry]")
        page.wait_for_function("instrLines(instrEntry('counselor')).includes('Name the source')")
        page.wait_for_selector(".chinst li.bad", state="detached")
        ok(True, f"{size}: Retry saves it")

        # typed, to the computer's chat
        page.evaluate("chatsOpen(chatComputer().id)")
        page.wait_for_function("chat && !chat.role")
        page.evaluate("chatSend('computer, tell the crew to keep it short')")
        page.wait_for_function("instrLines(instrEntry('crew')).includes('Keep it short')")
        page.wait_for_function("chat.msgs.some(m => /whole crew has 2 standing/i.test(m.text || ''))")
        ok(not page.evaluate("chat.busy"), f"{size}: typed, it is the order, and no question for the computer")

        # a member with none: the card says how, Edit is a draft of the entry
        page.evaluate("crewRoleChat({ role: 'crew_ops', title: 'Operations Officer' })")
        page.wait_for_selector(".chinst:not([hidden]) [data-instr-fold]")
        ok("none yet" in page.evaluate(CARD), f"{size}: none, said on the fold")
        tap(".chinst:not([hidden]) [data-instr-fold]")
        page.wait_for_function("[...document.querySelectorAll('.chinst')].some(c => !c.hidden && c.innerText.includes('None yet'))")
        if shots:
            page.wait_for_timeout(700)
            page.screenshot(path=str(shots / f"card-empty-{vp['width']}.png"))
        tap(".chinst [data-instr=ops]")
        page.wait_for_function("st.isNew")
        ok(page.evaluate("[$('#e_kind').value, $('#e_head').value]") == ["crew_instruction", "@ops"], f"{size}: Edit with none is a new entry, kind and title set")

        # the kind is no report and no person
        page.evaluate("setClean()")
        ok(not page.evaluate("crewReports().has(INSTR_KIND)"), f"{size}: no row among the reports")
        ok(page.evaluate("crewAuthor({ kind: INSTR_KIND })") is None, f"{size}: and no one to chat with")

        # Edit on an entry, and the order that opens it
        page.evaluate("openCrew('counselor')")
        page.wait_for_selector(".chinst:not([hidden]) [data-instr-fold]")
        tap(".chinst:not([hidden]) [data-instr-fold]")
        page.wait_for_selector(".chinst [data-instr=counselor]")
        tap(".chinst [data-instr=counselor]")
        page.wait_for_function("st.sel && st.sel.kind === INSTR_KIND && !st.read")
        ok(page.evaluate("st.sel.title") == "@counselor", f"{size}: Edit opens the entry in the editor")
        say("show the counselor's instructions")
        page.wait_for_function("document.querySelector('#rd_title').textContent === '@counselor' || st.sel.title === '@counselor'")
        ok(True, f"{size}: the order opens it")
        ok(not errs, f"{size}: no page errors  {errs[:2]}")
        # the states (ui-rules.md): a long line, 320 wide, offline, a neighbour
        snap = lambda n: page.screenshot(path=str(shots / f"{n}.png")) if shots else None
        page.evaluate("setClean(); openCrew('counselor')")
        page.wait_for_selector(".chinst:not([hidden]) [data-instr-fold]")
        say("tell the counselor to " + "name the source of every figure and keep to what the week's own entries say " * 3)
        page.wait_for_function("[...document.querySelectorAll('.chinst li')].some(l => l.textContent.length > 150)")
        ok(page.evaluate("!!document.querySelector('.chinst:not([hidden]) .chinstb:not([hidden])')"), f"{size}: a line said opens the card")
        ok(page.evaluate("getComputedStyle(document.querySelector('.chinst:not([hidden]) .chinstm')).display") == "block", f"{size}: and what the cap hides is said")
        page.wait_for_timeout(5000 if shots else 200)
        snap(f"card-long-{vp['width']}")
        if mob:
            page.set_viewport_size({"width": 320, "height": 640})
            page.wait_for_timeout(400)
            snap("card-320")
            ok(not page.evaluate("document.documentElement.scrollWidth > innerWidth"), "320: nothing wider than the screen")
            page.set_viewport_size(vp)
        ctx.set_offline(True)
        page.evaluate("ob.offline = true; instrRepaint()")
        say("tell the counselor to answer offline")
        page.wait_for_selector(".chinst:not([hidden]) p.off")
        page.wait_for_function("document.querySelector('#toast').textContent.includes('Kept on this device')")
        ok(True, f"{size}: offline, the card and the read-back say the line has not gone")
        page.wait_for_timeout(1000 if shots else 50)
        snap(f"card-offline-{vp['width']}")
        page.evaluate("ob.offline = false")
        ctx.set_offline(False)
        page.evaluate("chatsOpen(chatComputer().id)")
        page.wait_for_timeout(900 if shots else 50)
        snap(f"neighbour-{vp['width']}")
        ctx.close()
    b.close()
print("\ninstr_ui:", "FAIL" if fails else "ok")
sys.exit(1 if fails else 0)
