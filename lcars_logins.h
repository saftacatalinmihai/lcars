#ifndef LCARS_LOGINS_H
#define LCARS_LOGINS_H

// The limited logins: read everything, write only their own entries.
//
// Besides the captain's own login, the server knows logins that may read
// anything in the journal but write nothing but entries of their own kinds.
// A rule in an agent's brief would only be a request, so the server holds the
// line: each has a user of its own, read from the environment by
// LimitedLoginsInit in lcars_http.h (g_limited_logins), and a request that
// authenticated with one (g_conn_login) passes through LimitedAllowed before
// the router. When a login's variables are unset the login does not exist.
//
//   Number One   LCARS_NO1_USER/LCARS_NO1_PASS    owner "no1"
//     The captain's first officer (scripts/no1.py, engineer.py's brief_no1):
//     an engineer session that orders the other engineers, reviews their
//     work and deploys it. It keeps its log in no1_log and asks the captain
//     in task_no1, a Reminders list.
//   Crew         LCARS_CREW_USER/LCARS_CREW_PASS  owner "crew"
//     Scheduled crew roles: headless agents on the VPS, run from cron, that
//     read the journal and write reports (crew_*), and tasks for the captain
//     in task_crew.
//
//   The steward  LCARS_STEWARD_USER/LCARS_STEWARD_PASS  owner "steward"
//     The crew notes' runner (scripts/crew.py, note_apply), and nothing
//     else: what a crew role was asked to add to the journal. The captain's
//     rule (2026-10-15): the crew may create new entries, add to the end of
//     his and set an entry's title, and (2026-10-16) close an open entry by
//     setting the end it lacks. Widened (2026-10-16, the captain's yes
//     through Number One): it may set any field of an entry of his, replace
//     its text on an asked edit, delete and restore it - each only on the
//     row as it was read (if_modified), so nothing the captain wrote since
//     is ever overwritten. So it has its own rule, below.
//
//   The MCP server  LCARS_MCP_USER/LCARS_MCP_PASS  owner "mcp"
//     The sidecar ChatGPT and Claude.ai reach from the internet
//     (docs/design/mcp-server.md): whatever a model, a prompt carried in an
//     entry's text or a bug tells it, this is the line. The captain's rule
//     (2026-11-08, his tick on the design): less than the steward. Reads an
//     allowlist only, never a classified row (ConnHidesClassified in
//     lcars_http.h: absent from lists, searches and counts, a 404 by id),
//     and writes the captain's kinds by the steward's guarded rule without
//     /end; its own mcp_* (its log, its clients) by create and append only.
//
//   The routines  LCARS_ROUTINE_USER/LCARS_ROUTINE_PASS  owner "routine"
//     scripts/routines.py's writes to the captain's own entries, the
//     actions his save sheet approved (docs/design/routines.md 4.1; his tick,
//     Q4, 2026-11-18): run on a clock with no tap at the moment, and fed a
//     web page's words, so it gets the MCP server's reads and less than its
//     writes. It owns no kind: its run entries are the crew login's.
//
// A login's own kinds are, for its owner <o>: `<o>_*`, `<task>_<o>` and
// `<task>_<o>_*`, <task> the `task` role's kind (lcars_kinds.h; "task" by
// default, so task_<o>), since CalDAV publishes <task>_* kinds as lists.
//
//   GET/HEAD anything but /engineer, CalDAV,       allowed
//   /say/token and /front-door/* (a
//   Deepgram key, an ElevenLabs call: money,
//   and no login of these has a microphone;
//   POST /transcribe is refused for the same
//   reason)
//   POST /entries                                  a JSON body whose kind is
//                                                  its own
//   PUT/PATCH/DELETE /entries/<id>                 a row of its own kind, and
//                                                  a new kind (if any) of its
//                                                  own
//   GET/PUT /entries/<id>/caldav                   a row of its own (a
//                                                  reminder's due date)
//   POST /chat, /ask, /embed                       allowed: they write nothing
//                                                  themselves, and a chat's
//                                                  lcars-cli carries this same
//                                                  login (ChatBuildEnv)
//   (a chat's attachments name only files already
//   under media/chat/, which this login cannot
//   upload)
//   anything else (uploads included: an entry's,   403
//   and a chat's, POST /chat/media)
//
// The steward's rule instead of the table's writes:
//
//   POST /entries                       a JSON body with a kind of the
//                                       captain's (StewardMayWriteKind) and
//                                       no `deleted`: a new entry
//   POST /entries/<id>/append           a row of a kind of the captain's:
//                                       text added at the end, refused if
//                                       the row moved since it was read
//                                       (HandleAppendEntry, 412)
//   POST /entries/<id>/title            a row of a kind of the captain's:
//                                       its title set, and nothing else,
//                                       refused if the row moved since it
//                                       was read (HandleTitleEntry, 412)
//   POST /entries/<id>/end              a row of a kind of the captain's
//                                       with a start and no end: the end
//                                       set, and nothing else; refused if
//                                       it moved (412) or has an end (409)
//                                       (HandleEndEntry)
//   PATCH /entries/<id>                 a row of a kind of the captain's,
//                                       a JSON body with `if_modified`; a
//                                       new kind (if any) of the captain's;
//                                       `deleted` only as 0 (the restore);
//                                       412 moved, 409 deleted (a restore:
//                                       live) (HandleUpdateEntry)
//   DELETE /entries/<id>                a row of a kind of the captain's,
//                                       a JSON body with `if_modified`
//                                       (HandleDeleteEntry: soft, 412, 409)
//   anything else that writes           403: PUT on any row, uploads,
//                                       chat, CalDAV
//
// The MCP server's rule instead of the table (McpAllowed):
//
//   GET/HEAD /health, /entries, /entries/<id>,    allowed; a classified row
//   /kinds, /stats, /tags, /zone                  is in none of them
//   any other read                                403: /dump, /media, /chat,
//                                                 /reports, /metrics, ...
//   POST /entries                                 a JSON body with a kind of
//                                                 the captain's or its own,
//                                                 naming none of `deleted`,
//                                                 `classification`, `sealed`
//   POST /entries/<id>/append                     a row of the captain's kind
//                                                 or its own, unclassified
//   POST /entries/<id>/title                      a row of the captain's kind,
//                                                 unclassified
//   PATCH /entries/<id>                           a row of the captain's kind,
//                                                 unclassified, `if_modified`,
//                                                 a new kind (if any) his,
//                                                 `deleted` only as 0, no
//                                                 `classification`/`sealed`
//   DELETE /entries/<id>                          the same, with `if_modified`
//   anything else (POST /chat, /ask, /embed, /end,  403
//   PUT, uploads, CalDAV, a patch kind's row)
//
// The routines' rule (RoutineAllowed): the MCP server's reads, and of its
// writes only these, on the captain's kinds (McpMayWriteKind) and never a
// classified row:
//
//   POST /entries                                 a new entry, as the MCP
//                                                 server's (`make`, and
//                                                 `remind` in his own lists)
//   POST /entries/<id>/append                     a block at the end (`append`)
//   PATCH /entries/<id>                           `if_modified`, and only
//                                                 title, start_date, end_date,
//                                                 done_bool, value_int,
//                                                 value_float, tags (`change`):
//                                                 never content, kind,
//                                                 deleted or a level
//   anything else (DELETE, PUT, /title, /end,     403
//   chat, uploads, CalDAV)
//
// Undo of a routine's write is the captain's page's, on his login (the run
// entry's crew-changes record): this login never deletes, so a run a page's
// words turned cannot take away what it did not make.
//
// A classified row a write names is a 404, as GET's is. A body naming
// `classification` or `sealed` is a 403 (raising or lowering a level is the
// owner's page's alone, and so is an envelope).
//
// A kind of the captain's is any but another login's (crew_*, no1_*,
// steward_*, mcp_*, task_crew*, task_no1*, task_steward*, task_mcp*), a
// `settings` entry, a `routine` or a `crew_instruction` (the pages' alone),
// and the frozen imports (the `imported` role's kinds).
// Append adds and cannot express a change; the title and end routes name
// one column each. PATCH and DELETE can change anything of a row, so for
// this login they are guarded writes only: the runner reads the row, keeps
// its old values for Undo, and the server's own WHERE refuses the write if
// the row moved in between (the captain typing). A kind of another login's
// can neither be touched nor moved into, and a hard delete does not exist.
//
// The kind is read with json_get_string into a buffer of the handlers' own
// size, so the gate and the handler that stores the row read the same kind
// from the same body, whatever else the body says.
//
// The engineer routes are refused outright: Number One works through
// engineer.py on production (scripts/no1.py), not through the HTTP layer,
// and the crew has no business there.
// A module of lcars_http.h, included from inside its implementation block.

