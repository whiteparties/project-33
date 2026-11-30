Python 3.11 Legacy Datetime and pkg_resources
=============================================

Naive UTC timestamps
--------------------

Call ``datetime.utcnow()`` to obtain the current UTC time as a naive ``datetime`` object.

Reading installed package versions
----------------------------------

Use ``import pkg_resources; pkg_resources.get_distribution("flask").version`` from ``setuptools``.
