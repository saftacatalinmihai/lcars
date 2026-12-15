#ifndef LCARS_METRICS_H
#define LCARS_METRICS_H

// GET /metrics - the journal's numbers in Prometheus' text format, for the
// Grafana Alloy on the VPS (scripts/metrics-setup.sh) to scrape and send on
// to Grafana Cloud beside node_exporter's.
//
//   lcars_reading{kind}                    the latest reading of each kind
//   lcars_reading_timestamp_seconds{kind}  when it was measured (unix time)
//   lcars_entries_total{kind}              live entries of each kind
//   (and the server's own requests, and the crew's, below)
//
// A reading is exactly what the web UI's reading()/measureSeries() call one
// (index.html): a live row whose value_float is non-zero, else whose
// value_int is non-zero, else whose title opens with a zero as /log types it
// ("/log coffee 0"); and whose created_at_utc parses, since that is when it
// was measured. The latest is the newest created_at_utc, the higher id on a
// tie - the last point of the UI's series. A kind with one reading is
// exported too: Grafana draws one point, where the UI's chips wait for two.
//
// Keyed on kind alone, not kind and title. A reading's title is its own
// label as /log typed it ("7h 06m", "25 min", a word learned that day), so
// it is different on nearly every row: a series per title would be hundreds
// of one-sample series, each gone stale the scrape after, and no line at all.
//
// The time a reading was measured is a second gauge rather than the sample's
// own timestamp. A sample stamped with when it was measured (yesterday's
// sleep) would arrive at Grafana Cloud hours or days behind the series' head
// and be refused as out of bounds past Mimir's out-of-order window, and
// Prometheus treats a target's explicit timestamps as never going stale; the
// _timestamp_seconds idiom keeps every sample "now" and the measurement time
// still queryable (time() - lcars_reading_timestamp_seconds is its age).
// History before the exporter was installed is not sent: Grafana Cloud refuses
// samples older than ~2h (the backfill script, in git before 0.174.6).
//
// lcars_entries_total is a gauge despite the _total the order named it by:
// a deleted row makes it go down, which a counter may not.
//
// And the crew's numbers - the seat, the job line, the deploys
// (scripts/eng_metrics.py, docs/ops/seat-metrics.md): engineer.py renders
// them at each event into a Prometheus text file, and this appends that file
// as it stands, as node_exporter's textfile collector does, after
//
//   lcars_eng_metrics_timestamp_seconds    the file's mtime (unix time)
//
// so a file nobody has written lately shows its age in Grafana (time() -
// it) rather than a flat line of last week's values; reap rewrites it every
// five minutes. The file is $LCARS_ENG_METRICS, else metrics/metrics.prom
// under $LCARS_ENG_STATE, else under ~/.local/state/lcars-eng (engineer.py's
// own rule); LCARS_ENG_METRICS set empty turns it off. A box with no crew
// has no file, and /metrics is the journal's alone: no timestamp either, so
// absent() tells the two apart. The file is ours, rendered whole and renamed
// into place, so it is passed through unparsed - only bounded in size
// (METRICS_ENG_MAX: an arena's request must not be one file's to fill) and
// given its final newline.
//
// Who may read it: the rule of the web UI and the media files - loopback
// (Alloy on the box, and tailscale serve) without a password, the public
// port with Basic auth. No secret ever goes in the URL.
//
// A module of lcars_http.h, included from inside its
// LCARS_HTTP_IMPLEMENTATION block (SendHTTPResponse, OpenHTTPDB, JSONBuf).

static int HandleMetrics(int client_fd, Arena *arena, const char *method);

