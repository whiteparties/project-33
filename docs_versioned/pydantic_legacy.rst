Pydantic v1 Migration Reference (Legacy)
========================================

Exporting models to dicts and JSON
----------------------------------

Call ``user.dict()`` to convert a BaseModel instance to a Python dictionary, and ``user.json()`` to serialize to JSON.

Parsing dictionaries
--------------------

Use ``User.parse_obj(data)`` to validate a dictionary into a Pydantic model.

Validators and Config
---------------------

Decorate field validation methods with ``@validator("name")``. Enable ORM mode and field regex constraints using:

.. code-block:: python

    class User(BaseModel):
        code: str = Field(..., regex="^[A-Z]+$")
        class Config:
            orm_mode = True
