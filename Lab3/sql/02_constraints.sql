-- Khóa chính, khóa ngoại, ràng buộc CHECK, UNIQUE và index.

-- Khóa chính
ALTER TABLE customers   ADD CONSTRAINT customers_pkey   PRIMARY KEY (customer_id);
ALTER TABLE products    ADD CONSTRAINT products_pkey    PRIMARY KEY (product_id);
ALTER TABLE orders      ADD CONSTRAINT orders_pkey      PRIMARY KEY (order_id);
ALTER TABLE order_items ADD CONSTRAINT order_items_pkey PRIMARY KEY (item_id);
ALTER TABLE reviews     ADD CONSTRAINT reviews_pkey     PRIMARY KEY (review_id);
ALTER TABLE events      ADD CONSTRAINT events_pkey      PRIMARY KEY (event_id);

-- Duy nhất + CHECK
ALTER TABLE customers   ADD CONSTRAINT customers_email_key UNIQUE (email);
ALTER TABLE products    ADD CONSTRAINT products_price_chk  CHECK (price >= 0);
ALTER TABLE order_items ADD CONSTRAINT items_quantity_chk  CHECK (quantity > 0);
ALTER TABLE reviews     ADD CONSTRAINT reviews_rating_chk  CHECK (rating BETWEEN 1 AND 5);

-- Khóa ngoại
ALTER TABLE orders      ADD CONSTRAINT orders_customer_fk  FOREIGN KEY (customer_id) REFERENCES customers (customer_id);
ALTER TABLE order_items ADD CONSTRAINT items_order_fk      FOREIGN KEY (order_id)    REFERENCES orders (order_id);
ALTER TABLE order_items ADD CONSTRAINT items_product_fk    FOREIGN KEY (product_id)  REFERENCES products (product_id);
ALTER TABLE reviews     ADD CONSTRAINT reviews_customer_fk FOREIGN KEY (customer_id) REFERENCES customers (customer_id);
ALTER TABLE reviews     ADD CONSTRAINT reviews_product_fk  FOREIGN KEY (product_id)  REFERENCES products (product_id);

-- Index phụ (cột khóa ngoại và cột hay lọc)
CREATE INDEX idx_orders_customer   ON orders (customer_id);
CREATE INDEX idx_items_order       ON order_items (order_id);
CREATE INDEX idx_items_product     ON order_items (product_id);
CREATE INDEX idx_reviews_product   ON reviews (product_id);
CREATE INDEX idx_events_cust_ts    ON events (customer_id, event_ts);
