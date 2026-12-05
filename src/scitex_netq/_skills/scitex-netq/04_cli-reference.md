---
description: |
  [TOPIC] CLI Reference
  [DETAILS] scitex-netq CLI subcommands — start-server, list-measurements, show-profile, list-python-apis, skills list/get.
tags: [scitex-netq-cli-reference]
---

# CLI Reference

```bash
scitex-netq --help
```

| Command | Purpose |
|---|---|
| `scitex-netq start-server [--host H] [--port P] [--db FILE] [--profile module:attr] [--token T] [--trust-proxy] [--dry-run]` | Run the management server |
| `scitex-netq list-measurements --db FILE [--session S] [--user U] [--site S] [--device D] [--condition C] [--level L] [--since T] [--until T] [--limit N] [--json]` | Search stored windows, newest first |
| `scitex-netq show-profile [--profile module:attr] [--json]` | Print thresholds, labels, STUN servers |
| `scitex-netq list-python-apis [-v\|-vv] [--json]` | List the public Python API |
| `scitex-netq skills list [--json]` / `skills get NAME` / `skills install` | Bundled skill pages (scitex-dev helper) |
| `scitex-netq install-shell-completion` / `print-shell-completion` | TAB completion (scitex-dev helper) |

| `scitex-netq mcp list-tools [--json]` | Reports that no MCP tools are shipped |
| `scitex-netq --help-recursive` / `scitex-netq --json` | Help for every command / command list as JSON |

`python -m scitex_netq ...` is equivalent. No MCP server is shipped and no
config file is read.
