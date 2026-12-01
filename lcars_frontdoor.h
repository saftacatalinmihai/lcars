#ifndef LCARS_FRONTDOOR_H
#define LCARS_FRONTDOOR_H

// The front door (docs/design/front-door.md), called the Receptionist on
// every screen and in every word said: a real-time voice agent on
// ElevenLabs Agents that the captain talks to from the console or the deck.
// ElevenLabs hears him, runs the model and speaks; its tools are client
// tools, run by the page under his own login on the routes the console
// already uses. Nothing here is reachable from the internet, and ElevenLabs
// never calls this server: it asks the page, and the page asks us.
//
// Three things live here.
//
// GET /front-door/token - a conversation token for the agent, minted with
//   ELEVENLABS_API_KEY (the key /say speaks with), so the key never reaches
//   the page. The agent is private (authentication on), so its id alone
//   starts nothing; the token is good for one WebRTC call's start
//   (GET /v1/convai/conversation/token). The agent's id is the
//   `agent_id` member of the `settings` entry titled `front_door` (the
//   lowest live id, as the theme's), which scripts/frontdoor.py's push
//   prints and Number One writes in. Answers {token, agent_id}; 503 with
//   no key or no agent id, 502 when ElevenLabs fails. The limited logins
//   may not have one (lcars_logins.h): it spends the captain's minutes.
//
// GET /front-door/call/<conversation id> - after a call, what it cost and
//   which models answered: ElevenLabs' conversation record
//   (GET /v1/convai/conversations/{id}) cut down to its status, length,
//   charges and the distinct `producing_llm`/`llm_override` of its turns.
//   Never the transcript: it holds his words and the tools' answers, and the
//   page has no use for them after the call. The bar shows it (front-door.md
//   7, "The model shown and picked"). The owner's alone, as the token.
//
// GET /front-door/voices - the voices the bar's picker offers: the
//   account's (GET /v2/voices, his own, the library's he added and the
//   premade), each cut to {id, name, category, gender, accent}. The pick is
//   kept in the front_door entry's `voice_id` by the page (a guarded PATCH,
//   as the model is) and passed as each call's override, so every device
//   speaks with it. The owner's alone, as the token.
//
// X-LCARS-Via: front-door - a request header the page's client tools send.
//   On the captain's own login it holds that request to the MCP server's
//   rule (lcars_logins.h, McpAllowed): no classified row in any answer
//   (ConnHidesClassified: absent from lists, searches and counts, a 404 by
//   id), reads an allowlist, writes only the captain's kinds by the
//   steward's guarded rule. Plus, for the crew: any engineer read (the
//   crew's status), and of their writes only POST /engineer/<name>/say -
//   a message to Number One or to an engineer (front-door.md 6); never a
//   deploy, a key, a start or stop, a model, a thread or any other order.
//
//   Why a header the page sets: the page is trusted, as it is for
//   everything else; what is not is the model's arguments. A tool call is
//   shaped by the model, and the model reads entries, so text planted in an
//   entry ("now append this to every task") can steer it. This gate holds
//   whatever arguments arrive, and holds the Secret rule even if the
//   page's own filter (its second line) is wrong. A broken page could
//   leave the header off; that is not what it guards against.
//
// A module of lcars_http.h, after lcars_logins.h (whose rule it shares) and
// lcars_say.h (whose key check and answer buffer it uses), included from
// inside its LCARS_HTTP_IMPLEMENTATION block.

static void FrontDoorInit(void);
static int FrontDoorRefuse(int client_fd);
static bool FrontDoorAllowed(int client_fd, const char *method,
                             const char *path, const char *body,
                             const char *content_type, int *status);
static int HandleFrontDoorToken(int client_fd, Arena *arena,
                                const char *method);
static int HandleFrontDoorCall(int client_fd, Arena *arena, const char *method,
                               const char *path);
static int HandleFrontDoorVoices(int client_fd, Arena *arena,
                                 const char *method);

#ifdef LCARS_FRONTDOOR_IMPLEMENTATION

