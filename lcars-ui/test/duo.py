#!/usr/bin/env python3
# test/duo.py (~100s, --gate ~7.5 min, --column ~3.5; no server; a heavy job): the console on the iPhone
# Duo's viewports (docs/design/iphone-duo.md; Safari 27.1's table, WebKit's
# "WebKit Features for Safari 27.1"), in headless Chromium with touch
# against perf.py's fake API. Slice A of the Duo work: a measurement, not
# yet a gate - run.sh does not run it until slices B and C make it pass.
#
#   duo.py [--sizes DUO_OUT,DUO_OUT_L,DUO_IN_L] [--json FILE] [--shots DIR]
#       every screen of SCREENS at each size, with a finger: targets.py's
#       probe (44px each way, none under a neighbour's, SHORT's allowances),
#       every control reachable on screen (scrolled into view if it must
#       be), the open sheet or dialog inside the screen or scrolling inside,
#       the editor's field with a keyboard up (KB_PORTRAIT / KB_LANDSCAPE,
#       assumed: no keyboard height for the Duo is published), the header's
#       pills, and axe.py's run (its AXE_LEFT allowed).
#       At a size under 420px tall (DUO_OUT_L: ui-rules.md, "Fits 368"),
#       also: the list showing four rows or more with the search shown, and
#       no version mark beside the clock. At a size of REST: the list at rest
#       that tall or more (a phone's head is not drawn while the search is
#       empty, and upright its switch is one pill on the search's row) and,
#       with a finger, its head drawn again once a word is typed.
#   duo.py --gate                       (rule:fits368, ui-rules.md "Fits 368")
#       the fit walk at slice B's three sizes (DUO_OUT_L, DUO_OUT,
#       DUO_SPLIT), the tablet's two (DUO_IN, DUO_IN_L: slice C2), an
#       iPhone on its side (PHONE_SIDE, 852x393: the short phone since C2)
#       and upright (PHONE, 390x844: the list's floor),
#       then the turn walk and the column walk: run.sh's screens stage runs
#       it, the column walk apart (--gate --no-column, and --column once
#       keyboard.py is done). At the tablet's sizes the editor with the keyboard up keeps 6
#       lines clear.
#   duo.py --column [--shots DIR]      (the column's Back, iphone-duo.md 12)
#       the outer display upright (perf.DUO_OUT, the Duo's 466-point screen
#       stood in for; the page served over http): Back in the system's
#       84-point column, the console left of it - its box against the
#       rail and every layer, under the scrims; a tap landing where the
#       browser's Back lands from five pages, pressed in the tap's frame, a
#       double tap one step; none with no step below, loading or not; none
#       at the other sizes or on a phone as narrow. Then one of the inner
#       display's two windows (WINS: the strip on the right, and on the
#       left): the column measured and on the strip's side, the console in
#       the part shown; and where the widening does not take, no column,
#       the page's own tag back, the console as with no Duo's screen.
#   duo.py --turn [--json FILE] [--shots DIR]
#       the open phone turned: a live page resized 669x867 -> 951x585 ->
#       669x867 with the editor open (iphone-duo.md 13: upright the list a
#       44px rail and the entry the rest, on its side the split; the rail's
#       and the fold button's taps either way up, forgotten by the next
#       turn, a row picked and Close), then the filters drawer, then the ⋯
#       sheet, then the pane's switch on Tasks; and unfolded, 382x580 ->
#       669x867 -> 382x580, with the editor open (the phone's layer becomes
#       the tablet's entry beside the list's rail, and back); after each step, nothing stuck (the
#       editor's pane, the drawer's scrim, the sheet's tiles and place, the
#       switch on screen).
#   duo.py --segments [--json FILE] [--shots DIR]     (slice D, iphone-duo.md 9)
#       the poses: Chromium's own Viewport Segments API, a fold emulated by
#       CDP (Emulation.setDeviceMetricsOverride's displayFeature; Playwright's
#       screenshot re-sends the metrics and drops it, so --shots captures by
#       CDP), a 20px hinge: the book (the fold upright) and the laptop (the
#       fold across) at 669x867 and 951x585, with a finger. Each screen of
#       SEG_SCREENS: the queries match, no control's visible part on the
#       hinge, every control reachable, the sheet inside the screen or
#       scrolling; the book's split on the fold (the list the left segment,
#       the entry the right), a sheet, the toast and the drawer each in one
#       segment; the laptop's read above and tapped below (the list's rows
#       and the entry's text in the upper segment, the header, the list's
#       controls, the entry's head and bar, a sheet and the toast in the
#       lower). Then the same fold at a mouse: the tablet's layout, as if
#       no fold were there (the blocks are a finger's).
#
# PROBE and SHORT are read from targets.py's source, RUN, TAGS and AXE_LEFT
# from axe.py's, so the three never drift. Exits 1 on any finding.
import ast, json, pathlib, re, sys, urllib.parse
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import perf
import code_fake
from playwright.sync_api import sync_playwright

_t = (HERE / "targets.py").read_text()
PROBE = re.search(r'^PROBE = r"""(.*?)"""', _t, re.S | re.M).group(1)
SHORT = ast.literal_eval(re.search(r"^SHORT = (\{.*?^\})", _t, re.S | re.M).group(1))
_a = (HERE / "axe.py").read_text()
AXE_RUN = re.search(r'^RUN = """(.*?)"""', _a, re.S | re.M).group(1)
AXE_TAGS = ast.literal_eval(re.search(r"^TAGS = (\[.*?\])", _a, re.S | re.M).group(1))
AXE_LEFT = ast.literal_eval(re.search(r"^AXE_LEFT = (\{.*?^\})", _a, re.S | re.M).group(1))
AXE = (HERE.parent.parent / "vendor" / "axe-core" / "axe.min.js").read_text()

# the on-screen keyboard's height, CSS px, assumed from today's iPhones (no
# figure is published for the Duo's displays): with the predictive row
KB_PORTRAIT, KB_LANDSCAPE = 290, 200

args = sys.argv[1:]
def opt(name, default=None):
    if name in args:
        return args[args.index(name) + 1]
    return default
JSON_OUT, SHOTS = opt("--json"), opt("--shots")
GATE = ("DUO_OUT_L", "DUO_OUT", "DUO_SPLIT", "DUO_IN", "DUO_IN_L", "PHONE_SIDE", "PHONE")
# the list's height at rest, CSS px: the floor a size holds (main read 291
# and 555 with the list's head drawn and the switch on a row of its own: the
# head is 51px, the switch's row 51 more; and 633 at the desk's size with the
# match options open under the search: --sizes DESKTOP)
REST = {"DUO_OUT": 396, "PHONE": 652, "DESKTOP": 683}
LISTH = "() => Math.round(document.querySelector('#listwrap').getBoundingClientRect().height)"
SIZES = list(GATE) if "--gate" in args else opt("--sizes", "DUO_OUT,DUO_OUT_L,DUO_IN_L").split(",")
if SHOTS and __name__ == "__main__":
    pathlib.Path(SHOTS).mkdir(parents=True, exist_ok=True)

fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c:
        fails.append(msg)

# the planner's blocks, as targets.py gives them (perf.py's journal has none)
PLAN_JS = "(() => { const td = calToday(); st.all.slice(0, 48).forEach((e, i) => { const a = calShiftDays(td, (i * 11) % 120 - 30); e.start_date = fmtUtc(calDate(a)); e.end_date = fmtUtc(new Date(calDate(calShiftDays(a, 2 + i % 25)).getTime() + 86399e3)); }); openPlanner(); })()"
RESET = ("hideToast(); fdClose(); if ($('#ov.on')) shutOv(); vx.on = false; vNote(''); vPaint(); fdoor.state = 'off'; fdoor.auto = ''; fdoor.line = ''; fdoorPaint();"
         " closeOv(); closeEditor(); closeDrawer(); swOpen(false); showAs('list', { quiet: true });"
         # the list at its top for every screen: REACH's scrollIntoView left it
         # wherever the screen before ended, and a screen with a bar floating
         # over the rows was then probed at a place no step chose (TODO.md: a
         # day bar's Read cut by the front door's bar's edge at some scrolls)
         " document.querySelector('#list').scrollTop = 0")
# (name, how its button opens it, ms to settle): each opened by the function
# its control calls, so the same steps run at the phone's width and the desk's
SCREENS = (
    ("the list", "0", 300),
    ("the reader", "select(st.view[0].id); setRead(true)", 700),
    ("the editor", "select(st.view[0].id); document.querySelector('#rwmode button[data-v=edit]').click()", 600),
    ("the ⋯ sheet", "openMore()", 500),
    ("the filters drawer", "openDrawer()", 500),
    ("Tasks", "showAs('tasks')", 900),
    ("the month", "calOpen('month', dayKey(st.all[0].created_at_utc))", 600),
    ("the planner", PLAN_JS, 900),
    ("a chat", "chatsOpen(chatNewThread().id)", 800),
    ("the front door's bar", "fdoor.state = 'listening'; fdoor.line = 'adding a line to the entry'; fdoorPaint()", 400),
    ("the voice HUD", "vx.on = true; vNote('listening for an order'); vPaint()", 300),
    ("a toast over the list", "toast('saved', false, { label: 'Undo', fn() {} })", 400),
    ("the palette", "openPalette()", 500),
    ("the speed dial", "fdOpen()", 400),
    ("the templates", "openTemplates()", 600),
    ("a template's sheet", "openTemplates(); setTimeout(() => document.querySelector('#pkrows .pkr').click(), 250)", 900),
    # Number One's question by data over the chat's box (no1-questions-in-chat
    # BUG-1): the stock asks, and a question as long as Hermes's model writes
    ("a question by data", code_fake.QUESTION, 1200),
    ("an approval by data", code_fake.APPROVAL, 1200),
    ("a long question by data", code_fake.QUESTION.replace("fake-q1", "fake-q3"), 1200),
    # a phone upright's pill pressed: the five tabs on a row of their own
    # (anywhere else the lit tab's press is no change)
    ("the switch open", "document.querySelector('#laysw .on').click()", 300),
)
LONGQ = json.loads(json.dumps(code_fake.HERMES["asks"]["clarify"]))
LONGQ["questions"][0].update(text="Before the fix lands, which branch should take it, given that the release is frozen, "
                             "the tests on the other branch are red and the reviewer is away? " * 6,
                             choices=["main, after the freeze is lifted", "a new branch cut from the last green build",
                                      "the reviewer's own branch, rebased", "wait until Monday"])
