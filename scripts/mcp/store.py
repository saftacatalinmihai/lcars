"""The MCP sidecar's own file: the passphrase, the lock, the clients, and
each code and token as a hash (docs/design/mcp-server.md 4.4).

Why a file and not journal entries: a hash of the passphrase is an offline
guessing target and every limited login reads the journal; refresh tokens
rotate a row every hour, which would churn the mirror and the backups; and
the journal is what this gate protects, so its keys must not be writable
through it. What the captain should see is in the journal (mcp_client,
mcp_log), written by lcars_mcp.py.

Values are never stored: a code or a token is 256 random bits, so SHA-256
of it is enough (nothing to guess); the passphrase is guessable, so it is
scrypt (n=2^15, r=8, p=1, 16-byte salt). The file is 0600, the service
user's alone; admin.py, run as root, hands it back to that user.

Standard library only, so admin.py runs without the venv.
"""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time

SCRYPT = dict(n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)
MIN_PASSPHRASE = 20

# 4.2: five wrong in 15 minutes lock /authorize for 15 minutes, for
# everyone (one user: a per-IP lock only helps an attacker with many IPs);
# twenty in a day lock it until `admin.py unlock`.
SHORT_WINDOW, SHORT_MAX, SHORT_LOCK = 15 * 60, 5, 15 * 60
DAY_WINDOW, DAY_MAX = 24 * 3600, 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS failures (at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS clients (
  client_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,              -- 'dcr', 'cimd', or 'admin' (admin.py mint's "try")
  name TEXT NOT NULL,
  redirect_uris TEXT NOT NULL,     -- JSON list
  created REAL NOT NULL,
  signed_in REAL,                  -- the last good sign-in (a DCR one unused 24h is dropped)
  entry_id INTEGER                 -- its mcp_client entry, once written
);
CREATE TABLE IF NOT EXISTS codes (
  hash TEXT PRIMARY KEY, client_id TEXT NOT NULL, redirect_uri TEXT NOT NULL,
  challenge TEXT NOT NULL, scopes TEXT NOT NULL, resource TEXT NOT NULL,
  family TEXT NOT NULL, expires REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tokens (
  hash TEXT PRIMARY KEY, type TEXT NOT NULL,      -- 'access' or 'refresh'
  client_id TEXT NOT NULL, scopes TEXT NOT NULL, resource TEXT NOT NULL,
  family TEXT NOT NULL, expires REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS tokens_family ON tokens(family);
CREATE INDEX IF NOT EXISTS tokens_client ON tokens(client_id);
-- lines for the day's mcp_log from admin.py, which holds no journal login:
-- the service writes them at its next sync, then deletes them
CREATE TABLE IF NOT EXISTS notes (at REAL NOT NULL, line TEXT NOT NULL);
"""


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def new_secret():
    return secrets.token_urlsafe(32)  # 256 bits


class Store:
    def __init__(self, path):
        self.path = str(path)
        fresh = not os.path.exists(self.path)
        old = os.umask(0o077)
        try:
            self.db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        finally:
            os.umask(old)
        if fresh:
            os.chmod(self.path, 0o600)
        # the rollback journal, not WAL: admin.py (root) writing a -wal file
        # the service user could not open would lock the service out
        self.db.execute("PRAGMA journal_mode=DELETE")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    # ---------------------------------------------------------- meta
    def get(self, k, default=None):
        r = self.db.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return r[0] if r else default

    def put(self, k, v):
        if v is None:
            self.db.execute("DELETE FROM meta WHERE k=?", (k,))
        else:
            self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))

    # ---------------------------------------------------------- the passphrase
    def set_passphrase(self, phrase):
        if len(phrase) < MIN_PASSPHRASE:
            raise ValueError(f"the passphrase must be {MIN_PASSPHRASE} characters or more")
        salt = os.urandom(16)
        h = hashlib.scrypt(phrase.encode(), salt=salt, **SCRYPT)
        self.put("passphrase", json.dumps({"salt": salt.hex(), "hash": h.hex()}))

    def has_passphrase(self):
        return self.get("passphrase") is not None

    def check_passphrase(self, phrase):
        rec = self.get("passphrase")
        if rec is None:
            return False
        rec = json.loads(rec)
        h = hashlib.scrypt(phrase.encode(), salt=bytes.fromhex(rec["salt"]), **SCRYPT)
        return hmac.compare_digest(h.hex(), rec["hash"])

    # ---------------------------------------------------------- the lock
    def lock_state(self, now=None):
        """None when open, else ('hard', None) or ('short', until)."""
        now = now or time.time()
        if self.get("hard_lock"):
            return ("hard", None)
        until = float(self.get("lock_until", 0))
        if until > now:
            return ("short", until)
        return None

    def record_failure(self, now=None):
        """Count a wrong passphrase; returns the lock it set, if one."""
        now = now or time.time()
        self.db.execute("INSERT INTO failures VALUES (?)", (now,))
        self.db.execute("DELETE FROM failures WHERE at < ?", (now - DAY_WINDOW,))
        day = self.db.execute("SELECT count(*) FROM failures").fetchone()[0]
        short = self.db.execute("SELECT count(*) FROM failures WHERE at >= ?",
                                (now - SHORT_WINDOW,)).fetchone()[0]
        if day >= DAY_MAX:
            self.put("hard_lock", "1")
            return ("hard", None)
        if short >= SHORT_MAX:
            # the lock lasts as long as the window, so the five that set it
            # have left the window when it ends; they still count for the day
            self.put("lock_until", now + SHORT_LOCK)
            return ("short", now + SHORT_LOCK)
        return None

    def unlock(self):
        self.put("hard_lock", None)
        self.put("lock_until", None)
        self.db.execute("DELETE FROM failures")

    # ---------------------------------------------------------- clients
    def client(self, client_id):
        r = self.db.execute("SELECT client_id, kind, name, redirect_uris, created, signed_in, entry_id "
                            "FROM clients WHERE client_id=?", (client_id,)).fetchone()
        if not r:
            return None
        return dict(client_id=r[0], kind=r[1], name=r[2], redirect_uris=json.loads(r[3]),
                    created=r[4], signed_in=r[5], entry_id=r[6])

    def clients(self):
        ids = [r[0] for r in self.db.execute("SELECT client_id FROM clients")]
        return [self.client(i) for i in ids]

    def add_client(self, client_id, kind, name, redirect_uris, now=None):
        self.db.execute("INSERT OR REPLACE INTO clients (client_id, kind, name, redirect_uris, created, signed_in, entry_id) "
                        "VALUES (?,?,?,?,?, (SELECT signed_in FROM clients WHERE client_id=?),"
                        " (SELECT entry_id FROM clients WHERE client_id=?))",
                        (client_id, kind, name, json.dumps(redirect_uris), now or time.time(), client_id, client_id))

    def registrations_since(self, since):
        return self.db.execute("SELECT count(*) FROM clients WHERE kind='dcr' AND created >= ?",
                               (since,)).fetchone()[0]

    def signed_in(self, client_id, entry_id, now=None):
        self.db.execute("UPDATE clients SET signed_in=?, entry_id=? WHERE client_id=?",
                        (now or time.time(), entry_id, client_id))

    def cut_off(self, client_id):
        """A client the captain revoked: every token and code gone, and its
        entry forgotten, so un-ticking the entry restores nothing (4.5)."""
        self.db.execute("DELETE FROM tokens WHERE client_id=?", (client_id,))
        self.db.execute("DELETE FROM codes WHERE client_id=?", (client_id,))
        self.db.execute("UPDATE clients SET entry_id=NULL WHERE client_id=?", (client_id,))

    def drop_unused_registrations(self, now=None):
        now = now or time.time()
        gone = [r[0] for r in self.db.execute(
            "SELECT client_id FROM clients WHERE kind='dcr' AND signed_in IS NULL AND created < ?",
            (now - 24 * 3600,))]
        for c in gone:
            self.db.execute("DELETE FROM clients WHERE client_id=?", (c,))
            self.cut_off(c)
        return gone

    # ---------------------------------------------------------- codes
    def add_code(self, client_id, redirect_uri, challenge, scopes, resource, ttl=60, now=None):
        code, family = new_secret(), new_secret()
        self.db.execute("INSERT INTO codes VALUES (?,?,?,?,?,?,?,?,0)",
                        (digest(code), client_id, redirect_uri, challenge, " ".join(scopes), resource,
                         family, (now or time.time()) + ttl))
        return code

    def take_code(self, code, now=None):
        """The code's record, marked used; a second use revokes everything
        issued from the first (RFC 9700 4.2.4) and gives ('replayed', None)."""
        now = now or time.time()
        h = digest(code)
        r = self.db.execute("SELECT client_id, redirect_uri, challenge, scopes, resource, family, expires, used "
                            "FROM codes WHERE hash=?", (h,)).fetchone()
        if not r:
            return ("unknown", None)
        rec = dict(client_id=r[0], redirect_uri=r[1], challenge=r[2], scopes=r[3].split(), resource=r[4],
                   family=r[5], expires=r[6])
        if r[7]:
            self.revoke_family(rec["family"])
            return ("replayed", rec)
        self.db.execute("UPDATE codes SET used=1 WHERE hash=?", (h,))
        if rec["expires"] < now:
            return ("expired", rec)
        return ("ok", rec)

    # ---------------------------------------------------------- tokens
    def issue(self, client_id, scopes, resource, family, access_ttl=3600, refresh_ttl=30 * 86400, now=None):
        now = now or time.time()
        access, refresh = new_secret(), new_secret()
        sc = " ".join(scopes)
        self.db.execute("INSERT INTO tokens VALUES (?,?,?,?,?,?,?,0)",
                        (digest(access), "access", client_id, sc, resource, family, now + access_ttl))
        self.db.execute("INSERT INTO tokens VALUES (?,?,?,?,?,?,?,0)",
                        (digest(refresh), "refresh", client_id, sc, resource, family, now + refresh_ttl))
        return access, refresh

    def token(self, value, type_, now=None):
        now = now or time.time()
        r = self.db.execute("SELECT client_id, scopes, resource, family, expires, used FROM tokens "
                            "WHERE hash=? AND type=?", (digest(value), type_)).fetchone()
        if not r:
            return None
        return dict(client_id=r[0], scopes=r[1].split(), resource=r[2], family=r[3], expires=r[4],
                    used=bool(r[5]), expired=r[4] < now)

    def use_refresh(self, value):
        self.db.execute("UPDATE tokens SET used=1 WHERE hash=? AND type='refresh'", (digest(value),))
        # the access tokens issued beside the old refresh die with it: the
        # client has its new pair, and one live access token per family is
        # all it needs
        fam = self.db.execute("SELECT family FROM tokens WHERE hash=?", (digest(value),)).fetchone()
        if fam:
            self.db.execute("DELETE FROM tokens WHERE family=? AND type='access'", (fam[0],))

    def mint(self, client_id, scopes, resource, ttl, now=None):
        """admin.py mint: one access token, no refresh (it ends when it
        ends; mint again), its own family so a revoke takes only it."""
        now = now or time.time()
        access = new_secret()
        self.db.execute("INSERT INTO tokens VALUES (?,?,?,?,?,?,?,0)",
                        (digest(access), "access", client_id, " ".join(scopes), resource, "mint-" + new_secret(),
                         now + ttl))
        return access

    def live_tokens(self, client_id, now=None):
        return self.db.execute("SELECT count(*) FROM tokens WHERE client_id=? AND expires >= ? AND used=0",
                               (client_id, now or time.time())).fetchone()[0]

    def queue_note(self, line, now=None):
        self.db.execute("INSERT INTO notes VALUES (?,?)", (now or time.time(), line))

    def take_notes(self):
        """The queued lines, oldest first, and gone from the queue."""
        rows = self.db.execute("SELECT rowid, line FROM notes ORDER BY at, rowid").fetchall()
        if rows:
            self.db.execute("DELETE FROM notes WHERE rowid <= ?", (rows[-1][0],))
        return [r[1] for r in rows]

    def counts_by_kind(self, now=None):
        """{kind: (access, refresh)}, live tokens only: what status shows."""
        out = {}
        for kind, type_, n in self.db.execute(
                "SELECT c.kind, t.type, count(*) FROM tokens t JOIN clients c ON c.client_id=t.client_id "
                "WHERE t.expires >= ? AND t.used=0 GROUP BY c.kind, t.type", (now or time.time(),)):
            a, r = out.get(kind, (0, 0))
            out[kind] = (a + n, r) if type_ == "access" else (a, r + n)
        return out

    def revoke_family(self, family):
        self.db.execute("DELETE FROM tokens WHERE family=?", (family,))

    def revoke_value(self, value):
        """POST /revoke: an access token alone; a refresh token with its family."""
        h = digest(value)
        r = self.db.execute("SELECT type, family FROM tokens WHERE hash=?", (h,)).fetchone()
        if not r:
            return None
        if r[0] == "refresh":
            self.revoke_family(r[1])
        else:
            self.db.execute("DELETE FROM tokens WHERE hash=?", (h,))
        return r[0]

    def revoke_all(self):
        n = self.db.execute("SELECT count(*) FROM tokens").fetchone()[0]
        self.db.execute("DELETE FROM tokens")
        self.db.execute("DELETE FROM codes")
        return n

    def sweep(self, now=None):
        """Expired codes and tokens go; a used refresh token is kept until
        it would have expired, so its replay is still recognised."""
        now = now or time.time()
        self.db.execute("DELETE FROM codes WHERE expires < ?", (now - 3600,))
        self.db.execute("DELETE FROM tokens WHERE expires < ?", (now,))

    def counts(self):
        q = lambda s: self.db.execute(s).fetchone()[0]
        return dict(clients=q("SELECT count(*) FROM clients"),
                    access=q("SELECT count(*) FROM tokens WHERE type='access'"),
                    refresh=q("SELECT count(*) FROM tokens WHERE type='refresh' AND used=0"))