static bool LimitedOwnsKind(const LimitedLogin *l, const char *kind);
static int LimitedRefuse(int client_fd, const LimitedLogin *l);
static bool LimitedAllowed(int client_fd, const LimitedLogin *l,
                           const char *method, const char *path,
                           const char *body, const char *content_type,
                           int *status);

#ifdef LCARS_LOGINS_IMPLEMENTATION

// the router's own path tests, defined further down lcars_http.h
static bool PathIs(const char *path, const char *route);
static bool MatchEntryIdPath(const char *path, int *out_id);
static bool MatchEntryAppendPath(const char *path, int *out_id);
static bool MatchEntryTitlePath(const char *path, int *out_id);
static bool MatchEntryEndPath(const char *path, int *out_id);

// The handlers read `kind` into 128 bytes (HandlePostEntry, HandleUpdateEntry)
#define LIMITED_KIND_MAX 128

// The roles a limited login's write is judged by: the task kind its
// reminders are under and the imports nobody may touch. Loaded from the
// journal by LimitedLoadRoles at the top of every write LimitedAllowed
// sees, so a role the owner changes applies to the next request; per
// thread, as each connection is one. Empty: not loaded on this thread yet,
// and the defaults stand (only LimitedRefuse's words can meet that, from
// the router's own refusals ahead of LimitedAllowed).
static _Thread_local struct {
  char task[KIND_MAX];
  char imported[KIND_LIST_MAX];
} limited_roles;

