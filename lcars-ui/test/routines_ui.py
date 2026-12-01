#!/usr/bin/env python3
# test/routines_ui.py (~40s, no server): the routines' console (docs/design/
# routines.md 7 and 9, slice D) in headless Chromium at a phone (390, touch) and
# a desk (1280), against perf.py's fake API with the journal's writes kept:
# the view opened by voice, a routine's row (its when, next run, last result),
# Pause and Run now said in the frame, a refused write red on the row and its
# Retry, a routine's history and Undo on the reminder a run made; the save
# sheet from New routine (the fields, the read-back with the next runs and "no
# model", Approve and save writing the lines and the hash routines.py checks,
# with the page's header); a ```routine draft card in the reader, its Review
# opening the sheet with nothing written, and a "needs a script" draft; the
# judge's read-back with the day's spend (slice E); an append to his entry said by
# number and title, every target named (slice F); Chats' Routines row with no
# routine yet, its tap New routine. Every
# name and address is made up. `--shots DIR` keeps the pictures.
import json, os, pathlib, re, sys
# routines.py's crew_tool would read the box's ~/.env for a zone: a test's own instead
os.environ["LCARS_CREW_TZ"] = "Europe/Helsinki"
os.environ["LCARS_CREW_ENV"] = os.devnull
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import perf
import routines as R
from playwright.sync_api import sync_playwright

shots = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

STAMP = "2026-11-17 06:00:00"
YT = ("Notes of mine: the workshop channel.\nrrule:: FREQ=DAILY;BYHOUR=7;BYMINUTE=30\n"
      "check:: feed https://feeds.example.org/workshop.xml\nif:: new, about: dovetail, mortise\n"
      'do:: remind list: videos, title: "{item.title}", text: "{item.link}", at: 09:00\nwhen:: every day at 07:30\n')
YT += f"approved:: 2026-11-17 08:00 · {R.approval_hash(R.parse(YT))}"
DRAFT = ("Here is the routine I would set up:\n\n```routine\nname:: Shop price\nrrule:: FREQ=DAILY;BYHOUR=8\n"
         "check:: feed https://feeds.example.org/shop.xml\ndo:: remind list: shopping, title: \"{item.title}\"\n```\n\n"
         "And one that needs a script:\n\n```routine\nname:: A page drawn by script\n"
         "needs:: a script reading a price from a page laid out by JavaScript\nrrule:: FREQ=DAILY;BYHOUR=8\n```\n")

class Fake:
    """The entries it is given, written as the server writes them."""
    def __init__(self, rows):
        self.base, self.rows, self.writes, self.fail = perf.serve(rows), {r["id"]: r for r in rows}, [], 0
        self.next = max(self.rows) + 1
    def __call__(self, route):
        rq = route.request
        url = rq.url.split("?")[0]
        m = re.search(r"/entries/(\d+)$", url)
        if url.endswith("/zone"):
            return route.fulfill(json={"zone": "Europe/Helsinki"})
        if rq.method in ("POST", "PATCH", "PUT", "DELETE") and "/entries" in url:
            body = json.loads(rq.post_data or "{}") if rq.method != "DELETE" else {}
            if self.fail:
                self.fail -= 1
                return route.fulfill(status=500, json={"error": "the disk is full", "status": 500})
            self.writes.append((rq.method, url, body, rq.headers.get("x-lcars-client")))
            if rq.method == "POST":
                nid, self.next = self.next, self.next + 1
                self.rows[nid] = dict(next(iter(self.rows.values())), id=nid, kind=body["kind"], title=body["title"], content=body["content"],
                                      created_at_utc="2026-11-18 07:00:00", last_modified_at_utc="2026-11-18 07:00:00", deleted=0,
                                      done_bool=0, value_int=0, classification=0, content_length=len(body["content"]))
                return route.fulfill(status=201, json={"id": nid})
            r = self.rows[int(m.group(1))]
            if rq.method == "DELETE":
                r["deleted"] = 1
                return route.fulfill(json={"ok": True})
            if "if_modified" in body and body["if_modified"] != r["last_modified_at_utc"]:
                return route.fulfill(status=412, json={"error": "changed", "status": 412})
            for k, v in body.items():
                if k != "if_modified":
                    r[k] = v
            r["last_modified_at_utc"] = "2026-11-18 07:%02d:00" % (len(self.writes) % 60)
            return route.fulfill(json={"ok": True})
        if rq.method == "GET" and m and int(m.group(1)) in self.rows:
            return route.fulfill(json=self.rows[int(m.group(1))])
        return self.base(route)

