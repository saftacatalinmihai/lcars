#ifndef LCARS_TAGS_H
#define LCARS_TAGS_H

// Tags on entries (docs/design/tags.md). An entry has one kind and any
// number of tags, kept in `entries.tags` as one comma-joined list with no
// spaces ("running,outdoors"), '' for none.
//
// The kind field rule, here so every client gets it (the console, lcars-cli,
// the watch's Shortcut, the chat): a `kind` with commas is split, its first
// token the kind and the rest tags - "workout, running, outdoors" is kind
// `workout`, tags running and outdoors. Both entry writes also take `tags`,
// a JSON array of strings or one comma string, merged with the kind's.
//
// Each tag is normalised as the console's kind picker names a new kind
// (`.trim().replace(/\s+/g, "_")`): trimmed, each run of white space one
// underscore; the case kept. Empty tokens go, a repeat goes, and a tag equal
// to the kind goes (a tag says something the kind does not). At most
// TAG_MAX_BYTES a tag and TAG_MAX_COUNT tags: over either, or a control
// byte in one, is a 400 - cutting a tag would make another tag of it.
//
// Why a column and not a side table: the list travels with the row in every
// read (/dump, the page's mirror, the CLI) at no join, a tag filter is one
// instr() on it, and a journal has a few thousand rows, which GET /tags'
// split counts in a few milliseconds. A tag is never a comma, so the list
// needs no escaping, and `,<list>,` holds `,<tag>,` exactly when the row
// has it.
//
//   GET /tags[?deleted=1]   [{"tag", "count", "last_modified_at_utc"}]
//   GET /entries?tag=X&tag=Y  rows with every tag given (with kind=, both)

#include <stdbool.h>
#include <stddef.h>

#define TAG_MAX_BYTES 64
#define TAG_MAX_COUNT 32
// The stored list at its longest: every tag at its cap, a comma after each
#define TAGS_MAX_LEN (TAG_MAX_COUNT * (TAG_MAX_BYTES + 1))
// A `kind` field as the writes and the login gates read it: a kind and its
// tags, with room for the spaces after the commas
#define KIND_FIELD_MAX (TAGS_MAX_LEN + 256)

typedef struct TagList {
  char text[TAGS_MAX_LEN + 1]; // comma-joined, no spaces
  size_t len;
  int count;
} TagList;

#ifdef LCARS_TAGS_IMPLEMENTATION

// One token of a list, normalised into `out` (TAG_MAX_BYTES + 1): trimmed,
// white space runs to one '_'. False with `err` said on a control byte or a
// tag over the cap; an empty token is true with out "".
static bool TagNormalize(const char *p, size_t n, char *out, char *err,
                         size_t err_size) {
  assert(p != NULL && out != NULL && err != NULL && err_size > 0);
  // JavaScript's \s over ASCII: space, \t \n \v \f \r. Its Unicode spaces
  // (NBSP and the rest) are kept as they are: a picker's query never holds
  // them but by a paste, and a byte rule here cannot see them whole.
#define TAG_SPACE(c)                                                           \
  ((c) == ' ' || (c) == '\t' || (c) == '\n' || (c) == '\v' || (c) == '\f' ||   \
   (c) == '\r')
  while (n > 0 && TAG_SPACE(p[0])) {
    p++;
    n--;
  }
  while (n > 0 && TAG_SPACE(p[n - 1])) {
    n--;
  }
  size_t o = 0;
  for (size_t i = 0; i < n; i++) {
    unsigned char c = (unsigned char)p[i];
    if (TAG_SPACE(c)) {
      if (o > 0 && out[o - 1] == '_' && i > 0 && TAG_SPACE(p[i - 1])) {
        continue; // the same run
      }
      c = '_';
    } else if (c < 0x20 || c == 0x7f) {
      snprintf(err, err_size, "a tag holds no control characters");
      return false;
    }
    if (o >= TAG_MAX_BYTES) {
      snprintf(err, err_size, "a tag is at most %d bytes (\"%.24s...\")",
               TAG_MAX_BYTES, p);
      return false;
    }
    out[o++] = (char)c;
  }
#undef TAG_SPACE
  out[o] = '\0';
  return true;
}

