#!/usr/bin/env python3
# test/axe.py (~40s, no server): axe-core (vendor/axe-core, WCAG 2.2 A and
# AA tags) on the console's screens in headless Chromium against perf.py's
# fake API (docs/design/ui-rules.md, "axe finds nothing"; the analysis of
# 0.321.0, finding 7). The phone's screens at an iPhone's size with touch
# (targets.py's: the list, the reader, the editor, the ⋯ sheet, the filters
# drawer, the month) and the desk's views at 1280x800 (those, a new entry,
# Tasks, Statistics, the chats, the help, the palette, Reports, the graph).
# Every violation fails, but AXE_LEFT's, each named with why it is left; one
# of those that no longer shows fails too (drop it from the list), so the
# list only shrinks. --json FILE writes every screen's violations.
import sys, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import perf
import code_fake
from playwright.sync_api import sync_playwright

# Connected apps (openApps) with one app planted at the list's end (perf.py's
# fake journal has none), dated 2000 so no refresh lists it first: the
# later views read st.all[0] and st.view[0]
# a value's box (docs/design/variables.md): an entry reading a global, an
# undefined name and an error, its first value tapped; rows of low ids, so
# the planner's newest 48 are not among them
VAR_JS = "(async () => { const t = \"2000-01-02 09:00:00\"; if (!st.byId.has(4)) { const b = { created_at_utc: t, last_modified_at_utc: t, done_bool: 0, deleted: 0, value_int: 0, value_float: 0 }; const v = Object.assign({ id: 3, kind: kindOf(\"vars\"), title: \"Vars\", content: \"client:: Acme Ltd\\n\" }, b); const e = Object.assign({}, b, { id: 4, kind: \"personal_log\", title: \"Order\", content: \"Ordered {=value} each for {=client}. {=zzq} {=1/0}\\n\\n\" + \"A line of the entry\\u0027s own text, long enough to wrap on a phone and hold the box over words alone.\\n\\n\".repeat(6), value_float: 79.4 }); st.all.push(e, v); st.byId.set(3, v); st.byId.set(4, e); st.bodyGen++; } closeOv(); select(4); setRead(true); await new Promise(r => setTimeout(r, 300)); document.querySelector(\"#rd_content button.var\").click(); })()"
APPS_JS = "(() => { const t = \"2000-01-01 09:00:00\"; if (!st.byId.has(990001)) { const r = { id: 990001, kind: \"mcp_client\", title: \"Claude (claude.ai)\", content: \"redirect:: claude.ai\\nscopes:: journal.read\\nfirst signed in 2026-11-08 09:00\\n\", created_at_utc: t, last_modified_at_utc: t, done_bool: 0, deleted: 0 }; st.all.push(r); st.byId.set(r.id, r); } openApps(); })()"

AXE = (HERE.parent.parent / "vendor" / "axe-core" / "axe.min.js").read_text()
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
# label in name (WCAG 2.5.3, ui-rules.md "Label in name") is axe's experimental
# rule, off by default: on here, so the names the script sets are held too
RUN = """(tags) => axe.run(document, {runOnly: {type: 'tag', values: tags}, resultTypes: ['violations'],
    rules: {'label-content-name-mismatch': {enabled: true}}})
  .then(r => r.violations.map(v => ({id: v.id, impact: v.impact,
    nodes: v.nodes.map(n => n.target.join(' ') + '  ' + n.html.slice(0, 80))})))"""

# (axe rule, a piece of the node's selector or its markup's start) -> why
# it is left, on every screen; any other node breaking that rule still fails
# the planner's blocks, as targets.py gives them (perf.py's journal has none)
STAR3_JS = "(async () => { sc.mode = '3d'; openStars(); for (let k = 0; k < 300 && !(sc.v3 && !sc.job); k++) await new Promise(r => setTimeout(r, 100)); starSelect(0); })()"
# the time sheet (entry-time-nudge AC-2): the newest row given 09:10-10:00 on
# its written day, read, the sheet up on Start
TIMES_JS = ("(() => { closeOv(); closeEditor(); const r = st.view[0], d = parseUtc(r.created_at_utc); d.setHours(9, 10, 0, 0);"
            " r.start_date = fmtUtc(d); d.setHours(10, 0); r.end_date = fmtUtc(d); select(r.id); setRead(true); openTimes(r); })()")
