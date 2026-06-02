"""A self-contained example you can run to see the whole thing work.

    python examples/ecommerce_demo.py

Needs ANTHROPIC_API_KEY in your environment (or a .env file). It runs a couple
of questions against a toy e-commerce schema and prints the final SQL plus
whether the reviewer approved it.
"""

from nl2sql_reflect import run

SCHEMA = """
customers(customer_id INT, name STRING, country STRING, signup_date DATE)
orders(order_id INT, customer_id INT, order_date DATE, status STRING, total_amount NUMBER)
order_items(order_id INT, product_id INT, quantity INT, unit_price NUMBER)
products(product_id INT, name STRING, category STRING)
"""

QUESTIONS = [
    "Top 10 customers by total revenue in the last 90 days.",
    "Monthly order count and total revenue for 2024, one row per month.",
    "Which product categories have the highest average order value?",
]


def main() -> None:
    for q in QUESTIONS:
        print("=" * 70)
        print("Q:", q)
        result = run(q, dialect="bigquery", schema=SCHEMA, max_iterations=3)
        print(f"\nApproved: {result['approved']} "
              f"(after {result['iterations']} draft(s))")
        print(result["sql"].strip())
        print()


if __name__ == "__main__":
    main()
