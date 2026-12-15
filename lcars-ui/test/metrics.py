#!/usr/bin/env python3
"""GET /metrics, end to end: the readings in Prometheus' text format.

lcars_metrics.h answers the Grafana Alloy on the VPS with the latest reading
of each kind, when it was measured, and the live entries per kind. This
drives a scratch build of the real server over an empty database and checks:

  1. a reading is what index.html's reading() calls one: value_float, else
     value_int, else a title opening with a zero; deleted rows and rows
     with no number are not; the latest is the newest created_at_utc;
  2. lcars_reading_timestamp_seconds is that row's created_at_utc;
  3. lcars_entries_total counts live rows of every kind, readings or not;
  4. the text parses as Prometheus' exposition format: label values
     escaped, every metric's samples together under its # TYPE;
  5. loopback needs no password; another address of this box does
     (skipped when it has none), a wrong one is 401; POST is 405;
  6. the crew's file (scripts/eng_metrics.py's metrics.prom) appended as it
     stands under lcars_eng_metrics_timestamp_seconds, its mtime: missing
     (nothing appended, no timestamp), present, stale, without its final
     newline, over the size cap (skipped), LCARS_ENG_METRICS="" (off); and
     a real render of eng_metrics.py passing through intact;
  7. the server's own requests (docs/ops/http-metrics.md), between the two:
     every series declared with its type, a request counted under its
     route, method and status, the histogram's buckets cumulative and the
     one a request took moving, an unknown path as route "other", a 401
     counted (route "unauthorized", lcars_http_auth_failures_total), a
     refused connection, build_info and the start time - and the
     cardinality bounded: a stranger's and the owner's random paths and
     methods add no label value outside the fixed lists.

    python3 test/metrics.py            # builds the server first (~30s)
    LCARS_TEST_BIN=/path/to/lcars python3 test/metrics.py

Nothing here touches the journal or a running server.
"""
import base64
import calendar
import http.client
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import killclean  # its scratch goes when the run is killed
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from caldav import build, free_port  # noqa: E402

USER, PASS = "t", "t"

fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def lan_address():
    """An address of this box that is not loopback, or None."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # TEST-NET: nothing is sent
            ip = s.getsockname()[0]
    except OSError:
        return None
    return None if ip.startswith("127.") else ip


class Server:
    def __init__(self, binary, tmp, eng=None):
        self.port = free_port()
        # never the box's own crew file (~/.local/state/lcars-eng): a scratch path
        env = dict(os.environ, LCARS_EMBED="0", LCARS_CHAT="0", LCARS_BIND="0.0.0.0",
                   LCARS_AUTH_USER=USER, LCARS_AUTH_PASS=PASS,
                   LCARS_ENG_METRICS=str(tmp / "eng.prom") if eng is None else eng)
        for k in ("LCARS_NO1_USER", "LCARS_NO1_PASS", "LCARS_CREW_USER",
                  "LCARS_CREW_PASS", "LCARS_ENGINEER", "DEEPGRAM_API_KEY"):
            env.pop(k, None)
        self.log = open(tmp / "server.log", "a")
        pre = ["stdbuf", "-oL", "-eL"] if shutil.which("stdbuf") else []
        self.proc = killclean.child(subprocess.Popen(pre + [str(binary), "--http-only", "--port", str(self.port)],
                                                     cwd=tmp, env=env, stdout=self.log,
                                                     stderr=subprocess.STDOUT))
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
                return
            except OSError:
                time.sleep(0.1)
        sys.exit("metrics: the scratch server did not come up; see " + str(tmp / "server.log"))

    def req(self, method, path, body=None, auth=(USER, PASS), host="127.0.0.1"):
        c = http.client.HTTPConnection(host, self.port, timeout=10)
        h = {}
        if auth:
            h["Authorization"] = "Basic " + base64.b64encode(
                f"{auth[0]}:{auth[1]}".encode()).decode()
        if body is not None:
            h["Content-Type"] = "application/json"
            body = json.dumps(body).encode()
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        text = r.read().decode()
        ctype = r.getheader("Content-Type", "")
        c.close()
        return r.status, text, ctype

    def make(self, **row):
        st, text, _ = self.req("POST", "/entries", row)
        assert st in (200, 201), (st, text)
        return json.loads(text)["id"]

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


LINE = re.compile(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)\{kind="((?:[^"\\\n]|\\[\\"n])*)"\} (\S+)$')


def parse(text):
    """{metric: {kind: value}}, failing a check on any line the text format
    does not allow, or on a metric whose samples are not together."""
    out, seen, current = {}, [], None
    for line in text.splitlines():
        if line.startswith("# HELP "):
            continue
        if line.startswith("# TYPE "):
            _, _, name, typ = line.split(" ", 3)
            check(typ == "gauge", f"{name} is a gauge")
            check(name not in seen, f"{name} has one # TYPE")
            seen.append(name)
            current = name
            out[name] = {}
            continue
        m = LINE.match(line)
        check(m is not None, f"a sample line parses: {line!r}")
        if not m:
            continue
        name, kind, value = m.groups()
        check(name == current, f"{name}'s samples sit under its own # TYPE")
        kind = re.sub(r'\\(.)', lambda g: {"n": "\n"}.get(g.group(1), g.group(1)), kind)
        check(kind not in out.setdefault(name, {}), f"one {name} per kind ({kind!r})")
        out[name][kind] = float(value)
    return out


ENG_TS = "# HELP lcars_eng_metrics_timestamp_seconds"
HTTP_TS = "# HELP lcars_http_requests_total"


def journal_part(text):
    """The journal's own numbers: everything before the server's and the
    crew's."""
    return text.split(HTTP_TS, 1)[0].split(ENG_TS, 1)[0]