static bool TagListHas(const TagList *l, const char *tag) {
  size_t n = strlen(tag);
  for (const char *p = l->text; *p;) {
    const char *comma = strchr(p, ',');
    size_t len = comma ? (size_t)(comma - p) : strlen(p);
    if (len == n && memcmp(p, tag, n) == 0) {
      return true;
    }
    if (!comma) {
      break;
    }
    p = comma + 1;
  }
  return false;
}

// Adds every comma-separated token of p[0..n) in order, normalised, each
// once. False with `err` said on a bad tag or one too many.
static bool TagListAdd(TagList *l, const char *p, size_t n, char *err,
                       size_t err_size) {
  assert(l != NULL && p != NULL);
  const char *end = p + n;
  while (p <= end) {
    const char *comma = memchr(p, ',', (size_t)(end - p));
    const char *stop = comma ? comma : end;
    char tag[TAG_MAX_BYTES + 1];
    if (!TagNormalize(p, (size_t)(stop - p), tag, err, err_size)) {
      return false;
    }
    if (tag[0] != '\0' && !TagListHas(l, tag)) {
      if (l->count >= TAG_MAX_COUNT) {
        snprintf(err, err_size, "an entry has at most %d tags", TAG_MAX_COUNT);
        return false;
      }
      size_t t = strlen(tag);
      assert(l->len + t + 1 <= TAGS_MAX_LEN);
      if (l->len > 0) {
        l->text[l->len++] = ',';
      }
      memcpy(l->text + l->len, tag, t + 1);
      l->len += t;
      l->count++;
    }
    if (!comma) {
      break;
    }
    p = comma + 1;
  }
  return true;
}

// Takes `kind` out of the list: a tag equal to the kind says nothing.
static void TagListDrop(TagList *l, const char *kind) {
  assert(l != NULL && kind != NULL);
  if (kind[0] == '\0' || !TagListHas(l, kind)) {
    return;
  }
  TagList kept = {0};
  char err[8];
  for (const char *p = l->text; *p;) {
    const char *comma = strchr(p, ',');
    size_t len = comma ? (size_t)(comma - p) : strlen(p);
    if (!(len == strlen(kind) && memcmp(p, kind, len) == 0)) {
      bool ok = TagListAdd(&kept, p, len, err, sizeof(err));
      assert(ok); // already normalised and under the caps
      (void)ok;
    }
    if (!comma) {
      break;
    }
    p = comma + 1;
  }
  *l = kept;
}

// src into dst, cut to dst_size as snprintf("%s") cuts it. A copy of our
// own because -O3's -Wformat-truncation reads every snprintf of the field's
// 2336 bytes into the kind's 128 as a warning, and the embedded build
// (test/uigzip.py) is held to none: the cut is the point here.
static void TagCopyCut(char *dst, size_t dst_size, const char *src) {
  assert(dst != NULL && src != NULL && dst_size > 0); // dst_size - 1 below
  size_t n = strnlen(src, dst_size - 1);
  memcpy(dst, src, n);
  dst[n] = '\0';
}

