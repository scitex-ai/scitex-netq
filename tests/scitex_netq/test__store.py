"""Tests for scitex_netq._store (SQLite storage and attribute search)."""

import pytest

from scitex_netq import Store


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "x.sqlite3"))
    for i, u in enumerate(("a", "b", "a")):
        s.add_measurement(
            {"session": "s1", "ts": float(i), "user": u, "site": "x", "level": "A"}
        )
    yield s
    s.close()


def test_store_search_filters_by_user_attribute(store):
    # Arrange
    user = "a"
    # Act
    rows = store.search(user=user)
    # Assert
    assert len(rows) == 2


def test_store_search_filters_by_time_range(store):
    # Arrange
    since = 1.0
    # Act
    rows = store.search(since=since)
    # Assert
    assert [r["ts"] for r in rows] == [2.0, 1.0]


def test_store_search_rejects_non_searchable_column(store):
    # Arrange
    bad = {"reason": "x"}
    # Act
    ctx = pytest.raises(ValueError, match="not searchable")
    # Assert
    with ctx:
        store.search(**bad)


def test_store_rejects_unknown_measurement_column(store):
    # Arrange
    row = {"session": "s1", "ts": 9.0, "no_such_column": 1}
    # Act
    ctx = pytest.raises(ValueError, match="no_such_column")
    # Assert
    with ctx:
        store.add_measurement(row)


def test_store_records_when_a_peer_leaves(store):
    # Arrange
    pid = store.add_peer("s1", "offerer", "127.0.0.1", "ua", {"user": "a"})
    # Act
    store.peer_left(pid)
    # Assert
    assert store.peers("s1")[0]["left_at"] is not None
