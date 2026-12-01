#!/usr/bin/env python3
"""The deck (deck.html) on the iPhone Duo's displays: slice E of the Duo work
(docs/design/iphone-duo.md, section 10), duo.py's walk for the 3D deck.

Serves lcars-ui/ on a local port and opens deck.html?demo in headless
Chromium with a finger (has_touch, is_mobile: `(pointer:coarse)`, the deck's
body.touch) and the console in its frame against perf.py's fake API (the
talk sheet's conversation is the console's chat). One boot, then each size
by a resize of the live page - which is itself the claim that the deck
follows a turn and an unfold without a reload. The safe areas are given by
CDP (`Emulation.setSafeAreaInsetsOverride`), today's iPhone's, assumed: no
figure is published for the Duo's (SAFE below).

    deckduo.py [--sizes PHONE,DUO_OUT,...] [--shots DIR] [--json FILE] [-v]
        at each size (perf.py's names; the default the five Duo sizes, the
        iPhone upright and on its side), each screen of SCREENS: every
        control shown is 44px each way (a finger's, ui-rules.md "Targets";
        ALLOW names the few that may be less, each with why), on the screen
        or brought onto it by its scroller, and clear of the safe areas;
        the HUD's pieces (the place, the hand, the buttons, the hint, the
        map's near list, the chips) overlap none of each other; a sheet's
        box inside the safe area, its header's controls on screen and its
        body at least BODY_MIN tall or scrolling; no text under 11px.
        --no3d: the 3D view, the map's overlay and the FPS line hidden, so
        the pictures compare by pixels (the checks are the same).
    deckduo.py --turn
        the open phone turned and unfolded: a live page resized 669x867 ->
        951x585 -> 669x867 and 382x580 -> 669x867 -> 382x580, the PADD, the
        talk sheet and the top-down map open in turn; after each step the
        canvas's drawing buffer, the map's overlay, the camera's aspect and
        the console's frame (laid over its slot) follow the new size.
    deckduo.py --segments [--mouse] [--shots DIR]
        the poses (iphone-duo.md 11), a fold emulated by CDP with a 20px
        hinge: the laptop at 951x585, the book at 669x867. On each screen
        E1's checks, and nothing tapped or read on the fold's band; the 3D
        view the first segment (its canvas, the camera's aspect, the
        crosshair, the place, the hand, the hint), the buttons, the near
        list, the chips, every sheet, the start card and the console's
        frame the second; in the laptop a sheet's header one row and the
        talk sheet's order rows under its conversation. --mouse: the same
        folds ignored (the view the whole screen, the desk's sheets).
        --shots: seg-*.png, the fold drawn.
    deckduo.py --mouse [--shots DIR]
        the desk at a mouse (1280x800): the pictures only, for the before
        and after (nothing here may change it; compared by pixels).

Software WebGL (SwiftShader): the drawing is taken out of the frame loop
(as deckvoice.py does) and put back for one frame before a picture.
Exits 1 on any finding. A heavy job (engineer.py job).
"""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import perf  # noqa: E402  (the sizes, the fake API)
from playwright.sync_api import sync_playwright  # noqa: E402

args = sys.argv[1:]


def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default


SHOTS, JSON_OUT, VERB = opt("--shots"), opt("--json"), "-v" in args
PAGE = pathlib.Path(opt("--page", str(HERE.parent)))
SIZES = opt("--sizes", "DUO_OUT,DUO_OUT_L,DUO_IN,DUO_IN_L,DUO_SPLIT,PHONE,PHONE_SIDE").split(",")
if SHOTS:
    pathlib.Path(SHOTS).mkdir(parents=True, exist_ok=True)

# today's iPhone's insets, CSS px (an iPhone 16 Pro's: the Dynamic Island
# and the home bar); the Duo's are not published. Upright the island is at
# the top; on its side it is at a side edge and the home bar at the foot.
SAFE_UP = {"top": 59, "right": 0, "bottom": 34, "left": 0}
SAFE_SIDE = {"top": 0, "right": 59, "bottom": 21, "left": 59}
# a sheet's body (its list, its grid, its conversation): less is not a
# sheet but a header
BODY_MIN = 120
HEAD_SHORT = 72
# controls that may be under 44px with a finger, each with why
ALLOW = {
    # the version mark is no control: words, aria-hidden, no pointer
}

fails = []
report = {}


