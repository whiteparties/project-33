urllib3 2.0+ Retry Configuration
=================================

Using allowed_methods instead of method_whitelist
-------------------------------------------------

``method_whitelist`` was removed in urllib3 2.0.0. Use ``allowed_methods`` instead:

.. code-block:: python

    from urllib3.util.retry import Retry
    retry = Retry(total=3, allowed_methods=["GET", "POST"])
