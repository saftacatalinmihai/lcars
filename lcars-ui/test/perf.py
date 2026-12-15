#!/usr/bin/env python3
"""Frame budget for the journal UI: 60 fps at the 99th percentile.

The QuickJS suite (test/run.sh) proves what the page does; it has no layout and
no frames, so it cannot say how long anything takes. This boots the page in
headless Chromium against a stubbed API holding a synthetic journal the size of
the real one (and then some), drives each interaction one step per frame the
way a finger would, and traces it.

    python3 test/perf.py              # every scenario; exit 1 if any is over
    python3 test/perf.py scroll rail  # just those
    python3 test/perf.py --profile    # and the heaviest functions of each
    python3 test/perf.py --rows 6000  # a bigger journal
    python3 test/perf.py --throttle 4 # a CPU slowed 4x, to stand in for an
                                        old phone on a fast laptop
    python3 test/perf.py --jobs 1     # one scenario at a time
    python3 test/perf.py --base HEAD  # compare what is over with the last commit
    python3 test/perf.py --fresh      # measure the baseline again, kept numbers or not
    python3 test/perf.py coldload     # the cold load with 111 reports against none

What is measured, and why not frames per second. The budget is 16.7ms of the
renderer's main thread per frame: script, style, layout and paint — everything
this page's code decides. It is read from a Chrome trace as *thread CPU time*
(`tdur`) of the main thread's tasks, grouped into frames at each task that runs
the animation-frame callbacks (the recorder below keeps one in every frame).
Wall-clock frame intervals are printed too, but not judged: on the VPS
this runs on, the main thread shares the cores with the software rasterizer,
the GPU process, the browser, the Playwright driver and the other scenarios,
which a phone does not — so there an interval measures the box, not the page.
CPU time cares much less who else wanted the core (it is not immune: on the
one-core box the same frames cost 20-30% more, docs/ops/engineer-time.md).

Pass: in every scenario, the 99th-percentile frame's main-thread time is at
most FRAME_BUDGET_MS. A frame over it is a frame a phone drops. A scenario
over it is run three more times and judged by their median, and if that is
over too, against the same scenario on the baseline page (main's, by
default), run in turn with it: over budget but no slower than the baseline passes,
named as such, since the change under test did not do it (see "judging"
below). A scenario over budget that the change cannot reach (test/changed.py)
is not run again, and the baseline's numbers are reused where this box has
measured them (see "the comparison's cost"); the output says which. --once
judges one run by the budget alone.

The cold load (`coldload`, run with every scenario or by name; not a frame
scenario): the page booted through GET /dump against the journal and against
it with REPORTS report entries (docs/design/reports-as-entries.md, ~4 MB of
HTML with inlined pictures), alternating, COLD_RUNS boots of each. The
server sends a report's first line alone in /dump and the page's sweep
(lcars_http.h, report_body), and the page reads it whole only on opening;
the boot with the reports must stay within COLD_SLOWER (and COLD_SLOWER_MS)
of the boot without them, by the median of first list paint and of the load's
end. Before the cut, 111 reports took the first paint from ~690 ms to 1.0-1.5 s.

Nothing here touches the real journal: every request is answered by serve().
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE.parent / "index.html").as_uri()
BASE = "https://lcars.test"     # the server the file:// page is pointed at (its lcars.cfg)

FRAME_BUDGET_MS = 1000 / 60                 # main-thread CPU per frame, at p99
PHONE = {"width": 390, "height": 844}       # an iPhone's viewport
DESKTOP = {"width": 1440, "height": 900}
# The list pane's no-link and first-run states (console-polish, AC-8), drawn
# by the page's own functions for targets.py, axe.py and shots.py: a long
# host in the sentence, and an empty journal lent for the one paint.
PANE_DOWN = """(() => { closeOv(); closeEditor(); showAs('list', { quiet: true }); const b = cfg.base;
  cfg.base = 'https://journal.a-rather-long-subdomain.example';
  showOffline(loadFailWords(new Error('no answer'))); cfg.base = b; })()"""
PANE_NEW = """(() => { closeOv(); closeEditor(); showAs('list', { quiet: true }); const a = st.all, v = st.view;
  st.all = []; st.view = []; renderMore(); paintHeadStat(''); st.all = a; st.view = v; })()"""
# the iPhone Duo in Safari 27.1 (WebKit's table; docs/design/iphone-duo.md):
# width x svh, the height with Safari's controls shown, the least it has
DUO_OUT = {"width": 382, "height": 580}     # the outer display, upright
DUO_OUT_L = {"width": 594, "height": 368}   # the outer display, on its side
DUO_IN = {"width": 669, "height": 867}      # open, upright
DUO_IN_L = {"width": 951, "height": 585}    # open, on its side: the tablet, as upright
DUO_SPLIT = {"width": 385, "height": 571}   # open, two windows side by side
PHONE_SIDE = {"width": 852, "height": 393}  # an iPhone on its side: the short phone (B's bar) since C2
DUO = ("DUO_OUT", "DUO_OUT_L", "DUO_IN", "DUO_IN_L", "DUO_SPLIT")

# ---------- a synthetic journal ----------
# Shaped like the real one: dense recent years, a long sparse tail of imported
# daily journals back to 2020, a handful of kinds, bodies with markdown in them.
KINDS = ["personal_log", "work_log", "task", "sleep_log", "page", "idea",
         "logseq_journal", "wake_log"]
BODY = ("- Morning review of the [[LCARS UI]] plan and **arena sizing**\n"
        "  - follow up on `HTTP_MAX_BODY_BYTES` with a [link](https://example.com)\n"
        "- TODO water the plants #home\n"
        "> a quote that wraps over a couple of lines on a phone, to make rows tall\n")


def journal(n, variables=False):
    rows, now = [], datetime.datetime(2026, 9, 25, 14, 0)
    for i in range(n):
        hours = i * 3 if i < n * 0.6 else n * 0.6 * 3 + (i - n * 0.6) * 26
        stamp = (now - datetime.timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
        body = BODY * (1 + i % 4)
        # values worked out in the reader (docs/design/variables.md): one row
        # in five reads a field, a global and a sum; one in eighty defines a
        # global, so the globals' index has a journal's worth to scan
        if variables and i % 5 == 0:
            body += "Ordered {=value} each, budget {=budget}, {=round(value * 1.19, 2)} with VAT, {=days(day, deadline)} days to go.\n"
        # and one in twenty a month's table (slice 2): every kind's rows from
        # a month before the newest, a few hundred, through q() and table()
        if variables and i % 20 == 10:
            body += ('{=table(q(since: 2026-08-26), day as "Day", title as "Item", value as "Amount")}\n'
                     'Total {=round(sum(q(since: 2026-08-26).value), 1)}.\n')
        if variables and i % 80 == 0:
            body += f"global.g{i}:: {i}\n"
        rows.append({
            "id": n + 1000 - i, "kind": KINDS[i % len(KINDS)],
            "title": f"Entry {i} about arena sizing and the garden",
            "content": body, "content_length": len(body.encode()),
            "value_int": 0, "value_float": 6.5 if i % 8 == 3 else 0,
            "done_bool": 1 if i % 11 == 0 else 0, "deleted": 0,
            "created_at_utc": stamp, "last_modified_at_utc": stamp,
            "start_date": "", "end_date": "",
        })
    vars_body = "budget:: 100\ndeadline:: 2027-04-12\nclient:: Acme Ltd\n"
    # the newest row, so rows[0] stays the highest id and the latest stamp
    if variables:
        rows.insert(0, {
            "id": n + 1001, "kind": "vars", "title": "Vars", "content": vars_body,
            "content_length": len(vars_body.encode()), "value_int": 0, "value_float": 0,
            "done_bool": 0, "deleted": 0, "created_at_utc": "2026-09-25 14:30:00",
            "last_modified_at_utc": "2026-09-25 14:30:00", "start_date": "", "end_date": "",
        })
    return rows


def embeddings(rows, dim=384, topics=24):
    """One int8 vector per row, base64, in the /embeddings shape: `topics`
    random directions, each row one of them plus noise - the cluster
    structure a real journal gives the star chart to find."""
    import base64
    import random
    rnd = random.Random(11)
    centres = [[rnd.gauss(0, 1) for _ in range(dim)] for _ in range(topics)]
    out = []
    for i, r in enumerate(rows):
        c = centres[i % topics]
        v = [c[t] + rnd.gauss(0, 0.9) for t in range(dim)]
        m = max(abs(x) for x in v) or 1
        q = bytes((int(round(x / m * 127)) & 255) for x in v)
        out.append([r["id"], base64.b64encode(q).decode()])
    return {"model": "perf@1", "dim": dim, "live": len(rows), "done": len(rows),
            "rows": out, "mark": "2026-09-25 14:00:00"}


# ---------- report entries (the cold load) ----------
# What scripts/report.py writes: "report:: html <rel>", a blank line, the
# page's text. Sizes spread 5 KB..500 KB, most small, ~3.9 MB in all - the
# NAS's 111 text reports as imported on 2026-10-24 (Sato's measure).
REPORTS = 111
REPORT_HTML = ("<!doctype html><html><head><style>body{font:14px sans-serif}</style></head>"
               "<body><h1>Report</h1>")


def report_page(size, i):
    import random
    rnd = random.Random(i)
    parts, n = [REPORT_HTML], len(REPORT_HTML)
    while n < size:
        p = (f"<p>Finding {rnd.randint(0, 10**6)}: the arena sizing and the garden, measured "
             f"{rnd.random():.4f} against <b>{rnd.choice(['warp', 'impulse', 'shields'])}</b>.</p>"
             f"<img src=\"data:image/png;base64,"
             f"{''.join(rnd.choice('ABCDEFGHabcdefgh0123456789+/') for _ in range(300))}\">")
        parts.append(p)
        n += len(p)
    return "".join(parts)[:size] + "</body></html>"


def with_reports(rows, n=REPORTS):
    """rows and n report entries above them, newest first, dated among the
    newest rows' days."""
    import random
    top = max(r["id"] for r in rows)
    sz = [int(5000 * 100 ** (((i + 0.5) / n) ** 4.2)) for i in range(n)]
    random.Random(3).shuffle(sz)
    out = list(rows)
    for i, size in enumerate(sz):
        c = f"report:: html media/reports/2026/10/r-{i:08x}.html\n\n" + report_page(size, i)
        r = dict(rows[(i * 30) % len(rows)])
        r.update(id=top + 1 + i, kind="report", title=f"Report {i}", content=c,
                 content_length=len(c))
        out.append(r)
    out.sort(key=lambda r: -r["id"])
    return out


