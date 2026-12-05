---
description: |
  [TOPIC] HTTP API
  [DETAILS] Routes of the scitex-netq management server — pages, WebSocket signaling, report intake, measurement search, live sessions, config, health; token authentication.
tags: [scitex-netq-http-api]
---

# HTTP API

Served by `scitex-netq start-server` (or `create_app(...)` under any ASGI
server). When a token is set, every route except `/healthz`, `/login` and
`/static/*` needs it, as `?token=<token>` or as the `netq_token` cookie set by
the login form. API routes answer 401 without it; pages redirect to `/login`.

| Route | Purpose |
|---|---|
| `GET /` | Management page: live sessions, join form, search |
| `GET /measure?session=<id>&user=&site=&device=&condition=` | Measurement page for one peer |
| `GET /login`, `POST /login` (form field `token`) | Login |
| `WS /ws/{session}` | Signaling. Server sends `role`, `peer`, `start`, `peer-left`, `result`, `error`; any text a peer sends is relayed to the other peer (SDP offer/answer, ICE candidates). A third peer gets `error` and is closed; a missing token closes with code 4401 |
| `POST /api/report` | One window from the offerer; returns the judged, stored row |
| `GET /api/measurements?session=&user=&site=&device=&condition=&level=&since=&until=&limit=` | Search, newest first |
| `GET /api/sessions` | Live sessions with peer roles, IPs and attributes; row counts |
| `GET /api/config` | Profile name, attribute labels, STUN URLs, judge version |
| `GET /healthz` | `{"ok": true}` |

## POST /api/report body

```json
{
  "session": "s1",
  "attrs": {"user": "alice", "site": "office", "device": "laptop", "condition": "wifi"},
  "samples": [[30.1, 0], [-1, 0], [512.0, 1]],
  "throughput": {"bytes": 2500000, "ms": 1000},
  "ice": {"local_type": "host", "remote_type": "srflx", "protocol": "udp"},
  "window_start": 1796400000.0,
  "window_end": 1796400005.0
}
```

`samples` are `[rtt_ms, during_burst]`; `rtt_ms < 0` means the echo never
returned. `session` is required (400 otherwise); everything else is optional.
