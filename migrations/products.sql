-- Товары, которые можно заказать
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, -- Название товара
    description TEXT, -- Описание товара
    price REAL NOT NULL, -- Цена за единицу
    stock INTEGER DEFAULT 0, -- Количество на складе
    is_active INTEGER DEFAULT 1 -- Активность (1=доступен, 0=нет)
);