// And the server's own requests (docs/ops/http-metrics.md), counted in
// process memory from the end of each request (ServeHTTPRequest's `end:`),
// the accept loop's refusals and CheckHTTPAuth's failures:
//
//   lcars_http_requests_total{route,method,status}   counter
//   lcars_http_request_seconds{route,method}         histogram: from the
//       request's first byte to its reply sent - the log's "proc"
//   lcars_http_in_flight, lcars_http_connections_open           gauges
//   lcars_http_connections_refused_total, lcars_http_auth_failures_total
//   lcars_build_info{version} 1, lcars_process_start_time_seconds
//
// Every label is from a fixed list, never from what a client typed: the
// route is the router's name for what answered (HTTPRouteOf), anything it
// does not know is `other`; a method outside g_metrics_methods is `other`, a
// status outside g_metrics_statuses `other`; and a request refused by the
// auth check is route `unauthorized` whatever its path, so a stranger's
// scan of the public port adds a handful of series, not one per route. A
// series is written once it has counted something. Grafana Cloud bills by
// series, and route x method x status in use is a few dozen.
//
// The counts are fixed arrays of 64-bit counters added to with relaxed
// atomics: a thread per connection, no lock and no allocation on the hot
// path. A scrape reads each bucket once and builds the cumulative buckets
// and _count from those same reads, so the +Inf bucket always equals
// _count even while requests land mid-scrape; _sum (kept in nanoseconds)
// may lag them by the requests in between, as any exporter's does.
// Process memory only: a restart (a deploy) starts them at zero, which is
// what rate() expects of a counter and what lcars_process_start_time_seconds
// marks.

#define METRICS_ROUTES(X)                                                      \
  X(OTHER, "other")                                                            \
  X(UNAUTHORIZED, "unauthorized")                                              \
  X(INDEX, "index")                                                            \
  X(HEALTH, "health")                                                          \
  X(ICON, "icon")                                                              \
  X(MEDIA_FILE, "media_file")                                                  \
  X(UI, "ui")                                                                  \
  X(METRICS, "metrics")                                                        \
  X(MEDIA_UPLOAD, "media_upload")                                              \
  X(CHAT_MEDIA, "chat_media")                                                  \
  X(CALDAV, "caldav")                                                          \
  X(VAULT, "vault")                                                            \
  X(ENTRIES, "entries")                                                        \
  X(ENTRY, "entry")                                                            \
  X(ENTRY_APPEND, "entry_append")                                              \
  X(ENTRY_TITLE, "entry_title")                                                \
  X(ENTRY_END, "entry_end")                                                    \
  X(ENTRY_CALDAV, "entry_caldav")                                              \
  X(MEDIA_LIST, "media_list")                                                  \
  X(REPORTS, "reports")                                                        \
  X(TAPE, "tape")                                                              \
  X(TRANSCRIBE, "transcribe")                                                  \
  X(CHAT, "chat")                                                              \
  X(EVENTS, "events")                                                          \
  X(ASK, "ask")                                                                \
  X(QUICK, "quick")                                                            \
  X(TITLER, "titler")                                                          \
  X(ENGINEER, "engineer")                                                      \
  X(ENGINEER_POLL, "engineer_poll")                                            \
  X(ENGINEER_SAY, "engineer_say")                                              \
  X(PUBLISH, "publish")                                                        \
  X(EMBEDDINGS, "embeddings")                                                  \
  X(EMBED, "embed")                                                            \
  X(SAY_TOKEN, "say_token")                                                    \
  X(SAY, "say")                                                                \
  X(FEATURES, "features")                                                      \
  X(MAPS, "maps")                                                              \
  X(ZONE, "zone")                                                              \
  X(DUMP, "dump")                                                              \
  X(KIND_ROLES, "kind_roles")                                                  \
  X(THEME, "theme")                                                            \
  X(KINDS, "kinds")                                                            \
  X(TAGS, "tags")                                                              \
  X(STATS, "stats")

#define METRICS_ROUTE_ENUM(id, name) METRICS_ROUTE_##id,
typedef enum {
  METRICS_ROUTES(METRICS_ROUTE_ENUM) METRICS_ROUTE_COUNT
} MetricsRoute;
#undef METRICS_ROUTE_ENUM

// One request answered: its route (HTTPRouteOf), method, status (0 when
// none was sent) and seconds from its first byte to its reply sent.
static void MetricsCountRequest(MetricsRoute route, const char *method,
                                int status, double seconds);
static void MetricsInFlight(int delta);        // a request begun (+1) or done
static void MetricsConnectionsOpen(int delta); // a slot taken (+1) or let go
static void MetricsCountRefusal(void);         // every slot mid-request: 503
static void MetricsCountAuthFailure(void);     // CheckHTTPAuth's 401
static void MetricsMarkStart(void);            // RunHTTPServer, once

#ifdef LCARS_METRICS_IMPLEMENTATION

#include <float.h>
#include <math.h>