code_fake.ASKERS["fake-q3"] = ("clarify", LONGQ)
# a chat's message box, the one shown: wholly on the screen (null with no chat up)
BOX = """() => { const b = [...document.querySelectorAll('.chbox')].find(x => x.getClientRects().length);
  if (!b) return null; const r = b.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight + 0.5; }"""

# every control a finger can reach on this screen: on the screen, or brought
# onto it by its scroller. With a sheet up, the sheet's controls only; with
# the drawer out, the drawer's and the header's.
REACH = r"""() => {
  const sel = 'button,a[href],[role=button],select,input,textarea,summary';
  const name = el => el.id ? '#' + el.id : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const ov = document.querySelector('#ov.on #dlg');
  const drawer = document.body.dataset.drawer === 'on' && getComputedStyle(document.querySelector('#scrim')).opacity > 0.5;
  const root = ov || document.body;
  const out = [];
  // 8px of slack: a ribbon's head hangs 6px into the gutter by design, its
  // words and its middle on the screen
  const inside = r => r.left >= -8 && r.top >= -8 && r.right <= innerWidth + 8 && r.bottom <= innerHeight + 8;
  for (const el of root.querySelectorAll(sel)) {
    if (drawer && !el.closest('#side,header')) continue;
    // the phone's drawer slid away, and the planner's blocks on a chart that
    // pans by a drag (each has its twin in the Ahead list): not out of reach
    if (!drawer && !deskLay() && el.closest('#side')) continue;
    if (el.matches('.plb')) continue;
    // a closed <details>' body (the editor's Details, the reader's Media):
    // laid out, never drawn, a tap on its summary away
    if (el.closest('details:not([open]) > :not(summary)')) continue;
    if (el.closest('.item') && !el.matches('.tplay')) continue;
    if (el.matches('.md a, .md a *, .md button.var, .sins a')) continue;
    let r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.pointerEvents === 'none' || +cs.opacity === 0) continue;
    // a slid-out drawer's or a closed layer's control is not shown at all
    let hid = false;
    for (let p = el; p && p !== document.body; p = p.parentElement) {
      const pc = getComputedStyle(p);
      if (+pc.opacity === 0 || pc.visibility === 'hidden') { hid = true; break; }
    }
    if (hid) continue;
    if (inside(r)) continue;
    el.scrollIntoView({ block: 'center', inline: 'center' });
    r = el.getBoundingClientRect();
    if (inside(r)) continue;
    // past the screen's edge with no scroller to bring it back: out of reach
    out.push({ el: name(el), text: (el.getAttribute('aria-label') || el.textContent || el.placeholder || '').trim().slice(0, 24),
               box: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] });
  }
  return out;
}"""

# the sheet or dialog up, and the drawer out: inside the screen, or taller
# than it and scrolling inside (a scroller whose content runs past it)
SHEET = r"""() => {
  const out = [];
  const scrolls = box => [box, ...box.querySelectorAll('*')].some(x => {
    const cs = getComputedStyle(x);
    return /(auto|scroll)/.test(cs.overflowY) && x.scrollHeight > x.clientHeight + 1 && x.clientHeight > 40; });
  const look = (what, box) => {
    const r = box.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    const cut = r.top < -1 || r.bottom > innerHeight + 1;
    // content past the box's own bottom, clipped with no scroller: lost
    const lost = [...box.querySelectorAll('button,a[href],input,textarea,select')].filter(b => {
      const q = b.getBoundingClientRect(); return q.height > 0 && q.top >= r.bottom - 1 && !scrolls(box); }).length;
    // a tile or button that clips its own words (its label's second line
    // under its foot: the ⋯ sheet's rows squeezed to 52px at 382x580 until C1)
    const clip = [...box.querySelectorAll('.shtile, button')].filter(b => {
      if (!b.getClientRects().length || !/(hidden|clip)/.test(getComputedStyle(b).overflowY)) return false;
      return b.scrollHeight > b.clientHeight + 1; }).map(b => (b.textContent || '').trim().slice(0, 24));
    out.push({ what, top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height), vh: innerHeight,
               cut, scrolls: scrolls(box), lost, clip });
  };
  const dlg = document.querySelector('#ov.on #dlg');
  if (dlg) look('#dlg.' + dlg.className.split(' ').join('.'), dlg);
  if (document.body.dataset.drawer === 'on') look('#side (the drawer)', document.querySelector('#side'));
  return out;
}"""

# the editor's field with the keyboard up: the page at the height the
# keyboard leaves (the visual viewport), the caret at the text's end; the
# field's lines on screen and clear of every fixed or sticky bar over it
FIELD = r"""(kb) => {
  const f = document.querySelector('#content');
  if (!f) return null;
  f.focus(); f.setSelectionRange(f.value.length, f.value.length);
  // the rows of the screen where a finger on the field's middle lands on the
  // field itself: what a bar, a toast or the screen's edge leave of it
  const r = f.getBoundingClientRect(), x = r.left + r.width / 2;
  let px = 0;
  const over = new Set();
  // kb: a keyboard laid over the page's foot, the layout left as it is
  // (iOS does not resize it for its keyboard): its rows are not the field's
  for (let y = 0; y < innerHeight - (kb || 0); y++) {
    const h = document.elementFromPoint(x, y);
    if (h === f) px++;
    else if (h && y >= r.top && y < r.bottom) { const b = h.closest('[id]'); if (b) over.add('#' + b.id); }
  }
  const lh = parseFloat(getComputedStyle(f).lineHeight) || 20;
  return { vh: innerHeight, field: px, lines: +(px / lh).toFixed(1), over: [...over].slice(0, 6) };
}"""

# the list's rows (an entry's or a day's) wholly on the screen and not under
# anything (the header's bar, a bar at the foot): what the list shows at once
ROWS = r"""() => {
  const all = [...document.querySelectorAll('#list .item, #list .day')];
  return all.filter(e => { const r = e.getBoundingClientRect();
    if (r.height < 20 || r.top < 0 || r.bottom > innerHeight + 0.5) return false;
    const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return h && e.contains(h); }).length;
}"""
SEARCH = """() => { const q = document.querySelector('#q'), r = q.getBoundingClientRect();
  return r.height >= 40 && r.top >= 0 && r.bottom <= innerHeight; }"""
VER = """() => { const v = document.querySelector('header .ver'); return !!v && v.getClientRects().length > 0; }"""

PILLS = """() => [...document.querySelectorAll('header .pill, header button')].filter(b => b.getClientRects().length)
  .map(b => { const r = b.getBoundingClientRect(); return [b.id || b.className, Math.round(r.height), r.right <= innerWidth + 0.5 && r.left >= -0.5]; })"""

def page(b, vp, touch=True):
    ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.route(perf.BASE + "/engineer**", code_fake.serve)
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    return pg

def axe(pg):
    if not pg.evaluate("typeof axe !== 'undefined'"):
        pg.add_script_tag(content=AXE)
    vs = pg.evaluate(AXE_RUN, AXE_TAGS)
    new = []
    for v in vs:
        for node in v["nodes"]:
            if not any(k[0] == v["id"] and k[1] in node for k in AXE_LEFT):
                new.append(f"{v['id']}: {node[:90]}")
    return new

def shot(pg, size, name):
    if SHOTS:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("⋯", "more")).strip("-")
        pg.screenshot(path=str(pathlib.Path(SHOTS) / f"{size.lower()}-{slug}.png"))

# a made-up template with three inputs (tplsheet.py's), for the templates'
# picker and its sheet
TPL = {"id": 99001, "kind": "template", "title": "Expense",
       "content": "kind:: expense\ninput:: amount number \"Amount\"\ninput:: paid choice(card|cash|transfer) \"Paid by\" = card\n"
                  "input:: note text Note\ntitle:: Expense {=amount}\n\n{date}, paid by {=paid}. {=note}\n",
       "value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0,
       "created_at_utc": "2026-01-02 09:00:00", "last_modified_at_utc": "2026-01-02 09:00:00",
       "start_date": "", "end_date": ""}
TPL["content_length"] = len(TPL["content"])
rows = perf.journal(300) + [TPL]
errs, report = [], {}