def http_part(text):
    """The server's own numbers: after the journal's, before the crew's."""
    check(HTTP_TS in text, "the server's request metrics are there")
    return HTTP_TS + text.split(HTTP_TS, 1)[1].split(ENG_TS, 1)[0] if HTTP_TS in text else ""


def eng_part(text):
    """(timestamp, the file as appended) or (None, None) when nothing was."""
    if ENG_TS not in text:
        return None, None
    rest = text.split(ENG_TS, 1)[1].split("\n", 3)
    ok = (len(rest) == 4 and rest[0].endswith("written.")
          and rest[1] == "# TYPE lcars_eng_metrics_timestamp_seconds gauge")
    m = re.match(r"^lcars_eng_metrics_timestamp_seconds (\d+)$", rest[2]) if ok else None
    check(m is not None, "the timestamp: HELP, TYPE gauge, one sample")
    return (int(m.group(1)) if m else None), (rest[3] if m else "")


def eng_checks(s, tmp):
    print("\nthe crew's file")
    eng = tmp / "eng.prom"
    st, text, _ = s.req("GET", "/metrics", auth=None)
    check(st == 200 and ENG_TS not in text and "lcars_eng" not in text,
          "missing: nothing appended, no timestamp")
    body = ("# HELP lcars_seat_held 1 while someone holds the seat.\n# TYPE lcars_seat_held gauge\n"
            "lcars_seat_held 1\n")
    eng.write_text(body)
    stamp = int(time.time()) - 7
    os.utime(eng, (stamp, stamp))
    st, text, _ = s.req("GET", "/metrics", auth=None)
    ts, got = eng_part(text)
    check(st == 200 and ts == stamp, f"present: the timestamp is the file's mtime ({ts} vs {stamp})")
    check(got == body and text.endswith(body), "the file appended verbatim, at the end")
    parse(journal_part(text))  # the journal's part still parses on its own
    old = stamp - 3 * 86400
    os.utime(eng, (old, old))
    ts, got = eng_part(s.req("GET", "/metrics", auth=None)[1])
    check(ts == old and got == body, "stale: its age shows (the old mtime), the values still there")
    eng.write_text(body.rstrip("\n"))
    text = s.req("GET", "/metrics", auth=None)[1]
    check(text.endswith(body), "a file without its last newline is given one")
    eng.write_text("x" * (256 * 1024 + 1))
    st, text, _ = s.req("GET", "/metrics", auth=None)
    check(st == 200 and ENG_TS not in text and "xxx" not in text, "over 256KB: skipped, not cut")
    eng.write_text("y" * (256 * 1024 - 1) + "\n")
    st, text, _ = s.req("GET", "/metrics", auth=None)
    check(st == 200 and text.endswith("y\n") and text.count("y") >= 256 * 1024 - 1,
          "a file at the cap is appended whole")
    eng.unlink()
    check(ENG_TS not in s.req("GET", "/metrics", auth=None)[1], "deleted again: nothing appended")

    # a real render, through the server
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts"))
    import eng_metrics as M
    with M.changing(str(tmp / "state")) as m:
        M.inc(m, "lcars_jobs_total", "passed")
        M.observe(m, "lcars_task_seconds", 1500)
        M.gauge(m, "lcars_engineer_ctx_tokens", {"sato-c31": 120000})
    real = (tmp / "state" / "metrics" / "metrics.prom").read_text()
    eng.write_text(real)
    ts, got = eng_part(s.req("GET", "/metrics", auth=None)[1])
    check(got == real and 'lcars_jobs_total{outcome="passed"} 1\n' in got
          and 'lcars_task_seconds_bucket{le="1800"} 1\n' in got,
          "eng_metrics.py's render passes through intact")
    eng.unlink()


