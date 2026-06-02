"""Cheap, deterministic sanity checks on a SQL string.

This is NOT a parser or a validator — running a real engine is the only way to
truly validate SQL, and we don't have one here. These are quick heuristics that
catch the dumb stuff (empty output, unbalanced parens, the model apologizing
instead of answering) so the reviewer node can factor them in. Think of it as a
linter's grumpy cousin.
"""

from __future__ import annotations

# Statements we'd expect a read query to start with. We're a SELECT tool;
# anything that opens with DROP/DELETE/UPDATE is almost certainly the model
# going off the rails and worth flagging loudly.
_READ_STARTS = ("select", "with")
_WRITE_STARTS = ("insert", "update", "delete", "drop", "truncate", "alter", "create")


def quick_checks(sql: str) -> list[str]:
    """Return a list of human-readable problems. Empty list == looks fine."""
    problems: list[str] = []
    text = (sql or "").strip()

    if not text:
        return ["The SQL is empty."]

    # The model sometimes returns prose ("I'm not sure, but...") instead of a
    # query. A statement-ending semicolon or a known keyword is a good signal
    # that we actually got SQL back.
    lowered = text.lower()
    if not lowered.startswith(_READ_STARTS):
        if lowered.startswith(_WRITE_STARTS):
            problems.append(
                "Query is not a read statement (starts with a write/DDL keyword)."
            )
        else:
            problems.append(
                "Output doesn't look like a SQL query — it may contain prose or "
                "an explanation that wasn't stripped."
            )

    if text.count("(") != text.count(")"):
        problems.append("Unbalanced parentheses.")

    # An odd number of single quotes usually means a dangling string literal.
    if text.count("'") % 2 != 0:
        problems.append("Unbalanced single quotes — possible dangling string literal.")

    return problems
