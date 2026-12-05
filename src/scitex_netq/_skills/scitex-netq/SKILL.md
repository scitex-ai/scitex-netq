---
name: scitex-netq
description: |
  [WHAT] Browser-to-browser (WebRTC DataChannel) network quality measurement — latency, jitter (RFC 3550), round-trip loss, throughput — with server-side judgement against a pluggable threshold profile and SQLite storage searchable by attribute.
  [WHEN] Use when the user asks to "measure network quality between two devices", "measure latency / jitter / packet loss in the browser", "run a WebRTC P2P quality test", "judge link quality against thresholds", or to search stored measurement windows.
  [HOW] `scitex-netq start-server` then open `/measure?session=<id>` in two browsers; or `from scitex_netq import create_app, summarize_window`.
tags: [scitex-netq]
primary_interface: cli
interfaces:
  python: 2
  cli: 2
  mcp: 0
  skills: 2
  http: 2
---

# scitex-netq

Two browsers join a session on a small management server, connect to each
other peer-to-peer, and measure the path between them continuously. The server
computes the metrics from raw probe samples, judges every window against the
active `Profile`, stores it and makes it searchable. Read the limitations
before quoting a number.

## Sub-skills

### Core (01–09)
- [01_installation.md](01_installation.md) — install and import check
- [02_quick-start.md](02_quick-start.md) — two local browser peers in one minute
- [03_python-api.md](03_python-api.md) — `create_app`, `summarize_window`, `Judge`, `Profile`, `Store`
- [04_cli-reference.md](04_cli-reference.md) — `start-server`, `list-measurements`, `show-profile`
- [06_http-api.md](06_http-api.md) — routes, signaling messages, report body

### Workflows (10–19)
- [10_measurement-method-and-limitations.md](10_measurement-method-and-limitations.md) — what each number means and when it is wrong

### Meta (20+)
- [20_env-vars.md](20_env-vars.md) — `SCITEX_NETQ_TOKEN`
