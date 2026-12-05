"""Deployment profile: everything a deployment may want to change.

A profile bundles the judgement thresholds, the display labels of the four
searchable attributes and the STUN servers handed to the browsers. Ship your
own as a module-level object and select it with ``module:attr``::

    # my_site/netq_profile.py
    from scitex_netq import Judge, Level, Profile

    PROFILE = Profile(
        name="my-site",
        judge=Judge(version="2026-01", levels=[Level("ok", max_latency_ms=80)]),
        attr_labels={"user": "Operator", "site": "Location",
                     "device": "Terminal", "condition": "Link"},
    )

    $ scitex-netq start-server --profile my_site.netq_profile:PROFILE
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, field

from ._judge import Judge, Level

#: Column names of the searchable attributes. Labels are profile-specific;
#: the keys are fixed because they are SQLite columns.
ATTR_KEYS = ("user", "site", "device", "condition")


def _default_judge() -> Judge:
    # Illustrative thresholds only — not derived from any standard or
    # requirement. Replace them through your own Profile.
    return Judge(
        version="default-0.1",
        fallback="NG",
        levels=[
            # name, max one-way latency ms, max jitter ms, max loss, min Mbps
            Level("A", 50, 10, 0.005, 10),
            Level("B", 100, 20, 0.01, 5),
            Level("C", 200, 50, 0.03, 1),
        ],
    )


@dataclass
class Profile:
    """Deployment-specific settings injected into the generic server."""

    name: str = "default"
    judge: Judge = field(default_factory=_default_judge)
    attr_labels: dict = field(default_factory=lambda: {k: k for k in ATTR_KEYS})
    stun_urls: tuple = ("stun:stun.l.google.com:19302",)

    def __post_init__(self) -> None:
        unknown = set(self.attr_labels) - set(ATTR_KEYS)
        if unknown:
            raise ValueError(
                f"unknown attribute keys {sorted(unknown)}; allowed: {ATTR_KEYS}"
            )

    def to_dict(self) -> dict:
        """JSON-serialisable description (used by ``show-profile``)."""
        return {
            "name": self.name,
            "judge_version": self.judge.version,
            "fallback": self.judge.fallback,
            "levels": [vars(lv) for lv in self.judge.levels],
            "attr_labels": dict(self.attr_labels),
            "stun_urls": list(self.stun_urls),
        }


DEFAULT_PROFILE = Profile()


def load_profile(spec: str | None) -> Profile:
    """Resolve ``"module:attr"`` to a :class:`Profile`; empty -> default."""
    if not spec:
        return DEFAULT_PROFILE
    if ":" not in spec:
        raise ValueError(f"profile must be 'module:attr', got {spec!r}")
    mod, attr = spec.split(":", 1)
    obj = getattr(importlib.import_module(mod), attr)
    if not isinstance(obj, Profile):
        raise TypeError(f"{spec} is {type(obj).__name__}, not a scitex_netq.Profile")
    return obj
