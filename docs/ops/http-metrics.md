# The server's request metrics

How long the server takes per request and how many it serves, in Grafana:
`GET /metrics` (`lcars_metrics.h`) carries them beside the journal's
readings and the crew's file, and the Grafana Alloy on the VPS already
scrapes it (`scripts/metrics/config.alloy`, job `lcars`, every 60 s), so
nothing in the scrape changed. The point is to tell the server's own time
from the network path's: when the Apple Watch's shortcut takes seconds and
`lcars_http_request_seconds{route="entries",method="POST"}` says 3 ms, the
seconds are tailscale's, the phone's or the watch's.

## How it works

- Counted in process memory, at the end of every request
  (`ServeHTTPRequest`'s `end:` in `lcars_http.h`, where the log's `HTTP
  Reply:` line is printed), at the accept loop's refusal, and in
  `CheckHTTPAuth`'s refusal. Fixed arrays of 64-bit counters, added to with
  relaxed atomics: no lock, no allocation on the hot path.
- The time is the log's `proc`: from the request's first byte to its reply
  sent. Not the wait for the request (a kept-alive connection's idle time,
  the log's `idle`). A streamed reply (`/events`, the chat) counts until
  its stream ends.
- A restart (a deploy that changed C) starts every counter at zero, which
  `rate()` and `increase()` handle; `lcars_process_start_time_seconds`
  marks it, and the dashboard draws it as an annotation with the version.

## The metrics

| metric | type | labels | meaning |
|---|---|---|---|
| `lcars_http_requests_total` | counter | `route`, `method`, `status` | requests answered |
| `lcars_http_request_seconds` | histogram | `route`, `method` | the server's own time per request; buckets 0.001 0.0025 0.005 0.01 0.025 0.05 0.1 0.25 0.5 1 2.5 5 10 30 +Inf |
| `lcars_http_in_flight` | gauge | - | requests being handled (the scrape's own included) |
| `lcars_http_connections_open` | gauge | - | connections holding one of the 64 slots, idle keep-alives included |
| `lcars_http_connections_refused_total` | counter | - | connections refused with 503: every slot mid-request |
| `lcars_http_auth_failures_total` | counter | - | 401s from the auth check (a wrong, missing or malformed password) |
| `lcars_build_info` | gauge | `version` | 1, the running server's version (`lcars version`) |
| `lcars_process_start_time_seconds` | gauge | - | when the server started, unix time |

The labels, each from a fixed list in the code - never the path or
anything a client typed:

- `route`: the router's name for what answered (`HTTPRouteOf` in
  `lcars_http.h`, beside the router, in its order; the names in
  `METRICS_ROUTES`, `lcars_metrics.h`): `entries` (`/entries`), `entry`
  (`/entries/<id>`), `entry_append`, `entry_title`, `entry_end`,
  `entry_caldav`, `media_upload`, `media_list`, `media_file` (a file under
  `/media/`), `chat_media`, `ui` (`/ui/`), `caldav`, `vault`, `reports`,
  `tape`, `transcribe`, `chat`, `events`, `ask`, `quick`, `titler`, `engineer_poll`
  (`/engineer/<name>`), `engineer_say`, `engineer` (the rest of
  `/engineer`), `publish`, `embeddings`, `embed`, `say_token`, `say`,
  `features`, `maps`, `zone`, `dump`, `kind_roles`, `theme`, `kinds`,
  `stats`, `index` (`/`), `health`, `icon`, `metrics`; `other` for a path
  no route knows; and `unauthorized` for any request the auth check
  refused, whatever its path - so a stranger's scan of the public port is
  a handful of series, not one per route it guessed.
- `method`: `GET`, `HEAD`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`,
  `PROPFIND`, `REPORT`, `MKCALENDAR`, else `other`.
- `status`: the code sent, from the server's own list (200 201 204 206
  207 301 304 400 401 403 404 405 409 412 413 416 429 500 502 503 504),
  else `other`; `0` is a request that ended with no reply sent.

A series appears once it has counted something. Route x method x status
in use is a few dozen series; the histogram's are 17 lines per route and
method in use. `test/metrics.py` checks that a scan of random paths and
methods adds a bounded few, and a second scan none.

A new route in the router: give it a name in `METRICS_ROUTES` and a line
in `HTTPRouteOf`, else it counts as `other` (safe, only vague).

## PromQL

Every query on the `lcars` job; `[5m]` is five scrapes at 60 s.

- Requests per second by route:
  `sum by (route) (rate(lcars_http_requests_total{job="lcars"}[5m]))`
- p50, p90, p99 by route:
  `histogram_quantile(0.5, sum by (le, route) (rate(lcars_http_request_seconds_bucket{job="lcars"}[5m])))`,
  and the same with `0.9` and `0.99`. A quantile is interpolated inside
  its bucket: a create at 3 ms reads as "between 2.5 and 5 ms"; the mean is
  exact:
  `sum by (route) (rate(lcars_http_request_seconds_sum{job="lcars"}[5m])) / sum by (route) (rate(lcars_http_request_seconds_count{job="lcars"}[5m]))`
- Error rate (the share answered 5xx):
  `sum(rate(lcars_http_requests_total{job="lcars",status=~"5.."}[5m])) / sum(rate(lcars_http_requests_total{job="lcars"}[5m]))`
  (`status=~"4.."` for the client's errors, 401s among them)
- The time to create an entry (the watch's shortcut):
  `histogram_quantile(0.9, sum by (le) (rate(lcars_http_request_seconds_bucket{job="lcars",route="entries",method="POST"}[1h])))`;
  the slowest of the last day:
  `histogram_quantile(0.99, sum by (le) (increase(lcars_http_request_seconds_bucket{job="lcars",route="entries",method="POST"}[1d])))`
- Auth failures per hour:
  `increase(lcars_http_auth_failures_total{job="lcars"}[1h])`
- Uptime: `time() - lcars_process_start_time_seconds{job="lcars"}`;
  restarts: `changes(lcars_process_start_time_seconds{job="lcars"}[1d])`;
  the version: `lcars_build_info{job="lcars"}` (its `version` label).

## The dashboard

`docs/ops/grafana-http-dashboard.json`: Dashboards, New, Import, upload
it, and pick the Grafana Cloud Prometheus data source (as the seat's,
docs/ops/seat-metrics.md). Sixteen panels: requests per second, a create's
p90, the 5xx share, auth failures in a day, uptime, the version; requests
per second by route, the time to create an entry (p50/p90/p99), p50, p90
and p99 by route, responses by status, the error rate (4xx and 5xx), auth
failures per hour, in flight and open connections, connections refused
per hour. Restarts are drawn on every panel as an annotation carrying the
version.

Tests: `lcars-ui/test/metrics.py` (the series declared and well-formed, a
request counted, a 0.3 s request in its bucket, an unknown path as
`other`, the 401s, a refused connection, the cardinality, and the
dashboard's queries against what is exported).
