#!/usr/bin/env python3
# test/datechip.py (~30s, no server): the date chip (docs/design/date-grammar.md)
# in headless Chromium at a phone's 390px (touch) and a desk's 1280px, against
# perf.py's fake API with /caldav kept. What the behaviour suite's DOM shim
# cannot see: the underline drawn on the words the field shows (the copy laid
# over it, where a wrong font or padding would miss them), the same after the
# field has scrolled; the chip's tap leaving the focus and the keyboard in the
# field; real Backspace and Escape; a save and a capture through to DUE.
#   --shots DIR   keep a picture of each state (DIR/<size>-<state>.png)
import sys, json, re, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--shots")
args = ap.parse_args()
SHOTS = pathlib.Path(args.shots) if args.shots else None
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)

fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c:
        fails.append(msg)

class Fake:
    """perf.serve's answers, with rows and each one's kept CalDAV lines written."""
    def __init__(self, rows):
        self.rows, self.by, self.ical = rows, {r["id"]: r for r in rows}, {}
        self.base = perf.serve(rows)
        self.seq = 0
    def stamp(self):
        self.seq += 1
        return "2099-01-01 00:00:%02d" % (self.seq % 60)
    def __call__(self, route):
        rq = route.request
        path, meth = rq.url.split("?")[0], rq.method
        body = json.loads(rq.post_data) if rq.post_data else None
        c = re.search(r"/entries/(\d+)/caldav$", path)
        if c:
            n = int(c.group(1))
            if meth == "PUT":
                self.ical[n] = body["extra_ical"]
            return route.fulfill(json={"entry_id": n, "task_kind": "task", "synced": True, "list": "LCARS Tasks",
                "href": f"/caldav/calendars/tasks/lcars-{n}.ics", "uid": f"lcars-{n}@lcars", "stored": True,
                "extra_ical": self.ical.get(n, ""), "extra_vcal": "", "ics": "", "etag": f'"{n}-{self.seq}"',
                "last_modified_at_utc": self.by[n]["last_modified_at_utc"]})
        m = re.search(r"/entries/(\d+)$", path)
        if m and meth in ("PUT", "PATCH"):
            r = self.by[int(m.group(1))]
            r.update({k: v for k, v in body.items() if k not in ("id", "last_modified_at_utc", "if_modified")})
            r["last_modified_at_utc"] = self.stamp()
            return route.fulfill(json={"ok": True})
        if meth == "POST" and path.endswith("/entries"):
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

# Where the field's own text puts the phrase, against where the copy's <u> is:
# the text measured in the field's font, from its padding and its scroll.
UNDER = """([field, line]) => {
  const el = document.querySelector(field), m = document.querySelector(line), u = m.querySelector('u');
  const cs = getComputedStyle(el), r = el.getBoundingClientRect(), ur = u.getBoundingClientRect(), mr = m.getBoundingClientRect();
  const c = document.createElement('canvas').getContext('2d');
  c.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  c.letterSpacing = cs.letterSpacing === 'normal' ? '0px' : cs.letterSpacing;
  const before = el.value.slice(0, el.value.length - u.textContent.length - (el.value.length - el.value.lastIndexOf(u.textContent) - u.textContent.length));
  const want = r.left + parseFloat(cs.borderLeftWidth) + parseFloat(cs.paddingLeft) + c.measureText(before).width - el.scrollLeft;
  return { want, got: ur.left, dl: Math.abs(mr.left - r.left), dt: Math.abs(mr.top - r.top), dw: Math.abs(mr.width - r.width),
           wide: document.documentElement.scrollWidth - innerWidth, text: u.textContent,
           mid: ur.top + ur.height / 2 >= r.top && ur.top + ur.height / 2 <= r.bottom };
}"""
HIT = """sel => { const b = document.querySelector(sel), r = b.getBoundingClientRect(), s = getComputedStyle(b, '::before');
  return { h: r.height + 2 * Math.max(0, -parseFloat(s.top) || 0), w: r.width }; }"""

def shot(page, size, name):
    if SHOTS:
        page.screenshot(path=str(SHOTS / f"{size}-{name}.png"))

def under(page, size, what, field, line, words):
    u = page.evaluate(UNDER, [field, line])
    ok(u["text"] == words, f"{size}: {what}: the underline is on {words!r}  ({u['text']!r})")
    ok(abs(u["want"] - u["got"]) < 1.5, f"{size}: {what}: it starts where the field draws them  ({u['got']:.1f}, {u['want']:.1f})")
    ok(u["dl"] < 1 and u["dt"] < 1 and u["dw"] < 1, f"{size}: {what}: the copy lies over the field")
    ok(u["mid"], f"{size}: {what}: inside the field's height")
    ok(u["wide"] <= 0, f"{size}: {what}: the page is no wider than the screen")

