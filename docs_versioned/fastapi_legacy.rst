FastAPI Legacy Startup and Shutdown Events
==========================================

Using on_event decorators
-------------------------

Register startup and shutdown hooks using ``@app.on_event("startup")`` and ``@app.on_event("shutdown")``:

.. code-block:: python

    @app.on_event("startup")
    async def startup_event():
        await db.connect()