def report_cut(r):
    """A row as lcars_http.h sends it with report_body=0: a report's content
    its first line alone, content_length still the whole. PERF_COLD_WHOLE=1
    sends it whole, as a server before the cut did: the "before" figure."""
    c = r.get("content")
    if os.environ.get("PERF_COLD_WHOLE") == "1":
        return r
    if r.get("kind") != "report" or not isinstance(c, str) or "\n" not in c:
        return r
    return dict(r, content=c.split("\n", 1)[0].rstrip("\r"))


_FIXTURES = {}


def serve(rows, dump=False):
    # built once per journal, not once per scenario: the vectors alone are
    # 1.5M random draws, most of a second each time
    key = (len(rows), rows[0]["id"] if rows else 0)
    if key not in _FIXTURES:
        _FIXTURES[key] = ({r["id"]: r for r in rows}, embeddings(rows),
                          [{k: v for k, v in r.items() if k != "content"} for r in rows])
    by_id, emb, meta = _FIXTURES[key]

    def handle(route):
        url = route.request.url
        if route.request.method != "GET":
            return route.fulfill(json={"ok": True, "id": 1})
        if "/embeddings" in url:
            # everything once, nothing new after: a chart opened twice
            return route.fulfill(json=emb if "since=" not in url else dict(emb, rows=[]))
        if "/stats" in url:
            return route.fulfill(json={"count": len(rows),
                                       # an empty journal's, as the server's: ""
                                       "newest_created_at_utc": rows[0]["created_at_utc"] if rows else ""})
        m = re.search(r"/entries/(\d+)(/media)?", url)
        if m:
            if m.group(2):
                return route.fulfill(json=[])
            hit = by_id.get(int(m.group(1)))
            return route.fulfill(json=hit) if hit else route.fulfill(status=404, json={})
        if "/entries" in url:
            q = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&") if "=" in p)
            off, lim = int(q.get("offset", 0)), int(q.get("limit", 1000))
            src = meta if q.get("content") == "0" else rows
            page = src[off:off + lim]
            if q.get("report_body") == "0":
                page = [report_cut(r) for r in page]
            return route.fulfill(json=page)
        if dump and "/dump" in url:
            # every row, a report's first line alone unless report_body=1,
            # as lcars_http.h's HandleDump; the JSON built once a journal
            if "report_body=1" in url:
                return route.fulfill(body=json.dumps(rows), content_type="application/json")
            if (key, "dump") not in _FIXTURES:
                _FIXTURES[(key, "dump")] = json.dumps([report_cut(r) for r in rows])
            return route.fulfill(body=_FIXTURES[(key, "dump")], content_type="application/json")
        # no /dump (unless asked), no /kinds: the paged sweep an older server gets
        return route.fulfill(status=404, json={"error": "not found"})
    return handle


# ---------- the in-page frame recorder ----------
RECORDER = """
window.__perf = {
  gen: 0, t: [],
  // a scenario may restart the clock after its setup; the generation retires
  // the old loop, or two loops would log every frame twice
  start() {
    this.t = [];
    console.timeStamp("perf-start");      // the trace's window opens here
    const g = ++this.gen;
    const loop = ts => { if (g !== this.gen) return; this.t.push(ts); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  },
  stop() {
    this.gen++;
    console.timeStamp("perf-stop");
    const d = [];
    for (let i = 1; i < this.t.length; i++) d.push(this.t[i] - this.t[i - 1]);
    return d;
  },
};
"""


def stats(d, over):
    s = sorted(d)
    if not s:
        return {"frames": 0, "p50": 0, "p99": 0, "max": 0, "over": 0}
    pick = lambda q: s[min(len(s) - 1, int(q * len(s)))]
    return {"frames": len(s), "p50": pick(.5), "p99": pick(.99), "max": s[-1],
            "over": sum(1 for x in s if x > over)}


# RunTask is toplevel's; FireAnimationFrame and TimeStamp are devtools.timeline.
# The disabled-by-default detail (every layer and paint chunk) is left out: it
# made a ten-second scenario's trace too big to read back on the 2GB box the VPS was.
TRACE_CATS = ["toplevel", "devtools.timeline"]


KEEP = {"thread_name", "TimeStamp", "ThreadControllerImpl::RunTask", "FireAnimationFrame"}


class Trace:
    """A trace streamed over CDP, keeping only the events frame_work() reads.

    Streamed (transferMode ReportEvents) and filtered as it arrives rather than
    fetched whole at the end: a ten-second drag is tens of megabytes of trace,
    and reading that back in one piece failed on the 2GB box the VPS was."""

    def __init__(self, browser):
        self.cdp = browser.new_browser_cdp_session()
        self.events, self.done = [], False
        self.cdp.on("Tracing.dataCollected",
                    lambda m: self.events.extend(e for e in m["value"] if e.get("name") in KEEP))
        self.cdp.on("Tracing.tracingComplete", lambda m: setattr(self, "done", True))
        self.cdp.send("Tracing.start", {"transferMode": "ReportEvents",
                                        "traceConfig": {"includedCategories": TRACE_CATS}})

    def stop(self, page):
        self.cdp.send("Tracing.end")
        while not self.done:
            page.wait_for_timeout(50)
        return self.events


def frame_work(ev):
    """Main-thread CPU ms per frame, between the perf-start and perf-stop marks."""
    names = {(e["pid"], e["tid"]): e["args"]["name"] for e in ev
             if e.get("ph") == "M" and e.get("name") == "thread_name"}
    # the page's renderer: the main thread that saw the marks
    marks = [e for e in ev if e.get("name") == "TimeStamp"
             and str((e.get("args") or {}).get("data", {}).get("message", "")).startswith("perf-")]
    t0 = max((e["ts"] for e in marks if e["args"]["data"]["message"] == "perf-start"), default=None)
    t1 = max((e["ts"] for e in marks if e["args"]["data"]["message"] == "perf-stop"), default=None)
    if t0 is None or t1 is None:
        raise SystemExit("perf.py: the trace has no perf-start/perf-stop marks")
    main = next((e["pid"], e["tid"]) for e in marks)
    assert names.get(main, "CrRendererMain") == "CrRendererMain", names.get(main)
    on = lambda e: (e.get("pid"), e.get("tid")) == main
    # every top-level task on the thread (the bare "RunTask" twin of this only
    # appears with the verbose categories, nested inside it)
    tasks = sorted((e for e in ev if on(e) and e.get("name") == "ThreadControllerImpl::RunTask"
                    and e.get("ph") == "X"
                    and t0 <= e["ts"] <= t1), key=lambda e: e["ts"])
    raf = sorted(e["ts"] for e in ev if on(e) and e.get("name") == "FireAnimationFrame")
    # a frame opens at each task that runs animation-frame callbacks
    starts, j = [], 0
    for t in tasks:
        while j < len(raf) and raf[j] < t["ts"]:
            j += 1
        if j < len(raf) and raf[j] <= t["ts"] + t["dur"]:
            starts.append(t["ts"])
    frames, k = [], -1
    for t in tasks:
        while k + 1 < len(starts) and starts[k + 1] <= t["ts"]:
            k += 1
            frames.append(0.0)
        if k >= 0:
            frames[k] += t.get("tdur", t["dur"]) / 1000
    return frames[:-1] if len(frames) > 1 else frames    # the last one is cut off by the stop


