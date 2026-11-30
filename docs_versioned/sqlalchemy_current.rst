SQLAlchemy 2.0 Current ORM Guide
================================

Using select() and mapped attributes
------------------------------------

``session.query()`` is legacy in SQLAlchemy 2.0. Build queries with ``select(User)`` and run them with ``session.execute(stmt)`` or ``session.scalars(stmt)``. String names in ``.join("addresses")`` were removed; pass the mapped attribute ``User.addresses``: ``select(User).join(User.addresses)``. To load by primary key, call ``session.get(User, 5)``.
