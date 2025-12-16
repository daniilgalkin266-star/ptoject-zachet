from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def main_menu():
    """Главное меню - Reply клавиатура"""
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("Каталог"))
    kb.add(KeyboardButton("Корзина"))
    kb.add(KeyboardButton("Оформить заказ"))
    kb.add(KeyboardButton("Поддержка"))
    return kb


def catalog_keyboard(products):
    """Inline клавиатура для каталога товаров"""
    kb = InlineKeyboardMarkup(row_width=1)
    for product in products:
        kb.add(InlineKeyboardButton(
            text=f"{product[1]} - {product[2]}₽",
            callback_data=f"product_{product[0]}"
        ))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def product_keyboard(product_id, in_cart: bool = False):
    """Inline клавиатура для товара"""
    kb = InlineKeyboardMarkup(row_width=2)
    if not in_cart:
        kb.add(InlineKeyboardButton("➕ В корзину", callback_data=f"add_{product_id}"))
    else:
        kb.add(InlineKeyboardButton("➖ Удалить из корзины", callback_data=f"remove_{product_id}"))
    kb.add(InlineKeyboardButton("◀️ Назад к каталогу", callback_data="catalog"))
    return kb


def cart_keyboard(order_items):
    """Inline клавиатура для корзины"""
    kb = InlineKeyboardMarkup(row_width=1)
    for item in order_items:
        kb.add(InlineKeyboardButton(
            text=f"❌ {item[1]} (x{item[2]})",
            callback_data=f"remove_item_{item[0]}"
        ))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def payment_method_keyboard():
    """Inline клавиатура для выбора способа оплаты"""
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("💳 Карта", callback_data="payment_card"))
    kb.add(InlineKeyboardButton("💵 Наличные", callback_data="payment_cash"))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def delivery_keyboard():
    """Inline клавиатура для доставки (старый вариант, если понадобится отдельно)"""
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("✅ Указать адрес вашего дома", callback_data="set_delivery"))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def select_tutor_keyboard(order_items):
    """Inline клавиатура для выбора репетитора для оплаты"""
    kb = InlineKeyboardMarkup(row_width=1)
    for item in order_items:
        kb.add(InlineKeyboardButton(
            text=f"📚 {item[1]} - {item[4]}₽",
            callback_data=f"pay_tutor_{item[0]}"
        ))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def lesson_dates_keyboard():
    """Клавиатура выбора даты занятия (18.12–30.12)"""
    kb = InlineKeyboardMarkup(row_width=3)
    buttons = []
    for day in range(18, 31):
        text = f"{day:02d}.12"
        data = f"lesson_date_{day:02d}_12"
        buttons.append(InlineKeyboardButton(text, callback_data=data))
    # добавляем кнопки по 3 в ряд
    for i in range(0, len(buttons), 3):
        kb.row(*buttons[i:i + 3])
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def admin_panel_keyboard():
    """Клавиатура для админ-панели"""
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("📋 Показать заказы", callback_data="admin_show_orders"))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def admin_orders_keyboard(orders):
    """Клавиатура со списком заказов для админа"""
    kb = InlineKeyboardMarkup(row_width=1)
    for order in orders:
        status_emoji = {
            'pending': '⏳',
            'paid': '✅',
            'approved': '👍',
            'cancelled': '❌'
        }
        emoji = status_emoji.get(order[1], '📋')
        kb.add(InlineKeyboardButton(
            text=f"{emoji} Заказ #{order[0]} - {order[1]} ({order[2]}₽) - {order[4] or 'Без имени'}",
            callback_data=f"admin_order_{order[0]}"
        ))
    kb.add(InlineKeyboardButton("🔄 Обновить", callback_data="admin_show_orders"))
    kb.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
    return kb


def admin_order_actions_keyboard(order_id, status):
    """Клавиатура действий с заказом для админа"""
    kb = InlineKeyboardMarkup(row_width=1)
    if status == 'paid':
        kb.add(InlineKeyboardButton("✅ Одобрить", callback_data=f"admin_approve_{order_id}"))
        kb.add(InlineKeyboardButton("❌ Отменить", callback_data=f"admin_cancel_{order_id}"))
    kb.add(InlineKeyboardButton("◀️ Назад к заказам", callback_data="admin_show_orders"))
    return kb

