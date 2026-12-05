---
description: |
  [TOPIC] Installation
  [DETAILS] `pip install scitex-netq`; verify with `scitex-netq --version`.
tags: [scitex-netq-installation]
---

# Installation

```bash
pip install scitex-netq
scitex-netq --version
python -c "import scitex_netq; print(scitex_netq.__version__)"
```

Requirements: Python ≥ 3.10; FastAPI, uvicorn, click and scitex-dev are
installed as dependencies. The measuring devices need only a browser with WebRTC
DataChannels. Browsers require HTTPS for WebRTC on any origin other than
`localhost`.