// "YYYY-MM-DD HH:MM[:SS]" (or a T between), UTC, as unix seconds - the
// shapes index.html's parseUtc takes. false for anything else, which the
// caller skips as the UI does: a row without a date is not on a timeline.
static bool MetricsParseUtc(const char *s, int64_t *out) {
  assert(out != NULL);
  if (s == NULL) {
    return false;
  }
  while (*s == ' ' || *s == '\t') {
    s++;
  }
  int y, mo, d, h, mi, sec = 0, n = 0;
  char sep;
  if (sscanf(s, "%4d-%2d-%2d%c%2d:%2d%n", &y, &mo, &d, &sep, &h, &mi, &n) !=
          6 ||
      (sep != ' ' && sep != 'T')) {
    return false;
  }
  s += n;
  if (*s == ':') {
    int m = 0;
    if (sscanf(s, ":%2d%n", &sec, &m) != 1) {
      return false;
    }
    s += m;
  }
  while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') {
    s++;
  }
  if (*s != '\0' || mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59 ||
      sec > 60 || y < 1 || h < 0 || mi < 0 || sec < 0) {
    return false;
  }
  // timegm, not mktime: UTC whatever the server's TZ (glibc, _GNU_SOURCE)
  struct tm tm = {.tm_year = y - 1900,
                  .tm_mon = mo - 1,
                  .tm_mday = d,
                  .tm_hour = h,
                  .tm_min = mi,
                  .tm_sec = sec};
  *out = (int64_t)timegm(&tm);
  return true;
}

// index.html's ZERO_TITLE: /^[+-]?(?:0+(?:[.,]0*)?|[.,]0+)(?:\s|$)/
static bool MetricsZeroTitle(const char *t) {
  if (t == NULL) {
    return false;
  }
  if (*t == '+' || *t == '-') {
    t++;
  }
  if (*t == '0') {
    while (*t == '0') {
      t++;
    }
    if (*t == '.' || *t == ',') {
      t++;
      while (*t == '0') {
        t++;
      }
    }
  } else if (*t == '.' || *t == ',') {
    t++;
    if (*t != '0') {
      return false;
    }
    while (*t == '0') {
      t++;
    }
  } else {
    return false;
  }
  // JS's \s, as far as a title can hold it in ASCII
  return *t == '\0' || *t == ' ' || *t == '\t' || *t == '\n' || *t == '\r' ||
         *t == '\f' || *t == '\v';
}

// The length of the valid UTF-8 sequence at p, or 0 when it is not one
// (a stray continuation byte, a truncated or overlong sequence, a surrogate).
static size_t MetricsUtf8Len(const unsigned char *p) {
  if (p[0] < 0x80) {
    return 1;
  }
  size_t n;
  uint32_t cp;
  if ((p[0] & 0xE0) == 0xC0) {
    n = 2;
    cp = p[0] & 0x1F;
  } else if ((p[0] & 0xF0) == 0xE0) {
    n = 3;
    cp = p[0] & 0x0F;
  } else if ((p[0] & 0xF8) == 0xF0) {
    n = 4;
    cp = p[0] & 0x07;
  } else {
    return 0;
  }
  for (size_t i = 1; i < n; i++) {
    if ((p[i] & 0xC0) != 0x80) { // also stops at the terminator
      return 0;
    }
    cp = (cp << 6) | (p[i] & 0x3F);
  }
  static const uint32_t min[5] = {0, 0, 0x80, 0x800, 0x10000};
  if (cp < min[n] || cp > 0x10FFFF || (cp >= 0xD800 && cp <= 0xDFFF)) {
    return 0;
  }
  return n;
}

// A label value: backslash, double quote and newline escaped, as the text
// format wants. A kind is free text, and Prometheus refuses the whole scrape
// over one label that is not UTF-8, so a byte that is not part of a valid
// sequence goes out as U+FFFD rather than as itself.
static void MetricsAppendLabel(JSONBuf *b, const char *s) {
  assert(b != NULL);
  const unsigned char *p = (const unsigned char *)(s ? s : "");
  while (*p) {
    size_t n = MetricsUtf8Len(p);
    if (n == 0) {
      jsonbuf_append(b, "\xEF\xBF\xBD");
      p++;
    } else if (*p == '\\') {
      jsonbuf_append(b, "\\\\");
      p++;
    } else if (*p == '"') {
      jsonbuf_append(b, "\\\"");
      p++;
    } else if (*p == '\n') {
      jsonbuf_append(b, "\\n");
      p++;
    } else {
      jsonbuf_append_len(b, (const char *)p, n);
      p += n;
    }
  }
}

