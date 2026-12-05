---
description: |
  [TOPIC] Installation
  [DETAILS] Install scitex-netq from GitHub (not on PyPI yet); verify with `scitex-netq --version`.
tags: [scitex-netq-installation]
---

# Installation

```bash
pip install "git+https://github.com/scitex-ai/scitex-netq"
scitex-netq --version
python -c "import scitex_netq; print(scitex_netq.__version__)"
```

Requirements: Python ≥ 3.10; FastAPI, uvicorn and click are installed as
dependencies. The measuring devices need only a browser with WebRTC
DataChannels. Browsers require HTTPS for WebRTC on any origin other than
`localhost`.
