#!/bin/bash
# The MCP sidecar's install: docs/design/mcp-server.md section 11, the
# captain's root steps chained. Run as the journal's owner on the box, after
# a deploy has put this file in ~/lcars/scripts/mcp:
#   bash ~/lcars/scripts/mcp/install.sh
# First run by the captain on 2026-11-08 from Number One's copy (research/
# number-one/mcp-install.sh); this is that script, kept with the code.
# Resumable: each step is skipped when already done, so a failed run is simply
# run again. It stops at the first step that fails and says which. It asks for
# sudo once, and for the MCP passphrase twice at step 5 (20+ characters, typed,
# never an argument) unless one is already set. Step 9 prints a login URL for
# the door's own tailnet node (slice 5) and waits for the captain's browser. It never prints a secret, and
# never puts one on a command line (curl reads the login from its stdin).
#
# Two env files, two shapes (the 11-08 install's first fault):
#  - ~/.env, the secrets file, is SOURCED by lcars.service's ExecStart in bash
#    with no `set -a`: a bare KEY=value line sets a shell variable the server
#    never sees, so the login answered 401. Its lines must read
#    `export KEY=value`, as the other logins' do.
#  - /etc/lcars-mcp.env is systemd's EnvironmentFile=, which takes KEY=value
#    and does NOT allow `export`.
# And because ~/.env is sourced, one malformed line kills the journal's server
# in a restart loop (the second fault: a garbled line, the server down until
# the captain commented it out). So the value is plain hex, written on its own
# line after a final newline, and the file is parsed (bash -n) and sourced dry
# before any restart.
set -euo pipefail
cd "$HOME"
MCP="$HOME/lcars/scripts/mcp"
SECRETS="$HOME/.env"
ENVFILE=/etc/lcars-mcp.env
sudo -v

echo "== 1. the mcp login, for the journal's server"
# the server's unit SOURCES the secrets file in bash: one bad line and the
# server dies in a restart loop (11-08). So: a plain hex value, written on
# its own line, and the file parsed before any restart. A value already there
# (in the secrets file or the service's env file) is kept only if it is clean.
plain() { [[ "$1" =~ ^[A-Za-z0-9]{32,}$ ]]; }
# the unit does a plain `source` of the file (no set -a), so a line reaches the
# server only as `export KEY=value`: bare LCARS_MCP_* lines are mended here
fix_export() {
  grep -Eq '^LCARS_MCP_(USER|PASS)=' "$SECRETS" || return 0
  local tmp; tmp=$(mktemp "$HOME/.secrets-fix.XXXXXX")
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in LCARS_MCP_USER=*|LCARS_MCP_PASS=*) line="export $line";; esac
    printf '%s\n' "$line"
  done < "$SECRETS" > "$tmp"
  chmod --reference="$SECRETS" "$tmp" && mv "$tmp" "$SECRETS"
  echo "   the LCARS_MCP_* lines now say export (the unit sources the file)"
}
P=""
if grep -Eq '^(export )?LCARS_MCP_PASS=' "$SECRETS" 2>/dev/null; then
  P=$(grep -E '^(export )?LCARS_MCP_PASS=' "$SECRETS" | tail -1 | cut -d= -f2-)
  plain "$P" && echo "   already in the secrets file (kept)" || { echo "the LCARS_MCP_PASS line in the secrets file is not a plain value: comment it out (# in front) and run again"; exit 1; }
else
  if sudo test -f "$ENVFILE"; then
    P=$(sudo grep '^LCARS_MCP_PASS=' "$ENVFILE" | tail -1 | cut -d= -f2- || true)
    plain "$P" && echo "   reusing the service's value" || P=""
  fi
  [ -n "$P" ] || { P=$(openssl rand -hex 24); echo "   generated"; }
  [ -z "$(tail -c1 "$SECRETS")" ] || printf '\n' >> "$SECRETS"   # the file ends in a newline
  grep -Eq '^(export )?LCARS_MCP_USER=mcp$' "$SECRETS" || printf 'export %s=%s\n' LCARS_MCP_USER mcp >> "$SECRETS"
  printf 'export %s=%s\n' LCARS_MCP_PASS "$P" >> "$SECRETS"
  echo "   written to the secrets file on its own line"