# ---------- scenarios ----------
# Each one runs between __perf.start() and __perf.stop(); `page` is booted,
# with the journal fully loaded and the list at the top.

def s_idle(page):
    page.wait_for_timeout(3000)


def s_scroll(page):
    # a steady finger-speed scroll down through ~1500 rows' worth, then back
    page.evaluate("""() => new Promise(done => {
      const l = $("#list"); let n = 0;
      const step = () => {
        if (n++ < 360) { l.scrollTop += 90; requestAnimationFrame(step); } else done();
      };
      requestAnimationFrame(step);
    })""")


def s_scroll_up(page):
    # from a jump deep into the past, back up: the window filling its spacer
    page.evaluate("railGo(Math.floor(rail.groups.length * 0.7))")
    page.wait_for_timeout(300)
    page.evaluate("__perf.start()")     # the jump itself is s_rail's business
    page.evaluate("""() => new Promise(done => {
      const l = $("#list"); let n = 0;
      const step = () => {
        if (n++ < 300) { l.scrollTop -= 90; requestAnimationFrame(step); } else done();
      };
      requestAnimationFrame(step);
    })""")


def s_rail(page):
    # press on the rail and drag the whole length down and back, slowly enough
    # that the list follows month by month
    box = page.evaluate("(() => { const r = $('#rail').getBoundingClientRect();"
                        " return [r.left + r.width / 2, r.top, r.height]; })()")
    x, top, h = box
    page.mouse.move(x, top + 2)
    page.mouse.down()
    for y in list(range(0, int(h), 10)) + list(range(int(h), 0, -10)):
        page.mouse.move(x, top + y)
        page.wait_for_timeout(16)
    page.mouse.up()


def s_search(page):
    # type a query the way a person does, a key every 120ms, then clear it;
    # three of them, so the p99 is a percentile and not one unlucky frame
    page.click("#q")
    for query in ("arena garden", "entry 12", "sizing"):
        for ch in query:
            page.keyboard.type(ch)
            page.wait_for_timeout(120)
        page.wait_for_timeout(500)
        page.fill("#q", "")
        page.dispatch_event("#q", "input")
        page.wait_for_timeout(500)


def s_open(page):
    # j/k through the list with the reader open: an entry every 150ms
    page.evaluate("select(st.view[0].id)")
    page.wait_for_timeout(300)
    page.evaluate("__perf.start()")
    for _ in range(40):
        page.evaluate("move(1)")
        page.wait_for_timeout(150)


def s_morph(page):
    # the view transitions (docs/design/motion.md): a row tapped open, the
    # pane growing out of it; closed again (its row lit); a dialog swept
    # in and sunk away by Escape - the frames counted through the motion
    close = "#bBack" if page.viewport_size["width"] < 600 or page.viewport_size["height"] <= 420 else "#bClose"
    page.evaluate("__perf.start()")
    for i in range(6):
        page.click(f"#list .item >> nth={i % 4}")
        page.wait_for_timeout(350)
        page.click(close)
        page.wait_for_timeout(300)
    for _ in range(2):
        page.keyboard.press("p")
        page.wait_for_timeout(300)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)


def s_split(page):
    # the tablet's two panes (iphone-duo.md 7) at the Duo opened on its side:
    # a row tapped, the list narrowing to --splitw and the entry beside it;
    # ✕, the list full width again - the width change relays the list's rows
    page.evaluate("__perf.start()")
    for i in range(6):
        page.click(f"#list .item >> nth={i % 4}")
        page.wait_for_timeout(350)
        page.click("#bClose")
        page.wait_for_timeout(300)


def s_type(page):
    # typing into an open entry's body, a key every 80ms
    page.evaluate("st.read = false; select(st.view[0].id, true)")
    page.wait_for_timeout(400)
    page.click("#edbody")
    page.evaluate("__perf.start()")
    for ch in "the quick brown fox jumps over the lazy dog ":
        page.keyboard.type(ch)
        page.wait_for_timeout(80)


def s_palette(page):
    # open, type, close — four times, the first of which is the cold one
    for query in ("view log", "sort len", "kind task", "alog"):
        page.keyboard.press("p")
        page.wait_for_timeout(200)
        for ch in query:
            page.keyboard.type(ch)
            page.wait_for_timeout(120)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)


def s_stars_chart(page):
    # the star chart laid out from scratch over the whole journal: the layout
    # works a slice a frame, and the half-settled stars are drawn every frame
    page.evaluate("sc.mode = '2d'; openStars()")
    page.wait_for_function("sc.job", timeout=60000)
    page.evaluate("__perf.start()")
    t0 = page.evaluate("performance.now()")
    page.wait_for_function("!sc.job && sc.lay && sc.lay.labels.length", timeout=120000,
                           polling=100)
    ms = page.evaluate("performance.now()") - t0
    NOTES.append(f"       charting {page.evaluate('sc.lay.ids.length')} stars took {ms / 1000:.1f}s "
                 f"into {page.evaluate('sc.lay.labels.length')} constellations")


def s_stars_pan(page):
    # a finger dragging the finished chart about, then pinch-free zooming
    page.evaluate("sc.mode = '2d'; openStars()")
    page.wait_for_function("!sc.job && sc.lay && sc.lay.labels.length", timeout=120000,
                           polling=100)
    page.wait_for_timeout(300)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      let n = 0;
      const step = () => {
        if (n < 120) { sc.tx += n < 60 ? 6 : -6; sc.ty += 3 * Math.sin(n / 9); starDraw(); }
        else if (n < 200) starZoom(n < 160 ? 1.04 : 1 / 1.04, sc.w / 2, sc.h / 2);
        else return done();
        n++;
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    })""")


# the star chart in depth (stars3.js, docs/design/star-chart-3d.md A6):
# Chromium's WebGL here is software (swiftshader), so its GPU time is not a
# phone's - what is judged is the main thread's, as everywhere. The page is a
# file:// one, so these run with --allow-file-access-from-files (ARGS3D):
# three.js is a module, refused from file:// without it.
ARGS3D = ["--allow-file-access-from-files", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"]


def s_stars3d_setup(page):
    page.evaluate("sc.mode = '3d'; openStars()")
    page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=180000, polling=200)
    page.wait_for_timeout(300)
    NOTES.append(f"       {page.evaluate('sc.lay.ids.length')} stars in depth")


def s_stars3d_orbit(page):
    # a finger turning the chart, a pinch in and out, two fingers moving the
    # focus, a tap now and then (the pick projects every star): a frame each,
    # as the pointer handlers do it
    s_stars3d_setup(page)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      let n = 0;
      const step = () => {
        if (n < 120) sc.v3.orbit(5, 1.5 * Math.sin(n / 11));
        else if (n < 180) sc.v3.dolly(n < 150 ? 0.97 : 1 / 0.97);
        else if (n < 220) sc.v3.pan(3, n < 200 ? 2 : -2);
        else return done();
        if (n % 30 === 15) starSelect(sc.v3.pick(sc.w / 2, sc.h / 2, i => !!starEntry(sc.lay.ids[i])));
        n++;
        starRun();
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    })""")


def s_stars3d_fly(page):
    # Fly to six stars across the chart, Fit between: the card's flight
    s_stars3d_setup(page)
    page.evaluate("__perf.start()")
    for k in range(6):
        page.evaluate("i => { starSelect(i); star3Fly(i); }", (k * 977) % 4000)
        page.wait_for_timeout(750)
        if k % 2:
            page.click("#sfit")
            page.wait_for_timeout(200)


# the chart in time (docs/design/star-chart-time.md, section 3): the clock
# played at 4x for three seconds (in depth, the orbit turning), then the
# scrubber dragged across the whole play a frame a step. Starting it (the
# births worked out, the groups sorted) is in the measure, as a tap's frame.
GROW_PLAY = """starTime(true); sc.tm.speed = 4; starTimeChrome()"""
GROW_SCRUB = """() => new Promise(done => {
  let n = 0;
  sc.tm.drag = { was: true };
  const step = () => {
    if (n > 90) { sc.tm.drag = null; sc.tm.last = 0; starRun(); return done(); }
    starTimeSeek(n / 90 * STAR_T_PLAY);
    n++;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
})"""


