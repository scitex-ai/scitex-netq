# SciTeX NetQ (<code>scitex-netq</code>)

<p align="center">
  <a href="https://scitex.ai">
    <img src="docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="80">
  </a>
</p>

<p align="center"><b>Browser-to-browser network quality measurement over WebRTC DataChannels — latency, jitter, loss, throughput, automatic judgement and searchable storage.</b></p>

<p align="center">
  <a href="https://scitex-netq.readthedocs.io/">Full Documentation</a> · <code>uv pip install scitex-netq</code>
</p>

<!-- scitex-badges:start -->
<p align="center">
  <a href="https://pypi.org/project/scitex-netq/"><img src="https://img.shields.io/pypi/v/scitex-netq?label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/scitex-netq/"><img src="https://img.shields.io/pypi/pyversions/scitex-netq?label=python" alt="python"></a>
  <a href="https://scitex-netq.readthedocs.io/en/latest/"><img src="https://img.shields.io/readthedocs/scitex-netq?label=docs" alt="docs"></a>
</p>
<p align="center">
  <a href="https://github.com/scitex-ai/scitex-netq/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/scitex-ai/scitex-netq/ci.yml?branch=main&label=tests" alt="tests"></a>
  <a href="https://codecov.io/gh/scitex-ai/scitex-netq"><img src="https://img.shields.io/codecov/c/github/scitex-ai/scitex-netq/main?label=cov" alt="cov"></a>
</p>
<!-- scitex-badges:end -->

---

## Problem and Solution

| # | Problem | Solution |
|---|---------|----------|
| 1 | **Measuring a path between two devices needs software on both** — iperf, ping and friends must be installed and reachable. | **Two browser tabs** — the peers open a web page and connect to each other directly (WebRTC); nothing is installed on the measuring devices. |
| 2 | **Client-side numbers are hard to trust and compare** — each device computes and judges on its own. | **Server-side metrics and judgement** — browsers send raw probe samples; the server computes latency, jitter, loss and throughput and judges each window. |
| 3 | **Pass/fail criteria differ per deployment** and end up hard-coded. | **Pluggable `Profile`** — thresholds, attribute labels and STUN servers in one object, versioned with every stored result. |
| 4 | **Results vanish with the browser tab.** | **SQLite storage** searchable by session, user, site, device, condition, level and time. |

## Quick Start

```bash
scitex-netq start-server --port 8765 --db netq.sqlite3
```

Open <http://127.0.0.1:8765/measure?session=demo> in **two** browser tabs. The
first tab becomes the offerer, the second the answerer; both show the level and
the four metrics, updated every 5 s. Then:

```bash
scitex-netq list-measurements --db netq.sqlite3      # or open http://127.0.0.1:8765/
```

`examples/01_two_local_peers.sh` does the same in one script
(`--smoke` runs it without a browser).

For peers on other machines, bind to a reachable address, set a token, and
serve it over HTTPS (browsers require a secure context for WebRTC on
non-localhost origins):

```bash
SCITEX_NETQ_TOKEN=change-me scitex-netq start-server --host 0.0.0.0
# https://your-host/measure?session=s1&user=alice&site=office&device=laptop&condition=wifi
```

## Installation

```bash
uv pip install scitex-netq

# Local development
uv pip install -e "~/proj/scitex-netq[dev]"
```

Python 3.10+. Runtime dependencies: FastAPI, uvicorn, click, and scitex-dev
(shared CLI helpers: `skills`, shell completion). Browsers: any
with WebRTC DataChannels (current Chrome, Edge, Firefox, Safari).

## How it works

| Metric | Definition |
| :--- | :--- |
| Latency | Median round-trip time of the window, divided by 2 (one-way estimate; no clock synchronisation between peers). RTT mean / p50 / p95 are stored too. |
| Jitter | RFC 3550 interarrival-jitter estimator (`J += (|D| - J) / 16`) applied to the RTT series, time-averaged over the window. |
| Loss | Share of probes whose echo did not return within 2 s. This is **round-trip** loss: a probe lost in either direction counts once. |
| Throughput | Bytes received during a 1 s burst on a reliable DataChannel, measured at the receiver. |