def fit_walk(p):
    b = p.chromium.launch()
    for size in SIZES:
        vp = getattr(perf, size)
        # every size with a finger but the desk's (perf.DESKTOP, a mouse),
        # named for the before-and-after pictures beside the Duo's
        touch = size != "DESKTOP"
        pg = page(b, vp, touch)
        rep = report.setdefault(size, {"viewport": vp, "touch": touch, "screens": {}})
        print(f"== {size} {vp['width']}x{vp['height']} ({'touch' if touch else 'mouse'})")
        pills = pg.evaluate(PILLS)
        short = [x for x in pills if x[1] < 44 or not x[2]]
        rep["header"] = pills
        # a finger's 44px, as the screens' probe below: the desk's header under
        # a mouse is 28-30px by its design, still asked to be on the screen
        if not touch:
            short = [x for x in pills if not x[2]]
        ok(not short, f"{size}: the header's controls {'44px tall and ' if touch else ''}on the screen ({short})")
        if vp["height"] <= 420:
            rep["rows"] = n = pg.evaluate(ROWS)
            ok(n >= 4 and pg.evaluate(SEARCH), f"{size}: the list shows four rows or more, the search shown ({n})")
            ok(not pg.evaluate(VER), f"{size}: no version mark beside the clock under 420px tall")
        if size in REST:
            rep["list"] = h = pg.evaluate(LISTH)
            ok(h >= REST[size], f"{size}: the list at rest is {REST[size]}px tall or more ({h})")
            if touch:
                pg.fill("#q", "arena")
                pg.wait_for_timeout(300)
                ok(pg.evaluate("document.querySelector('#listhead').getClientRects().length > 0"),
                   f"{size}: a word typed, the list's head is drawn again")
                pg.fill("#q", "")
                pg.wait_for_timeout(300)
        for name, js, ms in SCREENS:
            pg.evaluate(RESET)
            pg.wait_for_timeout(300)
            try:
                pg.evaluate(js)
            except Exception as e:
                ok(False, f"{size} {name}: did not open ({str(e).splitlines()[0][:80]})")
                continue
            pg.wait_for_timeout(ms)
            shot(pg, size, name)
            s = rep["screens"][name] = {}
            # before REACH's scrollIntoView, which scrolls even an overflow:hidden box
            s["box"] = pg.evaluate(BOX)
            s["targets"] = pg.evaluate(PROBE, SHORT)
            s["axe"] = axe(pg)
            s["sheet"] = pg.evaluate(SHEET)
            s["reach"] = pg.evaluate(REACH)
            # the 44px rule is a finger's ((pointer:coarse), ui-rules.md
            # "Targets"): a mouse desk's controls are measured for the report
            # and held to nothing, so its run passes when its floor holds
            if touch:
                for x in s["targets"][:8]:
                    print("       " + json.dumps(x, ensure_ascii=False))
                ok(not s["targets"], f"{size} {name}: every control 44px with a finger ({len(s['targets'])} not)")
            for x in s["reach"][:8]:
                print("       " + json.dumps(x, ensure_ascii=False))
            ok(not s["reach"], f"{size} {name}: every control on the screen or scrolled to it ({len(s['reach'])} not)")
            bad = [x for x in s["sheet"] if (x["cut"] and not x["scrolls"]) or x["lost"]]
            ok(not bad, f"{size} {name}: the sheet inside the screen or scrolling inside ({s['sheet']})")
            clip = [c for x in s["sheet"] for c in x["clip"]]
            ok(not clip, f"{size} {name}: no tile or button in it cuts its own words ({clip})")
            ok(s["box"] is not False, f"{size} {name}: a chat's message box on the screen")
            if name == "a chat":
                # LA-1 (spec.md): beside the list, the two headers one top and one height, Receptionist in its row
                hh = pg.evaluate("""() => ['.chlistp .chhdr', '.chth .chhdr', '#chfdoor', '#chclose'].map(q => document.querySelector(q)).map(e => { const r = e.getBoundingClientRect(); return e.getClientRects().length ? [Math.round(r.top), Math.round(r.height)] : null; })""")
                two = hh[0] and hh[1]
                ok(not two or (abs(hh[0][0] - hh[1][0]) <= 1 and abs(hh[0][1] - hh[1][1]) <= 1 and abs(hh[2][0] - hh[3][0]) <= 22),
                   f"{size} a chat: beside the list, the two headers one top and height, Receptionist in its row (LA-1, [list, thread, Receptionist, back] {hh})")
            for x in s["axe"][:4]:
                print("       " + x)
            ok(not s["axe"], f"{size} {name}: axe finds nothing but AXE_LEFT's ({len(s['axe'])})")
        # the editor with the keyboard up: the page at the height it leaves
        if not touch:
            pg.context.close()
            continue
        pg.evaluate(RESET)
        pg.evaluate(SCREENS[2][1])
        pg.wait_for_timeout(600)
        kb = KB_LANDSCAPE if vp["width"] > vp["height"] else KB_PORTRAIT
        # The page at the height the keyboard leaves, as slice B measured the
        # phone's sizes; where that height would be another layout (951x585's
        # 385 is the short phone's), the keyboard lies over the page instead,
        # as iOS lays it: the layout is the tablet's, its foot under the keys.
        over = vp["width"] >= 600 and vp["height"] > 420 and vp["height"] - kb <= 420
        if not over:
            pg.set_viewport_size({"width": vp["width"], "height": vp["height"] - kb})
        pg.wait_for_timeout(400)
        f = pg.evaluate(FIELD, kb if over else 0)
        shot(pg, size, "the editor, the keyboard up")
        rep["keyboard"] = dict(f or {}, kb=kb, over=over)
        need = 6 if vp["width"] >= 600 and vp["height"] > 420 else 3
        ok(f and f["lines"] >= need, f"{size} the editor, the keyboard up ({kb}px{', over the page' if over else ''}): {need} lines of the field clear of the bars ({f})")
        pg.set_viewport_size(vp)
        pg.context.close()
    b.close()

# ---------- the open phone turned ----------
IN, IN_L = perf.DUO_IN, perf.DUO_IN_L
STATE = r"""() => {
  const box = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect();
    const cs = getComputedStyle(e); return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom),
      w: Math.round(r.width), on: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && r.right > 0 && r.left < innerWidth }; };
  const top = (x, y) => { const h = document.elementFromPoint(x, y); return h ? (h.closest('#listrail,#list,#editpane,#side,#scrim,#dlg,header') || h).id || h.tagName : null; };
  // the scrim is the phone's alone: display:none on the desk keeps its opacity
  const sc = getComputedStyle(document.querySelector('#scrim')), scOn = sc.display !== 'none';
  const tiles = document.querySelectorAll('#ov.on #dlg.more .shtile').length;
  const shown = q => { const e = document.querySelector(q); return !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  return { w: innerWidth, pane: document.body.dataset.pane, closeX: shown('#bClose'), back: shown('#bBack'), drawer: document.body.dataset.drawer, mobile: phoneLay(),
    list: box('#list'), editpane: box('#editpane'), rail: box('#listrail'), hide: box('#bListHide'), tlist: document.body.dataset.tlist || '',
    lnew: box('#lnew'), dots: box('#bEdMore'), newHit: (() => { const b = document.querySelector('#lnew'), r = b.getBoundingClientRect(); return r.width > 0 && b.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); })(),
    sel: st.sel ? st.sel.id : 0, listTop: document.querySelector('#list').scrollTop,
    railMid: (() => { const r = document.querySelector('#listrail').getBoundingClientRect(); return r.width > 0 ? top(r.left + r.width / 2, r.top + r.height / 2) : null; })(), side: box('#side'), scrim: { op: scOn ? +sc.opacity : 0, pe: scOn ? sc.pointerEvents : 'none' },
    ov: document.querySelector('#ov').classList.contains('on'), dlg: box('#ov.on #dlg'), tiles,
    tilesNow: moreShown().length,
    sw: [...document.querySelectorAll('#laysw button')].map(b => { const r = b.getBoundingClientRect();
      return [b.dataset.v, Math.round(r.width), Math.round(r.height), r.width > 0 && r.left >= -0.5 && r.right <= innerWidth + 0.5]; }),
    midList: (() => { const l = document.querySelector('#list').getBoundingClientRect();
      return l.width > 0 ? top(l.left + l.width / 2, Math.min(innerHeight - 2, l.top + 120)) : null; })(),
    mid: top(innerWidth / 2, innerHeight / 2) };
}"""

# the poses (slice D): (name, the fold's orientation, size); the fold's band
# is 20px, its middle the screen's
SEG_POSES = (("book", "vertical", "DUO_IN"), ("book", "vertical", "DUO_IN_L"),
             ("laptop", "horizontal", "DUO_IN_L"), ("laptop", "horizontal", "DUO_IN"))
SEG_MASK = 20
SEG_SCREENS = (
    ("the list", "0", 300),
    ("the reader", SCREENS[1][1], 700),
    ("the editor", SCREENS[2][1], 600),
    ("the ⋯ sheet", "openMore()", 500),
    ("the filters drawer", "openDrawer()", 500),
    ("the month", SCREENS[6][1], 600),
    ("a toast over the reader", SCREENS[1][1] + "; toast('saved', false, { label: 'Undo', fn() {} })", 700),
    ("the voice HUD", SCREENS[1][1] + "; vx.on = true; vNote('listening for an order'); vPaint()", 700),
)
# every control's visible part (its box cut by every clipping ancestor),
# where a finger on its middle lands on it: [name, box, zone]
SEG_CTRLS = r"""() => {
  const sel = 'button,a[href],[role=button],[role=slider],select,input,textarea,summary,.item,.day';
  const name = el => el.id ? '#' + el.id : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const zone = el => el.closest('#toast') ? 'toast' : el.closest('#vhud') ? 'vhud' : el.closest('#ov.on') ? 'dlg'
      : el.closest('#side') ? 'side' : el.closest('header') ? 'header' : el.closest('#listwrap') ? 'rows'
      : el.closest('#listpane') ? 'listctl' : el.closest('#edhead,#edactions') ? 'edbar'
      : el.closest('#edbody,#readbody') ? 'text' : 'other';
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    const r0 = el.getBoundingClientRect();
    if (r0.width < 1 || r0.height < 1) continue;
    let [l, t, r, b] = [r0.left, r0.top, r0.right, r0.bottom];
    for (let p = el.parentElement; p; p = p.parentElement) {
      const cs = getComputedStyle(p);
      if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') {
        const q = p.getBoundingClientRect();
        l = Math.max(l, q.left); t = Math.max(t, q.top); r = Math.min(r, q.right); b = Math.min(b, q.bottom);
      }
    }
    l = Math.max(l, 0); t = Math.max(t, 0); r = Math.min(r, innerWidth); b = Math.min(b, innerHeight);
    if (r - l < 2 || b - t < 2) continue;
    const h = document.elementFromPoint((l + r) / 2, (t + b) / 2);
    if (!h || !(el === h || el.contains(h) || h.contains(el) && h !== document.body)) continue;
    out.push([name(el), [Math.round(l), Math.round(t), Math.round(r), Math.round(b)], zone(el)]);
  }
  return out;
}"""
SEG_STATE = r"""() => {
  const box = s => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null;
    const r = e.getBoundingClientRect(); return r.width && r.height ? [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)] : null; };
  return { book: matchMedia('(horizontal-viewport-segments:2)').matches, laptop: matchMedia('(vertical-viewport-segments:2)').matches,
    coarse: matchMedia('(pointer:coarse)').matches, segs: (window.viewport && viewport.segments || []).map(r => [r.x, r.y, r.width, r.height]),
    pane: document.body.dataset.pane || '', splitw: getComputedStyle(document.documentElement).getPropertyValue('--splitw').trim(),
    order: getComputedStyle(document.querySelector('header')).order,
    listpane: box('#listpane'), editpane: box('#editpane'), dlg: box('#ov.on #dlg'), side: document.body.dataset.drawer === 'on' ? box('#side') : null,
    toast: box('#toast.on'), header: box('header'), listwrap: box('#listwrap'), edbody: box('#edbody') || null, readbody: box('#readbody'),
    edhead: box('#edhead'), edactions: box('#edactions'), searchbar: box('#searchbar'), lfoot: box('#lfoot') };
}"""

