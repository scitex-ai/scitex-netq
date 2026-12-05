---
description: |
  [TOPIC] Environment Variables
  [DETAILS] SCITEX_NETQ_* variables read by scitex-netq; defaults and effects.
tags: [scitex-netq-env-vars]
---

# Environment Variables

| Name | Default | Purpose |
|---|---|---|
| `SCITEX_NETQ_TOKEN` | unset | Shared access token for `scitex-netq start-server` when `--token` is not given. Unset and no `--token` = no authentication. |

The library itself (`create_app`) reads no environment variables; pass
`token=` explicitly.