def ok(c, msg):
    if VERB or not c:
        print(("ok   " if c else "FAIL ") + msg)
    if not c:
        fails.append(msg)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(PAGE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/deck.html?demo"
rows = perf.journal(300)

# every control a finger can press on this screen: with a sheet up, the
# sheet's; else the HUD's and the start card's. Each with its box, its
# scroller's box (the nearest ancestor that scrolls), its least font size.
CTRLS = r"""() => {
  const sel = 'button,a[href],input,select,textarea,[role=button],#hand .slot,#near .nb';
  const name = el => el.id ? '#' + el.id : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '') + (el.dataset.t ? '[' + el.dataset.t + ']' : '');
  const shown = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return false; } return true; };
  const sheet = [...document.querySelectorAll('.sheet')].find(s => !s.classList.contains('hidden'));
  const start = !document.querySelector('#start').classList.contains('hidden') && document.querySelector('#start .card');
  const root = sheet || (start && getComputedStyle(start).display !== 'none' ? document.querySelector('#start') : document.querySelector('#hud'));
  const out = [];
  for (const el of root.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || !shown(el)) continue;
    if (getComputedStyle(el).pointerEvents === 'none') continue;
    // brought onto the screen by its scrollers, as a finger would: then
    // its box clipped by each ancestor that clips (the part a tap can reach)
    el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    const q = el.getBoundingClientRect();
    let vis = [q.left, q.top, q.right, q.bottom];
    for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
      const c = e.getBoundingClientRect();
      vis = [Math.max(vis[0], c.left), Math.max(vis[1], c.top), Math.min(vis[2], c.right), Math.min(vis[3], c.bottom)];
    }
    const cut = vis[2] - vis[0] < q.width - 1 || vis[3] - vis[1] < q.height - 1;
    // the hit area: a ::before laid over the box counts, as targets.py's
    let w = r.width, h = r.height;
    const b = getComputedStyle(el, '::before');
    if (b.content !== 'none' && b.position === 'absolute') { w = Math.max(w, parseFloat(b.width) || 0); h = Math.max(h, parseFloat(b.height) || 0); }
    let fs = 99;
    for (const t of [el, ...el.querySelectorAll('*')]) if (t.childNodes.length && [...t.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()))
      fs = Math.min(fs, parseFloat(getComputedStyle(t).fontSize));
    // its words against its own background, where that is near-opaque
    // (a pill; a field over the sheet's black is the sheet's): WCAG's 4.5
    let con = 21;
    const rgb = v => (v.match(/[\d.]+/g) || []).map(Number);
    const bg = rgb(getComputedStyle(el).backgroundColor), fg = rgb(getComputedStyle(el).color);
    if (bg.length >= 3 && (bg.length < 4 || bg[3] >= 0.85)) {
      const lum = c => { const [r, g, b] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const a = lum(fg), b2 = lum(bg); con = (Math.max(a, b2) + 0.05) / (Math.min(a, b2) + 0.05);
    }
    out.push({ con, n: name(el), t: (el.textContent || el.value || el.placeholder || '').trim().slice(0, 24), box: [q.left, q.top, q.right, q.bottom], w, h, cut, fs });
  }
  return { sheet: sheet ? '#' + sheet.id : '', ctrls: out };
}"""

# the HUD's pieces, each its box if shown: they must not overlap
HUD = r"""() => {
  const box = s => { const e = document.querySelector(s); if (!e || e.hidden || !e.getClientRects().length) return null;
    for (let x = e; x && x !== document.body; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden') return null; }
    // the hand, the buttons and the near list: their buttons' union (a
    // row laid full width is no box a finger meets where it is empty)
    if (e.matches('#hand,#tbtns,#near')) {
      const bs = [...e.querySelectorAll('button,.slot')].filter(b => b.getClientRects().length && getComputedStyle(b).display !== 'none').map(b => b.getBoundingClientRect());
      if (!bs.length) return null;
      return [Math.min(...bs.map(r => r.left)), Math.min(...bs.map(r => r.top)), Math.max(...bs.map(r => r.right)), Math.max(...bs.map(r => r.bottom))];
    }
    if (!e.textContent.trim()) return null;
    const r = e.getBoundingClientRect();
    return [r.left, r.top, r.right, r.bottom]; };
  const o = {};
  for (const s of ['#place', '#hand', '#tbtns', '#hint', '#near', '#vchip', '#rchip', '#aimlabel']) { const b = box(s); if (b) o[s] = b; }
  return o;
}"""

SHEET = r"""() => {
  const s = [...document.querySelectorAll('.sheet')].find(s => !s.classList.contains('hidden'));
  if (!s) return null;
  const r = s.getBoundingClientRect(), h = s.querySelector('header').getBoundingClientRect();
  // its body: the tallest child after the header (the list, the grid, the slot)
  let body = 0, scrolls = false;
  for (const c of s.children) { if (c.tagName === 'HEADER' || !c.getClientRects().length) continue;
    const q = c.getBoundingClientRect(); body = Math.max(body, q.height);
    if (c.scrollHeight > c.clientHeight + 1 || [...c.querySelectorAll('*')].some(d => /(auto|scroll)/.test(getComputedStyle(d).overflowY) && d.clientHeight > 40)) scrolls = true; }
  return { box: [r.left, r.top, r.right, r.bottom], head: h.height, body, scrolls, htop: h.top - r.top, stop: s.scrollTop };
}"""

FRAME = r"""() => {
  const D = window.__deck, c = document.querySelector('#gl'), ov = document.querySelector('#ov'), f = document.querySelector('#cframe');
  const pr = D.renderer.getPixelRatio();
  const slot = f.classList.contains('insheet') ? '#cslot' : f.classList.contains('intalk') ? '#tslot' : '';
  const s = slot && document.querySelector(slot).getBoundingClientRect(), fr = f.getBoundingClientRect();
  return { w: innerWidth, h: innerHeight, cw: c.clientWidth, ch: c.clientHeight, bw: c.width, bh: c.height, pr,
    ow: ov.width, oh: ov.height, aspect: D.camera.aspect, top: D.top,
    frame: slot ? [Math.round(fr.left), Math.round(fr.top), Math.round(fr.width), Math.round(fr.height)] : null,
    slot: slot ? [Math.round(s.left), Math.round(s.top), Math.round(s.width), Math.round(s.height)] : null };
}"""


def ev(js, arg=None):
    return pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)