def seg_page(b, vp, orient, touch=True):
    """A page with a fold: CDP's display feature at the screen's middle."""
    ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    cdp = ctx.new_cdp_session(pg)
    span = vp["width"] if orient == "vertical" else vp["height"]
    off = span // 2 - SEG_MASK // 2
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": vp["width"], "height": vp["height"], "deviceScaleFactor": 2,
             "mobile": touch, "displayFeature": {"orientation": orient, "offset": off, "maskLength": SEG_MASK}})
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    return pg, cdp, (off, off + SEG_MASK)

def seg_shot(cdp, name):
    if SHOTS:
        import base64
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("⋯", "more")).strip("-")
        (pathlib.Path(SHOTS) / f"seg-{slug}.png").write_bytes(base64.b64decode(cdp.send("Page.captureScreenshot", {"format": "png"})["data"]))

def seg_walk(p):
    b = p.chromium.launch()
    rep = report.setdefault("segments", {})
    for pose, orient, size in SEG_POSES:
        vp = getattr(perf, size)
        pg, cdp, (h0, h1) = seg_page(b, vp, orient)
        tag = f"{pose} {vp['width']}x{vp['height']}"
        s0 = pg.evaluate(SEG_STATE)
        ok(s0[pose] and s0["coarse"] and len(s0["segs"]) == 2,
           f"{tag}: Chromium's segments emulated, the {pose}'s query matching ({s0['segs']})")
        if not s0[pose]:
            pg.context.close()
            continue
        A, B = s0["segs"]
        for name, js, ms in SEG_SCREENS:
            pg.evaluate(RESET)
            pg.wait_for_timeout(300)
            pg.evaluate(js)
            pg.wait_for_timeout(ms)
            st, ctrls = pg.evaluate(SEG_STATE), pg.evaluate(SEG_CTRLS)
            rep.setdefault(tag, {})[name] = dict(st, ctrls=len(ctrls))
            seg_shot(cdp, f"{tag} {name}")
            full = pose == "book" and st["pane"] != "edit"
            # the fold's band: nothing a finger taps or an eye reads on it (in
            # the book with no entry open, the list's full width is D1's)
            ax = 0 if orient == "vertical" else 1
            on = [c[0] for c in ctrls if c[1][ax] < h1 and c[1][ax + 2] > h0 and not (full and c[2] in ("rows", "listctl"))
                  and c[2] != "other"]
            ok(not on, f"{tag}, {name}: no control on the hinge ({h0}-{h1}){': ' + ', '.join(on[:8]) if on else ''}")
            gone = pg.evaluate(REACH)
            ok(not gone, f"{tag}, {name}: every control reachable{': ' + json.dumps(gone[:4], ensure_ascii=False) if gone else ''}")
            for sh in pg.evaluate(SHEET):
                ok(not sh["cut"] or sh["scrolls"], f"{tag}, {name}: {sh['what']} inside the screen or scrolling ({sh})")
            within = lambda bx, seg: bx and bx[0] >= seg[0] - 1 and bx[2] <= seg[0] + seg[2] + 1 and bx[1] >= seg[1] - 1 and bx[3] <= seg[1] + seg[3] + 1
            if pose == "book":
                if st["pane"] == "edit":
                    ok(within(st["listpane"], A) and within(st["editpane"], B),
                       f"{tag}, {name}: the split on the fold, the list the left segment, the entry the right ({st['listpane']}, {st['editpane']})")
                elif name == "the list":
                    ok(st["listpane"] and st["listpane"][2] >= vp["width"] - 1, f"{tag}, the list: full width with no entry open ({st['listpane']})")
                for what, seg in (("dlg", B), ("toast", B), ("side", A)):
                    if st[what]:
                        ok(within(st[what], seg), f"{tag}, {name}: the {what} in one segment ({st[what]} in {seg})")
            else:
                ok(st["order"] == "2" and within(st["header"], B), f"{tag}, {name}: the header in the lower segment ({st['header']})")
                low = {"header", "listctl", "edbar", "dlg", "toast"}
                up = {"rows", "text"}
                wrong = [c[0] for c in ctrls if c[2] in low and not within(c[1], B)] + \
                        [c[0] for c in ctrls if c[2] in up and not within(c[1], A)]
                ok(not wrong, f"{tag}, {name}: read above, tapped below{': ' + ', '.join(wrong[:8]) if wrong else ''}")
        pg.context.close()
        # the same fold at a mouse: the blocks are a finger's, so the
        # tablet's own layout (C2's split width, the header on top)
        pg, cdp, _ = seg_page(b, vp, orient, touch=False)
        pg.evaluate(SCREENS[1][1])
        pg.wait_for_timeout(700)
        st = pg.evaluate(SEG_STATE)
        ok(st[pose] and not st["coarse"] and st["splitw"].startswith("clamp(") and st["order"] == "0",
           f"{tag} at a mouse: the tablet's layout, the fold ignored (--splitw {st['splitw']}, header order {st['order']})")
        pg.context.close()
    b.close()

def turn_walk(p):
    b = p.chromium.launch()
    pg = page(b, IN)
    trip = report.setdefault("turn", {})
    def at(vp, label, step):
        pg.set_viewport_size(vp)
        pg.wait_for_timeout(600)
        s = pg.evaluate(STATE)
        trip.setdefault(step, []).append(dict(s, at=label))
        shot(pg, "turn", f"{step} {label}")
        return s
    # 1. the editor open, turned (iphone-duo.md 13): upright the list is a
    # rail and the entry has the rest; on its side the tablet's split (rule:layouts,
    # ui-rules.md "The pane's layouts": ✕ and no ‹, the list beside it). The
    # turn is the switch, both ways, whatever was tapped before it.
    pg.evaluate(RESET)
    pg.evaluate(SCREENS[2][1])
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#list').scrollTop = 300")
    top0 = pg.evaluate("document.querySelector('#list').scrollTop")
    def rail(s, label, vp=IN):
        r, e = s["rail"], s["editpane"]
        ok(s["pane"] == "edit" and e["on"] and r["on"] and not s["list"]["on"] and not s["hide"]["on"]
           and r["l"] == 0 and r["w"] >= 44 and r["b"] - r["t"] >= 44 and e["l"] >= r["r"] - 1 and e["r"] >= vp["width"] - 1
           and s["railMid"] == "listrail" and s["closeX"] and not s["back"],
           f"turn, the editor at {label}: the list a 44px rail, the entry the rest of the width, ✕ not ‹ "
           f"(rail {r}, editor {e}, list {s['list']}, tlist {s['tlist']!r})")
        # New at the lower right, in the entry's foot bar: the fold must not
        # take the only New with the list (nor put it on the left)
        n, d = s["lnew"], s["dots"]
        ok(n["on"] and s["newHit"] and n["w"] > 100 and n["b"] - n["t"] >= 44 and vp["width"] - 16 <= n["r"] <= vp["width"]
           and vp["height"] - 16 - (n["b"] - n["t"]) <= n["t"] and n["b"] <= vp["height"] and d["on"] and d["r"] <= n["l"],
           f"turn, the editor at {label}: New whole at the lower right, the foot bar's ⋯ left of it, the top thing there (New {n}, hit {s['newHit']}, ⋯ {d})")
    def tap(q, label, step):
        pg.tap(q)
        pg.wait_for_timeout(400)
        s = pg.evaluate(STATE)
        trip.setdefault(step, []).append(dict(s, at=label))
        shot(pg, "turn", f"{step} {label}")
        return s
    def split(s, label):
        ok(s["pane"] == "edit" and s["editpane"]["on"] and s["list"]["on"] and s["editpane"]["l"] >= s["list"]["r"] - 1
           and s["midList"] == "list" and s["closeX"] and not s["back"],
           f"turn, the editor at {label}: beside the list, both on screen, a tap on the list the list's, ✕ not ‹ "
           f"(list {s['list']}, editor {s['editpane']}, ✕ {s['closeX']}, ‹ {s['back']})")
    s = at(IN, "669", "editor")
    rail(s, "669")
    ok(not s["tlist"], f"turn, 669: the rail by the orientation alone, nothing set ({s['tlist']!r})")
    # the rail tapped: the split as before this slice, the entry still open,
    # the list where it was scrolled; its fold button folds it again
    s = tap("#listrail", "669 unfolded", "editor")
    split(s, "669, the rail tapped")
    ok(s["lnew"]["on"] and s["newHit"] and s["lnew"]["w"] > 100 and s["lnew"]["r"] <= s["editpane"]["l"] + 1,
       f"turn, 669, the rail tapped: New whole at the list's foot again, left of the entry ({s['lnew']}, hit {s['newHit']}, editor {s['editpane']})")
    ok(s["hide"]["on"] and s["hide"]["w"] >= 44 and s["hide"]["b"] - s["hide"]["t"] >= 44 and abs(s["listTop"] - top0) <= 1,
       f"turn, 669, the rail tapped: the list's fold button 44px, the list scrolled where it was ({s['hide']}, {s['listTop']} of {top0})")
    rail(tap("#bListHide", "669 folded by hand", "editor"), "669, folded by its button")
    tap("#listrail", "669 unfolded again", "editor")
    # on its side: the split, by the orientation; a fold by hand there, and
    # the rail's tap back
    s = at(IN_L, "951", "editor")
    split(s, "951")
    ok(not s["tlist"], f"turn, 951: the split by the orientation, the tap upright forgotten ({s['tlist']!r})")
    rail(tap("#bListHide", "951 folded by hand", "editor"), "951, folded by its button", IN_L)
    split(tap("#listrail", "951 unfolded", "editor"), "951, the rail tapped")
    tap("#bListHide", "951 folded again", "editor")
    # upright again, turned while folded by hand; then on its side again,
    # which must be the split (the hand's fold forgotten), and upright
    s = at(IN, "669 again", "editor")
    rail(s, "669 again")
    ok(not s["tlist"], f"turn, 669 again: the rail by the orientation, nothing kept ({s['tlist']!r})")
    s = at(IN_L, "951 again", "editor")
    split(s, "951 again (folded by hand before the two turns)")
    s = at(IN, "669 a third time", "editor")
    rail(s, "669 a third time")
    # a row picked from the unfolded list opens it and folds the list again
    was = s["sel"]
    tap("#listrail", "669 to pick", "editor")
    s = tap("#list .item:not(.sel)", "669 picked", "editor")
    rail(s, "669, another row picked")
    ok(s["sel"] and s["sel"] != was, f"turn, 669: the picked row's entry is the open one ({was} -> {s['sel']})")
    # ✕: the full-width list, as before
    s = tap("#bClose", "669 closed", "editor")
    ok(s["pane"] == "list" and s["list"]["on"] and not s["rail"]["on"] and not s["editpane"]["on"] and not s["tlist"],
       f"turn, 669, ✕: the full list, no rail (list {s['list']}, rail {s['rail']})")
    # 2. the filters drawer out, turned: the same drawer and scrim either way
    pg.evaluate(RESET)
    pg.wait_for_timeout(300)
    pg.evaluate("openDrawer()")
    pg.wait_for_timeout(500)
    for vp, label in ((IN, "669"), (IN_L, "951"), (IN, "669 again")):
        s = at(vp, label, "drawer")
        ok(s["drawer"] == "on" and s["scrim"]["op"] > 0.5 and s["side"]["on"] and s["side"]["l"] >= -1,
           f"turn, the drawer at {label}: out over both panes, the scrim up ({s['scrim']}, {s['side']})")
    # 3. the ⋯ sheet up, turned: its tiles are what the header does not hold at this width
    pg.evaluate(RESET)
    pg.wait_for_timeout(300)
    pg.evaluate("openMore()")
    pg.wait_for_timeout(500)
    for vp, label in ((IN, "669"), (IN_L, "951"), (IN, "669 again")):
        s = at(vp, label, "sheet")
        dl = s["dlg"] or {}
        ok(s["ov"] and dl.get("on") and dl["t"] >= -1 and dl["b"] <= vp["height"] + 1,
           f"turn, the ⋯ sheet at {label}: inside the screen ({dl})")
        ok(s["tiles"] == s["tilesNow"], f"turn, the ⋯ sheet at {label}: its tiles are this width's ({s['tiles']} shown, {s['tilesNow']} due)")
    # 4. the pane's switch on Tasks, turned
    pg.evaluate(RESET)
    pg.wait_for_timeout(300)
    pg.evaluate("showAs('tasks')")
    pg.wait_for_timeout(900)
    for vp, label in ((IN, "669"), (IN_L, "951"), (IN, "669 again")):
        s = at(vp, label, "switch")
        lit = [x for x in s["sw"] if x[1] > 0]
        ok(lit and all(x[3] and x[2] >= 44 for x in lit), f"turn, the pane's switch at {label}: on the screen, 44px with a finger ({s['sw']})")
    # 5. unfolded and folded with the editor open: the outer display's
    # layer over the list becomes the inner display's entry beside the
    # list's rail (upright: 13), and back
    OUT = perf.DUO_OUT
    pg.evaluate(RESET)
    pg.wait_for_timeout(300)
    pg.set_viewport_size(OUT)
    pg.wait_for_timeout(400)
    pg.evaluate(SCREENS[2][1])
    pg.wait_for_timeout(600)
    for vp, label in ((OUT, "382"), (IN, "669"), (OUT, "382 again")):
        s = at(vp, label, "unfold")
        if vp is OUT:
            ok(s["pane"] == "edit" and s["mid"] == "editpane" and s["editpane"]["w"] >= OUT["width"] - 2 and s["back"] and not s["closeX"],
               f"unfold, the editor at {label}: over the list, the screen's width, ‹ not ✕ ({s['editpane']}, middle {s['mid']})")
        else:
            rail(s, "669, the phone opened")
    pg.context.close()
    b.close()

