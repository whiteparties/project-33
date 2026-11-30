CURRENT_DOCS = {
"flask": """Flask Current Documentation (v2.3 - v3.1+)
==========================================

Application setup and initialization
------------------------------------

Run one-time setup code directly when creating the application inside ``create_app()`` (or inside ``with app.app_context():``).

Development and debug mode
--------------------------

Enable debug mode and the interactive reloader with ``flask --app app run --debug`` or ``app.run(debug=True)``.

Custom JSON serialization provider
----------------------------------

Subclass ``flask.json.provider.DefaultJSONProvider`` and assign ``app.json = CustomJSONProvider(app)``. To preserve key order, set ``app.json.sort_keys = False``.

Sending files with download filename
------------------------------------

Use ``download_name`` and ``max_age`` in ``send_file()``:

.. code-block:: python

    return send_file(path, as_attachment=True, download_name="report.pdf", max_age=0)

HTML escaping with MarkupSafe
-----------------------------

Import ``Markup`` and ``escape`` directly from ``markupsafe``: ``from markupsafe import Markup, escape``.
""",

"urllib3": """urllib3 2.0+ Retry Configuration
=================================

Restricting allowed HTTP methods on Retry
-----------------------------------------

Pass ``allowed_methods`` to ``Retry`` when configuring retries:

.. code-block:: python

    from urllib3.util.retry import Retry
    retry = Retry(total=3, allowed_methods=["GET", "POST"])
""",

"pydantic": """Pydantic v2 Current Guide
=========================

Convert a BaseModel to a dictionary or JSON
-------------------------------------------

Use ``user.model_dump()`` to convert a BaseModel instance to a Python dictionary, and ``user.model_dump_json()`` to serialize it to a JSON string.

Validate a dictionary into a model
----------------------------------

Use ``User.model_validate(data)`` to validate a plain dictionary into a Pydantic model.

Field validation methods, regex patterns, and ORM attributes mode
-----------------------------------------------------------------

Define field validation methods with ``@field_validator("name")`` paired with ``@classmethod``. Enable ORM attributes mode with ``model_config = ConfigDict(from_attributes=True)``, and constrain strings with ``Field(..., pattern="^[A-Z]+$")``.
""",

"pandas": """Pandas 2.0+ and 3.0 Current Guide
=================================

Combine or append rows between DataFrames
-----------------------------------------

Use ``pd.concat([df1, df2], ignore_index=True)`` to combine and append rows from one DataFrame to another.

Chained assignment and Copy-on-Write (CoW)
------------------------------------------

In Pandas 3.0, Copy-on-Write (CoW) is always enabled and chained assignment raises ``ChainedAssignmentError``. Always assign values directly in a single ``.loc[...]`` operation.
""",

"fastapi": """FastAPI Current Lifespan Events
===============================

Startup and shutdown lifecycle with lifespan
--------------------------------------------

Define an async context manager with ``@asynccontextmanager`` using ``yield`` between startup and shutdown logic, and pass ``FastAPI(lifespan=lifespan)``:

.. code-block:: python

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await db.connect()
        yield
        await db.disconnect()

    app = FastAPI(lifespan=lifespan)
""",

"sqlalchemy": """SQLAlchemy 2.0 Current ORM Guide
================================

ORM querying rows, joining relationships, and loading by primary key
--------------------------------------------------------------------

Build ORM queries with ``select(User)`` and run them with ``session.execute(stmt)`` or ``session.scalars(stmt)``. To join a relationship, pass the mapped class attribute ``User.addresses``: ``select(User).join(User.addresses)``. To load an object by primary key, call ``session.get(User, 5)``.
""",

"openai": """OpenAI Python SDK Current Guide (v1 - v3+)
==========================================

Creating model responses and stateful assistant workflows
-------------------------------------------------------

Instantiate ``client = OpenAI()`` and use the Responses API ``response = client.responses.create(model=..., input=...)`` (reading ``response.output_text``), or ``client.chat.completions.create(...)`` for Chat Completions. For new stateful assistant workflows, use the Responses API and Conversations API.
""",

"langchain": """LangChain Current Guide (LCEL, v0.3 - 1.x)
==========================================

Building and running prompt chains with LCEL
--------------------------------------------

Compose components using the LCEL pipe operator ``chain = prompt | model`` and execute them with ``chain.invoke(...)``.
""",

"python": """Python 3.12+ Current Standard Library
=====================================

Current UTC timestamp
---------------------

Use timezone-aware ``datetime.now(timezone.utc)`` (or ``datetime.now(datetime.UTC)``) to obtain the current UTC timestamp.

Reading installed package version
---------------------------------

Use ``importlib.metadata.version("flask")`` from the Python standard library to read an installed package's version.
"""
}