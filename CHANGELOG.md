# Changelog

All notable changes to `scitex-netq` are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

- Release: pushing a version tag `vX.Y.Z` on a commit already promoted to
  main now publishes to PyPI. The tag must be on main and match the package
  version, and the tests and build must pass before the trusted-publishing
  (OIDC, `pypi` environment) job runs. A separate manual dispatch is no
  longer required; a dispatch from main re-runs the release of an
  existing tag.

## [0.1.2] - 2026-12-09

### Fixed

- Use job-local runner scratch for the release container's temporary files and cap test workers on shared hosts.
- The 0.1.1 tag failed release qualification when runner storage filled. It did not reach PyPI.

## [0.1.1] - 2026-12-09

### Fixed

- Qualify the local runners' Apptainer binaries by host. Both known distro versions are verified before execution.
- The 0.1.0 tag failed release qualification and did not reach PyPI. This version uses a new tag.

## [0.1.0] - 2026-12-05

### Changed (before first release, to pass the ecosystem quality audit)
- CLI: root help opens with name and version and states that no config
  file is read; `--help-recursive` and `--json` on the root; `-y/--yes` on
  `start-server`; `mcp list-tools` (reports zero tools); `skills` group and
  shell-completion commands now come from `scitex-dev`, which is a new
  runtime dependency.
- `__version__` is read from the installed distribution metadata.
- Wheel target declares the in-wheel Sphinx bundle path.

### Added
- Management server (`create_app`, `scitex-netq start-server`): shared-token
  login, WebSocket signaling for two-peer sessions, live session list with
  peer IPs, result intake, judgement, SQLite storage and attribute search.
- Measurement page: WebRTC DataChannel probes (unordered, no retransmit) with
  echo-based RTT, plus a reliable-channel throughput burst; records the
  selected ICE candidate-pair type per window.
- Metrics: latency (RTT median / 2), jitter (RFC 3550 estimator on the RTT
  series), round-trip loss rate, throughput.
- Pluggable `Profile` (thresholds, attribute labels, STUN servers) with a
  neutral default; `scitex-netq show-profile`.
- `scitex-netq list-measurements`, `list-python-apis`, `skills list|get`.
- Example `examples/01_two_local_peers.sh`.
- Release plumbing matching the sibling SciTeX packages: tag-driven
  `pypi-publish-and-github-release-on-tag.yml` (PyPI trusted publishing,
  environment `pypi`), `sync-main-to-release-tag-on-push.yml`, canonical
  `ci.yml`, Sphinx / Read the Docs skeleton under `docs/sphinx/`.
