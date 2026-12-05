---
description: |
  [TOPIC] Measurement method and limitations
  [DETAILS] What latency, jitter, loss and throughput mean in scitex-netq, and the conditions under which they are wrong — bursts sharing the connection with probes, iOS Safari background suspension, no auto-reconnect, no TURN.
tags: [scitex-netq-measurement-method-and-limitations]
---

# Measurement method and limitations

## Definitions

| Metric | Definition |
|---|---|
| Latency | Median RTT of the window / 2 (assumes a symmetric path; no clock sync) |
| Jitter | RFC 3550 estimator on the RTT series, time-averaged over the window |
| Loss | Share of probes with no echo within 2 s — round-trip, not per direction |
| Throughput | Bytes received in a 1 s burst on a reliable DataChannel |

Probes: every 20 ms, DataChannel `ordered: false, maxRetransmits: 0`, echoed
by the peer, timed on the sender's clock. Windows: 5 s. Each window stores the
selected ICE candidate-pair type (`host` / `srflx` / `prflx` / `relay`).

## Limitations to state whenever you report a result

1. **Throughput bursts and latency probes share one connection.** On a lossy
   path the burst roughly doubles the jitter reading (measured: 15.3–16.8 ms
   against a true 8.0 ms at 2 % loss per direction). Separate them in time:
   `burst_every=0` for latency / jitter / loss; a separate session for
   throughput.
2. **iOS Safari suspends the page in the background**; the peer connection
   drops. Auto-reconnect is not implemented — reload the page.
3. Throughput is what a congestion-controlled reliable channel achieves, not
   link capacity.
4. No TURN: if no direct path exists, ICE fails and nothing is measured.
5. The default profile's thresholds are illustrative, not from a standard.
6. Single shared token, no TLS, no user accounts.

Full text: `docs/sphinx/measurement-method.md` and the README "Limitations" section
in the repository.
