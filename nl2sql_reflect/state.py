"""The state object passed between graph nodes.

LangGraph hands each node the current state and merges whatever dict the node
returns back into it. So a node only needs to return the keys it changed, not
the whole thing. Keeping this in one place makes the data flow easy to follow.
"""

from __future__ import annotations

from typing import Literal, TypedDict

# The dialects we know how to coach the model on. Adding a new one is mostly a
# matter of writing notes in dialects.py — the graph itself doesn't care.
Dialect = Literal["snowflake", "bigquery", "databricks", "postgres", "redshift"]


class SQLState(TypedDict, total=False):
    # --- inputs (set once, before the graph runs) ---
    question: str           # what the user actually asked, in plain English
    dialect: Dialect        # which SQL flavor to target
    schema: str             # optional DDL / table descriptions for grounding
    max_iterations: int     # hard stop so the loop can't run forever

    # --- working memory (the nodes read and rewrite these) ---
    sql: str                # the current draft
    critique: str           # the reviewer's notes on the current draft
    approved: bool          # did the reviewer sign off?
    iterations: int         # how many drafts we've produced so far