fi
fix_export
bash -n "$SECRETS" || { echo "the secrets file does not parse as bash (see the line above): fix it before any restart"; exit 1; }
(set -e; set -a; . "$SECRETS" >/dev/null 2>&1) || { echo "sourcing the secrets file fails (a value with spaces or quotes?): fix the line it names, then run again"; exit 1; }
systemctl --user restart lcars.service
sleep 2
systemctl --user is-active lcars.service >/dev/null || { echo "lcars.service did not come back: journalctl --user -u lcars.service -n 20"; exit 1; }
pid=$(systemctl --user show lcars.service -p MainPID --value)
tr '\0' '\n' < "/proc/$pid/environ" | grep -q '^LCARS_MCP_PASS=' || { echo "the server runs but LCARS_MCP_PASS is not in its environment: the line in the secrets file is not exported or not read"; exit 1; }
# the login goes to curl on its stdin (-K -), never in its argv, where ps shows it
login() { printf 'user = "mcp:%s"\n' "$P" | curl -s -K - -o /dev/null -w '%{http_code}' "$1"; }
code=$(login http://127.0.0.1:8080/kinds)
[ "$code" = 200 ] || { echo "the mcp login got $code from /kinds, expected 200"; exit 1; }
code=$(login http://127.0.0.1:8080/dump)
[ "$code" = 403 ] || { echo "the mcp login got $code from /dump, expected 403"; exit 1; }
echo "   the login reads /kinds (200) and is refused /dump (403)"

echo "== 2. the venv, root's, pinned by hash"
if [ -x /opt/lcars-mcp/venv/bin/python ] && /opt/lcars-mcp/venv/bin/python -c 'import mcp, uvicorn, httpx2' 2>/dev/null; then
  echo "   already there"
else
  sudo install -d -m 0755 /opt/lcars-mcp
  sudo python3 -m venv /opt/lcars-mcp/venv
  sudo /opt/lcars-mcp/venv/bin/pip install -q --require-hashes --no-deps -r "$MCP/requirements.lock"
  /opt/lcars-mcp/venv/bin/python -c 'import mcp, uvicorn, httpx2; print("   venv ok")'
fi

echo "== 3. the service's own environment (0600, root), the same login"
# systemd's EnvironmentFile=: KEY=value, no export (systemd refuses it)
printf '%s=%s\n%s=%s\n' LCARS_MCP_USER mcp LCARS_MCP_PASS "$P" | sudo install -m 0600 -o root -g root /dev/stdin "$ENVFILE"
unset P

echo "== 4. the unit"
sudo install -m 0644 "$MCP/lcars-mcp.local.service" /etc/systemd/system/lcars-mcp.service
sudo systemctl daemon-reload
sudo systemctl reset-failed lcars-mcp.service 2>/dev/null || true
sudo systemctl enable lcars-mcp.service
sudo systemctl restart lcars-mcp.service
sleep 3
systemctl is-active lcars-mcp.service || { echo "the service is not running: sudo journalctl -u lcars-mcp.service -n 30"; exit 1; }
# (no `| head` anywhere: under pipefail a closed pipe reads as a failure)
sudo nft list table inet lcars_mcp >/dev/null && echo "   the egress fence (nft table lcars_mcp) is loaded"
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8090/mcp)
[ "$code" = 401 ] || { echo "/mcp answered $code, expected 401"; exit 1; }
echo "   the sidecar is up on 127.0.0.1:8090 and refuses a call with no token (401)"
meta=$(curl -s --max-time 5 http://127.0.0.1:8090/.well-known/oauth-authorization-server)
echo "   ${meta:0:80}"

echo "== 5. the passphrase (typed twice, 20+ characters)"
status_out=$(sudo python3 "$MCP/admin.py" status)
if grep -q 'passphrase: set' <<<"$status_out"; then
  echo "   already set"
else
  sudo python3 "$MCP/admin.py" passphrase
fi
sudo python3 "$MCP/admin.py" status

echo "== 6. one sudoers line, so the deploy can restart the service"
echo "$(id -un) ALL=(root) NOPASSWD: /usr/bin/systemctl restart lcars-mcp.service" | sudo install -m 0440 /dev/stdin /etc/sudoers.d/lcars-mcp
sudo visudo -c -f /etc/sudoers.d/lcars-mcp
sudo -n systemctl restart lcars-mcp.service && echo "   restarted without a password"

echo "== 7. the strict port: the sidecar reaches the journal on 127.0.0.1:8081 only"
# LCARS_STRICT_PORT (design 10): a second listener where loopback earns
# nothing, so the sidecar cannot reach /media/*, /ui/*, /metrics without a
# login. Needs a server deployed with LCARS_STRICT_PORT: an older one
# ignores the line, and step 7 then stops at the 8081 check.
STRICT=8081
if grep -Eq '^export LCARS_STRICT_PORT=' "$SECRETS"; then
  grep -Eq "^export LCARS_STRICT_PORT=$STRICT\$" "$SECRETS" || { echo "the LCARS_STRICT_PORT line in the secrets file is not $STRICT: mend it and run again"; exit 1; }
  echo "   already in the secrets file"
else
  grep -Eq '^LCARS_STRICT_PORT=' "$SECRETS" && { echo "a bare LCARS_STRICT_PORT= line (no export) is in the secrets file: the server never sees it; remove it and run again"; exit 1; }
  [ -z "$(tail -c1 "$SECRETS")" ] || printf '\n' >> "$SECRETS"
  printf 'export LCARS_STRICT_PORT=%s\n' "$STRICT" >> "$SECRETS"
  echo "   written to the secrets file on its own line"
fi
bash -n "$SECRETS" || { echo "the secrets file does not parse as bash: fix it before any restart"; exit 1; }
(set -e; set -a; . "$SECRETS" >/dev/null 2>&1) || { echo "sourcing the secrets file fails: fix the line it names, then run again"; exit 1; }
pid=$(systemctl --user show lcars.service -p MainPID --value)
if ! tr '\0' '\n' < "/proc/$pid/environ" | grep -q "^LCARS_STRICT_PORT=$STRICT\$"; then
  systemctl --user restart lcars.service
  sleep 2
  systemctl --user is-active lcars.service >/dev/null || { echo "lcars.service did not come back: journalctl --user -u lcars.service -n 20"; exit 1; }
  pid=$(systemctl --user show lcars.service -p MainPID --value)
  tr '\0' '\n' < "/proc/$pid/environ" | grep -q "^LCARS_STRICT_PORT=$STRICT\$" || { echo "the server runs but LCARS_STRICT_PORT is not in its environment"; exit 1; }
fi
for path in /metrics /ui/; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://127.0.0.1:$STRICT$path")
  [ "$code" = 401 ] || { echo "127.0.0.1:$STRICT$path with no login answered $code, expected 401 (a server older than the strict port?)"; exit 1; }
done
P=$(sudo grep '^LCARS_MCP_PASS=' "$ENVFILE" | tail -1 | cut -d= -f2-)
code=$(printf 'user = "mcp:%s"\n' "$P" | curl -s -K - -o /dev/null -w '%{http_code}' "http://127.0.0.1:$STRICT/kinds")
unset P
[ "$code" = 200 ] || { echo "the mcp login got $code from :$STRICT/kinds, expected 200"; exit 1; }
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8080/ui/)
[ "$code" != 401 ] || { echo "8080/ui/ now wants a login from loopback: the main port changed, which it must not"; exit 1; }
echo "   :$STRICT refuses /metrics and /ui/ with no login (401), serves the mcp login; :8080 as it was"
grep -q "\"api_url\": \"http://127.0.0.1:$STRICT\"" "$MCP/config.local.json" || { echo "config.local.json's api_url is not :$STRICT: deploy the strict-port change first"; exit 1; }
sudo systemctl restart lcars-mcp.service
sleep 3
systemctl is-active lcars-mcp.service >/dev/null || { echo "the service is not running: sudo journalctl -u lcars-mcp.service -n 30"; exit 1; }
rules=$(sudo nft list table inet lcars_mcp)
grep -q "dport $STRICT accept" <<<"$rules" && ! grep -q 'dport 8080' <<<"$rules" || { echo "the fence does not read :$STRICT only: sudo nft list table inet lcars_mcp"; exit 1; }
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8090/mcp)
[ "$code" = 401 ] || { echo "/mcp answered $code after the restart, expected 401"; exit 1; }
echo "   the sidecar restarted on :$STRICT, the fence reads :$STRICT only"

