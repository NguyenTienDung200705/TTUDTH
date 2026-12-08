-- DDL: chỉ khai báo bảng + kiểu dữ liệu + NOT NULL.
-- Khóa, ràng buộc, index nằm ở 02_constraints.sql để có thể tạo TRƯỚC hoặc SAU khi nạp dữ liệu.

CREATE TABLE customers (
    customer_id integer       NOT NULL,
    full_name   text          NOT NULL,
    email       text          NOT NULL,
    city        text          NOT NULL,
    signup_date date          NOT NULL
);

CREATE TABLE products (
    product_id  integer       NOT NULL,
    name        text          NOT NULL,
    category    text          NOT NULL,
    price       numeric(10,2) NOT NULL
);

CREATE TABLE orders (
    order_id    integer       NOT NULL,
    customer_id integer       NOT NULL,
    order_date  date          NOT NULL,
    status      text          NOT NULL
);

CREATE TABLE order_items (
    item_id     integer       NOT NULL,
    order_id    integer       NOT NULL,
    product_id  integer       NOT NULL,
    quantity    smallint      NOT NULL,
    unit_price  numeric(10,2) NOT NULL
);

CREATE TABLE reviews (
    review_id   integer       NOT NULL,
    customer_id integer       NOT NULL,
    product_id  integer       NOT NULL,
    rating      smallint      NOT NULL,
    comment     text,                       -- cho phép NULL
    created_at  date          NOT NULL
);

-- Bảng log chỉ-ghi-thêm, KHÔNG có khóa ngoại (thực hành phổ biến để tăng thông lượng ghi).
CREATE TABLE events (
    event_id    bigint        NOT NULL,
    customer_id integer       NOT NULL,
    event_type  text          NOT NULL,
    product_id  integer,                    -- NULL với sự kiện 'login'
    event_ts    timestamp     NOT NULL
);