static void LimitedLoadRoles(void) {
  sqlite3 *db = NULL;
  if (sqlite3_open_v2(LcarsDBPath(), &db, SQLITE_OPEN_READONLY, NULL) !=
      SQLITE_OK) {
    // the defaults: a journal the gate cannot read is one the handler
    // cannot write either
    sqlite3_close(db);
    snprintf(limited_roles.task, sizeof(limited_roles.task), "task");
    snprintf(limited_roles.imported, sizeof(limited_roles.imported), "%s",
             KindRoleNamed("imported")->def);
    return;
  }
  sqlite3_busy_timeout(db, 2000);
  KindFor(db, "task", limited_roles.task, sizeof(limited_roles.task));
  KindFor(db, "imported", limited_roles.imported,
          sizeof(limited_roles.imported));
  sqlite3_close(db);
}

static const char *LimitedTaskKind(void) {
  return limited_roles.task[0] ? limited_roles.task
                               : KindRoleNamed("task")->def;
}

// The captain's standing orders to the crew (docs/design/crew-instructions.md):
// crew_* by its name and his by its nature. crew.py puts these lines in every
// run's brief, as his, so the crew's own login writing one would be a run
// giving orders to the next. The entries record no author: this gate, and
// IsPatchKind's for the logins that send no X-LCARS-Client, are what "his"
// rests on.
#define CREW_INSTRUCTION_KIND "crew_instruction"

static bool LimitedOwnsKind(const LimitedLogin *l, const char *kind) {
  assert(l != NULL && l->owner != NULL && l->owner[0] != '\0');
  assert(kind != NULL);
  if (strcmp(kind, CREW_INSTRUCTION_KIND) == 0) {
    return false;
  }
  size_t n = strlen(l->owner);
  assert(n < 32);
  // <owner>_*
  if (strncmp(kind, l->owner, n) == 0 && kind[n] == '_') {
    return true;
  }
  // <task>_<owner>, <task>_<owner>_*
  const char *task = LimitedTaskKind();
  size_t t = strlen(task);
  if (strncmp(kind, task, t) != 0 || kind[t] != '_' ||
      strncmp(kind + t + 1, l->owner, n) != 0) {
    return false;
  }
  return kind[t + 1 + n] == '\0' || kind[t + 1 + n] == '_';
}

static bool LimitedRowKind(int client_fd, int id, char *out, size_t out_size,
                           int *status);