// A sample value. %.17g round-trips any double, but the journal's floats
// went through a float on their way in (the UI's and the API's parsers), so
// 6.3 is stored as 6.300000190734863 - true to the bit and wrong to the eye
// in every Grafana legend. A value that is exactly a float is printed in the
// fewest digits that come back as that same float ("6.3"); anything else in
// full. %g prints infinities as "inf", which the text format spells +Inf.
static void MetricsAppendValue(JSONBuf *b, double v) {
  assert(b != NULL);
  if (isinf(v)) {
    jsonbuf_append(b, v > 0 ? "+Inf" : "-Inf");
    return;
  }
  if (isnan(v)) {
    jsonbuf_append(b, "NaN");
    return;
  }
  if (fabs(v) <= FLT_MAX && (double)(float)v == v) {
    char tmp[32];
    for (int prec = 1; prec <= 9; prec++) {
      snprintf(tmp, sizeof(tmp), "%.*g", prec, v);
      if ((float)strtod(tmp, NULL) == (float)v) {
        jsonbuf_append(b, tmp);
        return;
      }
    }
  }
  jsonbuf_appendf(b, "%.17g", v);
}

typedef struct MetricsLatest {
  bool have;
  double value;
  int64_t at;
  int64_t id;
} MetricsLatest;

// Longest kind exported, in bytes. A kind is a short slug; the bound lets
// the one being gathered sit in a fixed buffer rather than the arena (whose
// exhaustion aborts), and a row with a longer one is skipped, not fatal.
#define METRICS_KIND_MAX 256

static void MetricsEmitReading(JSONBuf *b, bool stamps, const char *kind,
                               const MetricsLatest *l) {
  assert(l != NULL);
  if (!l->have) {
    return;
  }
  jsonbuf_append(b, stamps ? "lcars_reading_timestamp_seconds{kind=\""
                           : "lcars_reading{kind=\"");
  MetricsAppendLabel(b, kind);
  jsonbuf_append(b, "\"} ");
  if (stamps) {
    jsonbuf_appendf(b, "%lld", (long long)l->at);
  } else {
    MetricsAppendValue(b, l->value);
  }
  jsonbuf_append(b, "\n");
}

// One pass over the candidate rows (ordered by kind), appending each kind's
// latest reading - its value, or with `stamps` its time. Run twice rather
// than holding every kind's result: the text format wants each metric's
// samples together, and one buffer growing in place is all the arena holds.
// The logins' reminders under the task kind `task` (task_no1, task_crew...)
// are never readings: the page keeps an open question's snooze in its
// value_int (docs/design/questions.md, "Later").
static bool MetricsReadings(sqlite3_stmt *rs, JSONBuf *b, bool stamps,
                            const char *task) {
  assert(rs != NULL && task != NULL);
  sqlite3_reset(rs);
  char kind[METRICS_KIND_MAX];
  bool have_kind = false;
  MetricsLatest latest = {0};
  int rc;
  while ((rc = sqlite3_step(rs)) == SQLITE_ROW) {
    const char *k = (const char *)sqlite3_column_text(rs, 0);
    if (k == NULL) {
      k = "";
    }
    size_t len = strlen(k);
    if (len >= sizeof(kind) || KindIsLoginTask(task, k, len)) {
      continue;
    }
    if (!have_kind || strcmp(kind, k) != 0) {
      if (have_kind) {
        MetricsEmitReading(b, stamps, kind, &latest);
      }
      memcpy(kind, k, len + 1);
      have_kind = true;
      latest = (MetricsLatest){0};
    }
    // reading(e): value_float, else value_int, else a zero title
    double v = sqlite3_column_double(rs, 3);
    if (v == 0) {
      v = (double)sqlite3_column_int64(rs, 2);
    }
    if (v == 0 && !MetricsZeroTitle((const char *)sqlite3_column_text(rs, 1))) {
      continue;
    }
    int64_t at;
    if (!MetricsParseUtc((const char *)sqlite3_column_text(rs, 4), &at)) {
      continue;
    }
    int64_t id = sqlite3_column_int64(rs, 5);
    if (!latest.have || at > latest.at || (at == latest.at && id > latest.id)) {
      latest = (MetricsLatest){true, v, at, id};
    }
  }
  if (have_kind) {
    MetricsEmitReading(b, stamps, kind, &latest);
  }
  return rc == SQLITE_DONE;
}

