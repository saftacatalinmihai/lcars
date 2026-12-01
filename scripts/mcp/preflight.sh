#!/bin/bash
# The MCP door's pre-flight: docs/design/mcp-server.md section 7, "Opening
# the door" and "The door's own node". The captain's, on the box, as the
# journal's owner:
#
#   bash ~/lcars/scripts/mcp/preflight.sh          # before: every check, then the Funnel command to type
#   bash ~/lcars/scripts/mcp/preflight.sh after    # once Funnel is on: what serves where, and the phone's checks
#   bash ~/lcars/scripts/mcp/preflight.sh read     # after a sign-in: the day's mcp_log, admin.py status, the unit's log
#   bash ~/lcars/scripts/mcp/preflight.sh close    # once the new door works: the command that closes debian's old :8443
#   bash ~/lcars/scripts/mcp/preflight.sh off      # the command that shuts the door
#
# Two tailnet nodes on this box since slice 5 (claude.ai reaches remote
# servers on 443 only, anthropics/claude-ai-mcp #1155): debian, the
# console's (its :443 tailnet only, never Funnel), and lcars-mcp, the
# door's own (tailscaled-mcp.service, a second tailscaled in userspace mode
# on its own socket), whose :443 is Funnelled to the sidecar. Every
# tailscale call that is the door's goes through that socket ($TS_DOOR);
# debian's are bare.
#
# It CHANGES NOTHING: no tailscale command that sets anything, no restart,
# no write. Every step only reads, so a run that stops is simply run again
# (resumable by being idempotent), and it stops at the first failed check,
# naming it and the fix. The Funnel command itself is printed for the
# captain to type: opening the journal to the internet is his hand alone.
# It prints no secret: the passphrase is never read (admin.py says "set"),
# and the mcp login is not used (the sidecar is asked as any client is).
# sudo is asked for admin.py's status, the fence's table and the unit's
# journal only.
#
# What it cannot see from the box: the internet's side. A request from the
# box to a ts.net name goes over the tailnet, not the Funnel, so the
# "after" checks that prove the door are the phone's, off Wi-Fi and off
# the tailnet (printed, with what each must answer).
#
# Every outside command can be stood in for (scripts/test_preflight.py):
# TAILSCALE, SYSTEMCTL, SUDO, JOURNALCTL, CURL, NFT, PS, ADMIN, SIDECAR, API,
# LCARS_CLI, DOOR_SOCKET.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TAILSCALE=${TAILSCALE:-tailscale}
SYSTEMCTL=${SYSTEMCTL:-systemctl}
SUDO=${SUDO-sudo}   # "" (a test) runs the command bare
JOURNALCTL=${JOURNALCTL:-journalctl}
CURL=${CURL:-curl}
NFT=${NFT:-nft}
PS=${PS:-ps}
ADMIN=${ADMIN:-"python3 $HERE/admin.py"}
SIDECAR=${SIDECAR:-http://127.0.0.1:8090}
LCARS_CLI=${LCARS_CLI:-$HOME/lcars/bin/lcars-cli}
API=${API:-http://127.0.0.1:8081}
DOOR_SOCKET=${DOOR_SOCKET:-/run/tailscale-mcp/tailscaled.sock}
DOOR_UNIT=tailscaled-mcp.service
CONFIG=${LCARS_MCP_CONFIG:-$HERE/config.local.json}
[ -f "$CONFIG" ] || CONFIG="$HERE/config.json"
ISSUER=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["issuer"].rstrip("/"))' "$CONFIG")
HOSTPORT=${ISSUER#https://}
NAME=${HOSTPORT%%:*}
PORT=${HOSTPORT##*:}
[ "$PORT" = "$HOSTPORT" ] && PORT=443
UP=${SIDECAR#http://}
TS_DOOR="$TAILSCALE --socket=$DOOR_SOCKET"
FUNNEL_ON="sudo tailscale --socket=$DOOR_SOCKET funnel --bg --https=$PORT http://$UP"
FUNNEL_OFF="sudo tailscale --socket=$DOOR_SOCKET funnel --https=$PORT off"
# slice 4's door, on the console's node: closed once the new one works
OLD_PORT=8443
OLD_OFF="sudo tailscale funnel --https=$OLD_PORT off"

n=0
step() { n=$((n + 1)); printf '\n== %d. %s\n' "$n" "$1"; }
ok() { printf '   ok   %s\n' "$1"; }
fail() { printf '   FAIL %s\n' "$1"; [ $# -gt 1 ] && printf '        fix: %s\n' "$2"; printf '\nStopped at step %d. Fix it, then run this again.\n' "$n"; exit 1; }
note() { printf '        %s\n' "$1"; }

# tailscale's own JSON, read with python (no jq on the box)
ts_status() { $TAILSCALE status --json 2>/dev/null; }    # debian, the console's node
ts_serve() { $TAILSCALE serve status --json 2>/dev/null; }
door_status() { $TS_DOOR status --json 2>/dev/null; }     # lcars-mcp, the door's own
door_serve() { $TS_DOOR serve status --json 2>/dev/null; }
self_of() { # a field of Self, its trailing dot gone
  python3 -c 'import json,sys; print(str((json.load(sys.stdin).get("Self") or {}).get(sys.argv[1],"")).rstrip("."))' "$1" 2>/dev/null
}
field_of() { # a top-level field
  python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1],""))' "$1" 2>/dev/null
}
rss_of() { # the resident KB of a unit's main process, or nothing
  local pid; pid=$($SYSTEMCTL show "$1" -p MainPID --value 2>/dev/null)
  [ -n "$pid" ] && [ "$pid" != 0 ] && $PS -o rss= -p "$pid" 2>/dev/null | tr -d ' '
}
# a key of Self's capabilities (CapMap, else the older Capabilities list)
has_cap() {
  python3 -c '
import json, sys
s = json.load(sys.stdin).get("Self") or {}
caps = list((s.get("CapMap") or {}).keys()) + list(s.get("Capabilities") or [])
want = sys.argv[1]
hit = [c for c in caps if c == want or c.startswith(want + "?")]
print(hit[0] if hit else "")' "$1"
}
# "on", "tailnet" or "" for host:port in the serve config
serve_of() {
  python3 -c '
import json, sys
raw = sys.stdin.read().strip()
c = json.loads(raw) if raw else {}
hp = sys.argv[1]
served = hp in (c.get("Web") or {}) or sys.argv[2] in (c.get("TCP") or {})
print("on" if (c.get("AllowFunnel") or {}).get(hp) else "tailnet" if served else "")' "$1" "$2"
}
# the proxy of host:port's "/" handler, or ""
proxy_of() {
  python3 -c '
import json, sys
raw = sys.stdin.read().strip()
c = json.loads(raw) if raw else {}
h = ((c.get("Web") or {}).get(sys.argv[1]) or {}).get("Handlers") or {}
print((h.get("/") or {}).get("Proxy", ""))' "$1"
}
# status code and one header of a request to the sidecar, with a Host of our choosing
probe() { # path host -> "code|www-authenticate"
  $CURL -s -o /dev/null -D - --max-time 5 -H "Host: $2" "$SIDECAR$1" 2>/dev/null | python3 -c '
import sys
code, wa = "000", ""
for line in sys.stdin:
    if line.startswith("HTTP/"):
        code = line.split()[1]
    elif line.lower().startswith("www-authenticate:"):
        wa = line.split(":", 1)[1].strip()
print(code + "|" + wa)'
}

before() {
  echo "The MCP door's pre-flight: $ISSUER/mcp (nothing is changed by this script)"

  step "debian, the console's node: up, and not the door"
  st=$(ts_status) || fail "tailscale status answers nothing" "is tailscaled running? (systemctl status tailscaled)"
  CONSOLE=$(self_of DNSName <<<"$st")
  [ -n "$CONSOLE" ] || fail "debian's tailscaled names no node" "systemctl status tailscaled"
  [ "$CONSOLE" != "$NAME" ] || fail "the issuer names the console's own node ($NAME)" \
    "the door has its own node since slice 5: the issuer in $CONFIG is https://lcars-mcp.<tailnet>.ts.net"
  ok "$CONSOLE (the console's; the door is $NAME)"

  step "the door's node: $DOOR_UNIT up, fenced, logged in, named $NAME"
  [ "$($SYSTEMCTL is-active $DOOR_UNIT 2>/dev/null)" = "active" ] || fail "$DOOR_UNIT is not active" \
    "bash $HERE/install.sh (step 8 installs and starts it)"
  ok "$DOOR_UNIT active"
  $SUDO $NFT list table inet lcars_mcp_node >/dev/null 2>&1 || fail "its fence (nft table lcars_mcp_node) is not loaded: a tailnet peer could reach the box's loopback through it" \
    "sudo systemctl restart $DOOR_UNIT (its ExecStartPost loads $HERE/tailscaled-mcp.nft)"
  ok "its fence is loaded: loopback only to the sidecar's ${UP##*:}"
  dst=$(door_status) || fail "the door's node answers nothing on $DOOR_SOCKET" "sudo journalctl -u $DOOR_UNIT -n 30"
  bs=$(field_of BackendState <<<"$dst")
  [ "$bs" != "NeedsLogin" ] || fail "the door's node is not logged in" "bash $HERE/install.sh (step 9 prints the login URL for your browser)"
  [ "$bs" = "Running" ] || fail "the door's node is '$bs', not Running" "sudo journalctl -u $DOOR_UNIT -n 30"
  dns=$(self_of DNSName <<<"$dst")
  [ "$dns" = "$NAME" ] || fail "the door's node is '$dns', the config's issuer names '$NAME'" \
    "admin console > Machines: an older lcars-mcp holds the name (remove it), then rename this one lcars-mcp"
  ok "$dns, Running"

  step "the tailnet policy lets the door's node use Funnel on $PORT"
  [ -n "$(has_cap https <<<"$dst")" ] || fail "no 'https' capability: HTTPS certificates are off for the tailnet" \
    "admin console > DNS > HTTPS Certificates: Enable"
  ok "HTTPS certificates on"
  [ -n "$(has_cap funnel <<<"$dst")" ] || fail "no 'funnel' node attribute on $NAME (the policy targets nodes: debian may have it and this one not)" \
    "admin console > Access controls: the nodeAttrs entry with \"attr\": [\"funnel\"] must target this node too (its owner, autogroup:member, or a tag it carries)"
  ok "the funnel node attribute"
  fp=$(has_cap https://tailscale.com/cap/funnel-ports <<<"$dst")
  if [ -n "$fp" ]; then
    ports=${fp#*ports=}
    [[ ",$ports," == *",$PORT,"* ]] || fail "Funnel ports allowed here: $ports, not $PORT" \
      "the policy's funnel-ports attribute must list $PORT (or drop it: the default is 443,8443,10000)"
    ok "port $PORT among the allowed Funnel ports ($ports)"
  else
    ok "no funnel-ports attribute: the default ports, 443, 8443 and 10000"
  fi

  step "what serves today: debian's :443 tailnet only, the door's :$PORT free or the sidecar's"
  sv=$(ts_serve)
  s443=$(serve_of "$CONSOLE:443" 443 <<<"$sv")
  [ "$s443" != "on" ] || fail "debian's :443 is ON THE INTERNET (Funnel): the console is public" "sudo tailscale funnel --https=443 off, at once"
  ok "debian's :443 is ${s443:-not served} (never Funnel)"
  if [ "$(serve_of "$CONSOLE:$OLD_PORT" "$OLD_PORT" <<<"$sv")" = "on" ]; then
    note "debian's :$OLD_PORT (slice 4's door) is still on Funnel: closed once the new door works (preflight.sh close)"
  fi
  dsv=$(door_serve)
  door_open=
  sp=$(serve_of "$NAME:$PORT" "$PORT" <<<"$dsv")
  if [ -n "$sp" ]; then
    px=$(proxy_of "$NAME:$PORT" <<<"$dsv")
    [ "$px" = "$SIDECAR" ] || fail "the door's :$PORT already serves '$px', not the sidecar" \
      "sudo tailscale --socket=$DOOR_SOCKET serve --https=$PORT off, then run this again"
    ok "the door's :$PORT already proxies to the sidecar ($sp)"
    [ "$sp" = "on" ] && door_open=1
  else
    ok "the door's :$PORT is free"
  fi

  step "the sidecar is up, on ${UP}"
  [ "$($SYSTEMCTL is-active lcars-mcp.service 2>/dev/null)" = "active" ] || fail "lcars-mcp.service is not active" \
    "sudo systemctl start lcars-mcp.service; sudo journalctl -u lcars-mcp -n 30"
  ok "lcars-mcp.service active"
  r=$(probe /mcp "$HOSTPORT")
  [ "${r%%|*}" != "421" ] || fail "the sidecar refuses Host $HOSTPORT (421): Funnel's requests would all be refused" \
    "the issuer in $CONFIG must be $ISSUER, then: sudo systemctl restart lcars-mcp.service"
  [ "${r%%|*}" = "401" ] || fail "/mcp answers ${r%%|*}, not 401" "sudo journalctl -u lcars-mcp -n 30"
  ok "/mcp with Host $HOSTPORT: 401 (the Host Funnel passes on is let through)"
  [[ "${r#*|}" == *"resource_metadata=\"$ISSUER/.well-known/oauth-protected-resource/mcp\""* ]] \
    || fail "its WWW-Authenticate does not name $ISSUER's metadata: '${r#*|}'" "the issuer in $CONFIG, then restart the unit"
  ok "WWW-Authenticate names $ISSUER/.well-known/oauth-protected-resource/mcp"
  iss=$($CURL -s --max-time 5 -H "Host: $HOSTPORT" "$SIDECAR/.well-known/oauth-authorization-server" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("issuer",""))' 2>/dev/null)
  [ "$iss" = "$ISSUER" ] || fail "the metadata's issuer is '$iss', not $ISSUER" "the issuer in $CONFIG, then restart the unit"
  ok "RFC 8414's issuer: $ISSUER"
  r=$(probe /ui/ "$HOSTPORT")
  [ "${r%%|*}" = "404" ] || fail "/ui/ answers ${r%%|*} on the sidecar, not 404" "it must serve nothing but its own routes"
  ok "/ui/: 404 (the sidecar serves nothing else)"

  step "the sidecar reaches the journal on the strict port, and the internet on 443"
  $CURL -s -o /dev/null --max-time 3 "$API/health" || fail "nothing answers on 127.0.0.1:8081" \
    "step 7 of install.sh: export LCARS_STRICT_PORT=8081 in ~/.env"
  ok "127.0.0.1:8081 answers"
  lines=$($SUDO $JOURNALCTL -u lcars-mcp.service -n 400 --no-pager -o cat 2>/dev/null | grep 'egress check' || true)
  [ -n "$lines" ] || fail "no 'egress check' line in the unit's log (a sidecar started before the probe was deployed)" \
    "sudo systemctl restart lcars-mcp.service, then run this again"
  last=$(tail -n "$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1])).get("cimd_hosts",[])))' "$CONFIG")" <<<"$lines")
  while IFS= read -r l; do note "$l"; done <<<"$last"
  ! grep -q FAILED <<<"$last" || fail "the unit cannot reach a CIMD host (above)" \
    "DNS goes only to 100.100.100.100 and out only to 443 (lcars-mcp.nft): is tailscale's resolver in /etc/resolv.conf?"
  ok "every CIMD host resolves and connects from inside the unit's fence"

  step "the passphrase is set, sign-in open"
  as=$($SUDO $ADMIN status 2>&1) || fail "admin.py status failed: $as"
  grep -q '^passphrase: set' <<<"$as" || fail "no MCP passphrase" "sudo python3 $HERE/admin.py passphrase"
  grep -q '^sign-in: open' <<<"$as" || fail "sign-in is $(grep '^sign-in' <<<"$as")" "sudo python3 $HERE/admin.py unlock"
  ok "passphrase set, sign-in open"

  if [ -n "$door_open" ]; then
    # already on Funnel to the sidecar: printing the open command again
    # had the captain type it again (11-08), for nothing
    cat <<EOF

All clear, and the door is open: $ISSUER/mcp is on Funnel to the sidecar.
Nothing to type. What serves where: bash $HERE/preflight.sh after
A sign-in's log, and any refusal: bash $HERE/preflight.sh read
To close it:  $FUNNEL_OFF
EOF
    return
  fi
  cat <<EOF

All clear. The door, when you choose to open it (you type it, nothing else does):

   $FUNNEL_ON

Then: bash $HERE/preflight.sh after
And to close it again at any time:  $FUNNEL_OFF
EOF
}

after() {
  echo "The door, once Funnel is on: $ISSUER/mcp"
  step "Funnel serves the door's :$PORT, to the sidecar, and nothing else"
  dsv=$(door_serve)
  [ "$(serve_of "$NAME:$PORT" "$PORT" <<<"$dsv")" = "on" ] || fail "the door's :$PORT is not on Funnel" "$FUNNEL_ON"
  px=$(proxy_of "$NAME:$PORT" <<<"$dsv")
  [ "$px" = "$SIDECAR" ] || fail "the door's :$PORT proxies to '$px', not $SIDECAR: CLOSE IT" "$FUNNEL_OFF"
  ok "$NAME:$PORT on Funnel, to $SIDECAR"
  CONSOLE=$(self_of DNSName <<<"$(ts_status)")
  sv=$(ts_serve)
  [ "$(serve_of "$CONSOLE:443" 443 <<<"$sv")" != "on" ] || fail "debian's :443 is ON THE INTERNET: the console is public" "sudo tailscale funnel --https=443 off, at once"
  ok "debian's :443 still tailnet only"
  if [ "$(serve_of "$CONSOLE:$OLD_PORT" "$OLD_PORT" <<<"$sv")" = "on" ]; then
    note "debian's :$OLD_PORT (slice 4's door) is still on Funnel: once a sign-in works, bash $HERE/preflight.sh close"
  else
    ok "debian's :$OLD_PORT is not on Funnel"
  fi
  rss=$(rss_of $DOOR_UNIT)
  [ -n "$rss" ] && note "the door's node holds $((rss / 1024)) MB resident (MemoryMax 200M)"
  cat <<EOF

Now from a phone OFF the tailnet (Tailscale off, on mobile data), each must answer as said:

   curl -si $ISSUER/mcp | head -5
       HTTP/2 401, and www-authenticate: Bearer resource_metadata="$ISSUER/.well-known/oauth-protected-resource/mcp", scope=...
       (the first request may take some seconds: the node fetches its certificate then)
   curl -si $ISSUER/ui/ | head -1
       HTTP/2 404 (the sidecar's: the console is not here)
   curl -si --max-time 10 https://$CONSOLE/health
       no connection (a timeout or "could not resolve"): debian's :443 is not on the internet

Any other answer: close the door ($FUNNEL_OFF) and tell Number One what you saw.
Then sign in from Claude (the manual's page 14, the URL $ISSUER/mcp), and: bash $HERE/preflight.sh read
EOF
}

close_old() {
  echo "Slice 4's door, debian's :$OLD_PORT: closed once the new one ($ISSUER/mcp) works"
  step "the new door is on Funnel"
  [ "$(serve_of "$NAME:$PORT" "$PORT" <<<"$(door_serve)")" = "on" ] \
    || fail "the new door's :$PORT is not on Funnel: open it, and sign in through it, before closing the old one" "$FUNNEL_ON"
  ok "$NAME:$PORT on Funnel"
  step "debian's :$OLD_PORT"
  CONSOLE=$(self_of DNSName <<<"$(ts_status)")
  old=$(serve_of "$CONSOLE:$OLD_PORT" "$OLD_PORT" <<<"$(ts_serve)")
  if [ -z "$old" ]; then
    ok "closed: nothing serves debian's :$OLD_PORT"
    return 0
  fi
  [ "$old" = "on" ] && what="on Funnel (the internet)" || what="served on the tailnet"
  cat <<EOF
   debian's :$OLD_PORT is $what. To close it (you type it):

   $OLD_OFF

Then from the phone, off the tailnet: curl -si --max-time 10 https://$CONSOLE:$OLD_PORT/mcp
must make no connection, and bash $HERE/preflight.sh close says "closed".
EOF
}

read_after() {
  day=$(TZ=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("tz","UTC"))' "$CONFIG") date +%F)
  step "the day's mcp_log ($day)"
  id=$($LCARS_CLI --json list --kind mcp_log --limit 20 2>/dev/null | python3 -c '
import json, sys
rows = json.load(sys.stdin)
hit = [r for r in rows if r.get("title") == "MCP log " + sys.argv[1]]
print(hit[0]["id"] if hit else "")' "$day" 2>/dev/null || true)
  if [ -n "$id" ]; then $LCARS_CLI get "$id" --raw; else note "no mcp_log for $day yet (no sign-in today, or the console's Connected apps > Log)"; fi
  step "admin.py status (no values; tokens by kind, admin the ones admin.py mint made)"
  $SUDO $ADMIN status
  step "refusals in the unit's last 400 lines (sign-in, token, revoke: why, the client, the peer)"
  ref=$($SUDO $JOURNALCTL -u lcars-mcp.service -n 400 --no-pager -o short-iso 2>/dev/null | grep -E 'refused|not allowed' || true)
  if [ -n "$ref" ]; then printf '%s\n' "$ref" | tail -n 20; else note "none"; fi
  step "the unit's last lines"
  $SUDO $JOURNALCTL -u lcars-mcp.service -n 40 --no-pager -o short-iso
  cat <<EOF

A refused sign-in: send Number One the unit's lines above that say "refused" or
"not allowed" (they name the client's host and redirect, never a secret); the
allowlist in config.local.json is corrected then, as a patch.
EOF
}

case "${1:-before}" in
  before) before ;;
  after) after ;;
  read) read_after ;;
  close) close_old ;;
  off) printf 'To close the door (the journal off the internet at once; apps keep their tokens\nbut cannot reach it):\n\n   %s\n\nTo also take the door node off the tailnet: sudo systemctl stop %s\nTo also end every sign-in: sudo python3 %s/admin.py revoke-all\n' "$FUNNEL_OFF" "$DOOR_UNIT" "$HERE" ;;
  *) echo "usage: $0 [before|after|read|close|off]"; exit 2 ;;
esac
