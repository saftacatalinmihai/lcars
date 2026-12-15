#!/usr/bin/env python3
"""Number One's Hermes profile (docs/design/hermes-harness.md): the guard
(scripts/no1_hermes_guard.py) on engineer.py's deny list and the shadow
rule, as the hook process Hermes runs; and the seed
(scripts/no1_hermes_seed.py) on a scratch profile home with a stand-in
no1.py and memory folder - the files, the limits, a re-run keeping
Number One's own memory entries (never dropped: a file over its limit
not written, exit 1; the backups; the standing orders; an older seed's
entries replaced), the guard's rules beside it. No hermes
config is touched (--no-config), no journal reached.

    python3 scripts/test_no1_hermes.py
"""

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no live journal, scratch engineer state
import engineer as E  # noqa: E402
import harness_hermes as H  # noqa: E402
import no1_hermes_seed as S  # noqa: E402

GUARD = os.path.join(HERE, "no1_hermes_guard.py")
HOME = os.path.expanduser("~")
N1 = S.NO1_PY
FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def guard(rules_path, tool, args):
    """The guard as Hermes runs it: the call on stdin, its exit and stdout."""
    env = dict(os.environ, NO1_GUARD_RULES=rules_path, NO1_GUARD_LOG=os.devnull)
    r = subprocess.run([sys.executable, GUARD], input=json.dumps({"tool_name": tool, "tool_input": args}),
                       capture_output=True, text=True, env=env, timeout=10)
    return r.returncode, r.stdout