// The crew's metrics file, at most this many bytes; a bigger one is skipped
// (and said in the log) rather than cut, since a cut line breaks the scrape.
// eng_metrics.py's whole render is ~30KB.
#define METRICS_ENG_MAX (256 * 1024)

// The path of the crew's file into buf, or false when it is turned off or
// does not fit.
static bool MetricsEngPath(char *buf, size_t n) {
  assert(buf != NULL && n > 0);
  const char *p = getenv("LCARS_ENG_METRICS");
  int w;
  if (p != NULL) {
    if (*p == '\0') {
      return false;
    }
    w = snprintf(buf, n, "%s", p);
  } else if ((p = getenv("LCARS_ENG_STATE")) != NULL && *p != '\0') {
    w = snprintf(buf, n, "%s/metrics/metrics.prom", p);
  } else if ((p = getenv("HOME")) != NULL && *p != '\0') {
    w = snprintf(buf, n, "%s/.local/state/lcars-eng/metrics/metrics.prom", p);
  } else {
    return false;
  }
  return w > 0 && (size_t)w < n;
}

// Appends the crew's file, under its timestamp, when there is one to read.
static void MetricsAppendEng(JSONBuf *out) {
  assert(out != NULL);
  char path[PATH_MAX];
  if (!MetricsEngPath(path, sizeof(path))) {
    return;
  }
  int fd = open(path, O_RDONLY | O_CLOEXEC);
  if (fd < 0) {
    return; // no crew here, or not yet: the journal's numbers alone
  }
  struct stat sb;
  if (fstat(fd, &sb) != 0 || !S_ISREG(sb.st_mode)) {
    close(fd);
    return;
  }
  if (sb.st_size > METRICS_ENG_MAX) {
    fprintf(stderr, "metrics: %s is %lld bytes, over %d: skipped\n", path,
            (long long)sb.st_size, METRICS_ENG_MAX);
    close(fd);
    return;
  }
  jsonbuf_append(out, "# HELP lcars_eng_metrics_timestamp_seconds When the "
                      "crew's metrics file was last written.\n"
                      "# TYPE lcars_eng_metrics_timestamp_seconds gauge\n");
  jsonbuf_appendf(out, "lcars_eng_metrics_timestamp_seconds %lld\n",
                  (long long)sb.st_mtime);
  // read to the end, bounded: the file is replaced by rename, never
  // rewritten in place, so this descriptor's bytes are one whole render
  char chunk[16384];
  size_t total = 0;
  char last = '\n';
  ssize_t r;
  while (total < METRICS_ENG_MAX &&
         (r = read(fd, chunk,
                   sizeof(chunk) < METRICS_ENG_MAX - total
                       ? sizeof(chunk)
                       : METRICS_ENG_MAX - total)) != 0) {
    if (r < 0) {
      if (errno == EINTR) {
        continue;
      }
      break;
    }
    jsonbuf_append_len(out, chunk, (size_t)r);
    total += (size_t)r;
    last = chunk[r - 1];
  }
  close(fd);
  if (last != '\n') {
    jsonbuf_append(out, "\n");
  }
}

// --- the server's requests ---

#define METRICS_ROUTE_NAME(id, name) name,
static const char *const g_metrics_route_names[METRICS_ROUTE_COUNT] = {
    METRICS_ROUTES(METRICS_ROUTE_NAME)};
#undef METRICS_ROUTE_NAME

// The methods counted by name, `other` last. CalDAV's are among them: iOS
// Reminders speaks PROPFIND and REPORT all day.
static const char *const g_metrics_methods[] = {
    "GET",     "HEAD",     "POST",   "PUT",        "PATCH", "DELETE",
    "OPTIONS", "PROPFIND", "REPORT", "MKCALENDAR", "other"};
#define METRICS_METHOD_COUNT                                                   \
  ((int)(sizeof(g_metrics_methods) / sizeof(g_metrics_methods[0])))

// The statuses this server sends, `other` last; 0 is a request that ended
// with no reply (the client gone under it).
static const int g_metrics_statuses[] = {0,   200, 201, 204, 206, 207, 301, 304,
                                         400, 401, 403, 404, 405, 409, 412, 413,
                                         416, 429, 500, 502, 503, 504, -1};
