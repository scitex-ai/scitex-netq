---
description: |
  [TOPIC] Python API
  [DETAILS] Public Python API of scitex-netq — create_app, summarize_window, rfc3550_jitter, Judge, Level, Profile, load_profile, DEFAULT_PROFILE, Store.
tags: [scitex-netq-python-api]
---

# Python API

```python
from scitex_netq import (
    create_app,
    summarize_window,
    rfc3550_jitter,
    Judge,
    Level,
    Profile,
    load_profile,
    DEFAULT_PROFILE,
    Store,
)
```

## create_app(db_path="netq.sqlite3", token=None, profile=None, trust_proxy=False) -> FastAPI

The management server as an ASGI app. `token=None` disables authentication.
`trust_proxy=True` reads client IPs from `X-Forwarded-For` — only behind a
reverse proxy you control.

```python
import uvicorn

uvicorn.run(create_app("netq.sqlite3", token="change-me"), port=8765)
```

## summarize_window(samples, throughput_bytes=None, throughput_ms=None) -> dict

`samples` is an iterable of `(rtt_ms, during_burst)`; `rtt_ms < 0` means the
echo never returned. Returns `probes_sent`, `probes_recv`, `loss_rate`,
`rtt_ms_mean/p50/p95`, `latency_ms` (= p50 / 2), `jitter_ms`,
`throughput_mbps`, `probes_burst`, `probes_burst_lost`.

```python
summarize_window([(20.0, 0)] * 95 + [(-1, 0)] * 5)["loss_rate"]  # 0.05
```

## rfc3550_jitter(values) -> float | None

RFC 3550 estimator over a delay series, time-averaged. `None` for fewer than
two values.

## Judge(levels, fallback="NG", version="unversioned").judge(metrics) -> (level, reason)

`Level(name, max_latency_ms, max_jitter_ms, max_loss_rate, min_throughput_mbps)`
— any bound may be `None`. Levels are tried best-first; metrics that are
`None` are not judged.

## Profile(name, judge, attr_labels, stun_urls) / load_profile("module:attr")

Deployment settings. `attr_labels` keys must be among `user`, `site`,
`device`, `condition`. `load_profile("")` returns `DEFAULT_PROFILE`, whose
thresholds are illustrative only.

## Store(path)

`search(since=None, until=None, limit=1000, **attrs)` with attrs among
`session, user, site, device, condition, level, ice_local_type,
ice_remote_type`; `add_measurement(row)`, `peers(session=None)`, `counts()`,
`close()`.