def walk(browser, size, w, h, touch):
    rows = perf.journal(300)
    rows[0].update(kind="task", title="Ring Bob", content="", deleted=0, done_bool=0)
    fake = Fake(rows)
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=touch)
    ctx.route(perf.BASE + "/**", fake)
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(perf.PAGE)
    page.wait_for_function("st.all.length >= 300 && !st.loading", timeout=30000)
    page.wait_for_timeout(400)
    page.evaluate("autosaveMs = 0")

    # the editor's heading
    page.evaluate(f"select({rows[0]['id']}); setRead(false)")
    page.wait_for_selector("#e_head", state="visible")
    page.fill("#e_head", "")
    page.click("#e_head")
    page.keyboard.type("Ring Bob Thursday evening")
    page.wait_for_selector("#e_date:not([hidden])")
    txt = page.inner_text("#e_date")
    ok(re.match(r"^Thu \d+ \w{3}.*, 18:00$", txt) is not None, f"{size}: the chip says the date  ({txt!r})")
    under(page, size, "the heading", "#e_head", "#e_headu", "Thursday evening")
    hit = page.evaluate(HIT, "#e_date")
    ok(hit["h"] >= 44, f"{size}: the chip's hit area is 44px tall  ({hit['h']:.0f})")
    shot(page, size, "editor-chip")
    # a long heading, scrolled: the underline goes with the text
    page.keyboard.press("Home")
    page.keyboard.type("Ring the people about the very long matter of the thing at the bank and the rest ")
    page.keyboard.press("End")
    page.wait_for_timeout(50)
    if page.evaluate("(e => e.scrollLeft)(document.querySelector('#e_head'))") > 0:
        u = page.evaluate(UNDER, ["#e_head", "#e_headu"])
        ok(abs(u["want"] - u["got"]) < 2.5, f"{size}: scrolled, the underline stays on the words  ({u['got']:.1f}, {u['want']:.1f})")
    page.fill("#e_head", "Ring Bob Thursday evening")
    page.wait_for_selector("#e_date:not([hidden])")
    # a tap: refused, the focus and the keyboard still in the field
    page.focus("#e_head")
    (page.tap if touch else page.click)("#e_date")
    ok(page.inner_text("#e_date").lower().startswith("take "), f"{size}: a tap refuses it")
    ok(page.evaluate("document.activeElement.id") == "e_head", f"{size}: the field keeps the focus")
    ok(not page.is_visible("#e_headu"), f"{size}: the underline goes")
    shot(page, size, "editor-refused")
    (page.tap if touch else page.click)("#e_date")
    ok(page.is_visible("#e_headu"), f"{size}: a second tap takes it back")
    # the real keys
    page.focus("#e_head")
    page.keyboard.press("End")
    page.keyboard.press("Backspace")
    ok(page.input_value("#e_head") == "Ring Bob Thursday evening", f"{size}: Backspace after the phrase takes no letter")
    ok(page.inner_text("#e_date").lower().startswith("take "), f"{size}: and refuses it")
    page.keyboard.press("Backspace")
    ok(page.input_value("#e_head") == "Ring Bob Thursday evenin", f"{size}: the next Backspace is one")
    page.fill("#e_head", "Ring Bob tomorrow at 9")
    page.focus("#e_head")
    page.keyboard.press("End")
    page.keyboard.press("Escape")
    ok(page.inner_text("#e_date").lower().startswith("take "), f"{size}: Escape after the phrase refuses it")
    ok(page.evaluate("document.activeElement.id") == "e_head", f"{size}: and does not let go of the field")
    # saved: DUE, the words kept
    page.fill("#e_head", "Ring Bob 12 Nov at 18:00")
    page.evaluate("save()")
    page.wait_for_function(f"!!document.querySelector('#toast') && /due /.test(document.querySelector('#toast').textContent)", timeout=5000)
    ical = fake.ical.get(rows[0]["id"], "")
    ok("DUE:" in ical and "DTSTART:" in ical, f"{size}: a save sets DUE and DTSTART  ({ical!r})")
    ok(fake.by[rows[0]["id"]]["title"] == "Ring Bob 12 Nov at 18:00", f"{size}: the words stay in the title")
    ok(not page.is_visible("#e_date"), f"{size}: the chip goes")

    # the capture line
    page.evaluate("document.querySelector('#toast').classList.remove('on')")
    page.evaluate("openCapture({kind: 'task'})")
    page.wait_for_selector("#qc_text", state="visible")
    page.click("#qc_text")
    page.keyboard.type("Pay the rent next Friday at 5 pm")
    page.wait_for_selector("#qc_date:not([hidden])")
    under(page, size, "the capture line", "#qc_text", "#qc_textu", "next Friday at 5 pm")
    shot(page, size, "capture-chip")
    (page.tap if touch else page.click)("#qc_date")
    ok(page.evaluate("document.activeElement.id") == "qc_text", f"{size}: the capture box keeps the focus")
    shot(page, size, "capture-refused")
    (page.tap if touch else page.click)("#qc_date")
    page.click("#qc_ok")
    # the toast's facts as the page draws them ([dots], factsSet): a span each, no dot between
    page.wait_for_function("(() => { const f = [...document.querySelectorAll('#toast .tmsg > span')].map(s => s.textContent);"
                           " return /^captured #\\d+$/.test(f[0] || '') && /^due /.test(f[1] || ''); })()", timeout=5000)
    row = next(r for r in fake.rows if r.get("content") == "Pay the rent next Friday at 5 pm")
    ok("DUE:" in fake.ical.get(row["id"], ""), f"{size}: Capture sets the due, the words kept")
    ok(not errs, f"{size}: no page error  ({errs[:2]})")
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    walk(b, "390", 390, 844, True)
    walk(b, "1280", 1280, 800, False)
    b.close()
print(f"datechip: {'FAILED, ' + str(len(fails)) if fails else 'ok'}")
sys.exit(1 if fails else 0)
