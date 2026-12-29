# Excluded from sql

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request. A line may end with "Reconsider when:" and the condition that reopens it; when the condition holds, remove the line and propose the idea as a candidate. "General knowledge" is a reason only when the line says what shows that models already follow the practice without being told; a bare label is not a reason.

- Put SQL string values in single quotes, because SQLite reads unknown double-quoted names as strings (sql-single-quoted-string-literals, retired): general knowledge. In all 27 runs without the item, the three models that #857 names used single quotes in new SQL and pointed out the double quotes in existing SQL. The item's advice on turning the SQLite fallback off was not tested. Reconsider when: a test like the one in #857 shows a model that writes double-quoted string values or passes over them in existing SQL. (#859)
