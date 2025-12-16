-- Записи об оплатах заказов
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id), -- Какому заказу соответствует
    amount REAL NOT NULL, -- Сумма оплаты
    method TEXT CHECK (method IN ('card', 'cash')), -- Способ оплаты
    paid_at TEXT DEFAULT CURRENT_TIMESTAMP -- Дата и время оплаты
);


