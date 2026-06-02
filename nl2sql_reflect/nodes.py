"""The graph's nodes.

Each node is a plain function: state in, partial state out. The LLM is passed in
rather than imported as a global so the whole thing is trivial to test with a
fake (see tests/). The router at the bottom is the only "smart" edge — it
decides whether we loop or stop.
"""

from __future__ import annotations

import re

from .prompts import build_generate_prompt, build_review_prompt
from .state import SQLState
from .validate import quick_checks

# Models love to wrap code in ```sql ... ``` no matter how firmly you ask them
# not to. Strip it rather than fighting the prompt forever.
_FENCE = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)
_VERDICT = re.compile(r"VERDICT:\s*(APPROVED|REVISE)", re.IGNORECASE)


def _clean_sql(raw: str) -> str:
    return _FENCE.sub("", raw).strip()


def _call(llm, messages: list[dict]) -> str:
    """Tiny adapter so nodes don't care whether llm is a LangChain model or a
    stand-in. Anything with .invoke(messages) -> object-with-.content works."""
    result = llm.invoke(messages)
    return getattr(result, "content", result)


def generate(state: SQLState, llm) -> dict:
    """Write a draft (or a revision if there's feedback waiting)."""
    messages = build_generate_prompt(state)
    sql = _clean_sql(_call(llm, messages))
    return {
        "sql": sql,
        "iterations": state.get("iterations", 0) + 1,
    }


def reflect(state: SQLState, llm) -> dict:
    """Review the current draft and decide whether it's good enough."""
    lint_notes = quick_checks(state["sql"])
    messages = build_review_prompt(state, lint_notes)
    critique = _call(llm, messages).strip()

    verdict = _VERDICT.search(critique)
    approved = bool(verdict) and verdict.group(1).upper() == "APPROVED"

    # Belt and suspenders: never let the reviewer approve something our own
    # cheap checks already know is broken.
    if lint_notes:
        approved = False

    return {"critique": critique, "approved": approved}


def route(state: SQLState) -> str:
    """Loop back to generate, or stop. Returns an edge label.

    Two exit conditions: the reviewer approved it, or we've hit the iteration
    cap. The cap matters — without it a stubborn reviewer could loop forever
    (and burn tokens) on a query it will never be happy with.
    """
    if state.get("approved"):
        return "done"
    if state.get("iterations", 0) >= state.get("max_iterations", 3):
        return "done"
    return "revise"
