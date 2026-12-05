"""Tests for scitex_netq._profile (pluggable deployment profile)."""

import pytest

from scitex_netq import DEFAULT_PROFILE, Judge, Level, Profile, load_profile

CUSTOM = Profile(
    name="custom",
    judge=Judge(version="t1", levels=[Level("ok", max_latency_ms=80)]),
    attr_labels={"user": "Operator", "site": "Location"},
)
NOT_A_PROFILE = {"name": "dict"}


def test_empty_spec_loads_the_default_profile():
    # Arrange
    spec = ""
    # Act
    p = load_profile(spec)
    # Assert
    assert p is DEFAULT_PROFILE


def test_module_attr_spec_loads_that_profile():
    # Arrange
    spec = f"{__name__}:CUSTOM"
    # Act
    p = load_profile(spec)
    # Assert
    assert p.name == "custom"


def test_spec_without_colon_is_rejected():
    # Arrange
    spec = "no_colon_here"
    # Act / Assert
    with pytest.raises(ValueError, match="module:attr"):
        load_profile(spec)


def test_spec_pointing_at_non_profile_is_rejected():
    # Arrange
    spec = f"{__name__}:NOT_A_PROFILE"
    # Act / Assert
    with pytest.raises(TypeError, match="Profile"):
        load_profile(spec)


def test_unknown_attribute_key_is_rejected():
    # Arrange
    labels = {"operator": "Operator"}
    # Act / Assert
    with pytest.raises(ValueError, match="operator"):
        Profile(attr_labels=labels)


def test_default_profile_serialises_its_levels():
    # Arrange
    expected = ["A", "B", "C"]
    # Act
    names = [lv["name"] for lv in DEFAULT_PROFILE.to_dict()["levels"]]
    # Assert
    assert names == expected
