#!/usr/bin/env python3
# test/review_ui.py (~20s, no server): the weekly review in the reader
# (docs/design/weekly-review.md 2), in headless Chromium against perf.py's fake
# API at a phone and a desk: "show the weekly review" opens the newest, Previous
# and Next walk the crew_review entries, a failed run's report is passed over,
# the ends have one link, another kind none, and every step lands in the reader.
# `--shots DIR` keeps the pictures.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

shots = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

BODY = """### What you did
- Thu 5 Nov: Renew the parking space #901, Book the dentist #902
- Fri 6 Nov: Send the agenda #903

### Still open
- Try the debugger #904, Mon 9 Nov
- 6 more with no date

### Counters and measurements
- Entries: 174 (week before 169)
- Words: 2816 (week before 4479)

### Top topics and people
- Topics: Lantern 8, Harbor 2
- People: Ana 12, Theo 1

### Echoes
- 2024: a day on the ridge, in the rain #905

### What stalled
- Nothing past its date
- Linked in the weeks before, not this week: Quarry, Atlas

Wins:
Distractions:
Lessons:
"""
WEEKS = (("2026-10-11", "2026-10-12", "2026-10-18"), ("2026-10-18", "", ""), ("2026-10-25", "2026-10-19", "2026-10-25"),
         ("2026-11-01", "2026-10-26", "2026-11-01"))

def reviews(top):
    out = []
    for i, (day, mon, sun) in enumerate(WEEKS):
        title = f"Week of {mon} to {sun}" if mon else f"Review, the week · {day} · failed"
        stamp = f"{day} 19:00:12"
        out.append({"id": top + i + 1, "kind": "crew_review", "title": title, "content": BODY, "content_length": len(BODY),
                    "value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0, "created_at_utc": stamp,
                    "last_modified_at_utc": stamp, "start_date": "", "end_date": "", "classification": 0, "tags": ""})
    return out

NAV = """() => ({ title: document.querySelector('#rd_title').textContent, read: st.read,
  shown: document.querySelector('#readbody').style.display !== 'none',
  links: [...document.querySelectorAll('#rd_rev button')].map(b => b.textContent.trim()),
  hidden: document.querySelector('#rd_rev').hidden })"""
PREV, NEXT = "‹ Previous review", "Next review ›"

