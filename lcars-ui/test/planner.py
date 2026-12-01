#!/usr/bin/env python3
# test/planner.py (~30s, no server): the planner's writes (docs/design/planner.md
# 5, slice 2) in headless Chromium at a phone's 390px (touch) and a desk's
# 1280px, against perf.py's fake API made to keep what is written: a tap on a
# block opens its sheet (a bottom sheet on the phone, a panel the chart
# narrows for on the desk), End and a Length chip written with the GET first
# and Undo, a refused write red-edged on the block with Retry, a tap on empty
# time planning a block named in place, + Plan's sheet planning one, Delete
# and its Undo, Escape closing the sheet before the planner (Back is
# tests.js's: a file:// page has no history), and the phone never wider than
# its screen. Slice 3: the drags - a mouse moving, stretching and drawing
# blocks on the desk, a finger's long press, lift and grips on the phone.
# Slice 4: a milestone's diamond, sheet and drag; the phone's pinch; the
# calendar day agenda's Planner door; the read-out in its row. The time pan
# (pan()): a finger's sideways drag moving the view's start by its distance,
# a flick's glide to rest, a vertical drag the page's scroll, the screen's
# edge left alone, a tap stopping a glide; the desk's wheel and axis drag.
#   --shots DIR   keep a picture of each state (DIR/<size>-<state>.png)
#   --page FILE   another index.html (main's, for the before pictures: only
#                 the chart is pictured when the page has no sheet)
import sys, json, re, pathlib, datetime, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--shots")
ap.add_argument("--page")
args = ap.parse_args()
PAGE = pathlib.Path(args.page).resolve().as_uri() if args.page else perf.PAGE
SHOTS = pathlib.Path(args.shots) if args.shots else None
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)

fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c:
        fails.append(msg)

TODAY = datetime.date.today()
def utc(day, end=False):
    # the day's local midnight (or 23:59:59), as the page stores it: the box's zone is the page's
    t = datetime.datetime.combine(day, datetime.time(23, 59, 59) if end else datetime.time(0, 0))
    return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
def day(n):
    return TODAY + datetime.timedelta(days=n)

# a few blocks of two kinds, on the synthetic journal's newest rows
BLOCKS = [("Kitchen renovation", "personal_log", 4, 18), ("German course", "personal_log", 30, 60),
          ("Lisbon", "trip", 10, 16), ("Ski week", "trip", 50, 56)]

MS_DAY = 24

class Fake:
    """perf.serve's answers, with /entries/<id> and POST /entries kept: a PUT
    writes its columns and moves last_modified, a DELETE soft-deletes. `fail`
    names the method refused with a 500."""
    def __init__(self, rows):
        self.rows, self.by = rows, {r["id"]: r for r in rows}
        self.base = perf.serve(rows)
        self.log, self.fail, self.seq = [], None, 0
    def stamp(self):
        self.seq += 1
        return "2099-01-01 00:00:%02d" % (self.seq % 60)
    def __call__(self, route):
        rq = route.request
        m = re.search(r"/entries/(\d+)$", rq.url.split("?")[0])
        meth = rq.method
        body = json.loads(rq.post_data) if rq.post_data else None
        if meth != "GET":
            self.log.append((meth, rq.url.split("/entries")[-1], body))
        if self.fail == meth and "/entries" in rq.url:
            return route.fulfill(status=500, json={"error": "the disk is full", "status": 500})
        if m and meth in ("PUT", "DELETE"):
            r = self.by.get(int(m.group(1)))
            if not r:
                return route.fulfill(status=404, json={"error": "no such entry"})
            if meth == "DELETE":
                r["deleted"] = 1
            else:
                r.update({k: v for k, v in body.items() if k not in ("id", "last_modified_at_utc")})
            r["last_modified_at_utc"] = self.stamp()
            return route.fulfill(json={"ok": True})
        if meth == "POST" and rq.url.split("?")[0].endswith("/entries"):
            nid = max(self.by) + 1
            r = {"id": nid, "kind": "", "title": "", "content": "", "value_int": 0, "value_float": 0,
                 "done_bool": 0, "deleted": 0, "created_at_utc": self.stamp(), "start_date": "", "end_date": ""}
            r.update(body)
            r["last_modified_at_utc"] = r["created_at_utc"]
            self.rows.insert(0, r)
            self.by[nid] = r
            return route.fulfill(status=201, json={"id": nid})
        if m and meth == "GET":
            r = self.by.get(int(m.group(1)))
            return route.fulfill(json=r) if r else route.fulfill(status=404, json={})
        return self.base(route)

def journal():
    rows = perf.journal(300)
    for i, (t, k, a, b) in enumerate(BLOCKS):
        rows[i].update(title=t, kind=k, start_date=utc(day(a)), end_date=utc(day(b), True), deleted=0)
    # slice 4: a milestone, the plan kind's Start with no End
    rows[len(BLOCKS)].update(title="Launch day", kind="plan", start_date=utc(day(MS_DAY)), end_date="", deleted=0)
    return rows

def shot(page, size, name):
    if SHOTS:
        page.screenshot(path=str(SHOTS / f"{size}-{name}.png"))