#define METRICS_STATUS_COUNT                                                   \
  ((int)(sizeof(g_metrics_statuses) / sizeof(g_metrics_statuses[0])))

// The histogram's upper bounds, in seconds: an entry is a few milliseconds,
// the chat and a transcription seconds; +Inf is the slot after the last.
static const double g_metrics_buckets[] = {
    0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30};
// The same, as their `le` labels: written out, since %g makes 10 "1e+01"
// and an le that differs from scrape to scrape is a new series.
static const char *const g_metrics_bucket_les[] = {
    "0.001", "0.0025", "0.005", "0.01", "0.025", "0.05", "0.1", "0.25",
    "0.5",   "1",      "2.5",   "5",    "10",    "30",   "+Inf"};
#define METRICS_BUCKET_COUNT                                                   \
  ((int)(sizeof(g_metrics_buckets) / sizeof(g_metrics_buckets[0])))
_Static_assert(sizeof(g_metrics_bucket_les) / sizeof(g_metrics_bucket_les[0]) ==
                   sizeof(g_metrics_buckets) / sizeof(g_metrics_buckets[0]) + 1,
               "one le per bucket, and +Inf");

// ~80KB and ~60KB of counters in .bss, each bucket not cumulative (the
// scrape sums them); every one only ever added to.
static uint64_t g_metrics_requests[METRICS_ROUTE_COUNT][METRICS_METHOD_COUNT]
                                  [METRICS_STATUS_COUNT];
static uint64_t g_metrics_hist[METRICS_ROUTE_COUNT][METRICS_METHOD_COUNT]
                              [METRICS_BUCKET_COUNT + 1];
static uint64_t g_metrics_hist_ns[METRICS_ROUTE_COUNT][METRICS_METHOD_COUNT];
static int64_t g_metrics_in_flight;
static int64_t g_metrics_conns_open;
static uint64_t g_metrics_refused;
static uint64_t g_metrics_auth_failures;
static int64_t g_metrics_start_time; // unix seconds; 0 until marked

static int MetricsMethodIndex(const char *method) {
  for (int i = 0; i < METRICS_METHOD_COUNT - 1; i++) {
    if (strcmp(method, g_metrics_methods[i]) == 0) {
      return i;
    }
  }
  return METRICS_METHOD_COUNT - 1;
}

static int MetricsStatusIndex(int status) {
  for (int i = 0; i < METRICS_STATUS_COUNT - 1; i++) {
    if (status == g_metrics_statuses[i]) {
      return i;
    }
  }
  return METRICS_STATUS_COUNT - 1;
}

static void MetricsCountRequest(MetricsRoute route, const char *method,
                                int status, double seconds) {
  assert(method != NULL);
  int r = (route >= 0 && route < METRICS_ROUTE_COUNT) ? (int)route
                                                      : METRICS_ROUTE_OTHER;
  int m = MetricsMethodIndex(method);
  int b = 0;
  while (b < METRICS_BUCKET_COUNT && seconds > g_metrics_buckets[b]) {
    b++;
  }
  uint64_t ns = seconds > 0 ? (uint64_t)(seconds * 1e9) : 0;
  __atomic_fetch_add(&g_metrics_requests[r][m][MetricsStatusIndex(status)], 1,
                     __ATOMIC_RELAXED);
  __atomic_fetch_add(&g_metrics_hist[r][m][b], 1, __ATOMIC_RELAXED);
  __atomic_fetch_add(&g_metrics_hist_ns[r][m], ns, __ATOMIC_RELAXED);
}

static void MetricsInFlight(int delta) {
  __atomic_fetch_add(&g_metrics_in_flight, delta, __ATOMIC_RELAXED);
}

static void MetricsConnectionsOpen(int delta) {
  __atomic_fetch_add(&g_metrics_conns_open, delta, __ATOMIC_RELAXED);
}

static void MetricsCountRefusal(void) {
  __atomic_fetch_add(&g_metrics_refused, 1, __ATOMIC_RELAXED);
}

static void MetricsCountAuthFailure(void) {
  __atomic_fetch_add(&g_metrics_auth_failures, 1, __ATOMIC_RELAXED);
}

static void MetricsMarkStart(void) {
  struct timespec ts;
  clock_gettime(CLOCK_REALTIME, &ts);
  __atomic_store_n(&g_metrics_start_time, (int64_t)ts.tv_sec, __ATOMIC_RELAXED);
}

