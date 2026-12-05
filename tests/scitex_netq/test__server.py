"""Tests for scitex_netq._server (HTTP API and WebSocket signaling, no browser)."""

import pytest
from fastapi.testclient import TestClient

from scitex_netq import Judge, Level, Profile, create_app

REPORT = {
    "session": "s9",
    "attrs": {"user": "u1", "site": "lab"},
    "samples": [[30.0, 0]] * 100,
    "throughput": {"bytes": 2_500_000, "ms": 1000},
}
STRICT = Profile(
    name="strict",
    judge=Judge(version="strict-1", levels=[Level("ok", max_latency_ms=5)]),
)


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "db.sqlite3"), token="t0k"))


@pytest.fixture
def open_client(tmp_path):
    return TestClient(create_app(str(tmp_path / "db.sqlite3")))


def test_healthz_needs_no_token(client):
    # Arrange
    url = "/healthz"
    # Act
    r = client.get(url)
    # Assert
    assert r.json() == {"ok": True}


def test_report_endpoint_without_token_is_rejected(client):
    # Arrange
    body = dict(REPORT)
    # Act
    r = client.post("/api/report", json=body)
    # Assert
    assert r.status_code == 401


def test_report_endpoint_without_session_is_rejected(client):
    # Arrange
    body = {k: v for k, v in REPORT.items() if k != "session"}
    # Act
    r = client.post("/api/report?token=t0k", json=body)
    # Assert
    assert r.status_code == 400


def test_report_endpoint_judges_and_is_searchable(client):
    # Arrange
    client.post("/api/report?token=t0k", json=REPORT)
    # Act
    rows = client.get("/api/measurements?token=t0k&user=u1").json()
    # Assert
    assert [(r["session"], r["level"], r["latency_ms"]) for r in rows] == [
        ("s9", "A", 15.0)
    ]


def test_report_is_judged_by_the_injected_profile(tmp_path):
    # Arrange
    c = TestClient(create_app(str(tmp_path / "db.sqlite3"), profile=STRICT))
    # Act
    row = c.post("/api/report", json=REPORT).json()
    # Assert
    assert (row["level"], row["judge_version"]) == ("NG", "strict-1")


def test_login_with_correct_token_sets_cookie(client):
    # Arrange
    form = {"token": "t0k"}
    # Act
    r = client.post("/login", data=form, follow_redirects=False)
    # Assert
    assert "netq_token=t0k" in r.headers.get("set-cookie", "")


def test_login_with_wrong_token_redirects_back_to_login(client):
    # Arrange
    form = {"token": "wrong"}
    # Act
    r = client.post("/login", data=form, follow_redirects=False)
    # Assert
    assert r.headers["location"] == "/login?fail=1"


def test_static_route_does_not_serve_files_outside_static_dir(open_client):
    # Arrange
    url = "/static/..%2F_server.py"
    # Act
    r = open_client.get(url)
    # Assert
    assert r.status_code == 404


def test_config_exposes_profile_attribute_labels(open_client):
    # Arrange
    expected = {"user", "site", "device", "condition"}
    # Act
    cfg = open_client.get("/api/config").json()
    # Assert
    assert set(cfg["attr_labels"]) == expected


def test_first_peer_in_a_session_becomes_offerer(open_client):
    # Arrange
    url = "/ws/room1?user=alice"
    # Act
    with open_client.websocket_connect(url) as ws:
        msg = ws.receive_json()
    # Assert
    assert (msg["type"], msg["role"]) == ("role", "offerer")


def test_second_peer_triggers_start_for_the_offerer(open_client):
    # Arrange
    with open_client.websocket_connect("/ws/room2") as a:
        a.receive_json()  # role
        # Act
        with open_client.websocket_connect("/ws/room2") as b:
            b.receive_json()  # role
            kinds = [a.receive_json()["type"], a.receive_json()["type"]]
    # Assert
    assert kinds == ["peer", "start"]


def test_signaling_message_is_relayed_to_the_other_peer(open_client):
    # Arrange
    with open_client.websocket_connect("/ws/room3") as a:
        with open_client.websocket_connect("/ws/room3") as b:
            b.receive_json()  # role
            b.receive_json()  # peer
            # Act
            a.send_text('{"type": "offer", "sdp": "x"}')
            got = b.receive_json()
    # Assert
    assert got == {"type": "offer", "sdp": "x"}


def test_third_peer_is_told_the_session_is_full(open_client):
    # Arrange
    with open_client.websocket_connect("/ws/room4"):
        with open_client.websocket_connect("/ws/room4"):
            # Act
            with open_client.websocket_connect("/ws/room4") as c:
                msg = c.receive_json()
    # Assert
    assert msg["type"] == "error"


def test_websocket_without_token_is_closed(client):
    # Arrange
    from starlette.websockets import WebSocketDisconnect

    code = None
    # Act
    try:
        with client.websocket_connect("/ws/room5"):
            pass
    except WebSocketDisconnect as e:
        code = e.code
    # Assert
    assert code == 4401


def test_forwarded_header_is_ignored_unless_proxy_is_trusted(open_client):
    # Arrange
    headers = {"x-forwarded-for": "203.0.113.9"}
    # Act
    with open_client.websocket_connect("/ws/room6", headers=headers) as ws:
        ip = ws.receive_json()["ip"]
    # Assert
    assert ip != "203.0.113.9"


def test_forwarded_header_is_used_when_proxy_is_trusted(tmp_path):
    # Arrange
    c = TestClient(create_app(str(tmp_path / "db.sqlite3"), trust_proxy=True))
    headers = {"x-forwarded-for": "203.0.113.9, 10.0.0.1"}
    # Act
    with c.websocket_connect("/ws/room7", headers=headers) as ws:
        ip = ws.receive_json()["ip"]
    # Assert
    assert ip == "203.0.113.9"
