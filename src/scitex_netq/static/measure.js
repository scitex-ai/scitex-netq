// scitex-netq measurement page: WebRTC DataChannel probes between two browsers.
// Probe channel: unordered, maxRetransmits=0 (UDP-like). Bulk channel: reliable,
// used for a short throughput burst per window. Raw samples go to the server,
// which computes metrics, judges and stores them.
(() => {
  const P = new URLSearchParams(location.search);
  const session = P.get("session") || "default";
  const ATTR_KEYS = ["user", "site", "device", "condition"];
  const attrs = Object.fromEntries(ATTR_KEYS.map((k) => [k, P.get(k) || ""]));
  const WINDOW_MS = +(P.get("window") || 5) * 1000;
  const INTERVAL_MS = +(P.get("interval") || 20);
  const GRACE_MS = 2000;
  const DURATION_S = +(P.get("duration") || 0); // 0 = run until closed
  const BURST_MS = +(P.get("burst_ms") || 1000);
  const BURST_EVERY = +(P.get("burst_every") || 1); // windows between bursts; 0 = none
  // Application-layer impairment (sender side) — for tests only.
  const IMP = { delay: +(P.get("imp_delay") || 0), jitter: +(P.get("imp_jitter") || 0), loss: +(P.get("imp_loss") || 0) };
  const token = P.get("token") || "";

  const $ = (id) => document.getElementById(id);
  const log = (s) => { $("log").textContent = `[${new Date().toISOString().slice(11, 19)}] ${s}\n` + $("log").textContent.slice(0, 4000); };
  const state = (window.__netq = { role: null, connected: false, reports: 0, last: null, done: false, error: null });
  $("sess").textContent = session;

  const qs = new URLSearchParams({ ...attrs, ...(token ? { token } : {}) }).toString();
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/${encodeURIComponent(session)}?${qs}`);
  const sig = (o) => ws.send(JSON.stringify(o));
  let pc, probe, bulk, iceServers = []; // replaced by the profile's STUN list in the "role" message

  function newPC() {
    pc = new RTCPeerConnection({ iceServers });
    pc.onicecandidate = (e) => e.candidate && sig({ type: "ice", candidate: e.candidate });
    pc.onconnectionstatechange = () => { log("pc: " + pc.connectionState); $("pcstate").textContent = pc.connectionState;
      if (pc.connectionState === "failed") state.error = "ICE failed (no route; TURN may be required)"; };
  }

  ws.onmessage = async (ev) => {
    const m = JSON.parse(ev.data);
    if (m.type === "role") {
      state.role = m.role; $("role").textContent = m.role; $("myip").textContent = m.ip;
      if (m.stun_urls && m.stun_urls.length) iceServers = [{ urls: m.stun_urls }];
      log("joined as " + m.role + " — waiting for peer");
    } else if (m.type === "error") { state.error = m.error; log("ERROR " + m.error); }
    else if (m.type === "peer") { $("peerip").textContent = m.ip + " " + JSON.stringify(m.attrs); }
    else if (m.type === "start") { await startOfferer(); }
    else if (m.type === "offer") {
      newPC(); pc.ondatachannel = (e) => setupAnswererChannel(e.channel);
      await pc.setRemoteDescription(m.sdp); await pc.setLocalDescription(await pc.createAnswer());
      sig({ type: "answer", sdp: pc.localDescription });
    } else if (m.type === "answer") { await pc.setRemoteDescription(m.sdp); }
    else if (m.type === "ice") { try { await pc.addIceCandidate(m.candidate); } catch (e) { log("ice err " + e); } }
    else if (m.type === "peer-left") { log("peer left — measurement stopped"); state.done = true; } // outages while both stay joined ARE recorded
    else if (m.type === "result" && state.role === "answerer") { state.reports++; state.last = m.row; show(m.row); }
  };

  // ---------------- answerer: echo probes, count bulk bytes ----------------
  function setupAnswererChannel(ch) {
    if (ch.label === "probe") {
      ch.onopen = () => { state.connected = true; log("probe channel open"); };
      ch.onmessage = (e) => { if (ch.readyState === "open") ch.send(e.data); };
    } else if (ch.label === "bulk") {
      let bytes = 0, t0 = null, t1 = null;
      ch.binaryType = "arraybuffer";
      ch.onmessage = (e) => {
        if (typeof e.data === "string") {
          const c = JSON.parse(e.data);
          if (c.t === "begin") { bytes = 0; t0 = null; t1 = null; }
          else if (c.t === "end") { ch.send(JSON.stringify({ t: "tput", bytes, ms: t0 && t1 > t0 ? t1 - t0 : 0 })); }
          return;
        }
        const now = performance.now(); if (t0 === null) t0 = now; else bytes += e.data.byteLength; t1 = now;
      };
    }
  }

  // ---------------- offerer: send probes, run bursts, report ----------------
  const sent = new Map(); // seq -> {t, b, rtt}
  const bursts = []; // [start, end] intervals; probes in flight during one are flagged
  let seq = 0, inBurst = false, lastTput = null, cut = 0, windowNo = 0, startedAt = 0;

  async function startOfferer() {
    newPC();
    probe = pc.createDataChannel("probe", { ordered: false, maxRetransmits: 0 });
    bulk = pc.createDataChannel("bulk", { ordered: true });
    bulk.binaryType = "arraybuffer";
    probe.onopen = () => { state.connected = true; log("probe channel open — measuring"); startedAt = performance.now(); cut = startedAt; tick(); setInterval(tick, INTERVAL_MS); setInterval(reportWindow, WINDOW_MS); };
    probe.onmessage = (e) => {
      const [s] = e.data.split(",", 1); const r = sent.get(+s);
      if (r && r.rtt === undefined) r.rtt = performance.now() - r.t;
    };
    bulk.onmessage = (e) => { if (typeof e.data === "string") { const c = JSON.parse(e.data); if (c.t === "tput") { lastTput = { bytes: c.bytes, ms: c.ms }; endBurst(); } } };
    await pc.setLocalDescription(await pc.createOffer());
    sig({ type: "offer", sdp: pc.localDescription });
  }

  function gauss() { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

  function tick() {
    if (state.done || probe.readyState !== "open") return;
    const s = seq++, t = performance.now();
    sent.set(s, { t });
    const msg = `${s},${t.toFixed(3)}`;
    if (IMP.loss && Math.random() < IMP.loss) return; // app-layer drop
    const d = IMP.delay + IMP.jitter * gauss();
    if (d > 0) setTimeout(() => probe.readyState === "open" && probe.send(msg), d); else probe.send(msg);
  }

  // One burst at a time. Probes share the SCTP association with the bulk
  // channel, so a burst is "over" only when the receiver has confirmed the
  // last byte (tput reply), not when send() returns.
  let curBurst = null;
  function endBurst() { if (curBurst) { curBurst[1] = performance.now() + 300; curBurst = null; } inBurst = false; }
  async function burst() {
    if (bulk.readyState !== "open" || inBurst) return;
    inBurst = true; const chunk = new ArrayBuffer(16384); const t0 = performance.now(), end = t0 + BURST_MS;
    curBurst = [t0, Infinity]; bursts.push(curBurst);
    bulk.send(JSON.stringify({ t: "begin" }));
    let i = 0;
    while (performance.now() < end) {
      if (bulk.bufferedAmount < 256 * 1024) { bulk.send(chunk); if (++i % 8 === 0) await new Promise((r) => setTimeout(r, 0)); }
      else await new Promise((r) => setTimeout(r, 2));
    }
    bulk.send(JSON.stringify({ t: "end" })); // ordered: arrives after all data
    setTimeout(endBurst, 15000); // safety net if the reply never comes
  }

  async function iceInfo() {
    const st = await pc.getStats(); let pair = null; const by = {};
    st.forEach((r) => { by[r.id] = r; });
    st.forEach((r) => { if (r.type === "transport" && r.selectedCandidatePairId) pair = by[r.selectedCandidatePairId]; });
    if (!pair) st.forEach((r) => { if (r.type === "candidate-pair" && r.nominated && r.state === "succeeded") pair = r; });
    if (!pair) return {};
    const l = by[pair.localCandidateId] || {}, rm = by[pair.remoteCandidateId] || {};
    return { local_type: l.candidateType, remote_type: rm.candidateType, protocol: l.protocol,
             local_addr: `${l.address || l.ip}:${l.port}`, remote_addr: `${rm.address || rm.ip}:${rm.port}` };
  }

  async function reportWindow() {
    if (state.done) return;
    windowNo++;
    const now = performance.now(), upto = now - GRACE_MS;
    const samples = [];
    for (const [s, r] of sent) {
      if (r.t >= upto) break;
      if (r.t >= cut) {
        const lost = r.rtt === undefined || r.rtt > GRACE_MS, tEnd = r.t + (lost ? 0 : r.rtt);
        const b = bursts.some(([a, z]) => tEnd >= a && r.t <= z);
        samples.push([lost ? -1 : +r.rtt.toFixed(3), b ? 1 : 0]);
      }
      sent.delete(s);
    }
    cut = upto;
    while (bursts.length && bursts[0][1] < upto - GRACE_MS) bursts.shift();
    const body = { session, attrs, samples, throughput: lastTput, ice: await iceInfo(),
                   window_start: (performance.timeOrigin + upto - WINDOW_MS) / 1000, window_end: (performance.timeOrigin + upto) / 1000 };
    lastTput = null;
    if (samples.length) {
      const res = await fetch("/api/report" + (token ? "?token=" + encodeURIComponent(token) : ""), {
        method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
      const row = await res.json(); state.reports++; state.last = row; show(row);
    }
    if (BURST_EVERY > 0 && windowNo % BURST_EVERY === 0) burst();
    if (DURATION_S && now - startedAt > DURATION_S * 1000) { state.done = true; log("done"); document.title = "DONE"; }
  }

  const f = (x, d = 1) => (x === null || x === undefined ? "–" : (+x).toFixed(d));
  function show(r) {
    $("level").textContent = r.level;
    $("lat").textContent = f(r.latency_ms); $("jit").textContent = f(r.jitter_ms);
    $("loss").textContent = f(r.loss_rate * 100, 2); $("tput").textContent = f(r.throughput_mbps);
    $("ice").textContent = `${r.ice_local_type || "?"} ⇄ ${r.ice_remote_type || "?"} (${r.ice_protocol || "?"})`;
    $("n").textContent = state.reports;
  }
})();
