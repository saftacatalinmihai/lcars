#!/usr/bin/env python3
# test/imgcsp.py (~20s, no server): the page's img-src (the csp block's
# CSP_IMG) in headless Chromium against perf.py's fake API, every outside
# host stood in for by a picture: the course map's bases (OpenStreetMap,
# OpenTopoMap, Mapy.com's), its trails, cycling and rain radar overlays, a
# picture from the journal's server (an entry's, a thumbnail's, a report's
# media), a data: and a blob: one, all drawn with no policy violation; and
# one an entry links from another host refused, shown as its link
# (mdMediaBroken). After touching the csp block or a new source of pictures.
import base64, json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

fails = []
def ok(c, msg, why=""):
    print(("ok   " if c else "FAIL ") + msg + ("" if c or not why else ": " + str(why)[:300]))
    if not c: fails.append(msg)

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
MAP_HOSTS = ["tile.openstreetmap.org", "tile.opentopomap.org", "tile.waymarkedtrails.org", "api.mapy.com", "tilecache.rainviewer.com"]
# the entries' own picture hosts: the rest of the page's CSP_IMG, read from
# it, since the public builds drop the captain's private host from the list
_img = re.search(r"const CSP_IMG = \[(.*?)\];", (pathlib.Path(__file__).resolve().parent.parent / "index.html").read_text(), re.S)
ENTRY_HOSTS = [h for h in re.findall(r'"https://([^"/]+)"', _img.group(1)) if h not in MAP_HOSTS]
HOSTS = MAP_HOSTS + ["pics.example.org"] + ENTRY_HOSTS
LOADED = """sel => [...document.querySelectorAll(sel)].filter(i => i.complete && i.naturalWidth > 0).length"""

with sync_playwright() as p:
    b = p.chromium.launch()
    rows = perf.journal(200)
    ctx = b.new_context(viewport=perf.DESKTOP, service_workers="block")
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE + perf.RECORDER +
                        "window.__csp = []; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    asked = []
    def pic(route):
        asked.append(route.request.url)
        route.fulfill(status=200, content_type="image/png", body=PNG)
    for h in HOSTS:
        page.route(re.compile(r"^https://" + re.escape(h) + r"/"), pic)
    page.route("https://api.rainviewer.com/**", lambda r: r.fulfill(status=200, content_type="application/json",
               body=json.dumps({"host": "https://tilecache.rainviewer.com", "radar": {"past": [{"time": 1, "path": "/v2/radar/1"}]}})))
    page.route(perf.BASE + "/media/**", pic)
    page.goto(perf.PAGE)
    page.wait_for_function("typeof st !== 'undefined' && !st.loading && st.all.length > 0", timeout=60000)
    pol = page.evaluate("window.LCARS_CSP")
    ok("img-src 'self' blob: data: " + perf.BASE in pol and "tile.openstreetmap.org" in pol.split("img-src")[1], "the policy has img-src: itself, the server, the hosts", pol)

    # the course map: each base, the overlays
    page.evaluate("""() => crsOpen({ id: 987001, kind: "trip", title: "imgcsp", deleted: 0,
      content: JSON.stringify({ v: 1, depart: "2026-10-12T08:00", points: [{ name: "A", lat: 45.6, lon: 25.5, stay: 0 }, { name: "B", lat: 45.62, lon: 25.52, stay: 0 }],
                                legs: [{ mode: "foot_hiking" }] }) })""")
    page.wait_for_function("crs.map && crs.map._loaded", timeout=30000)
    for base, host in (("osm", "tile.openstreetmap.org"), ("topo", "tile.opentopomap.org"), ("outdoor", "api.mapy.com")):
        page.evaluate("id => { if (id === 'outdoor') crs.key = 'k'; crsSetBase(id); }", base)
        drawn = False
        for _ in range(50):
            if page.evaluate(LOADED, f'.leaflet-tile-loaded[src^="https://{host}/"]'):
                drawn = True
                break
            page.wait_for_timeout(100)
        ok(drawn, f"the map's {base} base draws its tiles ({host})")
    for k, host in (("trails", "tile.waymarkedtrails.org"), ("cycling", "tile.waymarkedtrails.org"), ("radar", "tilecache.rainviewer.com")):
        page.evaluate("k => { crs.ov = crs.ov || {}; crs.ov[k] = true; return crsOverlay(k, true); }", k)
        drawn = False
        for _ in range(50):
            if page.evaluate(LOADED, f'.leaflet-tile-loaded[src^="https://{host}/"]'):
                drawn = True
                break
            page.wait_for_timeout(100)
        ok(drawn, f"the {k} overlay draws its tiles ({host})")

    # the journal's own pictures, data: and blob:, and one from elsewhere
    page.evaluate("""hosts => {
      const d = document.createElement("div"); d.id = "imgt"; document.body.appendChild(d);
      const c = document.createElement("canvas"); c.width = c.height = 2;
      const data = c.toDataURL("image/png");
      d.innerHTML = mdMedia("image", mediaUrl("media/2026/10/a.jpg"), "server") + mdMedia("image", data, "data") +
                    mdMedia("image", "https://pics.example.org/b.png", "elsewhere") +
                    hosts.map(h => mdMedia("image", "https://" + h + "/p.png", "entry")).join("");
      return new Promise(r => c.toBlob(bl => { const i = new Image(); i.className = "blobimg"; i.src = URL.createObjectURL(bl); d.appendChild(i); r(); }));
    }""", ENTRY_HOSTS)
    page.wait_for_timeout(1500)
    ok(page.evaluate(LOADED, f'#imgt img[src^="{perf.BASE}/media/"]') == 1, "a picture from the journal's server (an entry's, a thumbnail's)")
    ok(page.evaluate(LOADED, '#imgt img[src^="data:"]') == 1, "a data: picture")
    for h in ENTRY_HOSTS:
        ok(page.evaluate(LOADED, f'#imgt img[src^="https://{h}/"]') == 1, f"an entry's picture from {h}, inline")
    ok(page.evaluate(LOADED, '#imgt img.blobimg') == 1, "a blob: picture (the chat's, the street photos)")
    ok(page.evaluate("!!document.querySelector('#imgt a.mdimg[href^=\"https://pics.example.org/\"]')"), "a picture from another host: refused, shown as its link")
    ok(not any("pics.example.org" in u for u in asked), "and never requested")
    v = page.evaluate("window.__csp")
    ok([x for x in v if "pics.example.org" in x] and not [x for x in v if "pics.example.org" not in x], "no violation but that one", v)
    ok(not errs, "no page errors", errs[:3])
    b.close()

print(("FAIL: " + str(len(fails))) if fails else "imgcsp: every picture drawn, the stranger refused")
sys.exit(1 if fails else 0)
