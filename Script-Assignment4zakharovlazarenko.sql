--created by Andrii Zakharov and Danila Lazarenko

drop table if exists reviews cascade;
drop table if exists order_items cascade;
drop table if exists orders cascade;
drop table if exists cart_items cascade;
drop table if exists carts cascade;
drop table if exists products cascade;
drop table if exists categories cascade;
drop table if exists customers cascade;

create table if not exists customers (
    id serial primary key,
    first_name varchar(100) not null,
    last_name varchar(100) not null,
    email varchar(150) not null unique,
    phone varchar(20),
    address varchar(300),
    registered_at timestamp default now()
);

create table if not exists categories (
    id serial primary key,
    name varchar(150) not null,
    description varchar(500)
);

create table if not exists products (
    id serial primary key,
    category_id int references categories(id),
    name varchar(200) not null,
    description varchar(500),
    price numeric(10,2) not null check (price >= 0),
    stock_quantity int not null default 0 check (stock_quantity >= 0)
);

create table if not exists carts (
    id serial primary key,
    customer_id int not null unique references customers(id) on delete cascade
);

create table if not exists cart_items (
    id serial primary key,
    cart_id int not null references carts(id) on delete cascade,
    product_id int not null references products(id),
    quantity int not null check (quantity > 0),
    unique (cart_id, product_id)
);

create table if not exists orders (
    id serial primary key,
    customer_id int not null references customers(id),
    order_date timestamp default now(),
    status varchar(30) default 'new',
    total_amount numeric(10,2) default 0
);

create table if not exists order_items (
    id serial primary key,
    order_id int not null references orders(id) on delete cascade,
    product_id int not null references products(id),
    quantity int not null check (quantity > 0),
    price_at_order numeric(10,2) not null
);

create table if not exists reviews (
    id serial primary key,
    customer_id int not null references customers(id),
    product_id int not null references products(id),
    rating int not null check (rating between 1 and 5),
    review_text varchar(1000),
    review_date timestamp default now()
);

create index if not exists idx_products_category_id on products(category_id);
create index if not exists idx_orders_customer_id on orders(customer_id);
create index if not exists idx_order_items_order_id on order_items(order_id);
create index if not exists idx_order_items_product_id on order_items(product_id);
create index if not exists idx_reviews_product_id on reviews(product_id);
create index if not exists idx_cart_items_cart_id on cart_items(cart_id);

drop index if exists idx_products_category_id;
drop index if exists idx_orders_customer_id;
drop index if exists idx_order_items_order_id;
drop index if exists idx_order_items_product_id;
drop index if exists idx_reviews_product_id;
drop index if exists idx_cart_items_cart_id;

--QUERY:

explain analyze
with client_orders as (
select
c.id as customer_id,
c.first_name,
c.last_name,
count(distinct o.id) as orders_count
from orders o
join order_items oi on oi.order_id = o.id
join customers c on c.id = o.customer_id
where o.order_date > date '2025-05-05' and oi.product_id in (
select p.id
from products p
join categories cat on cat.id = p.category_id
where cat.name = 'electronics'
)
group by c.id, c.first_name, c.last_name
)
select
co.customer_id,
co.first_name,
co.last_name,
co.orders_count
from client_orders co
where co.orders_count > (select avg(orders_count) from client_orders)
order by co.orders_count desc, co.customer_id asc;

--OPTIMIZED TIME:
--40ms
--UNOPTIMIZED TIME:
--90ms

--Procedure:
create or replace procedure clear_customer_cart(p_customer_id int)
as $$
declare
    v_cart_id int;
begin
    select id into v_cart_id 
    from carts 
    where customer_id = p_customer_id;
    if v_cart_id is null then
        raise exception 'Cart for customre with id % doesnt exist', p_customer_id;
    end if;
    delete from cart_items 
    where cart_id = v_cart_id;
end;
$$ language plpgsql;

call clear_customer_cart(1);

--Function:
create or replace function get_average_rating(p_product_id int)
returns numeric(3,2) as $$
declare
    v_avg_rating numeric(3,2);
begin
    select coalesce(avg(rating), 0)
    into v_avg_rating
    from reviews
    where product_id = p_product_id;
    return v_avg_rating;
end;
$$ language plpgsql;

select get_average_rating(1);




