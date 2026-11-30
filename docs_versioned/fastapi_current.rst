FastAPI Current Lifespan Events
===============================

Replacing on_event with lifespan
--------------------------------

``@app.on_event("startup")`` and ``@app.on_event("shutdown")`` are deprecated. Define an async context manager with ``@asynccontextmanager`` using ``yield`` between startup and shutdown, and pass ``FastAPI(lifespan=lifespan)``:

.. code-block:: python

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await db.connect()
        yield
        await db.disconnect()

    app = FastAPI(lifespan=lifespan)
