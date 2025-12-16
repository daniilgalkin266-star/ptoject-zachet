from telebot import TeleBot
from config import BOT_TOKEN, ADMIN_ID
import keyboards
import services
import db

# Проверка токена
if not BOT_TOKEN or BOT_TOKEN == "YOUR_TOKEN_HERE":
    print("ОШИБКА: Не указан токен бота в config.py!")
    print("Получите токен у @BotFather в Telegram и укажите его в config.py")
    exit(1)

bot = TeleBot(BOT_TOKEN)

def is_admin(user_id):
    """Проверка, является ли пользователь администратором"""
    return user_id == ADMIN_ID

# Инициализация БД при запуске
print("Инициализация базы данных...")
try:
    db.init_db()
    print("База данных инициализирована успешно")
except Exception as e:
    print(f"Ошибка при инициализации БД: {e}")
    import traceback
    traceback.print_exc()

@bot.message_handler(commands=["start"])
def start(message):
    try:
        print(f"[LOG] Получена команда /start от пользователя {message.from_user.id}")
        user_id = services.get_or_create_user(message.from_user.id, message.from_user.first_name)
        bot.send_message(
            message.chat.id,
            "Добро пожаловать!",
            reply_markup=keyboards.main_menu()
        )
    except Exception as e:
        print(f"Ошибка в start: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, "Произошла ошибка. Попробуйте позже.")

@bot.message_handler(func=lambda message: message.text and message.text.strip() == "Каталог")
def show_catalog(message):
    try:
        print(f"[LOG] Получено сообщение 'Каталог' от пользователя {message.from_user.id}")
        products = services.get_products_list()
        print(f"[LOG] Получено товаров: {len(products) if products else 0}")
        if not products:
            bot.send_message(message.chat.id, "Каталог пуст.")
            return
        
        text = "📚 Каталог репетиторов:\n\n"
        for product in products:
            text += f"• {product[1]} - {product[2]}₽\n"
            if product[3]:
                # Извлекаем длительность из описания, если есть
                description = product[3]
                if "Длительность урока:" in description:
                    duration = description.split("Длительность урока:")[1].strip().split(".")[0]
                    text += f"  ⏱ {duration}\n"
                    # Показываем только краткое описание (до "Длительность урока")
                    short_desc = description.split("Длительность урока:")[0].strip()
                    if len(short_desc) > 80:
                        short_desc = short_desc[:77] + "..."
                    text += f"  {short_desc}\n"
            text += "\n"
        
        bot.send_message(
            message.chat.id,
            text,
            reply_markup=keyboards.catalog_keyboard(products)
        )
        print("[LOG] Каталог отправлен успешно")
    except Exception as e:
        print(f"Ошибка в show_catalog: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, f"Произошла ошибка: {e}")

@bot.message_handler(func=lambda message: message.text and message.text.strip() == "Корзина")
def show_cart(message):
    try:
        print(f"[LOG] Получено сообщение 'Корзина' от пользователя {message.from_user.id}")
        user_id = services.get_or_create_user(message.from_user.id)
        order_items = services.get_current_order(user_id)
        
        if not order_items:
            bot.send_message(message.chat.id, "Ваша корзина пуста.")
            return
        
        total = services.get_current_order_total(user_id)
        text = "🛒 Ваша корзина:\n\n"
        for item in order_items:
            text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
        text += f"\n💰 Итого: {total}₽"
        
        bot.send_message(
            message.chat.id,
            text,
            reply_markup=keyboards.cart_keyboard(order_items)
        )
    except Exception as e:
        print(f"Ошибка в show_cart: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, f"Произошла ошибка: {e}")

@bot.message_handler(func=lambda message: message.text and message.text.strip() == "Оформить заказ")
def create_order_handler(message):
    try:
        print(f"[LOG] Получено сообщение 'Оформить заказ' от пользователя {message.from_user.id}")
        user_id = services.get_or_create_user(message.from_user.id)
        order_items = services.get_current_order(user_id)
        
        if not order_items:
            bot.send_message(message.chat.id, "Ваша корзина пуста. Добавьте товары в корзину.")
            return
        
        # Если репетиторов 2 или больше, предлагаем выбрать для оплаты
        if len(order_items) >= 2:
            total = services.get_current_order_total(user_id)
            text = f"✅ Заказ оформлен!\n💰 Общая сумма: {total}₽\n\n"
            text += "В корзине несколько репетиторов. Выберите, какого репетитора хотите оплатить:"
            bot.send_message(
                message.chat.id,
                text,
                reply_markup=keyboards.select_tutor_keyboard(order_items)
            )
        else:
            # Если один репетитор, сразу оформляем заказ
            order_id = services.create_order(user_id)
            if order_id:
                # Получаем сумму из созданного заказа
                order = db.fetchone("SELECT total_sum FROM orders WHERE id = ?", (order_id,))
                total = order[0] if order else 0
                bot.send_message(
                    message.chat.id,
                    f"✅ Заказ #{order_id} оформлен!\n💰 Сумма: {total}₽\n\nВыберите способ оплаты:",
                    reply_markup=keyboards.payment_method_keyboard()
                )
            else:
                bot.send_message(message.chat.id, "Ошибка при оформлении заказа.")
    except Exception as e:
        print(f"Ошибка в create_order_handler: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, f"Произошла ошибка: {e}")

@bot.message_handler(func=lambda message: message.text and message.text.strip() == "Поддержка")
def support_handler(message):
    """Обработчик кнопки Поддержка"""
    try:
        print(f"[LOG] Получено сообщение 'Поддержка' от пользователя {message.from_user.id}")
        support_text = """🆘 Поддержка

Если у вас возникли вопросы или проблемы, мы всегда готовы помочь!

📞 Свяжитесь с нами:
👤 @rich_galka

Мы ответим вам в ближайшее время.

Часто задаваемые вопросы:
• Как оформить заказ? - Выберите репетитора в каталоге, добавьте в корзину и оформите заказ
• Как оплатить? - После оформления заказа выберите способ оплаты (карта или наличные)
• Когда будет одобрен заказ? - Администратор рассмотрит ваш заказ после оплаты
• Как узнать статус заказа? - После оплаты вы получите уведомление о статусе заказа"""
        
        bot.send_message(
            message.chat.id,
            support_text,
            reply_markup=keyboards.main_menu()
        )
    except Exception as e:
        print(f"Ошибка в support_handler: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, f"Произошла ошибка: {e}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("product_"))
def product_detail(call):
    product_id = int(call.data.split("_")[1])
    product = services.get_product_by_id(product_id)
    
    if not product:
        bot.answer_callback_query(call.id, "Товар не найден")
        return
    
    user_id = services.get_or_create_user(call.from_user.id)
    in_cart = services.is_product_in_cart(user_id, product_id)
    
    text = f"📦 {product[1]}\n💰 Цена: {product[2]}₽\n"
    if product[3]:
        description = product[3]
        # Извлекаем длительность из описания
        if "Длительность урока:" in description:
            duration = description.split("Длительность урока:")[1].strip().split(".")[0]
            text += f"⏱ Длительность урока: {duration}\n"
            # Убираем информацию о длительности из основного описания
            description = description.split("Длительность урока:")[0].strip()
        text += f"\n{description}\n"
    text += f"\n📊 Свободных репетиторов: {product[4]}"
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=keyboards.product_keyboard(product_id, in_cart)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("add_"))
def add_to_cart(call):
    product_id = int(call.data.split("_")[1])
    user_id = services.get_or_create_user(call.from_user.id)
    
    if services.add_order_item(user_id, product_id):
        bot.answer_callback_query(call.id, "Товар добавлен в корзину!")
        # Обновляем клавиатуру
        in_cart = services.is_product_in_cart(user_id, product_id)
        bot.edit_message_reply_markup(
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboards.product_keyboard(product_id, in_cart)
        )
    else:
        bot.answer_callback_query(call.id, "Ошибка при добавлении товара")

@bot.callback_query_handler(func=lambda call: call.data.startswith("remove_"))
def remove_from_cart(call):
    if call.data.startswith("remove_item_"):
        item_id = int(call.data.split("_")[2])
        user_id = services.get_or_create_user(call.from_user.id)
        if services.remove_order_item(user_id, item_id):
            bot.answer_callback_query(call.id, "Товар удалён из корзины")
            # Обновляем корзину
            order_items = services.get_current_order(user_id)
            if not order_items:
                bot.edit_message_text(
                    "Ваша корзина пуста.",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboards.cart_keyboard([])
                )
            else:
                total = services.get_current_order_total(user_id)
                text = "🛒 Ваша корзина:\n\n"
                for item in order_items:
                    text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                text += f"\n💰 Итого: {total}₽"
                bot.edit_message_text(
                    text,
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboards.cart_keyboard(order_items)
                )
        else:
            bot.answer_callback_query(call.id, "Ошибка при удалении товара")
    else:
        # Удаление из карточки товара
        product_id = int(call.data.split("_")[1])
        user_id = services.get_or_create_user(call.from_user.id)
        if services.remove_order_item_by_product(user_id, product_id):
            bot.answer_callback_query(call.id, "Товар удалён из корзины")
            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboards.product_keyboard(product_id, False)
            )
        else:
            bot.answer_callback_query(call.id, "Ошибка при удалении товара")

@bot.callback_query_handler(func=lambda call: call.data == "catalog")
def back_to_catalog(call):
    products = services.get_products_list()
    if not products:
        bot.edit_message_text("Каталог пуст.", call.message.chat.id, call.message.message_id)
        return
    
    text = "📚 Каталог репетиторов:\n\n"
    for product in products:
        text += f"• {product[1]} - {product[2]}₽\n"
        if product[3]:
            description = product[3]
            if "Длительность урока:" in description:
                duration = description.split("Длительность урока:")[1].strip().split(".")[0]
                text += f"  ⏱ {duration}\n"
                # Показываем только краткое описание
                short_desc = description.split("Длительность урока:")[0].strip()
                if len(short_desc) > 80:
                    short_desc = short_desc[:77] + "..."
                text += f"  {short_desc}\n"
        text += "\n"
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=keyboards.catalog_keyboard(products)
    )

@bot.callback_query_handler(func=lambda call: call.data == "back_to_menu")
def back_to_menu(call):
    bot.edit_message_text(
        "Главное меню",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=None
    )
    bot.send_message(
        call.message.chat.id,
        "Выберите действие:",
        reply_markup=keyboards.main_menu()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_tutor_"))
def select_tutor_for_payment(call):
    """Обработчик выбора репетитора для оплаты"""
    try:
        item_id = int(call.data.split("_")[2])
        user_id = services.get_or_create_user(call.from_user.id)
        
        # Создаём заказ для выбранного репетитора
        order_id = services.create_order_for_tutor(user_id, item_id)
        if not order_id:
            bot.answer_callback_query(call.id, "Ошибка при создании заказа")
            return
        
        # Получаем сумму заказа и информацию о репетиторе из нового заказа
        order_info = db.fetchone(
            """SELECT o.total_sum, p.name 
               FROM orders o
               JOIN order_items oi ON o.id = oi.order_id
               JOIN products p ON oi.product_id = p.id
               WHERE o.id = ?""",
            (order_id,)
        )
        
        if not order_info:
            bot.answer_callback_query(call.id, "Ошибка при получении информации о заказе")
            return
        
        total = order_info[0]
        tutor_name = order_info[1]
        
        bot.edit_message_text(
            f"✅ Заказ #{order_id} оформлен!\n📚 Репетитор: {tutor_name}\n💰 Сумма: {total}₽\n\nВыберите способ оплаты:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboards.payment_method_keyboard()
        )
    except Exception as e:
        print(f"Ошибка в select_tutor_for_payment: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка при оформлении заказа")

@bot.callback_query_handler(func=lambda call: call.data.startswith("payment_"))
def payment_handler(call):
    method = "card" if call.data == "payment_card" else "cash"
    # Находим последний заказ со статусом pending
    user_id = services.get_or_create_user(call.from_user.id)
    orders = services.get_order_details(user_id)
    pending_order = next((o for o in orders if o[1] == 'pending'), None)
    
    if not pending_order:
        bot.answer_callback_query(call.id, "Нет заказа для оплаты")
        return
    
    order_id = pending_order[0]
    if services.create_payment(order_id, method):
        method_text = "💳 Карта" if method == "card" else "💵 Наличные"
        bot.edit_message_text(
            f"✅ Оплата успешно оформлена!\n{method_text}\n\n"
            f"⏳ Ваш заказ находится в обработке.\n"
            f"Пожалуйста, выберите дату занятия (18.12–30.12).",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboards.lesson_dates_keyboard()
        )
        
        # Отправляем уведомление администратору о новом заказе
        try:
            admin_id = ADMIN_ID
            order_info = services.get_order_details_for_admin(order_id)
            if order_info:
                items = services.get_order_items_by_order_id(order_id)
                admin_text = f"🔔 Новый заказ!\n\n"
                admin_text += f"📋 Заказ #{order_id}\n"
                admin_text += f"💰 Сумма: {order_info[2]}₽\n"
                admin_text += f"👤 Клиент: {order_info[4] or 'Без имени'}\n"
                admin_text += f"📱 Telegram ID: {order_info[5] or 'Не указан'}\n"
                admin_text += f"💳 Оплата: {method_text}\n\n"
                admin_text += "Репетиторы:\n"
                for item in items:
                    admin_text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                admin_text += f"\nИспользуйте /apanel для просмотра и обработки заказа."
                bot.send_message(admin_id, admin_text)
        except Exception as e:
            print(f"Ошибка при отправке уведомления администратору: {e}")
    else:
        bot.answer_callback_query(call.id, "Ошибка при оформлении оплаты")


@bot.callback_query_handler(func=lambda call: call.data.startswith("lesson_date_"))
def lesson_date_handler(call):
    """Обработчик выбора даты занятия (18.12–30.12)"""
    try:
        date_code = call.data.split("lesson_date_")[1]  # формат 18_12
        date_str = date_code.replace("_", ".")          # 18.12

        user_id = services.get_or_create_user(call.from_user.id)
        orders = services.get_order_details(user_id)
        paid_order = next((o for o in orders if o[1] == 'paid'), None)

        if not paid_order:
            bot.answer_callback_query(call.id, "Нет оплаченного заказа")
            return

        order_id = paid_order[0]

        bot.edit_message_text(
            f"Вы выбрали дату занятия: {date_str}.\nТеперь введите адрес вашего дома:",
            call.message.chat.id,
            call.message.message_id
        )
        bot.register_next_step_handler(call.message, process_delivery_address_with_date, order_id, date_str)
    except Exception as e:
        print(f"Ошибка в lesson_date_handler: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка при выборе даты")


def process_delivery_address_with_date(message, order_id, date_str):
    """Сохранение адреса и выбранной даты занятия"""
    address = message.text
    if services.set_delivery_info(order_id, address, date_str):
        bot.send_message(
            message.chat.id,
            f"✅ Дата занятия и адрес сохранены:\n📅 {date_str}\n🏠 {address}",
            reply_markup=keyboards.main_menu()
        )
    else:
        bot.send_message(message.chat.id, "Ошибка при сохранении данных.")

@bot.message_handler(commands=["apanel"])
def admin_panel(message):
    """Админ-панель"""
    try:
        user_id = message.from_user.id
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет доступа к админ-панели.")
            return
        
        print(f"[LOG] Админ-панель открыта пользователем {user_id}")
        bot.send_message(
            message.chat.id,
            "🔐 Админ-панель\n\nВыберите действие:",
            reply_markup=keyboards.admin_panel_keyboard()
        )
    except Exception as e:
        print(f"Ошибка в admin_panel: {e}")
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, f"Произошла ошибка: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_show_orders")
def admin_show_orders(call):
    """Показать список заказов для админа"""
    try:
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "Нет доступа")
            return
        
        orders = services.get_all_orders_for_admin()
        if not orders:
            bot.edit_message_text(
                "📋 Нет заказов для обработки.",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboards.admin_panel_keyboard()
            )
            return
        
        text = "📋 Заказы в обработке (ожидают одобрения):\n\n"
        for order in orders:
            text += f"Заказ #{order[0]} - ✅ Оплачен\n"
            text += f"Сумма: {order[2]}₽ | Клиент: {order[4] or 'Без имени'}\n"
            text += f"Дата: {order[3]}\n\n"
        
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboards.admin_orders_keyboard(orders)
            )
        except Exception as edit_error:
            # Игнорируем ошибку "message is not modified"
            if "message is not modified" not in str(edit_error).lower():
                raise edit_error
    except Exception as e:
        print(f"Ошибка в admin_show_orders: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка при загрузке заказов")

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_order_"))
def admin_order_detail(call):
    """Детали заказа для админа"""
    try:
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "Нет доступа")
            return
        
        order_id = int(call.data.split("_")[2])
        order = services.get_order_details_for_admin(order_id)
        
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        
        items = services.get_order_items_by_order_id(order_id)
        status_text = {
            'new': '🛒 Корзина',
            'pending': '⏳ Ожидает оплаты',
            'paid': '✅ Оплачен',
            'approved': '👍 Одобрен',
            'shipped': '🚚 Отправлен',
            'delivered': '📦 Доставлен',
            'cancelled': '❌ Отменён'
        }
        
        text = f"📋 Заказ #{order[0]}\n"
        text += f"Статус: {status_text.get(order[1], order[1])}\n"
        text += f"Сумма: {order[2]}₽\n"
        text += f"Дата: {order[3]}\n"
        text += f"Клиент: {order[4] or 'Без имени'}\n"
        text += f"Telegram ID: {order[5] or 'Не указан'}\n\n"
        
        text += "Репетиторы:\n"
        for item in items:
            text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
        
        if order[6]:  # payment method
            text += f"\n💳 Оплата: {order[6]} ({order[7]}₽)"
        
        if order[9]:  # delivery address
                text += f"\n🏠 Адрес: {order[9]}"
        
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboards.admin_order_actions_keyboard(order_id, order[1])
            )
        except Exception as edit_error:
            # Игнорируем ошибку "message is not modified"
            if "message is not modified" not in str(edit_error).lower():
                raise edit_error
    except Exception as e:
        print(f"Ошибка в admin_order_detail: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка при загрузке заказа")

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_approve_"))
def admin_approve_order(call):
    """Одобрить заказ"""
    try:
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "Нет доступа")
            return
        
        order_id = int(call.data.split("_")[2])
        if services.approve_order(order_id):
            bot.answer_callback_query(call.id, "Заказ одобрен")
            
            # Отправляем уведомление клиенту
            client_telegram_id = services.get_user_telegram_id_by_order(order_id)
            if client_telegram_id:
                try:
                    order_info = services.get_order_details_for_admin(order_id)
                    items = services.get_order_items_by_order_id(order_id)
                    text = f"✅ Ваш заказ #{order_id} одобрен!\n\n"
                    text += f"💰 Сумма: {order_info[2]}₽\n\n"
                    text += "Репетиторы:\n"
                    for item in items:
                        text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                    bot.send_message(client_telegram_id, text)
                except Exception as e:
                    print(f"Ошибка при отправке уведомления клиенту: {e}")
            
            # Обновляем информацию о заказе
            order = services.get_order_details_for_admin(order_id)
            if order:
                items = services.get_order_items_by_order_id(order_id)
                status_text = {
                    'new': '🛒 Корзина',
                    'pending': '⏳ Ожидает оплаты',
                    'paid': '✅ Оплачен',
                    'approved': '👍 Одобрен',
                    'shipped': '🚚 Отправлен',
                    'delivered': '📦 Доставлен',
                    'cancelled': '❌ Отменён'
                }
                
                text = f"📋 Заказ #{order[0]}\n"
                text += f"Статус: {status_text.get(order[1], order[1])}\n"
                text += f"Сумма: {order[2]}₽\n"
                text += f"Дата: {order[3]}\n"
                text += f"Клиент: {order[4] or 'Без имени'}\n\n"
                
                text += "Репетиторы:\n"
                for item in items:
                    text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                
                try:
                    bot.edit_message_text(
                        text,
                        call.message.chat.id,
                        call.message.message_id,
                        reply_markup=keyboards.admin_order_actions_keyboard(order_id, order[1])
                    )
                except Exception as edit_error:
                    # Игнорируем ошибку "message is not modified"
                    if "message is not modified" not in str(edit_error).lower():
                        raise edit_error
        else:
            bot.answer_callback_query(call.id, "Не удалось одобрить заказ")
    except Exception as e:
        print(f"Ошибка в admin_approve_order: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка")