<sub><b>Table 1.</b> What each stored metric means.</sub>

- **Probes.** The offerer sends a sequenced probe every 20 ms on a DataChannel
  configured `ordered: false, maxRetransmits: 0` (UDP-like). The answerer echoes
  each probe. RTT is measured on the sender's clock only.
- **Windows.** Every 5 s the offerer posts the raw samples to the server. The
  server — not the browser — computes the metrics, judges and stores them, and
  pushes the result to both peers.
- **Route.** Each window records the selected ICE candidate pair
  (`host` / `srflx` / `prflx` / `relay`, protocol, addresses), so relayed and
  direct paths stay distinguishable in the data.
- **Sessions.** A session holds exactly two peers. Any number of sessions run
  side by side and do not share state.

Page parameters (query string of `/measure`): `window` (s, default 5),
`interval` (ms, default 20), `burst_ms` (default 1000), `burst_every`
(windows between bursts, default 1; `0` disables throughput), `duration`
(s, default 0 = until closed).

More detail: [docs/sphinx/measurement-method.md](docs/sphinx/measurement-method.md).

### Profiles — your thresholds and labels

Everything deployment-specific lives in one `Profile` object:

```python
# my_site/netq_profile.py
from scitex_netq import Judge, Level, Profile

PROFILE = Profile(
    name="my-site",
    judge=Judge(
        version="2026-01",          # stored with every judged window
        fallback="NG",              # returned when no level qualifies
        levels=[                    # best first; a level needs ALL its bounds
            Level("good", max_latency_ms=50, max_jitter_ms=10, max_loss_rate=0.005, min_throughput_mbps=10),
            Level("usable", max_latency_ms=150, max_jitter_ms=30, max_loss_rate=0.02),
        ],
    ),
    attr_labels={"user": "Operator", "site": "Location", "device": "Terminal", "condition": "Link"},
    stun_urls=("stun:stun.example.org:3478",),
)
```

```bash
scitex-netq start-server --profile my_site.netq_profile:PROFILE
scitex-netq show-profile  --profile my_site.netq_profile:PROFILE
```

The built-in default profile has three levels (A / B / C, fallback NG) with
**illustrative thresholds that are not derived from any standard** — replace
them before drawing conclusions from the level. A metric that was not measured
in a window (for example throughput when no burst ran) is not judged.

## 4 Interfaces

1. **Python**

   ```python
   from scitex_netq import create_app, summarize_window, Judge, Level, Profile, Store

   app = create_app("netq.sqlite3", token="change-me")          # an ASGI (FastAPI) app
   m = summarize_window([(20.0, 0)] * 95 + [(-1, 0)] * 5)        # (rtt_ms, during_burst); rtt<0 = lost
   rows = Store("netq.sqlite3").search(site="office", level="NG")
   ```

2. **CLI** (`scitex-netq -h`)

   | Command | Purpose |
   | :--- | :--- |
   | `start-server` | Run the management server (`--host --port --db --profile --token --trust-proxy --dry-run`) |
   | `list-measurements` | Search stored windows by `--session --user --site --device --condition --level --since --until`; `--json` |
   | `show-profile` | Print thresholds, labels and STUN servers of a profile; `--json` |
   | `list-python-apis` | List the public Python API (`-v`, `-vv`, `--json`) |
   | `skills list` / `skills get NAME` / `skills install` | Bundled agent-facing documentation |
   | `mcp list-tools` | Reports that no MCP tools are shipped |
   | `install-shell-completion` / `print-shell-completion` | TAB completion |

3. **HTTP** (token via `?token=` or the login cookie)

   | Route | Purpose |
   | :--- | :--- |
   | `GET /`, `GET /measure`, `GET/POST /login` | Management page, measurement page, login |
   | `WS /ws/{session}` | Signaling; relays SDP / ICE between the two peers |
   | `POST /api/report` | One window of raw samples → judged, stored row |
   | `GET /api/measurements` | Attribute / time-range search |
   | `GET /api/sessions`, `GET /api/config`, `GET /healthz` | Live sessions and peer IPs, profile, liveness |