def wait(js, timeout=30000):
    # polled from here: wait_for_function starves on the deck (deckvoice.py)
    end = time.time() + timeout / 1000
    while True:
        try:
            if pg.evaluate(js):
                return True
        except Exception:
            pass
        if time.time() > end:
            return False
        pg.wait_for_timeout(150)


def resize(vp, side=None):
    side = vp["width"] > vp["height"] if side is None else side
    pg.set_viewport_size(vp)
    cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": SAFE_SIDE if side else SAFE_UP})
    pg.wait_for_timeout(400)


def shot(size, name):
    if not SHOTS:
        return
    if "--mouse" not in args:
        ev("window.__drawOnce && window.__drawOnce()")
    pg.wait_for_timeout(250)
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    pg.screenshot(path=str(pathlib.Path(SHOTS) / f"deck-{size.lower()}-{slug}.png"), timeout=180000)


CLOSE = ("(() => { const D = window.__deck; if (D.talk.c) D.endTalk && D.endTalk(); D.closeSheets(); if (D.top) D.applyTop(false);"
         " document.querySelector('#start').classList.add('hidden'); D.flashHint('', 0); })()")
# (name, how its button opens it, ms to settle)
SCREENS = (
    ("the start card", "D.closeSheets(); document.querySelector('#start').classList.remove('hidden')", 300),
    ("the HUD, walking", "D.flashHint('Tap a PADD to read it, hold to take it', 60000)", 300),
    ("the HUD, holding a pad", "D.carry(D.rows.keys().next().value); D.flashHint('With it in hand: tap a wall to pin it', 60000)", 500),
    ("the map", "D.applyTop(true)", 900),
    ("the night watch", "const h = D.roomNamed('main bridge'); D.beamTo(h[0], h[1]); setTimeout(() => { D.nightWatch(true); D.flashHint('The bridge at night watch', 60000); }, 2500)", 5000),
    ("the PADD", "D.openMenu()", 600),
    ("the spoken orders", "D.openVOrders()", 400),
    ("the turbolift", "D.openLift()", 400),
    ("the transporter", "D.openTransport()", 400),
    ("the helm", "D.openHelm()", 400),
    ("the talk sheet", "D.openTalk(D.crew[0])", 2500),
    ("the console", "D.openConsole()", 2500),
)


def inside(b, r, slack=0.5):
    return b[0] >= r[0] - slack and b[1] >= r[1] - slack and b[2] <= r[2] + slack and b[3] <= r[3] + slack


def meet(a, b):
    return a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5


