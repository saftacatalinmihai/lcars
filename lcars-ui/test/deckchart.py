#!/usr/bin/env python3
"""Stepping into the star chart from the deck (docs/design/star-chart-3d.md,
slice 5), in headless Chromium against deck.html?demo, no server.

The demo's journal is charted in its stellar cartography room, laid out by
stars3.js (the deck's own starLayout3 is gone); at a desk (1280x800, the
keys) and a phone (393x852, touch, Engage pressed): the platform's hint and
its Step in pill, the step in (Enter, the pill, "step into the chart"), the
chart drawn alone in a handful of draw calls on the deck's own renderer
(no second WebGL context), a star picked by a tap or the use key (its title
and kind on the aim line, its eight nearest drawn), the same star again
opening its entry in the console sheet, Fly, the stick flying the focus
and a drag orbiting, a desk's near miss (within NEAR_PX: lets go, then
picks, never out), and out again (a click on open sky, the Platform pill,
"back to the platform") with every geometry it made given back.

Usage:  python3 test/deckchart.py [--page DIR] [--shots DIR]
~5 min (the ship in software WebGL: its frames are slow enough that
Playwright's own taps time out waiting for them, so a pill is pressed by its
click and a finger is CDP's touch events); exits 1 on a failure. --shots keeps
the platform, the step in and a star picked, at each size.
"""
import argparse
import functools
import http.server
import pathlib
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--page", default=str(HERE.parent), help="the lcars-ui directory to serve")
ap.add_argument("--shots", help="keep the pictures here")
args = ap.parse_args()
shots = pathlib.Path(args.shots) if args.shots else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=args.page))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}/deck.html?demo"

fails = []


def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg, flush=True)
    if not c:
        fails.append(msg)


INIT = """
  localStorage.setItem("lcars.deck.gfx", JSON.stringify("low"));
  localStorage.setItem("lcars.deck.sound", JSON.stringify("off"));
  localStorage.setItem("lcars.deck.view", JSON.stringify("first"));"""
ORDER = "(said => { const c = window.__deck.DVCMDS.find(c => c.fn && [c.say, ...(c.alias || [])].includes(said)); c.fn({ text: '' }); return !!c; })"
# the star nearest the middle of the screen, in CSS pixels
MID = """(() => { const v = __deck.inChart.v, w = innerWidth, h = innerHeight; let best = -1, bd = 1e9, at = null;
  for (let i = 0; i < __deck.chart.ids.length; i++) { const p = v.project(i); if (!p) continue;
    const d = Math.hypot(p.x - w / 2, p.y - h / 2); if (d < bd) { bd = d; best = i; at = p; } }
  return [best, at.x, at.y]; })()"""
GEOS = "__deck.renderer.info.memory.geometries"


def beam(pg):
    # the transporter to the ship's stellar cartography, then the layout
    pg.evaluate("(() => { const c = __deck.DVCMDS.find(c => c.say === 'take me to {*}'); c.fn({ text: 'stellar cartography' }); })()")
    # the beam is an animation, and a frame of the ship in software WebGL
    # can be most of a second: generous, and say where it stuck
    try:
        pg.wait_for_function("__deck.chartHere()", timeout=300000)
    except Exception:
        sys.exit("   FAIL never in stellar cartography with its chart: " + str(pg.evaluate(
            "[document.querySelector('#room').textContent, __deck.chart.state, __deck.chart.p, __deck.chart.why]")))


