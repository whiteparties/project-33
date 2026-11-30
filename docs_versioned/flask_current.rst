Flask Current Documentation (v2.3 - v3.1+)
==========================================

Application setup instead of before_first_request
-------------------------------------------------

``@app.before_first_request`` was deprecated in Flask 2.2 and removed in Flask 2.3. Run setup code directly when creating the application inside ``create_app()`` (or inside ``with app.app_context():``).

Debug mode without FLASK_ENV
----------------------------

``FLASK_ENV`` and ``app.env`` were removed in Flask 2.3. Enable debug mode directly with ``flask --app app run --debug`` or ``app.run(debug=True)``.

Custom JSON provider and sorting
--------------------------------

``app.json_encoder`` and ``JSON_SORT_KEYS`` were removed in Flask 2.3. Subclass ``flask.json.provider.DefaultJSONProvider`` and assign ``app.json = CustomJSONProvider(app)``. Configure sorting via ``app.json.sort_keys = False``.

Sending files
-------------

In Flask 2.2+, ``attachment_filename`` was replaced by ``download_name``, and ``cache_timeout`` by ``max_age``:

.. code-block:: python

    return send_file(path, as_attachment=True, download_name="report.pdf", max_age=0)

HTML escaping with MarkupSafe
-----------------------------

``from flask import Markup, escape`` was deprecated and removed. Import directly from MarkupSafe: ``from markupsafe import Markup, escape``.
