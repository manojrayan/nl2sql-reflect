"""Prompt construction for the two thinking steps.

Kept separate from the node logic so the wording is easy to tweak without
touching the graph wiring. Prompts are the part you'll iterate on most, so they
get their own file.
"""

from __future__ import annotations

from .dialects import notes_for
from .state import SQLState

_GENERATE_SYSTEM = (
    "You are a senior analytics engineer. You translate plain-English questions "
    "into a single, correct {dialect} SQL query. Return ONLY the SQL — no "
    "explanation, no markdown fences, no commentary."
)

_REVIEW_SYSTEM = (
    "You are a meticulous SQL reviewer for {dialect}. You are reviewing a query "
    "another engineer wrote. Be specific and terse. Judge it on: does it answer "
    "the question, is it valid {dialect} syntax, are the joins and filters "
    "right, and is it reasonably efficient.\n\n"
    "End your reply with a line that is exactly 'VERDICT: APPROVED' if the query "
    "is correct and ready to ship, or 'VERDICT: REVISE' if anything needs "
    "fixing. Do not approve a query you had to nitpick."
)


def build_generate_prompt(state: SQLState) -> list[dict]:
    """First draft, or a revision if the reviewer left notes."""
    dialect = state["dialect"]
    parts = [f"Question:\n{state['question']}"]

    if state.get("schema"):
        parts.append(f"\nSchema:\n{state['schema']}")

    parts.append(f"\nDialect notes for {dialect}:\n{notes_for(dialect)}")

    # On a revision, show the model its own previous attempt plus the critique.
    # Giving it both is what makes the loop converge instead of wandering.
    if state.get("critique") and state.get("sql"):
        parts.append(
            f"\nYour previous attempt:\n{state['sql']}"
            f"\n\nReviewer feedback to address:\n{state['critique']}"
            "\n\nRewrite the query to fix every point above."
        )

    return [
        {"role": "system", "content": _GENERATE_SYSTEM.format(dialect=dialect)},
        {"role": "user", "content": "\n".join(parts)},
    ]


def build_review_prompt(state: SQLState, lint_notes: list[str]) -> list[dict]:
    """Ask the model to critique the current draft, seeded with lint findings."""
    dialect = state["dialect"]
    parts = [
        f"Original question:\n{state['question']}",
        f"\nProposed {dialect} SQL:\n{state['sql']}",
    ]

    if state.get("schema"):
        parts.append(f"\nSchema for reference:\n{state['schema']}")

    # Hand the deterministic findings to the reviewer so it doesn't have to
    # rediscover them — and so a clearly broken query never sneaks through.
    if lint_notes:
        joined = "\n".join(f"- {n}" for n in lint_notes)
        parts.append(f"\nAutomated checks already flagged:\n{joined}")

    return [
        {"role": "system", "content": _REVIEW_SYSTEM.format(dialect=dialect)},
        {"role": "user", "content": "\n".join(parts)},
    ]
