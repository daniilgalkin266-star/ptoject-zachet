-- Хранятся данные клиентов
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE, -- Уникальный ID пользователя
    name TEXT, -- Имя клиента
    phone TEXT, -- Телефон (опционально)
    email TEXT UNIQUE, -- Электронная почта
    created_at TEXT DEFAULT CURRENT_TIMESTAMP -- Дата регистрации
);


