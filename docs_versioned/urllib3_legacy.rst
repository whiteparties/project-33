urllib3 1.x Retry Configuration
================================

Filtering HTTP methods on Retry
-------------------------------

In urllib3 1.26 and earlier (used under requests HTTPAdapter), pass ``method_whitelist`` to ``Retry``:

.. code-block:: python

    from urllib3.util.retry import Retry
    retry = Retry(total=3, method_whitelist=["GET", "POST"])