@bot.callback_query_handler(func=lambda call: call.data.startswith("admin_cancel_"))
def admin_cancel_order(call):
    """Отменить заказ администратором"""
    try:
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "Нет доступа")
            return
        
        order_id = int(call.data.split("_")[2])
        if services.cancel_order_admin(order_id):
            bot.answer_callback_query(call.id, "Заказ отменён")
            
            # Отправляем уведомление клиенту
            client_telegram_id = services.get_user_telegram_id_by_order(order_id)
            if client_telegram_id:
                try:
                    order_info = services.get_order_details_for_admin(order_id)
                    items = services.get_order_items_by_order_id(order_id)
                    text = f"❌ Ваш заказ #{order_id} отменён администратором.\n\n"
                    text += f"💰 Сумма: {order_info[2]}₽\n\n"
                    text += "Репетиторы:\n"
                    for item in items:
                        text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                    text += "\nЕсли у вас есть вопросы, обратитесь в поддержку."
                    bot.send_message(client_telegram_id, text)
                except Exception as e:
                    print(f"Ошибка при отправке уведомления клиенту: {e}")
            
            # Обновляем информацию о заказе
            order = services.get_order_details_for_admin(order_id)
            if order:
                items = services.get_order_items_by_order_id(order_id)
                status_text = {
                    'new': '🛒 Корзина',
                    'pending': '⏳ Ожидает оплаты',
                    'paid': '✅ Оплачен',
                    'approved': '👍 Одобрен',
                    'shipped': '🚚 Отправлен',
                    'delivered': '📦 Доставлен',
                    'cancelled': '❌ Отменён'
                }
                
                text = f"📋 Заказ #{order[0]}\n"
                text += f"Статус: {status_text.get(order[1], order[1])}\n"
                text += f"Сумма: {order[2]}₽\n"
                text += f"Дата: {order[3]}\n"
                text += f"Клиент: {order[4] or 'Без имени'}\n\n"
                
                text += "Репетиторы:\n"
                for item in items:
                    text += f"• {item[1]} x{item[2]} = {item[4]}₽\n"
                
                try:
                    bot.edit_message_text(
                        text,
                        call.message.chat.id,
                        call.message.message_id,
                        reply_markup=keyboards.admin_order_actions_keyboard(order_id, order[1])
                    )
                except Exception as edit_error:
                    # Игнорируем ошибку "message is not modified"
                    if "message is not modified" not in str(edit_error).lower():
                        raise edit_error
        else:
            bot.answer_callback_query(call.id, "Не удалось отменить заказ")
    except Exception as e:
        print(f"Ошибка в admin_cancel_order: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Ошибка")

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    """Обработчик для всех остальных сообщений"""
    try:
        if message.text:
            print(f"[LOG] Получено неизвестное сообщение: '{message.text}' от пользователя {message.from_user.id}")
        bot.send_message(
            message.chat.id,
            "Используйте кнопки меню для навигации.",
            reply_markup=keyboards.main_menu()
        )
    except Exception as e:
        print(f"Ошибка в handle_all_messages: {e}")
        import traceback
        traceback.print_exc()

# Логирование будет в каждом обработчике

if __name__ == "__main__":
    try:
        print("Запуск бота...")
        # Проверяем, что бот доступен
        bot_info = bot.get_me()
        print(f"Бот успешно запущен: @{bot_info.username}")
        print("Ожидание сообщений...")
        print("Обработчики зарегистрированы:")
        print("- /start")
        print("- /apanel (админ-панель)")
        print("- Каталог")
        print("- Корзина")
        print("- Оформить заказ")
        bot.polling(none_stop=True, interval=0, timeout=20)
    except KeyboardInterrupt:
        print("\nБот остановлен пользователем")
    except Exception as e:
        print(f"ОШИБКА при запуске бота: {e}")
        import traceback
        traceback.print_exc()
        print("\nВозможные причины:")
        print("1. Неверный токен бота - проверьте config.py")
        print("2. Нет подключения к интернету")
        print("3. Токен был отозван - получите новый у @BotFather")
        exit(1)