static bool LimitedRowKindClass(int client_fd, int id, char *out,
                                size_t out_size, int *classification,
                                int *status);

// The kinds the steward may create, append to, title and close: the captain's
// own, never a limited login's or a frozen import's (the `imported` role's
// kinds, as the linker's are), and no `settings` entry: one titled
// `kinds` says where every feature writes (lcars_kinds.h), and a create,
// a retitle or a PATCH could each make one, so the whole kind is closed.
// Nor a `routine` (routines.md 4.1), run by the crew on a clock with no tap,
// nor `social_post`, a post for the ship to send (social-publish.md 3.1):
// the pages' alone, and a crew note must never write or approve one. The
// steward has no X-LCARS-Client, so PatchKindAllowed refuses it already;
// this says so here too, where the steward's kinds are read.
static bool StewardMayWriteKind(const char *kind) {
  assert(kind != NULL);
  if (kind[0] == '\0' || strcmp(kind, KINDS_ENTRY_KIND) == 0 ||
      strcmp(kind, "social_post") == 0 ||
      strcmp(kind, CREW_INSTRUCTION_KIND) == 0 ||
      strcmp(kind, ROUTINE_KIND) == 0) {
    return false;
  }
  for (size_t i = 0; i < LIMITED_LOGIN_COUNT; i++) {
    // the routines' login owns no kind (lcars_http.h): routine_* and
    // task_routine* stay the captain's
    if (g_limited_logins[i]->rule != LIMITED_ROUTINE &&
        LimitedOwnsKind(g_limited_logins[i], kind)) {
      return false;
    }
  }
  // the imported role's kinds, comma-joined
  size_t n = strlen(kind);
  for (const char *p = limited_roles.imported; *p;) {
    const char *comma = strchr(p, ',');
    size_t len = comma ? (size_t)(comma - p) : strlen(p);
    if (len == n && memcmp(p, kind, n) == 0) {
      return false;
    }
    if (!comma) {
      break;
    }
    p = comma + 1;
  }
  return true;
}

static int StewardRefuse(int client_fd) {
  assert(client_fd >= 0);
  return SendJSONError(
      client_fd, 403,
      "the steward may create the captain's entries, add to "
      "them (/append, /title, /end), and PATCH or DELETE "
      "one of his with if_modified (deleted only as 0); "
      "never another login's, an import's or a settings entry");
}

// The steward's writes (the rule above); reads were let through already
static bool StewardAllowed(int client_fd, const char *method, const char *path,
                           const char *body, const char *content_type,
                           int *status) {
  assert(method != NULL && path != NULL && status != NULL);
  const char *b = body ? body : "";
  bool is_json = strstr(content_type, "application/json") != NULL;
  char kind[LIMITED_KIND_MAX] = {0};
  int id = 0;
  if (strcmp(method, "POST") == 0 && PathIs(path, "/entries")) {
    // `deleted` read as a number or a string: either way a create that
    // names it is not one this login makes
    char dummy[16];
    int dummy_int = 0;
    if (is_json && JsonKindField(b, kind, sizeof(kind), NULL, 0) &&
        StewardMayWriteKind(kind) && !json_get_int(b, "deleted", &dummy_int) &&
        !json_get_string(b, "deleted", dummy, sizeof(dummy))) {
      return true;
    }
  } else if (strcmp(method, "POST") == 0 &&
             (MatchEntryAppendPath(path, &id) ||
              MatchEntryTitlePath(path, &id) || MatchEntryEndPath(path, &id))) {
    if (!LimitedRowKind(client_fd, id, kind, sizeof(kind), status)) {
      return false;
    }
    if (StewardMayWriteKind(kind)) {
      return true;
    }
  } else if (MatchEntryIdPath(path, &id) &&
             (strcmp(method, "PATCH") == 0 || strcmp(method, "DELETE") == 0)) {
    // the handlers read if_modified, kind and deleted from a JSON body only
    // since in the handlers' own size: a stamp the gate reads, they read
    char since[HTTP_MAX_TIMESTAMP_LEN + 1] = {0};
    char moved[LIMITED_KIND_MAX] = {0}, dummy[16];
    int deleted = 0;
    bool guarded = is_json &&
                   json_get_string(b, "if_modified", since, sizeof(since)) &&
                   since[0] != '\0';
    bool moves = JsonKindField(b, moved, sizeof(moved), NULL, 0);
    // `deleted` as a string the handler would not read: refused, not passed
    bool undeletes_only =
        !json_get_string(b, "deleted", dummy, sizeof(dummy)) &&
        (!json_get_int(b, "deleted", &deleted) ||
         (strcmp(method, "PATCH") == 0 && deleted == 0));
    if (guarded && undeletes_only && (!moves || StewardMayWriteKind(moved))) {
      if (!LimitedRowKind(client_fd, id, kind, sizeof(kind), status)) {
        return false;
      }
      if (StewardMayWriteKind(kind)) {
        return true;
      }
    }
  }
  *status = StewardRefuse(client_fd);
  return false;
}

