Quick Start
===========

Two local browser peers
-----------------------

.. code-block:: bash

   scitex-netq start-server --port 8765 --db netq.sqlite3

Open ``http://127.0.0.1:8765/measure?session=demo`` in two browser tabs. Both
tabs show the level and the four metrics, updated every 5 s.

.. code-block:: bash

   scitex-netq list-measurements --db netq.sqlite3

Attributes for later search go in the URL::

   /measure?session=s1&user=alice&site=office&device=laptop&condition=wifi

Python
------

.. code-block:: python

   from scitex_netq import create_app, summarize_window, Store

   app = create_app("netq.sqlite3", token="change-me")   # ASGI (FastAPI) app
   summarize_window([(20.0, 0)] * 95 + [(-1, 0)] * 5)    # loss_rate 0.05
   Store("netq.sqlite3").search(site="office", level="NG")

Profiles
--------

Thresholds, attribute labels and STUN servers live in one ``Profile`` object,
selected with ``--profile module:attr``. The built-in default uses illustrative
thresholds that are not derived from any standard.

Limitations
-----------

Throughput bursts share the connection with the latency probes and inflate
jitter on lossy paths: measure them separately in time (``burst_every=0``).
iOS Safari suspends background pages and automatic reconnection is not
implemented. See :doc:`measurement-method` and the README.