PLAN_JS = "(() => { const td = calToday(); st.all.slice(0, 48).forEach((e, i) => { const a = calShiftDays(td, (i * 11) % 120 - 30); e.start_date = fmtUtc(calDate(a)); e.end_date = fmtUtc(new Date(calDate(calShiftDays(a, 2 + i % 25)).getTime() + 86399e3)); }); openPlanner(); })()"

AXE_LEFT = {
    ("list", "#rd_content > ul"): "the outline puts a branch in the <ul> after its <li>, not inside it, "
        "so a fold is one sibling rule (renderMd); moving it into the <li> is TODO.md's",
    ("list", "<ul>"): "the same outline in the Day view's entries (its .dbody is the reader's render): a "
        "bare <ul>, the renderer's only one with no class; the same TODO.md item",
    ("label-content-name-mismatch", '<div class="item'): "a list row is a card: its name is its "
        "title, kind and date, never the snippet it also shows (the rule wants every word of it)",
    ("label-content-name-mismatch", '<button type="button" class="chrow'): "a chat's row, the same "
        "card: its name is the chat's, not the avatar's letter, the time and the last line",
    ("label-content-name-mismatch", '<button type="button" class="mcd'): "a month's day shows two "
        "numerals, the date and the count; its name says them as \"Tue 22 Sep 2026 - 7 entries\"",
}

fails, seen, out = [], set(), {}
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

def check(pg, name):
    if not pg.evaluate("typeof axe !== 'undefined'"):
        pg.add_script_tag(content=AXE)
    vs = pg.evaluate(RUN, TAGS)
    out[name] = vs
    bad = 0
    for v in vs:
        left, new = 0, []
        for node in v["nodes"]:
            key = next((k for k in AXE_LEFT if k[0] == v["id"] and k[1] in node), None)
            if key:
                seen.add(key)
                left += 1
            else:
                new.append(node)
        if left:
            print(f"left {v['id']} ({left} nodes, AXE_LEFT)")
        if new:
            bad += len(new)
            print(f"       {v['id']} ({v['impact']}, {len(new)}): {', '.join(new[:4])}")
    ok(not bad, f"rule:axe on {name}: no violation but AXE_LEFT's ({bad} nodes)")

def page(b, vp, touch):
    ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2 if touch else 1)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.route(perf.BASE + "/engineer**", code_fake.serve)
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    return pg

def ev(pg, js, ms=600):
    pg.evaluate(js)
    pg.wait_for_timeout(ms)

# a made-up walk template and a use() button for it in the reader's entry
# (template-calls.md 8.2): its pill measured and checked like any control
WALK = {"id": 990011, "kind": "template", "title": "Walk", "value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0,
        "created_at_utc": "2000-01-01 09:00:00", "last_modified_at_utc": "2000-01-01 09:00:00", "start_date": "", "end_date": "",
        "content": "input:: k choice(walk|bo_walk) \"Kind\" = walk\ninput:: when time \"When\" = now\nkind:: {=k}\nstart:: {=when}\n\n{=when}\n"}
WALK["content_length"] = len(WALK["content"])
USE_LINE = '{=use([[Walk]] as "Bo walk starts", k: bo_walk)}\n\n'
# a made-up template that changes another entry (template-writes.md): its
# check sheet, a change row, a made row and a none-open row with Pick...
CHG = dict(WALK, id=990012, title="Close and note")
rows = perf.journal(400) + [WALK, CHG]
CHG["content"] = ("kind:: note\ntitle:: Handover\nchange:: #%d, done: yes, end: 07:00\n"
                  "change:: latest(kind: zz_none, open: yes, days: 2), end: 07:00\n\nHandover.\n") % rows[3]["id"]
CHG["content_length"] = len(CHG["content"])
CHG_JS = "closeEditor(); useTemplate(st.byId.get(990012))"
# a made-up template made once per project ticked (template-writes.md 2):
# its sheet's choices toggles, two lit
EACH = dict(WALK, id=990013, title="Review per project",
            content="input:: proj choices(alpha|beta|gamma) \"Projects\" = alpha, beta\neach:: proj\nkind:: task\ntitle:: Review {=proj}\n\nx\n")