def check_screen(where, vp, safe, name, rep):
    """E1's checks on the screen up: the controls (44px, on screen, clear of
    the safe areas, legible), the sheet's box, the HUD's pieces apart and
    the crosshair (at its own place: a fold moves it) clear."""
    got = ev(CTRLS)
    small, off, unsafe, tiny = [], [], [], []
    for c in got["ctrls"]:
        label = f"{c['n']} \"{c['t']}\""
        if c["n"] not in ALLOW and (c["w"] < 44 - 0.5 or c["h"] < 44 - 0.5):
            small.append(f"{label} {c['w']:.0f}x{c['h']:.0f}")
        vp_box = [0, 0, vp["width"], vp["height"]]
        if c["cut"] or not inside(c["box"], vp_box):
            off.append(f"{label} at {[round(v) for v in c['box']]}")
        elif not inside(c["box"], safe):
            unsafe.append(f"{label} at {[round(v) for v in c['box']]}")
        if c["con"] < 4.5:
            tiny.append(f"{label} contrast {c['con']:.1f}")
        if c["fs"] < 11:
            tiny.append(f"{label} {c['fs']}px")
    ok(not small, f"{where}: every control 44px each way" + (": " + "; ".join(small) if small else ""))
    ok(not off, f"{where}: every control on screen, whole, scrolled to if it must be" + (": " + "; ".join(off) if off else ""))
    ok(not unsafe, f"{where}: every control clear of the safe areas" + (": " + "; ".join(unsafe) if unsafe else ""))
    ok(not tiny, f"{where}: no control's words under 11px or under 4.5:1" + (": " + "; ".join(tiny) if tiny else ""))
    entry = {"ctrls": len(got["ctrls"]), "small": small, "off": off, "unsafe": unsafe, "tiny": tiny}
    if got["sheet"]:
        s = ev(SHEET)
        ok(inside(s["box"], safe), f"{where}: the sheet inside the safe area {[round(v) for v in s['box']]}")
        # a short screen (the ladder's 420): the header one row, its
        # controls 44px and the sheet's padding (a second row is 50 more)
        if vp["height"] <= 420:
            ok(s["head"] <= HEAD_SHORT, f"{where}: the sheet's header one row on a short screen ({s['head']:.0f}px, <= {HEAD_SHORT})")
        # the sheet itself never scrolled (overflow:hidden still scrolls to a
        # control past its foot): its header stays at its top
        ok(s["stop"] == 0 and s["htop"] >= -0.5, f"{where}: the sheet's header at its top (the sheet scrolled {s['stop']}px)")
        ok(s["body"] >= BODY_MIN or s["scrolls"], f"{where}: the sheet's body {s['body']:.0f}px tall (>= {BODY_MIN}) or scrolling")
        entry["sheet"] = s
        if name == "the PADD":
            # the journal's rows, the list a finger picks from: never shrunk
            # to nothing in a scrolling column
            el = ev("(() => { const r = document.querySelector('#elist').getBoundingClientRect(); return [r.height, document.querySelectorAll('#elist .it').length]; })()")
            ok(el[0] >= BODY_MIN and el[1] > 0, f"{where}: the journal's rows shown, {el[0]:.0f}px tall ({el[1]} rows)")
    elif name != "the start card":
        hud = ev(HUD)
        over = [f"{a} and {b}" for i, a in enumerate(hud) for b in list(hud)[i + 1:] if meet(hud[a], hud[b])]
        ok(not over, f"{where}: the HUD's pieces apart" + (": " + "; ".join(over) if over else ""))
        unsafe_hud = [f"{k} {[round(v) for v in b]}" for k, b in hud.items() if not inside(b, safe)]
        ok(not unsafe_hud, f"{where}: the HUD clear of the safe areas" + (": " + "; ".join(unsafe_hud) if unsafe_hud else ""))
        entry["hud"] = hud
        # the crosshair is the aim: no control laid over its middle
        if name != "the map":
            hit = ev("""() => { const r = document.querySelector('#cross').getBoundingClientRect();
              return document.elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2).filter(e => e.closest('button,.slot,.nb') && getComputedStyle(e).pointerEvents !== 'none')
              .map(e => (e.closest('button,.slot,.nb').textContent || '').trim().slice(0, 20)); }""")
            ok(not hit, f"{where}: the crosshair clear" + (": under " + ", ".join(hit) if hit else ""))
    rep[name] = entry
    return entry


def walk_size(size):
    vp = getattr(perf, size)
    resize(vp)
    side = vp["width"] > vp["height"]
    ins = SAFE_SIDE if side else SAFE_UP
    safe = [ins["left"], ins["top"], vp["width"] - ins["right"], vp["height"] - ins["bottom"]]
    rep = report.setdefault(size, {})
    for name, js, ms in SCREENS:
        ev(CLOSE)
        pg.wait_for_timeout(150)
        ev(f"(() => {{ const D = window.__deck; {js}; }})()")
        pg.wait_for_timeout(ms)
        check_screen(f"{size} {name}", vp, safe, name, rep)
        shot(size, name)
    ev(CLOSE)


def frame_ok(where, view=None):
    # view: the canvas's expected box [l, t, r, b] (a fold's first segment),
    # else the whole screen
    f = ev(FRAME)
    w, h = (view[2] - view[0], view[3] - view[1]) if view else (f["w"], f["h"])
    ok(f["cw"] == w and f["ch"] == h, f"{where}: the canvas {f['cw']}x{f['ch']} is the view's {w}x{h}")
    ok(abs(f["bw"] - round(f["cw"] * f["pr"])) <= 1 and abs(f["bh"] - round(f["ch"] * f["pr"])) <= 1,
       f"{where}: its drawing buffer {f['bw']}x{f['bh']} at {f['pr']}x")
    ok(abs(f["aspect"] - w / h) < 0.01, f"{where}: the camera's aspect {f['aspect']:.3f}")
    if f["top"]:
        ok(abs(f["ow"] - round(w * f["pr"])) <= 1 or abs(f["ow"] - round(w * 2)) <= 1, f"{where}: the map's overlay {f['ow']}x{f['oh']}")
    if f["frame"]:
        ok(f["frame"] == f["slot"], f"{where}: the console's frame {f['frame']} over its slot {f['slot']}")
    return f