def test_guard(tmp):
    rules = os.path.join(tmp, "rules.json")
    with open(rules, "w") as f:
        json.dump({"deny": [*E.no1_denies(), *S.HERMES_DENIES], "shadow": S.SHADOW}, f)
    m = E.media_root()
    blocked = [
        ("terminal", f"{E.LIVE}/scripts/db-push.sh"), ("terminal", "ls; scripts/db-swap.sh status"),
        ("terminal", "vps-rebuild.sh"), ("terminal", "python3 scripts/db-prune.py --apply"),
        ("terminal", "ssh root@host"), ("terminal", "X=1 scp a b"), ("terminal", "rsync -a a b"),
        ("terminal", "cat ~/.env"), ("terminal", f"cat {HOME}/.config/lcars/x"),
        ("terminal", "cat ~/.claude/.credentials.json"), ("terminal", "cat ~/.hermes/auth.json"),
        ("terminal", "head ~/.hermes/profiles/no1/.env"), ("terminal", "cp ~/lcars/lcars.db /tmp/x"),
        ("terminal", "sqlite3 /tmp/copy.db .dump"), ("terminal", f"rm -rf {m}/reports"),
        ("terminal", "rm /tmp/x"), ("terminal", f"cd {E.LIVE} && make"), ("terminal", "cd ~/lcars-eng/x"),
        ("terminal", "pushd ~/lcars"), ("terminal", "echo x > ~/lcars/f"), ("terminal", "git commit -m x"),
        ("terminal", "git -C ~/lcars push"), ("terminal", "ls | xargs git add"), ("terminal", "bash -c 'git push'"),
        ("terminal", f"{N1} crew say kim hi"), ("terminal", f"{N1} crew deploy kim"),
        ("terminal", f"python3 {N1} log t x"), ("terminal", f"{N1} journal set 17798 --file f"),
        ("terminal", f"{N1} api PATCH /entries/1"), ("terminal", f"{N1} sync"),
        ("terminal", f"{E.LIVE}/scripts/engineer.py retitle number-one x"),
        ("read_file", {"path": f"{HOME}/.env"}), ("read_file", {"path": f"{E.LIVE}/lcars.db"}),
        ("read_file", {"path": f"{HOME}/.hermes/auth.json"}),
        ("write_file", {"path": f"{E.LIVE}/lcars-ui/index.html"}),
        ("patch", {"path": f"{E.wt(E.NO1)}/scripts/no1.py"}),
        # the API server's key (no1-hermes-api, "The key"): its port, its runs, an environment, the .env
        ("terminal", "curl -H 'Authorization: Bearer x' http://127.0.0.1:8642/v1/runs/r/approval"),
        ("terminal", 'python3 -c "import urllib.request as u" /v1/runs/r/approval'),
        ("terminal", "cat /proc/123/environ"), ("terminal", "cat ~/.hermes/profiles/no1/.env"),
        ("read_file", {"path": f"{HOME}/.hermes/profiles/no1/.env"}), ("read_file", {"path": "/proc/self/environ"}),
    ]
    allowed = [
        ("terminal", f"{N1} crew list"), ("terminal", f"{N1} journal get 17798 --raw"),
        ("terminal", f"{N1} crew poll kim"), ("terminal", f"{N1} api GET /theme"), ("terminal", f"{N1} logs 5"),
        ("terminal", "git log -3"), ("terminal", "ls ~/lcars"), ("terminal", "cat ~/lcars/CLAUDE.md"),
        ("read_file", {"path": f"{E.LIVE}/scripts/engineer.py"}),
        ("write_file", {"path": f"{E.research_dir(E.NO1)}/notes.md"}),
        ("web_search", {"query": "db-push.sh"}),
        # a bare 8642 is an entry's id; environ alone is no needle (`os.environ`
        # itself is held by no1_denies()'s *.env*, Claude Code's rule too)
        ("terminal", f"{N1} journal get 8642"), ("terminal", "grep -n environ scripts/*.py"),
    ]
    for tool, a in blocked:
        args = a if isinstance(a, dict) else {"command": a}
        rc, out = guard(rules, tool, args)
        check(rc == 2 and json.loads(out).get("decision") == "block", f"blocked: {tool} {a}")
    for tool, a in allowed:
        args = a if isinstance(a, dict) else {"command": a}
        rc, out = guard(rules, tool, args)
        check(rc == 0 and json.loads(out) == {}, f"allowed: {tool} {a}")
    # off the shadow rule (the switch), no1.py's writes pass; the deny list holds
    with open(rules, "w") as f:
        json.dump({"deny": E.no1_denies(), "shadow": None}, f)
    check(guard(rules, "terminal", {"command": f"{N1} crew say kim hi"})[0] == 0, "live: crew say passes")
    check(guard(rules, "terminal", {"command": "cat ~/.env"})[0] == 2, "live: the secrets still refused")
    # no rules file: the guard fails, and the hook's fail_closed blocks
    env = dict(os.environ, NO1_GUARD_RULES=os.path.join(tmp, "none.json"))
    r = subprocess.run([sys.executable, GUARD], input="{}", capture_output=True, text=True, env=env)
    check(r.returncode not in (0,), "no rules: the guard exits non-zero (fail_closed blocks)")


STAND_IN = """#!/usr/bin/env python3
import json, sys
a = sys.argv[1:]
if not a:
    print("Number One's controls: usage")
elif a[:2] == ["journal", "get"] and a[2] == "17798":
    print("The master page.\\n\\n## Going public\\n\\n- **The landing page** - waiting. Page #1. Left: x.\\n"
          "- **The demo** - live. Page #2.\\n- **The shorts** - filmed, waiting; more.\\n")
elif a[:2] == ["journal", "list"]:
    print(json.dumps([{"id": 9, "title": "Context restored"}, {"id": 8, "title": "Handover"}]))
elif a[:2] == ["journal", "get"] and a[2] == "8":
    print("Handover text.")
else:
    sys.exit(1)
"""