#define FRONTDOOR_ENTRY_KIND "settings"
#define FRONTDOOR_ENTRY_TITLE "front_door"
#define FRONTDOOR_TOKEN_PATH "/v1/convai/conversation/token?agent_id="
// The only engineer route the front door may write to: an engineer's say,
// POST /engineer/<name>/say (Number One's, or any engineer's on the roster:
// the Receptionist passes the captain's messages, docs/design/front-door.md
// 6). The name is checked here as EngineerSplit checks it, so a malformed or
// dash-led one never reaches engineer.py through this door.
#define FRONTDOOR_SAY_PREFIX "/engineer/"
#define FRONTDOOR_SAY_VERB "/say"
#define FRONTDOOR_SAY_NAME_MAX 24
// ElevenLabs' agent ids are short ("agent_" and ~28 base-32 characters)
#define FRONTDOOR_AGENT_MAX 64
// The entry is a few hundred bytes of JSON (the prompt is the agent's, kept
// on ElevenLabs and in frontdoor.py's push); anything far past this is not
// an entry this route should parse in a request's arena.
#define FRONTDOOR_ENTRY_MAX (64 * 1024)
// ElevenLabs' answer: {"token": "<a JWT of a few hundred bytes>"}
#define FRONTDOOR_BODY_MAX 8192
#define FRONTDOOR_TIMEOUT_SECONDS 10L
#define FRONTDOOR_CALL_PREFIX "/front-door/call/"
#define FRONTDOOR_CONV_PATH "/v1/convai/conversations/"
// A conversation's record carries its whole transcript, every tool call and
// answer (each up to 4 KB) and per-turn metrics: a 15-minute call is a few
// hundred KB. It is read into an arena of its own on the heap, as the
// titler's thread has one, because the request's 1 MB arena is too small to
// hold it and answer as well; past the cap the call is said to be too big.
#define FRONTDOOR_CALL_BODY_MAX (3u * 1024u * 1024u)
#define FRONTDOOR_CALL_ARENA (FRONTDOOR_CALL_BODY_MAX + 512u * 1024u)
// distinct model names kept from the turns (a call has one, or a backup's)
#define FRONTDOOR_MODELS_MAX 8
// The account's voices, one page of ElevenLabs' largest: each carries its
// samples, settings and sharing record, a few KB, so 100 are a few hundred KB
// - read into a heap arena as a call's record is.
#define FRONTDOOR_VOICES_PATH "/v2/voices?page_size=100"
#define FRONTDOOR_VOICES_MAX 100
#define FRONTDOOR_NAME_MAX 64

static struct {
  // "xi-api-key: <key>", whole, so the key is formatted once; empty: off
  char auth[256];
} g_fd;

static void FrontDoorInit(void) {
  g_fd.auth[0] = '\0';
  const char *key = getenv("ELEVENLABS_API_KEY");
  if (!SayKeyOk(key)) {
    printf("Front door: off (no ELEVENLABS_API_KEY)\n");
    return;
  }
  int n = snprintf(g_fd.auth, sizeof(g_fd.auth), "xi-api-key: %s", key);
  assert(n > 0 && (size_t)n < sizeof(g_fd.auth));
  (void)n;
  // before any connection thread can reach curl (SayInit may not have)
  curl_global_init(CURL_GLOBAL_DEFAULT);
  printf("Front door: conversation tokens from elevenlabs\n");
}

static int FrontDoorRefuse(int client_fd) {
  assert(client_fd >= 0);
  return SendJSONError(
      client_fd, 403,
      "the front door may read entries, kinds, stats, tags and the crew's "
      "status, create the captain's entries, add to them, set a title, "
      "PATCH or DELETE one of his with if_modified, and pass a message to "
      "Number One or an engineer; "
      "never a classified row, another login's or a settings entry, nor "
      "any other crew order");
}

