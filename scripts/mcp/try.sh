#!/usr/bin/env bash
# The MCP door tried directly, from any computer, with no app in the path
# (docs/design/mcp-server.md section 11, slice 6): the token admin.py mint
# printed, then initialize, notifications/initialized, tools/list,
# list_entries for today and get_entry of the first - each step's status and
# a line on what came back; the first failure stops it with the body, exit 1.
#
#   bash try.sh                 # asks for the token (not echoed)
#   bash try.sh - [URL] < file  # the token on stdin
#   bash try.sh TOKEN [URL]     # works, but leaves the token in the shell's history
#
# URL defaults to $LCARS_MCP_URL, else the box's door: the issuer in
# config.local.json beside this file (else config.json's), as the sidecar reads it. Needs bash, curl and
# python3 only (no venv). The token is never echoed or put on a command
# line: curl reads its header from a file only this user can read, deleted
# on exit.
set -u
here=$(cd "$(dirname "$0")" && pwd)
cfg=$here/config.local.json
[ -f "$cfg" ] || cfg=$here/config.json
URL=${2:-${LCARS_MCP_URL:-$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["issuer"] + "/mcp")' "$cfg")}}
tok=${1:--}
if [ "$tok" = "-" ]; then
  if [ -t 0 ]; then
    IFS= read -rs -p "Token (from admin.py mint): " tok
    echo
  else
    IFS= read -r tok
  fi
fi
tok=${tok//[$'\r\n\t ']/}
[ -n "$tok" ] || { echo "try: no token" >&2; exit 2; }

dir=$(mktemp -d) || exit 2
trap 'rm -rf "$dir"' EXIT
chmod 700 "$dir"
(umask 077; printf 'Authorization: Bearer %s\n' "$tok" >"$dir/auth")
unset tok
proto=2025-06-18 # until the initialize answer names the server's
sid=

# post NAME JSON: the answer's body in $dir/body, its status in $st
post() {
  local extra=()
  [ -n "$sid" ] && extra+=(-H "Mcp-Session-Id: $sid")
  st=$(curl -sS --max-time 20 -o "$dir/body" -D "$dir/head" -w '%{http_code}' -X POST "$URL" \
    -H @"$dir/auth" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
    -H "MCP-Protocol-Version: $proto" "${extra[@]}" --data-binary "$2" 2>"$dir/err") || st="000"
}

# fail STEP: what went wrong, the body, exit 1
fail() {
  echo "FAIL $1: HTTP $st" >&2
  [ -s "$dir/err" ] && cat "$dir/err" >&2
  head -c 2000 "$dir/body" >&2 2>/dev/null
  echo >&2
  exit 1
}

# what python3 reads of a JSON-RPC answer (plain JSON or one SSE event)
read_rpc() {
  python3 - "$dir/body" "$1" <<'PY'
import json, sys
raw = open(sys.argv[1], encoding="utf-8", errors="replace").read()
if raw.lstrip().startswith(("event:", "data:")):
    raw = [l[5:].strip() for l in raw.splitlines() if l.startswith("data:")][-1]
m = json.loads(raw)
if "error" in m:
    sys.exit("error: " + json.dumps(m["error"])[:300])
r = m["result"]
what = sys.argv[2]
if what == "init":
    print(r["protocolVersion"], r["serverInfo"]["name"], r["serverInfo"].get("version", ""), sep="\t")
elif what == "tools":
    print(" ".join(sorted(t["name"] for t in r["tools"])))
else:
    if r.get("isError"):
        sys.exit("tool error: " + json.dumps(r.get("content"))[:300])
    d = r.get("structuredContent") or json.loads(r["content"][0]["text"])
    if what == "list":
        ids = [e["id"] for e in d.get("entries", [])]
        print(len(ids), ids[0] if ids else "", sep="\t")
    else:
        print(d["id"], d.get("kind", ""), len(d.get("content") or ""), (d.get("title") or "")[:60], sep="\t")
PY
}

echo "MCP door: $URL"
post initialize '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"lcars-try","version":"1"}}}'
[ "$st" = 200 ] || fail initialize
out=$(read_rpc init) || fail initialize
IFS=$'\t' read -r proto name ver <<<"$out"
sid=$(grep -i '^mcp-session-id:' "$dir/head" | cut -d' ' -f2 | tr -d '\r')
echo "ok   initialize                 $st  $name $ver, protocol $proto"

post initialized '{"jsonrpc":"2.0","method":"notifications/initialized"}'
case "$st" in 200|202|204) ;; *) fail notifications/initialized ;; esac
echo "ok   notifications/initialized  $st"

post tools '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
[ "$st" = 200 ] || fail tools/list
out=$(read_rpc tools) || fail tools/list
echo "ok   tools/list                 $st  $out"

today=$(date +%F)
post list "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/call\",\"params\":{\"name\":\"list_entries\",\"arguments\":{\"date\":\"$today\",\"limit\":5}}}"
[ "$st" = 200 ] || fail list_entries
out=$(read_rpc list) || fail list_entries
IFS=$'\t' read -r n first <<<"$out"
if [ "$n" = 0 ]; then
  post list '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"list_entries","arguments":{"limit":5}}}'
  [ "$st" = 200 ] || fail list_entries
  out=$(read_rpc list) || fail list_entries
  IFS=$'\t' read -r n first <<<"$out"
  echo "ok   list_entries               $st  none on $today; the newest: $n, first #$first"
else
  echo "ok   list_entries               $st  $n on $today, first #$first"
fi
[ -n "$first" ] || { echo "ok   (no entry to read: the journal is empty to this login)"; exit 0; }

post get "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"tools/call\",\"params\":{\"name\":\"get_entry\",\"arguments\":{\"id\":$first}}}"
[ "$st" = 200 ] || fail get_entry
out=$(read_rpc get) || fail get_entry
IFS=$'\t' read -r id kind len title <<<"$out"
echo "ok   get_entry                  $st  #$id $kind, $len characters: $title"
echo "The door works: this token reads the journal."