def turn_walk():
    for label, a, b in (("turned", "DUO_IN", "DUO_IN_L"), ("unfolded", "DUO_OUT", "DUO_IN")):
        for name, js, ms in (("the HUD", "0", 200), ("the PADD", "D.openMenu()", 600), ("the talk sheet", "D.openTalk(D.crew[0])", 2500),
                             ("the map", "D.applyTop(true)", 900)):
            ev(CLOSE)
            resize(getattr(perf, a))
            ev(f"(() => {{ const D = window.__deck; {js}; }})()")
            pg.wait_for_timeout(ms)
            for s in (b, a):
                resize(getattr(perf, s))
                pg.wait_for_timeout(300)
                frame_ok(f"{label} {a} -> {s}, {name}")
                if name != "the HUD" and name != "the map":
                    sh = ev(SHEET)
                    vp = getattr(perf, s)
                    ok(sh and inside(sh["box"], [0, 0, vp["width"], vp["height"]]), f"{label} {a} -> {s}, {name}: the sheet on the screen")
    ev(CLOSE)


# ---- the poses (slice E2, iphone-duo.md 11): a fold emulated by CDP ----
# Chromium has both viewport-segments queries and env(viewport-segment-*);
# Emulation.setDeviceMetricsOverride with a displayFeature makes a real fold
# (duo.py's seg_page, iphone-duo.md 9: setDisplayFeaturesOverride alone did
# not, and Playwright's own screenshot or set_viewport_size re-sends the
# metrics and drops it, so here pictures are taken by CDP and nothing resizes
# the page while a fold is on). Copied, not imported: duo.py walks at import.
# (pose, the fold's orientation for CDP, size): the laptop's fold runs
# across (two segments one above the other), the book's down the middle
SEG_POSES = (("laptop", "horizontal", "DUO_IN_L"), ("book", "vertical", "DUO_IN"))
SEG_Q = {"laptop": "(vertical-viewport-segments:2)", "book": "(horizontal-viewport-segments:2)"}
SEG_MASK = 20
SEG_SCREENS = SCREENS + (
    ("the HUD, the chips", "document.querySelector('#vchip').hidden = false; document.querySelector('#vchip').textContent = 'listening for an order';"
     " document.querySelector('#rchip').hidden = false; document.querySelector('#rchip').textContent = 'the receptionist: on a call'", 300),
    # the near list: on the map beside one of the crew (a row and its buttons)
    ("the map, by the crew", "D.nightWatch(false); const h = D.roomNamed('ten forward'); D.beamTo(h[0], h[1]); setTimeout(() => {"
     " const c = D.crew.find(c => c.deck === D.deck() && (!c.body || c.body.visible));"
     " if (c) D.setView(c.x + 1.2, c.z, 0); D.applyTop(true); }, 2500)", 5000),
    ("the ride's fade", "document.querySelector('#fadetxt').textContent = 'Deck 8'; document.querySelector('#fade').classList.add('on')", 600),
)
SEG_CLOSE = ("(() => { const v = document.querySelector('#vchip'), r = document.querySelector('#rchip'); v.hidden = r.hidden = true;"
             " document.querySelector('#fade').classList.remove('on'); })()")


def fold(vp, orient, touch=True):
    """The page given a fold at its middle, SEG_MASK wide: the band's edges."""
    span = vp["width"] if orient == "vertical" else vp["height"]
    off = span // 2 - SEG_MASK // 2
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": vp["width"], "height": vp["height"], "deviceScaleFactor": 2 if touch else 1,
             "mobile": touch, "displayFeature": {"orientation": orient, "offset": off, "maskLength": SEG_MASK}})
    if touch:
        cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": SAFE_SIDE if vp["width"] > vp["height"] else SAFE_UP})
    pg.wait_for_timeout(800)
    return off, off + SEG_MASK


def seg_shot(name, band, orient):
    """A picture by CDP (Playwright's would drop the fold), the fold drawn."""
    if not SHOTS:
        return
    import base64
    ev("window.__drawOnce && window.__drawOnce()")
    pg.wait_for_timeout(250)
    ev("""([h0, h1, v]) => { const d = document.createElement('div'); d.id = '__fold';
      Object.assign(d.style, { position: 'fixed', zIndex: 99, pointerEvents: 'none', background: 'rgba(255,0,0,.35)',
        borderLeft: v ? '1px solid red' : '', borderRight: v ? '1px solid red' : '', borderTop: v ? '' : '1px solid red', borderBottom: v ? '' : '1px solid red',
        left: v ? h0 + 'px' : 0, width: v ? (h1 - h0) + 'px' : '100%', top: v ? 0 : h0 + 'px', height: v ? '100%' : (h1 - h0) + 'px' });
      document.body.appendChild(d); }""", [band[0], band[1], orient == "vertical"])
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    data = cdp.send("Page.captureScreenshot", {"format": "png"})["data"]
    (pathlib.Path(SHOTS) / f"seg-{slug}.png").write_bytes(base64.b64decode(data))
    ev("document.getElementById('__fold').remove()")