// The body's `kind` field, read once for the writes and the login gates
// alike, so the two never disagree on what kind a body names: `kind` gets
// the kind (cut to kind_size, as the handlers always cut it), `rest` (may be
// NULL) the text after its first comma, "" without one. Without a comma the
// kind is the field as sent, as it was before tags; with one, its first
// token, normalised as a tag is. False when the body has no string `kind`.
static bool JsonKindField(const char *body, char *kind, size_t kind_size,
                          char *rest, size_t rest_size) {
  assert(body != NULL && kind != NULL && kind_size > 0);
  char field[KIND_FIELD_MAX];
  if (!json_get_string(body, "kind", field, sizeof(field))) {
    return false;
  }
  if (rest != NULL) {
    assert(rest_size > 0);
    rest[0] = '\0';
  }
  char *comma = strchr(field, ',');
  if (comma == NULL) {
    TagCopyCut(kind, kind_size, field);
    return true;
  }
  char head[TAG_MAX_BYTES * 4];
  char err[8];
  // the kind's own token is not held to a tag's cap: the cut below is the
  // one a kind always had, and a control byte in it stays as before
  size_t n = (size_t)(comma - field);
  if (n < sizeof(head) && TagNormalize(field, n, head, err, sizeof(err))) {
    TagCopyCut(kind, kind_size, head);
  } else {
    *comma = '\0';
    TagCopyCut(kind, kind_size, field);
  }
  if (rest != NULL) {
    snprintf(rest, rest_size, "%s", comma + 1);
  }
  return true;
}

// The body's `tags`: an array of strings, one comma string, or null for
// none. *given says whether the body named it at all. False with `err` said
// on another shape or a bad tag.
static bool JsonTagsField(const char *body, TagList *l, bool *given, char *err,
                          size_t err_size) {
  assert(body != NULL && l != NULL && given != NULL);
  JsonSpan v;
  *given = json_body_member(body, "tags", &v);
  if (!*given || (v.len == 4 && memcmp(v.data, "null", 4) == 0)) {
    return true;
  }
  char one[KIND_FIELD_MAX];
  if (v.len >= 2 && v.data[0] == '"') {
    size_t n = json_unescape(v.data + 1, v.data + v.len - 1, one, sizeof(one));
    return TagListAdd(l, one, n, err, err_size);
  }
  if (v.len >= 2 && v.data[0] == '[') {
    const char *cursor = NULL;
    JsonSpan item;
    while (json_array_next(v, &cursor, &item)) {
      if (item.len < 2 || item.data[0] != '"') {
        snprintf(err, err_size, "tags is a list of strings");
        return false;
      }
      size_t n = json_unescape(item.data + 1, item.data + item.len - 1, one,
                               sizeof(one));
      if (!TagListAdd(l, one, n, err, err_size)) {
        return false;
      }
    }
    return true;
  }
  snprintf(err, err_size, "tags is a list of strings or one comma string");
  return false;
}

// A write's kind and tags from its JSON body: the kind field's tail, then
// `tags`, the kind dropped from them. *tags_given: the body said anything of
// tags (a comma in the kind or a `tags` member), so PATCH replaces the list.
// False with `err` said; true with kind "" and kind_given false when the
// body names no kind.
static bool EntryKindAndTags(const char *body, char *kind, size_t kind_size,
                             bool *kind_given, TagList *tags, bool *tags_given,
                             char *err, size_t err_size) {
  assert(body != NULL && kind != NULL && tags != NULL);
  assert(kind_given != NULL && tags_given != NULL);
  memset(tags, 0, sizeof(*tags));
  kind[0] = '\0';
  char rest[KIND_FIELD_MAX];
  *kind_given = JsonKindField(body, kind, kind_size, rest, sizeof(rest));
  bool had_comma = false;
  if (*kind_given) {
    // a kind field with a comma said its tags, even "workout," (none)
    char field[KIND_FIELD_MAX];
    json_get_string(body, "kind", field, sizeof(field));
    had_comma = strchr(field, ',') != NULL;
    if (!TagListAdd(tags, rest, strlen(rest), err, err_size)) {
      return false;
    }
  }
  bool member = false;
  if (!JsonTagsField(body, tags, &member, err, err_size)) {
    return false;
  }
  *tags_given = had_comma || member;
  TagListDrop(tags, kind);
  return true;
}