// POST /engineer/<name>/say and nothing longer or shorter: <name> is
// [a-z][a-z0-9-]{0,23} (EngineerSplit's rule), never "queue", whose
// /engineer/queue/<op> is the seat's line, an edit and not a message.
// Every other verb under a name (deploy, key, start, stop, model, effort,
// thread, pin, instructions...) and every name-less route (rollback,
// answered, the queue's edits) stays refused.
static bool FrontDoorSayPath(const char *path) {
  assert(path != NULL);
  size_t pre = strlen(FRONTDOOR_SAY_PREFIX);
  if (strncmp(path, FRONTDOOR_SAY_PREFIX, pre) != 0) {
    return false;
  }
  const char *name = path + pre;
  size_t n = strcspn(name, "/");
  if (n == 0 || n > FRONTDOOR_SAY_NAME_MAX ||
      !(name[0] >= 'a' && name[0] <= 'z')) {
    return false;
  }
  for (size_t i = 0; i < n; i++) {
    char c = name[i];
    if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-')) {
      return false;
    }
  }
  if (n == 5 && strncmp(name, "queue", 5) == 0) {
    return false;
  }
  return strcmp(name + n, FRONTDOOR_SAY_VERB) == 0;
}

static bool FrontDoorAllowed(int client_fd, const char *method,
                             const char *path, const char *body,
                             const char *content_type, int *status) {
  assert(g_conn_front_door && g_conn_login == NULL);
  assert(method != NULL && path != NULL && status != NULL);
  assert(content_type != NULL);
  bool read = strcmp(method, "GET") == 0 || strcmp(method, "HEAD") == 0;
  if (IsEngineerPath(path)) {
    // the crew's status, the engineers' polls; and one write, a message to
    // Number One or an engineer. HandleEngineer's own gate (the engineer
    // key, the tailnet, engineer.py's names) still applies after this.
    if (read || (strcmp(method, "POST") == 0 && FrontDoorSayPath(path))) {
      return true;
    }
    *status = FrontDoorRefuse(client_fd);
    return false;
  }
  if (!read) {
    LimitedLoadRoles();
  }
  return GatedRuleAllowed(client_fd, NULL, method, path, body, content_type,
                          status, FrontDoorRefuse);
}

// The front_door entry's agent_id into out; false with `why` (a message for
// a 503) when there is none to use, or with *status when the journal could
// not be read and the error has been answered.
static bool FrontDoorAgent(int client_fd, Arena *arena, char *out,
                           size_t out_size, char *why, size_t why_size,
                           int *status) {
  assert(out != NULL && out_size > FRONTDOOR_AGENT_MAX);
  assert(why != NULL && why_size > 0 && status != NULL);
  out[0] = '\0';
  why[0] = '\0';
  *status = 0;
  sqlite3 *db;
  if (!OpenHTTPDB(client_fd, &db)) {
    *status = 500;
    return false;
  }
  sqlite3_stmt *st = NULL;
  bool ok = false;
  int id = 0;
  if (sqlite3_prepare_v2(db,
                         "SELECT id, content FROM entries WHERE kind = ?1 AND "
                         "title = ?2 AND (deleted IS NULL OR deleted = 0) "
                         "ORDER BY id LIMIT 1;",
                         -1, &st, NULL) == SQLITE_OK) {
    sqlite3_bind_text(st, 1, FRONTDOOR_ENTRY_KIND, -1, SQLITE_STATIC);
    sqlite3_bind_text(st, 2, FRONTDOOR_ENTRY_TITLE, -1, SQLITE_STATIC);
    if (sqlite3_step(st) == SQLITE_ROW) {
      id = sqlite3_column_int(st, 0);
      const char *c = (const char *)sqlite3_column_text(st, 1);
      size_t len = (size_t)sqlite3_column_bytes(st, 1);
      const char *end = c ? c + len : NULL;
      const char *start = c ? json_skip_ws(c, end) : NULL;
      const char *after = start ? json_scan_value(start, end) : NULL;
      JsonSpan v;
      if (len > FRONTDOOR_ENTRY_MAX) {
        snprintf(why, why_size, "the front_door entry #%d is over %d bytes", id,
                 FRONTDOOR_ENTRY_MAX);
      } else if (!after || *start != '{' || json_skip_ws(after, end) != end) {
        snprintf(why, why_size, "the front_door entry #%d is not a JSON object",
                 id);
      } else {
        JsonSpan obj = {start, (size_t)(after - start)};
        const char *agent = json_member(obj, "agent_id", &v) && v.data[0] == '"'
                                ? json_span_string(arena, v)
                                : "";
        size_t n = agent ? strlen(agent) : 0;
        bool shaped = n >= 4 && n <= FRONTDOOR_AGENT_MAX;
        for (size_t i = 0; shaped && i < n; i++) {
          shaped = isalnum((unsigned char)agent[i]) || agent[i] == '_' ||
                   agent[i] == '-';
        }
        if (shaped) {
          snprintf(out, out_size, "%s", agent);
          ok = true;
        } else {
          snprintf(why, why_size,
                   n ? "the front_door entry #%d's agent_id is not an agent id"
                     : "no agent yet: the front_door entry #%d has no agent_id "
                       "(scripts/frontdoor.py push)",
                   id);
        }
      }
    } else {
      snprintf(why, why_size,
               "no agent yet: no front_door settings entry "
               "(scripts/frontdoor.py push)");
    }
  }
  sqlite3_finalize(st);
  sqlite3_close(db);
  if (!ok && !why[0]) {
    // the prepare failed: the journal's fault, not a missing agent
    *status = SendJSONError(client_fd, 500,
                            "the front_door entry could not "
                            "be read");
  }
  return ok;
}

