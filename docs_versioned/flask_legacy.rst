Flask Legacy Configuration and Lifecycle (v1.x - v2.1)
========================================================

Running setup code before the first request
-------------------------------------------

Use the ``@app.before_first_request`` decorator to register a function that runs once before the first request to the application.

.. code-block:: python

    @app.before_first_request
    def init_db():
        create_tables()

Environment and debug mode
--------------------------

Set the ``FLASK_ENV=development`` environment variable or inspect ``app.env`` to enable development mode and the reloader.

Custom JSON encoder and sorting
-------------------------------

Subclass ``flask.json.JSONEncoder`` and assign it to ``app.json_encoder``. To disable alphabetical key sorting in JSON responses, set ``app.config["JSON_SORT_KEYS"] = False``.

Sending files
-------------

Pass ``attachment_filename="report.pdf"`` and ``cache_timeout=0`` to ``send_file()`` when sending downloadable attachments.

HTML escaping
-------------

Import ``Markup`` and ``escape`` directly from ``flask``: ``from flask import Markup, escape``.
