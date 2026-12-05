# SciTeX NetQ (<code>scitex-netq</code>)

<p align="center"><b>Browser-to-browser network quality measurement over WebRTC DataChannels — latency, jitter, loss, throughput, automatic judgement and searchable storage.</b></p>

<p align="center">
  <a href="https://www.gnu.org/licenses/agpl-3.0"><img src="https://img.shields.io/badge/license-AGPL_v3-blue.svg" alt="License: AGPL v3"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/status-alpha-orange.svg" alt="Status: alpha">
</p>

Two people open a web page. Their browsers connect to each other directly
(peer-to-peer) and keep measuring the path between them. A small server only
introduces the two browsers, receives the raw samples, computes the metrics,
judges each window against thresholds you choose, and stores the result.
Nothing is installed on the measuring devices.

Part of the [SciTeX](https://scitex.ai) ecosystem. Not on PyPI yet.

## Install

```bash
pip install "git+https://github.com/scitex-ai/scitex-netq"
```

Python 3.10+. Runtime dependencies: FastAPI, uvicorn, click. Browsers: any
with WebRTC DataChannels (current Chrome, Edge, Firefox, Safari).

## Quick start — two local browser peers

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

## How it measures

| Metric | Definition |
| :--- | :--- |
| Latency | Median round-trip time of the window, divided by 2 (one-way estimate; no clock synchronisation between peers). RTT mean / p50 / p95 are stored too. |
| Jitter | RFC 3550 interarrival-jitter estimator (`J += (|D| - J) / 16`) applied to the RTT series, time-averaged over the window. |
| Loss | Share of probes whose echo did not return within 2 s. This is **round-trip** loss: a probe lost in either direction counts once. |
| Throughput | Bytes received during a 1 s burst on a reliable DataChannel, measured at the receiver. |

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

More detail: [docs/measurement-method.md](docs/measurement-method.md).

## Profiles — your thresholds and labels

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

## Interfaces

**CLI** (`scitex-netq -h`)

| Command | Purpose |
| :--- | :--- |
| `start-server` | Run the management server (`--host --port --db --profile --token --trust-proxy --dry-run`) |
| `list-measurements` | Search stored windows by `--session --user --site --device --condition --level --since --until`; `--json` |
| `show-profile` | Print thresholds, labels and STUN servers of a profile; `--json` |
| `list-python-apis` | List the public Python API (`-v`, `-vv`, `--json`) |
| `skills list` / `skills get NAME` | Bundled agent-facing documentation |

**Python**

```python
from scitex_netq import create_app, summarize_window, Judge, Level, Profile, Store

app = create_app("netq.sqlite3", token="change-me")          # an ASGI (FastAPI) app
m = summarize_window([(20.0, 0)] * 95 + [(-1, 0)] * 5)        # (rtt_ms, during_burst); rtt<0 = lost
rows = Store("netq.sqlite3").search(site="office", level="NG")
```

**HTTP** (token via `?token=` or the login cookie)

| Route | Purpose |
| :--- | :--- |
| `GET /`, `GET /measure`, `GET/POST /login` | Management page, measurement page, login |
| `WS /ws/{session}` | Signaling; relays SDP / ICE between the two peers |
| `POST /api/report` | One window of raw samples → judged, stored row |
| `GET /api/measurements` | Attribute / time-range search |
| `GET /api/sessions`, `GET /api/config`, `GET /healthz` | Live sessions and peer IPs, profile, liveness |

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
  is measured. You can add TURN/STUN URLs through `Profile.stun_urls`, but TURN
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

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
```

## License

[AGPL-3.0-only](LICENSE). Copyright (C) 2026 Yusuke Watanabe / SciTeX Inc.
Contributions require the [SciTeX CLA](CLA.md).

---

**日本語概要** — 2 台の端末のブラウザ同士を WebRTC で直接つなぎ、遅延・ジッタ・
パケットロス率・スループットを継続測定するソフトウェアです。管理サーバが接続の仲介、
指標の計算、しきい値による自動判定、SQLite への蓄積と属性検索を行います。判定基準と
属性の表示名は `Profile` で差し替えられます。既知の制約は上の「Limitations」を参照
してください（スループット測定と遅延測定は時間を分けること、iOS Safari はバックグラウンドで
接続が切れ自動再接続は未実装であること、など）。
