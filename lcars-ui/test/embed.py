#!/usr/bin/env python3
"""The embedder's too-large guard (lcars_embed.h, EmbedOne), against a
scratch build and a stand-in embeddings service that refuses what
llama-server refuses: an input over 512 tokens, with its own words,
"input (544 tokens) is too large to process. increase the physical batch
size (current batch size: 512)", as an HTTP 500. The stand-in counts a
token per 1.47 bytes (544 in 800, as entry 3914 did with e5 on
2026-11-02); prose runs ~3.3.

  1. a batch of three: a plain entry, one dense with symbols, and one
     refused at any length. The batch is refused and each is asked alone:
     the plain one embedded as it is; the dense one cut in the proportion
     the refusal named (not halved) and embedded, with a log line; the
     refused one cut twice and then stored with no vector (dim 0, at its
     last_modified_at_utc, so not asked again until it is edited), with
     one log line - three requests for it, not more.
  2. the dense entry alone: the batch of one was that text, so it is not
     sent whole a second time - two requests, the refusal and the cut.

    python3 test/embed.py                 # builds the server first (~30s)
    LCARS_TEST_BIN=/path/to/lcars python3 test/embed.py
"""
import http.server
import json
import os
import pathlib
import sqlite3
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import killclean  # its scratch goes when the run is killed
from api import build
from classified import Server

OLD = "2020-01-01 00:00:00"
LIMIT = 512
fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg, flush=True)
    if not cond:
        fails.append(msg)


def tokens(text):
    if "UNFIT" in text:
        return 600  # over at any length
    return int(len(text.encode()) / 1.47) + 1


class Stand(http.server.BaseHTTPRequestHandler):
    calls = []  # one list of inputs per request
    lock = threading.Lock()

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        texts = body.get("input") or []
        texts = texts if isinstance(texts, list) else [texts]
        with Stand.lock:
            if texts != ["lcars"]:  # the indexer's probe at its start
                Stand.calls.append(texts)
        over = [tokens(t) for t in texts if tokens(t) > LIMIT]
        if over:
            code = 500
            out = {"error": {"code": 500, "type": "server_error",
                             "message": f"input ({over[0]} tokens) is too large to process. increase the "
                                        f"physical batch size (current batch size: {LIMIT})"}}
        else:
            code = 200
            out = {"data": [{"index": i, "embedding": [0.1, 0.2, 0.3, 0.4]} for i in range(len(texts))]}
        raw = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


def singles(word):
    """The lengths of the texts sent alone that hold `word`, in order."""
    return [len(c[0].encode()) for c in Stand.calls if len(c) == 1 and word in c[0]]


def phase(binary, tmp, name, entries, port):
    """A journal of `entries` (title, content), settled long ago, then a
    server with the embedder on until every one has a row. Returns the ids,
    the rows {id: (dim, source_modified)} and the server's log."""
    d = tmp / name
    (d / "media").mkdir(parents=True)
    s = Server(binary, d, log="server-a.log")
    ids = []
    for title, content in entries:
        st, r = s.req("POST", "/entries", {"kind": "note", "title": title, "content": content,
                                           "created_at_utc": OLD, "last_modified_at_utc": OLD})
        assert st in (200, 201), (st, r)
        ids.append(r["id"])
    s.stop()
    Stand.calls.clear()
    s = Server(binary, d, env_extra={"LCARS_EMBED": "1",
                                     "LCARS_EMBED_URL": f"http://127.0.0.1:{port}/v1/embeddings",
                                     "LCARS_EMBED_MODEL": "stand-in"}, log="server-b.log")
    rows = {}
    try:
        for _ in range(150):
            with sqlite3.connect(d / "lcars.db") as db:
                try:
                    rows = {r[0]: (r[1], r[2]) for r in
                            db.execute("SELECT entry_id, dim, source_modified FROM entry_embeddings")}
                except sqlite3.OperationalError:
                    rows = {}
            if all(i in rows for i in ids):
                break
            time.sleep(0.2)
        time.sleep(0.5)  # the log's last lines
    finally:
        s.stop()
    return ids, rows, (d / "server-b.log").read_text(errors="replace")


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-embed-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars"
        build(binary)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_port
    dense = "DENSE {a:[1,2]} https://x.io/?q=1&r=2 " * 40  # ~1500 bytes, cut to 800
    try:
        print("a batch of three: plain, dense, refused at any length")
        ids, rows, log = phase(binary, tmp, "one", [
            ("plain words", "an ordinary day at the gym"),
            ("dense", dense),
            ("UNFIT always", "and a little more besides"),
        ], port)
        plain, den, unfit = ids
        check(all(i in rows for i in ids), f"every entry has a row ({sorted(rows)} of {ids})")
        check(len(Stand.calls[0]) == 3, f"the first request is the batch of three ({len(Stand.calls[0])})")
        check(rows.get(plain, (0,))[0] == 4, "the plain entry has its vector")
        d = singles("DENSE {")
        check(len(d) == 2 and d[0] > 770,
              f"the dense entry is asked whole once, alone, then cut once ({d})")
        want = int(d[0] * LIMIT / tokens("x" * d[0]) * 0.9) if d else 0
        check(len(d) == 2 and abs(d[1] - want) <= 4 and d[1] > d[0] * 0.75,
              f"cut in the refusal's proportion, not halved ({d[1:]} bytes, ~{want} wanted)")
        check(rows.get(den, (0,))[0] == 4, "and embedded")
        check(f"Embed: entry {den} cut to " in log, "the cut is logged with the entry's id")
        u = singles("UNFIT")
        check(len(u) == 3 and u[0] > u[1] > u[2], f"the refused entry is asked three times, shorter each time ({u})")
        check(rows.get(unfit) == (0, OLD),
              f"then stored with no vector at its last edit, so not asked again ({rows.get(unfit)})")
        lines = [l for l in log.splitlines() if f"Embed: entry {unfit} refused" in l]
        check(len(lines) == 1 and "too large" in lines[0], f"one log line says so ({lines})")
        check(len(Stand.calls) == 1 + 1 + 2 + 3,
              f"seven requests in all ({[len(c) for c in Stand.calls]})")

        print("the dense entry alone: a batch of one")
        ids, rows, log = phase(binary, tmp, "two", [("dense", dense)], port)
        n = [len(c[0].encode()) for c in Stand.calls]
        check(len(n) == 2 and n[0] > n[1], f"two requests: refused whole, then the cut, never whole twice ({n})")
        check(rows.get(ids[0], (0,))[0] == 4, "and embedded")
    finally:
        srv.shutdown()
    if fails:
        print(f"\n{len(fails)} of {checks[0]} checks failed; logs in {tmp}")
        sys.exit(1)
    print(f"\nembed: all {checks[0]} checks passed")


if __name__ == "__main__":
    main()
