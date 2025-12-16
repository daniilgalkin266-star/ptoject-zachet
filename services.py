import db
from datetime import datetime

def get_products_list():
    """Возвращает товары из таблицы products"""
    return db.fetchall("SELECT id, name, price, description, stock FROM products WHERE is_active = 1")

def get_product_by_id(product_id):
    """Получить товар по ID"""
    return db.fetchone("SELECT id, name, price, description, stock FROM products WHERE id = ?", (product_id,))

def get_or_create_user(telegram_id, name=None):
    """Получить или создать пользователя"""
    user = db.fetchone("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
    if not user:
        db.execute(
            "INSERT INTO users (telegram_id, name, created_at) VALUES (?, ?, ?)",
            (telegram_id, name, datetime.now().isoformat())
        )
        user = db.fetchone("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
    return user[0]

def get_current_order_id(user_id):
    """Получить ID текущего заказа со статусом new"""
    order = db.fetchone("SELECT id FROM orders WHERE user_id = ? AND status = 'new'", (user_id,))
    if not order:
        # Создаём новый заказ со статусом new
        db.execute(
            "INSERT INTO orders (user_id, status, total_sum, created_at) VALUES (?, 'new', 0, ?)",
            (user_id, datetime.now().isoformat())
        )
        order = db.fetchone("SELECT id FROM orders WHERE user_id = ? AND status = 'new'", (user_id,))
    return order[0]

def add_order_item(user_id, product_id, quantity=1):
    """Добавляет товар в order_items или увеличивает quantity, если товар уже есть в корзине"""
    order_id = get_current_order_id(user_id)
    
    # Проверяем, есть ли уже этот товар в корзине
    existing_item = db.fetchone(
        "SELECT id, quantity FROM order_items WHERE order_id = ? AND product_id = ?",
        (order_id, product_id)
    )
    
    product = get_product_by_id(product_id)
    if not product:
        return False
    
    price_per_item = product[2]
    
    if existing_item:
        # Увеличиваем quantity
        new_quantity = existing_item[1] + quantity
        db.execute(
            "UPDATE order_items SET quantity = ?, total_price = ? WHERE id = ?",
            (new_quantity, new_quantity * price_per_item, existing_item[0])
        )
    else:
        # Создаём новую запись
        total_price = quantity * price_per_item
        db.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, price_per_item, total_price) VALUES (?, ?, ?, ?, ?)",
            (order_id, product_id, quantity, price_per_item, total_price)
        )
    
    # Пересчитываем total_sum в orders
    recalculate_order_total(order_id)
    return True

def remove_order_item(user_id, item_id):
    """Удаляет запись из order_items, пересчитывает total_sum в orders"""
    item = db.fetchone("SELECT order_id FROM order_items WHERE id = ?", (item_id,))
    if not item:
        return False
    
    order_id = item[0]
    # Проверяем, что заказ принадлежит пользователю и имеет статус new
    order = db.fetchone("SELECT id FROM orders WHERE id = ? AND user_id = ? AND status = 'new'", (order_id, user_id))
    if not order:
        return False
    
    db.execute("DELETE FROM order_items WHERE id = ?", (item_id,))
    recalculate_order_total(order_id)
    return True

def remove_order_item_by_product(user_id, product_id):
    """Удаляет товар из корзины по product_id"""
    order_id = get_current_order_id(user_id)
    item = db.fetchone(
        "SELECT id FROM order_items WHERE order_id = ? AND product_id = ?",
        (order_id, product_id)
    )
    if not item:
        return False
    return remove_order_item(user_id, item[0])

def recalculate_order_total(order_id):
    """Пересчитывает total_sum заказа"""
    total = db.fetchone("SELECT COALESCE(SUM(total_price), 0) FROM order_items WHERE order_id = ?", (order_id,))
    db.execute("UPDATE orders SET total_sum = ? WHERE id = ?", (total[0] if total else 0, order_id))