static int LimitedRefuse(int client_fd, const LimitedLogin *l) {
  assert(client_fd >= 0);
  assert(l != NULL && l->who != NULL && l->owner != NULL);
  return SendJSONError(client_fd, 403,
                       "%s may read anything but write only its own entries "
                       "(kinds %s_*, %s_%s)",
                       l->who, l->owner, LimitedTaskKind(), l->owner);
}

// The kind of row `id`; false (with *status answered) when it cannot be read.
static bool LimitedRowKind(int client_fd, int id, char *out, size_t out_size,
                           int *status) {
  int classification = 0;
  return LimitedRowKindClass(client_fd, id, out, out_size, &classification,
                             status);
}

// The same, and its classification. A login that sees no classified row
// (ConnHidesClassified) is answered the 404 of a missing one for it, so a
// write learns no more than a read does.
static bool LimitedRowKindClass(int client_fd, int id, char *out,
                                size_t out_size, int *classification,
                                int *status) {
  assert(id > 0 && out != NULL && out_size > 0 && status != NULL);
  assert(classification != NULL);
  *classification = 0;
  sqlite3 *db;
  if (!OpenHTTPDB(client_fd, &db)) {
    *status = 500;
    return false;
  }
  sqlite3_stmt *stmt = NULL;
  bool found = false;
  out[0] = '\0';
  if (sqlite3_prepare_v2(
          db,
          "SELECT kind, ifnull(classification, 0) FROM entries WHERE id = ?1;",
          -1, &stmt, NULL) == SQLITE_OK) {
    sqlite3_bind_int(stmt, 1, id);
    if (sqlite3_step(stmt) == SQLITE_ROW) {
      const unsigned char *k = sqlite3_column_text(stmt, 0);
      snprintf(out, out_size, "%s", k ? (const char *)k : "");
      *classification = sqlite3_column_int(stmt, 1);
      found = true;
    }
  }
  sqlite3_finalize(stmt);
  sqlite3_close(db);
  if (found && *classification != 0 && ConnHidesClassified()) {
    found = false;
  }
  if (!found) {
    *status = SendJSONError(client_fd, 404, "no entry %d", id);
  }
  return found;
}

static int McpRefuse(int client_fd) {
  assert(client_fd >= 0);
  return SendJSONError(
      client_fd, 403,
      "the MCP server may read entries, kinds, stats and tags, create the "
      "captain's entries and its own, add to them, and set a title, PATCH or "
      "DELETE one of his with if_modified (deleted only as 0); never another "
      "login's, an import's, a settings entry or a classification");
}

// the router's, defined further down lcars_http.h
static bool IsPatchKind(const char *kind);

// The captain's kinds this login may write: the steward's, and never a patch
// kind (deck_patch, ui_patch: code the captain's pages run). For the steward
// PatchKindAllowed's X-LCARS-Client test is the line, as crew.py never sends
// that header; a header is the client's to send, and this login's client is
// the one the internet talks to, so here the kind itself is refused.
static bool McpMayWriteKind(const char *kind) {
  assert(kind != NULL);
  return StewardMayWriteKind(kind) && !IsPatchKind(kind);
}

// The JSON body names `key`, as a value of any type: a member the handler
// would ignore as the wrong type is refused all the same, so nothing turns
// on which type the handler reads it as.
static bool McpBodyNames(const char *body, bool is_json, const char *key) {
  assert(body != NULL && key != NULL);
  JsonSpan v;
  return is_json && json_body_member(body, key, &v);
}

