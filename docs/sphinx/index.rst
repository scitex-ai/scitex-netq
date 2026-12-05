SciTeX NetQ
===========

``scitex-netq`` measures network quality between two browsers over WebRTC
DataChannels: latency, jitter, packet loss and throughput. A small management
server introduces the two peers, computes the metrics from raw probe samples,
judges each window against a pluggable threshold profile and stores the result
in SQLite, searchable by attribute. It is part of the
`SciTeX <https://scitex.ai>`_ ecosystem.

.. code-block:: bash

   pip install scitex-netq

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   installation
   quickstart
   measurement-method

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/scitex_netq


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
