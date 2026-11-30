SQLAlchemy 1.x Legacy ORM Querying
==================================

Session.query and string joins
------------------------------

Use ``session.query(User).filter_by(name="ada").all()`` and string relationship names in joins such as ``session.query(User).join("addresses")``. Fetch by primary key with ``session.query(User).get(5)``.