def s_stars_grow(page):
    page.evaluate("sc.mode = '2d'; openStars()")
    page.wait_for_function("!sc.job && sc.lay && sc.lay.labels.length", timeout=120000, polling=100)
    page.wait_for_timeout(300)
    page.evaluate("__perf.start()")
    page.evaluate(GROW_PLAY)
    page.wait_for_timeout(3000)
    page.evaluate(GROW_SCRUB)
    page.wait_for_timeout(300)


def s_stars3d_grow(page):
    s_stars3d_setup(page)
    page.evaluate("__perf.start()")
    page.evaluate(GROW_PLAY)
    page.wait_for_timeout(3000)
    page.evaluate(GROW_SCRUB)
    page.wait_for_timeout(300)
    NOTES.append(f"       the clock at {page.evaluate('sc.tm.t').__round__(1)} s of {page.evaluate('STAR_T_PLAY')}, "
                 f"the orbit {'on' if page.evaluate('sc.tm.orbit') else 'off'}")


def s_course_zoom_setup(page):
    # the course map with stops and places heaped on a few spots, zoomed out
    # (the stops overlap and are spread, crsSpread; the places stay on their
    # spot) and in again, then panned: the stops are measured again at every
    # zoomend and moveend.
    # 40 places and 13 stops: Leaflet's own zoom costs ~12ms here plus
    # ~0.06ms a marker, spread or not, and is over budget by itself from
    # about 90 markers (TODO.md). Nothing leaves the machine: tiles,
    # routing and the weather are refused.
    page.route(re.compile(r"^https?://(?!lcars\.test/)"), lambda r: r.abort())
    page.evaluate("""() => {
      const pts = [];
      for (let i = 0; i < 12; i++)
        pts.push({ name: "P" + i, lat: 45.6 + (i % 4) * 0.0004, lon: 5.5 + (i >> 2) * 0.0004, stay: 0 });
      pts.push(Object.assign({}, pts[0], { name: "back" }));
      crsOpen({ id: 987654, kind: "trip", title: "perf", deleted: 0,
                content: JSON.stringify({ v: 1, depart: "2026-10-12T08:00", points: pts,
                                          legs: pts.slice(1).map(() => ({ mode: "foot_hiking" })) }) });
    }""")
    page.wait_for_function("crs.map && crs.map._loaded && crsPoiS.layer", timeout=30000)
    page.evaluate("""() => {
      crsPoiS.on.clear();
      const found = [];
      for (let i = 0; i < 40; i++)
        found.push({ lat: 45.6 + (i % 7) * 0.0003 + (i % 3) * 0.00001, lon: 5.5 + (i % 5) * 0.0003,
                     name: "place " + i, c: CRS_POI[i % CRS_POI.length] });
      crsPoiDraw(found);
      crs.map.setView([45.6006, 5.5006], 15, { animate: false });
    }""")
    page.wait_for_timeout(500)


def s_course_zoom(page):
    s_course_zoom_setup(page)
    NOTES.append("       %d markers, %d spread at zoom 15" % tuple(page.evaluate(
        "[document.querySelectorAll('.leaflet-marker-icon').length,"
        " [crs.marks, crsPoiS.layer].flatMap(l => l.getLayers()).filter(m => m._crsOff).length]")))
    page.evaluate("__perf.start()")
    # Counted in frames, not timed: Leaflet's animated zoom runs on the clock
    # (a CSS transition and a 250ms timer), so on a loaded box a run had
    # 130-250 frames, a different mix each time, and its p99 was noise. Each
    # step is a pinch instead, the way TouchZoom moves the map under a
    # finger: PINCH frames at fractional zooms (every marker placed again
    # each frame), then the snap to the whole zoom (_resetView, zoomend: the
    # spread measured again) and SETTLE frames before the next. The heavy
    # frames are the snaps and the spreads, two a step, so p99 is an order
    # statistic of those: 12 steps made it the 3rd worst of 24, which
    # swung 17-25ms on the same page. The round three times, then 20 pans:
    # 668 frames every run, p99 the 7th worst of 72.
    page.evaluate("""() => new Promise(done => {
      const map = crs.map, ZS = [14, 13, 12, 13, 14, 15, 16, 17, 18, 17, 16, 15];
      const zs = ZS.concat(ZS, ZS), PINCH = 8, SETTLE = 10, c = map.getCenter();
      let k = 0, f = 0, z0 = map.getZoom();
      const step = () => {
        if (k < zs.length) {
          if (f < PINCH) map._move(c, z0 + (zs[k] - z0) * (f + 1) / (PINCH + 1), { pinch: true, round: false });
          else if (f === PINCH) map.setView(c, zs[k], { animate: false });
          if (++f === PINCH + SETTLE) { z0 = zs[k++]; f = 0; }
        } else if (f < 20) { f++; map.panBy([f % 2 ? 60 : -60, 25], { animate: false }); }
        else return done();
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    })""")


def s_course_turn(page):
    # the same map turning heading-up (crsTurn) after a compass that swings
    # round 6 degrees a frame: every frame turns the tiles and lines, and
    # moves every upright marker and the spread (crsSpread)
    s_course_zoom_setup(page)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      meLoc.on = true; crs.north = crs.free = false;
      let k = 0;
      const step = () => {
        if (k++ > 150) { meLoc.on = false; meLoc.head = null; return done(); }
        meLoc.head = (k * 6) % 360;
        crsTurnSoon();
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    })""")


NOTES = []      # a scenario's own lines, printed before its result

def s_chat_thread(page):
    # a 200-message thread: opened, scrolled through and back, then an
    # answer streamed into its end a few words a frame, as /chat does
    page.evaluate("""() => {
      const md = i => 'Here is **what you logged** on day ' + i + ':\\n\\n- a run of ' + (i % 9 + 2) + ' km (#' + (1000 + i) +
        ')\\n- `lcars-cli` found ' + i + ' rows\\n\\n| kind | n |\\n|---|---|\\n| run | ' + i + ' |\\n\\nAnd a closing sentence, a little longer.';
      chat.msgs = [];
      // a third of the questions carry a grid of pictures (chat-dock.md 2.9):
      // three 1200x900 photos each, one picture behind them all
      const cv = document.createElement('canvas'); cv.width = 1200; cv.height = 900;
      const cx = cv.getContext('2d'), gr = cx.createLinearGradient(0, 0, 1200, 900);
      gr.addColorStop(0, '#f90'); gr.addColorStop(1, '#39f'); cx.fillStyle = gr; cx.fillRect(0, 0, 1200, 900);
      const pic = cv.toDataURL('image/jpeg', 0.8);
      const grid = i => [0, 1, 2].map(k => ({ name: 'IMG_' + i + k + '.jpg', mime: 'image/jpeg', bytes: 2400000, state: 'done',
                                               path: 'media/chat/2026/10/p' + i + k + '.jpg', url: pic }));
      for (let i = 0; i < 100; i++) {
        chat.msgs.push(Object.assign({ role: 'user', text: 'what did I do on day ' + i + '?' }, i % 3 ? {} : { files: grid(i) }));
        chat.msgs.push({ role: 'asst', parts: [{ t: 'text', s: 'Let me look.' },
          { t: 'tool', id: 't' + i, name: 'Bash', input: { command: 'lcars-cli search day ' + i }, state: 'ok' },
          { t: 'text', s: md(i) }], meta: 'claude-sonnet-5 · 4.2s · $0.012' });
      }
      openChat();
    }""")
    page.wait_for_timeout(600)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      const l = document.querySelector('.chth .chlog') || document.querySelector('#chatlog');
      l.scrollTop = 0; let n = 0;
      const step = () => {
        if (n++ < 240) { l.scrollTop += n <= 120 ? 160 : -160; requestAnimationFrame(step); } else done();
      };
      requestAnimationFrame(step);
    })""")
    page.evaluate("""() => new Promise(done => {
      const l = document.querySelector('.chth .chlog') || document.querySelector('#chatlog');
      l.scrollTop = l.scrollHeight;
      chat.msgs.push({ role: 'user', text: 'and the whole month?' });
      const m = { role: 'asst', parts: [], live: true };
      chat.msgs.push(m); chat.busy = true;
      chatEvent(m, { type: 'stream_event', event: { type: 'content_block_start', content_block: { type: 'text', text: '' } } });
      let n = 0;
      const step = () => {
        if (n++ < 300) {
          for (let k = 0; k < 3; k++)
            chatEvent(m, { type: 'stream_event', event: { type: 'content_block_delta',
                           delta: { type: 'text_delta', text: (n % 40 ? 'word ' : '\\n\\n- a point ') } } });
          chatPaint(); requestAnimationFrame(step);
        } else { m.live = false; chat.busy = false; chatPaint(); done(); }
      };
      requestAnimationFrame(step);
    })""")