HTTP_TYPES = {
    "lcars_http_requests_total": "counter",
    "lcars_http_request_seconds": "histogram",
    "lcars_http_in_flight": "gauge",
    "lcars_http_connections_open": "gauge",
    "lcars_http_connections_refused_total": "counter",
    "lcars_http_auth_failures_total": "counter",
    "lcars_build_info": "gauge",
    "lcars_process_start_time_seconds": "gauge",
}
LES = ["0.001", "0.0025", "0.005", "0.01", "0.025", "0.05", "0.1", "0.25", "0.5",
       "1", "2.5", "5", "10", "30", "+Inf"]
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "PROPFIND",
           "REPORT", "MKCALENDAR", "other"}
SAMPLE = re.compile(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{([^}]*)\})? (\S+)$')
LABEL = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:[^"\\\n]|\\[\\"n])*)"(?:,|$)')


def parse_http(text):
    """({name: type}, {name: {frozenset(labels.items()): value}}) of the
    server's section; one check per scrape, naming every line the text
    format does not allow, a sample outside its family's # TYPE, a family
    typed twice or a label set given twice."""
    out, types, current, bad = {}, {}, None, []
    for line in text.splitlines():
        if line.startswith("# HELP "):
            continue
        if line.startswith("# TYPE "):
            _, _, name, typ = line.split(" ", 3)
            if name in types:
                bad.append(f"{name} typed twice")
            types[name], current = typ, name
            continue
        m = SAMPLE.match(line)
        if not m:
            bad.append(f"not a sample: {line!r}")
            continue
        name, labels, value = m.groups()
        fam = name
        if types.get(current) == "histogram":
            fam = re.sub(r"_(bucket|sum|count)$", "", name)
        if fam != current:
            bad.append(f"{name} outside its # TYPE ({current})")
        pairs = LABEL.findall(labels or "")
        if ",".join(f'{k}="{v}"' for k, v in pairs) != (labels or ""):
            bad.append(f"{name}'s labels: {labels!r}")
        key = frozenset(pairs)
        if key in out.setdefault(name, {}):
            bad.append(f"{name}{{{labels}}} twice")
        out[name][key] = float(value)
    check(not bad, "the server's section parses as the text format"
          + (": " + "; ".join(bad[:5]) if bad else ""))
    return types, out


def lab(**kw):
    return frozenset(kw.items())


def scrape(s):
    st, text, _ = s.req("GET", "/metrics", auth=None)
    assert st == 200, st
    return parse_http(http_part(text)), text


