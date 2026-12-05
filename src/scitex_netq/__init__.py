"""scitex-netq — browser-to-browser (WebRTC) network quality measurement.

Two browsers join a session on the management server, open a peer-to-peer
WebRTC DataChannel and continuously measure latency, jitter (RFC 3550
estimator), packet loss and throughput. The server computes the metrics from
the raw probe samples, judges each window against a pluggable threshold
profile, stores it in SQLite and makes it searchable by attribute.

Deployment specifics (attribute labels, judgement thresholds, STUN servers)
are injected through a :class:`Profile`; the package itself is neutral.
"""

from ._judge import Judge, Level
from ._metrics import rfc3550_jitter, summarize_window
from ._profile import DEFAULT_PROFILE, Profile, load_profile
from ._server import create_app
from ._store import Store

__all__ = [
    "DEFAULT_PROFILE",
    "Judge",
    "Level",
    "Profile",
    "Store",
    "create_app",
    "load_profile",
    "rfc3550_jitter",
    "summarize_window",
]
__version__ = "0.1.0"
