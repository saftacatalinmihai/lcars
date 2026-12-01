#!/usr/bin/env python3
# test/tplsheet.py (~20s, no server): a template's inputs (variables.md 7,
# slice 3) in headless Chromium against perf.py's fake API, at a phone's
# 390x844 (touch) and a desk's 1280x800: From template's picker row opens
# the sheet, one field per input in order at 16px or more (iOS zooms under
# it), the number's field raising the decimal keyboard (inputmode), a wrong
# input red-edged with the shape wanted and Fill held, Escape leaving with
# nothing made, and Fill opening the filled draft in the editor, not saved.
# A template that uses another (template-calls.md 8.1): a wrapper's sheet of
# the one field it leaves, the chain in its subtitle; an all-fixed wrapper
# straight to the draft; a cycle said with Edit; the use:: line's chip in the
# template's reader, good and red; the picker's row and the voice.
# A button in an entry (template-calls.md 8.2, {=use(...)}): 44px, a tap to
# the template's sheet of what is left, an all-given one straight to the
# draft with no dialog, "press <label>" by voice, the locked look of one
# whose template is Secret behind a locked vault. Every step starts with no
# toast left over from the one before, so each picture shows its own state.
# `--shots DIR` keeps the pictures of the sheet (and of the wrong input).
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

shots = None
if "--shots" in sys.argv:
    shots = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1])
    shots.mkdir(parents=True, exist_ok=True)

# a made-up template: an expense with three inputs
TPL = {"id": 99001, "kind": "template", "title": "Expense",
       "content": "kind:: expense\ninput:: amount number \"Amount\"\ninput:: paid choice(card|cash|transfer) “Paid by” = card\n"
                  "input:: note text Note\ntitle:: Expense {=amount}\ntags:: office, {=paid}\nvalue:: {=amount}\n\n"
                  "{date}, paid by {=paid}. {=note}\n",
       "value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0,
       "created_at_utc": "2026-01-02 09:00:00", "last_modified_at_utc": "2026-01-02 09:00:00",
       "start_date": "", "end_date": ""}
TPL["content_length"] = len(TPL["content"])
# a made-up template with a date and a time: the sheet's picker (the editor's halves)
TPD = dict(TPL, id=99002, title="Site visit",
           content="kind:: note\ninput:: visit date \"Day\" = 2026-03-10\ninput:: at time \"At\" = 09:30\n"
                   "title:: Visit {=visit} {=at}\n\nOn {=visit} at {=at}.\n")
TPD["content_length"] = len(TPD["content"])
# a made-up shift log: a time that starts at now, the entry's start today at it
TPN = dict(TPL, id=99003, title="Shift",
           content="title:: shift {=date}\nkind:: shift\ninput:: when time \"When\" = now\nstart:: {=when}\n\nOn shift.\n")
TPN["content_length"] = len(TPN["content"])
# a made-up walk log whose kind is worked out from whose walk it is
TPW = dict(TPL, id=99004, title="Walk",
           content="input:: k choice(walk|ana_walk|bo_walk) \"Kind\" = walk\n"
                   "input:: which choice(start|end) \"Start or end\" = start\ninput:: when time \"When\" = now\nkind:: {=k}\n"
                   "start:: {=if(which == \"start\", when)}\nend:: {=if(which == \"end\", when)}\n{=which} {=when}\n")
TPW["content_length"] = len(TPW["content"])
# nine choices stay a list; a yes/no is two buttons
TPC = dict(TPL, id=99005, title="Rota",
           content="input:: slot choice(a|b|c|d|e|f|g|h|i) \"Slot\" = c\ninput:: paid yes/no \"Paid\"\n"
                   "input:: crew choice(alpha|bravo|charlie|delta|echo|foxtrot|golf|hotel) \"Crew\" = hotel\ntitle:: Rota {=slot} {=paid}\n\nx\n")
TPC["content_length"] = len(TPC["content"])
# made-up wrappers of the walk template: one leaving When, one fixing all,
# a cycle and a callee that is not there
def tpl(id, title, content):
    t = dict(TPL, id=id, title=title, content=content)
    t["content_length"] = len(content)
    return t
TPUS = [tpl(99006, "Bo walk", "use:: [[Walk]], k: bo_walk, which: start\n"),
        tpl(99007, "Ana walk end", "use:: [[Walk]], k: ana_walk, which: end, when: 07:00\n"),
        tpl(99008, "Loop a", "use:: [[Loop b]]\n"), tpl(99009, "Loop b", "use:: [[Loop a]]\n"),
        tpl(99010, "Broken use", "use:: [[No such walk]], k: walk\n")]
# a made-up note with two buttons that use the walk template
BTN = dict(tpl(99011, "Walk buttons", 'Morning {=use([[Walk]] as "Bo walk starts", k: bo_walk, which: start)}\n\n'
                                       'Evening {=use([[Walk]], k: ana_walk, which: end, when: "07:00")}\n'), kind="note")
# each button's colours, read as the browser paints them, and the contrast
# of its label on its fill (WCAG's formula; every fill here is opaque)
COL = """id => { const rgb = c => { const m = /color\\(srgb ([\\d.]+) ([\\d.]+) ([\\d.]+)/.exec(c);
    if (m) return [+m[1] * 255, +m[2] * 255, +m[3] * 255]; const n = (c.match(/[\\d.]+/g) || []).map(Number); return n.slice(0, 3); };
  const lum = c => { const v = rgb(c).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  return [...document.querySelectorAll('#' + id + 'l ~ .tplseg button')].map(x => { const c = getComputedStyle(x), b = getComputedStyle(x, '::before');
    return { t: x.textContent, on: x.classList.contains('on'), border: c.borderTopColor, bg: c.backgroundColor, fg: c.color,
      tick: b.content !== 'none' && b.content !== 'normal' && b.content.indexOf('\u2713') >= 0, cr: Math.round(cr(c.color, c.backgroundColor) * 10) / 10,
      clip: x.scrollWidth > x.clientWidth + 1 }; }); }"""
def hues(page, size, id, what):
    c = page.evaluate(COL, id)
    # each its own fill, never a ring (ui-rules.md, "No outlines on rounded elements")
    ok(len({x["bg"] for x in c}) == len(c) and all(x["border"] in ("rgba(0, 0, 0, 0)", "transparent") for x in c),
       f"{size}: {what}: every button its own fill, no border drawn  {[x['bg'] for x in c]}")
    lit = [x["t"] for x in c if x["on"]]
    ok(len(lit) == 1 and [x["t"] for x in c if x["tick"]] == lit and len({x["bg"] for x in c if not x["on"]}) == len(c) - 1
       and all(x["fg"] in ("rgb(0, 0, 0)",) for x in c if x["on"]),
       f"{size}: {what}: the lit one alone filled in its hue (its ink on it) and ticked  ({lit})")
    low = [(x["t"], x["on"], x["cr"]) for x in c if x["cr"] < 4.5]
    ok(not low, f"{size}: {what}: 4.5:1 or more, lit and unlit  {low or [x['cr'] for x in c]}")
    ok(not any(x["clip"] for x in c), f"{size}: {what}: no label clipped")
    return c