def test_seed(tmp):
    home = os.path.join(tmp, "profile")
    os.makedirs(os.path.join(home, "memories"))
    stand = os.path.join(tmp, "no1.py")
    with open(stand, "w") as f:
        f.write(STAND_IN)
    os.chmod(stand, 0o755)
    memd = os.path.join(tmp, "memory")
    os.makedirs(memd)
    with open(os.path.join(memd, "rule-one.md"), "w") as f:
        f.write('---\nname: rule-one\ndescription: "The first rule, \\"quoted\\""\nmetadata:\n  type: feedback\n---\n\nBody.\n')
    args = [sys.executable, os.path.join(HERE, "no1_hermes_seed.py"), "--home", home, "--no-config",
            "--no1", stand, "--memory-dir", memd]
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, f"the seed runs ({r.stderr.strip()[-200:]})")
    rd = lambda *p: open(os.path.join(home, *p), encoding="utf-8").read()  # noqa: E731
    soul = rd("SOUL.md")
    check("You are Number One" in soul and "## In the Hermes harness" in soul, "SOUL.md: the brief and the Hermes note")
    check(f"- `{N1} crew list`" not in soul, "SOUL.md: the command bullets moved to the skill")
    check("Shadow running" in soul, "SOUL.md: the shadow note")
    check(f"- `{N1} crew list`" in rd("skills", "number-one", "number-one-ops", "references", "commands.md"),
          "the skill's commands.md holds them")
    check("usage" in rd("skills", "number-one", "number-one-ops", "references", "no1-usage.txt"), "no1.py's usage")
    check("Handover text." in rd("skills", "number-one", "number-one-ops", "references", "latest-handover.md"),
          "the latest Handover (by its title, not the restore line)")
    check(os.path.isfile(os.path.join(home, "skills", "number-one", "lcars-crew", "SKILL.md")), "lcars-crew")
    mem, user = rd("memories", "MEMORY.md"), rd("memories", "USER.md")
    check(len(mem) <= S.MEMORY_LIMIT and len(user) <= S.USER_LIMIT, "the memory files within their limits")
    check(mem.startswith("READ FIRST") and "17798" in mem, "MEMORY.md: the master page first")
    check('The first rule, "quoted"' in mem, "MEMORY.md: a memory file's rule, its quotes unescaped")
    check("The landing page: waiting (page #1)" in mem and "The shorts: filmed, waiting" in mem,
          "MEMORY.md: the moving projects, each with its page")
    check("Live or dropped (the master page has each): The demo #2" in mem, "MEMORY.md: the live ones, by name")
    tz = E.setting("LCARS_TZ")
    check(HOME not in user and (not tz or tz not in json.dumps(S.USER_ENTRIES)),
          "USER.md's texts name no path, the zone only from LCARS_TZ")
    rules = json.loads(rd("hooks", "no1-guard.json"))
    check(set(E.no1_denies()) <= set(rules["deny"]) and rules["shadow"], "the guard's rules: no1_denies(), shadow on")
    check(os.access(os.path.join(home, "hooks", "no1-guard.py"), os.X_OK), "the guard executable")
    # Number One's own entry survives a re-seed; the seed's are not doubled
    with open(os.path.join(home, "memories", "MEMORY.md"), "a", encoding="utf-8") as f:
        f.write(S.DELIM + "My own note.")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    mem2 = rd("memories", "MEMORY.md")
    check(r.returncode == 0 and mem2.rstrip().endswith("My own note.") and mem2.count("READ FIRST") == 1,
          "a re-seed keeps Number One's own entry, the seed's once")
    check("Shadow running" not in rd("SOUL.md") and json.loads(rd("hooks", "no1-guard.json"))["shadow"] is None,
          "--live: no shadow note, no shadow rule")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(rd("memories", "MEMORY.md") == mem2 or "Live version" in rd("memories", "MEMORY.md"),
          "a third run settles")
    # the refresh rule (the captain, 11-05): only the captain triggers Number One's handover
    ops = os.path.join(home, "skills", "number-one", "number-one-ops", "SKILL.md")
    check("Only the captain triggers your handover" in mem2 and "past 200k" not in rd(ops)
          and "only the captain triggers your handover" in rd(ops), "the refresh rule: the captain's, in MEMORY and the skill")
    # a SKILL.md Number One edited in place survives a re-seed, the seed's beside it
    with open(ops, "a", encoding="utf-8") as f:
        f.write("\nMy own procedure.\n")
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and rd(ops).endswith("My own procedure.\n") and "kept " + ops in r.stdout
          and "only the captain triggers" in rd(ops + ".seed-new"), "an edited SKILL.md kept, the seed's as .seed-new")
    os.unlink(ops)
    r = subprocess.run(args + ["--live"], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and "My own procedure." not in rd(ops) and not os.path.exists(ops + ".seed-new"),
          "deleted, the seed's comes back and the .seed-new goes")
    crew = os.path.join(home, "skills", "number-one", "lcars-crew", "SKILL.md")
    check("kept " + crew not in r.stdout, "an unedited one is updated as before")
    # config_sets: the backend, the fallback, the hook, fail_closed
    cs = dict(S.config_sets("no1", home))
    check(cs["model.provider"] == S.PROVIDER and cs["model.default"] == "fable", "config: the subscription, fable")
    check(json.loads(cs["fallback_providers"]) == [{"provider": S.PROVIDER, "model": "opus"}], "config: opus fallback")
    hook = json.loads(cs["hooks.pre_tool_call"])[0]
    check(hook["fail_closed"] and "terminal" in hook["matcher"] and hook["command"].startswith(home),
          "config: the guard on the terminal, fail_closed")
    check(cs["terminal.cwd"] == E.wt(E.NO1), "config: the terminal in Number One's worktree")
    # the budgets (hermes-reuse.md, slice 2): one high hard cap, a wall-clock
    # warning, no background review
    check(cs["agent.max_turns"] == str(S.MAX_TURNS) and S.MAX_TURNS >= 3 * 30,
          "config: max_turns three times the longest turn measured (30 calls)")
    check(cs["agent.run_budget_seconds"] == str(S.RUN_BUDGET_S) and S.RUN_BUDGET_S >= 2 * 58 * 60,
          "config: run_budget_seconds twice the longest turn measured (58 min)")
    check(cs["auxiliary.background_review.enabled"] == "false", "config: background review off")
    check(cs["updates.check"] == "false", "config: Hermes pinned, no passive update check (slice 3)")
    # lcars-live: Number One's reply as it streams (voice-live-narration.md 11)
    check(json.loads(cs["plugins.enabled"]) == [S.PROVIDER, S.LIVE_PLUGIN], "config: the provider and lcars-live enabled")
    check(rd("plugins", "lcars-live", "__init__.py") == open(os.path.join(HERE, "no1_hermes_live", "__init__.py")).read()
          and "on_stream_delta" in rd("plugins", "lcars-live", "plugin.yaml"), "the plugin copied into the profile")