echo "== 8. the door's own tailnet node: tailscaled-mcp.service (userspace, its own socket)"
# claude.ai reaches remote MCP servers on 443 only (claude-ai-mcp #1155), and
# debian's 443 is the console's: the door gets a node of its own, lcars-mcp,
# a second tailscaled in userspace mode (no TUN, routes or DNS of the box's
# touched). Its fence, tailscaled-mcp.nft, keeps its netstack off the box's
# loopback but for the sidecar's 8090 (the unit's comment says why).
DOOR_SOCK=/run/tailscale-mcp/tailscaled.sock
UNIT=/etc/systemd/system/tailscaled-mcp.service
if sudo cmp -s "$MCP/tailscaled-mcp.local.service" "$UNIT" && systemctl is-active tailscaled-mcp.service >/dev/null; then
  echo "   already installed and running"
else
  sudo install -m 0644 "$MCP/tailscaled-mcp.local.service" "$UNIT"
  sudo systemctl daemon-reload
  sudo systemctl reset-failed tailscaled-mcp.service 2>/dev/null || true
  sudo systemctl enable tailscaled-mcp.service
  sudo systemctl restart tailscaled-mcp.service
fi
for _ in 1 2 3 4 5 6 7 8 9 10; do sudo test -S "$DOOR_SOCK" && break; sleep 1; done
systemctl is-active tailscaled-mcp.service >/dev/null || { echo "tailscaled-mcp.service is not running: sudo journalctl -u tailscaled-mcp.service -n 30"; exit 1; }
sudo test -S "$DOOR_SOCK" || { echo "no socket at $DOOR_SOCK after 10 seconds: sudo journalctl -u tailscaled-mcp.service -n 30"; exit 1; }
sudo nft list table inet lcars_mcp_node >/dev/null || { echo "its fence (nft table lcars_mcp_node) is not loaded: sudo journalctl -u tailscaled-mcp.service -n 30"; exit 1; }
echo "   running, its fence loaded (loopback only to 8090)"