# the fold's state: the queries, the segments, and where the view is
SEG_STATE = r"""() => {
  const box = s => { const e = document.querySelector(s); if (!e || e.hidden || !e.getClientRects().length) return null;
    for (let x = e; x && x !== document.documentElement; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden') return null; }
    const r = e.getBoundingClientRect(); return r.width && r.height ? [r.left, r.top, r.right, r.bottom] : null; };
  const D = window.__deck;
  return { laptop: matchMedia('(vertical-viewport-segments:2)').matches, book: matchMedia('(horizontal-viewport-segments:2)').matches,
    touch: document.body.classList.contains('touch'), segs: (window.viewport && viewport.segments || []).map(r => [r.x, r.y, r.width, r.height]),
    gl: box('#gl'), ov: box('#ov'), aspect: D.camera.aspect, cross: box('#cross'), vignette: box('#vignette'),
    start: box('#start .card'), talkord: box('#talk:not(.hidden) #talkord'), tslot: box('#talk:not(.hidden) #tslot'),
    frame: box('#cframe') };
}"""

# every control and every line of words on the screen up (the sheet's, the
# start card's or the HUD's, the ride's fade, the version mark), its box cut
# by each ancestor that clips: [what, box, its words]
SEG_READ = r"""() => {
  const shown = el => { for (let e = el; e && e !== document.documentElement; e = e.parentElement) { const cs = getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0 || e.hidden) return false; } return true; };
  const name = el => el.id ? '#' + el.id : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const clip = (el, r) => { let v = [r.left, r.top, r.right, r.bottom];
    for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e);
      if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
      const c = e.getBoundingClientRect(); v = [Math.max(v[0], c.left), Math.max(v[1], c.top), Math.min(v[2], c.right), Math.min(v[3], c.bottom)]; }
    return v[2] - v[0] >= 1 && v[3] - v[1] >= 1 ? v : null; };
  const sheet = [...document.querySelectorAll('.sheet')].find(s => !s.classList.contains('hidden'));
  const start = !document.querySelector('#start').classList.contains('hidden') && getComputedStyle(document.querySelector('#start .card')).display !== 'none';
  const roots = [sheet || (start ? document.querySelector('#start') : document.querySelector('#hud'))];
  if (document.querySelector('#fade').classList.contains('on')) roots.push(document.querySelector('#fade'));
  roots.push(document.querySelector('#verMark'));
  const out = [];
  const f = document.querySelector('#cframe');
  if (shown(f)) { const r = f.getBoundingClientRect(); out.push(['iframe#cframe (the console)', [r.left, r.top, r.right, r.bottom], '']); }
  for (const root of roots) for (const el of [root, ...root.querySelectorAll('*')]) {
    if (el.closest('#help') || !shown(el)) continue;
    if (el.matches('button,a[href],input,select,textarea,[role=button],#hand .slot,#near .nb')) {
      const v = clip(el, el.getBoundingClientRect()); if (v) out.push([name(el), v, (el.textContent || el.value || '').trim().slice(0, 20)]);
      continue;
    }
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) {
      const rg = document.createRange(); rg.selectNodeContents(n);
      for (const r of rg.getClientRects()) { const v = clip(el, r); if (v) out.push([name(el), v, n.textContent.trim().slice(0, 20)]); }
    }
  }
  return out;
}"""