// The MCP server's rule (the table above), for a login (`own`, whose own
// kinds it may also create and append to) or for none (the front door's
// tools on the captain's login, lcars_frontdoor.h: the captain's kinds
// only). Reads were not let through ahead of this, as they are for the
// other logins: here they are an allowlist too. `refuse` answers a refusal
// in the caller's words.
static bool GatedRuleAllowed(int client_fd, const LimitedLogin *own,
                             const char *method, const char *path,
                             const char *body, const char *content_type,
                             int *status, int (*refuse)(int)) {
  assert(own == NULL || own->rule == LIMITED_MCP);
  assert(method != NULL && path != NULL && status != NULL);
  assert(content_type != NULL && refuse != NULL);
  const char *b = body ? body : "";
  bool is_json = strstr(content_type, "application/json") != NULL;
  char kind[LIMITED_KIND_MAX] = {0};
  int id = 0;
  int classification = 0;
  if (strcmp(method, "GET") == 0 || strcmp(method, "HEAD") == 0) {
    // /entries/<id>'s own sub-routes (media, caldav, history) are not
    // MatchEntryIdPath, so they fall to the refusal
    if (PathIs(path, "/health") || PathIs(path, "/entries") ||
        MatchEntryIdPath(path, &id) || PathIs(path, "/kinds") ||
        PathIs(path, "/stats") || PathIs(path, "/tags") ||
        PathIs(path, "/zone")) {
      return true;
    }
  } else if (strcmp(method, "POST") == 0 && PathIs(path, "/entries")) {
    if (is_json && JsonKindField(b, kind, sizeof(kind), NULL, 0) &&
        (McpMayWriteKind(kind) || (own && LimitedOwnsKind(own, kind))) &&
        !McpBodyNames(b, is_json, "deleted") &&
        !McpBodyNames(b, is_json, "classification") &&
        !McpBodyNames(b, is_json, "sealed")) {
      return true;
    }
  } else if (strcmp(method, "POST") == 0 && (MatchEntryAppendPath(path, &id) ||
                                             MatchEntryTitlePath(path, &id))) {
    if (!LimitedRowKindClass(client_fd, id, kind, sizeof(kind), &classification,
                             status)) {
      return false;
    }
    // its own kinds take an append (its log), never a retitle
    bool owned =
        own && MatchEntryAppendPath(path, &id) && LimitedOwnsKind(own, kind);
    if (classification == 0 && (McpMayWriteKind(kind) || owned)) {
      return true;
    }
  } else if (MatchEntryIdPath(path, &id) &&
             (strcmp(method, "PATCH") == 0 || strcmp(method, "DELETE") == 0)) {
    // as the steward's: the stamp, kind and deleted read in the handlers'
    // own sizes and types
    char since[HTTP_MAX_TIMESTAMP_LEN + 1] = {0};
    char moved[LIMITED_KIND_MAX] = {0}, dummy[16];
    int deleted = 0;
    bool guarded = is_json &&
                   json_get_string(b, "if_modified", since, sizeof(since)) &&
                   since[0] != '\0';
    bool moves = JsonKindField(b, moved, sizeof(moved), NULL, 0);
    bool undeletes_only =
        !json_get_string(b, "deleted", dummy, sizeof(dummy)) &&
        (!json_get_int(b, "deleted", &deleted) ||
         (strcmp(method, "PATCH") == 0 && deleted == 0));
    bool unsealed = !McpBodyNames(b, is_json, "classification") &&
                    !McpBodyNames(b, is_json, "sealed");
    if (guarded && undeletes_only && unsealed &&
        (!moves || McpMayWriteKind(moved))) {
      if (!LimitedRowKindClass(client_fd, id, kind, sizeof(kind),
                               &classification, status)) {
        return false;
      }
      if (classification == 0 && McpMayWriteKind(kind)) {
        return true;
      }
    }
  }
  *status = refuse(client_fd);
  return false;
}

static bool McpAllowed(int client_fd, const LimitedLogin *l, const char *method,
                       const char *path, const char *body,
                       const char *content_type, int *status) {
  assert(l != NULL && l->rule == LIMITED_MCP && l == g_conn_login);
  return GatedRuleAllowed(client_fd, l, method, path, body, content_type,
                          status, McpRefuse);
}

