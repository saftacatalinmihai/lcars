"""A routine's script (docs/design/routines.md section 5, slice C): the reviewed
scripts in scripts/routines/, their manifests, and one run of one under a
transient systemd scope. Imported by routines.py; never run by itself.

**The captain's rule** (3.0, Q1 and Q5): a check the built-in sensors cannot
do is a script an engineer writes once, on Number One's order, reviewed and
deployed like any code; every run of it after that is plain code, no model.
Nothing typed in an entry becomes code: an entry names a script and fills the
arguments its manifest declares, and that is all it can do.

A script is `scripts/routines/<name>.py` (or `.sh`) with a manifest at its head:

    # routine-script: price-watch
    # does: one item when a shop's price is under a threshold
    # args: url=https-url host:shop.example.net|shop.example.org, field=word, below=number 0..100000
    # env: none
    # timeout: 30
    # memory: 128M
    # writes: none
    # output: items

- the name a bare slug, the file in the checkout's git and unchanged from
  HEAD (`git ls-files`, `git diff HEAD`: a file dropped or edited on the box
  is not a script), not a symlink, `heavy` refused;
- each value checked against its declared type, and refused if it starts
  with `-` (a value made a flag), if undeclared or if missing;
- run as argv, never a shell: [python3, -I, <path>, --name, value, ...],
  each value its own word; from an empty scratch directory, the environment
  PATH, LANG, TZ, HOME and TMPDIR (the scratch dir) and only the names its
  `env:` lists, read from ~/.env (never an LCARS_ name: no login, no token,
  so a script cannot read a Secret entry or write one);
- in `systemd-run --user --scope` with MemoryMax (no swap), RuntimeMaxSec,
  a low CPUWeight, TasksMax, under `setpriv --no-new-privs`; stdout and
  stderr each capped at 64 KB by RLIMIT_FSIZE (the files they go to are
  outside its directory); with no user manager to make the scope, it is
  refused, never run uncapped.

`output: items` prints one JSON object per line ({key, title, link, text, at,
value}): the routine's sensor. `output: value` prints one value: a sensor of
one item, `changed` by default, like a page's. `output: report` prints text:
a `do:: script` action, its words in the run's entry. Every word of it is then
the routine's as a sensor's are: defused where it lands, capped, its failures
counted to the pause (routines.py).
"""

import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.join(HERE, "routines")    # a test points it at a scratch repo

NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
ARG_NAME_RE = re.compile(r"[a-z][a-z0-9_]{0,20}")
ENV_NAME_RE = re.compile(r"[A-Z][A-Z0-9_]{0,40}")
WORD_RE = re.compile(r"[a-z0-9_-]{1,40}")
NUMBER_RE = re.compile(r"-?\d{1,12}(?:\.\d{1,6})?")
HOST_RE = re.compile(r"[a-z0-9.-]{1,253}")
MANIFEST_KEYS = {"routine-script", "does", "args", "env", "timeout", "memory", "writes", "output"}
OUTPUTS = {"items", "value", "report"}
OUT_CAP = 64 * 1024
MAX_TIMEOUT = 60                 # inside the crew lock's turn of a five-minute tick
MEM_RANGE = (16, 512)            # MB
MAX_ARGS = 8
MAX_VALUE = 500
MAX_ITEMS = 200
STDERR_KEEP = 600
# never handed to a script whatever its manifest says: the logins and tokens
# that would reach the journal or a model
ENV_NEVER = re.compile(r"^(LCARS_|ANTHROPIC|CLAUDE)")
BASE_PATH = "/usr/local/bin:/usr/bin:/bin"


class ScriptRefused(Exception):
    """A script, a manifest or a value this runner will not run: said in the run."""


# ---- the manifest ------------------------------------------------------------------

def path_of(name):
    """The committed file for `name`, or ScriptRefused."""
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        raise ScriptRefused(f"script {str(name)[:40]!r} is not a script's name (a-z, 0-9, -)")
    found = [os.path.join(SCRIPTS_DIR, name + ext) for ext in (".py", ".sh")
             if os.path.lexists(os.path.join(SCRIPTS_DIR, name + ext))]
    if not found:
        raise ScriptRefused(f"script {name} is not in scripts/routines/")
    if len(found) > 1:
        raise ScriptRefused(f"script {name} is both a .py and a .sh: one only")
    p = found[0]
    if os.path.islink(p) or not os.path.isfile(p):
        raise ScriptRefused(f"script {name} is not a plain file")
    committed(p)
    return p