# ---------- the column's Back (iphone-duo.md 12) ----------
# The Duo's outer display upright: the screen 466 points wide on either
# display, the system's column its right 84, the part Safari shows the page
# 382 (perf.DUO_OUT). The page widens itself over the whole screen there
# (duoCol, html.duocol): stood in for by a 466x580 window whose visual
# viewport reads the part shown, 382, as Safari's does. The page is served
# over http here (a file:// page is refused the history Back steps through).
APP = perf.BASE + "/ui/"
UI = HERE.parent
DUO_SCREEN = "Object.defineProperty(Screen.prototype, 'width', { get: () => 466, configurable: true });"
# The windows the column is drawn in, as data: the window is the widened
# layout, `shown` the part of it Safari shows the page and `offset` that
# part's left edge in the layout (the strip on the right: 0; on the left: the
# strip's width). The column is the layout's width less the part shown: 84 on
# the outer display, and 90 in a split window (docs/features/duo-edge-column/
# design.md 5: Chromium lays width=466,initial-scale=1 out 475 wide in a 475
# window, so the page measures a number it cannot have typed).
#        name                  window (the layout)            shown  offset
WINS = (("the outer window",   {"width": 466, "height": 580}, 382,   0),
        ("split, strip right", {"width": 475, "height": 571}, 385,   0),
        ("split, strip left",  {"width": 475, "height": 571}, 385,   90))
OUTER = WINS[0]
# Safari's visual viewport stood in for, while the window is the row's own
# width: turned or unfolded (a resize), the browser's own readings again
SHOWN = """(() => { const [W, shown, off] = %s, P = VisualViewport.prototype;
  for (const [k, v] of [['width', shown], ['offsetLeft', off]]) {
    const real = Object.getOwnPropertyDescriptor(P, k).get;
    Object.defineProperty(P, k, { get() { return innerWidth === W ? v : real.call(this); }, configurable: true });
  } })();"""

def ui_file(route):
    """/ui/<path>: the file there, else index.html, as the server answers a route."""
    rel = route.request.url.split("?")[0][len(APP):]
    f = (UI / rel).resolve()
    if rel and f.is_file() and UI in f.parents:
        return route.fulfill(path=str(f))
    route.fulfill(path=str(UI / "index.html"), content_type="text/html")