def seg_walk(mouse):
    rep = report.setdefault("segments" + (" at a mouse" if mouse else ""), {})
    for pose, orient, size in SEG_POSES:
        vp = getattr(perf, size)
        h0, h1 = fold(vp, orient, touch=not mouse)
        tag = f"{pose} {vp['width']}x{vp['height']}" + (" at a mouse" if mouse else "")
        st = ev(SEG_STATE)
        ok(st[pose] and len(st["segs"]) == 2, f"{tag}: Chromium's segments emulated, {SEG_Q[pose]} matching ({st['segs']})")
        if not st[pose]:
            continue
        A, B = ([s[0], s[1], s[0] + s[2], s[1] + s[3]] for s in st["segs"])
        full = [0, 0, vp["width"], vp["height"]]
        if mouse:
            # the blocks are a finger's: the view the whole screen, the
            # crosshair at its middle, as with no fold
            ok(not st["touch"] and st["gl"] and inside(full, st["gl"]) and abs(st["aspect"] - vp["width"] / vp["height"]) < 0.01,
               f"{tag}: the fold ignored, the view the whole screen ({st['gl']}, aspect {st['aspect']:.3f})")
            c = st["cross"]
            ok(c and abs((c[0] + c[2]) / 2 - vp["width"] / 2) < 1 and abs((c[1] + c[3]) / 2 - vp["height"] / 2) < 1, f"{tag}: the crosshair at the screen's middle ({c})")
            ev(CLOSE)
            ev("(() => { const D = window.__deck; D.openMenu(); })()")
            pg.wait_for_timeout(600)
            sh = ev(SHEET)
            ok(sh and abs(sh["box"][3] - sh["box"][1] - vp["height"] * 0.9) < 2, f"{tag}: the PADD the desk's (5vh 5vw), across the fold ({sh and [round(v) for v in sh['box']]})")
            ev(CLOSE)
            continue
        ins = SAFE_SIDE if vp["width"] > vp["height"] else SAFE_UP
        safe = [ins["left"], ins["top"], vp["width"] - ins["right"], vp["height"] - ins["bottom"]]
        # the view: one segment, the first (the laptop's upper, the book's
        # left page), its camera's aspect that segment's
        view, ctl = A, B
        ok(st["gl"] and all(abs(st["gl"][i] - view[i]) < 1 for i in range(4)), f"{tag}: the 3D view the {'upper' if pose == 'laptop' else 'left'} segment ({st['gl']} for {view})")
        ok(abs(st["aspect"] - (view[2] - view[0]) / (view[3] - view[1])) < 0.01, f"{tag}: the camera's aspect the segment's ({st['aspect']:.3f})")
        for name, js, ms in SEG_SCREENS:
            ev(CLOSE)
            ev(SEG_CLOSE)
            pg.wait_for_timeout(150)
            ev(f"(() => {{ const D = window.__deck; {js}; }})()")
            pg.wait_for_timeout(ms)
            where = f"{tag} {name}"
            entry = check_screen(where, vp, safe, name, rep.setdefault(tag, {}))
            st = ev(SEG_STATE)
            # nothing tapped or read on the fold's band
            ax = 1 if orient == "horizontal" else 0
            on = [f"{w} \"{t}\" {[round(v) for v in b]}" for w, b, t in ev(SEG_READ) if b[ax] < h1 and b[ax + 2] > h0]
            ok(not on, f"{where}: nothing on the fold ({h0}-{h1})" + (": " + "; ".join(on[:8]) if on else ""))
            entry["fold"] = on
            if st["start"]:
                ok(inside(st["start"], ctl), f"{where}: the start card in the {'lower' if pose == 'laptop' else 'right'} segment ({[round(v) for v in st['start']]})")
            if entry.get("sheet"):
                ok(inside(entry["sheet"]["box"], ctl), f"{where}: the sheet a card in the {'lower' if pose == 'laptop' else 'right'} segment ({[round(v) for v in entry['sheet']['box']]})")
                if pose == "laptop":
                    ok(entry["sheet"]["head"] <= HEAD_SHORT, f"{where}: its header one row ({entry['sheet']['head']:.0f}px)")
                if st["talkord"] and pose == "laptop":
                    ok(st["talkord"][1] >= st["tslot"][3] - 1, f"{where}: the order rows under the conversation ({st['talkord']} under {st['tslot']})")
                if st["frame"]:
                    ok(inside(st["frame"], ctl), f"{where}: the console's frame in the sheet's segment ({[round(v) for v in st['frame']]})")
            elif "hud" in entry:
                hud = entry["hud"]
                c = st["cross"]
                if c:
                    hud["#cross"] = c
                # read above, tapped below: the view's pieces with the view,
                # the buttons, the near list and the chips in the other
                # segment (the book: the left page and the right)
                if name == "the map, by the crew":
                    ok("#near" in hud, f"{where}: the near list shown ({sorted(hud)})")
                up = [k for k in ("#place", "#hand", "#hint", "#aimlabel", "#cross") if k in hud and not inside(hud[k], view)]
                low = [k for k in ("#tbtns", "#near", "#vchip", "#rchip") if k in hud and not inside(hud[k], ctl)]
                ok(not up and not low, f"{where}: the view's pieces with the view, the controls in the other segment"
                   + (": " + ", ".join(f"{k} {[round(v) for v in hud[k]]}" for k in up + low) if up or low else ""))
            seg_shot(f"{pose} {name}", (h0, h1), orient)
        ev(CLOSE)
        ev(SEG_CLOSE)
        # the fold made and unmade with a sheet up, the screen's size the
        # same (opened flat, then half-folded): the canvas, the camera and
        # the console's frame follow, no reload
        for name, js, ms in (("the console", "D.openConsole()", 2500), ("the talk sheet", "D.openTalk(D.crew[0])", 2500)):
            ev(f"(() => {{ const D = window.__deck; {js}; }})()")
            pg.wait_for_timeout(ms)
            cdp.send("Emulation.setDeviceMetricsOverride", {"width": vp["width"], "height": vp["height"], "deviceScaleFactor": 2, "mobile": True})
            pg.wait_for_timeout(800)
            flat = ev(SEG_STATE)
            ok(not flat[pose] and flat["gl"] and inside(full, flat["gl"]) and abs(flat["aspect"] - vp["width"] / vp["height"]) < 0.01,
               f"{tag}, {name}, opened flat: the view the whole screen ({flat['gl']}, aspect {flat['aspect']:.3f})")
            frame_ok(f"{tag}, {name}, opened flat")
            fold(vp, orient)
            back = ev(SEG_STATE)
            ok(back[pose] and back["gl"] and all(abs(back["gl"][i] - view[i]) < 1 for i in range(4))
               and abs(back["aspect"] - (view[2] - view[0]) / (view[3] - view[1])) < 0.01,
               f"{tag}, {name}, folded again: the view the first segment ({back['gl']}, aspect {back['aspect']:.3f})")
            if flat["frame"]:
                ok(back["frame"] and inside(back["frame"], ctl), f"{tag}, {name}, folded again: the console's frame in the second ({back['frame']})")
            frame_ok(f"{tag}, {name}, folded again", view)
            ev(CLOSE)