EACH["content_length"] = len(EACH["content"])
rows.append(EACH)
EACH_JS = "closeOv(); closeEditor(); useTemplate(st.byId.get(990013))"
rows[0]["content"] = USE_LINE + rows[0]["content"]
rows[0]["content_length"] = len(rows[0]["content"].encode())
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    # the phone's six screens, walked as targets.py walks them
    pg = page(b, perf.PHONE, True)
    check(pg, "the phone's list")
    ev(pg, "select(st.view[0].id)", 700)
    ok(pg.locator("#rd_content button.varcall").count() == 1, "the phone's reader holds the use() button")
    check(pg, "the phone's reader")
    ev(pg, TIMES_JS, 700)
    check(pg, "the phone's time sheet")
    ev(pg, VAR_JS, 900)
    check(pg, "the phone's value box")
    ev(pg, "closeOv(); select(st.view[0].id)", 700)
    pg.click("#rwmode button[data-v=edit]")
    pg.wait_for_timeout(500)
    check(pg, "the phone's editor")
    # the receptionist's held changes: the strip over the text (receptionist-console.md C)
    ev(pg, "fdoorHold(); markDirty(false); fdoorHeldNote('text added', null)", 200)
    check(pg, "the phone's editor, the receptionist's strip")
    ev(pg, "fdoor.state = 'listening'; fdoor.line = 'adding a line'; fdoor.auto = 'mini'; fdoorPaint()", 300)
    check(pg, "the phone's editor, the receptionist's chip")
    ev(pg, "fdoor.state = 'off'; fdoor.auto = ''; fdoor.line = ''; fdoorPaint()", 100)
    ev(pg, "fdoorHeldDrop(); setForm(st.sel); setClean()", 100)
    ev(pg, "closeEditor()", 300)
    ev(pg, code_fake.PICKED, 900)
    check(pg, "the phone's code, a line picked")
    ev(pg, code_fake.SHEET, 900)
    check(pg, "the phone's code sheet")
    ev(pg, "codSheetClose(); closeOv()", 300)
    # Number One's question by data (no1-questions-in-chat, AC-2): the card over the box
    for name, js in (("question by data", code_fake.QUESTION), ("approval by data", code_fake.APPROVAL)):
        ev(pg, js, 900)
        check(pg, "the phone's " + name)
        ev(pg, "closeOv()", 300)
    ev(pg, "closeEditor()", 400)
    pg.click("#bMore")
    pg.wait_for_timeout(500)
    check(pg, "the phone's ⋯ sheet")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    pg.click("#bFilters")
    pg.wait_for_timeout(500)
    check(pg, "the phone's filters drawer")
    ev(pg, "closeDrawer()", 300)
    ev(pg, "calOpen('month', dayKey(st.all[0].created_at_utc))", 500)
    check(pg, "the phone's month")
    # the design pass's slice 4: the week and the day in the month's pattern
    ev(pg, "calOpen('week', dayKey(st.all[0].created_at_utc))", 500)
    check(pg, "the phone's week")
    ev(pg, "calOpen('day', dayKey(st.all[0].created_at_utc))", 500)
    check(pg, "the phone's day")
    ev(pg, "closeOv()", 300)
    # the design pass's slice 5: select mode, its actions in the foot
    ev(pg, "pickMode(true); pickToggle(st.view[0].id); pickToggle(st.view[1].id)", 400)
    check(pg, "the phone's select mode")
    ev(pg, "pickMode(false)", 300)
    # the planner (docs/design/planner.md): its bands, blocks and Ahead rows
    ev(pg, PLAN_JS, 900)
    check(pg, "the phone's planner")
    ev(pg, "closeOv()", 300)
    # the pane's states (console-polish, AC-8), on the page it is done with
    ev(pg, perf.PANE_DOWN, 400)
    check(pg, "AC-8: the phone's no-link pane")
    ev(pg, perf.PANE_NEW, 400)
    check(pg, "AC-8: the phone's first-run pane")

    # the desk's views
    pg = page(b, {"width": 1280, "height": 800}, False)
    # console-polish, AC-9 on the desk: a row lent three long tags cuts them
    # with an ellipsis inside the row, its date still on it
    ev(pg, "st.view[0].tags = 'a-rather-long-tag-name,another-long-tag-name,and-a-third-one'; refresh()", 400)
    rt = pg.evaluate("""() => { const i = document.querySelector('#list .item'), m = i.querySelector('.m'), t = m.querySelector('.rtags'),
      d = t.nextElementSibling, R = i.getBoundingClientRect(), T = t.getBoundingClientRect(), D = d.getBoundingClientRect();
      return [T.right <= R.right, getComputedStyle(t).textOverflow, t.scrollWidth > t.clientWidth, D.width > 0 && D.right <= R.right, d.textContent]; }""")
    ok(rt[0] and rt[1] == "ellipsis" and rt[2] and rt[3], f"AC-9: on the desk a row's tags are cut with an ellipsis inside the row, the date still on it: {rt}")
    check(pg, "the desk's list")
    ev(pg, "delete st.view[0].tags; refresh()", 300)
    # AC-5's last sentence, as drawn: a journal with rows keeps its deleted and
    # newest capsules on the desk (a class of theirs once hid them here)
    caps = pg.evaluate("() => [...document.querySelectorAll('#hstat .cap')].map(c => [c.textContent.split(' ').pop() === 'live' ? 'live' : c.textContent.replace(/[0-9]+ /, '').split(' ')[0], c.getClientRects().length > 0])")
    ok([c[0] for c in caps] == ["live", "deleted", "newest"] and all(c[1] for c in caps), f"AC-5: the desk's header shows live, deleted and newest on a journal with rows: {caps}")
    ev(pg, "select(st.view[0].id)", 700)
    check(pg, "the desk's reader")
    pg.click("#rwmode button[data-v=edit]")
    pg.wait_for_timeout(500)
    check(pg, "the desk's editor")
    # the receptionist's held changes: the strip over the text (receptionist-console.md C)
    ev(pg, "fdoorHold(); markDirty(false); fdoorHeldNote('text added', null)", 200)
    check(pg, "the desk's editor, the receptionist's strip")
    ev(pg, "fdoor.state = 'listening'; fdoor.line = 'adding a line'; fdoor.auto = 'mini'; fdoorPaint()", 300)
    check(pg, "the desk's editor, the receptionist's chip")
    ev(pg, "fdoor.state = 'off'; fdoor.auto = ''; fdoor.line = ''; fdoorPaint()", 100)
    ev(pg, "fdoorHeldDrop(); setForm(st.sel); setClean()", 100)
    for name, js, ms in (("new entry", "closeEditor(); newEntry()", 700),
                         ("month", "closeEditor(); calOpen('month', dayKey(st.all[0].created_at_utc))", 600),
                         ("Tasks", "showAs('tasks')", 900), ("Statistics", "showAs('list', { quiet: true }); openStats()", 1200),
                         ("chats", "chatsOpen()", 900), ("help", "openHelp()", 700),
                         ("palette", "openPalette()", 500), ("Reports", "openReports()", 900),
                         ("Connected apps", APPS_JS, 900),
                         ("a value's box", VAR_JS, 900),
                         ("the check sheet", CHG_JS, 700),
                         ("the choices sheet", EACH_JS, 700),
                         ("the time sheet", TIMES_JS, 700),
                         ("graph", "openGraph()", 1500),
                         ("Day view", "openDay(dayKey(st.view[0].created_at_utc))", 900),
                         ("planner", PLAN_JS, 900),
                         ("code's list", code_fake.LIST, 900),
                         ("code's diff, a line picked", code_fake.PICKED, 900),
                         ("code following", code_fake.FOLLOW, 900),
                         ("code's review band", code_fake.REVIEW, 900),
                         ("code's file", code_fake.FILE_JS, 900),
                         ("code's commits", code_fake.COMMITS, 900),
                         ("code's tour", code_fake.TOUR, 900),
                         ("a stop of the tour", code_fake.STOP, 900),
                         ("question by data", code_fake.QUESTION, 900),
                         ("approval by data", code_fake.APPROVAL, 900),
                         ("select mode", "closeOv(); pickMode(true); pickToggle(st.view[0].id); pickToggle(st.view[1].id)", 400),
                         # the pane's states (console-polish, AC-8), last: they redraw the list
                         ("AC-8: the no-link pane", "pickMode(false); " + perf.PANE_DOWN, 400),
                         ("AC-8: the first-run pane", perf.PANE_NEW, 400)):
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        ev(pg, js, ms)
        check(pg, f"the desk's {name}")
    b.close()
    # the star chart in 3D, a star picked, at the phone's size: in a browser
    # of its own with perf.ARGS3D (targets.py says why)
    b = p.chromium.launch(args=perf.ARGS3D)
    pg = page(b, perf.PHONE, True)
    ev(pg, STAR3_JS, 300)
    check(pg, "the phone's star chart in 3D")
    b.close()

for k in sorted(set(AXE_LEFT) - seen):
    ok(False, f"AXE_LEFT's {k} no longer shows: drop it from the list")
ok(not errs, f"no page errors: {errs[:3]}")
if "--json" in sys.argv:
    pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))
n = sum(len(v["nodes"]) for vs in out.values() for v in vs)
print(f"axe: {sum(len(vs) for vs in out.values())} violations, {n} nodes on {len(out)} screens")
print(f"axe: {len(fails)} failures")
sys.exit(1 if fails else 0)