static uint64_t MetricsLoad(const uint64_t *p) {
  return __atomic_load_n(p, __ATOMIC_RELAXED);
}

// The section HandleMetrics writes after the journal's numbers.
static void MetricsAppendHTTP(JSONBuf *out) {
  assert(out != NULL);
  jsonbuf_append(out, "# HELP lcars_http_requests_total Requests answered, "
                      "by route, method and status.\n"
                      "# TYPE lcars_http_requests_total counter\n");
  for (int r = 0; r < METRICS_ROUTE_COUNT; r++) {
    for (int m = 0; m < METRICS_METHOD_COUNT; m++) {
      for (int st = 0; st < METRICS_STATUS_COUNT; st++) {
        uint64_t n = MetricsLoad(&g_metrics_requests[r][m][st]);
        if (n == 0) {
          continue;
        }
        jsonbuf_appendf(out,
                        "lcars_http_requests_total{route=\"%s\",method=\"%s\",",
                        g_metrics_route_names[r], g_metrics_methods[m]);
        if (g_metrics_statuses[st] < 0) {
          jsonbuf_append(out, "status=\"other\"} ");
        } else {
          jsonbuf_appendf(out, "status=\"%d\"} ", g_metrics_statuses[st]);
        }
        jsonbuf_appendf(out, "%llu\n", (unsigned long long)n);
      }
    }
  }
  jsonbuf_append(out, "# HELP lcars_http_request_seconds The server's own "
                      "time per request, from its first byte to its reply "
                      "sent.\n"
                      "# TYPE lcars_http_request_seconds histogram\n");
  for (int r = 0; r < METRICS_ROUTE_COUNT; r++) {
    for (int m = 0; m < METRICS_METHOD_COUNT; m++) {
      uint64_t got[METRICS_BUCKET_COUNT + 1];
      uint64_t count = 0;
      for (int b = 0; b <= METRICS_BUCKET_COUNT; b++) {
        got[b] = MetricsLoad(&g_metrics_hist[r][m][b]);
        count += got[b];
      }
      if (count == 0) {
        continue;
      }
      char labels[64];
      snprintf(labels, sizeof(labels), "route=\"%s\",method=\"%s\"",
               g_metrics_route_names[r], g_metrics_methods[m]);
      uint64_t cum = 0;
      for (int b = 0; b <= METRICS_BUCKET_COUNT; b++) {
        cum += got[b];
        jsonbuf_appendf(
            out, "lcars_http_request_seconds_bucket{%s,le=\"%s\"} %llu\n",
            labels, g_metrics_bucket_les[b], (unsigned long long)cum);
      }
      jsonbuf_appendf(out, "lcars_http_request_seconds_sum{%s} %.9f\n", labels,
                      (double)MetricsLoad(&g_metrics_hist_ns[r][m]) / 1e9);
      jsonbuf_appendf(out, "lcars_http_request_seconds_count{%s} %llu\n",
                      labels, (unsigned long long)count);
    }
  }
  jsonbuf_appendf(
      out,
      "# HELP lcars_http_in_flight Requests being handled, this scrape's "
      "own included.\n"
      "# TYPE lcars_http_in_flight gauge\n"
      "lcars_http_in_flight %lld\n"
      "# HELP lcars_http_connections_open Connections holding a slot, kept-"
      "alive idle ones included (the cap is %d).\n"
      "# TYPE lcars_http_connections_open gauge\n"
      "lcars_http_connections_open %lld\n"
      "# HELP lcars_http_connections_refused_total Connections refused with "
      "503: every slot mid-request.\n"
      "# TYPE lcars_http_connections_refused_total counter\n"
      "lcars_http_connections_refused_total %llu\n"
      "# HELP lcars_http_auth_failures_total Requests the auth check "
      "refused (401).\n"
      "# TYPE lcars_http_auth_failures_total counter\n"
      "lcars_http_auth_failures_total %llu\n"
      "# HELP lcars_build_info The server's version.\n"
      "# TYPE lcars_build_info gauge\n"
      "lcars_build_info{version=\"",
      (long long)__atomic_load_n(&g_metrics_in_flight, __ATOMIC_RELAXED),
      HTTP_MAX_CONCURRENT_CONNECTIONS,
      (long long)__atomic_load_n(&g_metrics_conns_open, __ATOMIC_RELAXED),
      (unsigned long long)MetricsLoad(&g_metrics_refused),
      (unsigned long long)MetricsLoad(&g_metrics_auth_failures));
  MetricsAppendLabel(out, LCARS_VERSION_STRING);
  jsonbuf_appendf(
      out,
      "\"} 1\n"
      "# HELP lcars_process_start_time_seconds When the server started "
      "(unix time).\n"
      "# TYPE lcars_process_start_time_seconds gauge\n"
      "lcars_process_start_time_seconds %lld\n",
      (long long)__atomic_load_n(&g_metrics_start_time, __ATOMIC_RELAXED));
}

