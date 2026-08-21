from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
import config


def main_menu_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🛒 Купить", callback_data="menu:buy")
    b.button(text="💸 Вернуть средства", callback_data="menu:refund")
    b.button(text="🆘 Поддержка", callback_data="menu:support")
    b.button(text="⭐ Оставить отзыв", callback_data="menu:review")
    b.button(text="📋 Список покупок", callback_data="menu:purchases")
    b.button(text="🗑 Сбросить список покупок", callback_data="menu:reset_purchases")
    b.adjust(2, 2, 2)
    return b.as_markup()


def cancel_kb(callback: str = "cancel") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="❌ Отмена", callback_data=callback)
    return b.as_markup()


def payment_kb(amount_oay: float) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="₿ Crypto", callback_data=f"pay:crypto:{amount_oay}")
    b.button(text="💳 Банковская карта", callback_data=f"pay:bank:{amount_oay}")
    b.button(text="🌐 Международные карты", callback_data=f"pay:intl:{amount_oay}")
    b.button(text="❌ Отмена", callback_data="cancel")
    b.adjust(1)
    return b.as_markup()


def confirm_purchase_kb(amount_oay: float, method: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Подтвердить покупку", callback_data=f"confirm:{amount_oay}:{method}")
    b.button(text="🔙 Назад", callback_data=f"pay_back:{amount_oay}")
    b.adjust(1)
    return b.as_markup()


def support_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📩 Связаться с поддержкой", url=config.SUPPORT_URL)
    b.button(text="🏠 Главное меню", callback_data="cancel")
    b.adjust(1)
    return b.as_markup()


def reviews_menu_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✍️ Оставить отзыв", callback_data="review:write")
    b.button(text="👀 Посмотреть отзывы", callback_data="review:list:0")
    b.button(text="📌 Мои отзывы", callback_data="review:mine")
    b.button(text="🏠 Главное меню", callback_data="cancel")
    b.adjust(1)
    return b.as_markup()


def review_action_kb(draft_id: int | None = None) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✏️ Редактировать отзыв", callback_data="review:edit")
    b.button(text="📤 Отправить отзыв", callback_data="review:submit")
    b.button(text="🔙 Вернуться назад", callback_data="menu:review")
    b.adjust(1)
    return b.as_markup()


def reviews_list_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if page == 0:
        b.button(text="🚪 Выйти", callback_data="menu:review")
    else:
        b.button(text="◀️ Назад", callback_data=f"review:list:{page - 1}")
    if page < total_pages - 1:
        b.button(text="▶️ Далее", callback_data=f"review:list:{page + 1}")
    b.adjust(2)
    return b.as_markup()


def purchases_list_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if page == 0:
        b.button(text="🚪 Выйти", callback_data="cancel")
    else:
        b.button(text="◀️ Назад", callback_data=f"purchases:page:{page - 1}")
    if page < total_pages - 1:
        b.button(text="▶️ Далее", callback_data=f"purchases:page:{page + 1}")
    b.adjust(2)
    return b.as_markup()


def refund_menu_kb(has_balance: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if has_balance:
        b.button(text="📝 Подать заявку на возврат", callback_data="refund:start")
    b.button(text="🏠 Главное меню", callback_data="cancel")
    b.adjust(1)
    return b.as_markup()


def admin_refund_kb(request_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Завершить возврат", callback_data=f"admin:refund_done:{request_id}")
    b.button(text="❌ Отклонить", callback_data=f"admin:refund_reject:{request_id}")
    b.adjust(2)
    return b.as_markup()


def refund_purchase_select_kb(purchases: list[dict]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in purchases:
        label = f"#{p['purchase_id']} | {p['amount_oay']} OAY | {p['price_rub']} ₽"
        b.button(text=label, callback_data=f"refund:select:{p['purchase_id']}")
    b.button(text="❌ Отмена", callback_data="cancel")
    b.adjust(1)
    return b.as_markup()
