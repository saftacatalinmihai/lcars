#!/usr/bin/env python3
"""Number One's Hermes services (docs/design/hermes-harness.md, slice 2):
the dashboard on the tailnet behind a password, and the profile's own
gateway. The captain's default profile, its gateway and its .env are never
read or touched.

    no1_hermes_services.py dashboard [--dry-run]   # the unit, its credentials, started
    no1_hermes_services.py gateway [--dry-run]     # standalone, installed, started
    no1_hermes_services.py status

dashboard: `hermes -p no1 dashboard --isolated` bound to the box's tailnet
address (never 0.0.0.0: the VPS has a public one), port 9120, as the user
unit lcars-no1-dashboard.service. A non-loopback bind engages Hermes's auth
gate; the bundled username/password provider answers it, from
HERMES_DASHBOARD_BASIC_AUTH_* in the profile's dashboard.env (0600): the
username, a scrypt hash, the signing secret (sessions survive a restart).
A first run makes a random password and leaves it for the captain alone in
dashboard.password.env (0600), never printed; a rerun keeps both.

gateway: Hermes 0.22 serves every profile from one host gateway, the
captain's (hermes-gateway.service). Number One's runs apart, so its guard
and hooks are surely this profile's and the captain's process carries no
bot of Number One's: `gateway.standalone: true` in the profile (the host
one lets go of it on its next rescan) and `hermes -p no1 gateway install
--force`, a unit of its own (hermes-gateway-no1.service). Its platforms are
the captain's to add (Telegram: TELEGRAM_BOT_TOKEN and
TELEGRAM_ALLOWED_USERS in the profile's .env, or the dashboard's Messaging
page).
"""

import argparse
import base64
import hashlib
import os
import secrets
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness_hermes as H  # noqa: E402

HOME = os.path.expanduser("~")
PORT = int(os.environ.get("LCARS_NO1_DASHBOARD_PORT") or 9120)
UNIT = "lcars-no1-dashboard.service"
UNIT_DIR = os.environ.get("LCARS_SYSTEMD_USER_DIR") or os.path.join(HOME, ".config/systemd/user")
USERNAME = "captain"


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, timeout=kw.pop("timeout", 120), **kw)


def tailnet_ip():
    r = run(["tailscale", "ip", "-4"], timeout=15)
    ip = (r.stdout.split() or [""])[0]
    if r.returncode or not ip.startswith("100."):
        sys.exit("no tailnet address (tailscale ip -4): the dashboard is never bound elsewhere")
    return ip


def hash_password(pw):
    """The basic provider's own (plugins/dashboard_auth/basic: scrypt
    2^14, 8, 1, 32 bytes, a 16-byte salt), stdlib alone."""
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32, maxmem=0)
    return f"scrypt$16384$8$1${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def write_private(path, text, dry, log):
    if dry:
        log.append(f"would write {path} (0600)")
        return
    fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(path + ".tmp", path)
    log.append(f"wrote {path} (0600)")


def unit_text(ip, env):
    return f"""[Unit]
Description=Number One's Hermes dashboard (profile {H.PROFILE}, the tailnet, a password)
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
Type=simple
EnvironmentFile={env}
ExecStart={H.HERMES_BIN} -p {H.PROFILE} dashboard --isolated --host {ip} --port {PORT} --no-open --skip-build
Restart=on-failure
RestartSec=10
# 78: Hermes's refusal (the port taken, no auth): parked, not looped
RestartPreventExitStatus=78

[Install]
WantedBy=default.target
"""


def dashboard(dry):
    log = []
    ip = tailnet_ip()
    env = os.path.join(H.HERMES_HOME, "dashboard.env")
    pwfile = os.path.join(H.HERMES_HOME, "dashboard.password.env")
    if os.path.isfile(env):
        log.append(f"kept {env}")
    else:
        pw = secrets.token_urlsafe(18)
        write_private(pwfile, f"# Number One's dashboard, http://{ip}:{PORT}/ - user {USERNAME}\n"
                              f"PASSWORD={pw}\n", dry, log)
        write_private(env, f"HERMES_DASHBOARD_BASIC_AUTH_USERNAME={USERNAME}\n"
                           f"HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH={hash_password(pw)}\n"
                           f"HERMES_DASHBOARD_BASIC_AUTH_SECRET={secrets.token_urlsafe(32)}\n", dry, log)
    unit = os.path.join(UNIT_DIR, UNIT)
    if dry:
        log.append(f"would write {unit}:\n" + unit_text(ip, env))
    else:
        os.makedirs(UNIT_DIR, exist_ok=True)
        with open(unit, "w") as f:
            f.write(unit_text(ip, env))
        log.append(f"wrote {unit}")
        for a in (["daemon-reload"], ["enable", "--now", UNIT], ["restart", UNIT]):
            r = run(["systemctl", "--user", *a], timeout=60)
            log.append(f"systemctl --user {' '.join(a)}: " + ("ok" if not r.returncode else r.stderr.strip()[-200:]))
    log.append(f"the dashboard: http://{ip}:{PORT}/ (user {USERNAME}; the password in {pwfile})")
    return log


def gateway(dry):
    hermes = shutil.which("hermes") or H.HERMES_BIN
    steps = [[hermes, "-p", H.PROFILE, "config", "set", "gateway.standalone", "true"],
             [hermes, "-p", H.PROFILE, "gateway", "install", "--force", "--start-now", "--start-on-login"]]
    log = []
    for a in steps:
        if dry:
            log.append("would run: " + " ".join(a[1:]))
            continue
        r = run(a, cwd=HOME, timeout=180, stdin=subprocess.DEVNULL)
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        log.append(f"{' '.join(a[1:])}: exit {r.returncode}" + ("" if not tail else " - " + " | ".join(tail)))
        if r.returncode:
            break
    return log


def status():
    out = []
    for u in (UNIT, f"hermes-gateway-{H.PROFILE}.service", "hermes-gateway.service"):
        r = run(["systemctl", "--user", "is-active", u], timeout=15)
        out.append(f"{u}: {r.stdout.strip() or r.stderr.strip()}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("dashboard", "gateway", "status"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(H.HERMES_HOME, "SOUL.md")):
        sys.exit(f"the profile {H.PROFILE} is not seeded (scripts/no1_hermes_seed.py)")
    lines = dashboard(a.dry_run) if a.what == "dashboard" else gateway(a.dry_run) if a.what == "gateway" else status()
    print("\n".join(lines))


if __name__ == "__main__":
    main()