4. **Skills**: packaged under `src/scitex_netq/_skills/scitex-netq/`.

No MCP server is shipped.

## Limitations

Read these before relying on a number.

- **Throughput bursts disturb the latency probes.** All DataChannels of a
  connection share one SCTP association, so probes queue behind burst data.
  Probes in flight during a burst are excluded from latency, jitter and loss
  (their count is kept in `probes_burst` / `probes_burst_lost`), but on a lossy
  path the send queue stays long after the burst ends. With 25 ms ± 5 ms delay
  and 2 % loss per direction, jitter read 15.3–16.8 ms with bursts against
  7.9–8.2 ms without (expected 8.0 ms) — about twice the true value. **Separate
  the two in time:** run latency sessions with `burst_every=0` and measure
  throughput in a separate session or phase. A second peer connection for
  throughput is not implemented.
- **iOS Safari suspends the page in the background.** When the user switches
  apps or locks the screen, the peer connection drops and measurement stops.
  **Automatic reconnection is not implemented**; the page must be reloaded.
  Keep the page in the foreground with the screen on.
- **Throughput is what a reliable, congestion-controlled channel achieves**
  (SCTP over DTLS), not link capacity. Under 2 % loss per direction it fell to
  about 1.1 Mbps on a path with far more capacity. A 20 Mbit/s rate limit read
  17.5 Mbps.
- **Latency is RTT / 2**, which assumes a symmetric path. True one-way delay
  needs synchronised clocks and is not measured. Loss is round-trip, not
  per-direction.
- **No TURN server is included.** If neither peer can reach the other directly
  (for example symmetric NAT on both sides, IPv4 only), ICE fails and nothing
  is measured. You can add STUN URLs through `Profile.stun_urls`, but TURN
  credentials are not supported yet. The default profile uses a public STUN
  server (`stun.l.google.com`), which learns the peers' public addresses.
- **Authentication is a single shared token**, also accepted in the URL (where
  it can end up in logs and browser history). There are no user accounts, no
  rate limiting and no TLS — put a reverse proxy in front for anything beyond a
  trusted network. Peer IPs are taken from the socket; `--trust-proxy` reads
  `X-Forwarded-For`, which is only safe behind a proxy you control.
- **Timers are throttled in background tabs** of desktop browsers too, which
  shows up as loss or jitter. Keep both tabs visible.
- **Tested** by unit and server tests without a browser (see `tests/`), by
  Chromium pairs on one host with `tc netem` impairment (2026-12-04, harness
  not yet in this repository), and by hand on iOS Safari. Firefox and Android
  are untested. SQLite storage has no retention or export.

## Environment Variables

| Variable | Purpose |
|---|---|
| `SCITEX_NETQ_TOKEN` | Shared access token for `scitex-netq start-server` when `--token` is not given. Unset and no `--token` = no authentication. |

<sub><b>Table 2.</b> Environment variables read by the CLI. The library (`create_app`) reads none.</sub>

## Development

```bash
uv pip install -e ".[dev]"
ruff check src tests
python -m pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), and
[CLA.md](CLA.md).

## Part of SciTeX

`scitex-netq` is part of [**SciTeX**](https://scitex.ai).

The SciTeX system follows the Four Freedoms for Scientific Research below, inspired by [the Free Software Definition](https://www.gnu.org/philosophy/free-sw.en.html):

>Four Freedoms for Scientific Research
>
>0. The freedom to **run** your research anywhere — your machine, your terms.
>1. The freedom to **study** how every step works — from raw data to final manuscript.
>2. The freedom to **redistribute** your workflows, not just your papers.
>3. The freedom to **modify** any module and share improvements with the community.
>
>AGPL-3.0 — because we believe research infrastructure deserves the same freedoms as the software it runs on.

---

<p align="center">
  <a href="https://scitex.ai" target="_blank"><img src="docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="40"/></a>
</p>
