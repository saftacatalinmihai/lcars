#!/usr/bin/env python3
"""lcars-mcp's admin, on the box (docs/design/mcp-server.md 4.2, 4.5).

    sudo python3 admin.py passphrase     # set it: read from the tty twice, 20+ characters
    sudo python3 admin.py unlock         # lift a sign-in lock (the day's 20 wrong ones)
    sudo python3 admin.py revoke-all     # every token and code gone: each app signs in again
    sudo python3 admin.py status         # the lock, the clients, the live tokens (no values)
    sudo python3 admin.py mint [--hours 1]   # a read-only token for a direct test (try.sh), shown once

The passphrase is never an argument (it would be in the shell's history and
in ps). Standard library only: it needs no venv. The auth file is the
service's (StateDirectory=lcars-mcp, /var/lib/lcars-mcp/auth.sqlite;
`--file` or $STATE_DIRECTORY for another): run as root, the file is handed
back to the owner of its directory afterwards, so the service can still
open it.
"""
import argparse
import datetime
import getpass
import os
import pathlib
import sys

# run as root in the live checkout: no root-owned __pycache__ left there
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from store import MIN_PASSPHRASE, Store  # noqa: E402


def auth_file(arg):
    if arg:
        return pathlib.Path(arg)
    state = os.environ.get("STATE_DIRECTORY", "/var/lib/lcars-mcp").split(":")[0]
    return pathlib.Path(state) / "auth.sqlite"


def hand_back(path):
    """root wrote it: give it, and any side file, to the directory's owner."""
    if os.geteuid() != 0:
        return
    st = path.parent.stat()
    for p in (path, path.with_name(path.name + "-journal")):
        if p.exists():
            os.chown(p, st.st_uid, st.st_gid)
            os.chmod(p, 0o600)


TRY = ("try", "admin", "Direct test")  # mint's client: a card in Connected apps like any app's


def mint(s, hours):
    """A real access token for a direct test from any machine (try.sh),
    read only, no refresh, 1 h by default and 24 at most (slice 6). Shown
    once, to a terminal only: piped or redirected, it would end up in a
    file or a log. The service writes the day's mcp_log line and the
    client's card at its next sync (this holds no journal login); the
    card's Revoke ends the token as it ends any app's."""
    if not sys.stdout.isatty():
        sys.exit("admin: mint prints the token to a terminal only (not to a pipe or a file)")
    if not 1 <= hours <= 24:
        sys.exit("admin: --hours is 1 to 24")
    resource = s.get("resource")
    if not resource:
        sys.exit("admin: the service has not started on this file yet (it records the resource): "
                 "sudo systemctl start lcars-mcp.service")
    s.add_client(*TRY, [])
    s.signed_in(TRY[0], s.client(TRY[0])["entry_id"])
    token = s.mint(TRY[0], ["journal.read"], resource, hours * 3600)
    s.queue_note(f"token minted by admin ({hours} h, read)")
    print(f"A read-only token for {resource}, for {hours} h. It is shown this once:\n\n{token}\n")
    print("Try it from any computer:  bash try.sh   (it asks for the token, and shows it nowhere)")
    print("Its card in Connected apps (\"Direct test\") comes within half a minute; Revoke ends it.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("op", choices=["passphrase", "unlock", "revoke-all", "status", "mint"])
    ap.add_argument("--file", help="the auth file (default: the service's)")
    ap.add_argument("--hours", type=int, default=1, help="mint: how long the token lives (1 to 24, default 1)")
    a = ap.parse_args(argv)
    path = auth_file(a.file)
    if not path.parent.is_dir():
        sys.exit(f"admin: {path.parent} does not exist: start lcars-mcp.service once first (it makes it)")
    s = Store(path)
    try:
        if a.op == "passphrase":
            if not sys.stdin.isatty():
                sys.exit("admin: the passphrase is read from a terminal only")
            one = getpass.getpass(f"New MCP passphrase ({MIN_PASSPHRASE}+ characters): ")
            if len(one) < MIN_PASSPHRASE:
                sys.exit(f"admin: too short ({len(one)}); {MIN_PASSPHRASE} or more")
            if getpass.getpass("Again: ") != one:
                sys.exit("admin: the two differ; nothing changed")
            s.set_passphrase(one)
            print("passphrase set (scrypt). Signed-in apps keep their tokens; revoke-all ends them.")
        elif a.op == "unlock":
            s.unlock()
            print("sign-in unlocked, failures cleared")
        elif a.op == "mint":
            mint(s, a.hours)
        elif a.op == "revoke-all":
            n = s.revoke_all()
            print(f"{n} tokens revoked, every code gone: each app signs in again")
        else:
            lock = s.lock_state()
            print("passphrase:", "set" if s.has_passphrase() else "NOT SET")
            print("sign-in:", "open" if not lock else ("locked until admin.py unlock" if lock[0] == "hard"
                  else "locked until " + datetime.datetime.fromtimestamp(lock[1]).strftime("%H:%M:%S")))
            c = s.counts()
            print(f"tokens: {c['access']} access, {c['refresh']} refresh")
            by = s.counts_by_kind()
            if by:
                print("  by kind: " + ", ".join(f"{k} {a} access {r} refresh" for k, (a, r) in sorted(by.items()))
                      + ("  (admin: minted by admin.py mint)" if "admin" in by else ""))
            for cl in s.clients():
                last = (datetime.datetime.fromtimestamp(cl["signed_in"]).strftime("%Y-%m-%d %H:%M")
                        if cl["signed_in"] else "never")
                print(f"  {cl['kind']:4} {cl['name']}  entry #{cl['entry_id'] or '-'}  last sign-in {last}")
    finally:
        s.close()
        hand_back(path)


if __name__ == "__main__":
    main()
