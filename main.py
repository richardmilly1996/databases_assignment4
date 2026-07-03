import random
from datetime import datetime, timedelta
 
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_values
from faker import Faker
 
 
HOST = 'localhost'
USER = 'postgres'
PASSWORD = '1'
DATABASE = 'shop_db'
PORT = '5432'
 
fake = Faker()
 
NUM_CUSTOMERS = 2000
NUM_CATEGORIES = 15
NUM_PRODUCTS = 500
NUM_ORDERS = 150000
NUM_ORDER_ITEMS = 500000
NUM_REVIEWS = 20000
MAX_ITEMS_PER_CART = 5
 
STATUSES = ['new', 'paid', 'shipped', 'delivered', 'cancelled']
 
CATEGORY_NAMES = [
    "electronics", "clothes", "books", "toys", "home", "sports",
    "beauty", "food", "garden", "auto", "music", "office",
    "shoes", "jewelry", "pets",
][:NUM_CATEGORIES]
 
 
def create_connection():
    """create a postgresql database connection."""
    try:
        connection = psycopg2.connect(
            host=HOST,
            port=PORT,
            user=USER,
            password=PASSWORD,
            dbname=DATABASE,
        )
        print("connection to postgresql db successful")
        return connection
    except Error as e:
        print(f"the error '{e}' occurred")
        return None
 
 
def execute_query(connection, query, data=None):
    """execute a single query, same idea as in the demo script."""
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, data)
        connection.commit()
    except Error as e:
        connection.rollback()
        print(f"the error '{e}' occurred")
 
 
def execute_batch(connection, query, data_list):
    """insert a lot of rows at once. one by one for 500k rows would take forever."""
    try:
        with connection.cursor() as cursor:
            execute_values(cursor, query, data_list, page_size=5000)
        connection.commit()
        print(f"inserted {len(data_list)} rows")
    except Error as e:
        connection.rollback()
        print(f"the error '{e}' occurred")
 
 
def fill_data():
    connection = create_connection()
    if connection is None:
        return
 
    print("generating customers...")
    customers_query = "insert into customers (first_name, last_name, email, phone, address) values %s"
    customers_data = []
    for i in range(NUM_CUSTOMERS):
        customers_data.append((
            fake.first_name(),
            fake.last_name(),
            f"user{i}_{fake.user_name()}@{fake.free_email_domain()}",
            fake.phone_number()[:20],
            fake.address().replace("\n", ", ")[:300],
        ))
    execute_batch(connection, customers_query, customers_data)
    customer_ids = list(range(1, NUM_CUSTOMERS + 1))
 
    print("generating categories...")
    categories_query = "insert into categories (name, description) values %s"
    categories_data = [(name, fake.sentence()) for name in CATEGORY_NAMES]
    execute_batch(connection, categories_query, categories_data)
    category_ids = list(range(1, len(CATEGORY_NAMES) + 1))
 
    print("generating products...")
    products_query = "insert into products (category_id, name, description, price, stock_quantity) values %s"
    products_data = []
    for _ in range(NUM_PRODUCTS):
        products_data.append((
            random.choice(category_ids),
            fake.catch_phrase(),
            fake.sentence(),
            round(random.uniform(5, 2000), 2),
            random.randint(0, 500),
        ))
    execute_batch(connection, products_query, products_data)
    product_ids = list(range(1, NUM_PRODUCTS + 1))
    product_prices = {i + 1: products_data[i][3] for i in range(NUM_PRODUCTS)}
 
    print("generating carts...")
    carts_query = "insert into carts (customer_id) values %s"
    carts_data = [(cid,) for cid in customer_ids]
    execute_batch(connection, carts_query, carts_data)
    cart_ids = list(range(1, NUM_CUSTOMERS + 1))
 
    print("generating cart items...")
    cart_items_query = """
    insert into cart_items (cart_id, product_id, quantity)
    values %s
    on conflict (cart_id, product_id) do nothing
    """
    cart_items_data = []
    for cart_id in cart_ids:
        items_count = random.randint(0, MAX_ITEMS_PER_CART)
        products_in_cart = random.sample(product_ids, items_count)
        for product_id in products_in_cart:
            cart_items_data.append((cart_id, product_id, random.randint(1, 5)))
    execute_batch(connection, cart_items_query, cart_items_data)
 
    print("generating orders...")
    orders_query = "insert into orders (customer_id, order_date, status, total_amount) values %s"
    orders_data = []
    start_date = datetime(2024, 1, 1)
    for _ in range(NUM_ORDERS):
        order_date = start_date + timedelta(days=random.randint(0, 900), seconds=random.randint(0, 86400))
        orders_data.append((
            random.choice(customer_ids),
            order_date,
            random.choice(STATUSES),
            0,
        ))
    execute_batch(connection, orders_query, orders_data)
    order_ids = list(range(1, NUM_ORDERS + 1))
 
    print("generating order items, это подольше...")
    order_items_query = "insert into order_items (order_id, product_id, quantity, price_at_order) values %s"
    order_items_data = []
    for _ in range(NUM_ORDER_ITEMS):
        product_id = random.choice(product_ids)
        order_items_data.append((
            random.choice(order_ids),
            product_id,
            random.randint(1, 5),
            product_prices[product_id],
        ))
    execute_batch(connection, order_items_query, order_items_data)
 
    print("updating order totals...")
    update_totals_query = """
    update orders o
    set total_amount = t.total
    from (
        select order_id, sum(quantity * price_at_order) as total
        from order_items
        group by order_id
    ) as t
    where o.id = t.order_id
    """
    execute_query(connection, update_totals_query)
 
    print("generating reviews...")
    reviews_query = "insert into reviews (customer_id, product_id, rating, review_text) values %s"
    reviews_data = []
    for _ in range(NUM_REVIEWS):
        reviews_data.append((
            random.choice(customer_ids),
            random.choice(product_ids),
            random.randint(1, 5),
            fake.sentence(),
        ))
    execute_batch(connection, reviews_query, reviews_data)
 
    print("updating statistics...")
    execute_query(connection, "analyze;")
 
    connection.close()
    print("done")
 
 
if __name__ == "__main__":
    fill_data()