def extra(top):
    base = {"value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0, "start_date": "", "end_date": "", "classification": 0, "tags": "",
            "created_at_utc": STAMP, "last_modified_at_utc": STAMP}
    rid, tid, run, note = top + 1, top + 2, top + 3, top + 4
    rec = json.dumps({"op": "create", "id": tid, "kind": "task_crew_videos", "title": "Half-blind dovetails, the fast way"})
    runtext = (f"routine: #{rid}\nrun: 2026-11-17 07:30 (scheduled)\nseen: yt:1\nnew: 1\nfailures: 0\n\n1 new, 1 acted on\n\n"
               f"did:\n- remind #{tid} task_crew_videos \"Half-blind dovetails, the fast way\"\nnot done:\n- (none)\n\n"
               f"No model: this run spent no tokens.\n\n```crew-changes\n{rec}\n```")
    return [dict(base, id=rid, kind="routine", title="Workshop channel", content=YT, content_length=len(YT)),
            dict(base, id=tid, kind="task_crew_videos", title="Half-blind dovetails, the fast way", content="From the routine.", content_length=17,
                 created_at_utc="2026-11-17 05:30:00", last_modified_at_utc="2026-11-17 05:30:00"),
            dict(base, id=run, kind="crew_routine", title="Workshop channel · 17 Nov", content=runtext, content_length=len(runtext),
                 created_at_utc="2026-11-17 05:30:00", last_modified_at_utc="2026-11-17 05:30:00"),
            dict(base, id=note, kind="personal_log", title="A routine drafted for me", content=DRAFT, content_length=len(DRAFT)),
            dict(base, id=top + 5, kind="personal_log", title="Workshop log", content="Bench notes.", content_length=12)]