static int RoutineRefuse(int client_fd) {
  assert(client_fd >= 0);
  return SendJSONError(
      client_fd, 403,
      "the routines' login may read entries, kinds, stats and tags, create the "
      "captain's entries, add to them, and PATCH one of his with if_modified "
      "(title, start_date, end_date, done_bool, value_int, value_float, tags "
      "only); never his text, a kind, a delete, a classified entry, another "
      "login's, an import's or a settings entry");
}

// The members a routine's `change` may PATCH (template-writes' change::
// fields, routines.md 4): every other member a body names is refused, so a
// field the handler learns later is closed here until it is said to be open.
static const char *const ROUTINE_PATCH_KEYS[] = {
    "if_modified", "title",     "start_date",  "end_date",
    "done_bool",   "value_int", "value_float", "tags"};

static bool RoutinePatchBodyOK(const char *body) {
  assert(body != NULL);
  const char *end = body + strlen(body);
  const char *p = json_skip_ws(body, end);
  JsonSpan top = {p, (size_t)(end - p)}, k, v;
  if (top.len < 2 || p[0] != '{') {
    return false;
  }
  const char *cursor = NULL;
  size_t n = 0;
  while (json_object_next(top, &cursor, &k, &v)) {
    bool known = false;
    for (size_t i = 0;
         i < sizeof(ROUTINE_PATCH_KEYS) / sizeof(ROUTINE_PATCH_KEYS[0]); i++) {
      known = known || (k.len == strlen(ROUTINE_PATCH_KEYS[i]) &&
                        memcmp(k.data, ROUTINE_PATCH_KEYS[i], k.len) == 0);
    }
    if (!known) {
      return false;
    }
    n++;
  }
  // the scan stopped at the object's end, not at a member it could not read
  // (a key it cannot scan would hide every member after it from this test,
  // never from the handler's own lookups)
  const char *rest =
      cursor ? json_skip_ws(cursor, end) : json_skip_ws(p + 1, end);
  return n > 0 && rest < end && *rest == '}';
}

// The routines' rule (the table above). Reads are the MCP server's allowlist.
static bool RoutineAllowed(int client_fd, const char *method, const char *path,
                           const char *body, const char *content_type,
                           int *status) {
  assert(method != NULL && path != NULL && status != NULL);
  assert(content_type != NULL);
  const char *b = body ? body : "";
  bool is_json = strstr(content_type, "application/json") != NULL;
  char kind[LIMITED_KIND_MAX] = {0};
  int id = 0;
  int classification = 0;
  if (strcmp(method, "GET") == 0 || strcmp(method, "HEAD") == 0) {
    if (PathIs(path, "/health") || PathIs(path, "/entries") ||
        MatchEntryIdPath(path, &id) || PathIs(path, "/kinds") ||
        PathIs(path, "/stats") || PathIs(path, "/tags") ||
        PathIs(path, "/zone")) {
      return true;
    }
  } else if (strcmp(method, "POST") == 0 && PathIs(path, "/entries")) {
    if (is_json && JsonKindField(b, kind, sizeof(kind), NULL, 0) &&
        McpMayWriteKind(kind) && !McpBodyNames(b, is_json, "deleted") &&
        !McpBodyNames(b, is_json, "classification") &&
        !McpBodyNames(b, is_json, "sealed")) {
      return true;
    }
  } else if (strcmp(method, "POST") == 0 && MatchEntryAppendPath(path, &id)) {
    if (!LimitedRowKindClass(client_fd, id, kind, sizeof(kind), &classification,
                             status)) {
      return false;
    }
    if (classification == 0 && McpMayWriteKind(kind)) {
      return true;
    }
  } else if (strcmp(method, "PATCH") == 0 && MatchEntryIdPath(path, &id)) {
    char since[HTTP_MAX_TIMESTAMP_LEN + 1] = {0};
    bool guarded = is_json &&
                   json_get_string(b, "if_modified", since, sizeof(since)) &&
                   since[0] != '\0';
    if (guarded && RoutinePatchBodyOK(b)) {
      if (!LimitedRowKindClass(client_fd, id, kind, sizeof(kind),
                               &classification, status)) {
        return false;
      }
      if (classification == 0 && McpMayWriteKind(kind)) {
        return true;
      }
    }
  }
  *status = RoutineRefuse(client_fd);
  return false;
}