def committed(p):
    """The file is in git and unchanged from HEAD, staged or not: a file put
    on the box by hand, or edited there, is never run (Q5: reviewed code only)."""
    d, base = os.path.dirname(p), os.path.basename(p)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        tracked = subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", "--", base],
                                 capture_output=True, text=True, timeout=10, env=env)
        clean = subprocess.run(["git", "-C", d, "diff", "--quiet", "HEAD", "--", base],
                               capture_output=True, text=True, timeout=10, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        raise ScriptRefused(f"git could not say whether {base} is committed ({type(e).__name__})")
    if tracked.returncode != 0:
        raise ScriptRefused(f"script {base} is not committed: only reviewed scripts run")
    if clean.returncode != 0:
        raise ScriptRefused(f"script {base} differs from what is committed: only reviewed scripts run")


def read_manifest(p):
    """The `# key: value` lines at the file's head (after a #! line), to the
    first line that is not a comment."""
    m = {}
    with open(p, encoding="utf-8") as f:
        for n, line in enumerate(f):
            if n == 0 and line.startswith("#!"):
                continue
            if not line.startswith("#"):
                break
            k, sep, v = line[1:].strip().partition(":")
            k = k.strip().lower()
            if sep and re.fullmatch(r"[a-z-]{2,20}", k):
                if k in m:
                    raise ScriptRefused(f"its manifest says {k}: twice")
                m[k] = v.strip()
            if n > 40:
                break
    return m


def parse_type(name, t):
    t = t.strip()
    kind, _, rest = t.partition(" ")
    rest = rest.strip()
    if kind == "number":
        mm = re.fullmatch(r"(-?\d+(?:\.\d+)?)\.\.(-?\d+(?:\.\d+)?)", rest)
        if not mm:
            raise ScriptRefused(f"its manifest's {name}=number needs lo..hi")
        return {"type": "number", "lo": float(mm.group(1)), "hi": float(mm.group(2))}
    if kind == "https-url":
        mm = re.fullmatch(r"host:([a-z0-9.|-]+)", rest)
        hosts = mm.group(1).split("|") if mm else []
        if not hosts or not all(HOST_RE.fullmatch(h) and "." in h for h in hosts):
            raise ScriptRefused(f"its manifest's {name}=https-url needs host:a|b")
        return {"type": "https-url", "hosts": hosts}
    if kind == "word" and not rest:
        return {"type": "word"}
    if kind == "choice":
        opts = rest.split("|")
        if not rest or not all(WORD_RE.fullmatch(o) for o in opts):
            raise ScriptRefused(f"its manifest's {name}=choice needs a|b|c")
        return {"type": "choice", "options": opts}
    raise ScriptRefused(f"its manifest's {name}={t[:30]!r}: number, https-url, word or choice")


def manifest_of(name):
    """{name, path, does, args: {name: type}, env, timeout, memory, output}
    of a committed script, every field checked; ScriptRefused says why not."""
    p = path_of(name)
    m = read_manifest(p)
    if m.get("routine-script") != name:
        raise ScriptRefused(f"script {name}: its manifest's routine-script: is {m.get('routine-script')!r}")
    if "heavy" in m:
        raise ScriptRefused(f"script {name} is heavy: a routine runs on the tick, never on the cores' line")
    extra = set(m) - MANIFEST_KEYS
    if extra:
        raise ScriptRefused(f"script {name}: its manifest has {', '.join(sorted(extra))}, which this runner does not know")
    if not m.get("does"):
        raise ScriptRefused(f"script {name}: its manifest says nothing under does:")
    args = {}
    spec = (m.get("args") or "none").strip()
    if spec != "none":
        for part in spec.split(","):
            an, eq, t = part.strip().partition("=")
            if not eq or not ARG_NAME_RE.fullmatch(an):
                raise ScriptRefused(f"script {name}: its manifest's args: {part.strip()[:40]!r} is name=type")
            if an in args:
                raise ScriptRefused(f"script {name}: its manifest declares {an} twice")
            args[an] = parse_type(an, t)
        if len(args) > MAX_ARGS:
            raise ScriptRefused(f"script {name}: at most {MAX_ARGS} arguments")
    env = []
    es = (m.get("env") or "none").strip()
    if es != "none":
        for e in (x.strip() for x in es.split(",")):
            if not ENV_NAME_RE.fullmatch(e):
                raise ScriptRefused(f"script {name}: its env: {e[:40]!r} is not a variable's name")
            if ENV_NEVER.match(e) or e in ("PATH", "HOME", "LANG", "TZ", "TMPDIR") or e.startswith(("LD_", "PYTHON")):
                raise ScriptRefused(f"script {name}: its env: {e} is never handed to a script")
            env.append(e)
    try:
        timeout = int(m.get("timeout") or 30)
    except ValueError:
        raise ScriptRefused(f"script {name}: its timeout: is seconds")
    if not 1 <= timeout <= MAX_TIMEOUT:
        raise ScriptRefused(f"script {name}: its timeout: is 1 to {MAX_TIMEOUT} seconds")
    mm = re.fullmatch(r"(\d{2,3})M", (m.get("memory") or "128M").strip())
    if not mm or not MEM_RANGE[0] <= int(mm.group(1)) <= MEM_RANGE[1]:
        raise ScriptRefused(f"script {name}: its memory: is {MEM_RANGE[0]}M to {MEM_RANGE[1]}M")
    writes = (m.get("writes") or "none").strip()
    if writes != "none":
        # journal (its own reads through crew_tool.py) would hand it a login:
        # not in this build, and never a write login (5)
        raise ScriptRefused(f"script {name}: writes: {writes[:20]} - only none runs in this build")
    out = (m.get("output") or "").strip()
    if out not in OUTPUTS:
        raise ScriptRefused(f"script {name}: its output: is items, value or report")
    return {"name": name, "path": p, "does": m["does"], "args": args, "env": env, "timeout": timeout,
            "memory": int(mm.group(1)), "output": out}


def check_value(an, t, v):
    v = "" if v is None else str(v)
    if v.startswith("-"):
        # before any type: a value starting with a dash is a flag to whatever
        # reads argv, whatever the script means it to be
        raise ScriptRefused(f"{an}: a value starting with - is never passed")
    if len(v) > MAX_VALUE or any(ord(c) < 32 or ord(c) == 127 for c in v):
        raise ScriptRefused(f"{an}: not a plain value")
    if t["type"] == "number":
        if not NUMBER_RE.fullmatch(v) or not t["lo"] <= float(v) <= t["hi"]:
            raise ScriptRefused(f"{an}: {v[:30]!r} is not a number from {t['lo']:g} to {t['hi']:g}")
    elif t["type"] == "https-url":
        u = urllib.parse.urlsplit(v)
        if u.scheme != "https" or u.username or u.password or (u.port not in (None, 443)) or " " in v:
            raise ScriptRefused(f"{an}: {v[:60]!r} is not a plain https address")
        if (u.hostname or "") not in t["hosts"]:
            raise ScriptRefused(f"{an}: {u.hostname or v[:40]!r} is not one of its hosts ({', '.join(t['hosts'])})")
    elif t["type"] == "word":
        if not WORD_RE.fullmatch(v):
            raise ScriptRefused(f"{an}: {v[:30]!r} is not a word (a-z, 0-9, _ -)")
    elif t["type"] == "choice":
        if v not in t["options"]:
            raise ScriptRefused(f"{an}: {v[:30]!r} is not one of {'|'.join(t['options'])}")
    return v


def check_args(man, given):
    """The argv words for `given` (the entry's key: value pairs), or refused:
    an undeclared argument, a missing one, a value its type refuses."""
    extra = set(given) - set(man["args"])
    if extra:
        raise ScriptRefused(f"script {man['name']} takes {', '.join(man['args']) or 'no arguments'}; "
                            f"not {', '.join(sorted(extra))}")
    missing = [a for a in man["args"] if a not in given]
    if missing:
        raise ScriptRefused(f"script {man['name']} needs {', '.join(missing)}")
    argv = []
    for an, t in man["args"].items():
        argv += ["--" + an, check_value(an, t, given[an])]
    return argv


def scripts():
    """Every script in the directory, its manifest or why it would be refused
    (`routines.py scripts`: an engineer's look, and the save sheet's, slice D)."""
    out = []
    try:
        names = sorted({os.path.splitext(f)[0] for f in os.listdir(SCRIPTS_DIR) if f.endswith((".py", ".sh"))})
    except OSError:
        names = []
    for n in names:
        try:
            man = manifest_of(n)
            out.append({k: v for k, v in man.items() if k != "path"})
        except ScriptRefused as e:
            out.append({"name": n, "refused": str(e)})
    return out


# ---- the run -------------------------------------------------------------------

_SCOPE = None


def scope_ok():
    """Whether the user manager makes scopes here (cached per process). With
    none, a script is refused, never run without its caps."""
    global _SCOPE
    if _SCOPE is None:
        try:
            p = subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "--collect", "--", "true"],
                               capture_output=True, text=True, timeout=15)
            _SCOPE = p.returncode == 0
        except (OSError, subprocess.SubprocessError):
            _SCOPE = False
    return _SCOPE


