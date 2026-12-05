Installation
============

.. code-block:: bash

   pip install scitex-netq

   # Local development (editable)
   pip install -e "~/proj/scitex-netq[dev]"

Python 3.10 or later. Runtime dependencies are FastAPI, uvicorn and click.
The measuring devices need only a browser with WebRTC DataChannels. Browsers
require HTTPS for WebRTC on any origin other than ``localhost``.