def get_current_order(user_id):
    """Возвращает все order_items со статусом new"""
    order_id = get_current_order_id(user_id)
    return db.fetchall(
        """SELECT oi.id, p.name, oi.quantity, oi.price_per_item, oi.total_price 
           FROM order_items oi 
           JOIN products p ON oi.product_id = p.id 
           WHERE oi.order_id = ?""",
        (order_id,)
    )

def get_current_order_total(user_id):
    """Получить общую сумму текущего заказа"""
    order_id = get_current_order_id(user_id)
    order = db.fetchone("SELECT total_sum FROM orders WHERE id = ?", (order_id,))
    return order[0] if order else 0

def is_product_in_cart(user_id, product_id):
    """Проверяет, есть ли товар в корзине пользователя"""
    order_id = get_current_order_id(user_id)
    existing_item = db.fetchone(
        "SELECT id FROM order_items WHERE order_id = ? AND product_id = ?",
        (order_id, product_id)
    )
    return existing_item is not None

def create_order(user_id):
    """Подтверждает заказ, фиксирует total_sum и меняет статус заказа с new → pending"""
    order_id = get_current_order_id(user_id)
    order_items = db.fetchall("SELECT id FROM order_items WHERE order_id = ?", (order_id,))
    
    if not order_items:
        return None
    
    # Пересчитываем сумму перед изменением статуса
    recalculate_order_total(order_id)
    
    db.execute("UPDATE orders SET status = 'pending' WHERE id = ?", (order_id,))
    return order_id

def create_order_for_tutor(user_id, item_id):
    """Создаёт заказ только для выбранного репетитора"""
    # Получаем информацию о товаре
    item = db.fetchone(
        """SELECT oi.order_id, oi.product_id, oi.quantity, oi.price_per_item, oi.total_price
           FROM order_items oi WHERE oi.id = ?""",
        (item_id,)
    )
    if not item:
        return None
    
    # Проверяем, что товар принадлежит текущей корзине пользователя
    order_id = item[0]
    order = db.fetchone("SELECT id, user_id FROM orders WHERE id = ? AND user_id = ? AND status = 'new'", (order_id, user_id))
    if not order:
        return None
    
    total_price = item[4]  # total_price из order_item
    
    # Создаём новый заказ для этого репетитора
    new_order_id = db.execute(
        "INSERT INTO orders (user_id, status, total_sum, created_at) VALUES (?, 'pending', ?, ?)",
        (user_id, total_price, datetime.now().isoformat())
    )
    
    # Создаём order_item для нового заказа
    db.execute(
        "INSERT INTO order_items (order_id, product_id, quantity, price_per_item, total_price) VALUES (?, ?, ?, ?, ?)",
        (new_order_id, item[1], item[2], item[3], total_price)
    )
    
    return new_order_id

def create_payment(order_id, method):
    """Добавляет запись в payments и меняет статус заказа с pending → paid"""
    order = db.fetchone("SELECT id, total_sum FROM orders WHERE id = ? AND status = 'pending'", (order_id,))
    if not order:
        return False
    
    amount = order[1]
    db.execute(
        "INSERT INTO payments (order_id, amount, method, paid_at) VALUES (?, ?, ?, ?)",
        (order_id, amount, method, datetime.now().isoformat())
    )
    db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
    return True

def set_delivery_info(order_id, address, delivery_date=None):
    """Создаёт запись в таблице delivery для текущего заказа"""
    # Проверяем, нет ли уже записи о доставке
    existing = db.fetchone("SELECT id FROM delivery WHERE order_id = ?", (order_id,))
    if existing:
        db.execute(
            "UPDATE delivery SET address = ?, delivery_date = ? WHERE order_id = ?",
            (address, delivery_date, order_id)
        )
    else:
        db.execute(
            "INSERT INTO delivery (order_id, address, delivery_status, delivery_date) VALUES (?, ?, 'pending', ?)",
            (order_id, address, delivery_date)
        )
    return True

