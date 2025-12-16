-- Информация о доставке
CREATE TABLE IF NOT EXISTS delivery (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id), -- К какому заказу относится
    address TEXT NOT NULL, -- Адрес доставки
    delivery_status TEXT DEFAULT 'pending' CHECK (delivery_status IN ('pending', 'shipped', 'delivered')), -- Статус доставки
    delivery_date TEXT -- Запланированная дата доставки
);