def bar_of(page, title):
    return page.locator(f'#plbody .plb[aria-label^="{title},"]').first

def run(p, size, vp, touch):
    rows = journal()
    fake = Fake(rows)
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch)
    ctx.route(perf.BASE + "/**", fake)
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(PAGE)
    page.wait_for_function("st.all.length >= 300 && !st.loading", timeout=120000)
    page.evaluate("openPlanner('quarter')")
    page.wait_for_selector("#plbody .plb")
    page.wait_for_timeout(300)
    shot(page, size, "chart")
    if not page.evaluate("!!document.querySelector('#plsheet')"):
        print(f"[{size}] this page has no sheet: the chart pictured only")
        b.close()
        return
    tap = (lambda loc: loc.tap()) if touch else (lambda loc: loc.click())
    kitchen, lisbon, launch = rows[0], rows[2], rows[len(BLOCKS)]     # held now: a create puts its row first

    # the sheet
    tap(bar_of(page, "Kitchen renovation"))
    page.wait_for_selector("#plsheet:not([hidden])")
    page.wait_for_timeout(250)
    ok(page.evaluate("planSel") == kitchen["id"], f"[{size}] a tap on a block opens its sheet")
    ok(page.input_value("#plst") == "Kitchen renovation", f"[{size}] its title in the sheet")
    ok(page.input_value("#pls0") == day(4).isoformat() and page.input_value("#pls1") == day(18).isoformat(),
       f"[{size}] Start and End are its days")
    sh = page.evaluate("(() => { const r = $('#plsheet').getBoundingClientRect(), c = $('#plbody').getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, r.width, c.right]; })()")
    if touch:
        ok(abs(sh[3] - vp["height"]) <= 2 and sh[4] >= vp["width"] - 2, f"[{size}] a bottom sheet the screen's width {sh}")
    else:
        ok(340 <= sh[4] <= 380 and sh[5] <= sh[0], f"[{size}] a ~360px panel on the right, the chart narrowed beside it {sh}")
    small = page.evaluate("[...document.querySelectorAll('#plsheet input,#plsheet select')].filter(e => parseFloat(getComputedStyle(e).fontSize) < 16).map(e => e.id)")
    ok(not small, f"[{size}] the sheet's fields at 16px or more (iOS does not zoom) {small}")
    shot(page, size, "sheet")

    # End, written with the GET first, and its Undo
    n = len(fake.log)
    page.fill("#pls1", day(25).isoformat())
    page.wait_for_timeout(600)
    puts = [l for l in fake.log[n:] if l[0] == "PUT"]
    ok(puts and list(puts[-1][2]) == ["end_date"] and puts[-1][2]["end_date"].startswith(utc(day(25), True)[:10]) is not None,
       f"[{size}] a new End is written, the end alone {puts[-1:] if puts else None}")
    ok(page.evaluate("dayKey(st.byId.get(%d).end_date)" % kitchen["id"]) == day(25).isoformat(), f"[{size}] and read back")
    ok("Kitchen renovation" in page.inner_text("#toast") and f"#{kitchen['id']}" not in page.inner_text("#toast"),
       f"[{size}] the toast names the block, no id")
    page.click("#toast .tact")
    page.wait_for_timeout(600)
    ok(page.evaluate("dayKey(st.byId.get(%d).end_date)" % kitchen["id"]) == day(18).isoformat(), f"[{size}] Undo puts it back")
    # a Length chip
    page.click('#plslen [data-len="1"]')
    page.wait_for_timeout(600)
    ok(page.evaluate("dayKey(st.byId.get(%d).end_date)" % kitchen["id"]) == day(17).isoformat(), f"[{size}] 2W: two weeks from Start")

    # a refused write: red-edged where the server has it, Retry
    fake.fail = "PUT"
    page.fill("#pls0", day(6).isoformat())
    page.wait_for_selector("#plbody .plb.fail")
    ok(page.is_visible("#plserr") and "the disk is full" in page.inner_text("#plserr"), f"[{size}] the sheet says why it failed")
    ok("not saved: Retry" in (bar_of(page, "Kitchen renovation").get_attribute("aria-label") or ""), f"[{size}] the block says not saved: Retry")
    ok(page.evaluate("dayKey(st.byId.get(%d).start_date)" % kitchen["id"]) == day(4).isoformat(), f"[{size}] and stays where the server has it")
    shot(page, size, "failed")
    fake.fail = None
    page.click("#plsretry")
    page.wait_for_timeout(600)
    ok(page.evaluate("dayKey(st.byId.get(%d).start_date)" % kitchen["id"]) == day(6).isoformat(), f"[{size}] Retry writes it")
    ok(page.evaluate("dayKey(st.byId.get(%d).end_date)" % kitchen["id"]) == day(19).isoformat(), f"[{size}] its length kept")
    ok(page.locator("#plbody .plb.fail").count() == 0 and not page.is_visible("#plserr"), f"[{size}] the failure gone")

    # Escape closes the sheet, the planner stays (Back is the url's: a file://
    # page has no history to step, so tests.js holds the route and its step)
    page.locator("#plsdone").focus()
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    ok(page.is_hidden("#plsheet") and page.is_visible("#plzoom"), f"[{size}] Escape closes the sheet first, the planner still up")

    # a tap on empty time in a band: a block there, named in place
    tr = page.locator('#plbody .plband[data-kind="trip"] .plclip').first     # the view (the track is the drawn range, wider)
    bx = tr.bounding_box()
    n = len(fake.log)
    # a spot with nothing on it (the synthetic journal has spans of its own)
    # 26px clear either side: Chromium's touch adjustment moves a tap near a block onto it
    spot = page.evaluate("""([x, y, w]) => { const t = document.querySelector('#plbody .plband[data-kind="trip"] .pltrack');
      for (let f = 0.9; f > 0.3; f -= 0.01) if ([0, -26, 26].every(d => document.elementFromPoint(x + w * f + d, y) === t)) return [x + w * f, y]; return null; }""",
      [bx["x"], bx["y"] + 10, bx["width"]])
    ok(spot is not None, f"[{size}] empty time in the trip band to tap")
    if touch:
        page.touchscreen.tap(*spot)
    else:
        page.mouse.click(*spot)
    page.wait_for_selector("#plbody .plren")
    ok(page.evaluate("document.activeElement === document.querySelector('.plren')"), f"[{size}] its name field focused")
    ok(page.locator("#plbody .plb.new").count() == 1, f"[{size}] the striped block planning in its band")
    rb = page.locator("#plbody .plren").bounding_box()
    ok(rb["x"] >= bx["x"] - 1 and rb["x"] + rb["width"] <= bx["x"] + bx["width"] + 1, f"[{size}] the field inside the chart {rb}")
    shot(page, size, "naming")
    page.keyboard.type("Porto weekend")
    page.keyboard.press("Enter")
    page.wait_for_timeout(700)
    posts = [l for l in fake.log[n:] if l[0] == "POST"]
    ok(posts and posts[-1][2]["title"] == "Porto weekend" and posts[-1][2]["kind"] == "trip" and "created_at_utc" not in posts[-1][2],
       f"[{size}] Enter plans it in the band's kind {posts[-1:] if posts else None}")
    ok(bar_of(page, "Porto weekend").count() == 1, f"[{size}] drawn as a block")

    # + Plan: the sheet empty, Plan it
    n = len(fake.log)
    page.click("#pl_new")
    page.wait_for_selector("#plsheet:not([hidden])")
    ok(page.input_value("#plst") == "" and page.input_value("#pls0") == TODAY.isoformat(), f"[{size}] + Plan: an empty sheet from today")
    page.fill("#plst", "Write the book")
    page.click('#plslen [data-len="3"]')
    page.click("#plsdone")
    page.wait_for_timeout(700)
    posts = [l for l in fake.log[n:] if l[0] == "POST"]
    ok(posts and posts[-1][2]["title"] == "Write the book" and posts[-1][2]["kind"] == page.evaluate("kindOf('plan')"),
       f"[{size}] Plan it writes it, in the plan role's kind {posts[-1:] if posts else None}")
    ok(page.is_hidden("#plsheet"), f"[{size}] and the sheet goes")

    # Delete and Undo
    tap(bar_of(page, "Lisbon"))
    page.wait_for_selector("#plsheet:not([hidden])")
    page.click("#plsdel")
    page.wait_for_timeout(600)
    lis = lisbon["id"]
    ok(fake.by[lis]["deleted"] == 1 and bar_of(page, "Lisbon").count() == 0, f"[{size}] Delete takes it")
    ok("Deleted Lisbon" in page.inner_text("#toast"), f"[{size}] the toast names it")
    page.click("#toast .tact")
    page.wait_for_timeout(700)
    ok(fake.by[lis]["deleted"] == 0 and bar_of(page, "Lisbon").count() == 1, f"[{size}] Undo brings it back")

    drags(page, size, fake, touch, kitchen["id"])
    slice4(page, size, fake, touch, launch["id"])

    if touch:
        w = page.evaluate("document.scrollingElement.scrollWidth")
        ok(w <= vp["width"], f"[{size}] the page never wider than the screen ({w})")
    ok(not errs, f"[{size}] no page errors {errs[:3]}")
    b.close()

