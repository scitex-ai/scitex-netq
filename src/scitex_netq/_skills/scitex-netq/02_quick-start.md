---
description: |
  [TOPIC] Quick Start
  [DETAILS] Start the server, open the measurement page in two browser tabs, list the judged windows.
tags: [scitex-netq-quick-start]
---

# Quick Start

```bash
scitex-netq start-server --port 8765 --db netq.sqlite3
```

Open `http://127.0.0.1:8765/measure?session=demo` in two browser tabs. The
level and the four metrics update every 5 s on both tabs.

```bash
scitex-netq list-measurements --db netq.sqlite3
```

Attributes for later search go in the URL:
`/measure?session=s1&user=alice&site=office&device=laptop&condition=wifi`.

For latency / jitter / loss without throughput bursts add `&burst_every=0`
(recommended on lossy paths — see
[10_measurement-method-and-limitations.md](10_measurement-method-and-limitations.md)).
