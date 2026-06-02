"""nl2sql-reflect: natural language to SQL with a self-correction loop.

A small LangGraph project that turns a plain-English question into a SQL query,
then has the model review and revise its own work until a reviewer node signs
off (or it hits the iteration cap). Dialect-aware for Snowflake, BigQuery,
Databricks, and Postgres.
"""

from .graph import build_graph, default_llm, run
from .state import Dialect, SQLState

__version__ = "0.1.0"
__all__ = ["build_graph", "default_llm", "run", "Dialect", "SQLState"]