// GET /tags - each tag with its count and its newest row's stamp, as GET
// /kinds is for kinds: what the console's Tags filter and `lcars-cli tags`
// list. The list is split in SQL (a recursive CTE over `<list>,`), so no
// row's tags are held here.
static int HandleGetTags(int client_fd, Arena *arena, const char *query) {
  assert(client_fd >= 0);
  assert(arena_valid(arena));
  assert(query != NULL);

  bool ok = true;
  bool include_deleted = false;
  if (!query_get_bool(query, "deleted", &include_deleted, &ok) && !ok) {
    return SendJSONError(client_fd, 400, "Invalid 'deleted' value (0 or 1)");
  }
  sqlite3 *db;
  if (!OpenHTTPDB(client_fd, &db)) {
    return 500;
  }
  const char *sql =
      "WITH RECURSIVE split(tag, rest, lm) AS ("
      " SELECT '', tags || ',', last_modified_at_utc FROM entries"
      " WHERE ifnull(tags, '') != '' AND (?1 OR deleted IS NULL OR"
      " deleted = 0) AND (?2 OR " UNCLASSIFIED_SQL ")"
      " UNION ALL"
      " SELECT substr(rest, 1, instr(rest, ',') - 1),"
      " substr(rest, instr(rest, ',') + 1), lm FROM split WHERE rest != '')"
      " SELECT tag, COUNT(*), MAX(lm) FROM split WHERE tag != ''"
      " GROUP BY tag ORDER BY tag ASC;";
  sqlite3_stmt *stmt;
  if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
    int status = SendJSONError(client_fd, 500, "Failed to prepare query: %s",
                               sqlite3_errmsg(db));
    sqlite3_close(db);
    return status;
  }
  sqlite3_bind_int(stmt, 1, include_deleted ? 1 : 0);
  // a Secret row's tags are plaintext, as its kind is; a login that sees no
  // classified row sees none of theirs (ConnHidesClassified)
  sqlite3_bind_int(stmt, 2, ConnHidesClassified() ? 0 : 1);

  JSONBuf out;
  jsonbuf_init(&out, arena);
  jsonbuf_append(&out, "[");
  bool first = true;
  while (sqlite3_step(stmt) == SQLITE_ROW && !out.overflow) {
    jsonbuf_append(&out, first ? "{\"tag\":" : ",{\"tag\":");
    first = false;
    jsonbuf_append_json_string(&out,
                               (const char *)sqlite3_column_text(stmt, 0));
    jsonbuf_appendf(&out, ",\"count\":%d,\"last_modified_at_utc\":",
                    sqlite3_column_int(stmt, 1));
    jsonbuf_append_json_string(&out,
                               (const char *)sqlite3_column_text(stmt, 2));
    jsonbuf_append(&out, "}");
  }
  jsonbuf_append(&out, "]");
  sqlite3_finalize(stmt);
  sqlite3_close(db);
  return SendJSONBuf(client_fd, &out);
}

// An entry's tags as a JSON array, from the stored list
static void AppendTagsJSON(JSONBuf *b, const char *list) {
  jsonbuf_append(b, "[");
  bool first = true;
  for (const char *p = list ? list : ""; *p;) {
    const char *comma = strchr(p, ',');
    size_t len = comma ? (size_t)(comma - p) : strlen(p);
    if (len > 0) {
      char tag[TAG_MAX_BYTES * 4 + 1];
      // a stored tag is under the cap; one a hand edit made longer is cut
      // whole bytes, never past the buffer
      if (len >= sizeof(tag)) {
        len = sizeof(tag) - 1;
      }
      memcpy(tag, p, len);
      tag[len] = '\0';
      if (!first) {
        jsonbuf_append(b, ",");
      }
      first = false;
      jsonbuf_append_json_string(b, tag);
    }
    if (!comma) {
      break;
    }
    p = comma + 1;
  }
  jsonbuf_append(b, "]");
}

#endif // LCARS_TAGS_IMPLEMENTATION
#endif // LCARS_TAGS_H