def app(b, vp, data, duo=True, touch=True, url=APP, blank=False, gate=None, filters=None, shown=0, offset=0, mobile=True):
    """A page of the console at vp. gate: {"on": True, "q": []} holds the
    journal's list requests while on (the console "scanning…"); filters: the
    list's remembered ones (lcars.filters), the start url bare. shown, offset:
    a row of WINS, the visual viewport's stand-in. mobile off (a finger kept):
    Chromium then ignores the viewport tag, a browser where the widening does
    not take."""
    # the Duo's screen for the stylesheet too: (device-width:466px) reads the emulated one
    ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch and mobile, device_scale_factor=2, service_workers="block",
                        **({"screen": {"width": 466, "height": 678}} if duo else {}))
    serve = perf.serve(data)
    def api(route):
        if gate and gate["on"] and "/entries?" in route.request.url:
            gate["q"].append(route)
        else:
            serve(route)
    ctx.route(perf.BASE + "/**", api)
    ctx.route(perf.BASE + "/engineer**", code_fake.serve)
    ctx.route(APP + "**", ui_file)
    # about:blank (the double tap's start) is refused localStorage
    ctx.add_init_script("if (location.protocol === 'https:') localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    if duo:
        ctx.add_init_script(DUO_SCREEN)
    if shown:
        ctx.add_init_script(SHOWN % json.dumps([vp["width"], shown, offset]))
    if filters:
        ctx.add_init_script("if (location.protocol === 'https:') localStorage.setItem('lcars.filters', %s);" % json.dumps(filters))
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    if blank:
        pg.goto("about:blank")
    pg.goto(url)
    pg.wait_for_function("typeof st !== 'undefined' && typeof openHelp === 'function'")
    if gate:
        def release():
            gate["on"] = False
            for r in gate["q"]:
                serve(r)
        return pg, release
    settle(pg)
    return pg

def settle(pg):
    """A load landed, as far as a case reads it: the journal in, the column
    decided (duoCol's later look, booked 300 ms after a split window's tag is
    written, taken: duoTry), the list's rows drawn, that painted, and no
    transition still running (a deep link's entry slides in over the list
    for 200 ms, wider than the part shown until it is there). (A fixed
    800 ms stood for this until BUG-1: a minute of sleeping a walk.)
    And the bodies all in (st.bodies 0): st.loading is down once the
    first page is, and the backfill after it merges each row as the server
    has it (Object.assign) - under load after a case had set the planner's
    dates on the rows, which the planner then lost under its open sheet:
    `--column` alone failed axe on the empty planner where `--gate` passed.
    """
    pg.wait_for_function("!st.loading && !st.bodies && !duoTry && (!st.view.length || !!document.querySelector('#list .item'))")
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    pg.wait_for_function("document.getAnimations().every(a => !(a instanceof CSSTransition) || a.playState !== 'running')")

def win(b, w, data, **kw):
    """app() in a row of WINS."""
    return app(b, w[1], data, shown=w[2], offset=w[3], **kw)

# a row of WINS' one page, by the row's name (column_walk empties it)
HOMES = {}
def home(b, w):
    """The console on the list, loaded anew in the row w's one page, for a
    case that starts there with the journal's rows and nothing set. The
    first call is win()'s: a fresh context, a cold load. A later one leaves
    for about:blank, empties the origin's storage (the page keeps its
    filters, its pinned panels and the journal's mirror there; perf.serve
    keeps nothing between loads, a write answered ok and forgotten) and
    loads the page again: a new document, on a history entry with no state.
    BUG-1: a context and a renderer for each of some sixty cases was most
    of the walk's load on the box. A case about the load itself (a cold
    load, a deep link, a journal held back, a history beginning at
    about:blank, another init script, size or journal) takes win() or
    app(), and closes its context."""
    pg = HOMES.get(w[0])
    # every fifth load a fresh context: with a route set Playwright turns the
    # http cache off, so each load sends the page's files through the driver,
    # whose heap kept them (~13 MB a load, 160 -> 550 MB over the walk)
    if pg and HOMES.setdefault("n:" + w[0], [0])[0] >= 5:
        HOMES.pop(w[0]).context.close()
        HOMES["n:" + w[0]][0] = 0
        pg = None
    if not pg:
        pg = HOMES[w[0]] = win(b, w, rows)
        # an edited entry left behind asks before it unloads: leave
        pg.on("dialog", lambda d: d.accept())
        return pg
    HOMES["n:" + w[0]][0] += 1
    pg.goto("about:blank")
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Storage.clearDataForOrigin", {"origin": perf.BASE, "storageTypes": "all"})
    cdp.detach()
    pg.goto(APP)
    pg.wait_for_function("typeof st !== 'undefined' && typeof openHelp === 'function'")
    settle(pg)
    return pg

# the column's Back: its box (Chat's, drawn in its place: `chat`), the content's edges (every layer's box, less
# its right border), the rail's, the document's scroll width, and what a
# finger at its middle (or the column's, with none) lands on; New's box and whether it is drawn, the
# column's own box and its foot inset (--duofoot as the browser computed it:
# the column's bottom padding)
COL = r"""() => {
  const b = document.querySelector('#bBackCol');
  const shown = !!b && !b.hidden && b.getClientRects().length > 0;
  const r = shown ? b.getBoundingClientRect() : null;
  const rect = e => { const x = e && e.getClientRects().length ? e.getBoundingClientRect() : null;
    return x && [Math.round(x.left), Math.round(x.top), Math.round(x.width), Math.round(x.height)]; };
  const k = document.querySelector('#bkcol'), ch = document.querySelector('#bChatCol');
  const chat = !!ch && !ch.hidden && getComputedStyle(ch).visibility !== 'hidden' ? rect(ch) : null;
  let right = 0, left = innerWidth;
  for (const q of ['#rail', '#listpane', '#edbody', '#readbody', '#stackpane', '#ov.on #dlg', '#rview']) {
    const e = document.querySelector(q);
    if (!e || !e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') continue;
    const x = e.getBoundingClientRect();
    if (x.width < 1 || x.height < 1 || x.left >= innerWidth || x.right <= 0) continue;
    right = Math.max(right, x.right - parseFloat(getComputedStyle(e).borderRightWidth));
    left = Math.min(left, x.left);
  }
  const rail = document.querySelector('#rail');
  const m = r || (chat && ch.getBoundingClientRect());
  const cx = m ? m.left + m.width / 2 : innerWidth - 42, cy = m ? m.top + m.height / 2 : innerHeight * 0.55;
  const h = document.elementFromPoint(cx, cy);
  return { shown, box: rect(shown ? b : null), chat, col: rect(k),
    foot: k ? parseFloat(getComputedStyle(k).paddingBottom) : 0,
    right: Math.round(right), left: Math.round(left), sw: document.documentElement.scrollWidth, rail: rail && rail.getClientRects().length ? Math.round(rail.getBoundingClientRect().right) : 0,
    vw: innerWidth, vh: innerHeight, cx, cy, lcars: !!(history.state && history.state.lcars),
    at: !h ? null : h.closest('.colb') ? '#' + h.closest('.colb').id : h.id ? '#' + h.id : h.tagName.toLowerCase() };
}"""
# where the console is: the url, the dialog's page, the pane's layout, the
# entry, the overlay, the planner's block sheet
VIEW = """() => [location.pathname + location.search, st.route ? [st.route.v, ...st.route.a].join('/') : '', st.lay,
  st.sel ? st.sel.id : null, document.querySelector('#ov').classList.contains('on'), !!document.querySelector('#plsheet:not([hidden])')]"""
# the tap's frame: clicked, and read before anything else runs
PRESS = "() => { const b = document.querySelector('#bBackCol'); b.click(); return b.classList.contains('pressing'); }"
PRESSING = "() => document.querySelector('#bBackCol').classList.contains('pressing')"
# the five pages with a step below, and Tasks, the list's layout:
# each reached as a finger reaches it, "tap <sel>" or the function its button
# calls; "click <sel>" and "wait <sel>" wait for the element first (10s at
# most, then the step fails): on a loaded box Tasks' rows were not yet drawn
# 800ms after showAs, and a bare $(sel).click() read a null
STEPS = (
    ("Tasks, the list's layout", ["showAs('tasks')"]),
    ("an entry from the list", ["tap #list .item"]),
    ("a pinned panel over an entry", ["tap #list .item", "stackOpen([...st.byId.keys()][1], true)"]),
    # the row's own click (a tap on its middle may land on a tag's link)
    ("an entry from Tasks", ["showAs('tasks')", "click #tkrows .tkrow"]),
    ("Help", ["openHelp()"]),
    ("a chat thread", ["chatsList()", "chatsOpen(chatNewThread().id)"]),
    ("the planner's block sheet", [PLAN_JS, "wait #plbody .plb", "planOpenSheet(document.querySelector('#plbody .plb').dataset.open)"]),
)

def go(pg, steps):
    for s in steps:
        if s.startswith("tap "):
            pg.locator(s[4:]).first.tap()
        elif s.startswith(("click ", "wait ")):
            verb, sel = s.split(" ", 1)
            pg.wait_for_selector(sel, state="attached", timeout=10000)
            if verb == "wait":
                continue
            pg.evaluate("s => document.querySelector(s).click()", sel)
        else:
            pg.evaluate(s)
        pg.wait_for_timeout(800)

def col_box(c, back=True, w=OUTER, chat=True):
    """The column (AC-1, AC-4, AC-7): on the strip's side of the window w,
    the layout's width less the part shown; every layer of the console (the
    rail too) inside the part shown, the page no wider than the layout; and
    Back, when there is a step below (back), 64x88 (so 44 each way), whole
    inside the column and as far from either side, not beginning above 0.4
    of the height, ending at the height less the foot inset. With no step
    below (the list: chat, as it is everywhere a caller passes no back) Chat
    has that box, by the same measure, and Back is not drawn: never both.
    Nothing else stands in the column (New did in 0.441.0, and was taken out)."""
    if c["shown"] != back or not c["col"] or bool(c["chat"]) != (chat and not back):
        return False
    cl, ct, cw, ch = c["col"]
    colw, off = w[1]["width"] - w[2], w[3]
    if (cl, ct, cw, ch) != (0 if off else c["vw"] - colw, 0, colw, c["vh"]) or c["vw"] != w[1]["width"]:
        return False
    if c["left"] < off or max(c["right"], c["rail"]) > off + w[2] or c["sw"] > c["vw"]:
        return False
    if not back and not chat:
        return True
    l, t, bw, h = c["box"] if back else c["chat"]
    return (bw, h) == (64, 88) and l - cl == cl + cw - (l + bw) and l >= cl and t >= 0.4 * c["vh"] and c["foot"] >= 24 and t + h == c["vh"] - c["foot"]

def col_step(b, name, steps, w=OUTER):
    """One page with a step below, left by the browser's Back and by the column's."""
    pg = home(b, w)
    go(pg, steps)
    ok(pg.evaluate("!!(history.state && history.state.lcars)"), f"column: {name}: reached with a step below ({pg.evaluate(VIEW)[0]})")
    pg.go_back(wait_until="commit")
    pg.wait_for_timeout(800)
    want = pg.evaluate(VIEW)
    pg = home(b, w)
    go(pg, steps)
    c = pg.evaluate(COL)
    shot(pg, "column", name)
    ok(col_box(c, True, w), f"column: {name}: Back alone in the system's column, in its lower part, 64x88, the console beside it in the part shown (AC-1, AC-4, AC-7) ({c})")
    # the pinned panels' bar buttons (.stkb) are under 24px on any phone, the
    # column or not (TODO.md): not this feature's. axe names them by their
    # own class (.stkmain, .stkdrop), so the node's class list is matched
    new = [n for n in axe(pg) if not re.match(r'target-size: .*class="stkb[ "]', n)]
    ok(not new, f"column: {name}: axe finds nothing but AXE_LEFT's ({new[:3]})")
    if c["shown"]:
        ok(c["at"] == "#bBackCol", f"column: {name}: a finger at its middle lands on it ({c['at']})")
        ok(pg.evaluate(PRESS), f"column: {name}: pressed in the tap's frame")
        pg.wait_for_timeout(800)
        ok(not pg.evaluate(PRESSING), f"column: {name}: released once the step landed")
        got = pg.evaluate(VIEW)
        ok(got == want, f"column: {name}: lands where the browser's Back lands ({got} / {want})")
        if not pg.evaluate("!!(history.state && history.state.lcars)"):
            ok(not pg.evaluate(COL)["shown"], f"column: {name}: back on the first step, no Back")

def col_over(b):
    """Under the scrims Back is not drawn, and a tap on its spot changes nothing."""
    w = OUTER
    pg = home(b, w)
    go(pg, STEPS[1][1])
    # the clock screen last: a tap on the strip never reaches it, so nothing shuts it
    for what, js in (("the ⋯ sheet", "openMore()"), ("the filters drawer", "openDrawer()"), ("the clock screen", "ambStart()")):
        pg.evaluate(js)
        pg.wait_for_timeout(600)
        was, c = pg.evaluate(VIEW), pg.evaluate(COL)
        shot(pg, "column", f"under {what}")
        vis = pg.evaluate("getComputedStyle(document.querySelector('#bkcol')).visibility")
        ok(vis == "hidden" and c["at"] not in ("#bBackCol", "#bkcol"), f"column: {what} over an entry: Back not drawn ({vis}, {c['at']})")
        pg.touchscreen.tap(c["cx"], c["cy"])
        pg.wait_for_timeout(600)
        got = pg.evaluate(VIEW)
        ok(got == was, f"column: {what}: a tap on Back's spot changes nothing ({got} / {was})")
        pg.evaluate("closeDrawer(); if ($('#ov.on')) shutOv()")
        pg.wait_for_timeout(500)
    # a real finger (the touch, then its click): one step, taken as it lands
    pg = win(b, w, rows, blank=True)
    go(pg, STEPS[4][1])
    go(pg, ["chatsList()"])
    c = pg.evaluate(COL)
    pg.touchscreen.tap(c["cx"], c["cy"])
    pg.wait_for_timeout(1200)
    got = pg.evaluate(VIEW)
    ok(got[1] == "help", f"column: a finger on Back from the chats over Help: one step, Help ({got})")
    # the touch alone, where it lands and whatever it hit: the step all the same
    go(pg, ["chatsList()"])
    pg.evaluate("([x, y]) => window.dispatchEvent(new PointerEvent('pointerdown', { clientX: x, clientY: y, pointerType: 'touch' }))", [c["cx"], c["cy"]])
    pg.wait_for_timeout(1000)
    got = pg.evaluate(VIEW)
    ok(got[1] == "help", f"column: a touch on Back's spot with no click after it: one step, Help ({got})")
    pg.context.close()
    # a double tap in one frame: one step, never off the console
    pg = win(b, w, rows, blank=True)
    go(pg, STEPS[1][1])
    two = pg.evaluate("() => { const b = document.querySelector('#bBackCol'); if (!b || b.hidden || !b.getClientRects().length) return false; b.click(); b.click(); return true; }")
    ok(two, "column: a double tap: the column's Back there to tap")
    if two:
        pg.wait_for_timeout(1000)
        got = pg.evaluate(VIEW)
        ok(pg.url.split("?")[0] == APP and got[3] is None and not got[4], f"column: a double tap from an entry: one step, the list at the console's url ({pg.url}, {got})")
    pg.context.close()

def col_none(b):
    """None with no step below, one as soon as there is, loading or not;
    none anywhere but the web app upright with a wide column."""
    w = OUTER
    pg = win(b, w, rows)
    c = pg.evaluate(COL)
    ok(not c["lcars"] and not c["shown"], f"column: a cold load: no step below, no Back ({c['box']})")
    none = pg.evaluate("document.querySelectorAll('#bkcol > *').length")
    shot(pg, "column", "the outer window the list")
    ok(col_box(c, back=False) and none == 2, f"column: the outer window, a cold load: Chat in Back's place, 64x88, nothing in the column but the two ({none}, {c})")
    new = axe(pg)
    ok(not new, f"column: the outer window, the list: axe finds nothing but AXE_LEFT's (AC-1) ({new[:3]})")
    pg.context.close()
    pg = win(b, w, rows, url=APP + f"entry/{rows[0]['id']}")
    c, sel = pg.evaluate(COL), pg.evaluate("st.sel && st.sel.id")
    ok(sel == rows[0]["id"] and col_box(c, back=False, chat=False), f"column: a deep link to an entry: it open, no Back, no Chat over it ({sel}, {c['box']}, {c['chat']})")
    pg.context.close()
    pg = win(b, w, rows, url=APP + "chats")
    c = pg.evaluate(COL)
    v = pg.evaluate(VIEW)
    ok(v[4] and not c["chat"], f"column: a deep link to the chats: no Chat over them ({v}, {c['box']}, {c['chat']})")
    pg.context.close()
    pg = win(b, w, rows, url=APP + "tasks")
    c, v = pg.evaluate(COL), pg.evaluate(VIEW)
    ok(v[2] == "tasks" and not c["chat"], f"column: a deep link to Tasks: no Chat beside another layout ({v}, Back {c['shown']}, a step below {c['lcars']}, {c['chat']})")
    pg.context.close()
    for jname, data in (("full", rows), ("empty", [])):
        gate = {"on": True, "q": []}
        pg, release = win(b, w, data, gate=gate)
        # the load begun (the boot reaches loadAll after the mirror's look;
        # under load that came after this read): the gate then holds it
        try:
            pg.wait_for_function("st.loading", timeout=15000)
        except Exception:
            pass
        scan, c = pg.evaluate("st.loading"), pg.evaluate(COL)
        ok(scan and not c["shown"], f"column: the outer window, {jname} journal: no Back while the list says scanning… (st.loading {scan})")
        pg.evaluate("openHelp()")
        pg.wait_for_timeout(600)
        c = pg.evaluate(COL)
        ok(c["shown"], f"column: {jname} journal: Help opened while it loads (st.loading {scan}, a step below {c['lcars']}): Back drawn")
        release()
        settle(pg)
        c = pg.evaluate(COL)
        ok(c["shown"], f"column: {jname} journal: Back still drawn once it lands (a step below {c['lcars']})")
        pg.context.close()
        pg = win(b, w, data)
        pg.evaluate("openHelp()")
        pg.wait_for_timeout(600)
        c = pg.evaluate(COL)
        ok(c["shown"], f"column: {jname} journal: Help opened after the load: Back drawn (a step below {c['lcars']})")
        pg.context.close()
    # DUO_SPLIT: one of the inner display's two windows where the widening does
    # not take (the layout stays 385: the viewport tag ignored, is_mobile off).
    # With is_mobile on Chromium honours the tag at 385 (a 466 layout that
    # pans), which is no stand-in for a browser that refuses it
    for name, size, duo, touch, mobile in (
            ("PHONE", perf.PHONE, False, True, True), ("PHONE_SIDE", perf.PHONE_SIDE, False, True, True),
            ("DUO_IN", perf.DUO_IN, True, True, True), ("DUO_IN_L", perf.DUO_IN_L, True, True, True),
            ("DUO_OUT_L, the outer display on its side", perf.DUO_OUT_L, True, True, True),
            ("DUO_SPLIT, the inner display's two windows, the widening not taking", perf.DUO_SPLIT, True, True, False),
            ("DESKTOP", perf.DESKTOP, False, False, True), ("an iPhone as narrow, 375x667", {"width": 375, "height": 667}, False, True, True)):
        pg = app(b, size, rows, duo=duo, touch=touch, mobile=mobile)
        pg.evaluate("openHelp()")
        pg.wait_for_timeout(600)
        c = pg.evaluate(COL)
        shot(pg, "column", f"none {name}")
        ok(c["lcars"] and not c["shown"] and not c["col"], f"column: {name}: Help open over a step below, no Back, no column (AC-5) ({c['box']}, {c['col']})")
        pg.context.close()

def col_saved(b):
    """An edited entry's text saved by the column's Back, as by any door out of the editor."""
    pg = home(b, OUTER)
    sent = []
    pg.on("request", lambda r: sent.append(r.post_data or "") if r.method in ("PUT", "PATCH") and "/entries/" in r.url else None)
    go(pg, STEPS[1][1])
    pg.locator("#rwmode button[data-v=edit]").tap()
    pg.locator("#content").fill("a made-up line for the column's Back")
    pg.evaluate(PRESS)
    pg.wait_for_timeout(1200)
    ok(any("a made-up line for the column" in d for d in sent), f"column: an edited entry: its text saved by the column's Back ({len(sent)} writes)")

def col_filters(b):
    """With the list's filters remembered (lcars.filters, the start
    url bare): Help opened while the journal loads, left by Back and by its
    close, keeps them, and the list after leaves no step to go back to."""
    w = OUTER
    kind = rows[0]["kind"]
    for how, js in (("Back", PRESS), ("its close", "shutOv()")):
        gate = {"on": True, "q": []}
        pg, release = win(b, w, rows, gate=gate, filters="k=" + urllib.parse.quote(kind))
        pg.evaluate("openHelp()")
        pg.wait_for_timeout(600)
        release()
        settle(pg)
        pg.evaluate(js)
        pg.wait_for_timeout(1000)
        got, c = pg.evaluate("() => [st.route, [...st.kinds], localStorage.getItem('lcars.filters')]"), pg.evaluate(COL)
        ok(got[0] is None and got[1] == [kind], f"column: Help over the loading list, left by {how}: the remembered filters kept ({got})")
        ok(not c["lcars"] and not c["shown"], f"column: Help over the loading list, left by {how}: no step left, no Back ({c['box']})")
        pg.context.close()

def col_chat(b, w):
    """Chat (the captain's order of 2026-12-12): on the list, no step below,
    in Back's place; a finger opens the chats, and Back, then under that
    finger, is not taken by the same tap or by a second one at once; Back
    after it is the list, and Chat again."""
    pg = home(b, w)
    c, was = pg.evaluate(COL), pg.evaluate(VIEW)
    shot(pg, "column", f"{w[0]} chat")
    ok(col_box(c, False, w) and c["at"] == "#bChatCol", f"column: {w[0]}, the list: Chat where Back stands, 64x88, a finger at its middle on it ({c['at']}, {c['chat']})")
    pg.touchscreen.tap(c["cx"], c["cy"])
    pg.touchscreen.tap(c["cx"], c["cy"])
    pg.wait_for_timeout(1500)
    got, c2 = pg.evaluate(VIEW), pg.evaluate(COL)
    shot(pg, "column", f"{w[0]} chat tapped")
    ok(got[1] == "chats" and got[4], f"column: {w[0]}: a finger on Chat, twice at once: the chats, still open ({got})")
    ok(col_box(c2, True, w) and c2["box"] == c["chat"], f"column: {w[0]}, the chats: Back in Chat's box, Chat gone ({c2['box']} / {c['chat']}, {c2['chat']})")
    pg.touchscreen.tap(c["cx"], c["cy"])
    pg.wait_for_timeout(1000)
    got, c2 = pg.evaluate(VIEW), pg.evaluate(COL)
    ok(got == was and col_box(c2, False, w), f"column: {w[0]}: Back from the chats: the list, Chat again ({got} / {was})")
    # a click alone (a key, VoiceOver): pressed in its frame, the chats
    press = pg.evaluate("() => { const b = document.querySelector('#bChatCol'); b.click(); return b.classList.contains('pressing'); }")
    pg.wait_for_timeout(800)
    got = pg.evaluate(VIEW)
    ok(press and got[1] == "chats" and not pg.evaluate("document.querySelector('#bChatCol').classList.contains('pressing')"),
       f"column: {w[0]}: Chat clicked: pressed in the tap's frame, the chats, released ({press}, {got})")

# an order said, as the recogniser's words reach it (instr_ui.py's SAYS)
SAYS = "w => { const h = vMatch(vWords(w), 0); return h ? (h.cmd.fn(h.arg), h.cmd.say) : ''; }"

def col_foot(b):
    """The only New is the foot's: with the column beside it, a tap at its
    edge nearest the column opens a new entry with the focus in its field,
    and a tap on the bare column changes nothing. While the field has the
    focus the page is not widened."""
    pg = home(b, OUTER)
    c, was = pg.evaluate(COL), pg.evaluate(VIEW)
    pg.touchscreen.tap(c["col"][0] + c["col"][2] / 2, c["vh"] - 68)
    pg.wait_for_timeout(600)
    got = pg.evaluate(VIEW)
    ok(got == was and not pg.evaluate("st.isNew"), f"column: the outer window, a tap on the bare column where New stood: nothing ({got} / {was})")
    r = pg.evaluate("(() => { const r = document.querySelector('#lnew').getBoundingClientRect(); return [r.right - 3, r.top + r.height / 2, r.right]; })()")
    pg.touchscreen.tap(r[0], r[1])
    pg.wait_for_timeout(800)
    new = pg.evaluate("[st.isNew, document.activeElement ? document.activeElement.id : '']")
    ok(new == [True, "content"] and c["col"][0] - r[2] < 16, f"column: the outer window: the foot's New, tapped at its edge by the column ({r}), opens a new entry, the focus in its field ({new})")
    # a field focused: the page is not widened (Safari slid the widened page
    # sideways under the column to show the field); widened again without it
    tag = "[document.querySelector('meta[name=viewport]').content, document.documentElement.classList.contains('duocol')]"
    foc = pg.evaluate(tag)
    ok("width=device-width" in foc[0] and not foc[1], f"column: the outer window, the new entry's field focused: the page's own viewport tag, no column ({foc})")
    pg.evaluate("document.activeElement.blur()")
    pg.wait_for_timeout(200)
    out, c2 = pg.evaluate(tag), pg.evaluate(COL)
    ok("width=466" in out[0] and out[1] and c2["shown"], f"column: the outer window, the focus out of the field: widened again, Back in the column ({out}, {c2['box']})")

def col_said(b):
    """Said from Help at a desk, "back" lands where the browser's Back lands."""
    pg = app(b, perf.DESKTOP, rows, duo=False, touch=False)
    go(pg, STEPS[3][1])
    pg.go_back(wait_until="commit")
    pg.wait_for_timeout(800)
    want = pg.evaluate(VIEW)
    pg.context.close()
    pg = app(b, perf.DESKTOP, rows, duo=False, touch=False)
    go(pg, STEPS[3][1])
    said = pg.evaluate(SAYS, "back")
    pg.wait_for_timeout(800)
    got = pg.evaluate(VIEW)
    ok(said == "back" and got == want, f"column: \"back\" said from Help at a desk: where the browser's Back lands ({said}, {got} / {want})")
    pg.context.close()

def col_split(b, w):
    """One of the inner display's two windows (AC-4): the column on the
    strip's side, as wide as the layout less the part shown, Back in it as on
    the outer display; the console in the part shown and nothing else; Back
    as the browser's, not under the ⋯ sheet."""
    for i in (4, 1, 5):
        col_step(b, f"{w[0]}: {STEPS[i][0]}", STEPS[i][1], w)
    pg = home(b, w)
    c = pg.evaluate(COL)
    shot(pg, "column", f"{w[0]} the list")
    ok(col_box(c, False, w), f"column: {w[0]}, a cold load: the column on the strip's side, Chat alone in it, the console in the part shown (AC-4) ({c})")
    bad = pg.evaluate(PROBE, SHORT)
    ok(not bad, f"column: {w[0]}, the list: every control 44px with a finger ({bad[:3]})")
    new = axe(pg)
    ok(not new, f"column: {w[0]}, the list: axe finds nothing but AXE_LEFT's ({new[:3]})")
    # the foot's New, the only New: tapped at its edge nearest the column
    r = pg.evaluate("(() => { const r = document.querySelector('#lnew').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    pg.touchscreen.tap(r[0], r[1])
    pg.wait_for_timeout(800)
    new = pg.evaluate("[st.isNew, document.activeElement ? document.activeElement.id : '']")
    ok(new == [True, "content"], f"column: {w[0]}: the foot's New opens a new entry, the focus in its field ({new})")
    pg = home(b, w)
    go(pg, STEPS[1][1] + ["openMore()"])
    was, c = pg.evaluate(VIEW), pg.evaluate(COL)
    vis = pg.evaluate("getComputedStyle(document.querySelector('#bBackCol')).visibility")
    ok(c["box"] and vis == "hidden", f"column: {w[0]}, the ⋯ sheet over an entry: Back not drawn (AC-4) ({vis}, {c['box']})")
    pg.touchscreen.tap(c["cx"], c["cy"])
    pg.wait_for_timeout(600)
    got = pg.evaluate(VIEW)
    ok(got == was, f"column: {w[0]}, the ⋯ sheet: a tap on Back's spot changes nothing ({got} / {was})")

# the page's own viewport tag, as index.html has it
OWN = re.search(r'<meta name="viewport" content="([^"]*)"', (UI / "index.html").read_text()).group(1)
# every write of the viewport tag from a load's first script on
TAGW = """(() => { const f = Element.prototype.setAttribute; window.tagW = 0;
  Element.prototype.setAttribute = function (k) { if (this.name === 'viewport' && k === 'content') window.tagW++; return f.apply(this, arguments); }; })();"""
# what a refusal must leave as it was: the classes, the tag, the column, and
# the header's, the list's and the foot's New's boxes
PLAIN = """() => [document.documentElement.className.split(' ').filter(c => c.startsWith('duo')),
  document.querySelector('meta[name="viewport"]').getAttribute('content'), document.querySelector('#bkcol').getClientRects().length,
  ...['header', '#listpane', '#lnew'].map(q => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })]"""

def col_refused(b):
    """Where the widening does not take (AC-5), one of the two windows with
    the tag ignored: no column, the page's own tag back after one later look,
    the console as at 385x571 with no Duo's screen; and a split window turned
    to the whole inner display and back, the column gone and drawn again."""
    def plain(duo):
        pg = app(b, perf.DUO_SPLIT, rows, duo=duo, mobile=False)
        pg.context.add_init_script(TAGW)
        pg.reload()
        pg.wait_for_function("typeof st !== 'undefined' && !st.loading")
        pg.wait_for_timeout(1200)
        got = pg.evaluate(PLAIN), pg.evaluate("window.tagW")
        pg.evaluate("window.dispatchEvent(new Event('resize'))")
        pg.wait_for_timeout(800)
        got += (pg.evaluate("window.tagW"),)
        shot(pg, "column", f"refused, a 466 screen {duo}")
        pg.context.close()
        return got
    want, n0, n1 = plain(False)
    got, n, again = plain(True)
    ok(want[:3] == [[], OWN, 0] and n0 == 0, f"column: 385x571 with no Duo's screen: no column, the tag never written ({want[:3]}, {n0})")
    ok(got[:3] == [[], OWN, 0], f"column: the split window, the widening not taking: no html.duocol, #bkcol not drawn, the tag the page's own (AC-5) ({got[:3]})")
    ok(got[3:] == want[3:], f"column: the split window, the widening not taking: the header's, the list's and the foot's boxes as with no Duo's screen (AC-5) ({got[3:]} / {want[3:]})")
    ok((n, again) == (2, 2), f"column: the split window, the widening not taking: the tag written twice, the try and the putting back, and not again at a resize to the same size (AC-5) ({n}, {again})")
    for w in WINS[1:]:
        pg = win(b, w, rows)
        pg.set_viewport_size(perf.DUO_IN_L)
        pg.wait_for_timeout(800)
        got = pg.evaluate(PLAIN)
        ok(got[:3] == [[], OWN, 0], f"column: {w[0]}, turned to 951x585: no column, the tag the page's own (AC-5) ({got[:3]})")
        pg.set_viewport_size(w[1])
        pg.wait_for_timeout(800)
        c = pg.evaluate(COL)
        ok(col_box(c, False, w), f"column: {w[0]}, back from 951x585: the column again on the strip's side (AC-5) ({c})")
        pg.context.close()

# the page hidden or shown, as a switch to another app and back reports it
HIDE = "h => { Object.defineProperty(document, 'hidden', { get: () => h, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"

def col_away(b, w):
    """Another app and back (the captain's Duo, 2026-12-13): hidden, a size
    that is no window of ours takes nothing away; and a column lost with no
    resize to follow is drawn again as the page is shown."""
    tag = "document.querySelector('meta[name=viewport]').content"
    pg = home(b, w)
    was = pg.evaluate(tag)
    pg.evaluate(HIDE, True)
    pg.set_viewport_size({"width": w[1]["width"], "height": 300})
    pg.wait_for_timeout(300)
    got = pg.evaluate(tag)
    ok(got == was and "width=466" in was, f"column: {w[0]}, hidden, the window 300 tall: the tag as it was, widened ({got})")
    pg.set_viewport_size(w[1])
    pg.wait_for_timeout(300)
    pg.evaluate("own => { document.documentElement.classList.remove('duocol', 'duoleft'); document.querySelector('meta[name=viewport]').setAttribute('content', own); }", OWN)
    pg.evaluate(HIDE, False)
    pg.wait_for_timeout(1500)
    c = pg.evaluate(COL)
    shot(pg, "column", f"{w[0]} back from another app")
    ok(col_box(c, False, w) and c["at"] == "#bChatCol", f"column: {w[0]}, shown again with the column lost: drawn again, Chat in it ({c})")
    # the widened tag no longer honoured (the layout read as the part shown),
    # shown again with a field focused: the page's own tag, and no column
    pg.evaluate("Object.defineProperty(document.documentElement, 'clientWidth', { get: () => 382, configurable: true })")
    pg.evaluate(HIDE, True)
    pg.evaluate("fieldFocused = () => true")
    pg.evaluate(HIDE, False)
    pg.wait_for_timeout(200)
    got = pg.evaluate("[" + tag + ", document.documentElement.classList.contains('duocol')]")
    ok(got == [OWN, False], f"column: {w[0]}, shown again with a field focused and the widening lost: the page's own tag, no column ({got})")
    HOMES.pop(w[0]).context.close()   # its stubs with it
    HOMES["n:" + w[0]] = [0]

def column_walk(p):
    b = p.chromium.launch()
    for name, steps in STEPS:
        col_step(b, name, steps)
    col_over(b)
    col_saved(b)
    col_filters(b)
    col_none(b)
    col_foot(b)
    col_said(b)
    for w in WINS:
        col_chat(b, w)
        col_away(b, w)
    for w in WINS[1:]:
        col_split(b, w)
    col_refused(b)
    HOMES.clear()
    b.close()

if __name__ == "__main__":
    with sync_playwright() as p:
        if "--turn" in args:
            turn_walk(p)
        elif "--column" in args:
            column_walk(p)
        elif "--segments" in args:
            seg_walk(p)
        else:
            fit_walk(p)
            if "--gate" in args:
                turn_walk(p)
                # run.sh runs the column walk (~3.5 min) as a process of its
                # own (--column), once keyboard.py's four Chromiums are gone:
                # alone here it was half the suite's longest stage
                if "--no-column" not in args:
                    column_walk(p)
    ok(not errs, f"no page errors: {errs[:3]}")
    if JSON_OUT:
        pathlib.Path(JSON_OUT).write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(f"duo: {len(fails)} findings")
    sys.exit(1 if fails else 0)