def days_of(page, i):
    return page.evaluate("[dayKey(st.byId.get(%d).start_date), dayKey(st.byId.get(%d).end_date)]" % (i, i))
def clock_of(page, i):
    # each end's local time of day, as the page reads it
    return page.evaluate("""(() => { const e = st.byId.get(%d), t = s => { const d = new Date(String(s).replace(' ', 'T') + 'Z');
      return d.getHours() + ':' + d.getMinutes(); }; return [t(e.start_date), t(e.end_date)]; })()""" % i)
def shift(k, n):
    return (datetime.date.fromisoformat(k) + datetime.timedelta(days=n)).isoformat()
def puts_since(fake, n):
    return [l for l in fake.log[n:] if l[0] == "PUT"]

READ_CLEAR = """(id) => { const rd = document.querySelector('#plbody .plread'), b = document.querySelector('#plbody .plb[data-open="' + id + '"]');
  if (!rd || !b) return 'no read-out';
  const r = rd.getBoundingClientRect();
  const hit = [...document.querySelectorAll('#plbody .plb,#plbody .plo')].filter(x => x !== b && x.dataset.open != id && x.offsetParent)
    .find(x => { const q = x.getBoundingClientRect(); return q.right > r.left && q.left < r.right && q.bottom > r.top && q.top < r.bottom; });
  return hit ? 'over ' + hit.getAttribute('aria-label') || hit.textContent : ''; }"""

