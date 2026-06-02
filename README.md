# nl2sql-reflect

Turn a plain-English question into a SQL query — then let the model **review and
fix its own work** before handing it to you. Built on [LangGraph](https://langchain-ai.github.io/langgraph/)
as a worked example of the *reflection* pattern.

It's dialect-aware: tell it Snowflake, BigQuery, Databricks, or Postgres and it
coaches the model on that engine's quirks (date functions, identifier quoting,
`QUALIFY` vs subqueries, and so on) instead of emitting "generic SQL" that
quietly breaks.

## Why bother with a loop?

A single LLM call gives you a query and a shrug. You don't know if it's right.

The reflection pattern adds a second pass: a **reviewer** reads the draft, checks
it against the question and the dialect, and either signs off or sends it back
with notes. The generator gets those notes and rewrites. Repeat until approved
or you hit the iteration cap.

```
START ─▶ generate ─▶ reflect ─▶ (route) ─┬─▶ generate   "revise"
                                          └─▶ END        "done"
```

Two things keep the loop honest:

- **An iteration cap** so a fussy reviewer can't loop forever and burn tokens.
- **Cheap deterministic checks** (empty output, unbalanced parens, "the model
  returned prose instead of SQL") that run before the reviewer and can *veto* a
  false approval. The LLM isn't the only thing with a vote.

## Install

```bash
git clone https://github.com/manojrayan/nl2sql-reflect.git
cd nl2sql-reflect
pip install -e .
cp .env.example .env        # then put your ANTHROPIC_API_KEY in it
```

Python 3.10+. Uses Anthropic by default, but any chat model with an
`.invoke(messages)` interface works — see [Swapping the model](#swapping-the-model).

## Use it from the command line

```bash
nl2sql-reflect "top 10 customers by revenue in the last 90 days" \
    --dialect bigquery \
    --schema examples/schema.sql \
    --verbose
```

`--verbose` streams every draft and critique so you can watch the loop converge.
Without it you just get the final query.

| flag | what it does | default |
|------|--------------|---------|
| `--dialect` | target engine: `snowflake`, `bigquery`, `databricks`, `postgres`, `redshift` | `snowflake` |
| `--schema` | path to a file with table DDL / descriptions for grounding | none |
| `--max-iterations` | how many revise loops before giving up | `3` |
| `--model` | Anthropic model id | `claude-sonnet-4-6` |
| `--verbose` | print each draft and review as it happens | off |

## Use it as a library

```python
from nl2sql_reflect import run

result = run(
    "monthly order count and revenue for 2024, one row per month",
    dialect="snowflake",
    schema=open("examples/schema.sql").read(),
)

print(result["sql"])
print("approved:", result["approved"])   # False == hit the cap, read it carefully
```

Or build the graph yourself if you want to stream steps or reuse one model
across many calls:

```python
from nl2sql_reflect import build_graph, default_llm

graph = build_graph(llm=default_llm())
for step in graph.stream({"question": "...", "dialect": "postgres", "max_iterations": 3}):
    print(step)
```

## How the code is laid out

```
nl2sql_reflect/
├── state.py       the dict that flows through the graph
├── dialects.py    per-engine cheat sheets (the cross-platform brain)
├── prompts.py     generator + reviewer prompt builders
├── validate.py    cheap, deterministic sanity checks
├── nodes.py       generate / reflect functions + the loop router
├── graph.py       wires the nodes together; default LLM; run() helper
└── __main__.py    the CLI
examples/
└── ecommerce_demo.py
tests/
└── test_graph.py  loop logic tested offline with a scripted fake model
```

If you read one file to understand the whole thing, read `graph.py` — it's the
map. `nodes.py` is where the actual work happens.

## Swapping the model

`build_graph(llm=...)` takes anything exposing `.invoke(messages) -> response`
where `response.content` is the text. So you can drop in `ChatOpenAI`, a local
model via Ollama, or — as the tests do — a fake:

```python
from langchain_openai import ChatOpenAI
graph = build_graph(llm=ChatOpenAI(model="gpt-4o", temperature=0))
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

The tests don't touch the network or spend tokens — they script a fake model to
prove the loop revises-then-approves, respects the iteration cap, strips
markdown fences, and won't let a broken query slip through on a false approval.

## Limitations (worth being honest about)

- It does **not** execute SQL. "Approved" means the reviewer model was satisfied,
  not that the query ran. For real validation, run it against your warehouse (or
  a `EXPLAIN`) — a natural next feature.
- The dialect notes are a curated starter set, not the full spec. Extend
  `dialects.py` as you hit edges.
- Read-only by design: it's built to produce `SELECT` queries and flags anything
  that starts writing.

## License

MIT — see [LICENSE](LICENSE).
