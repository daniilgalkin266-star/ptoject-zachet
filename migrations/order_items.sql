-- Конкретные товары внутри заказа (один заказ может содержать много товаров)
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id), -- К какому заказу относится
    product_id INTEGER NOT NULL REFERENCES products(id), -- Какой товар
    quantity INTEGER NOT NULL DEFAULT 1, -- Количество товара
    price_per_item REAL NOT NULL, -- Цена за единицу
    total_price REAL NOT NULL -- Общая стоимость позиции (quantity * price_per_item)
);


