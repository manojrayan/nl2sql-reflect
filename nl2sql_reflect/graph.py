"""Wiring: turn the nodes into an actual graph and give callers an easy entry
point.

The shape is the classic reflection loop:

    START -> generate -> reflect -> (route) -+-> generate   (revise)
                                             +-> END        (done)
"""

from __future__ import annotations

from functools import partial
from typing import Optional

from langgraph.graph import END, START, StateGraph

from .nodes import generate, reflect, route
from .state import Dialect, SQLState

DEFAULT_MODEL = "claude-sonnet-4-6"


def default_llm(model: str = DEFAULT_MODEL, temperature: float = 0.0):
    """Construct the default Anthropic chat model.

    Imported lazily so that importing this package (e.g. to run the tests with a
    fake model) doesn't require langchain-anthropic or an API key to be present.
    Temperature 0 because we want the most likely-correct query, not creativity.
    """
    # Pull ANTHROPIC_API_KEY out of a local .env file if present. Safe to call
    # even when there's no .env — it just does nothing in that case.
    from dotenv import load_dotenv
    from langchain_anthropic import ChatAnthropic

    load_dotenv()
    return ChatAnthropic(model=model, temperature=temperature)


def build_graph(llm=None):
    """Compile and return the reflection graph.

    Pass your own `llm` to swap providers or to inject a fake in tests. Anything
    exposing `.invoke(messages) -> response.content` will do.
    """
    if llm is None:
        llm = default_llm()

    builder = StateGraph(SQLState)
    builder.add_node("generate", partial(generate, llm=llm))
    builder.add_node("reflect", partial(reflect, llm=llm))

    builder.add_edge(START, "generate")
    builder.add_edge("generate", "reflect")
    builder.add_conditional_edges(
        "reflect",
        route,
        {"revise": "generate", "done": END},
    )

    return builder.compile()


def run(
    question: str,
    dialect: Dialect = "snowflake",
    schema: Optional[str] = None,
    max_iterations: int = 3,
    llm=None,
) -> SQLState:
    """One-shot helper for callers who don't want to touch the graph directly.

    Returns the final state — `result["sql"]` is the query, `result["approved"]`
    tells you whether the reviewer actually signed off or we just ran out of
    iterations.
    """
    graph = build_graph(llm=llm)
    initial: SQLState = {
        "question": question,
        "dialect": dialect,
        "max_iterations": max_iterations,
    }
    if schema:
        initial["schema"] = schema
    return graph.invoke(initial)