def get_order_details(user_id):
    """Возвращает полную информацию о заказах пользователя"""
    return db.fetchall(
        """SELECT o.id, o.status, o.total_sum, o.created_at,
                  GROUP_CONCAT(p.name || ' x' || oi.quantity) as items,
                  py.method, py.amount, py.paid_at,
                  d.address, d.delivery_status, d.delivery_date
           FROM orders o
           LEFT JOIN order_items oi ON o.id = oi.order_id
           LEFT JOIN products p ON oi.product_id = p.id
           LEFT JOIN payments py ON o.id = py.order_id
           LEFT JOIN delivery d ON o.id = d.order_id
           WHERE o.user_id = ?
           GROUP BY o.id
           ORDER BY o.created_at DESC""",
        (user_id,)
    )

def get_order_by_id(order_id, user_id):
    """Получить детали конкретного заказа"""
    return db.fetchone(
        """SELECT o.id, o.status, o.total_sum, o.created_at,
                  py.method, py.amount, py.paid_at,
                  d.address, d.delivery_status, d.delivery_date
           FROM orders o
           LEFT JOIN payments py ON o.id = py.order_id
           LEFT JOIN delivery d ON o.id = d.order_id
           WHERE o.id = ? AND o.user_id = ?""",
        (order_id, user_id)
    )

def get_order_items_by_order_id(order_id):
    """Получить товары заказа"""
    return db.fetchall(
        """SELECT oi.id, p.name, oi.quantity, oi.price_per_item, oi.total_price
           FROM order_items oi
           JOIN products p ON oi.product_id = p.id
           WHERE oi.order_id = ?""",
        (order_id,)
    )

def delete_order(order_id, user_id):
    """Полностью удаляет заказ и все связанные с ним данные, только для заказов со статусом new или pending"""
    order = db.fetchone("SELECT status FROM orders WHERE id = ? AND user_id = ?", (order_id, user_id))
    if not order:
        return False
    
    status = order[0]
    if status not in ['new', 'pending']:
        return False
    
    # Удаляем связанные данные
    db.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
    db.execute("DELETE FROM payments WHERE order_id = ?", (order_id,))
    db.execute("DELETE FROM delivery WHERE order_id = ?", (order_id,))
    db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    return True

# Функции для админ-панели
def get_all_orders_for_admin():
    """Получить все заказы для админа (только оплаченные, ожидающие одобрения)"""
    return db.fetchall(
        """SELECT o.id, o.status, o.total_sum, o.created_at, u.name, u.telegram_id,
                  GROUP_CONCAT(p.name || ' x' || oi.quantity) as items
           FROM orders o
           LEFT JOIN users u ON o.user_id = u.id
           LEFT JOIN order_items oi ON o.id = oi.order_id
           LEFT JOIN products p ON oi.product_id = p.id
           WHERE o.status = 'paid'
           GROUP BY o.id
           ORDER BY o.created_at DESC"""
    )

def get_order_details_for_admin(order_id):
    """Получить детали заказа для админа"""
    return db.fetchone(
        """SELECT o.id, o.status, o.total_sum, o.created_at, u.name, u.telegram_id,
                  py.method, py.amount, py.paid_at,
                  d.address, d.delivery_status, d.delivery_date
           FROM orders o
           LEFT JOIN users u ON o.user_id = u.id
           LEFT JOIN payments py ON o.id = py.order_id
           LEFT JOIN delivery d ON o.id = d.order_id
           WHERE o.id = ?""",
        (order_id,)
    )

def approve_order(order_id):
    """Одобрить заказ (изменить статус на approved)"""
    order = db.fetchone("SELECT id, status FROM orders WHERE id = ?", (order_id,))
    if not order:
        return False
    if order[1] != 'paid':
        return False
    db.execute("UPDATE orders SET status = 'approved' WHERE id = ?", (order_id,))
    return True

def cancel_order_admin(order_id):
    """Отменить заказ администратором"""
    order = db.fetchone("SELECT id, status FROM orders WHERE id = ?", (order_id,))
    if not order:
        return False
    if order[1] in ['delivered', 'cancelled']:
        return False
    db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
    return True

def get_user_telegram_id_by_order(order_id):
    """Получить telegram_id пользователя по order_id"""
    result = db.fetchone(
        "SELECT u.telegram_id FROM orders o JOIN users u ON o.user_id = u.id WHERE o.id = ?",
        (order_id,)
    )
    return result[0] if result else None