def env_of(man, scratch, read_env):
    env = {"PATH": BASE_PATH, "LANG": "C.UTF-8", "TZ": os.environ.get("LCARS_TZ") or "UTC",
           "HOME": scratch, "TMPDIR": scratch}
    if man["env"]:
        have = read_env()
        for e in man["env"]:
            v = os.environ.get(e) or have.get(e)
            if v:
                env[e] = v
    return env


def interpreter(path):
    return [sys.executable, "-I", path] if path.endswith(".py") else ["/bin/sh", path]


def run(man, argv_args, read_env=lambda: {}):
    """Run the script once: its stdout text, or ScriptRefused saying why it
    failed (its exit, its timeout, its memory, its output's size; stderr's
    last words). Nothing of the runner's environment reaches it."""
    if not scope_ok():
        raise ScriptRefused("no systemd user manager to make the script's scope: never run without its caps")
    scratch = tempfile.mkdtemp(prefix="routine-run-")
    outs = tempfile.mkdtemp(prefix="routine-out-")
    try:
        cwd = os.path.join(scratch, "w")
        os.mkdir(cwd, 0o700)
        cmd = ["systemd-run", "--user", "--scope", "--quiet", "--collect",
               "-p", f"MemoryMax={man['memory']}M", "-p", "MemorySwapMax=0",
               "-p", f"RuntimeMaxSec={man['timeout']}", "-p", "CPUWeight=20", "-p", "TasksMax=32",
               "--", "setpriv", "--no-new-privs", "env", "-i"]
        cmd += [f"{k}={v}" for k, v in env_of(man, cwd, read_env).items()]
        cmd += interpreter(man["path"]) + argv_args

        def limits():
            # each output file at most OUT_CAP + 1 bytes: a write past it fails
            # (EFBIG; Python ignores SIGXFSZ), so a script printing forever
            # stops at the cap instead of filling the disk
            resource.setrlimit(resource.RLIMIT_FSIZE, (OUT_CAP + 1, OUT_CAP + 1))
            os.nice(10)
        start = time.monotonic()
        with open(os.path.join(outs, "out"), "wb") as so, open(os.path.join(outs, "err"), "wb") as se:
            try:
                p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=so, stderr=se, cwd=cwd,
                                   env={k: v for k, v in os.environ.items()
                                        if k in ("PATH", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")},
                                   preexec_fn=limits, timeout=man["timeout"] + 15)
                rc = p.returncode
            except subprocess.TimeoutExpired:
                rc = "hung"
        took = time.monotonic() - start
        with open(os.path.join(outs, "out"), "rb") as f:
            out = f.read(OUT_CAP + 2)
        with open(os.path.join(outs, "err"), "rb") as f:
            err = f.read(OUT_CAP + 2).decode("utf-8", "replace")
        tail = " ".join(err.split())[-STDERR_KEEP:]
        said = f" (it said: {tail})" if tail else ""
        if rc == "hung" or (rc in (-15, 143, -9, 137) and took >= man["timeout"] - 0.5):
            raise ScriptRefused(f"script {man['name']} ran over its {man['timeout']} s and was stopped{said}")
        if rc in (-9, 137):
            raise ScriptRefused(f"script {man['name']} was killed: over its {man['memory']}M of memory{said}")
        if len(out) > OUT_CAP:
            raise ScriptRefused(f"script {man['name']} printed over {OUT_CAP // 1024} KB")
        if rc != 0:
            raise ScriptRefused(f"script {man['name']} failed (exit {rc}){said}")
        return out.decode("utf-8", "replace")
    finally:
        shutil.rmtree(scratch, True)
        shutil.rmtree(outs, True)


def items_of(text):
    """`output: items`: one JSON object a line, as plain dicts for
    routines.item(); a line not one is a failure, never guessed at."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            raise ScriptRefused(f"its line {n} is not JSON")
        if not isinstance(d, dict) or not isinstance(d.get("key"), (str, int)) or str(d["key"]) == "":
            raise ScriptRefused(f"its line {n} is not an item with a key")
        v = d.get("value")
        out.append({"key": str(d["key"]), "title": str(d.get("title") or ""), "link": str(d.get("link") or ""),
                    "text": str(d.get("text") or ""), "at": str(d.get("at") or ""),
                    "value": v if isinstance(v, (int, float)) and not isinstance(v, bool) else None})
        if len(out) >= MAX_ITEMS:
            break
    return out