def drags(page, size, fake, touch, kid):
    """Slice 3 (docs/design/planner.md 5): the desk's move, stretch and draw
    with a mouse; the phone's long press and grips with real touches (CDP's
    Input.dispatchTouchEvent, through the compositor, so pan-y and the
    touchmove guard are the browser's own); each one write, GET first, Undo,
    a failure back where it was."""
    page.evaluate("planZoomTo('quarter'); planToday()")
    page.wait_for_timeout(200)
    # a day's width in px on the quarter's track
    per = page.evaluate("""(() => { const t = document.querySelector('#plbody .plband .plclip'), a = planStart();
      return t.getBoundingClientRect().width / ((planMs(planEnd(planZoom, a)) - planMs(a)) / 864e5); })()""")
    k = bar_of(page, "Kitchen renovation")
    # the chart scrolled back to its top: the earlier steps left it anywhere
    page.evaluate("$('#plbody').scrollTop = 0")
    a0, b0 = days_of(page, kid)
    c0 = clock_of(page, kid)
    if touch:
        cdp = page.context.new_cdp_session(page)
        def touches(pts, hold=0, end=True):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": pts[0][0], "y": pts[0][1]}]})
            if hold:
                page.wait_for_timeout(hold)
            for x, y in pts[1:]:
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
                page.wait_for_timeout(16)
            if end:
                cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        bx = k.bounding_box()
        x, y = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
        # a swipe across a block before the hold pans time, never a move
        n = len(fake.log)
        s0 = page.evaluate("planStart()")
        touches([(x, y)] + [(x + per * i / 2, y) for i in range(1, 9)])
        page.wait_for_function("!planGlide", timeout=5000)
        page.wait_for_timeout(200)
        ok(not puts_since(fake, n) and days_of(page, kid) == [a0, b0], f"[{size}] a swipe over a block moves nothing")
        ok(page.evaluate("planSel") is None, f"[{size}] nor opens it")
        ok(page.evaluate("planStart()") < s0, f"[{size}] it pans the view back in time ({s0} to {page.evaluate('planStart()')})")
        page.evaluate("planToday(); $('#plbody').scrollTop = 0")
        page.wait_for_timeout(200)
        bx = k.bounding_box()
        x, y = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
        # a long press lifts it; the finger then moves it three days
        n = len(fake.log)
        touches([(x, y)], hold=550, end=False)
        ok(page.locator("#plbody .plb.lift").count() == 1, f"[{size}] a long press lifts the block")
        for i in range(1, 7):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + per * 3 * i / 6, "y": y + i}]})
            page.wait_for_timeout(16)
        rd = page.locator("#plbody .plread")
        ok(rd.count() == 1 and shift(a0, 3)[8:].lstrip("0") in rd.inner_text(), f"[{size}] its dates read out while it moves ({rd.inner_text() if rd.count() else None})")
        ok(not puts_since(fake, n), f"[{size}] nothing written while it is held")
        clear = page.evaluate(READ_CLEAR, kid)
        ok(clear == "", f"[{size}] the read-out over no other block or name ({clear})")
        shot(page, size, "lifted")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(700)
        ok(days_of(page, kid) == [shift(a0, 3), shift(b0, 3)], f"[{size}] let go, it is moved three days, its length kept {days_of(page, kid)}")
        ok(clock_of(page, kid) == c0, f"[{size}] each end's time of day kept")
        ok(page.evaluate("planSel") is None, f"[{size}] and the release is not a tap")
        ok("Moved Kitchen renovation" in page.inner_text("#toast"), f"[{size}] the toast says it moved")
        page.click("#toast .tact")
        page.wait_for_timeout(700)
        ok(days_of(page, kid) == [a0, b0], f"[{size}] Undo puts it back")
        # the chosen block's grips: 44px to a finger, the end stretched at once
        # (by month, where the block is wide enough for them and a tap between)
        page.evaluate(f"planZoomTo('month'); planAt = calShiftDays('{a0}', -3); planRepaint()")
        page.wait_for_timeout(200)
        per = page.evaluate("""(() => { const t = document.querySelector('#plbody .plband .plclip'), a = planStart();
          return t.getBoundingClientRect().width / ((planMs(planEnd(planZoom, a)) - planMs(a)) / 864e5); })()""")
        k.tap()
        page.wait_for_selector("#plsheet:not([hidden])")
        page.wait_for_timeout(300)
        g = page.locator(f'#plbody .plg.r[data-id="{kid}"]')
        ok(g.is_visible(), f"[{size}] the chosen block shows its grips")
        gb = g.bounding_box()
        gx, gy = gb["x"] + gb["width"] / 2, gb["y"] + gb["height"] / 2
        hit = page.evaluate("""([x, y]) => [[-21, 0], [21, 0], [0, -21], [0, 21]].every(([dx, dy]) =>
          (document.elementFromPoint(x + dx, y + dy) || {}).classList?.contains('plg'))""", [gx, gy])
        ok(hit, f"[{size}] its hit area 44px each way")
        n = len(fake.log)
        touches([(gx, gy)] + [(gx + per * 2 * i / 4, gy) for i in range(1, 5)])
        page.wait_for_timeout(700)
        ok(days_of(page, kid) == [a0, shift(b0, 2)], f"[{size}] a grip dragged stretches its end two days {days_of(page, kid)}")
        ok(page.input_value("#pls1") == shift(b0, 2), f"[{size}] the sheet's End follows")
        page.click("#plsdone")
        page.wait_for_timeout(300)
        return

    m = page.mouse
    def drag(x, y, dx, steps=8, before_up=None):
        m.move(x, y)
        m.down()
        for i in range(1, steps + 1):
            m.move(x + dx * i / steps, y)
        if before_up:
            before_up()
        m.up()
    bx = k.bounding_box()
    x, y = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
    # the body grabbed moves it, three days
    n = len(fake.log)
    seen = {}
    def look():
        rd = page.locator("#plbody .plread")
        seen["read"] = rd.inner_text() if rd.count() else None
        seen["puts"] = len(puts_since(fake, n))
        seen["clear"] = page.evaluate(READ_CLEAR, kid)
        shot(page, size, "dragging")
    drag(x, y, per * 3, before_up=look)
    page.wait_for_timeout(700)
    ok(seen["read"] and shift(a0, 3)[8:].lstrip("0") in seen["read"], f"[{size}] its dates read out while it moves ({seen['read']})")
    ok(seen["puts"] == 0, f"[{size}] nothing written while it is held")
    ok(seen["clear"] == "", f"[{size}] the read-out over no other block or name ({seen['clear']})")
    ok(days_of(page, kid) == [shift(a0, 3), shift(b0, 3)], f"[{size}] dropped three days on, its length kept {days_of(page, kid)}")
    ok(clock_of(page, kid) == c0, f"[{size}] each end's time of day kept")
    pp = puts_since(fake, n)
    ok(len(pp) == 1 and sorted(pp[0][2]) == ["end_date", "start_date"], f"[{size}] one write of the two ends {pp}")
    ok(page.evaluate("planSel") is None, f"[{size}] the release is not a click on it")
    ok("Moved Kitchen renovation" in page.inner_text("#toast"), f"[{size}] the toast says it moved")
    page.click("#toast .tact")
    page.wait_for_timeout(700)
    ok(days_of(page, kid) == [a0, b0], f"[{size}] Undo puts it back")
    # its end grip, shown on hover, stretches the end two days
    m.move(x, y)
    g = page.locator(f'#plbody .plg.r[data-id="{kid}"]')
    ok(g.is_visible(), f"[{size}] a block's grips show under the mouse")
    gb = g.bounding_box()
    ok(abs(gb["width"] - 8) < 1, f"[{size}] an 8px grip ({gb['width']})")
    gx, gy = gb["x"] + gb["width"] / 2, gb["y"] + gb["height"] / 2
    hit = page.evaluate("([x, y]) => [-11, 11].every(dx => (document.elementFromPoint(x + dx, y) || {}).classList?.contains('plg'))", [gx, gy])
    ok(hit, f"[{size}] its hit area 24px wide")
    drag(gx, gy, per * 2)
    page.wait_for_timeout(700)
    ok(days_of(page, kid) == [a0, shift(b0, 2)], f"[{size}] the end grip stretches the end alone {days_of(page, kid)}")
    ok("Changed Kitchen renovation" in page.inner_text("#toast"), f"[{size}] the toast says it changed")
    # its start grip
    bx = k.bounding_box()
    m.move(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
    gb = page.locator(f'#plbody .plg.l[data-id="{kid}"]').bounding_box()
    drag(gb["x"] + 4, gb["y"] + gb["height"] / 2, -per * 2)
    page.wait_for_timeout(700)
    ok(days_of(page, kid) == [shift(a0, -2), shift(b0, 2)], f"[{size}] the start grip stretches the start alone {days_of(page, kid)}")
    # Escape mid-drag puts it back, nothing written
    bx = k.bounding_box()
    x, y = bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2
    n = len(fake.log)
    drag(x, y, per * 4, before_up=lambda: page.keyboard.press("Escape"))
    page.wait_for_timeout(500)
    ok(not puts_since(fake, n) and days_of(page, kid) == [shift(a0, -2), shift(b0, 2)], f"[{size}] Escape mid-drag puts it back")
    ok(page.is_visible("#plzoom"), f"[{size}] and the planner stays")
    # a refused move: back where the server has it, red-edged, Retry
    fake.fail = "PUT"
    bx = k.bounding_box()
    drag(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2, per * 2)
    page.wait_for_selector("#plbody .plb.fail")
    ok("not moved: Retry" in (k.get_attribute("aria-label") or ""), f"[{size}] a refused move says not moved: Retry")
    ok(days_of(page, kid) == [shift(a0, -2), shift(b0, 2)], f"[{size}] and is drawn back where it was")
    shot(page, size, "notmoved")
    fake.fail = None
    page.click("#toast .tact")
    page.wait_for_timeout(700)
    ok(days_of(page, kid) == [a0, shift(b0, 4)], f"[{size}] the toast's Retry writes it {days_of(page, kid)}")
    # a drag across empty time in a band draws a block, named in place
    tr = page.locator('#plbody .plband[data-kind="trip"] .plclip').first
    tb = tr.bounding_box()
    spot = page.evaluate("""([x, y, w, per]) => { const t = document.querySelector('#plbody .plband[data-kind="trip"] .pltrack');
      for (let f = 0.97; f > 0.3; f -= 0.01) if (document.elementFromPoint(x + w * f, y) === t && document.elementFromPoint(x + w * f - per * 6, y) === t)
        return [x + w * f, y]; return null; }""", [tb["x"], tb["y"] + 10, tb["width"], per])
    ok(spot is not None, f"[{size}] empty time in the trip band to draw on")
    n = len(fake.log)
    seen = {}
    drag(spot[0], spot[1], -per * 5, before_up=lambda: seen.update(ghost=page.locator("#plbody .plb.new.drag").count(),
                                                                  read=page.locator("#plbody .plread").inner_text()))
    ok(seen.get("ghost") == 1 and "days" in (seen.get("read") or ""), f"[{size}] the range is drawn as it is drawn, its dates read out {seen}")
    page.wait_for_selector("#plbody .plren")
    ok(page.evaluate("document.activeElement === document.querySelector('.plren')"), f"[{size}] then its name asked, the field focused")
    page.keyboard.type("Drawn trip")
    page.keyboard.press("Enter")
    page.wait_for_timeout(700)
    posts = [l for l in fake.log[n:] if l[0] == "POST"]
    if posts:
        b = posts[-1][2]
        d0 = page.evaluate("dayKey(%s)" % json.dumps(b["start_date"]))
        d1 = page.evaluate("dayKey(%s)" % json.dumps(b["end_date"]))
        ok(b["title"] == "Drawn trip" and b["kind"] == "trip" and shift(d0, 5) == d1, f"[{size}] drawn six days, planned in the band's kind {d0} {d1}")
    else:
        ok(False, f"[{size}] the drawn block is planned")
    # a click is still a click: a block's sheet
    k.click()
    page.wait_for_selector("#plsheet:not([hidden])")
    ok(page.evaluate("planSel") == kid, f"[{size}] a click without a drag still opens the sheet")
    page.click("#plsdone")
    page.wait_for_timeout(300)

def slice4(page, size, fake, touch, mid):
    """Slice 4 (docs/design/planner.md 4, 6, 9.3): a milestone drawn as a
    diamond, its sheet, dragged a day; on the phone a real two-finger pinch
    stepping the zoom (CDP's touch points, through the compositor); the
    calendar's day agenda opening the planner. pan() is the time pan's."""
    page.evaluate("planZoomTo('quarter'); planToday(); $('#plbody').scrollTop = 0")
    page.wait_for_timeout(250)
    m = page.locator(f'#plbody .plb.ms[data-open="{mid}"]')
    ok(m.count() == 1, f"[{size}] the milestone is drawn as a diamond")
    mb = m.bounding_box()
    want = 44 if touch else 24
    ok(abs(mb["width"] - want) <= 1 and abs(mb["height"] - want) <= 1, f"[{size}] its button a {want}px square {mb}")
    # centred on its day
    cx = page.evaluate("""(k) => { const t = document.querySelector('#plbody .plband .plclip').getBoundingClientRect(), a = planStart(),
      p0 = planMs(a), p1 = planMs(planEnd(planZoom, a)); return t.left + t.width * ((planMs(k) + planDay(k)[1]) / 2 - p0) / (p1 - p0); }""",
      day(MS_DAY).isoformat())
    ok(abs(mb["x"] + mb["width"] / 2 - cx) <= 2, f"[{size}] on its day ({mb['x'] + mb['width'] / 2:.0f} vs {cx:.0f})")
    lab = page.locator(f'#plbody .plo[data-open="{mid}"]')
    ok(lab.count() == 1 and lab.inner_text() == "Launch day", f"[{size}] named beside it")
    shot(page, size, "milestone")
    (m.tap if touch else m.click)()
    page.wait_for_selector("#plsheet:not([hidden])")
    ok(page.input_value("#pls0") == day(MS_DAY).isoformat() and page.input_value("#pls1") == "", f"[{size}] its sheet: Start its day, End empty")
    shot(page, size, "milestone-sheet")
    page.click("#plsdone")
    page.wait_for_timeout(300)
    if not touch:
        per = page.evaluate("""(() => { const t = document.querySelector('#plbody .plband .plclip'), a = planStart();
          return t.getBoundingClientRect().width / ((planMs(planEnd(planZoom, a)) - planMs(a)) / 864e5); })()""")
        mb = m.bounding_box()
        n = len(fake.log)
        x, y = mb["x"] + mb["width"] / 2, mb["y"] + mb["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        for i in range(1, 9):
            page.mouse.move(x + per * 2 * i / 8, y)
        page.mouse.up()
        page.wait_for_timeout(700)
        pp = [l for l in fake.log[n:] if l[0] == "PUT"]
        ok(len(pp) == 1 and list(pp[0][2]) == ["start_date"], f"[{size}] a milestone dragged writes its Start alone {pp}")
        ok(page.evaluate("dayKey(st.byId.get(%d).start_date)" % mid) == day(MS_DAY + 2).isoformat()
           and not page.evaluate("st.byId.get(%d).end_date" % mid), f"[{size}] two days on, still a milestone")
        page.click("#toast .tact")
        page.wait_for_timeout(700)
    else:
        cdp = page.context.new_cdp_session(page)
        def tp(kind, pts):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
            page.wait_for_timeout(16)
        # a pinch spread on the chart: the quarter steps in to the month
        page.evaluate("$('#plbody').scrollTop = 0")
        page.wait_for_timeout(100)
        cb = page.locator("#plbody .plband .plclip").first.bounding_box()
        cy, cx = cb["y"] + 20, cb["x"] + cb["width"] / 2
        ok(page.evaluate("([x, y]) => !!document.elementFromPoint(x, y).closest('.plchart')", [cx, cy]), f"[{size}] the fingers on the chart")
        z0 = page.evaluate("planZoom")
        tp("touchStart", [(cx - 30, cy), (cx + 30, cy)])
        for i in range(1, 9):
            tp("touchMove", [(cx - 30 - i * 2, cy), (cx + 30 + i * 2, cy)])
            if i == 6:
                seen = page.evaluate("[document.querySelector('#plbody .plchart').style.transform, $('#plzoom .on').dataset.v]")
        tp("touchEnd", [])
        page.wait_for_timeout(300)
        ok(z0 == "quarter" and page.evaluate("planZoom") == "month", f"[{size}] a pinch spread steps the zoom in ({z0} to {page.evaluate('planZoom')})")
        ok(seen[0].startswith("scaleX(1.") and seen[1] == "month", f"[{size}] the chart follows the fingers, the segment lights where they land {seen}")
        ok(page.evaluate("visualViewport.scale") == 1, f"[{size}] and the page is not zoomed")
        tp("touchStart", [(cx - 80, cy), (cx + 80, cy)])
        for i in range(1, 9):
            tp("touchMove", [(cx - 80 + i * 3, cy), (cx + 80 - i * 3, cy)])
        tp("touchEnd", [])
        page.wait_for_timeout(300)
        ok(page.evaluate("planZoom") == "quarter", f"[{size}] pinched together it steps back out")
        page.evaluate("planToday()")
    pan(page, size, touch)
    # the calendar's day agenda: Planner opens it at Month on that day
    k = day(40).isoformat()
    # the last write's toast gone, as it goes by itself: its hidden Undo, over
    # the agenda, took the door's tap until 0.354's slice 4
    page.evaluate(f"closeOv(); $('#toast').classList.remove('on'); calOpen('month', '{k}')")
    page.wait_for_timeout(300)
    door = page.locator(f'#mogrid [data-planner="{k}"]')
    if touch:
        ok(door.is_visible(), f"[{size}] the day agenda has a Planner door")
        door.tap()
        page.wait_for_selector("#plzoom")
        page.wait_for_timeout(200)
        ok(page.evaluate("planZoom") == "month" and page.evaluate("planStart()") == shift(k, -5), f"[{size}] it opens the planner at Month, that day a sixth in")
    else:
        ok(door.count() == 1, f"[{size}] the door is in the agenda the desk hides")
    page.evaluate("closeOv()")

def pan(page, size, touch):
    """The time pan (docs/design/planner.md 4 and 6): on the phone real
    touches through the compositor (CDP), so pan-y, the direction lock and
    the edge are the browser's own - a finger moved sideways anywhere on the
    chart moves the view's start by its distance at the zoom's scale, the
    tracks following it by a transform; let go fast it glides and comes to
    rest on a day; up or down is the page's scroll; a start at the screen's
    edge is Safari's; a tap stops a glide. On the desk a sideways wheel and
    a drag on the axis."""
    page.evaluate("planZoomTo('quarter'); planToday(); $('#plbody').scrollTop = 0")
    page.wait_for_timeout(250)
    clip = page.locator("#plbody .plband .plclip").first.bounding_box()
    pxday = clip["width"] / page.evaluate("PLAN_ZOOMS.quarter.span")
    a0 = page.evaluate("planStart()")
    y = clip["y"] + 10
    days = lambda a, b: (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days
    rest = lambda: page.wait_for_function("!planGlide && !planPan && !planPanX", timeout=6000)
    if touch:
        cdp = page.context.new_cdp_session(page)
        def tp(kind, pts):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
            page.wait_for_timeout(16)
        # a slow pan left over the band, held still before letting go: no glide
        x0, dx = 300, 150
        tp("touchStart", [(x0, y)])
        mid = None
        for i in range(1, 11):
            tp("touchMove", [(x0 - dx * i / 10, y)])
            if i == 6:
                mid = page.evaluate("""[document.querySelector('#plbody .plband .pltrack').style.transform,
                  document.querySelector('#plbody .plgin').style.transform, document.querySelector('#plbody .plaxis .pltrack').style.transform, $('#dlgh').textContent]""")
        page.wait_for_timeout(150)
        tp("touchEnd", [])
        rest()
        a1 = page.evaluate("planStart()")
        want = round(dx / pxday)
        ok(mid and all(t.startswith("translate3d(-") for t in mid[:3]), f"[{size}] the bands, the grid and the axis follow the finger {mid}")
        ok(abs(days(a0, a1) - want) <= 1, f"[{size}] let go, the view's start moved the finger's distance: {days(a0, a1)} days, {want} wanted ({a0} to {a1})")
        ok(page.evaluate("st.route.a[1]") == a1, f"[{size}] and the url names the new start")
        ok(page.evaluate("[...document.querySelectorAll('#plbody .pltrack,#plbody .plgin')].every(t => !t.style.transform)"), f"[{size}] at rest nothing is left moved")
        ok(page.evaluate("document.documentElement.scrollWidth") <= 390, f"[{size}] the page never wider than the screen")
        shot(page, size, "panned")
        # a fast flick: it glides on past the finger and comes to rest on a day
        tp("touchStart", [(x0, y)])
        for i in range(1, 6):
            tp("touchMove", [(x0 - 100 * i / 5, y)])
        tp("touchEnd", [])
        gliding = page.evaluate("!!planGlide")
        rest()
        a2 = page.evaluate("planStart()")
        ok(gliding and days(a1, a2) > round(100 / pxday) + 3, f"[{size}] a flick glides on past the finger: {days(a1, a2)} days for {round(100 / pxday)}")
        # up and down is the page's own scroll, never a pan
        page.evaluate("$('#plbody').scrollTop = 0")
        page.wait_for_timeout(100)
        tp("touchStart", [(200, y + 30)])
        for i in range(1, 11):
            tp("touchMove", [(200 + i, y + 30 - 18 * i)])
        tp("touchEnd", [])
        page.wait_for_timeout(500)
        st = page.evaluate("$('#plbody').scrollTop")
        ok(st > 40 and page.evaluate("planStart()") == a2, f"[{size}] an upward drag scrolls the page ({st}px) and pans nothing")
        # a touch from the screen's left edge is Safari's back swipe: left alone
        page.evaluate("$('#plbody').scrollTop = 0")
        page.wait_for_timeout(100)
        tp("touchStart", [(10, y)])
        for i in range(1, 9):
            tp("touchMove", [(10 + i * 20, y)])
        tp("touchEnd", [])
        page.wait_for_timeout(500)
        ok(page.evaluate("planStart()") == a2 and not page.evaluate("planPanX"), f"[{size}] a swipe from the screen's edge is not the planner's")
        # a tap during a glide stops it where it is, and is no tap
        tp("touchStart", [(x0, y)])
        for i in range(1, 6):
            tp("touchMove", [(x0 + 100 * i / 5, y)])
        tp("touchEnd", [])
        page.wait_for_timeout(60)
        caught = page.evaluate("!!planGlide")
        tp("touchStart", [(x0, y)])
        tp("touchEnd", [])
        rest()
        ok(caught and page.evaluate("planSel") is None and page.locator("#plbody .plren").count() == 0, f"[{size}] a tap that stops a glide plans and opens nothing")
    else:
        # a sideways wheel (a trackpad) over the chart pans; up and down does not
        page.mouse.move(clip["x"] + clip["width"] / 2, y)
        page.mouse.wheel(0, 120)
        page.wait_for_timeout(400)
        ok(page.evaluate("planStart()") == a0, f"[{size}] an up-and-down wheel pans nothing")
        page.evaluate("$('#plbody').scrollTop = 0")
        page.wait_for_timeout(100)
        clip = page.locator("#plbody .plband .plclip").first.bounding_box()
        page.mouse.move(clip["x"] + clip["width"] / 2, clip["y"] + 10)
        for _ in range(4):
            page.mouse.wheel(50, 0)
            page.wait_for_timeout(16)
        page.wait_for_timeout(100)
        rest()
        a1 = page.evaluate("planStart()")
        ok(abs(days(a0, a1) - round(200 / pxday)) <= 1, f"[{size}] a sideways wheel pans ahead: {days(a0, a1)} days for 200px")
        # a drag on the axis strip pans; in the bands a drag still draws (drags())
        ab = page.locator("#plbody .plaxis .plclip").bounding_box()
        ax, ay = ab["x"] + ab["width"] / 2, ab["y"] + ab["height"] / 2
        page.mouse.move(ax, ay)
        page.mouse.down()
        for i in range(1, 11):
            page.mouse.move(ax + 15 * i, ay)
            page.wait_for_timeout(16)
        page.wait_for_timeout(150)
        page.mouse.up()
        rest()
        a2 = page.evaluate("planStart()")
        ok(abs(days(a2, a1) - round(150 / pxday)) <= 1, f"[{size}] a drag on the axis pans back: {days(a2, a1)} days for 150px")
        ok(page.evaluate("planSel") is None and page.locator("#plbody .plren").count() == 0, f"[{size}] and plans nothing")
    page.evaluate("planToday()")

with sync_playwright() as p:
    run(p, "390", {"width": 390, "height": 844}, True)
    run(p, "1280", {"width": 1280, "height": 800}, False)
print(("FAIL: %d" % len(fails)) if fails else "PASS")
sys.exit(1 if fails else 0)
