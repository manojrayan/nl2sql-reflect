-- Toy e-commerce schema for trying out nl2sql-reflect.
-- Pass it with --schema so the model has real tables to reason about.

customers (
    customer_id  INT,
    name         STRING,
    country      STRING,
    signup_date  DATE
)

orders (
    order_id      INT,
    customer_id   INT,      -- -> customers.customer_id
    order_date    DATE,
    status        STRING,   -- 'placed' | 'shipped' | 'cancelled' | 'returned'
    total_amount  NUMBER
)

order_items (
    order_id    INT,        -- -> orders.order_id
    product_id  INT,        -- -> products.product_id
    quantity    INT,
    unit_price  NUMBER
)

products (
    product_id  INT,
    name        STRING,
    category    STRING
)