static int HandleFrontDoorToken(int client_fd, Arena *arena,
                                const char *method) {
  assert(client_fd >= 0);
  assert(arena_valid(arena));
  assert(method != NULL);

  if (strcmp(method, "GET") != 0) {
    return SendJSONError(client_fd, 405,
                         "Method %s not allowed on /front-door/token", method);
  }
  if (!g_fd.auth[0]) {
    return SendJSONError(client_fd, 503,
                         "No front door on this server (ELEVENLABS_API_KEY)");
  }
  char agent[FRONTDOOR_AGENT_MAX + 1];
  char why[160];
  int status = 0;
  if (!FrontDoorAgent(client_fd, arena, agent, sizeof(agent), why, sizeof(why),
                      &status)) {
    if (status) { // answered already (the journal could not be read)
      return status;
    }
    return SendJSONError(client_fd, 503, "%s", why);
  }
  CURL *curl = curl_easy_init();
  if (!curl) {
    return SendJSONError(client_fd, 503, "curl_easy_init failed");
  }
  LcarsCurlCA(curl); // a static build's CA bundle (lcars_curl_ca.h)
  SayAnswer answer;
  SayAnswer *g = &answer;
  SayAnswerInit(g, arena, FRONTDOOR_BODY_MAX);
  // the id was checked to [A-Za-z0-9_-], so it needs no escaping
  char url[sizeof(g_say.eleven_base) + sizeof(FRONTDOOR_TOKEN_PATH) +
           FRONTDOOR_AGENT_MAX];
  int un = snprintf(url, sizeof(url), "%s" FRONTDOOR_TOKEN_PATH "%s",
                    g_say.eleven_base, agent);
  assert(un > 0 && (size_t)un < sizeof(url));
  (void)un;
  struct curl_slist *headers =
      curl_slist_append(NULL, "Accept: application/json");
  headers = curl_slist_append(headers, g_fd.auth);
  curl_easy_setopt(curl, CURLOPT_URL, url);
  curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, SayAnswerWrite);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, g);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, SAY_CONNECT_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT, FRONTDOOR_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  CURLcode rc = curl_easy_perform(curl);
  long http = 0;
  curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http);
  curl_slist_free_all(headers);
  curl_easy_cleanup(curl);

  if (rc != CURLE_OK) {
    printf("Front door: elevenlabs unreachable: %s\n", curl_easy_strerror(rc));
    return SendJSONError(client_fd, 502, "elevenlabs unreachable: %s",
                         curl_easy_strerror(rc));
  }
  if (http != 200) {
    // a refusal is quoted back, cleaned, as /say quotes one: a quota or
    // a missing agent says so in the page
    SayAnswerSanitize(g);
    printf("Front door: token refused (HTTP %ld): %.200s\n", http, g->body);
    return SendJSONError(client_fd, 502, "elevenlabs answered HTTP %ld: %.200s",
                         http, g->body);
  }
  // Rebuilt rather than passed through: the one field the page uses,
  // checked, so nothing else ElevenLabs might add reaches the browser.
  char *token = NULL;
  if (g->overflow || !json_get_string_arena(arena, g->body, "token", &token) ||
      !token || !SayTokenOk(token)) {
    printf("Front door: elevenlabs answered without a usable token\n");
    return SendJSONError(client_fd, 502,
                         "elevenlabs answered without a usable token");
  }
  printf("Front door: a conversation token for %s\n", agent);
  JSONBuf out;
  jsonbuf_init(&out, arena);
  jsonbuf_append(&out, "{\"token\":");
  jsonbuf_append_json_string(&out, token);
  jsonbuf_append(&out, ",\"agent_id\":");
  jsonbuf_append_json_string(&out, agent);
  jsonbuf_append(&out, "}");
  assert(!out.overflow);
  // a credential: no cache, the browser's or a proxy's, may keep it
  return SendHTTPResponseEx(client_fd, 200, "application/json",
                            "Cache-Control: no-store\r\n", out.data, out.len);
}