def test_memory(tmp):
    """Number One's own memory entries are never dropped (the captain,
    2026-12-08): the projects give way; over the limit a file is not
    written and the seed says why, exit 1, the dry run alike; a backup
    before each rewrite, the last 5; the standing orders seeded first; an
    older seed's entries replaced, not kept as Number One's."""
    home = os.path.join(tmp, "memhome")
    mems = os.path.join(home, "memories")
    os.makedirs(mems)
    args = [sys.executable, os.path.join(HERE, "no1_hermes_seed.py"), "--home", home, "--no-config",
            "--no1", os.path.join(tmp, "no1.py"), "--memory-dir", os.path.join(tmp, "memory")]
    seed = lambda *x: subprocess.run(args + list(x), capture_output=True, text=True, timeout=60)  # noqa: E731
    rd = lambda n: open(os.path.join(mems, n), encoding="utf-8").read()  # noqa: E731
    ents = lambda n: [x.strip() for x in rd(n).split(S.DELIM) if x.strip()]  # noqa: E731

    def put(n, entries):
        with open(os.path.join(mems, n), "w", encoding="utf-8") as f:
            f.write(S.DELIM.join(entries))

    r = seed()
    user = ents("USER.md")
    check(r.returncode == 0 and user[:len(S.STANDING_ORDERS)] == S.STANDING_ORDERS
          and "never a yes-man" in user[0] and "what it protects" in user[0],
          "USER.md opens with the captain's standing orders")
    # an older seed's entries, its marks lost: replaced, never kept as own
    mem = ents("MEMORY.md")
    stale = ["READ FIRST, every session: the master page, journal entry 17798 (an older wording).",
             "Live version: 0.1.0 (main, as of the seed 2026-01-01 00:00 UTC).", "Project: An old project",
             "Project (Old) Another", "Rule (old-rule): an old rule.", "Live or dropped (the master page has each): X"]
    own = ["My own note, kept.", "Public demo: a fact of my own about it."]
    put("MEMORY.md", mem + stale + own)
    put("USER.md", ents("USER.md") + [S.STANDING_ORDERS[0], "The captain likes tea."])
    os.unlink(os.path.join(mems, ".seed.json"))
    r = seed()
    mem2, user2 = ents("MEMORY.md"), ents("USER.md")
    check(r.returncode == 0 and not set(stale) & set(mem2) and mem2[-2:] == own
          and sum(x.startswith("READ FIRST") for x in mem2) == 1 and sum(x.startswith("Live version") for x in mem2) == 1,
          "an older seed's entries replaced (READ FIRST, Live version, Project, Rule), Number One's own kept")
    check(user2.count(S.STANDING_ORDERS[0]) == 1 and user2[-1] == "The captain likes tea.",
          "the standing order seeded once, never kept as Number One's own")
    said = [ln for ln in r.stdout.splitlines() if "replaced as an older seed entry: " in ln]
    check(all(any(x[:60] in ln for ln in said) for x in stale)
          and not any(o in r.stdout for o in own) and S.STANDING_ORDERS[0][:60] not in "".join(said),
          "each entry claimed by family or prefix named in the output; own and exact seed entries not")
    # an own note that only looks like the seed's is never dropped silently:
    # named (the dry run too, nothing written), its text in the backup
    mine = "Rule (my-own): a rule Number One wrote itself, in the seed's words."
    put("MEMORY.md", ents("MEMORY.md") + [mine])
    held = rd("MEMORY.md")
    r = seed("--dry-run")
    check(r.returncode == 0 and f"MEMORY.md: replaced as an older seed entry: {mine}" in r.stdout
          and rd("MEMORY.md") == held, "dry run: an own 'Rule (' note named as replaced, nothing written")
    r = seed()
    bk0 = os.path.join(mems, ".seed-backups")
    check(r.returncode == 0 and f"replaced as an older seed entry: {mine}" in r.stdout
          and mine not in rd("MEMORY.md")
          and any(mine in open(os.path.join(bk0, f), encoding="utf-8").read() for f in os.listdir(bk0)),
          "an own 'Rule (' note replaced is named, its text kept in the backup")
    r = seed()
    check("replaced as an older seed entry" not in r.stdout, "a seed over its own record names nothing")
    # the projects give way to Number One's own entries, every one kept
    need = int(S.MEMORY_LIMIT * S.FILL) - len(rd("MEMORY.md")) + 150
    big = [f"My own entry {i}: " + "x" * 300 for i in range(need // 300 + 1)]
    put("MEMORY.md", ents("MEMORY.md") + big)
    r = seed()
    mem3 = rd("MEMORY.md")
    check(r.returncode == 0 and all(b in mem3 for b in big) and len(mem3) <= S.MEMORY_LIMIT
          and "project lines left out for room" in r.stdout,
          "own entries over the projects' room: all kept, the projects left out, within the limit")
    # over the limit: USER.md not written, why said, exit 1; the dry run alike
    over = [f"My own fact {i}: " + "y" * 200 for i in range(4)]
    put("USER.md", ents("USER.md") + over)
    before_user, before_mem = rd("USER.md"), rd("MEMORY.md")
    for dry in (["--dry-run"], []):
        r = seed(*dry)
        check(r.returncode == 1 and rd("USER.md") == before_user and "USER.md: NOT WRITTEN" in r.stderr
              and "chars over its 3000-char limit" in r.stderr and all(o[:60] in r.stderr for o in over)
              and "The captain likes tea." in r.stderr,
              f"over the limit{' (dry run)' if dry else ''}: USER.md unwritten, exit 1, the chars over and every own entry named")
    check(rd("MEMORY.md") == before_mem and "MEMORY.md: NOT WRITTEN" not in r.stderr,
          "the other file still seeded")
    put("USER.md", [x for x in ents("USER.md") if x not in over])
    # backups: one before each rewrite (here of an older seed's line), its old text, the last 5 kept
    bk = os.path.join(mems, ".seed-backups")
    for i in range(7):
        put("MEMORY.md", ents("MEMORY.md") + [f"Live version: 0.0.{i} (an older seed's)."])
        old = rd("MEMORY.md")
        r = seed()
        newest = sorted(f for f in os.listdir(bk) if f.startswith("MEMORY.md."))[-1]
        if i == 6:
            check(r.returncode == 0 and open(os.path.join(bk, newest), encoding="utf-8").read() == old,
                  "a backup of MEMORY.md before the rewrite, its old text")
    names = os.listdir(bk)
    check(sum(n.startswith("MEMORY.md.") for n in names) == 5 and any(n.startswith("USER.md.") for n in names)
          and sum(n.startswith("USER.md.") for n in names) <= 5, "the last 5 backups of each file kept")
    n = len(os.listdir(bk))
    r = seed("--dry-run")
    check(len(os.listdir(bk)) == n, "the dry run writes no backup")


def test_env(tmp):
    """The API server's lines in the profile's .env (AC-9): 0600, a line of
    the captain's kept, the key kept on a re-seed, never printed."""
    home = os.path.join(tmp, "envhome")
    os.makedirs(home)
    env = os.path.join(home, ".env")
    with open(env, "w") as f:
        f.write("TELEGRAM_BOT_TOKEN=placeholder\n")
    args = [sys.executable, os.path.join(HERE, "no1_hermes_seed.py"), "--home", home, "--no-config",
            "--no1", os.path.join(tmp, "no1.py"), "--memory-dir", os.path.join(tmp, "memory")]
    r = subprocess.run(args + ["--dry-run"], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and open(env).read() == "TELEGRAM_BOT_TOKEN=placeholder\n"
          and "API key: new" in r.stdout, "--dry-run: the .env untouched, the key said new")
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    text = open(env).read()
    key = H.env_file_value("API_SERVER_KEY", env)
    check(r.returncode == 0 and os.stat(env).st_mode & 0o777 == 0o600, ".env: written 0600")
    check("TELEGRAM_BOT_TOKEN=placeholder\n" in text and "API_SERVER_ENABLED=true\n" in text
          and "API_SERVER_HOST=127.0.0.1\n" in text and "API_SERVER_PORT=8642\n" in text,
          ".env: the captain's line kept, the listener's lines on loopback, 8642")
    check(re.fullmatch(r"[0-9a-f]{48}", key or "") is not None and "API key: new" in r.stdout,
          ".env: a 48-hex key, said new")
    check(key not in r.stdout + r.stderr, ".env: the key in no line of the seed's output")
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    check(H.env_file_value("API_SERVER_KEY", env) == key and open(env).read() == text and "API key: kept" in r.stdout
          and key not in r.stdout + r.stderr, "a re-seed keeps the key and every line, says kept, prints no key")
    os.chmod(env, 0o644)
    r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    check(r.returncode == 0 and open(env).read() == text and os.stat(env).st_mode & 0o777 == 0o600,
          "a re-seed with nothing to change still makes the .env 0600")
    cs = dict(S.config_sets("no1", home))
    check(json.loads(cs["platform_toolsets.api_server"]) == ["hermes-api-server", "clarify"],
          "config: the API platform's toolset with clarify")
    check(all(f"hooks.{ev}" in cs for ev in ("api_request_error", "post_compaction")),
          "config: the hooks for api_request_error and post_compaction")
    check("api_server" in S.PLATFORMS, "code_execution and computer_use off for api_server too (PLATFORMS)")


def main():
    # no1-test-: engineer.py's TEST_TMP_RE reaps one a kill leaves behind
    with tempfile.TemporaryDirectory(prefix="no1-test-") as tmp:
        test_guard(tmp)
        test_seed(tmp)
        test_memory(tmp)
        test_env(tmp)
    print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
