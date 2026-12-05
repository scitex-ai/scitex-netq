"""scitex-netq CLI (noun-verb). Thin wrappers over the Python API."""

from __future__ import annotations

import inspect
import json
import os
from pathlib import Path

import click

import scitex_netq
from scitex_netq._profile import load_profile
from scitex_netq._store import Store

ENV_TOKEN = "SCITEX_NETQ_TOKEN"
SKILLS_DIR = Path(scitex_netq.__file__).parent / "_skills" / "scitex-netq"


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(
    scitex_netq.__version__, "-V", "--version", prog_name="scitex-netq"
)
def cli():
    """Browser-to-browser (WebRTC) network quality measurement.

    \b
    Examples:
      scitex-netq start-server --db netq.sqlite3 --token s3cret
      scitex-netq list-measurements --db netq.sqlite3 --level NG
      scitex-netq show-profile --json
    """


@cli.command("start-server")
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", type=int, default=8765, show_default=True)
@click.option("--db", default="netq.sqlite3", show_default=True, help="SQLite file.")
@click.option("--profile", default="", help="module:attr of a scitex_netq.Profile.")
@click.option(
    "--token",
    default=None,
    help=f"Shared access token (default: ${ENV_TOKEN}; unset = no authentication).",
)
@click.option(
    "--trust-proxy",
    is_flag=True,
    help="Read client IPs from CF-Connecting-IP / X-Forwarded-For (reverse proxy only).",
)
@click.option("--dry-run", is_flag=True, help="Print the launch plan and exit.")
def start_server(host, port, db, profile, token, trust_proxy, dry_run):
    """Start the management server (signaling, judgement, storage, search).

    \b
    Example:
      scitex-netq start-server --port 8765 --db netq.sqlite3
      then open http://127.0.0.1:8765/measure?session=s1 in two browsers.
    """
    token = token or os.environ.get(ENV_TOKEN) or None
    prof = load_profile(profile)
    if dry_run:
        click.echo(
            json.dumps(
                {
                    "host": host,
                    "port": port,
                    "db": db,
                    "profile": prof.name,
                    "auth": bool(token),
                    "trust_proxy": trust_proxy,
                }
            )
        )
        return
    import uvicorn

    app = scitex_netq.create_app(db, token=token, profile=prof, trust_proxy=trust_proxy)
    uvicorn.run(
        app, host=host, port=port, log_level="warning", proxy_headers=trust_proxy
    )


@cli.command("list-measurements")
@click.option("--db", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--session", default="")
@click.option("--user", default="")
@click.option("--site", default="")
@click.option("--device", default="")
@click.option("--condition", default="")
@click.option("--level", default="")
@click.option("--since", type=float, default=None, help="Unix time, inclusive.")
@click.option("--until", type=float, default=None, help="Unix time, inclusive.")
@click.option("--limit", type=int, default=100, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def list_measurements(db, since, until, limit, as_json, **attrs):
    """List stored measurement windows, newest first, filtered by attribute.

    \b
    Example:
      scitex-netq list-measurements --db netq.sqlite3 --site lab --level A
    """
    store = Store(db)
    rows = store.search(since=since, until=until, limit=limit, **attrs)
    store.close()
    if as_json:
        click.echo(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    cols = ["id", "session", "user", "site", "device", "condition", "latency_ms",
            "jitter_ms", "loss_rate", "throughput_mbps", "ice_local_type", "level"]  # fmt: skip
    click.echo("\t".join(cols))
    for r in rows:
        click.echo(
            "\t".join(
                f"{r[c]:.3f}"
                if isinstance(r[c], float)
                else str(r[c] if r[c] is not None else "")
                for c in cols
            )
        )


@cli.command("show-profile")
@click.option("--profile", default="", help="module:attr (default: built-in profile).")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def show_profile(profile, as_json):
    """Show the thresholds, attribute labels and STUN servers of a profile.

    \b
    Example:
      scitex-netq show-profile
      scitex-netq show-profile --profile my_site.netq_profile:PROFILE --json
    """
    d = load_profile(profile).to_dict()
    if as_json:
        click.echo(json.dumps(d, ensure_ascii=False, indent=2))
        return
    click.echo(
        f"profile: {d['name']}  (judge {d['judge_version']}, fallback {d['fallback']})"
    )
    for lv in d["levels"]:
        click.echo(
            f"  {lv['name']}: latency<={lv['max_latency_ms']} ms, jitter<={lv['max_jitter_ms']} ms, "
            f"loss<={lv['max_loss_rate']}, throughput>={lv['min_throughput_mbps']} Mbps"
        )
    click.echo(f"attribute labels: {d['attr_labels']}")
    click.echo(f"stun: {', '.join(d['stun_urls']) or '(none)'}")


@cli.command("list-python-apis")
@click.option("-v", "--verbose", count=True, help="-v signatures, -vv + one-line doc.")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def list_python_apis(verbose, as_json):
    """List the public Python API (``scitex_netq.__all__``).

    \b
    Example:
      scitex-netq list-python-apis -vv
    """
    items = []
    for name in scitex_netq.__all__:
        obj = getattr(scitex_netq, name)
        sig, doc = "", ""
        if callable(obj):
            try:
                sig = str(inspect.signature(obj))
            except (TypeError, ValueError):
                sig = "(...)"
            doc = (inspect.getdoc(obj) or "").strip().split("\n")[0]
        items.append({"name": name, "signature": sig, "doc": doc})
    if as_json:
        click.echo(json.dumps(items, indent=2))
        return
    for it in items:
        click.echo(it["name"] + (it["signature"] if verbose >= 1 else ""))
        if verbose >= 2 and it["doc"]:
            click.echo(f"    {it['doc']}")


@cli.group("skills")
def skills():
    """Bundled agent-facing skill pages."""


@skills.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def skills_list(as_json):
    """List the bundled skill pages.

    \b
    Example:
      scitex-netq skills list
    """
    names = sorted(p.name for p in SKILLS_DIR.glob("*.md"))
    click.echo(json.dumps(names) if as_json else "\n".join(names))


@skills.command("get")
@click.argument("name")
def skills_get(name):
    """Print one skill page.

    \b
    Example:
      scitex-netq skills get SKILL.md
    """
    p = (SKILLS_DIR / name).resolve()
    if p.parent != SKILLS_DIR.resolve() or not p.is_file():
        raise click.ClickException(f"no such skill page: {name}")
    click.echo(p.read_text(encoding="utf-8"))