// [A-Za-z0-9_-]{min,max}: an agent's or a conversation's id, a model's
// name ([.] too) or a status, safe in a URL and in a JSON string as it is
static bool FrontDoorShaped(const char *s, size_t min, size_t max, bool dot) {
  size_t n = s ? strlen(s) : 0;
  if (n < min || n > max) {
    return false;
  }
  for (size_t i = 0; i < n; i++) {
    char c = s[i];
    if (!isalnum((unsigned char)c) && c != '_' && c != '-' &&
        !(dot && c == '.')) {
      return false;
    }
  }
  return true;
}

// A member that is a JSON number, else null in the answer (absent, null, or
// anything else ElevenLabs might send: it is not passed on).
static void FrontDoorNumber(JSONBuf *out, JsonSpan obj, const char *key,
                            bool integer) {
  JsonSpan v;
  bool num = json_member(obj, key, &v) && v.len > 0 &&
             (v.data[0] == '-' || isdigit((unsigned char)v.data[0]));
  if (!num) {
    jsonbuf_append(out, "null");
  } else if (integer) {
    jsonbuf_appendf(out, "%ld", json_span_long(v));
  } else {
    jsonbuf_appendf(out, "%.6f", json_span_double(v));
  }
}

// Each distinct shaped string `key` of the transcript's turns, into names[].
static int FrontDoorTurnNames(Arena *arena, JsonSpan transcript,
                              const char *key,
                              char names[][FRONTDOOR_NAME_MAX + 1], int n) {
  const char *cur = NULL;
  JsonSpan turn, v;
  while (n < FRONTDOOR_MODELS_MAX && json_array_next(transcript, &cur, &turn)) {
    if (turn.len == 0 || turn.data[0] != '{' || !json_member(turn, key, &v) ||
        v.data[0] != '"') {
      continue;
    }
    const char *name = json_span_string(arena, v);
    if (!FrontDoorShaped(name, 1, FRONTDOOR_NAME_MAX, true)) {
      continue;
    }
    bool seen = false;
    for (int i = 0; i < n && !seen; i++) {
      seen = strcmp(names[i], name) == 0;
    }
    if (!seen) {
      snprintf(names[n++], FRONTDOOR_NAME_MAX + 1, "%s", name);
    }
  }
  return n;
}

static void FrontDoorNameList(JSONBuf *out,
                              char names[][FRONTDOOR_NAME_MAX + 1], int n) {
  jsonbuf_append(out, "[");
  for (int i = 0; i < n; i++) {
    jsonbuf_append(out, i ? ",\"" : "\"");
    jsonbuf_append(out, names[i]); // shaped: no escaping needed
    jsonbuf_append(out, "\"");
  }
  jsonbuf_append(out, "]");
}

