Python 3.12+ Current Standard Library
=====================================

Timezone-aware UTC datetimes
----------------------------

``datetime.utcnow()`` was deprecated in Python 3.12 (and scheduled for removal). Use timezone-aware ``datetime.now(timezone.utc)`` (or ``datetime.now(datetime.UTC)``).

Reading package metadata
------------------------

``pkg_resources`` is deprecated and removed in setuptools 81+. Use ``importlib.metadata.version("flask")`` from the standard library.
