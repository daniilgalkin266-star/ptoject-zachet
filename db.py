import sqlite3
from config import DB_PATH
import os

def get_connection():
    # Создаём директорию data, если её нет
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def fetchone(query, params=()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

def fetchall(query, params=()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

def execute(query, params=()):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        conn.commit()
        return cur.lastrowid

def executemany(query, params):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.executemany(query, params)
        conn.commit()

def init_db():
    """Инициализация БД: выполнение всех миграций"""
    migrations_dir = "migrations"
    if not os.path.exists(migrations_dir):
        return
    
    migration_files = [
        "users.sql",
        "products.sql",
        "orders.sql",
        "order_items.sql",
        "payments.sql",
        "delivery.sql"
    ]
    
    conn = get_connection()
    try:
        for migration_file in migration_files:
            file_path = os.path.join(migrations_dir, migration_file)
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    sql = f.read()
                    conn.executescript(sql)
        conn.commit()
        
        # Обновляем таблицу orders, если она уже существует (добавляем 'approved' в CHECK constraint)
        try:
            # Проверяем, существует ли таблица
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='orders'")
            if cur.fetchone():
                # Таблица существует, обновляем её
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS orders_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL REFERENCES users(id),
                        status TEXT DEFAULT 'new' CHECK (status IN ('new', 'pending', 'paid', 'approved', 'shipped', 'delivered', 'cancelled')),
                        total_sum REAL DEFAULT 0,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                cur.execute("INSERT INTO orders_new SELECT * FROM orders")
                cur.execute("DROP TABLE orders")
                cur.execute("ALTER TABLE orders_new RENAME TO orders")
                conn.commit()
        except Exception as e:
            print(f"Предупреждение при обновлении таблицы orders: {e}")
        
        # Загружаем тестовые данные из seed.sql
        seed_file = os.path.join(migrations_dir, "seed.sql")
        if os.path.exists(seed_file):
            with open(seed_file, 'r', encoding='utf-8') as f:
                sql = f.read()
                conn.executescript(sql)
            conn.commit()
            
            # Обновляем существующие товары (если база уже была создана)
            # Удаляем старые товары и добавляем новые
            try:
                cur = conn.cursor()
                cur.execute("DELETE FROM products")
                # Добавляем новые товары
                products_data = [
                    ('Математика', 'Индивидуальные занятия по математике. Подготовка к ЕГЭ, ОГЭ, помощь с домашними заданиями. Длительность урока: 60 минут', 1000.0, 3, 1),
                    ('Английский язык', 'Репетитор по английскому языку. Разговорная практика, грамматика, подготовка к экзаменам. Длительность урока: 90 минут', 1500.0, 2, 1),
                    ('Физика', 'Углубленное изучение физики. Решение задач, подготовка к олимпиадам и экзаменам. Длительность урока: 60 минут', 1200.0, 2, 1),
                    ('Химия', 'Индивидуальные занятия по химии. Теория и практика, подготовка к ЕГЭ. Длительность урока: 90 минут', 1300.0, 2, 1),
                    ('Русский язык', 'Репетитор по русскому языку. Подготовка к сочинению, грамматика, орфография. Длительность урока: 60 минут', 1100.0, 3, 1),
                    ('История', 'Уроки истории России и всемирной истории. Подготовка к ЕГЭ, работа с датами и событиями. Длительность урока: 60 минут', 1000.0, 2, 1),
                    ('Биология', 'Изучение биологии с нуля. Подготовка к ЕГЭ, разбор сложных тем. Длительность урока: 90 минут', 1400.0, 2, 1),
                    ('Информатика', 'Программирование и информатика. Python, подготовка к ЕГЭ и олимпиадам. Длительность урока: 90 минут', 1600.0, 2, 1),
                    ('География', 'Репетитор по географии. Физическая и экономическая география, подготовка к экзаменам. Длительность урока: 60 минут', 1000.0, 2, 1),
                    ('Обществознание', 'Подготовка к ЕГЭ по обществознанию. Экономика, право, политика, социология. Длительность урока: 90 минут', 1200.0, 2, 1)
                ]
                cur.executemany(
                    "INSERT INTO products (name, description, price, stock, is_active) VALUES (?, ?, ?, ?, ?)",
                    products_data
                )
                conn.commit()
            except Exception as e:
                print(f"Предупреждение при обновлении товаров: {e}")
    finally:
        conn.close()