echo "== 9. its login (yours, in the browser): the node lcars-mcp"
door_json() { sudo tailscale --socket="$DOOR_SOCK" status --json 2>/dev/null; }
door_field() { door_json | python3 -c '
import json, sys
d = json.load(sys.stdin)
print(d.get("BackendState", "") if sys.argv[1] == "state" else (d.get("Self") or {}).get("DNSName", "").rstrip("."))' "$1"; }
state=$(door_field state || true)
if [ "$state" = "Running" ]; then
  echo "   already logged in, as $(door_field name)"
else
  echo "   Open the URL tailscale prints below in your browser and sign in to the tailnet;"
  echo "   this step waits for it (10 minutes; run install.sh again if it runs out)."
  # no auth key, ever: the URL is the login, and the node is yours
  sudo tailscale --socket="$DOOR_SOCK" up --hostname=lcars-mcp --accept-dns=false --accept-routes=false --timeout=10m \
    || { echo "the login did not finish: run install.sh again for a new URL"; exit 1; }
fi
name=$(door_field name)
want=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["issuer"].split("//",1)[1].split("/")[0])' "$MCP/config.local.json")
[ "$name" = "$want" ] || { echo "the node is '$name', the sidecar's issuer names '$want': admin console > Machines, remove an older lcars-mcp and rename this one lcars-mcp, then run install.sh again"; exit 1; }
echo "   logged in as $name"
cat <<'EOF'
   In the admin console (login.tailscale.com/admin), for the machine lcars-mcp:
     - Machines > lcars-mcp > ... > Disable key expiry (else the door shuts in 180 days)
     - Access controls: the nodeAttrs entry with "attr": ["funnel"] targets it too
       (preflight's step 3 says if not)
EOF

echo "== 10. the pre-flight (it changes nothing; the Funnel command it ends with is yours to type)"
bash "$MCP/preflight.sh"

echo "== done. Resident memory (KB):"
ps -o rss=,cmd= -p "$(systemctl show tailscaled-mcp.service -p MainPID --value)" || true
ps -o rss=,cmd= -p "$(systemctl show lcars-mcp.service -p MainPID --value)" || true
echo "Nothing new is on the internet: the door opens with the Funnel command above, typed by you."
