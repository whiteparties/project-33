Pandas 1.x Legacy Patterns
==========================

Appending rows to a DataFrame
-----------------------------

Use ``df1.append(df2, ignore_index=True)`` to append rows from another DataFrame or dictionary.

Chained assignment and SettingWithCopyWarning
---------------------------------------------

In Pandas 1.x, chained indexing like ``df[df["a"] > 0]["b"] = 1`` triggers ``SettingWithCopyWarning`` and may silently fail or mutate a copy depending on memory layout.