static bool LimitedAllowed(int client_fd, const LimitedLogin *l,
                           const char *method, const char *path,
                           const char *body, const char *content_type,
                           int *status) {
  assert(l != NULL && l == g_conn_login);
  assert(method != NULL && path != NULL && status != NULL);
  assert(content_type != NULL);
  bool read = strcmp(method, "GET") == 0 || strcmp(method, "HEAD") == 0;
  if (!read) {
    LimitedLoadRoles();
  }
  // its own allowlist, ahead of the others' "read anything but ..."
  if (l->rule == LIMITED_MCP) {
    return McpAllowed(client_fd, l, method, path, body, content_type, status);
  }
  if (l->rule == LIMITED_ROUTINE) {
    return RoutineAllowed(client_fd, method, path, body, content_type, status);
  }
  // /vault: the wrapped key is an offline guessing target, and writing it
  // is the owner's alone (lcars_vault.h). /quick: the computer answering
  // the captain's spoken questions to Number One (lcars_chat.h), a run of
  // claude on his bill for a page of his - no other login's to start.
  // /publish: a post under his name (lcars_publish.h), a read included.
  // /titler: a run of claude on his bill too (lcars_titler.h).
  if (IsEngineerPath(path) || IsCalDAVRequest(method, path) ||
      PathIs(path, "/say/token") || strncmp(path, "/front-door/", 12) == 0 ||
      PathIs(path, "/vault") || PathIs(path, "/quick") || IsPublishPath(path) ||
      strncmp(path, "/titler/", 8) == 0) {
    *status = LimitedRefuse(client_fd, l);
    return false;
  }
  int id = 0;
  if (MatchEntryCalDAVPath(path, &id)) {
    if (read) {
      return true;
    }
    char kind[LIMITED_KIND_MAX];
    if (!LimitedRowKind(client_fd, id, kind, sizeof(kind), status)) {
      return false;
    }
    if (!LimitedOwnsKind(l, kind)) {
      *status = LimitedRefuse(client_fd, l);
      return false;
    }
    return true;
  }
  if (read) {
    return true;
  }
  if (l->rule == LIMITED_STEWARD) {
    return StewardAllowed(client_fd, method, path, body, content_type, status);
  }
  if (strcmp(method, "POST") == 0 &&
      (PathIs(path, "/chat") || PathIs(path, "/ask") ||
       PathIs(path, "/embed"))) {
    return true;
  }
  const char *b = body ? body : "";
  // the handlers' own test: a kind is read only from a JSON body, and a
  // plain-text one is content in the default kind
  bool is_json = strstr(content_type, "application/json") != NULL;
  char kind[LIMITED_KIND_MAX] = {0};
  if (strcmp(method, "POST") == 0 && PathIs(path, "/entries")) {
    if (is_json && JsonKindField(b, kind, sizeof(kind), NULL, 0) &&
        LimitedOwnsKind(l, kind)) {
      return true;
    }
    *status = LimitedRefuse(client_fd, l);
    return false;
  }
  if (MatchEntryIdPath(path, &id) &&
      (strcmp(method, "PUT") == 0 || strcmp(method, "PATCH") == 0 ||
       strcmp(method, "DELETE") == 0)) {
    char row[LIMITED_KIND_MAX];
    if (!LimitedRowKind(client_fd, id, row, sizeof(row), status)) {
      return false;
    }
    // read whatever the content type, so a body the handler would not
    // take a kind from can only be refused for nothing, never let through
    bool moves = JsonKindField(b, kind, sizeof(kind), NULL, 0);
    if (LimitedOwnsKind(l, row) && (!moves || LimitedOwnsKind(l, kind))) {
      return true;
    }
    *status = LimitedRefuse(client_fd, l);
    return false;
  }
  *status = LimitedRefuse(client_fd, l);
  return false;
}

#endif // LCARS_LOGINS_IMPLEMENTATION
#endif // LCARS_LOGINS_H