SEG = """id => { const b = [...document.querySelectorAll('#' + id + 'l ~ .tplseg button')];
  return { opts: b.map(x => x.textContent), lit: b.filter(x => x.classList.contains('on')).map(x => x.textContent),
    checked: b.filter(x => x.getAttribute('aria-checked') === 'true').map(x => x.textContent),
    role: (b[0] && b[0].parentElement.getAttribute('role')), v: $('#' + id).value,
    h: b.map(x => x.offsetHeight), w: b.map(x => x.offsetWidth), rows: new Set(b.map(x => x.offsetTop)).size,
    clip: b.some(x => x.scrollWidth > x.clientWidth + 1), scroll: b[0] ? b[0].parentElement.scrollWidth > b[0].parentElement.clientWidth + 1 : false,
    inside: b.every(x => { const r = x.getBoundingClientRect(), d = $('#dlg').getBoundingClientRect(); return r.left >= d.left - 1 && r.right <= d.right + 1; }) } }"""

SHEET = """() => { const d = document.querySelector('#dlg'), f = [...d.querySelectorAll('.field input, .field select')];
  return { on: document.querySelector('#ov').classList.contains('on') && d.classList.contains('tplin'),
    head: (document.querySelector('#dlgh') || {}).textContent,
    ids: f.map(x => x.id), labels: [...d.querySelectorAll('.field > label')].map(l => l.textContent),
    sizes: f.map(x => parseFloat(getComputedStyle(x).fontSize)), im: f[0] && f[0].getAttribute('inputmode'),
    focus: document.activeElement && document.activeElement.id, isNew: st.isNew,
    fill: (document.querySelector('#tplOk') || {}).textContent } }"""

