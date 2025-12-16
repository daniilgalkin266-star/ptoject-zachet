-- Заказы, которые создают пользователи
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id), -- Кому принадлежит заказ
    status TEXT DEFAULT 'new' CHECK (status IN ('new', 'pending', 'paid', 'approved', 'shipped', 'delivered', 'cancelled')), -- Статус заказа
    total_sum REAL DEFAULT 0, -- Общая сумма заказа
    created_at TEXT DEFAULT CURRENT_TIMESTAMP -- Дата создания
);