t0 = time.time()
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    mouse = "--mouse" in args
    segs = "--segments" in args
    first = perf.DESKTOP if mouse else getattr(perf, SIZES[0])
    if segs:
        first = perf.DUO_IN_L
    elif mouse:
        first = {"width": 1280, "height": 800}
    ctx = b.new_context(viewport=first, has_touch=not mouse, is_mobile=not mouse, device_scale_factor=1 if mouse else 2)
    # the console in the frame (the talk sheet's chat, the console sheet)
    # against perf.py's fake API, as duo.py's page
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("""
      localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));
      localStorage.setItem("lcars.deck.gfx", JSON.stringify("low"));
      localStorage.setItem("lcars.deck.sound", JSON.stringify("off"));
      localStorage.setItem("lcars.deck.view", JSON.stringify("first"));""" % perf.BASE)
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("crash", lambda *_: print("FAIL the page crashed"))
    if not mouse:
        cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": SAFE_SIDE if first["width"] > first["height"] else SAFE_UP})
    pg.goto(URL, wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_timeout(5000)
    if not wait("window.__deck && window.__deck.rows.size > 0 && window.__deck.crew.length > 0", 120000):
        sys.exit("FAIL the deck did not boot")
    print(f"booted in {time.time() - t0:.0f}s")
    # the drawing out of the frame loop, one frame of it on ask (a picture)
    ev("""(() => { const D = window.__deck, r = D.renderer.render.bind(D.renderer); let once = false;
      window.__drawOnce = () => { once = true; };
      D.renderer.render = (sc, cam) => { if (once) { once = false; return r(sc, cam); } sc.updateMatrixWorld(); if (!cam.parent) cam.updateMatrixWorld(); };
      D.renderer.compile = () => {}; })()""")
    ev("document.querySelector('#go').click()")
    pg.wait_for_timeout(500)
    if segs:
        seg_walk(mouse)
    elif mouse:
        # the 3D view left out: one software frame of the ship at a desk's
        # size outlasts a screenshot's wait, and nothing of this slice draws
        # in it (the markup and the CSS are what a mouse could see change);
        # the FPS line, which counts, with it
        ev("document.querySelector('#gl').style.visibility = 'hidden'; document.querySelector('#fps').style.visibility = 'hidden'")
        for name, js, ms in SCREENS:
            if name in ("the talk sheet",):
                continue
            ev(CLOSE)
            ev(f"(() => {{ const D = window.__deck; {js}; }})()")
            pg.wait_for_timeout(ms)
            shot("desk", name)
    elif "--turn" in args:
        turn_walk()
    else:
        if "--no3d" in args:
            # the pictures without the 3D view (the crew walk, so no two
            # frames agree): the HUD, the sheets and the cards alone, for a
            # pixel compare of the CSS, as --mouse's
            ev("['#gl', '#ov', '#fps'].forEach(s => document.querySelector(s).style.visibility = 'hidden')")
        for size in SIZES:
            walk_size(size)
    ok(not errs, "no page errors" + (": " + "; ".join(errs[:3]) if errs else ""))
    b.close()

if JSON_OUT:
    pathlib.Path(JSON_OUT).write_text(json.dumps(report, indent=1))
print(f"{len(fails)} finding(s) in {time.time() - t0:.0f}s")
sys.exit(1 if fails else 0)
