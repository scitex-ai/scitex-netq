"""FastAPI management server: login, signaling (WebSocket), result intake,
judgement, storage and search. Profile-agnostic (see ``Profile``)."""

from __future__ import annotations

import asyncio
import json
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qs

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse

from ._metrics import summarize_window
from ._profile import DEFAULT_PROFILE, Profile
from ._store import Store

STATIC = Path(__file__).parent / "static"
COOKIE = "netq_token"


def _client_ip(scope_client, headers, trust_proxy: bool) -> str:
    if trust_proxy:  # only meaningful behind a reverse proxy you control
        for h in ("cf-connecting-ip", "x-forwarded-for"):
            v = headers.get(h)
            if v:
                return v.split(",")[0].strip()
    return scope_client[0] if scope_client else ""


def create_app(
    db_path: str = "netq.sqlite3",
    token: str | None = None,
    profile: Profile | None = None,
    trust_proxy: bool = False,
) -> FastAPI:
    """Build the management server.

    Parameters
    ----------
    db_path
        SQLite file (created if missing).
    token
        Shared access token. ``None`` disables authentication — only do that
        on a trusted network.
    profile
        Thresholds, attribute labels and STUN servers. Default: neutral
        :data:`scitex_netq.DEFAULT_PROFILE`.
    trust_proxy
        Take the client IP from ``CF-Connecting-IP`` / ``X-Forwarded-For``.
        These headers are client-controlled unless a reverse proxy you
        operate overwrites them, so this is off by default.
    """
    profile = profile or DEFAULT_PROFILE
    store = Store(db_path)
    app = FastAPI(title=f"scitex-netq ({profile.name})")
    app.state.store = store
    app.state.profile = profile
    rooms: dict[str, list] = {}  # session -> [ {ws, role, peer_id, attrs} ]
    lock = asyncio.Lock()

    def authed(cookies, query) -> bool:
        if not token:
            return True
        cand = query.get("token") or cookies.get(COOKIE) or ""
        return secrets.compare_digest(cand, token)

    def guard(req: Request):
        if not authed(req.cookies, req.query_params):
            raise HTTPException(401, "login required")

    def with_cookie(resp, req: Request):
        if token and req.query_params.get("token"):
            resp.set_cookie(COOKIE, token, httponly=True, samesite="lax")
        return resp

    @app.get("/login", response_class=HTMLResponse)
    def login_form():
        return (STATIC / "login.html").read_text(encoding="utf-8")

    @app.post("/login")
    async def login(req: Request):
        form = parse_qs((await req.body()).decode("utf-8", "replace"))
        given = (form.get("token") or [""])[0]
        if token and not secrets.compare_digest(given, token):
            return RedirectResponse("/login?fail=1", status_code=303)
        resp = RedirectResponse("/", status_code=303)
        if token:
            resp.set_cookie(COOKIE, token, httponly=True, samesite="lax")
        return resp

    @app.get("/")
    def index(req: Request):
        if not authed(req.cookies, req.query_params):
            return RedirectResponse("/login", status_code=303)
        return with_cookie(FileResponse(STATIC / "index.html"), req)

    @app.get("/measure")
    def measure(req: Request):
        if not authed(req.cookies, req.query_params):
            return RedirectResponse("/login", status_code=303)
        return with_cookie(FileResponse(STATIC / "measure.html"), req)

    @app.get("/static/{name}")
    def static(name: str):
        p = (STATIC / name).resolve()
        if p.parent != STATIC.resolve() or not p.is_file():
            raise HTTPException(404)
        return FileResponse(p)

    @app.get("/api/config")
    def config(req: Request):
        guard(req)
        return {
            "profile": profile.name,
            "attr_labels": profile.attr_labels,
            "stun_urls": list(profile.stun_urls),
            "judge_version": profile.judge.version,
        }

    @app.websocket("/ws/{session}")
    async def ws_endpoint(ws: WebSocket, session: str):
        if not authed(ws.cookies, ws.query_params):
            await ws.close(code=4401)
            return
        await ws.accept()
        attrs = {k: ws.query_params.get(k, "") for k in profile.attr_labels}
        async with lock:
            room = rooms.setdefault(session, [])
            if len(room) >= 2:
                await ws.send_json(
                    {"type": "error", "error": "session full (2 peers max)"}
                )
                await ws.close()
                return
            role = (
                "answerer" if any(p["role"] == "offerer" for p in room) else "offerer"
            )
            ip = _client_ip(ws.client, ws.headers, trust_proxy)
            pid = store.add_peer(
                session, role, ip, ws.headers.get("user-agent", ""), attrs
            )
            me = {"ws": ws, "role": role, "peer_id": pid, "attrs": attrs, "ip": ip}
            room.append(me)
            await ws.send_json(
                {
                    "type": "role",
                    "role": role,
                    "peer_id": pid,
                    "ip": ip,
                    "stun_urls": list(profile.stun_urls),
                }
            )
            if len(room) == 2:
                for p in room:
                    other = next(q for q in room if q is not p)
                    await p["ws"].send_json(
                        {"type": "peer", "ip": other["ip"], "attrs": other["attrs"]}
                    )
                off = next(p for p in room if p["role"] == "offerer")
                await off["ws"].send_json({"type": "start"})
        try:
            while True:
                msg = await ws.receive_text()
                for p in list(rooms.get(session, [])):
                    if p is not me:
                        await p["ws"].send_text(msg)
        except WebSocketDisconnect:
            pass
        finally:
            async with lock:
                room = rooms.get(session, [])
                if me in room:
                    room.remove(me)
                for p in room:
                    try:
                        await p["ws"].send_json({"type": "peer-left"})
                    except Exception:  # the other side is already gone
                        pass
                if not room:
                    rooms.pop(session, None)
            store.peer_left(pid)

    @app.post("/api/report")
    async def report(req: Request):
        guard(req)
        body = await req.json()
        if not isinstance(body, dict) or not body.get("session"):
            raise HTTPException(400, "session is required")
        tp = body.get("throughput") or {}
        m = summarize_window(body.get("samples", []), tp.get("bytes"), tp.get("ms"))
        level, reason = profile.judge.judge(m)
        attrs = body.get("attrs") or {}
        ice = body.get("ice") or {}
        row = {
            "session": str(body["session"]),
            "ts": time.time(),
            "window_start": body.get("window_start"),
            "window_end": body.get("window_end"),
            "user": attrs.get("user", ""),
            "site": attrs.get("site", ""),
            "device": attrs.get("device", ""),
            "condition": attrs.get("condition", ""),
            "attrs": json.dumps(attrs, ensure_ascii=False),
            **m,
            "ice_local_type": ice.get("local_type"),
            "ice_remote_type": ice.get("remote_type"),
            "ice_protocol": ice.get("protocol"),
            "ice_local_addr": ice.get("local_addr"),
            "ice_remote_addr": ice.get("remote_addr"),
            "level": level,
            "reason": reason,
            "judge_version": profile.judge.version,
        }
        row["id"] = store.add_measurement(row)
        for p in list(rooms.get(row["session"], [])):  # both peers see the judgement
            try:
                await p["ws"].send_json({"type": "result", "row": row})
            except Exception:  # peer dropped between report and broadcast
                pass
        return row

    @app.get("/api/measurements")
    def measurements(
        req: Request,
        session: str = "",
        user: str = "",
        site: str = "",
        device: str = "",
        condition: str = "",
        level: str = "",
        since: float | None = None,
        until: float | None = None,
        limit: int = 500,
    ):
        guard(req)
        return store.search(
            since=since,
            until=until,
            limit=limit,
            session=session,
            user=user,
            site=site,
            device=device,
            condition=condition,
            level=level,
        )

    @app.get("/api/sessions")
    def sessions(req: Request):
        guard(req)
        live = {
            s: [{"role": p["role"], "ip": p["ip"], "attrs": p["attrs"]} for p in r]
            for s, r in rooms.items()
        }
        return {"live": live, "counts": store.counts()}

    @app.get("/healthz")
    def healthz():
        return JSONResponse({"ok": True})

    return app
