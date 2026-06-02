"""Per-dialect cheat sheets.

These notes get dropped into both the generator and the reviewer prompts. They
exist because a model left to its own devices tends to write "generic SQL" that
quietly breaks on a specific engine — TOP vs LIMIT, the wrong date function,
backticks vs double quotes, and so on. Spelling out the gotchas up front catches
a lot of those before the reflection loop even has to.

This is deliberately not exhaustive. It's the stuff that actually bites people
day to day. Extend it as you hit new sharp edges.
"""

from .state import Dialect

DIALECT_NOTES: dict[Dialect, str] = {
    "snowflake": (
        "- Identifiers are case-insensitive but UPPERCASED when unquoted; only "
        "double-quote when you truly need case sensitivity.\n"
        "- Use DATEADD / DATEDIFF / DATE_TRUNC for date math (not INTERVAL "
        "arithmetic).\n"
        "- CURRENT_DATE() and CURRENT_TIMESTAMP() take parentheses.\n"
        "- Prefer QUALIFY for filtering window functions instead of a wrapping "
        "subquery.\n"
        "- String concat is || or CONCAT(); LIMIT works, TOP does not."
    ),
    "bigquery": (
        "- Quote identifiers with backticks, and fully-qualify as "
        "`project.dataset.table`.\n"
        "- Date functions are DATE_SUB / DATE_ADD / DATE_TRUNC with INTERVAL, "
        "e.g. DATE_SUB(CURRENT_DATE(), INTERVAL 90 DAY).\n"
        "- No implicit cross-database joins; everything is dataset-scoped.\n"
        "- Use SAFE_CAST over CAST when a column might be dirty.\n"
        "- Standard SQL only — do not emit legacy SQL syntax."
    ),
    "databricks": (
        "- Spark SQL. Backticks for identifiers; tables are usually "
        "catalog.schema.table (Unity Catalog).\n"
        "- Date helpers: date_add, date_sub, datediff, date_trunc.\n"
        "- QUALIFY is supported on recent runtimes; a window-in-subquery filter "
        "is the safe fallback.\n"
        "- Use explicit CAST; Spark is stricter about types than you'd expect."
    ),
    "postgres": (
        "- Double-quote identifiers when needed; folds to lowercase otherwise.\n"
        "- Date math uses INTERVAL literals: CURRENT_DATE - INTERVAL '90 days'.\n"
        "- No QUALIFY clause — filter window functions in an outer query / CTE.\n"
        "- LIMIT ... OFFSET for paging; string concat is ||."
    ),
    "redshift": (
        "- Forked from PostgreSQL but diverged heavily; many Postgres functions "
        "are NOT available, so don't assume Postgres syntax works.\n"
        "- QUALIFY IS supported (added 2023) — you may filter window functions "
        "with QUALIFY instead of a wrapping subquery.\n"
        "- Date math uses DATEADD(datepart, n, expr) and "
        "DATEDIFF(datepart, start, end), e.g. DATEADD(day, -90, CURRENT_DATE); "
        "GETDATE() and CURRENT_DATE are available, as is DATE_TRUNC.\n"
        "- Identifiers fold to lowercase unless double-quoted.\n"
        "- LISTAGG for string aggregation; LIMIT ... OFFSET for paging.\n"
        "- Avoid TRY_CAST (not supported); use CAST and handle bad data upstream."
    ),
}


def notes_for(dialect: Dialect) -> str:
    """Return the cheat sheet for a dialect, or a neutral note if unknown."""
    return DIALECT_NOTES.get(
        dialect,
        "- No dialect-specific notes available; stick to ANSI-standard SQL.",
    )