def size(pg, name, touch):
    tag = "phone" if touch else "desk"
    ok(pg.evaluate("__deck.chart.state === 'ready' && !!globalThis.lcarsStars3"),
       f"{tag}: the demo's chart laid out by stars3.js in stellar cartography")
    pg.wait_for_timeout(600)
    hint = pg.evaluate("document.querySelector('#hint').textContent")
    ok("step in" in hint.lower() or "step into the chart" in hint.lower(), f"{tag}: the platform says how to step in ({hint!r})")
    if touch:
        ok(pg.evaluate("getComputedStyle(document.querySelector('[data-t=chart]')).display !== 'none'"),
           f"{tag}: the Step in pill is offered on the platform")
    if shots:
        pg.screenshot(path=str(shots / f"{name}-1-platform.png"), timeout=180000)
    if touch:
        pg.evaluate("document.querySelector('[data-t=chart]').click()")
    else:
        pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    ok(pg.evaluate("!!__deck.inChart && __deck.inChart.v.n === __deck.chart.ids.length"),
       f"{tag}: {'the pill' if touch else 'Enter'} steps into the chart, every star in it")
    per = pg.evaluate("(() => { const i = __deck.renderer.info; i.reset(); __deck.inChart.v.render(); return i.render.calls; })()")
    ok(0 < per <= 20, f"{tag}: inside, the chart alone is drawn: {per} draw calls a frame (the stars one of them)")
    ok(pg.evaluate("document.querySelector('#room').textContent").endswith("in the chart"), f"{tag}: the room line says so")
    if shots:
        pg.screenshot(path=str(shots / f"{name}-2-inside.png"), timeout=180000)
    # a star picked: the tap's point, or the use key at the middle
    if touch:
        i, x, y = pg.evaluate(MID)
        cdp = pg.context.new_cdp_session(pg)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 0}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    else:
        pg.evaluate("(() => { const v = __deck.inChart.v; const [i] = " + MID + "; v.flyTo(i, performance.now(), true); return i; })()")
        pg.wait_for_timeout(200)
        i = pg.evaluate(MID)[0]
        pg.evaluate("__deck.chartUse(innerWidth / 2, innerHeight / 2)")
    pg.wait_for_timeout(300)
    sel = pg.evaluate("__deck.inChart.sel")
    aim = pg.evaluate("document.querySelector('#aimlabel').textContent")
    want = pg.evaluate("(i => { const r = __deck.rows.get(__deck.chart.ids[i]); return r ? (r.title || 'untitled') : ''; })", sel) if sel >= 0 else "?"
    ok(sel == i and want and aim.startswith(want) and " · " in aim, f"{tag}: a {'tap' if touch else 'click'} picks the star, its title and kind shown ({aim!r})")
    ok(pg.evaluate("__deck.inChart.v.lines") == 8, f"{tag}: its eight nearest drawn from it")
    pg.evaluate("__deck.chartFly()")
    pg.wait_for_timeout(900)
    d = pg.evaluate("(() => { const v = __deck.inChart.v, i = __deck.inChart.sel, P = __deck.chart.pos;"
                    " return Math.hypot(v.focus.x - P[i*3]*10, v.focus.y - P[i*3+1]*10, v.focus.z - P[i*3+2]*10); })()")
    ok(d < 0.01, f"{tag}: Fly goes to it ({d:.4f} off)")
    if shots:
        pg.screenshot(path=str(shots / f"{name}-3-picked.png"), timeout=180000)
    if touch:
        # the stick flies, a drag on the right orbits
        f0 = pg.evaluate("[__deck.inChart.v.focus.x, __deck.inChart.v.focus.z, __deck.inChart.v.rig.yaw]")
        def touch_(t, pts):
            cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": k} for k, (x, y) in enumerate(pts)]})
        touch_("touchStart", [(60, 600)])
        for k in range(1, 8):
            touch_("touchMove", [(60, 600 - 8 * k)])
        pg.wait_for_timeout(500)
        touch_("touchEnd", [])
        f1 = pg.evaluate("[__deck.inChart.v.focus.x, __deck.inChart.v.focus.z, __deck.inChart.v.rig.yaw]")
        ok(abs(f1[0] - f0[0]) + abs(f1[1] - f0[1]) > 0.01, "phone: the left thumb's stick flies the focus")
        touch_("touchStart", [(300, 400)])
        for k in range(1, 8):
            touch_("touchMove", [(300 + 10 * k, 400)])
        touch_("touchEnd", [])
        f2 = pg.evaluate("__deck.inChart.v.rig.yaw")
        ok(abs(f2 - f1[2]) > 0.1, "phone: a drag on the right orbits")
    # the same star again: its entry, as a PADD opens
    pg.evaluate("(() => { const p = __deck.inChart.v.project(__deck.inChart.sel); __deck.chartUse(p.x, p.y, true); })()")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("!document.querySelector('#console').classList.contains('hidden')"), f"{tag}: the same star again opens its entry")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    if not touch:
        # a near miss: a point no star is within PICK_PX of, one within
        # NEAR_PX - a click there lets go of the selection, then picks that
        # star; it never steps out (only open sky does)
        ok(pg.evaluate("__deck.inChart.sel") >= 0, f"{tag}: the star still selected after its entry closed")
        miss = pg.evaluate("""(() => { const v = __deck.inChart.v, S = lcarsStars3, ok = () => true;
          const p = v.project(__deck.inChart.sel);
          for (let r = S.PICK_PX + 4; r < S.NEAR_PX - 2; r += 4) for (let a = 0; a < 6.28; a += 0.2) {
            const x = p.x + r * Math.cos(a), y = p.y + r * Math.sin(a);
            if (v.pick(x, y, ok) < 0) { const j = v.pick(x, y, ok, S.NEAR_PX); if (j >= 0) return [x, y, j]; }
          }
          return null; })()""")
        ok(miss is not None, f"{tag}: a near miss found round the star ({miss})")
        if miss:
            pg.evaluate(f"__deck.chartUse({miss[0]}, {miss[1]})")
            ok(pg.evaluate("!!__deck.inChart && __deck.inChart.sel === -1"), f"{tag}: a near miss lets go of the selection, still in the chart")
            pg.evaluate(f"__deck.chartUse({miss[0]}, {miss[1]})")
            ok(pg.evaluate("!!__deck.inChart && __deck.inChart.sel") == miss[2], f"{tag}: a near miss with none selected picks that star")
    # out: a click on nothing at a desk, the pill on a phone; voice both ways
    if touch:
        pg.evaluate("document.querySelector('[data-t=platform]').click()")
    else:
        pg.evaluate("__deck.chartUse(-5000, -5000)")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("!__deck.inChart"), f"{tag}: {'the Platform pill' if touch else 'a click on nothing'} steps out")
    pg.wait_for_timeout(500)
    g0 = pg.evaluate(GEOS)
    pg.evaluate(ORDER + "('step into the chart')")
    pg.wait_for_timeout(300)
    g1 = pg.evaluate(GEOS)
    ok(pg.evaluate("!!__deck.inChart"), f"{tag}: “step into the chart”")
    pg.evaluate(ORDER + "('back to the platform')")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("!__deck.inChart"), f"{tag}: “back to the platform”")
    g2 = pg.evaluate(GEOS)
    ok(g1 > g0 and g2 <= g0, f"{tag}: every geometry the chart made is given back ({g0}, {g1} inside, {g2} out)")
    pg.evaluate(ORDER + "('step into the chart')")
    pg.evaluate("(() => { const c = __deck.DVCMDS.find(c => c.say === 'deck {n}'); c.fn({ n: 8 }); })()")
    pg.wait_for_timeout(1500)
    ok(pg.evaluate("!__deck.inChart"), f"{tag}: leaving the room steps out of the chart first")


with sync_playwright() as p:
    for touch in (False, True):
        b, pg, errs = None, None, []
        b = p.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        ctx = (b.new_context(viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True, device_scale_factor=1)
               if touch else b.new_context(viewport={"width": 1280, "height": 800}))
        ctx.add_init_script(INIT)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + ("&touch" if touch else ""), wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(4000)
        pg.wait_for_function("window.__deck && window.__deck.rows.size > 0", timeout=120000)
        if touch:
            pg.evaluate("document.querySelector('#go').click()")
            pg.wait_for_timeout(300)
        beam(pg)
        pg.wait_for_function("__deck.chart.state === 'ready' || __deck.chart.state === 'none'", timeout=180000)
        size(pg, "phone" if touch else "desk", touch)
        ok(not errs, ("phone" if touch else "desk") + ": no page errors" + ("" if not errs else ": " + "; ".join(errs[:3])))
        b.close()
print("PASS" if not fails else f"FAIL: {len(fails)}")
sys.exit(1 if fails else 0)
