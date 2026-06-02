"""Tests for the reflection loop.

These run offline. We feed the graph a scripted fake model so the loop logic
(revise-then-approve, the iteration cap, the lint override) is tested
deterministically without spending tokens or needing a key.

    pytest
"""

from dataclasses import dataclass

from nl2sql_reflect import build_graph


@dataclass
class _Reply:
    content: str


class ScriptedLLM:
    """Returns canned answers based on whether it's being asked to generate or
    review. `drafts` and `reviews` are consumed in order; the last item repeats
    if the loop runs longer than the script."""

    def __init__(self, drafts, reviews):
        self.drafts = list(drafts)
        self.reviews = list(reviews)
        self.calls = []

    def _next(self, queue):
        return queue.pop(0) if len(queue) > 1 else queue[0]

    def invoke(self, messages):
        system = messages[0]["content"]
        if "reviewer" in system.lower():
            self.calls.append("review")
            return _Reply(self._next(self.reviews))
        self.calls.append("generate")
        return _Reply(self._next(self.drafts))


def test_revises_then_approves():
    # First draft is wrong, reviewer asks for changes; second draft is accepted.
    llm = ScriptedLLM(
        drafts=[
            "SELECT * FROM orders",                       # weak first attempt
            "SELECT customer_id, SUM(total_amount) AS revenue "
            "FROM orders GROUP BY customer_id",           # the fix
        ],
        reviews=[
            "Missing aggregation and grouping.\nVERDICT: REVISE",
            "Looks correct.\nVERDICT: APPROVED",
        ],
    )
    graph = build_graph(llm=llm)
    result = graph.invoke(
        {"question": "revenue per customer", "dialect": "snowflake", "max_iterations": 3}
    )

    assert result["approved"] is True
    assert result["iterations"] == 2
    assert "GROUP BY" in result["sql"]
    assert llm.calls == ["generate", "review", "generate", "review"]


def test_stops_at_iteration_cap():
    # Reviewer is never satisfied; the cap must stop the loop.
    llm = ScriptedLLM(
        drafts=["SELECT 1"],
        reviews=["Still not right.\nVERDICT: REVISE"],
    )
    graph = build_graph(llm=llm)
    result = graph.invoke(
        {"question": "anything", "dialect": "postgres", "max_iterations": 2}
    )

    assert result["approved"] is False
    assert result["iterations"] == 2


def test_lint_blocks_a_false_approval():
    # Even if the model says APPROVED, an empty/broken query must not pass.
    llm = ScriptedLLM(
        drafts=["I'm not sure how to answer that."],   # not SQL at all
        reviews=["Seems fine to me.\nVERDICT: APPROVED"],
    )
    graph = build_graph(llm=llm)
    result = graph.invoke(
        {"question": "something", "dialect": "bigquery", "max_iterations": 1}
    )

    assert result["approved"] is False


def test_markdown_fences_get_stripped():
    llm = ScriptedLLM(
        drafts=["```sql\nSELECT 1\n```"],
        reviews=["Fine.\nVERDICT: APPROVED"],
    )
    graph = build_graph(llm=llm)
    result = graph.invoke(
        {"question": "x", "dialect": "snowflake", "max_iterations": 1}
    )

    assert result["sql"] == "SELECT 1"