with sync_playwright() as p:
    rows = perf.journal(200)
    top = max(r["id"] for r in rows)
    rows = rows + reviews(top)
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("narrow", {"width": 320, "height": 640}, True),
                           ("desk", {"width": 1280, "height": 800}, False)):
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
        ctx.route(perf.BASE + "/**", perf.serve(rows))
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading", timeout=120000)
        say = lambda words: page.evaluate("w => vMatch(vWords(w), 0).cmd.fn()", words)
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        say("last week's review")
        page.wait_for_selector("#rd_rev button")
        shot = lambda name: shots and (shots.mkdir(parents=True, exist_ok=True), page.screenshot(path=str(shots / f"{name}-{vp['width']}.png")))
        shot("newest")
        s = page.evaluate(NAV)
        ok(s["title"] == "Week of 2026-10-26 to 2026-11-01" and s["read"] and s["shown"], f"{size}: the voice opens the newest in the reader  ({s['title']!r})")
        ok(s["links"] == [PREV], f"{size}: the newest has only a previous  ({s['links']})")
        tap("#rd_rev .rvprev")
        page.wait_for_function("document.querySelector('#rd_title').textContent.includes('2026-10-19')")
        s = page.evaluate(NAV)
        ok(s["links"] == [PREV, NEXT], f"{size}: one in the middle has both  ({s['links']})")
        ok(page.evaluate("document.activeElement.classList.contains('rvprev')"), f"{size}: the press leaves the focus on the same way")
        ok(page.evaluate("""() => { const a = document.querySelector('#rd_rev .rvprev'); reviewNavPaint();
          return a === document.querySelector('#rd_rev .rvprev') && document.activeElement === a; }"""), f"{size}: a repaint with nothing new keeps the links and the focus")
        # the captain fills these in by hand: three lines, never one paragraph
        tail = page.evaluate("document.querySelector('#rd_content').innerText.trim().split('\\n').slice(-3)")
        ok([t.strip() for t in tail] == ["Wins:", "Distractions:", "Lessons:"], f"{size}: the last three lines stay three  ({tail})")
        if mob:   # targets.py walks no view with a review open: the same measure, here
            hit = page.evaluate("""() => [...document.querySelectorAll('#rd_rev button')].map(el => {
              const r = el.getBoundingClientRect(), mx = r.left + r.width / 2, my = r.top + r.height / 2;
              const on = (x, y) => { const h = document.elementFromPoint(x, y); return !!h && (h === el || el.contains(h)); };
              let up = 0, dn = 0, lf = 0, rt = 0;
              while (up < 60 && on(mx, my - up - 1)) up++;
              while (dn < 60 && on(mx, my + dn + 1)) dn++;
              while (lf < 200 && on(mx - lf - 1, my)) lf++;
              while (rt < 200 && on(mx + rt + 1, my)) rt++;
              return [lf + rt + 1, up + dn + 1]; })""")
            ok(all(w >= 44 and h >= 44 for w, h in hit), f"{size}: both links' hit areas are 44px each way  ({hit})")
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(shots / f"review-{vp['width']}.png"))
            page.evaluate("document.querySelector('#rd_content').lastElementChild.scrollIntoView({block: 'center'})")
            page.screenshot(path=str(shots / f"review-end-{vp['width']}.png"))
        tap("#rd_rev .rvprev")
        page.wait_for_function("document.querySelector('#rd_title').textContent.includes('2026-10-12')")
        ok(page.evaluate(NAV)["links"] == [NEXT], f"{size}: the failed run's report is passed over, and the oldest has only a next")
        shot("oldest")
        ok(page.evaluate("document.activeElement.classList.contains('rvnext')"), f"{size}: at the end of the way the focus goes to the other link")
        say("next review")
        page.wait_for_function("document.querySelector('#rd_title').textContent.includes('2026-10-19')")
        ok(True, f"{size}: \"next review\" is the link's step")
        page.evaluate("select(st.all.find(e => e.kind !== 'crew_review' && !e.deleted).id)")
        page.wait_for_function("document.querySelector('#rd_rev').hidden")
        ok(page.evaluate(NAV)["links"] == [], f"{size}: another kind has no links")
        if shots:   # the neighbour the reviewer compares it with
            page.screenshot(path=str(shots / f"neighbour-{vp['width']}.png"))
        say("previous review")
        ok("open a weekly review first" in page.evaluate("document.body.innerText"), f"{size}: the order off a review says why")
        page.evaluate("(() => { const a = st.all; st.all = []; reviewLatest(); st.all = a; })()")
        ok("no weekly review yet" in page.evaluate("document.body.innerText"), f"{size}: no review yet is said")
        # its states (ui-rules, "Every touched view has its states"): none failed or
        # loading of its own, the links being drawn from the rows in memory
        ctx.unroute(perf.BASE + "/**")
        ctx.route(perf.BASE + "/**", lambda r: r.abort())
        say("last week's review")
        page.wait_for_selector("#rd_rev .rvprev")
        tap("#rd_rev .rvprev")
        page.wait_for_function("document.querySelector('#rd_title').textContent.includes('2026-10-19')")
        ok(page.evaluate(NAV)["links"] == [PREV, NEXT], f"{size}: offline the links still walk")
        shot("offline")
        page.evaluate("st.sel.title = 'Week of 2026-10-19 to 2026-10-25 '.repeat(5).trim(); select(st.sel.id)")
        page.wait_for_function("document.querySelector('#rd_title').textContent.length > 100")
        shot("long-title")
        ok(not page.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{size}: nothing wider than the screen")
        ok(not errs, f"{size}: no page errors  {errs[:2]}")
        ctx.close()
    b.close()
print("\nreview_ui:", "FAIL" if fails else "ok")
sys.exit(1 if fails else 0)