def http_checks(s, binary, started):
    print("\nthe server's requests")
    (types, m), _ = scrape(s)
    for name, typ in HTTP_TYPES.items():
        check(types.get(name) == typ, f"{name} declared, a {typ} ({types.get(name)})")
    one = lambda name: next(iter(m.get(name, {}).values()), None)  # noqa: E731
    check(one("lcars_http_in_flight") is not None and one("lcars_http_in_flight") >= 1,
          f"in flight: this scrape at least ({one('lcars_http_in_flight')})")
    check((one("lcars_http_connections_open") or 0) >= 1,
          f"connections open: this one at least ({one('lcars_http_connections_open')})")
    out = subprocess.run([str(binary), "version"], capture_output=True, text=True).stdout.split()
    version = out[1] if len(out) > 1 else "?"
    check(m.get("lcars_build_info") == {lab(version=version): 1.0},
          f"build_info: version {version}, value 1 ({m.get('lcars_build_info')})")
    st_ = one("lcars_process_start_time_seconds") or 0
    check(started - 2 <= st_ <= time.time() + 1,
          f"the start time is this server's ({st_} vs {started:.0f})")

    def req_count(m, **kw):
        return m.get("lcars_http_requests_total", {}).get(lab(**kw), 0)

    def hist(m, route, method):
        b = m.get("lcars_http_request_seconds_bucket", {})
        return [b.get(lab(route=route, method=method, le=le), 0) for le in LES]

    # a request counted, and its bucket moving
    s.make(kind="metrics_probe", title="one")
    (_, m1), _ = scrape(s)
    before = hist(m, "entries", "POST")
    after = hist(m1, "entries", "POST")
    check(req_count(m1, route="entries", method="POST", status="200")
          == req_count(m, route="entries", method="POST", status="200") + 1,
          "POST /entries counted once: route entries, method POST, status 200")
    check(after == sorted(after), f"the buckets are cumulative ({after})")
    check(after[-1] == before[-1] + 1, "the +Inf bucket moved by one")
    cnt = m1.get("lcars_http_request_seconds_count", {}).get(lab(route="entries", method="POST"))
    check(cnt == after[-1], f"_count equals the +Inf bucket ({cnt})")
    check(after[LES.index("1")] == before[LES.index("1")] + 1,
          "a create lands under a second (le=1 moved)")
    total = m1.get("lcars_http_request_seconds_sum", {}).get(lab(route="entries", method="POST"), 0)
    check(0 < total < 5, f"_sum is seconds ({total})")
    every = set(m1.get("lcars_http_request_seconds_bucket", {}))
    les = {dict(k)["le"] for k in every}
    check(les <= set(LES) and les == set(LES), f"exactly the order's buckets ({sorted(les)})")

    # a slow one: the request takes as long as its body takes to arrive
    # (proc counts from the first byte), so a body sent 0.3 s late lands
    # in the 0.5 bucket and not the 0.25
    c = socket.create_connection(("127.0.0.1", s.port))
    body = json.dumps({"kind": "metrics_probe", "title": "slow"}).encode()
    auth = base64.b64encode(f"{USER}:{PASS}".encode()).decode()
    c.sendall((f"POST /entries HTTP/1.1\r\nHost: x\r\nAuthorization: Basic {auth}\r\n"
               f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n"
               "Connection: close\r\n\r\n").encode())
    time.sleep(0.3)
    c.sendall(body)
    c.recv(4096)
    c.close()
    (_, m2), _ = scrape(s)
    h2 = hist(m2, "entries", "POST")
    check(h2[LES.index("0.25")] == after[LES.index("0.25")]
          and h2[LES.index("0.5")] == after[LES.index("0.5")] + 1,
          f"a 0.3 s request: le=0.5 moved, le=0.25 did not ({after} -> {h2})")

    # unknown paths and methods, with the password
    token = "zz9plural" + str(os.getpid())
    st, _, _ = s.req("GET", f"/{token}/42")
    check(st == 404, "an unknown path is 404")
    s.req("BREW", "/entries")
    # and a stranger's, with none: refused before any route
    fails0 = (one("lcars_http_auth_failures_total") or 0)
    st, _, _ = s.req("GET", f"/{token}/secret", auth=None)
    check(st == 401, "no password: 401")
    s.req("GET", "/entries", auth=(USER, "wrong"))
    s.req("POST", "/titler/1")
    (_, m3), text3 = scrape(s)
    check(any("titler" in str(k) for k in m3.get("lcars_http_requests_total", {})),
          "a suggestion asked for counted as route titler, the id in no label")
    check(req_count(m3, route="other", method="GET", status="404")
          == req_count(m2, route="other", method="GET", status="404") + 1,
          "the unknown path counted as route other")
    check(req_count(m3, route="entries", method="other", status="405") >= 1,
          "an unknown method counted as method other")
    check(req_count(m3, route="unauthorized", method="GET", status="401")
          == req_count(m2, route="unauthorized", method="GET", status="401") + 2,
          "the two 401s counted as route unauthorized, whatever the path")
    a3 = next(iter(m3["lcars_http_auth_failures_total"].values()))
    check(a3 == fails0 + 2, f"lcars_http_auth_failures_total moved by two ({fails0} -> {a3})")
    check(token not in text3 and "BREW" not in text3, "nothing a client typed is a label")

    # the cardinality: a scan of random paths and methods, both ways, adds
    # at most a series per method and route it can reach (other, caldav for
    # PROPFIND, unauthorized); and a second scan of other paths adds none
    def nseries(m):
        return (len(m["lcars_http_requests_total"])
                + len(m["lcars_http_request_seconds_count"]))

    def scan(tag):
        for i in range(60):
            meth = ["GET", "POST", "DELETE", f"X{i}", "PROPFIND"][i % 5]
            s.req(meth, f"/{tag}{i}/{token}?q={i}", auth=None if i % 2 else (USER, PASS))
        return scrape(s)

    series0 = nseries(m3)
    (_, m4), _ = scan("scan")
    series1 = nseries(m4)
    (_, m4), text4 = scan("sweep")
    check(series1 - series0 <= 2 * 3 * len(METHODS),
          f"60 random requests added {series1 - series0} series (at most a few per method)")
    check(nseries(m4) == series1,
          f"60 more on other paths added none ({series1} -> {nseries(m4)})")
    labels = {dict(k).get("route") for k in m4["lcars_http_requests_total"]}
    check(all(re.fullmatch(r"[a-z_]+", r or "") for r in labels), f"every route a name ({labels})")
    meths = {dict(k)["method"] for k in m4["lcars_http_requests_total"]}
    check(meths <= METHODS, f"every method from the list ({meths})")
    check(token not in text4 and "scan" not in text4 and "sweep" not in text4, "no scanned path in the text")

    # a refused connection: every slot mid-request (half a header each, so
    # none is idle to give up), then one more
    held = []
    try:
        for _ in range(64):
            h = socket.create_connection(("127.0.0.1", s.port))
            h.sendall(b"GET /health HTTP/1.1\r\n")
            held.append(h)
        time.sleep(0.3)
        extra = socket.create_connection(("127.0.0.1", s.port))
        extra.settimeout(5)
        got = extra.recv(100)
        extra.close()
        check(got.startswith(b"HTTP/1.1 503"), f"the 65th connection refused ({got[:20]!r})")
    finally:
        for h in held:
            h.close()
    for _ in range(50):
        try:
            (_, m5), _ = scrape(s)
            break
        except (AssertionError, OSError):
            time.sleep(0.1)
    r5 = next(iter(m5["lcars_http_connections_refused_total"].values()))
    check(r5 == 1, f"lcars_http_connections_refused_total is 1 ({r5})")


