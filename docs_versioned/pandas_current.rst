Pandas 2.0+ and 3.0 Current Guide
=================================

Concatenating DataFrames instead of append
------------------------------------------

``DataFrame.append()`` was removed in Pandas 2.0. Use ``pd.concat([df1, df2], ignore_index=True)`` instead.

Copy-on-Write and ChainedAssignmentError
----------------------------------------

In Pandas 3.0, Copy-on-Write (CoW) is mandatory and ``SettingWithCopyWarning`` is removed. Chained assignment raises ``ChainedAssignmentError``; always update values in a single ``.loc[...]`` operation.