def s_eng_thread(page):
    # an engineer's 200-message transcript on screen, a poll's worth of new
    # lines folded in and drawn every frame (deb's page had no such thread:
    # there it only waits)
    if not page.evaluate("typeof engThread === 'function'"):
        page.wait_for_timeout(4000)
        return
    page.evaluate("""() => {
      const t = engThread('perf-a1b', 'Lieutenant Perf'), evs = [];
      for (let i = 0; i < 100; i++) {
        evs.push({ r: 'me', t: 'change number ' + i + ', please' });
        evs.push({ r: 'tool', t: 'Read lcars-ui/index.html' }, { r: 'tool', t: '$ make check' });
        evs.push({ r: 'text', t: 'Done: **change ' + i + '** is in, built clean.\\n\\n- the list\\n- the thread\\n\\n`run.sh` passed.' });
      }
      engFold(t.eng, evs);
      t.eng.off = 1; t.eng.st = { status: 'working' };
      chatsOpen(t.id);
      engStop();          // no server here: the frames below are the poll's
    }""")
    page.wait_for_timeout(600)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      const l = document.querySelector('.chth .chlog'); l.scrollTop = 0; let n = 0;
      const step = () => {
        if (n++ < 240) { l.scrollTop += n <= 120 ? 160 : -160; requestAnimationFrame(step); } else done();
      };
      requestAnimationFrame(step);
    })""")
    page.evaluate("""() => new Promise(done => {
      const t = chat, l = document.querySelector('.chth .chlog'); l.scrollTop = l.scrollHeight; let n = 0;
      const step = () => {
        if (n++ < 200) {
          engFold(t.eng, n % 5 ? [{ r: 'text', t: 'a line ' + n }] : [{ r: 'tool', t: '$ step ' + n }]);
          chatDraw(); requestAnimationFrame(step);
        } else done();
      };
      requestAnimationFrame(step);
    })""")


def s_rooms_room(page):
    # a room (docs/design/rooms.md 6; in the chats' mount since chat-rebuild
    # 5.6's 6b, #rmlog before it, kept for main's page): 2000 crew_msg rows,
    # a third of them long reports folded at 12 lines, opened and scrolled
    # through and back; then a poll's rows landing every few frames, and
    # Earlier pressed twice (main's page has no rooms: there it only waits)
    if not page.evaluate("typeof openRooms === 'function'"):
        page.wait_for_timeout(4000)
        return
    page.evaluate("""async () => {
      localStorage.setItem('lcars.deck.engkey', JSON.stringify('k'));
      if (typeof feat !== 'undefined' && feat.map) feat.map.set('engineers', { on: true, needs: [] });
      const top = st.all.reduce((m, e) => Math.max(m, e.id), 0), at = '2026-10-20 10:00:00', rows = [];
      rows.push({ id: top + 1, kind: 'crew_room', title: 'Deck redesign', content: 'id:: deck\\nby:: captain', done_bool: 0,
                  deleted: 0, created_at_utc: at, last_modified_at_utc: at });
      const who = ['captain', 'no1', 'perf-a1b', 'ship'];
      for (let i = 0; i < 2000; i++) {
        const f = who[i % 4], to = f === 'no1' ? 'perf-a1b' : f === 'captain' ? 'no1' : '';
        const body = f === 'perf-a1b' && i % 3 === 2
          ? 'Report: change ' + i + ' is in.\\n\\n' + Array.from({ length: 30 }, (_, k) => '- **step ' + k + '** of it, `run.sh` passed').join('\\n')
          : f === 'ship' ? '[deploy finished] perf-a1b: deployed as 0.1.' + i : 'Message ' + i + ' about the **chairs**, and the table.';
        rows.push({ id: top + 2 + i, kind: 'crew_msg', title: f + ' → ' + (to ? to + ' ' : '') + '#deck: ' + body.split('\\n')[0].slice(0, 90),
                    content: (to && to !== 'no1' ? 'to:: ' + to : 'room:: deck') + '\\n' + body, done_bool: i > 1990 ? 0 : 1,
                    deleted: 0, created_at_utc: at, last_modified_at_utc: at });
      }
      for (const r of rows) st.byId.set(r.id, r);
      st.all = rows.slice().reverse().concat(st.all);
      rm.gen++;
      await openRooms('deck');
      rmStop();           // no server here: the frames below are the poll's
    }""")
    page.wait_for_timeout(800)
    page.evaluate("__perf.start()")
    page.evaluate("""() => new Promise(done => {
      const l = document.querySelector('#rmlog') || document.querySelector('.chth .chlog'); l.scrollTop = 0; let n = 0;
      const step = () => {
        if (n++ < 240) { l.scrollTop += n <= 120 ? 160 : -160; requestAnimationFrame(step); } else done();
      };
      requestAnimationFrame(step);
    })""")
    page.evaluate("""() => new Promise(done => {
      const l = document.querySelector('#rmlog') || document.querySelector('.chth .chlog'); l.scrollTop = l.scrollHeight; let n = 0, id = st.all[0].id;
      const step = () => {
        if (n++ < 200) {
          if (n % 10 === 0) {
            rmLand([{ id: ++id, kind: 'crew_msg', title: 'perf-a1b → #deck: a line ' + n, content: 'room:: deck\\na line ' + n,
                      done_bool: 1, deleted: 0, created_at_utc: '2026-10-20 10:00:00', last_modified_at_utc: '2026-10-20 10:00:00' }]);
            rmPaint();
          }
          if (n === 80 || n === 140) { const b = document.querySelector('[data-rmearlier], .chth .chlog [data-earlier]'); if (b) b.click(); }
          requestAnimationFrame(step);
        } else done();
      };
      requestAnimationFrame(step);
    })""")


def s_planner(page):
    # the planner (docs/design/planner.md 8): its blocks given to 400 rows here
    # (the synthetic journal has none), then opened, paged a year on and back,
    # through its five zooms, a block dragged, and a kind's chip off and on:
    # each a whole paint but the drag, one element per snap.
    # A page without one (main's, before it shipped) has nothing to measure.
    if not page.evaluate("typeof openPlanner === 'function'"):
        page.wait_for_timeout(4000)
        return
    page.evaluate("""() => { const td = calToday();
        st.all.slice(0, 400).forEach((e, i) => { const a = calShiftDays(td, (i * 37) % 900 - 300);
          e.start_date = fmtUtc(calDate(a)); e.end_date = fmtUtc(new Date(calDate(calShiftDays(a, 1 + i % 60)).getTime() + 86399e3)); }); }""")
    page.evaluate("openPlanner('quarter')")
    page.wait_for_timeout(400)
    for k in ("]", "]", "]", "]", "[", "[", "[", "[", "1", "2", "4", "5", "3", "t"):
        page.keyboard.press(k)
        page.wait_for_timeout(250)
    # a block held and dragged (slice 3): one element drawn per snap, nothing
    # written; Escape lets it go where it was
    bb = page.evaluate("""(() => { const b = [...document.querySelectorAll('#plbody .plb')].find(b => {
        const r = b.getBoundingClientRect(); return r.width > 20 && r.top > 0 && r.bottom < innerHeight
          && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b; });
      if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()""")
    # main's page before the drags (the comparison's) has none to measure: a press there is a tap
    if not page.evaluate("typeof planDragEnd === 'function'"):
        bb = None
    if bb:
        page.mouse.move(*bb)
        page.mouse.down()
        for i in range(1, 25):
            page.mouse.move(bb[0] + i * 5, bb[1])
            page.wait_for_timeout(16)
        page.keyboard.press("Escape")
        page.mouse.up()
        page.wait_for_timeout(250)
    for _ in range(2):
        page.click("#plkinds .kc[data-k]")
        page.wait_for_timeout(250)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)


def s_planner_pan(page):
    # the planner's time pan (docs/design/planner.md 4, 6): a finger on the
    # chart, real touches through the compositor (CDP), dragging time slowly
    # back and forth - the tracks moved by a transform, nothing laid out -
    # then a flick each way, gliding to the edge of what is drawn, laid out
    # again at rest. The same 400 blocks as "planner". A page without the
    # pan (main's before it) has only a still chart to measure.
    if not page.evaluate("typeof openPlanner === 'function'"):
        page.wait_for_timeout(4000)
        return
    page.evaluate("""() => { const td = calToday();
        st.all.slice(0, 400).forEach((e, i) => { const a = calShiftDays(td, (i * 37) % 900 - 300);
          e.start_date = fmtUtc(calDate(a)); e.end_date = fmtUtc(new Date(calDate(calShiftDays(a, 1 + i % 60)).getTime() + 86399e3)); }); }""")
    page.evaluate("openPlanner('quarter'); $('#plbody').scrollTop = 0")
    page.wait_for_timeout(400)
    c = page.evaluate("""(() => { const r = document.querySelector('#plbody .plband .plclip, #plbody .plband .pltrack').getBoundingClientRect();
      return [r.left + r.width * 0.75, r.top + 12, r.left + r.width * 0.25]; })()""")
    cdp = page.context.new_cdp_session(page)
    def tp(kind, x=None):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": c[1]}]})
        page.wait_for_timeout(16)
    x = c[0]
    tp("touchStart", x)
    for i in range(60):                 # 4px a frame, left then right, held to what is drawn
        x += -4 if i < 30 else 4
        tp("touchMove", x)
    page.wait_for_timeout(120)
    tp("touchEnd")
    page.wait_for_timeout(300)
    for x0, d in ((c[0], -30), (c[2], 30)):     # a flick each way: a glide, laid out again at rest
        tp("touchStart", x0)
        for i in range(1, 7):
            tp("touchMove", x0 + d * i)
        tp("touchEnd")
        page.wait_for_timeout(2600)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)


def s_times_drag(page):
    # the time sheet's slider (entry-time-nudge, design.md 2.3): an entry
    # given 09:10-10:00 in memory, its sheet opened from the reader, Start's
    # fine slider held and moved 60 steps a frame apart, then let go: each
    # move one paint of the sheet and the header, and nothing asked of the
    # server while it is held (the burst's write waits for the release).
    # A page without the sheet (main's, before it) has nothing to measure.
    if not page.evaluate("typeof openTimes === 'function'"):
        page.wait_for_timeout(2500)
        return
    page.evaluate("""() => { const e = st.view[0], d = new Date(); d.setHours(9, 10, 0, 0);
        e.start_date = fmtUtc(d); e.end_date = fmtUtc(new Date(d.getTime() + 50 * 60000));
        select(e.id); setRead(true); openTimes(e); }""")
    page.wait_for_timeout(400)
    b = page.locator("#rs_fine").bounding_box()
    x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    asked = []
    page.on("request", lambda r: asked.append(r.url) if "/entries" in r.url else None)
    cdp = page.context.new_cdp_session(page)
    def tp(kind, px=None):              # a finger, through the compositor as planner-pan's
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if px is None else [{"x": px, "y": y}]})
        page.wait_for_timeout(16)
    tp("touchStart", x)
    for i in range(1, 61):              # out to the left and most of the way back
        tp("touchMove", x - b["width"] * 0.4 * (i if i <= 30 else 70 - i) / 30)
        if i == 30:                     # held still past the burst's wait: only the pointer hold (ts.held) keeps it unsent
            page.wait_for_timeout(900)
    held, moved = list(asked), page.evaluate("ts.draft.start_date !== ts.began.start_date")
    tp("touchEnd")
    page.wait_for_timeout(1000)
    if held:
        raise RuntimeError(f"times-drag: {len(held)} request(s) to /entries while held: {held[:3]}")
    if not moved:
        raise RuntimeError("times-drag: the drag never moved the start")
    NOTES.append(f"       no request while held; {len(asked)} after the release")


def s_layout_switch(page):
    # the pane's switch (docs/design/views-as-layouts.md 6): Tasks drawn in the
    # pane and the List again, Month's and Media's sheets from their segments
    # and shut, twice (the first the cold one: the task index, the calendar's).
    # A page without the switch (main's, before it shipped) opens the same
    # views by their keys, as sheets, so the two are measured doing the same
    # work: a sheet that was slow to open before the switch is judged as that.
    if page.evaluate("typeof showAs === 'function'"):
        steps = ("tasks", "list", "month", None, "media", None, "tasks", "list")
    else:
        steps = ("t", None, "M", None, "i", None, "t", None)
    for _ in range(2):
        for seg in steps:
            if seg is None:
                page.keyboard.press("Escape")
            elif len(seg) == 1:
                page.keyboard.press(seg)
            else:
                # a phone upright draws the switch as its lit tab alone, a
                # pill: a press on it first shows the five (on main's page
                # every tab is drawn, and the pick is the one tap it was)
                if not page.is_visible(f'#laysw [data-v="{seg}"]'):
                    page.tap("#laysw .on")
                page.tap(f'#laysw [data-v="{seg}"]')
            page.wait_for_timeout(350)


SCENARIOS = [
    ("idle", s_idle, PHONE),
    ("idle-desktop", s_idle, DESKTOP),     # the ambient animations, at rest
    ("scroll", s_scroll, PHONE),
    ("scroll-up", s_scroll_up, PHONE),
    ("rail", s_rail, PHONE),
    ("search", s_search, PHONE),
    ("open", s_open, PHONE),
    ("morph", s_morph, PHONE),
    ("morph-desktop", s_morph, DESKTOP),
    ("split", s_split, DUO_IN_L),
    ("type", s_type, PHONE),
    ("palette", s_palette, DESKTOP),
    ("scroll-desktop", s_scroll, DESKTOP),
    ("stars-chart", s_stars_chart, PHONE),
    ("stars-pan", s_stars_pan, PHONE),
    ("stars3d-orbit", s_stars3d_orbit, PHONE),
    ("stars3d-fly", s_stars3d_fly, PHONE),
    ("stars-grow", s_stars_grow, PHONE),
    ("stars3d-grow", s_stars3d_grow, PHONE),
    ("course-zoom", s_course_zoom, PHONE),
    ("course-turn", s_course_turn, PHONE),
    ("chat-thread", s_chat_thread, PHONE),
    ("eng-thread", s_eng_thread, PHONE),
    ("rooms-room", s_rooms_room, PHONE),
    ("planner", s_planner, PHONE),
    ("planner-pan", s_planner_pan, PHONE),
    ("layout-switch", s_layout_switch, PHONE),
    ("times-drag", s_times_drag, PHONE),
]


def hot(prof, top=12):
    """Self time per function over the scenario, heaviest first."""
    nodes = {n["id"]: n["callFrame"] for n in prof["nodes"]}
    acc = {}
    for sid, dt in zip(prof["samples"], prof["timeDeltas"]):
        f = nodes[sid]
        k = f"{f['functionName'] or '(anonymous)'}:{f['lineNumber'] + 1}"
        acc[k] = acc.get(k, 0) + dt / 1000
    return sorted(acc.items(), key=lambda kv: -kv[1])[:top]


def run(p, name, fn, viewport, rows, throttle, profile=False, url=PAGE):
    browser = p.chromium.launch(headless=True, args=ARGS3D if name.startswith("stars3d") else [])
    try:
        ctx = browser.new_context(viewport=viewport, has_touch=viewport is PHONE,
                                  is_mobile=viewport is PHONE)
        ctx.route(BASE + "/**", serve(rows))
        ctx.add_init_script(
            "localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));"
            % BASE + RECORDER)
        page = ctx.new_page()
        if throttle > 1:
            ctx.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": throttle})
        page.goto(url)
        page.wait_for_function("st.all.length >= %d && !st.loading && !st.bodies" % len(rows),
                               timeout=120000)
        page.wait_for_timeout(1000)          # the boot's own tail (heatmap, sync)
        cdp = ctx.new_cdp_session(page)
        if profile:
            cdp.send("Profiler.enable")
            cdp.send("Profiler.setSamplingInterval", {"interval": 200})
            cdp.send("Profiler.start")
        trace = Trace(browser)
        page.evaluate("__perf.start()")
        del NOTES[:]
        fn(page)
        wall = page.evaluate("__perf.stop()")
        work = frame_work(trace.stop(page))
        r = stats(work, FRAME_BUDGET_MS)
        r["wall"] = stats(wall, 1000 / 60 * 1.5)
        r["work"] = work
        r["nodes"] = page.evaluate("document.getElementsByTagName('*').length")
        r["notes"] = list(NOTES)
        if profile:
            r["hot"] = hot(cdp.send("Profiler.stop")["profile"])
        return r
    finally:
        browser.close()


# ---------- the cold load ----------
COLD_RUNS = 3
COLD_SLOWER = 1.3      # the boot's own spread on the VPS, run to run, is ~15%
COLD_SLOWER_MS = 150
COLD_TIMER = """
window.__load = { first: 0 };
new MutationObserver((m, o) => {
  if (document.querySelector('#list .item')) { __load.first = performance.now(); o.disconnect(); }
}).observe(document, { childList: true, subtree: true });
"""


def boot(p, rows, url=PAGE):
    """One cold boot through /dump at a phone's size: (first list paint, the
    load's end) in ms from navigation."""
    browser = p.chromium.launch(headless=True)
    try:
        ctx = browser.new_context(viewport=PHONE, has_touch=True, is_mobile=True)
        ctx.route(BASE + "/**", serve(rows, dump=True))
        ctx.add_init_script(
            "localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % BASE
            + COLD_TIMER)
        page = ctx.new_page()
        page.goto(url)
        page.wait_for_function("st.all.length >= %d && !st.loading && !st.bodies" % len(rows),
                               timeout=120000)
        done = page.evaluate("performance.now()")
        return page.evaluate("__load.first"), done
    finally:
        browser.close()


def coldload(nrows, url=PAGE):
    """The boot with REPORTS reports against the boot without, alternating.
    Returns (passed, the line to print)."""
    import gzip
    plain = journal(nrows)
    reps = with_reports(plain)
    cut = json.dumps([report_cut(r) for r in reps]).encode()
    whole = json.dumps(reps).encode()
    res = {"none": [], "reports": []}
    with sync_playwright() as p:
        for k in range(COLD_RUNS):
            for which in (("none", "reports") if k % 2 == 0 else ("reports", "none")):
                res[which].append(boot(p, plain if which == "none" else reps, url))
    med = {w: (median([f for f, _ in r]), median([d for _, d in r])) for w, r in res.items()}
    (f0, d0), (f1, d1) = med["none"], med["reports"]
    ok = f1 <= f0 * COLD_SLOWER + COLD_SLOWER_MS and d1 <= d0 * COLD_SLOWER + COLD_SLOWER_MS
    kb = lambda b: f"{len(gzip.compress(b, 6)) // 1024} KB"
    return ok, (f"{'ok' if ok else 'OVER':4s} {'coldload':15s} first paint {f0:.0f} -> {f1:.0f}ms, "
                f"loaded {d0:.0f} -> {d1:.0f}ms with {REPORTS} reports (medians of {COLD_RUNS}); "
                f"/dump gzipped {kb(cut)} (whole bodies: {kb(whole)})")


def one(job):
    """A scenario in a process of its own (--jobs): its own driver, its own
    Chromium, the same journal (journal() is deterministic)."""
    name, nrows, throttle, profile, url = job
    fn, vp = next((f, v) for n, f, v in SCENARIOS if n == name)
    with sync_playwright() as p:
        return run(p, name, fn, vp, journal(nrows, variables=True), throttle, profile, url)


# ---------- judging: the box's noise, and a baseline ----------
# One run's p99 is about the 4th-worst of 300 frames, and on the VPS
# the heaviest frames of scroll-up, scroll-desktop and course-zoom (a window
# of rows going in above, Leaflet's zoom) cost 14-20ms of CPU run to run on
# one core, 12-19 on four, on the very same page: memory pressure, swap and whatever else the box is
# doing move them all together. The budget line runs through that spread, so
# an unchanged page failed most runs and every engineer had to prove it was
# not theirs. Two things keep the verdict about the page:
#
# - a scenario over budget is run REPEAT more times and judged by the median
#   of their p99s: one unlucky run does not fail it (and the run that was
#   over is not counted, being picked for coming out high);
# - between those runs the same scenario runs REPEAT times on the baseline
#   page (lcars-ui/ as committed at the merge-base with main, where an
#   engineer's work lands; --base or PERF_BASE to choose), so both see the
#   same box. Over budget, and no slower than the baseline by more than
#   SLOWER and SLOWER_MS, passes and is named as over on the baseline too:
#   that is not this change's doing (TODO.md tracks those). Slower fails.
#
# The budget itself is not raised: a scenario in it on the baseline fails as
# soon as a change takes it over, by the median of three; and where every
# scenario is in budget with room (a laptop), nothing is run twice.
REPEAT = 3
# The page against itself (6 runs of each of the three, every split into 3
# and 3, VPS, 2026-10-11): medians of p99 differed by up to 14%; through
# this very comparison (--compare --base HEAD), scroll-up and scroll-desktop
# by up to 7%. A change must cost more than that and a millisecond more to
# be blamed - on a 17ms scenario, about 21%.
SLOWER = 1.15
SLOWER_MS = 1.0
INVALID = float("inf")      # a run that measured nothing (frames < 20)


def score(r):
    return r["p99"] if r["frames"] >= 20 else INVALID


def median(xs):
    s = sorted(xs)
    return s[len(s) // 2]


def base_ref(ref):
    """The baseline commit: (label, sha), or (why not, None)."""
    import subprocess
    root = HERE.parent.parent
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    for want in ([ref] if ref else ["main", "origin/main", "HEAD"]):
        mb = git("merge-base", "HEAD", want)
        if mb.returncode == 0:
            break
    else:
        return f"no baseline: {ref or 'main'} is not a commit here", None
    sha = mb.stdout.strip()
    return (want if git("rev-parse", want).stdout.strip() == sha else f"{want} ({sha[:8]})"), sha


def base_page(sha):
    """lcars-ui/ at sha, unpacked into a temp dir: (the index.html url, the
    dir), or (None, why not)."""
    import shutil
    import subprocess
    import killclean  # its scratch goes when the run is killed
    root = HERE.parent.parent
    d = killclean.mkdtemp(prefix="lcars-perf-base-")
    arc = subprocess.Popen(["git", "-C", str(root), "archive", sha, "lcars-ui"], stdout=subprocess.PIPE)
    ok = subprocess.run(["tar", "-x", "-C", d, "--exclude", "lcars-ui/test"], stdin=arc.stdout).returncode == 0
    arc.stdout.close()
    if arc.wait() != 0 or not ok:
        shutil.rmtree(d, ignore_errors=True)
        return None, f"no baseline: git archive {sha[:8]} failed"
    return (pathlib.Path(d) / "lcars-ui" / "index.html").as_uri(), d


# ---------- the comparison's cost: what need not be run again ----------
# A scenario over budget costs REPEAT runs of the page and REPEAT of the
# baseline, ~3 minutes on the one-core VPS (~1 on 4 cores); course-zoom was over on deb
# every run, and scroll-up, scroll-desktop and eng-thread often, so half a
# full run's perf could be comparisons (docs/ops/engineer-time.md). Two
# things are not run again, and the output says which:
#
# - a scenario this change cannot reach, by test/changed.py's map from the
#   page's sections to the scenarios (the same map as run.sh --changed): it
#   is over budget on the baseline's code, not this change's, so it is
#   named as such and not judged. One the change can reach is always run
#   again, page and baseline, and judged as before.
# - the baseline's own numbers, when this box has measured that same
#   baseline (lcars-ui/'s tree at the commit), with this perf.py, journal
#   size, throttle, Chromium and core count, in the last BASE_KEEP_DAYS:
#   then only the page runs again. The ABBA order is lost for those - the
#   baseline was measured at another time - so the reused numbers are said
#   with their age; --fresh (PERF_FRESH=1) measures both again.
BASE_CACHE = pathlib.Path(os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache") / "lcars-perf" / "baseline.json"
BASE_KEEP_DAYS = 7


def reachable(ref):
    """The scenarios the change against ref can reach (test/changed.py), or
    None for all of them (or when that cannot be told)."""
    try:
        sys.path.insert(0, str(HERE))
        import changed
        _, ch = changed.worktree_changes(ref or "main")
        st, only, _, _ = changed.select(ch, (HERE.parent / "index.html").read_text(encoding="utf-8").split("\n"))
    except Exception:  # noqa: BLE001 - no git, no main: every scenario is reachable
        return None
    if not st["perf"]:
        return set()
    return set(only) if only else None


def base_key(sha, rows, throttle):
    import hashlib
    import importlib.metadata
    import subprocess
    tree = subprocess.run(["git", "-C", str(HERE.parent.parent), "rev-parse", f"{sha}:lcars-ui"],
                          capture_output=True, text=True).stdout.strip()
    if not tree:
        return None
    me = hashlib.sha1(pathlib.Path(__file__).read_bytes()).hexdigest()[:12]
    return f"{tree}/perf {me}/rows {rows}/throttle {throttle}/playwright {importlib.metadata.version('playwright')}" \
           f"/{os.cpu_count()} cores/{os.uname().nodename}"


def base_cache():
    try:
        c = json.loads(BASE_CACHE.read_text())
    except (OSError, ValueError):
        return {}
    now = datetime.datetime.now().timestamp()
    return {k: v for k, v in c.items() if now - v.get("at", 0) < BASE_KEEP_DAYS * 86400}


def base_known(key, name):
    """(the baseline's kept scores of scenario name, when) or None"""
    e = base_cache().get(key) if key else None
    runs = (e or {}).get("runs", {}).get(name)
    return (runs, e["runs_at"][name]) if runs and len(runs) >= REPEAT else None


def base_keep(key, name, scores):
    if not key or not scores or INVALID in scores:
        return
    c = base_cache()
    e = c.setdefault(key, {"runs": {}, "runs_at": {}})
    now = datetime.datetime.now().timestamp()
    e["at"], e["runs"][name], e["runs_at"][name] = now, scores, now
    try:
        BASE_CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = BASE_CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(c))
        tmp.replace(BASE_CACHE)
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("only", nargs="*")
    ap.add_argument("--rows", type=int, default=4000)
    ap.add_argument("--throttle", type=float, default=1)
    # Scenarios at once, each in its own Chromium. What is judged is main-
    # thread CPU time, which other processes on other cores do not add to: 4
    # at once gave p99s inside the spread of two sequential runs, and the same
    # frame counts. Two cores a scenario: the 4-core VPS runs two at a time.
    ap.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 1) // 2)),
                    help="scenarios run at once, each in its own Chromium (default: cores/2, at most 4)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--profile", action="store_true",
                    help="print each scenario's heaviest functions (line = index.html's script)")
    ap.add_argument("--base", default=os.environ.get("PERF_BASE", ""),
                    help="the commit a scenario over budget is compared with (default: the merge-base "
                         "with main); 'none' judges by the budget alone")
    ap.add_argument("--compare", action="store_true",
                    help="judge every scenario as if it were over budget: repeats and the baseline "
                         "(to see the comparison itself, or the noise of a page against itself)")
    ap.add_argument("--once", action="store_true",
                    help="one run a scenario, judged by the budget alone (no repeats, no baseline)")
    ap.add_argument("--fresh", action="store_true", default=os.environ.get("PERF_FRESH") == "1",
                    help="measure the baseline again even when its numbers are kept, and rerun a scenario "
                         "over budget even when this change cannot reach it (PERF_FRESH=1)")
    a = ap.parse_args()
    rows = journal(a.rows, variables=True)
    picked = [s for s in SCENARIOS if not a.only or s[0] in a.only]
    out, over, excused, unreached = {}, [], [], []
    if not a.only or "coldload" in a.only:
        cold_ok, cold_line = coldload(a.rows)
        print(cold_line, flush=True)
        if not cold_ok:
            over.append("coldload")

    def measure(jobs, profile=False):
        """[(scenario, page url)] -> their results, in that order."""
        if a.jobs > 1 and len(jobs) > 1:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(min(a.jobs, len(jobs))) as pool:
                return list(pool.map(one, [(n, a.rows, a.throttle, profile, u) for n, u in jobs]))
        res = []
        with sync_playwright() as p:
            for n, u in jobs:
                fn, vp = next((f, v) for m, f, v in SCENARIOS if m == n)
                res.append(run(p, n, fn, vp, rows, a.throttle, profile, u))
        return res

    def line(name, r, verdict):
        wl = r["wall"]
        print(f"{verdict:4s} {name:15s} frames={r['frames']:4d} "
              f"main-thread p50={r['p50']:5.1f} p99={r['p99']:6.1f} max={r['max']:6.1f}ms "
              f"over={r['over']} elements={r['nodes']}  |  wall p99={wl['p99']:5.1f} dropped={wl['over']}",
              flush=True)

    first = measure([(n, PAGE) for n, _, _ in picked], a.profile)
    again = []
    for (name, _, _), r in zip(picked, first):
        out[name] = r
        for ln in r.get("notes", []):
            print(ln, flush=True)
        # a scenario that measured nothing has proved nothing
        bad = score(r) > FRAME_BUDGET_MS
        line(name, r, ("OVER" if a.once else "over") if bad else "ok")
        for fnm, ms in r.get("hot", []):
            print(f"       {ms:8.1f}ms  {fnm}")
        if bad and a.once:
            over.append(name)
        elif bad or a.compare:
            again.append(name)

    base, tmp, key, label, kept = None, None, None, "no baseline (--base none)", {}
    if again:
        sha = None
        if a.base != "none":
            label, sha = base_ref(a.base)
        if sha and not a.compare and not a.fresh:
            reach = reachable(a.base)
            unreached = [n for n in again if reach is not None and n not in reach]
            again = [n for n in again if n not in unreached]
            key = base_key(sha, a.rows, a.throttle)
            kept = {n: k for n in again if (k := base_known(key, n))}
        elif sha:
            key = base_key(sha, a.rows, a.throttle)
        for n in unreached:
            print(f"ok   {n:15s} p99 {score(out[n]):.1f}ms, over budget once; this change does not reach it "
                  f"(test/changed.py): not run again, not judged", flush=True)
        if sha and any(n not in kept for n in again):
            base, tmp = base_page(sha)
            if not base:
                label = tmp
                tmp = None
        if again:
            said = []
            if kept:
                said.append(f"{label}'s numbers kept for {', '.join(kept)}")
            if base and any(n not in kept for n in again):
                said.append(f"against {label}'s page run as often, in turn")
            print(f"again: {', '.join(again)}{'' if a.compare else ' over budget once'}; {REPEAT} more runs each, judged by the median"
                  + (", " + "; ".join(said) if said else f" ({label})"), flush=True)
    try:
        for name in again:
            # REPEAT fresh runs of each, page and baseline in the order
            # ABBA ABBA..., so neither always runs first, right after the
            # other's Chromium has gone, and a box that slows down or speeds
            # up over the minutes this takes moves both the same way. The
            # first run is not one of them: it is here because it came out
            # high, and counting it put the page above itself (an unchanged
            # page was once judged 43% slower than deb). With the
            # baseline's numbers kept, only the page runs.
            known = kept.get(name)
            order = [(PAGE, base), (base, PAGE)] if base and not known else [(PAGE,)]
            jobs = [(name, u) for k in range(REPEAT) for u in order[k % len(order)]]
            res = measure(jobs)
            mine_r = [r for (_, u), r in zip(jobs, res) if u == PAGE]
            theirs_s = [score(r) for (_, u), r in zip(jobs, res) if u != PAGE]
            if theirs_s:
                base_keep(key, name, theirs_s)
            mine = median([score(r) for r in mine_r])
            ps = " ".join(f"{score(r):.1f}" for r in mine_r)
            src = ""
            if known:
                theirs_s = known[0]
                age = (datetime.datetime.now().timestamp() - known[1]) / 3600
                src = f", kept from {age:.0f}h ago" if age >= 1 else f", kept from {age * 60:.0f}min ago"
            out[name] = dict(out[name], first=score(out[name]), runs=[score(r) for r in mine_r],
                             base=theirs_s, base_kept=bool(known))
            theirs = median(theirs_s) if theirs_s else None
            bs = " ".join(f"{x:.1f}" for x in theirs_s) + src
            if mine <= FRAME_BUDGET_MS:
                print(f"ok   {name:15s} p99 median {mine:.1f}ms of {ps}: in budget"
                      + (f" ({label} {theirs:.1f}ms of {bs})" if theirs_s else ""), flush=True)
                continue
            if theirs is None:
                print(f"OVER {name:15s} p99 median {mine:.1f}ms of {ps}", flush=True)
                over.append(name)
                continue
            if mine <= theirs * SLOWER + SLOWER_MS:
                print(f"ok   {name:15s} p99 median {mine:.1f}ms of {ps}: over budget, as on {label} "
                      f"({theirs:.1f}ms of {bs}): not this change", flush=True)
                excused.append(name)
            else:
                print(f"OVER {name:15s} p99 median {mine:.1f}ms of {ps}: slower than {label} "
                      f"({theirs:.1f}ms of {bs}) by {(mine / theirs - 1) * 100:.0f}%", flush=True)
                over.append(name)
    finally:
        if tmp:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
    if a.json:
        print(json.dumps(out, indent=1, default=str))
    print(f"budget: p99 main-thread <= {FRAME_BUDGET_MS:.1f}ms per frame"
          + (f"; over it on {label} as well, so not judged by it: {', '.join(excused)}" if excused else "")
          + (f"; over it once and not reached by this change, so not judged: {', '.join(unreached)}"
             if unreached else ""))
    print("RESULT:", "FAIL (" + ", ".join(over) + ")" if over else "PASS")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
