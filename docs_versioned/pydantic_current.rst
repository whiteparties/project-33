Pydantic v2 Current Guide
=========================

Serializing models
------------------

``.dict()`` and ``.json()`` are replaced in Pydantic v2 by ``model_dump()`` and ``model_dump_json()``.

Validating dictionaries
-----------------------

``parse_obj()`` is replaced by ``User.model_validate(data)``.

Field validators and ConfigDict
-------------------------------

``@validator`` is replaced by ``@field_validator`` (paired with ``@classmethod``). Use ``model_config = ConfigDict(from_attributes=True)`` instead of ``class Config: orm_mode = True``, and ``Field(pattern=...)`` instead of ``Field(regex=...)``.
