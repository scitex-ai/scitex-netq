# Measurement method

This page states exactly what `scitex-netq` measures, so that a reader can
decide whether a number means what they need it to mean.

## Topology

```
 browser A (offerer) ──── WebRTC DataChannels (DTLS/SCTP over UDP) ──── browser B (answerer)
        │                                                                     │
        └──────────── HTTPS + WebSocket ── management server ─────────────────┘
                     (signaling, raw-sample intake, judgement, SQLite)
```

The measured path is the direct path between the two browsers (or the relayed
path, if ICE selected a relay candidate). The server is not on the measured
path; it only exchanges SDP offers/answers and ICE candidates between the two
peers of a session, and receives the samples afterwards.

The first peer to join a session is the **offerer**: it creates the
connection, sends probes, runs throughput bursts and reports. The second peer
is the **answerer**: it echoes probes and counts burst bytes.

## Channels

| Channel | Options | Use |
| :--- | :--- | :--- |
| `probe` | `ordered: false`, `maxRetransmits: 0` | Latency / jitter / loss probes. A lost probe stays lost; a late probe does not block later ones. |
| `bulk` | `ordered: true` (reliable) | Throughput burst. |

Both channels belong to one peer connection and therefore share one SCTP
association and one congestion controller. This is the cause of the main
limitation (see below).

## Probes and RTT

Every `interval` ms (default 20) the offerer sends `"<seq>,<send time>"`. The
answerer sends the same payload straight back. On receipt the offerer computes
`rtt = now − send time` using its own monotonic clock (`performance.now()`), so
the two devices' clocks never need to agree.

A probe is **lost** if its echo has not arrived within the grace period (2 s)
or arrives later than that. Loss is therefore **round-trip** loss: with
independent loss probability `p` in each direction the expected value is
`1 − (1 − p)²` (for `p` = 2 %, 3.96 %).

## Windows

Every `window` seconds (default 5) the offerer posts the samples that are older
than the grace period to `POST /api/report` as `[rtt_ms, during_burst]` pairs
(`rtt_ms = −1` for a lost probe). The server computes, per window:

| Field | Computation |
| :--- | :--- |
| `probes_sent`, `probes_recv`, `loss_rate` | Over probes **not** flagged `during_burst`. |
| `rtt_ms_mean`, `rtt_ms_p50`, `rtt_ms_p95` | Over received, non-burst probes. Percentiles by linear interpolation. |
| `latency_ms` | `rtt_ms_p50 / 2`. |
| `jitter_ms` | RFC 3550 §6.4.1 estimator `J ← J + (|D| − J)/16` with `D` the difference of consecutive RTTs (sequence order, lost probes skipped), seeded with the mean `|D|` of the first 16 differences, then time-averaged over the window. For independent Gaussian delay with standard deviation σ per probe the expected value is `2σ/√π` ≈ 1.13 σ. |
| `probes_burst`, `probes_burst_lost` | Probes flagged `during_burst` — reported, not used above. |
| `throughput_mbps` | `bytes × 8 / duration` of the burst, both measured by the receiver between the first and last chunk. `null` if no burst completed in the window. |

Note that RFC 3550 defines jitter on one-way transit-time differences of RTP
packets. Here the same estimator is applied to round-trip times, so the value
contains the delay variation of both directions.

If every probe of a window was flagged `during_burst`, the flagged probes are
used rather than reporting nothing.

## Throughput burst

Every `burst_every` windows (default 1) the offerer sends 16 KiB chunks on the
reliable channel for `burst_ms` (default 1000), keeping at most 256 KiB
buffered. The answerer counts the bytes and the time between the first and
last chunk and replies. The burst is considered finished when that reply
arrives (plus 300 ms), not when the sender stops writing; probes whose flight
overlaps that interval are flagged `during_burst`.

## Judgement

`Judge.judge(metrics)` walks the profile's levels best-first and returns the
first level all of whose bounds hold, plus a reason string that lists which
bounds of the better levels failed. Bounds set to `None` and metrics that are
`None` in the window are skipped. If no level qualifies, the fallback name is
returned. The judge's `version` string is stored in every row.

## Validation performed so far

Measured with the prototype of this code on 2026-12-04: three simultaneous
Chromium pairs on one Linux host, impairment injected with `tc netem` on the
loopback interface (`delay 25ms 5ms distribution normal loss 2%`, applied to
each direction), 60 s per run. The harness is not yet part of this repository.

| Condition | Expected | Measured (three pairs) |
| :--- | :--- | :--- |
| RTT, no bursts | 50 ms | 50.3 / 50.5 / 50.6 ms |
| Jitter, no bursts | 7.98 ms | 8.2 / 7.9 / 8.1 ms |
| Loss, no bursts | 3.96 % | 4.21 / 4.17 / 3.52 % |
| Jitter, **with bursts** | 7.98 ms | 15.3–16.8 ms |
| RTT, with bursts | 50 ms | 54.3–55.2 ms |
| Throughput under that impairment | — | about 1.1 Mbps |
| Throughput, `rate 20mbit`, one pair | just under 20 Mbps | 17.5 Mbps |

## Known limitation: bursts and probes share the connection

Excluding flagged probes is enough on a clean path. On a lossy path the
reliable channel retransmits and its send queue outlives the burst, so probes
sent after the burst are still delayed and jitter roughly doubles (table
above). Until throughput runs on its own peer connection, measure the two
separately in time: use `burst_every=0` for latency / jitter / loss, and a
separate session or phase for throughput.