def dashboard_checks():
    """docs/ops/grafana-http-dashboard.json: it parses, and every metric its
    panels and annotations ask for is one the server exports."""
    print("\nthe dashboard")
    path = pathlib.Path(__file__).resolve().parents[2] / "docs/ops/grafana-http-dashboard.json"
    d = json.loads(path.read_text())
    exprs = [t["expr"] for p in d["panels"] for t in p["targets"]]
    exprs += [a["expr"] for a in d["annotations"]["list"]]
    names = {re.sub(r"_(bucket|sum|count)$", "", n)
             for e in exprs for n in re.findall(r"\blcars_[a-z_]+", e)}
    check(names and names <= set(HTTP_TYPES), f"every metric it queries is exported ({sorted(names - set(HTTP_TYPES))} not)")
    check(all('job="lcars"' in e for e in exprs), "every query is the lcars job's")
    ids = [p["id"] for p in d["panels"]]
    check(len(ids) == len(set(ids)), f"{len(ids)} panels, each id once")


def utc(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M:%S"))


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-metrics-"))
    dashboard_checks()
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars"
        build(binary)
    started = time.time()
    s = Server(binary, tmp)
    try:
        print("\nempty journal")
        eng_checks(s, tmp)

        st, text, ctype = s.req("GET", "/metrics", auth=None)
        check(st == 200, "GET /metrics answers 200 on an empty journal")
        check(ctype.startswith("text/plain; version=0.0.4"), f"the text format's type ({ctype})")
        m = parse(journal_part(text))
        check(m.get("lcars_reading") == {} and m.get("lcars_reading_timestamp_seconds") == {}
              and "lcars_entries_total" in m, "no readings, but every metric declared")
        # a new database holds no row (InitDB plants no seed)
        seeded = m.get("lcars_entries_total", {})
        check(seeded == {}, f"no row counted on a new journal ({seeded})")

        print("\nreadings")
        s.make(kind="sleep", title="7h 06m", value_float=7.1,
               created_at_utc="2026-10-10 05:00:00")
        s.make(kind="sleep", title="6h 18m", value_float=6.3,
               created_at_utc="2026-10-12 05:30:00")  # the latest
        s.make(kind="sleep", title="5h", value_float=5.0,
               created_at_utc="2026-10-11 05:00:00")  # newer id, older time
        late = s.make(kind="sleep", title="9h", value_float=9.0,
                      created_at_utc="2026-10-13 05:00:00")
        s.req("DELETE", f"/entries/{late}")                # deleted: not a reading
        s.make(kind="vocab", title="perete", value_int=211,
               created_at_utc="2026-10-12 10:00:00")
        s.make(kind="vocab", title="ulei", value_int=212,
               created_at_utc="2026-10-12 10:00:00")       # tie: the higher id
        s.make(kind="coffee", title="0", created_at_utc="2026-10-01 08:00:00")
        s.make(kind="coffee", title="2 cups", value_int=2,
               created_at_utc="2026-09-30 08:00:00")
        s.make(kind="coffee", title="0 today", created_at_utc="2026-10-02 08:00:00")
        s.make(kind="coffee", title="05 o'clock", created_at_utc="2026-10-03 08:00:00")
        s.make(kind="journal", title="no number here")
        s.make(kind="journal", title="0x not a zero reading")
        s.make(kind='we"ird\\kind', title="1", value_int=1,
               created_at_utc="2026-10-05 08:00:00")
        s.make(kind="", title="no kind", value_float=-2.5,
               created_at_utc="2026-10-06 08:00:00")
        # an open question's value_int is the page's snooze mark
        # (docs/design/questions.md, "Later"), never a reading: the logins'
        # reminders under the task kind are left out; another list is not
        s.make(kind="task_no1", title="Rename it?", content="Q1", value_int=3,
               start_date="2099-01-01 09:00:00", end_date="2099-01-01 09:00:00",
               created_at_utc="2026-10-07 08:00:00")
        s.make(kind="task_crew_social", title="2 new comments", value_int=5,
               created_at_utc="2026-10-07 08:00:00")
        s.make(kind="task_errands", title="eggs", value_int=12,
               created_at_utc="2026-10-07 08:00:00")

        st, text, _ = s.req("GET", "/metrics", auth=None)
        check(st == 200, "GET /metrics answers 200")
        m = parse(journal_part(text))
        r, t, n = m["lcars_reading"], m["lcars_reading_timestamp_seconds"], m["lcars_entries_total"]
        check(r.get("sleep") == 6.3, f"sleep: the newest created_at_utc ({r.get('sleep')})")
        check(t.get("sleep") == utc("2026-10-12 05:30:00"), "sleep: its measurement time")
        check("lcars_reading{kind=\"sleep\"} 6.3\n" in text,
              "a float-stored 6.3 is written 6.3, not 6.300000190734863")
        check(r.get("vocab") == 212, "vocab: value_int, the higher id on a tie")
        check(r.get("coffee") == 0, "coffee: a zero title is a reading of 0")
        check(t.get("coffee") == utc("2026-10-02 08:00:00"),
              "coffee: '0 today' is the latest zero, \"05 o'clock\" is not one")
        check("journal" not in r, "rows with no number are not readings")
        check(r.get('we"ird\\kind') == 1, "a kind with a quote and a backslash, escaped")
        check(r.get("") == -2.5, "a reading with no kind, under kind=\"\"")
        check("task_no1" not in r and "task_crew_social" not in r
              and "task_no1" not in t and "task_crew_social" not in t,
              "AC-5: a question's snooze mark (task_no1, task_crew_*) is no reading")
        check(r.get("task_errands") == 12, "another task list's value_int still is")
        for k, c in seeded.items():
            n[k] = n.get(k, 0) - c
            if n[k] == 0:
                del n[k]
        check(n == {"sleep": 3, "vocab": 2, "coffee": 4, "journal": 2,
                    'we"ird\\kind': 1, "": 1, "task_no1": 1,
                    "task_crew_social": 1, "task_errands": 1},
              f"lcars_entries_total counts live rows per kind ({n})")

        print("\nwho may read it")
        check(s.req("POST", "/metrics", {})[0] == 405, "POST /metrics is 405")
        lan = lan_address()
        if lan is None:
            print("  skip no address but loopback on this box")
        else:
            check(s.req("GET", "/metrics", auth=None, host=lan)[0] == 401,
                  f"from {lan} without a password: 401")
            check(s.req("GET", "/metrics", auth=(USER, "wrong"), host=lan)[0] == 401,
                  "a wrong password: 401")
            check(s.req("GET", "/metrics", host=lan)[0] == 200, "the password: 200")
        http_checks(s, binary, started)
    finally:
        s.stop()
    print("\nLCARS_ENG_METRICS set empty")
    (tmp / "eng.prom").write_text("lcars_seat_held 1\n")
    off = Server(binary, tmp, eng="")
    try:
        check(ENG_TS not in off.req("GET", "/metrics", auth=None)[1], "turned off: nothing appended")
    finally:
        off.stop()
    if fails:
        print(f"\nmetrics: {len(fails)} of {checks[0]} checks failed; server log in {tmp}")
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nmetrics: all {checks[0]} checks passed")


if __name__ == "__main__":
    main()
