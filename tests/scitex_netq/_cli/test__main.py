"""Tests for scitex_netq._cli._main (click CLI, driven in-process)."""

import json

import pytest
from click.testing import CliRunner

from scitex_netq import Store
from scitex_netq._cli import main


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "cli.sqlite3")
    s = Store(path)
    for u, lv in (("a", "A"), ("b", "NG")):
        s.add_measurement({"session": "s1", "ts": 1.0, "user": u, "level": lv})
    s.close()
    return path


def test_show_profile_json_reports_default_profile_name():
    # Arrange
    args = ["show-profile", "--json"]
    # Act
    out = CliRunner().invoke(main, args).output
    # Assert
    assert json.loads(out)["name"] == "default"


def test_list_measurements_filters_by_level(db):
    # Arrange
    args = ["list-measurements", "--db", db, "--level", "NG", "--json"]
    # Act
    out = CliRunner().invoke(main, args).output
    # Assert
    assert [r["user"] for r in json.loads(out)] == ["b"]


def test_list_measurements_table_has_header_and_one_line_per_row(db):
    # Arrange
    args = ["list-measurements", "--db", db]
    # Act
    out = CliRunner().invoke(main, args).output
    # Assert
    assert len(out.strip().splitlines()) == 3


def test_start_server_dry_run_reports_auth_from_env_token():
    # Arrange
    runner = CliRunner(env={"SCITEX_NETQ_TOKEN": "x"})
    # Act
    out = runner.invoke(main, ["start-server", "--dry-run"]).output
    # Assert
    assert json.loads(out)["auth"] is True


def test_list_python_apis_names_create_app():
    # Arrange
    args = ["list-python-apis"]
    # Act
    out = CliRunner().invoke(main, args).output
    # Assert
    assert "create_app" in out.splitlines()


def test_skills_list_includes_the_index_page():
    # Arrange
    args = ["skills", "list", "--json"]
    # Act
    out = CliRunner().invoke(main, args).output
    # Assert
    assert "SKILL.md" in json.loads(out)


def test_skills_get_rejects_unknown_page():
    # Arrange
    args = ["skills", "get", "nope.md"]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert result.exit_code != 0