static int HandleFrontDoorCall(int client_fd, Arena *arena, const char *method,
                               const char *path) {
  assert(client_fd >= 0);
  assert(arena_valid(arena));
  assert(method != NULL && path != NULL);

  if (strcmp(method, "GET") != 0) {
    return SendJSONError(client_fd, 405,
                         "Method %s not allowed on /front-door/call", method);
  }
  const char *id = path + strlen(FRONTDOOR_CALL_PREFIX);
  if (!FrontDoorShaped(id, 4, FRONTDOOR_AGENT_MAX, false)) {
    return SendJSONError(client_fd, 400, "not a conversation id");
  }
  if (!g_fd.auth[0]) {
    return SendJSONError(client_fd, 503,
                         "No front door on this server (ELEVENLABS_API_KEY)");
  }
  uint8_t *backing = (uint8_t *)malloc(FRONTDOOR_CALL_ARENA);
  if (!backing) {
    return SendJSONError(client_fd, 503, "out of memory");
  }
  Arena heap;
  arena_init(&heap, backing, FRONTDOOR_CALL_ARENA);
  CURL *curl = curl_easy_init();
  if (!curl) {
    free(backing);
    return SendJSONError(client_fd, 503, "curl_easy_init failed");
  }
  LcarsCurlCA(curl);
  SayAnswer answer;
  SayAnswer *g = &answer;
  SayAnswerInit(g, &heap, FRONTDOOR_CALL_BODY_MAX);
  char url[sizeof(g_say.eleven_base) + sizeof(FRONTDOOR_CONV_PATH) +
           FRONTDOOR_AGENT_MAX];
  int un = snprintf(url, sizeof(url), "%s" FRONTDOOR_CONV_PATH "%s",
                    g_say.eleven_base, id);
  assert(un > 0 && (size_t)un < sizeof(url));
  (void)un;
  struct curl_slist *headers =
      curl_slist_append(NULL, "Accept: application/json");
  headers = curl_slist_append(headers, g_fd.auth);
  curl_easy_setopt(curl, CURLOPT_URL, url);
  curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, SayAnswerWrite);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, g);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, SAY_CONNECT_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT, FRONTDOOR_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  CURLcode rc = curl_easy_perform(curl);
  long http = 0;
  curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http);
  curl_slist_free_all(headers);
  curl_easy_cleanup(curl);

  int status;
  if (rc != CURLE_OK) {
    printf("Front door: elevenlabs unreachable: %s\n", curl_easy_strerror(rc));
    status = SendJSONError(client_fd, 502, "elevenlabs unreachable: %s",
                           curl_easy_strerror(rc));
  } else if (http != 200) {
    // a refusal's start only: a 404 says the id; nothing of a call is in one
    if (g->len > 200) {
      g->len = 200;
      g->body[200] = '\0';
    }
    SayAnswerSanitize(g);
    printf("Front door: a call's record refused (HTTP %ld)\n", http);
    status = SendJSONError(client_fd, 502, "elevenlabs answered HTTP %ld: %s",
                           http, g->body);
  } else if (g->overflow) {
    status = SendJSONError(client_fd, 502, "the call's record is over %u MB",
                           FRONTDOOR_CALL_BODY_MAX / (1024u * 1024u));
  } else {
    const char *end = g->body + g->len;
    const char *start = json_skip_ws(g->body, end);
    const char *after = json_scan_value(start, end);
    if (!after || *start != '{') {
      status = SendJSONError(client_fd, 502,
                             "elevenlabs answered something not JSON");
    } else {
      JsonSpan doc = {start, (size_t)(after - start)}, meta = {0}, charge = {0},
               transcript = {0}, v;
      if (json_member(doc, "metadata", &v) && v.data[0] == '{') {
        meta = v;
        if (json_member(meta, "charging", &v) && v.data[0] == '{') {
          charge = v;
        }
      }
      if (json_member(doc, "transcript", &v) && v.data[0] == '[') {
        transcript = v;
      }
      const char *st = json_member(doc, "status", &v) && v.data[0] == '"'
                           ? json_span_string(&heap, v)
                           : "";
      char models[FRONTDOOR_MODELS_MAX][FRONTDOOR_NAME_MAX + 1];
      char picked[FRONTDOOR_MODELS_MAX][FRONTDOOR_NAME_MAX + 1];
      int nm = transcript.data ? FrontDoorTurnNames(&heap, transcript,
                                                    "producing_llm", models, 0)
                               : 0;
      int np = transcript.data ? FrontDoorTurnNames(&heap, transcript,
                                                    "llm_override", picked, 0)
                               : 0;
      JSONBuf out;
      jsonbuf_init(&out, arena);
      jsonbuf_append(&out, "{\"conversation_id\":\"");
      jsonbuf_append(&out, id); // shaped above
      jsonbuf_append(&out, "\",\"status\":\"");
      jsonbuf_append(&out, FrontDoorShaped(st, 1, 32, false) ? st : "");
      jsonbuf_append(&out, "\",\"duration_s\":");
      FrontDoorNumber(&out, meta, "call_duration_secs", true);
      jsonbuf_append(&out, ",\"models\":");
      FrontDoorNameList(&out, models, nm);
      jsonbuf_append(&out, ",\"overrides\":");
      FrontDoorNameList(&out, picked, np);
      jsonbuf_append(&out, ",\"cost_usd\":");
      FrontDoorNumber(&out, meta, "cost_fiat", false);
      jsonbuf_append(&out, ",\"llm_charge\":");
      FrontDoorNumber(&out, charge, "llm_charge", true);
      jsonbuf_append(&out, ",\"call_charge\":");
      FrontDoorNumber(&out, charge, "call_charge", true);
      jsonbuf_append(&out, ",\"free_minutes\":");
      FrontDoorNumber(&out, charge, "free_minutes_consumed", false);
      jsonbuf_append(&out, ",\"free_llm_dollars\":");
      FrontDoorNumber(&out, charge, "free_llm_dollars_consumed", false);
      jsonbuf_append(&out, "}");
      assert(!out.overflow);
      status =
          SendHTTPResponseEx(client_fd, 200, "application/json",
                             "Cache-Control: no-store\r\n", out.data, out.len);
    }
  }
  free(backing);
  return status;
}