SAYS = "w => { const h = vMatch(vWords(w), 0); return h && h.cmd.fn(h.arg); }"
SCRIPTS = json.loads((HERE.parent / "routine-scripts.json").read_text())

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("desk", {"width": 1280, "height": 800}, False)):
        rows = perf.journal(200)
        top = max(r["id"] for r in rows)
        rows = extra(top) + rows
        rid, tid, run, note = top + 1, top + 2, top + 3, top + 4
        fake = Fake(rows)
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob, timezone_id="Europe/Helsinki")
        ctx.route(perf.BASE + "/**", fake)
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading", timeout=120000)
        # the page is a file here, which may not fetch its sibling: the list it would read
        page.evaluate("l => { rt.scripts = l; }", SCRIPTS)
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        say = lambda w: page.evaluate(SAYS, w)
        html = lambda: page.evaluate("() => ($('#rtrows') || {}).textContent || ''")
        # after the dialog's fade-in (.16s) and a toast's time
        shot = lambda name: shots and (page.wait_for_timeout(600), page.screenshot(path=str(shots / f"{name}-{size}.png")))

        # the view, by voice; the row in his words
        say("show the routines")
        page.wait_for_selector("#rtrows .rtrow")
        t = html()
        ok("Workshop channel" in t and "every day at 07:30" in t, f"{size}: the routine's row, its when in words")
        ok("next " in t and "1 new, 1 acted on" in t, f"{size}: its next run and its last result  ({t[:200]!r})")
        ok(page.evaluate("location.hash + location.pathname + location.search").find("routines") >= 0 or
           page.evaluate("st.route && st.route.v") == "routines", f"{size}: the view has its route")
        shot("routines-view")

        # Pause: said in the frame, then written with the page's header
        n = len(fake.writes)
        page.evaluate(f"() => {{ const b = document.querySelector('[data-rtpause=\"{rid}\"]'); b.click(); window.__rtNow = $('#rtrows').textContent; }}")
        ok("pausing…" in page.evaluate("window.__rtNow"), f"{size}: Pause says pausing… in the same frame")
        page.wait_for_function("$('#rtrows').textContent.includes('Resume')")
        w = fake.writes[n]
        ok(w[0] == "PATCH" and w[2].get("done_bool") == 1 and w[2].get("if_modified") and w[3], f"{size}: a guarded PATCH of done_bool from the page  ({w})")
        ok("Paused" in html(), f"{size}: and the row is under Paused")
        # a refused write: red on the row, with Retry
        fake.fail = 1
        tap(f"[data-rtpause='{rid}']")
        page.wait_for_function("$('#rtrows').textContent.includes('not resumed')")
        ok("Retry" in html(), f"{size}: a refused Resume says so on the row, with Retry")
        shot("routines-retry")
        tap(f"[data-rtretry='{rid}']")
        page.wait_for_function("$('#rtrows').textContent.includes('Run now')")
        ok(fake.rows[rid]["done_bool"] == 0, f"{size}: Retry resumes it")
        # Run now
        tap(f"[data-rtrun='{rid}']")
        page.wait_for_function("$('#rtrows').textContent.includes('asked: runs by')")
        ok(fake.rows[rid]["value_int"] > 1700000000, f"{size}: Run now writes the moment asked")
        ok(R.approved(R.parse(fake.rows[rid]["content"]))[0], f"{size}: neither touched what was approved")

        # its history, and Undo on the reminder the run made
        tap(f"[data-rtopen='{rid}']")
        page.wait_for_selector(f"[data-rtundo='{run}']")
        t = html()
        ok("time: " in t, f"{size}: the routine's page reads it back with its next runs")
        shot("routines-history")
        tap(f"[data-rtundo='{run}']")
        page.wait_for_function("$('#rtrows').textContent.includes('undone')")
        ok(any(x[0] == "DELETE" and x[1].endswith(f"/entries/{tid}") for x in fake.writes), f"{size}: Undo deletes the reminder the run made")

        # the sheet: New routine, the fields, the read-back, Approve and save
        tap("#rtback")
        tap("#rtnew")
        page.wait_for_selector("#rtsheet")
        page.fill("#rtLabel", "Shop price under a line")
        page.select_option("#rtCk", "script")
        page.wait_for_selector("#rtSa_url")
        page.fill("#rtSa_url", "https://shop.example.net/item/42")
        page.fill("#rtSa_field", "price")
        page.fill("#rtSa_below", "80")
        page.fill("#rtT0", "{item.title} is {item.value}")
        rb = page.inner_text("#rtRead")
        ok("the script price-watch" in rb and "no model" in rb and "time: " in rb, f"{size}: the read-back: the script, no model, the next runs  ({rb[:160]!r})")
        ok(not page.is_disabled("#rtOk"), f"{size}: a routine the runner can read may be saved  ({page.inner_text('#rtErrs')!r})")
        shot("routines-sheet")
        # the judge asked: its model and the day's spend, as the run entries read now (slice E)
        page.fill("#rtJudge", "a price cut for the holidays")
        rb = page.inner_text("#rtRead")
        ok("the model: haiku" in rb and "today every routine together has spent $0.00 of $0.50" in rb and "slice E" not in rb,
           f"{size}: the judge's read-back says the day's spend  ({rb[rb.find('the model'):][:120]!r})")
        shot("routines-sheet-judge")
        page.fill("#rtJudge", "")
        # slice F: an action that writes to his entry, said by number and title, every target named, the caps
        page.select_option("#rtV0", "append")
        page.wait_for_selector("#rtE0")
        page.fill("#rtE0", str(top + 5))
        page.fill("#rtX0", "- {date}: {item.title} at {item.value}")
        rb = page.inner_text("#rtRead")
        ok(f"writes to your entry #{top + 5} “Workshop log”: adds a quoted block" in rb, f"{size}: the read-back names his entry  ({rb[rb.find('Do'):][:160]!r})")
        ok(f"Writes to your entries: #{top + 5} “Workshop log”." in rb and "count in those caps" in rb,
           f"{size}: every target in one line, with its caps")
        ok(page.inner_text("#rtEw0") == f"writes to your entry #{top + 5} “Workshop log”", f"{size}: the field says the entry as it is typed")
        ok(not page.is_disabled("#rtOk"), f"{size}: an append to his entry may be saved  ({page.inner_text('#rtErrs')!r})")
        shot("routines-sheet-his")
        page.evaluate("() => $('#rtRead').scrollIntoView({block: 'center'})")
        shot("routines-sheet-his-read")
        page.fill("#rtE0", "999999")
        ok(page.is_disabled("#rtOk") and "no such entry" in page.inner_text("#rtErrs"), f"{size}: an append to no entry is refused before the save")
        page.select_option("#rtV0", "make")
        page.wait_for_selector("#rtK0")
        page.fill("#rtK0", "crew_note")
        ok(page.is_disabled("#rtOk") and "the crew login's" in page.inner_text("#rtErrs"), f"{size}: a make of a crew kind is refused before the save")
        page.select_option("#rtV0", "remind")
        page.wait_for_selector("#rtT0")
        page.fill("#rtT0", "{item.title} is {item.value}")
        page.fill("#rtSa_url", "https://10.0.0.5/admin")
        ok(page.is_disabled("#rtOk") and "on shop.example.net" in page.inner_text("#rtErrs"), f"{size}: a host off the script's list is refused before the save")
        page.fill("#rtSa_url", "https://shop.example.net/item/42")
        n = len(fake.writes)
        tap("#rtOk")
        page.wait_for_function("!document.querySelector('#rtsheet')")
        w = fake.writes[n]
        ok(w[0] == "POST" and w[2]["kind"] == "routine" and w[3], f"{size}: saved as a routine, from the page  ({w[0]}, {w[3]})")
        L = R.parse(w[2]["content"])
        ok(R.approved(L)[0], f"{size}: its approved:: line is the hash routines.py checks")
        ok("BYHOUR=9" in (L.get("rrule") or ""), f"{size}: its schedule says its hour  ({L.get('rrule')})")
        ok(L.get("check", "").startswith("script price-watch url: https://shop.example.net/item/42"), f"{size}: the script and its values  ({L.get('check')})")
        page.wait_for_function("$('#rtrows') && $('#rtrows').textContent.includes('Shop price under a line')")
        ok(True, f"{size}: the view opens on the new routine")

        # a drafted routine in the reader: a card; Review opens the sheet, nothing written
        page.evaluate("closeOv()")
        page.evaluate(f"select({note})")
        page.wait_for_selector(".rtdraft [data-rtreview]")
        ok(page.locator(".rtdraft").count() == 2, f"{size}: each routine fence is a card")
        ok("needs a script" in page.inner_text(".rtdraft >> nth=1") and page.locator(".rtdraft >> nth=1 >> [data-rtneed]").count() == 1,
           f"{size}: the one that needs a script says so, with Send to Number One")
        page.locator(".rtdraft [data-rtreview]").first.scroll_into_view_if_needed()
        shot("routines-draft")
        n = len(fake.writes)
        page.locator(".rtdraft [data-rtreview]").first.click()
        page.wait_for_selector("#rtsheet")
        got = (page.input_value("#rtLabel"), page.text_content("#dlgh"))
        ok(got == ("Shop price", "Draft routine"), f"{size}: Review opens the sheet filled  ({got})")
        ok(len(fake.writes) == n, f"{size}: and nothing is written by it")
        shot("routines-draft-sheet")
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#rtsheet') || !$('#ov').classList.contains('on')")
        ok(len(fake.writes) == n, f"{size}: Escape writes nothing")

        # no routine yet: Chats still lists Routines, its tap New routine
        page.evaluate("() => { closeOv(); st.all.forEach(e => { if (e.kind === 'routine') e.deleted = 1; }); }")
        say("chats")
        page.wait_for_selector("#chrows [data-rtnew]")
        ok("no routines yet" in page.inner_text("#chrows [data-rtnew]"), f"{size}: Chats lists Routines with none yet")
        page.locator("#chrows [data-rtnew]").scroll_into_view_if_needed()
        shot("chats-no-routines")
        page.evaluate("() => { const b = document.querySelector('#chrows [data-rtnew]'); b.click(); window.__pr = b.classList.contains('pressing') || !!document.querySelector('#rtsheet'); }")
        ok(page.evaluate("window.__pr"), f"{size}: its tap shows at once")
        page.wait_for_selector("#rtsheet")
        ok(page.get_attribute("#rtsheet", "aria-label") == "new routine", f"{size}: and opens New routine")
        page.keyboard.press("Escape")
        ok(not errs, f"{size}: no page error  ({errs[:2]})")
        ctx.close()
    b.close()

print(f"\n{'FAIL' if fails else 'PASS'}: routines_ui ({len(fails)} failed)")
sys.exit(1 if fails else 0)