with sync_playwright() as p:
    rows = perf.journal(200) + [TPL, TPD, TPN, TPW, TPC] + TPUS + [BTN]
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("desk", {"width": 1280, "height": 800}, False)):
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
        ctx.route(perf.BASE + "/**", perf.serve(rows))
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading && st.byId.has(99001)", timeout=120000)

        # the picker's row, as a person reaches it
        page.evaluate("openTemplates()")
        page.wait_for_selector("#pkrows .pkr", timeout=5000)
        row = page.locator("#pkrows .pkr", has_text="Expense").first
        row.tap() if mob else row.click()
        page.wait_for_function("document.querySelector('#dlg').classList.contains('tplin')", timeout=5000)
        s = page.evaluate(SHEET)
        ok(s["on"] and s["head"] == "Expense", f"{size}: From template opens the template's sheet  ({s['head']!r})")
        ok(s["ids"] == ["tplIn0", "tplIn1", "tplIn2"], f"{size}: one field per input, in order  {s['ids']}")
        ok(s["labels"] == ["Amount", "Paid by", "Note"], f"{size}: each labelled  {s['labels']}")
        ok(all(x >= 16 for x in s["sizes"]), f"{size}: every field 16px or more  {s['sizes']}")
        ok(s["im"] == "decimal", f"{size}: the number's field raises the decimal keyboard  ({s['im']!r})")
        ok(s["focus"] == "tplIn0", f"{size}: the first field focused  ({s['focus']!r})")
        ok(not s["isNew"], f"{size}: nothing made yet")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}.png"))

        # a wrong input: red-filled, the shape wanted under it, Fill held
        page.fill("#tplIn0", "a lot")
        page.tap("#tplOk") if mob else page.click("#tplOk")
        page.wait_for_function("document.querySelector('#tplIn0').classList.contains('bad')", timeout=3000)
        w = page.evaluate("""() => { const el = document.querySelector('#tplIn0'), w = document.querySelector('#tplIn0w');
          return { why: w.textContent, shown: w.getClientRects().length > 0, edge: getComputedStyle(el).backgroundColor,
                   good: getComputedStyle(document.querySelector('#dlg input:not(.bad):not([type=hidden])') || el).backgroundColor,
                   inv: el.getAttribute('aria-invalid'), on: document.querySelector('#ov').classList.contains('on'), isNew: st.isNew } }""")
        ok(w["why"] == "a number, like 12.5" and w["shown"], f"{size}: a wrong input says the shape wanted  ({w['why']!r})")
        ok(w["inv"] == "true" and w["edge"] != w["good"], f"{size}: red-filled, aria-invalid  ({w['edge']} vs {w['good']})")
        ok(w["on"] and not w["isNew"], f"{size}: and Fill holds")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}-wrong.png"))

        # Escape leaves with nothing made
        page.keyboard.press("Escape")
        if page.evaluate("document.querySelector('#ov').classList.contains('on')"):
            page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        ok(not page.evaluate("st.isNew"), f"{size}: Escape leaves with nothing made")

        # Fill: the draft in the editor, not saved
        page.evaluate("useTemplate(st.byId.get(99001))")
        page.wait_for_selector("#tplIn0", timeout=5000)
        page.fill("#tplIn0", "12,5")
        cash = page.locator("#tplIn1l ~ .tplseg button", has_text="cash").first
        cash.tap() if mob else cash.click()
        page.fill("#tplIn2", "two pens")
        sent = []
        page.on("request", lambda r: sent.append(r.method) if r.method in ("POST", "PUT", "PATCH") and "/entries" in r.url else None)
        page.tap("#tplOk") if mob else page.click("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        d = page.evaluate("""() => ({ kind: $('#e_kind').value, head: $('#e_head').value, body: $('#content').value,
          dirty: document.body.classList.contains('dirty'), ov: document.querySelector('#ov').classList.contains('on'),
          toast: $('#toast').textContent })""")
        ok(not d["ov"], f"{size}: Fill closes the sheet")
        ok(d["kind"] == "expense, office, cash" and d["head"] == "Expense 12.5",
           f"{size}: the setters set the kind, tags and title  ({d['kind']!r}, {d['head']!r})")
        ok("paid by cash. two pens" in d["body"] and "{=" not in d["body"], f"{size}: the body filled  ({d['body'][:60]!r})")
        ok(d["dirty"] and "not saved yet" in d["toast"], f"{size}: a draft, not saved yet")
        page.wait_for_timeout(400)
        ok(not sent, f"{size}: nothing written by the fill  {sent}")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}-filled.png"))
        page.evaluate("setClean(); closeEditor()")

        # the date and time pickers, over an open entry that must not move
        page.evaluate("select(st.all.find(e => e.kind !== 'template' && !e.deleted).id); setRead(false)")
        page.wait_for_function("st.sel && !st.isNew", timeout=3000)
        ED = """() => ({ f: [...'#e_created_at_utc #e_start_date #e_end_date #e_head #content'.split(' ')].map(s => $(s).value).join('|'),
          dirty: document.body.classList.contains('dirty'), auto: typeof autoTmr === 'undefined' ? 0 : autoTmr,
          pk: ['dt_date', 'sd_date', 'ed_date', 'dt_hhv', 'sd_hhv'].map(s => $('#' + s).value || $('#' + s).textContent).join('|') })"""
        ed0 = page.evaluate(ED)
        tg = page.evaluate("""() => { const r = $('#tog_done'), b = [...r.querySelectorAll('button')].map(x => getComputedStyle(x));
          return { gap: getComputedStyle(r).columnGap, bw: b.map(c => c.borderTopWidth), off: b.filter((c, i) => !r.children[i].classList.contains('on')).map(c => c.backgroundColor),
            fg: b.filter((c, i) => !r.children[i].classList.contains('on')).map(c => c.color), dim: getComputedStyle(document.documentElement).getPropertyValue('--dim').trim() } }""")
        ok(tg["gap"] == "normal" and set(tg["bw"]) == {"0px"} and set(tg["off"]) == {"rgba(0, 0, 0, 0)"} and len(set(tg["fg"])) == 1,
           f"{size}: the editor's Open / Done row as it was: one track, no gap, no borders, unlit clear  {tg}")
        sent2 = []
        page.on("request", lambda r: sent2.append(r.method) if r.method in ("POST", "PUT", "PATCH") else None)
        page.evaluate("useTemplate(st.byId.get(99002))")
        page.wait_for_selector("#tplIn0f", timeout=5000)
        R = """() => ({ d: $('#tplIn0').value, dd: $('#tplIn0d').textContent, dr: $('#tplIn0r').textContent, do: $('#tplIn0o').textContent,
          t: $('#tplIn1').value, th: $('#tplIn1h').textContent + ':' + $('#tplIn1m').textContent, to: $('#tplIn1o').textContent })"""
        r = page.evaluate(R)
        ok(r["d"] == "2026-03-10" and r["dd"] == "Tuesday" and "Tue 10 Mar 2026" in r["dr"],
           f"{size}: a date input is the picker's date half, its day in words  ({r['dd']!r}, {r['dr']!r})")
        ok(r["t"] == "09:30" and r["th"] == "09:30", f"{size}: a time input the time half: the big readout  ({r['th']!r})")
        sz = page.evaluate("""() => [...document.querySelectorAll('#dlg .tplpick button, #dlg .tplpick input, #dlg .tplpick select')]
          .filter(b => b.getClientRects().length).map(b => [b.id || b.textContent, Math.round(b.getBoundingClientRect().height), Math.round(b.getBoundingClientRect().width)])""")
        short = [x for x in sz if (x[1] < 44 or x[2] < 44) and not x[0].endswith("f")] if mob else []
        ok(not short, f"{size}: the picker's controls 44px each way on a phone  {short[:4]}")
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        def chip(text):
            loc = page.locator("#dlg .tplpick button", has_text=text).first
            loc.tap() if mob else loc.click()
        chip("+1d")
        ok(page.evaluate("$('#tplIn0').value") == "2026-03-11", f"{size}: +1d")
        chip("−1d"); chip("−1d")
        ok(page.evaluate("$('#tplIn0').value") == "2026-03-09", f"{size}: −1d")
        chip("+1 week")
        ok(page.evaluate("$('#tplIn0').value") == "2026-03-16", f"{size}: +1 week")
        chip("−1 week"); chip("+1d")
        ok(page.evaluate("$('#tplIn0').value") == "2026-03-10", f"{size}: −1 week")
        # the slider: a real drag from the middle, then exact stops
        box = page.locator("#tplIn0f").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(cx, cy); page.mouse.down()
        page.mouse.move(cx + box["width"] * 0.45, cy, steps=6); page.mouse.up()
        r = page.evaluate(R)
        ok(r["d"] > "2026-03-16" and r["do"].startswith("+") and "from Tue 10" in r["do"],
           f"{size}: a drag right moves the day on by days, the readout at once  ({r['d']}, {r['do']!r})")
        SL = "x => { const f = $('#tplIn0f'); f.value = x; f.dispatchEvent(new Event('input', {bubbles: true})); return [$('#tplIn0').value, $('#tplIn0d').textContent]; }"
        ok(page.evaluate(SL, 19)[0] == "2026-03-11", f"{size}: the middle a day at a time")
        ok(page.evaluate(SL, -50)[0] == "2026-03-03", f"{size}: half way back a week")
        ok(page.evaluate(SL, 100)[0] == "2026-04-07", f"{size}: the end four weeks out")
        back = page.evaluate(SL, 0)
        ok(back[0] == "2026-03-10" and page.evaluate("$('#tplIn0o').textContent") == "",
           f"{size}: the lit tick is the original again  ({back})")
        page.fill("#tplIn0", "2026-05-01")
        ok(page.evaluate("$('#tplIn0d').textContent") == "Friday", f"{size}: a typed day still works, and the readout follows")
        chip("today")
        today = page.evaluate("isoDay(new Date())")
        ok(page.evaluate("$('#tplIn0').value") == today and "today" in page.evaluate("$('#tplIn0r').textContent"), f"{size}: today")
        # the time half
        chip("+15m")
        ok(page.evaluate("$('#tplIn1').value") == "09:45", f"{size}: +15m")
        chip("−1h")
        ok(page.evaluate("$('#tplIn1').value") == "08:45", f"{size}: −1h")
        page.select_option("#tplIn1hh", "14")
        r = page.evaluate(R)
        ok(r["t"] == "14:45" and r["th"] == "14:45", f"{size}: the hour's wheel  ({r['t']})")
        TS = "x => { const f = $('#tplIn1f'); f.value = x; f.dispatchEvent(new Event('input', {bubbles: true})); return [$('#tplIn1').value, $('#tplIn1o').textContent]; }"
        t = page.evaluate(TS, 50)
        ok(t[0] == "15:00" and t[1] == "+15m from 14:45", f"{size}: the time's slider, minutes  ({t})")
        ok(page.evaluate(TS, 0)[0] == "14:45", f"{size}: and back")
        # by voice, on the sheet: the editor's moves, the sheet's field
        VO = "s => { const w = vWords(s), m = vMatch(w, 0); if (!m || m.end !== w.length) return 'no order'; m.cmd.fn(m.arg); return [$('#tplIn0').value, $('#tplIn1').value]; }"
        tomorrow = page.evaluate("(() => { const d = new Date(); d.setDate(d.getDate() + 1); return isoDay(d); })()")
        ok(page.evaluate(VO, "a day later")[0] == tomorrow, f"{size}: \"a day later\"")
        ok(page.evaluate(VO, "today")[0] == today, f"{size}: \"today\"")
        ok(page.evaluate(VO, "a week earlier")[0] < today, f"{size}: \"a week earlier\"")
        ok(page.evaluate(VO, "15 minutes later")[1] == "15:00", f"{size}: \"15 minutes later\" (the editor's order, the sheet's field)")
        ok(page.evaluate(VO, "an hour earlier")[1] == "14:00", f"{size}: \"an hour earlier\"")
        page.evaluate(VO, "make it today")
        page.evaluate("typeof hideToast === 'function' ? hideToast() : ($('#toast').className = '')")
        ed1 = page.evaluate(ED)
        ok(ed1["f"] == ed0["f"] and ed1["pk"] == ed0["pk"] and not ed1["dirty"],
           f"{size}: the open entry untouched by the sheet's picker: its fields, its pickers, not dirty")
        page.wait_for_timeout(600)
        ok(not sent2, f"{size}: nothing written, no autosave  {sent2}")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}-picker.png"))
        if mob:
            # a short screen: the sheet scrolls, Fill reached, nothing clipped
            page.set_viewport_size({"width": 390, "height": 560})
            page.wait_for_timeout(100)
            sc = page.evaluate("""() => { const d = $('#dlg'), r0 = d.getBoundingClientRect(); d.scrollTop = d.scrollHeight;
              const b = $('#tplOk').getBoundingClientRect();
              return { tall: d.scrollHeight > d.clientHeight, top: r0.top, bottom: r0.bottom, okIn: b.bottom <= innerHeight && b.top >= r0.top,
                       wide: document.documentElement.scrollWidth <= innerWidth } }""")
            ok(sc["tall"] and sc["okIn"] and sc["top"] >= 0 and sc["bottom"] <= 560 and sc["wide"],
               f"{size}: on a 560px screen the sheet scrolls to Fill, inside the screen  {sc}")
            page.set_viewport_size({"width": 390, "height": 844})
            page.evaluate("$('#dlg').scrollTop = 0")
        # Fill: the picked day and time in the draft
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        d = page.evaluate("[$('#e_head').value, $('#content').value]")
        ok(d[0] == f"Visit {today} 14:00" and f"On {today} at 14:00." in d[1],
           f"{size}: Fill's draft holds the picked day and time  ({d[0]!r})")
        ok(not page.evaluate("$('#dlg').classList.contains('tplin') && $('#ov').classList.contains('on')"), f"{size}: and the sheet is shut")
        page.evaluate("setClean(); closeEditor()")
        # "= now": the time field and its readout at the clock, the start today
        NOW = "(() => { const d = new Date(); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()); })()"
        n0 = page.evaluate(NOW)
        page.evaluate("useTemplate(st.byId.get(99003))")
        page.wait_for_selector("#tplIn0f", timeout=5000)
        r = page.evaluate("() => [$('#tplIn0').value, $('#tplIn0h').textContent + ':' + $('#tplIn0m').textContent]")
        n1 = page.evaluate(NOW)
        ok(r[0] in (n0, n1) and r[1] == r[0], f"{size}: a time's \"= now\" opens at the clock, the readout too  ({r}, {n0})")
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        sd = page.evaluate("""t => { const d = new Date(), [h, m] = t.split(':');
          return [$('#e_start_date').value, fmtUtc(new Date(d.getFullYear(), d.getMonth(), d.getDate(), +h, +m))] }""", r[0])
        ok(sd[0] == sd[1],
           f"{size}: start:: {{=when}} is today at it, not tomorrow  ({sd[0]!r})")
        page.evaluate("setClean(); closeEditor()")
        # a kind worked out from an input: three fields, the chosen kind
        page.evaluate("useTemplate(st.byId.get(99004))")
        page.wait_for_selector("#tplIn2", timeout=5000)
        s = page.evaluate(SHEET)
        ok(s["labels"] == ["Kind", "Start or end", "When"], f"{size}: the walk's three fields  {s['labels']}")
        g = page.evaluate(SEG, "tplIn0")
        ok(g["opts"] == ["walk", "ana_walk", "bo_walk"] and g["lit"] == ["walk"] == g["checked"] and g["role"] == "radiogroup" and g["v"] == "walk",
           f"{size}: a choice of three is three buttons, the default lit, a radio group  {g}")
        ok(min(g["h"]) >= 44 and min(g["w"]) >= 44 and g["inside"], f"{size}: 44px each way, inside the sheet  {g['h']} {g['w']}")
        ok(page.evaluate("document.activeElement.textContent") == "walk", f"{size}: the lit one focused first")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}-choice.png"))
        c0 = hues(page, size, "tplIn0", "the kind row")
        hues(page, size, "tplIn1", "the start or end row")
        aw = page.locator("#tplIn0l ~ .tplseg button", has_text="ana_walk").first
        aw.tap() if mob else aw.click()
        page.wait_for_timeout(400)   # the console's buttons fade their fill (its transition)
        c1 = page.evaluate(COL, "tplIn0")
        # each hue stays by place: what was lit takes its hue back as its words'
        # colour, what is lit now is filled with the hue its words had
        ok([x["t"] for x in c1 if x["on"] and x["tick"]] == ["ana_walk"]
           and c1[1]["bg"] == c0[1]["fg"] and c1[0]["fg"] == c0[0]["bg"] and c1[2]["fg"] == c0[2]["fg"],
           f"{size}: a tap moves the fill and the tick, the hues stay by place  {[(x['t'], x['on'], x['tick'], x['bg']) for x in c1]}")
        g = page.evaluate(SEG, "tplIn0")
        ok(g["lit"] == ["ana_walk"] == g["checked"] and g["v"] == "ana_walk", f"{size}: a tap lights it, the others unlit  {g['lit']}")
        e = page.locator("#tplIn1l ~ .tplseg button", has_text="end").first
        e.tap() if mob else e.click()
        ok(page.evaluate(SEG, "tplIn1")["lit"] == ["end"], f"{size}: the start or end row likewise")
        # the arrows move along a row, as a radio group's do
        page.focus("#tplIn0l ~ .tplseg button.on")
        page.keyboard.press("ArrowRight")
        g = page.evaluate(SEG, "tplIn0")
        ok(g["lit"] == ["bo_walk"] and page.evaluate("document.activeElement.textContent") == "bo_walk", f"{size}: ArrowRight  {g['lit']}")
        page.keyboard.press("ArrowRight")
        ok(page.evaluate(SEG, "tplIn0")["lit"] == ["walk"], f"{size}: and round to the first")
        page.keyboard.press("ArrowLeft")
        ok(page.evaluate(SEG, "tplIn0")["lit"] == ["bo_walk"], f"{size}: ArrowLeft")
        # by voice: the focused row's, else the first row with it; none refused
        VC = "s => { const w = vWords(s), m = vMatch(w, 0); if (!m || m.end !== w.length) return 'no order'; m.cmd.fn(m.arg); return [$('#tplIn0').value, $('#tplIn1').value, $('#vnote') ? 1 : 0]; }"
        ok(page.evaluate(VC, "choose ana walk")[0] == "ana_walk", f"{size}: \"choose ana walk\"")
        ok(page.evaluate(VC, "pick start")[1] == "start", f"{size}: \"pick start\": the first row that has it")
        ok(page.evaluate(VC, "choose end")[1] == "end", f"{size}: \"choose end\"")
        r0 = page.evaluate("[$('#tplIn0').value, $('#tplIn1').value]")
        ref = page.evaluate("""() => { const w = vWords('choose banana'), m = vMatch(w, 0); m && m.cmd.fn(m.arg); return $('#toast').textContent; }""")
        ok("banana" in ref and page.evaluate("[$('#tplIn0').value, $('#tplIn1').value]") == r0, f"{size}: an option nobody has refused in words  ({ref!r})")
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        d = page.evaluate("[$('#e_kind').value, $('#e_start_date').value, $('#e_end_date').value, $('#toast').textContent]")
        ok(d[0] == "ana_walk" and d[1] == "" and d[2] != "" and "left as written" not in d[3],
           f"{size}: Fill's draft has the chosen kind, only its end set, nothing said  ({d})")
        page.evaluate("setClean(); closeEditor()")
        # nine choices a list as before; a yes/no two buttons
        page.evaluate("useTemplate(st.byId.get(99005))")
        page.wait_for_selector("#tplIn1", state="attached", timeout=5000)
        c = page.evaluate("[$('#tplIn0').tagName, $('#tplIn0').value]")
        ok(c == ["SELECT", "c"], f"{size}: a choice of nine stays the dropdown  {c}")
        g = page.evaluate(SEG, "tplIn1")
        ok(g["opts"] == ["yes", "no"] and g["lit"] == ["no"], f"{size}: a yes/no is two buttons, no lit  {g['opts']} {g['lit']}")
        g = page.evaluate(SEG, "tplIn2")
        ok(len(g["opts"]) == 8 and g["lit"] == ["hotel"] and g["inside"] and not g["clip"] and not g["scroll"] and min(g["h"]) >= 44
           and (g["rows"] > 1 if mob else True), f"{size}: eight choices buttons, wrapping on a phone, nothing clipped  ({g['rows']} rows)")
        hues(page, size, "tplIn2", "the eight-choice row")
        y = page.locator("#tplIn1l ~ .tplseg button", has_text="yes").first
        y.tap() if mob else y.click()
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        ok(page.evaluate("$('#e_head').value") == "Rota c yes", f"{size}: Fill reads the list and the lit button")
        page.evaluate("setClean(); closeEditor()")

        calm = lambda: page.evaluate("hideToast()")
        # a template that uses another: the picker's row, one field, the chain said
        calm()
        page.evaluate("openTemplates()")
        page.wait_for_selector("#pkrows .pkr", timeout=5000)
        row = page.locator("#pkrows .pkr", has_text="Bo walk").first
        row.tap() if mob else row.click()
        page.wait_for_function("document.querySelector('#dlg').classList.contains('tplin') && $('#dlgh').textContent === 'Bo walk'", timeout=5000)
        s = page.evaluate(SHEET)
        sub = page.evaluate("($('#tplFrom') || {}).textContent || ''")
        ok(s["labels"] == ["When"] and len([i for i in s["ids"] if i.startswith("tplIn") and not i.endswith(("hh", "mm", "f"))]) == 1,
           f"{size}: the wrapper's sheet shows one field, When  {s['labels']} {s['ids']}")
        ok("Bo walk → Walk" in sub, f"{size}: its subtitle names the chain  ({sub!r})")
        if shots:
            page.wait_for_timeout(900)   # the sheet's and the reader's entrances
            page.screenshot(path=str(shots / f"tplsheet-{size}-wrapper.png"))
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        d = page.evaluate("[$('#e_kind').value, $('#e_start_date').value, $('#e_end_date').value]")
        ok(d[0] == "bo_walk" and d[1] != "" and d[2] == "", f"{size}: its draft is the fixed kind, started  ({d})")
        page.evaluate("setClean(); closeEditor()")
        # all fixed, by voice: no dialog, the draft in the editor
        calm()
        seen = page.evaluate("""() => { let dlg = false; const o = new MutationObserver(() => { if ($('#ov').classList.contains('on')) dlg = true; });
          o.observe($('#ov'), { attributes: true }); const w = vWords('new from template ana walk end'), m = vMatch(w, 0);
          m && m.cmd.fn(m.arg); o.disconnect(); return { say: m && m.cmd.say, dlg, isNew: st.isNew, body: $('#content').value,
          dirty: document.body.classList.contains('dirty') } }""")
        ok(seen["say"] == "new from template {*}" and seen["isNew"] and not seen["dlg"],
           f"{size}: “new from template ana walk end”: the all-fixed wrapper opens the editor with no dialog  ({seen['say']}, {seen['dlg']})")
        ok(seen["body"].strip() == "end 07:00" and seen["dirty"], f"{size}: filled, not saved  ({seen['body']!r})")
        page.evaluate("setClean(); closeEditor()")
        # a cycle: the header-error sheet, in its words, with Edit
        calm()
        page.evaluate("useTemplate(st.byId.get(99008))")
        page.wait_for_selector("#tplEd", timeout=5000)
        cy = page.evaluate("$('#dlg').textContent")
        ok("a cycle: Loop a → Loop b → Loop a" in cy and "Edit the template" in cy, f"{size}: a cycle's sheet says it, with Edit  ({cy[:90]!r})")
        if shots:
            page.wait_for_timeout(900)   # the sheet's and the reader's entrances
            page.screenshot(path=str(shots / f"tplsheet-{size}-cycle.png"))
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        # the reader's chip, good and red
        CHIP = """() => { const c = document.querySelector('#rd_content .tpluse'), e = document.querySelector('#rd_content .tpluseerr');
          return c ? { t: c.textContent.replace(/\\s+/g, ' ').trim(), bad: c.classList.contains('bad'), link: !!c.querySelector('a'),
            edge: getComputedStyle(c).backgroundColor, err: e ? e.textContent : '' } : null }"""
        calm()
        page.evaluate("select(99006); setRead(true)")
        page.wait_for_function("document.querySelector('#rd_content .tpluse')", timeout=5000)
        g = page.evaluate(CHIP)
        ok(g and not g["bad"] and g["link"] and g["t"] == "uses Walk, k: bo_walk, which: start", f"{size}: the reader's chip  {g}")
        if shots:
            page.wait_for_timeout(900)   # the sheet's and the reader's entrances
            page.screenshot(path=str(shots / f"tplsheet-{size}-chip.png"))
        calm()
        page.evaluate("select(99010); setRead(true)")
        page.wait_for_function("document.querySelector('#rd_content .tpluse.bad')", timeout=5000)
        r = page.evaluate(CHIP)
        ok(r and r["bad"] and r["edge"] != g["edge"] and "not found: [[No such walk]]" in r["err"], f"{size}: a broken use:: red-filled, its error said  {r}")
        if shots:
            page.wait_for_timeout(900)   # the sheet's and the reader's entrances
            page.screenshot(path=str(shots / f"tplsheet-{size}-chip-bad.png"))
        page.evaluate("closeEditor()")

        # a button in an entry: 44px pills, each named "button: <label>"
        BTNS = """() => [...document.querySelectorAll('#rd_content button.varcall')].map(b => { const r = b.getBoundingClientRect();
          return { t: b.firstChild.textContent, h: r.height, w: r.width, right: r.right, label: b.getAttribute('aria-label'),
            locked: b.classList.contains('locked') } })"""
        calm()
        page.evaluate("select(99011); setRead(true)")
        page.wait_for_function("document.querySelectorAll('#rd_content button.varcall').length === 2", timeout=5000)
        page.wait_for_timeout(900)   # the reader's entrance: measured where it lands
        bt = page.evaluate(BTNS)
        ok([x["t"] for x in bt] == ["Bo walk starts", "Walk: ana_walk, end, 07:00"], f"{size}: two buttons, by label or the call  {[x['t'] for x in bt]}")
        ok(all(x["h"] >= 44 and x["w"] >= 44 and x["right"] <= vp["width"] for x in bt), f"{size}: 44px each way, inside the screen  {[(x['h'], x['w'], x['right']) for x in bt]}")
        ok(bt[0]["label"] == "button: Bo walk starts", f"{size}: named “button: Bo walk starts”  ({bt[0]['label']!r})")
        if shots:
            page.screenshot(path=str(shots / f"tplsheet-{size}-button.png"))
        # a tap: the template's sheet of the one input left
        b0 = page.locator("#rd_content button.varcall").first
        b0.tap() if mob else b0.click()
        page.wait_for_function("document.querySelector('#dlg').classList.contains('tplin') && $('#dlgh').textContent === 'Walk'", timeout=5000)
        s = page.evaluate(SHEET)
        ok(s["labels"] == ["When"], f"{size}: a tap opens Walk's sheet with only When  {s['labels']}")
        if shots:
            page.wait_for_timeout(900)
            page.screenshot(path=str(shots / f"tplsheet-{size}-button-sheet.png"))
        tap("#tplOk")
        page.wait_for_function("st.isNew", timeout=3000)
        d = page.evaluate("[$('#e_kind').value, $('#e_start_date').value, document.body.classList.contains('dirty')]")
        ok(d[0] == "bo_walk" and d[1] != "" and d[2], f"{size}: Fill: the fixed kind, started, not saved  ({d})")
        page.evaluate("setClean(); closeEditor()")
        # all given: the draft at once, no dialog
        calm()
        page.evaluate("select(99011); setRead(true)")
        page.wait_for_function("document.querySelectorAll('#rd_content button.varcall').length === 2", timeout=5000)
        page.evaluate("""() => { window.__dlg = false; window.__o = new MutationObserver(() => { if ($('#ov').classList.contains('on')) window.__dlg = true; });
          window.__o.observe($('#ov'), { attributes: true }); }""")
        b1 = page.locator("#rd_content button.varcall").nth(1)
        b1.tap() if mob else b1.click()
        page.wait_for_function("st.isNew", timeout=3000)
        seen = page.evaluate("() => { window.__o.disconnect(); return { dlg: window.__dlg, body: $('#content').value, dirty: document.body.classList.contains('dirty') } }")
        ok(not seen["dlg"] and seen["body"].strip() == "end 07:00" and seen["dirty"], f"{size}: all given: the draft with no dialog, not saved  {seen}")
        page.evaluate("setClean(); closeEditor()")
        # by voice: "press bo walk starts", the same sheet as the tap
        calm()
        page.evaluate("select(99011); setRead(true)")
        page.wait_for_function("document.querySelectorAll('#rd_content button.varcall').length === 2", timeout=5000)
        said = page.evaluate("() => { const w = vWords('press bo walk starts'), m = vMatch(w, 0); if (!m || m.end !== w.length) return 'no order'; m.cmd.fn(m.arg); return m.cmd.say; }")
        page.wait_for_function("document.querySelector('#ov').classList.contains('on') && $('#dlgh').textContent === 'Walk'", timeout=5000)
        ok(said == "press {*}", f"{size}: “press bo walk starts” opens the same sheet  ({said!r})")
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        # Walk made Secret, the vault locked: the buttons say their own words, locked
        calm()
        page.evaluate("""() => { const w = st.byId.get(99004); w.classification = CLS_SECRET; w.sealed = 'zzlockedwalk'; st.bodyGen++;
          select(99011); setRead(true); }""")
        page.wait_for_function("document.querySelector('#rd_content button.varcall.locked')", timeout=5000)
        bt = page.evaluate(BTNS)
        ok(all(x["locked"] for x in bt) and bt[0]["label"] == "button: Bo walk starts, locked", f"{size}: locked, marked and said so  {[x['label'] for x in bt]}")
        if shots:
            page.wait_for_timeout(900)
            page.screenshot(path=str(shots / f"tplsheet-{size}-button-locked.png"))
        b0.tap() if mob else b0.click()
        page.wait_for_function("$('#toast').textContent.indexOf('Secret template') >= 0", timeout=3000)
        ok(not page.evaluate("st.isNew || document.querySelector('#ov').classList.contains('on')"), f"{size}: a tap: the Unlock toast, nothing made")
        page.evaluate("() => { const w = st.byId.get(99004); w.classification = 0; delete w.sealed; st.bodyGen++; closeEditor(); hideToast(); }")
        ok(not errs, f"{size}: no page error  {errs[:2]}")
        ctx.close()
    b.close()


# ---------------------------------------------------------------- the check sheet
# template-writes.md, slice 1: a template that changes another entry. Made-up
# kinds of two shapes: a shift closed at a time (its end set, a note made
# beside it) and a meter's reading set (none open: Pick...). perf.serve's
# answers, with /entries/<id> and POST /entries kept: a PATCH compared by
# its if_modified (412 when the row moved), a POST by its Idempotency-Key.
import re, datetime
class Fake:
    def __init__(self, rows):
        self.rows, self.by = rows, {r["id"]: r for r in rows}
        self.base = perf.serve(rows)
        self.log, self.seq, self.keys = [], 0, {}
    def stamp(self):
        self.seq += 1
        return "2099-01-01 00:00:%02d" % (self.seq % 60)
    def __call__(self, route):
        rq = route.request
        m = re.search(r"/entries/(\d+)$", rq.url.split("?")[0])
        meth = rq.method
        body = json.loads(rq.post_data) if rq.post_data else None
        if meth != "GET":
            self.log.append((meth, rq.url.split("/entries")[-1], body, rq.headers.get("idempotency-key")))
        if m and meth in ("PATCH", "PUT", "DELETE"):
            r = self.by.get(int(m.group(1)))
            if not r:
                return route.fulfill(status=404, json={"error": "no such entry"})
            if meth == "DELETE":
                r["deleted"] = 1
            else:
                if "if_modified" in body and body["if_modified"] != r["last_modified_at_utc"]:
                    return route.fulfill(status=412, json={"error": "the entry changed since it was read", "status": 412})
                r.update({k: v for k, v in body.items() if k not in ("id", "last_modified_at_utc", "if_modified")})
            r["last_modified_at_utc"] = self.stamp()
            return route.fulfill(json={"ok": True})
        if meth == "POST" and rq.url.split("?")[0].endswith("/entries"):
            k = rq.headers.get("idempotency-key")
            if k and k in self.keys:
                return route.fulfill(status=201, json={"id": self.keys[k]})
            nid = max(self.by) + 1
            r = {"id": nid, "kind": "", "title": "", "content": "", "value_int": 0, "value_float": 0, "tags": [],
                 "done_bool": 0, "deleted": 0, "created_at_utc": self.stamp(), "start_date": "", "end_date": ""}
            r.update(body)
            r["last_modified_at_utc"] = r["created_at_utc"]
            self.rows.insert(0, r)
            self.by[nid] = r
            if k:
                self.keys[k] = nid
            return route.fulfill(status=201, json={"id": nid})
        if m and meth == "GET":
            r = self.by.get(int(m.group(1)))
            return route.fulfill(json=r) if r else route.fulfill(status=404, json={})
        return self.base(route)

def utc_today(h, mi=0):
    d = datetime.datetime.now().replace(hour=h, minute=mi, second=0, microsecond=0)
    return d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
def wrows():
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    base = dict(TPL, kind="shift", content="", tags=[], last_modified_at_utc="2026-01-02 09:00:00", created_at_utc=now)
    out = [dict(base, id=99101, title="Night shift", start_date=utc_today(0, 5), end_date=""),
           dict(base, id=99102, title="Early shift", start_date=utc_today(0, 1), end_date="",
                created_at_utc=(datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")),
           dict(base, id=99103, kind="meter", title="Meter March", start_date="", end_date="", value_float=41.5),
           dict(base, id=99104, kind="meter", title="Meter April", start_date="", end_date="", value_float=44.0)]
    for r in out:
        r["content_length"] = 0
    return out
TSE = tpl(99120, "Shift end", "input:: when time \"Ended\" = 06:30\nkind:: note\ntitle:: Handover\n"
          "change:: latest(kind: shift, open: yes, days: 2), end: when\n\nHandover at {=when}.\n")
TME = tpl(99121, "Meter reading", "input:: n number \"Reading\" = 47.25\nmake:: no\n"
          "change:: latest(kind: meter, open: yes, days: 2), value: n\n")
ROWS_SHEET = """() => [...document.querySelectorAll('#tplRows .tplrow')].map(li => { const t = li.querySelector('input[data-tick]'), o = li.querySelector('.tplopen');
  const r = t.closest('label').getBoundingClientRect(), ro = o ? o.getBoundingClientRect() : null;
  return { st: li.dataset.st, ticked: t.checked, dis: t.disabled, tick: [r.width, r.height], open: ro ? [ro.width, ro.height] : null,
    text: li.textContent } })"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("desk", {"width": 1280, "height": 800}, False)):
        fake = Fake(perf.journal(200) + wrows() + [TSE, TME])
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
        ctx.route(perf.BASE + "/**", fake)
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading && st.byId.has(99121) && !needsBody(st.byId.get(99120)) && !needsBody(st.byId.get(99121))", timeout=120000)
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        def shot(name):
            if shots:
                page.wait_for_timeout(700)
                page.screenshot(path=str(shots / f"tplsave-{size}-{name}.png"))
        def open_shift():
            page.evaluate("hideToast(); useTemplate(st.byId.get(99120))")
            try:
                page.wait_for_function("$('#tplOk')", timeout=5000)
            except Exception:
                print("DBG", page.evaluate("[$('#toast').textContent, $('#dlg').className, $('#dlg').textContent.slice(0, 300), !!st.byId.get(99120), needsBody(st.byId.get(99120))]"))
                raise
            tap("#tplOk")
            page.wait_for_function("document.querySelector('#dlg.tplsave')", timeout=5000)

        # Fill: the check sheet, a change row and a made row, each 44px to tap
        open_shift()
        rs = page.evaluate(ROWS_SHEET)
        ok(len(rs) == 2 and "Night shift" in rs[0]["text"] and "new" in rs[1]["text"], f"{size}: a row for the change, a row for the made entry  {[r['text'][:40] for r in rs]}")
        ok("1 more open" in rs[0]["text"] and "Pick" in rs[0]["text"], f"{size}: two open: the latest, the other named, Pick…")
        ok(all(r["ticked"] and r["tick"][0] >= 44 and r["tick"][1] >= 44 for r in rs), f"{size}: each ticked, its tick 44px  {[r['tick'] for r in rs]}")
        ok(rs[0]["open"] and rs[0]["open"][1] >= 44, f"{size}: the entry's title a 44px button  {rs[0]['open']}")
        ok(page.text_content("#tplSave") == "Save 2", f"{size}: Save 2")
        dlg = page.evaluate("(() => { const r = $('#dlg').getBoundingClientRect(); return [r.left, r.right] })()")
        ok(dlg[0] >= 0 and dlg[1] <= vp["width"], f"{size}: the sheet inside the screen  {dlg}")
        shot("check")
        # a row's entry beside (desk) or over (phone) the rows, the sheet kept
        tap("#tplRows .tplopen")
        page.wait_for_function("!$('#tplPeek').hidden", timeout=3000)
        pv = page.evaluate("[getComputedStyle($('#tplRows')).display, $('#tplPeek').textContent]")
        ok(("Night shift" in pv[1]) and ((pv[0] == "none") == mob), f"{size}: the entry {'over' if mob else 'beside'} the rows  {pv[0]}")
        shot("peek")
        tap("#tplPeekBack")
        page.wait_for_function("$('#tplPeek').hidden && getComputedStyle($('#tplRows')).display !== 'none'", timeout=3000)
        # Save: "saving…" in the tap's frame, then the PATCH with the stamp the sheet read
        n0 = len(fake.log)
        page.evaluate("""() => { window.__st = null; new MutationObserver((m, o) => { if (!window.__st) { const l = document.querySelector('#tplRows .tplrow'); if (l) window.__st = l.dataset.st; } o.disconnect(); })
          .observe($('#tplRows'), { childList: true, subtree: true }); }""")
        tap("#tplSave")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        ok(page.evaluate("window.__st") == "saving", f"{size}: the row says saving first  ({page.evaluate('window.__st')!r})")
        w = fake.log[n0:]
        ok(w and w[0][0] == "PATCH" and w[0][1] == "/99101" and w[0][2].get("if_modified") == "2026-01-02 09:00:00" and w[0][2].get("end_date"),
           f"{size}: the change first, a PATCH guarded by its stamp  {w[:1]}")
        ok(len(w) > 1 and w[1][0] == "POST" and w[1][3], f"{size}: then the made entry, a POST with its Idempotency-Key  {[x[0] for x in w]}")
        t = page.text_content("#toast")
        ok("Shift end" in t and "1 changed" in t and "1 made" in t and "Undo" in t, f"{size}: the toast: what was saved, with Undo  ({t!r})")
        ok("·" not in t, f"{size}: no middle dot in it")
        shot("toast")
        # Undo from the toast: the end put back, the made entry deleted
        made = w[1] and max(fake.by)
        tap("#toast .tact")
        page.wait_for_function("$('#toast').textContent.indexOf('put back') >= 0", timeout=5000)
        ok(fake.by[99101]["end_date"] == "" and fake.by[made]["deleted"] == 1, f"{size}: Undo: the end put back, the made one deleted")
        # a 412: the row moved after the sheet read it; Retry reads it again
        open_shift()
        fake.by[99101]["last_modified_at_utc"] = "2099-05-05 05:05:05"
        tap("#tplSave")
        page.wait_for_function("document.querySelector('#tplRows .tplrow[data-st=moved]')", timeout=5000)
        st0 = page.text_content("#tplRows .tplst")
        ok("changed since you opened this" in st0 and "Retry" in st0, f"{size}: a 412 said on its row, with Retry  ({st0!r})")
        ok(page.evaluate("document.querySelector('#ov').classList.contains('on')"), f"{size}: the sheet stays")
        shot("412")
        tap("#tplRows [data-retry]")
        page.wait_for_function("document.querySelector('#tplRows .tplrow[data-st=ready]')", timeout=5000)
        ok(page.text_content("#tplSave") == "Save 1", f"{size}: read again, ready: Save 1 (the made one saved)  ({page.text_content('#tplSave')!r})")
        tap("#tplSave")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        ok(fake.by[99101]["end_date"] != "", f"{size}: then saved")
        # Undo from the palette's row
        page.evaluate("hideToast(); openPalette()")
        page.wait_for_selector("#pkq", timeout=3000)
        page.fill("#pkq", "undo the last template")
        row = page.locator("#pkrows .pkr").first
        row.tap() if mob else row.click()
        page.wait_for_function("$('#toast').textContent.indexOf('put back') >= 0", timeout=5000)
        ok(fake.by[99101]["end_date"] == "", f"{size}: Undo from the palette: the end put back")
        # none open: unticked and said, Pick… from the kind's last ones
        page.evaluate("hideToast(); useTemplate(st.byId.get(99121))")
        page.wait_for_function("$('#tplOk')", timeout=5000)
        tap("#tplOk")
        page.wait_for_function("document.querySelector('#dlg.tplsave')", timeout=5000)
        rs = page.evaluate(ROWS_SHEET)
        ok(len(rs) == 1 and not rs[0]["ticked"] and "nothing open since yesterday" in rs[0]["text"], f"{size}: none open: unticked, said  {rs[0]['text'][:60] if rs else rs}")
        ok(page.evaluate("$('#tplSave').disabled") and page.text_content("#tplSave") == "Save 0", f"{size}: nothing to save")
        tap("#tplRows [data-pick]")
        page.wait_for_selector("#tplRows .tplpko", timeout=3000)
        shot("none")
        page.locator("#tplRows .tplpko", has_text="Meter April").first.tap() if mob else page.locator("#tplRows .tplpko", has_text="Meter April").first.click()
        page.wait_for_function("$('#tplSave').textContent === 'Save 1'", timeout=3000)
        rs = page.evaluate(ROWS_SHEET)
        ok(rs[0]["ticked"] and "47.25" in rs[0]["text"], f"{size}: picked: ticked, its value's before and after  {rs[0]['text'][:80]}")
        # Escape writes nothing
        n0 = len(fake.log)
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        ok(len(fake.log) == n0, f"{size}: Escape: nothing written")
        ok(not errs, f"{size}: no page error  {errs[:2]}")
        ctx.close()
    b.close()

# ---------------------------------------------------------------- choices and each::
# template-writes.md, slice 2: a task made for each project ticked. The
# toggles (aria-pressed, any number lit), one tap lighting a second, the check
# sheet with a row per pass, one Save, Undo of the whole run; "tick" and
# "untick" by voice (the order matched as heard, then run).
TEA = tpl(99130, "Review per project", "input:: proj choices(Alpha|Beta|Gamma) \"Projects\" = Alpha\neach:: proj\n"
          "kind:: task\ntitle:: Review {=proj} ({=each.n} of {=each.of})\n\n- review {=proj}\n")
PRESSED = "() => [...document.querySelectorAll('#dlg .tplchs button')].map(b => [b.dataset.v, b.getAttribute('aria-pressed'), b.offsetWidth, b.offsetHeight])"
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 390, "height": 844}, True), ("desk", {"width": 1280, "height": 800}, False)):
        fake = Fake(perf.journal(200) + [TEA])
        ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
        ctx.route(perf.BASE + "/**", fake)
        ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(perf.PAGE)
        page.wait_for_function("st.all.length >= 200 && !st.loading && st.byId.has(99130) && !needsBody(st.byId.get(99130))", timeout=120000)
        tap = (lambda sel: page.tap(sel)) if mob else (lambda sel: page.click(sel))
        def shot(name):
            if shots:
                page.wait_for_timeout(700)
                page.screenshot(path=str(shots / f"tpleach-{size}-{name}.png"))
        page.evaluate("hideToast(); useTemplate(st.byId.get(99130))")
        page.wait_for_function("$('#tplOk') && document.querySelector('#dlg .tplchs')", timeout=5000)
        pr = page.evaluate(PRESSED)
        ok([x[:2] for x in pr] == [["Alpha", "true"], ["Beta", "false"], ["Gamma", "false"]], f"{size}: the toggles, the default lit  {pr}")
        ok(all(x[2] >= 44 and x[3] >= 44 for x in pr), f"{size}: each toggle 44px  {[x[2:] for x in pr]}")
        # one tap lights a second: feedback in the same frame, the first kept
        tap("#dlg .tplchs button[data-v=Beta]")
        pr = page.evaluate(PRESSED)
        ok([x[1] for x in pr] == ["true", "true", "false"], f"{size}: one tap: two lit  {[x[1] for x in pr]}")
        shot("sheet")
        # by voice: tick and untick, matched against the shown options
        said = page.evaluate("""() => { const out = [];
          for (const w of ["tick gamma", "untick gamma"]) { const m = vMatch(vWords(w), 0); out.push(m ? m.cmd.say : null); m.cmd.fn(m.arg); out.push($('#tplIn0').value); }
          return out; }""")
        ok(said == ["tick {*}", "Alpha, Beta, Gamma", "untick {*}", "Alpha, Beta"], f"{size}: “tick gamma” and “untick gamma”  {said}")
        tap("#tplOk")
        page.wait_for_function("document.querySelector('#dlg.tplsave')", timeout=5000)
        rs = page.evaluate(ROWS_SHEET)
        ok(len(rs) == 2 and "Review Alpha (1 of 2)" in rs[0]["text"] and "Review Beta (2 of 2)" in rs[1]["text"], f"{size}: the check sheet, a row per pass  {[r['text'][:40] for r in rs]}")
        ok(page.text_content("#tplSave") == "Save 2", f"{size}: Save 2")
        shot("check")
        n0 = len(fake.log)
        tap("#tplSave")
        page.wait_for_function("!document.querySelector('#ov').classList.contains('on')", timeout=5000)
        w = fake.log[n0:]
        ok([x[0] for x in w] == ["POST", "POST"] and w[0][3] and w[1][3] and w[0][3] != w[1][3], f"{size}: two POSTs, each its own key  {[(x[0], x[3]) for x in w]}")
        ok([x[2].get("title") for x in w] == ["Review Alpha (1 of 2)", "Review Beta (2 of 2)"], f"{size}: in the input's order")
        t = page.text_content("#toast")
        ok("2 made" in t and "Undo" in t, f"{size}: one toast for the run, with Undo  ({t!r})")
        shot("toast")
        made = [r["id"] for r in fake.rows if r["id"] != 99130 and r.get("title", "").startswith("Review ")]
        tap("#toast .tact")
        page.wait_for_function("$('#toast').textContent.indexOf('deleted') >= 0", timeout=5000)
        ok(len(made) == 2 and all(fake.by[i]["deleted"] == 1 for i in made), f"{size}: one Undo: both made ones deleted  {made}")
        # none lit holds Fill
        page.evaluate("hideToast(); useTemplate(st.byId.get(99130))")
        page.wait_for_function("document.querySelector('#dlg .tplchs')", timeout=5000)
        tap("#dlg .tplchs button[data-v=Alpha]")
        tap("#tplOk")
        page.wait_for_function("!$('#tplIn0w').hidden", timeout=3000)
        ok("pick one at least" in page.text_content("#tplIn0w") and not page.evaluate("!!document.querySelector('#dlg.tplsave')"), f"{size}: none lit: Fill holds, said")
        page.keyboard.press("Escape")
        ok(not errs, f"{size}: no page error  {errs[:2]}")
        ctx.close()
    b.close()

print(f"tplsheet: {len(fails)} failures")
sys.exit(1 if fails else 0)
