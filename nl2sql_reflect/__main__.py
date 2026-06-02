"""Command-line entry point.

    python -m nl2sql_reflect "top 10 customers by revenue last quarter" \
        --dialect bigquery --schema schema.sql --verbose

With --verbose you get to watch the loop work: each draft, each critique, and
the final verdict. That's the satisfying part, so it's worth a look the first
time you run it.
"""

from __future__ import annotations

import argparse
import sys
from typing import get_args

from .graph import DEFAULT_MODEL, build_graph, default_llm
from .state import Dialect


def _read_schema(path: str | None) -> str | None:
    if not path:
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nl2sql-reflect",
        description="Generate SQL from a question, with a self-correcting review loop.",
    )
    parser.add_argument("question", help="the question, in plain English")
    parser.add_argument(
        "--dialect",
        default="snowflake",
        choices=list(get_args(Dialect)),
        help="target SQL dialect (default: snowflake)",
    )
    parser.add_argument(
        "--schema",
        help="path to a file with table DDL / descriptions for grounding",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=3,
        help="how many revise loops to allow before giving up (default: 3)",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Anthropic model id (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="stream every draft and critique as the loop runs",
    )
    args = parser.parse_args(argv)

    try:
        schema = _read_schema(args.schema)
    except OSError as err:
        print(f"Could not read schema file: {err}", file=sys.stderr)
        return 1

    llm = default_llm(model=args.model)
    graph = build_graph(llm=llm)

    initial = {
        "question": args.question,
        "dialect": args.dialect,
        "max_iterations": args.max_iterations,
    }
    if schema:
        initial["schema"] = schema

    if args.verbose:
        # stream() yields after each node so we can narrate the loop live.
        final = {}
        for chunk in graph.stream(initial):
            for node_name, update in chunk.items():
                if node_name == "generate":
                    print(f"\n--- draft #{update.get('iterations')} ---")
                    print(update.get("sql", ""))
                elif node_name == "reflect":
                    print("\n--- review ---")
                    print(update.get("critique", ""))
                final.update(update)
        result = final
    else:
        result = graph.invoke(initial)

    print("\n=== final SQL ===")
    print(result.get("sql", "").strip())
    if not result.get("approved"):
        print(
            "\n[note] hit the iteration cap without an explicit approval — "
            "give this one a careful read.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