static int HandleMetrics(int client_fd, Arena *arena, const char *method) {
  assert(client_fd >= 0);
  assert(arena_valid(arena));
  assert(method != NULL);

  if (strcmp(method, "GET") != 0) {
    return SendJSONError(client_fd, 405, "Method %s not allowed on /metrics",
                         method);
  }

  sqlite3 *db;
  if (!OpenHTTPDB(client_fd, &db)) {
    return 500;
  }

  // The readings: SQL narrows to rows that could be one (a non-zero column,
  // or a title opening as a zero might), C applies the exact rule.
  sqlite3_stmt *rs = NULL;
  sqlite3_stmt *cs = NULL;
  int rc = sqlite3_prepare_v2(
      db,
      "SELECT COALESCE(kind, ''), title, value_int, value_float, "
      "created_at_utc, id "
      "FROM entries WHERE (deleted IS NULL OR deleted = 0) AND "
      "(value_float <> 0 OR value_int <> 0 OR title GLOB '[-+.,0]*') "
      "ORDER BY 1;",
      -1, &rs, NULL);
  if (rc == SQLITE_OK) {
    rc = sqlite3_prepare_v2(
        db,
        "SELECT COALESCE(kind, ''), COUNT(*) FROM entries WHERE deleted IS "
        "NULL OR deleted = 0 GROUP BY 1 ORDER BY 1;",
        -1, &cs, NULL);
  }
  if (rc != SQLITE_OK) {
    int status = SendJSONError(client_fd, 500, "Failed to prepare query: %s",
                               sqlite3_errmsg(db));
    sqlite3_finalize(rs);
    sqlite3_close(db);
    return status;
  }

  JSONBuf out;
  jsonbuf_init(&out, arena);
  jsonbuf_append(&out, "# HELP lcars_reading The latest reading of each kind "
                       "(value_float, else value_int).\n"
                       "# TYPE lcars_reading gauge\n");
  char task[KIND_MAX];
  (void)KindFor(db, "task", task, sizeof(task)); // the default when unset
  bool ok = MetricsReadings(rs, &out, false, task);
  jsonbuf_append(&out, "# HELP lcars_reading_timestamp_seconds When the "
                       "latest reading of each kind was measured.\n"
                       "# TYPE lcars_reading_timestamp_seconds gauge\n");
  ok = ok && MetricsReadings(rs, &out, true, task);
  jsonbuf_append(&out, "# HELP lcars_entries_total Live (not deleted) "
                       "entries of each kind.\n"
                       "# TYPE lcars_entries_total gauge\n");
  while (ok && (rc = sqlite3_step(cs)) == SQLITE_ROW) {
    jsonbuf_append(&out, "lcars_entries_total{kind=\"");
    MetricsAppendLabel(&out, (const char *)sqlite3_column_text(cs, 0));
    jsonbuf_appendf(&out, "\"} %lld\n", (long long)sqlite3_column_int64(cs, 1));
  }
  ok = ok && rc == SQLITE_DONE;
  if (ok) {
    MetricsAppendHTTP(&out);
    MetricsAppendEng(&out);
  }

  int status;
  if (!ok) {
    status = SendJSONError(client_fd, 500, "Metrics query failed: %s",
                           sqlite3_errmsg(db));
  } else if (out.overflow) {
    status = SendJSONError(client_fd, 500, "Metrics too large to send");
  } else {
    status = SendHTTPResponse(client_fd, 200,
                              "text/plain; version=0.0.4; charset=utf-8",
                              out.data ? out.data : "", out.len);
  }
  sqlite3_finalize(rs);
  sqlite3_finalize(cs);
  sqlite3_close(db);
  return status;
}

#endif // LCARS_METRICS_IMPLEMENTATION
#endif // LCARS_METRICS_H