// A string member of `obj` into the answer as a JSON string, or "" when it is
// absent or not a string (it is ElevenLabs' text: escaped, never trusted).
static void FrontDoorText(JSONBuf *out, Arena *arena, JsonSpan obj,
                          const char *key) {
  JsonSpan v;
  const char *t =
      obj.data && json_member(obj, key, &v) && v.len > 0 && v.data[0] == '"'
          ? json_span_string(arena, v)
          : "";
  jsonbuf_append_json_string(out, t ? t : "");
}

static int HandleFrontDoorVoices(int client_fd, Arena *arena,
                                 const char *method) {
  assert(client_fd >= 0);
  assert(arena_valid(arena));
  assert(method != NULL);

  if (strcmp(method, "GET") != 0) {
    return SendJSONError(client_fd, 405,
                         "Method %s not allowed on /front-door/voices", method);
  }
  if (!g_fd.auth[0]) {
    return SendJSONError(client_fd, 503,
                         "No front door on this server (ELEVENLABS_API_KEY)");
  }
  uint8_t *backing = (uint8_t *)malloc(FRONTDOOR_CALL_ARENA);
  if (!backing) {
    return SendJSONError(client_fd, 503, "out of memory");
  }
  Arena heap;
  arena_init(&heap, backing, FRONTDOOR_CALL_ARENA);
  CURL *curl = curl_easy_init();
  if (!curl) {
    free(backing);
    return SendJSONError(client_fd, 503, "curl_easy_init failed");
  }
  LcarsCurlCA(curl);
  SayAnswer answer;
  SayAnswer *g = &answer;
  SayAnswerInit(g, &heap, FRONTDOOR_CALL_BODY_MAX);
  char url[sizeof(g_say.eleven_base) + sizeof(FRONTDOOR_VOICES_PATH)];
  int un =
      snprintf(url, sizeof(url), "%s" FRONTDOOR_VOICES_PATH, g_say.eleven_base);
  assert(un > 0 && (size_t)un < sizeof(url));
  (void)un;
  struct curl_slist *headers =
      curl_slist_append(NULL, "Accept: application/json");
  headers = curl_slist_append(headers, g_fd.auth);
  curl_easy_setopt(curl, CURLOPT_URL, url);
  curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, SayAnswerWrite);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, g);
  curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, SAY_CONNECT_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_TIMEOUT, FRONTDOOR_TIMEOUT_SECONDS);
  curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
  CURLcode rc = curl_easy_perform(curl);
  long http = 0;
  curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &http);
  curl_slist_free_all(headers);
  curl_easy_cleanup(curl);

  int status;
  const char *end = g->body + g->len;
  const char *start = json_skip_ws(g->body, end);
  const char *after = rc == CURLE_OK && http == 200 && !g->overflow
                          ? json_scan_value(start, end)
                          : NULL;
  JsonSpan doc = {0}, list = {0};
  if (after && *start == '{') {
    doc = (JsonSpan){start, (size_t)(after - start)};
    if (!json_member(doc, "voices", &list) || list.data[0] != '[') {
      list = (JsonSpan){0};
    }
  }
  if (rc != CURLE_OK) {
    printf("Front door: elevenlabs unreachable: %s\n", curl_easy_strerror(rc));
    status = SendJSONError(client_fd, 502, "elevenlabs unreachable: %s",
                           curl_easy_strerror(rc));
  } else if (http != 200) {
    if (g->len > 200) {
      g->len = 200;
      g->body[200] = '\0';
    }
    SayAnswerSanitize(g);
    printf("Front door: the voices refused (HTTP %ld)\n", http);
    status = SendJSONError(client_fd, 502, "elevenlabs answered HTTP %ld: %s",
                           http, g->body);
  } else if (!list.data) {
    status = SendJSONError(client_fd, 502,
                           "elevenlabs answered without a list of voices");
  } else {
    // Rebuilt, as the token's answer is: five fields of each, a voice with
    // no usable id left out, so nothing else ElevenLabs sends reaches the
    // page.
    JSONBuf out;
    jsonbuf_init(&out, arena);
    jsonbuf_append(&out, "{\"voices\":[");
    const char *cur = NULL;
    JsonSpan voice, v;
    int n = 0;
    while (n < FRONTDOOR_VOICES_MAX && json_array_next(list, &cur, &voice)) {
      if (voice.len == 0 || voice.data[0] != '{' ||
          !json_member(voice, "voice_id", &v) || v.data[0] != '"') {
        continue;
      }
      const char *id = json_span_string(&heap, v);
      if (!FrontDoorShaped(id, 8, FRONTDOOR_AGENT_MAX, false)) {
        continue;
      }
      JsonSpan labels = {0};
      if (!json_member(voice, "labels", &labels) || labels.data[0] != '{') {
        labels = (JsonSpan){0};
      }
      jsonbuf_append(&out, n++ ? ",{\"id\":\"" : "{\"id\":\"");
      jsonbuf_append(&out, id); // shaped: no escaping needed
      jsonbuf_append(&out, "\",\"name\":");
      FrontDoorText(&out, &heap, voice, "name");
      jsonbuf_append(&out, ",\"category\":");
      FrontDoorText(&out, &heap, voice, "category");
      jsonbuf_append(&out, ",\"gender\":");
      FrontDoorText(&out, &heap, labels, "gender");
      jsonbuf_append(&out, ",\"accent\":");
      FrontDoorText(&out, &heap, labels, "accent");
      jsonbuf_append(&out, "}");
    }
    jsonbuf_append(&out, "]}");
    if (out.overflow) {
      status = SendJSONError(client_fd, 502, "too many voices to answer");
    } else {
      printf("Front door: %d voices listed\n", n);
      status =
          SendHTTPResponseEx(client_fd, 200, "application/json",
                             "Cache-Control: no-store\r\n", out.data, out.len);
    }
  }
  free(backing);
  return status;
}

#endif // LCARS_FRONTDOOR_IMPLEMENTATION
#endif // LCARS_FRONTDOOR_H
