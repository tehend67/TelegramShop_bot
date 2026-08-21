import math
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

import config
from bot import db
from bot.keyboards import (
    main_menu_kb, cancel_kb, payment_kb, confirm_purchase_kb,
    support_kb, reviews_menu_kb, review_action_kb, reviews_list_kb,
    purchases_list_kb, refund_menu_kb, admin_refund_kb, refund_purchase_select_kb
)

router = Router()


class BuyStates(StatesGroup):
    waiting_amount = State()


class RefundStates(StatesGroup):
    select_purchase = State()
    waiting_card = State()


class ReviewStates(StatesGroup):
    writing = State()
    editing = State()


_review_drafts: dict[int, str] = {}


def _calc_price(amount_oay: float, method: str) -> tuple[str, str]:
    rub = amount_oay * config.OAY_RUB
    uah = amount_oay * config.OAY_UAH
    usd = amount_oay * config.OAY_USD
    if method == "crypto":
        details = (
            f"💰 Сумма: <b>{usd:.4f} USDT</b>\n"
            f"📦 Кошелёк: <code>{config.CRYPTO_WALLET}</code>"
        )
    elif method == "bank":
        details = (
            f"💰 Сумма: <b>{rub:.2f} ₽</b>\n"
            f"💳 Карта: <code>{config.BANK_CARD}</code>"
        )
    else:
        details = (
            f"💰 Сумма: <b>{usd:.2f} $</b>\n"
            f"🌐 Карта: <code>{config.INTL_CARD}</code>"
        )
    return details, str(rub)


@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()
    user = msg.from_user
    await db.save_user(
        user.id,
        user.full_name,
        f"@{user.username}" if user.username else str(user.id)
    )
    await msg.answer(
        "👋 Добро пожаловать в <b>OAY Shop</b>!\n\n"
        "💎 Здесь вы можете купить виртуальную валюту <b>OAY</b>.\n"
        "Выберите действие ниже:",
        parse_mode="HTML",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "cancel")
async def cb_cancel(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text(
        "🏠 <b>Главное меню</b>\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=main_menu_kb()
    )
    await cb.answer()


@router.callback_query(F.data == "menu:buy")
async def cb_buy(cb: CallbackQuery, state: FSMContext):
    await state.set_state(BuyStates.waiting_amount)
    await cb.message.edit_text(
        "🛒 <b>Покупка OAY</b>\n\n"
        "Введите количество OAY, которое хотите купить.\n"
        "Пример: <code>10</code> | <code>50.5</code> | <code>100</code>\n\n"
        f"📊 Курс: <b>1 OAY = {config.OAY_RUB} ₽ / {config.OAY_UAH} ₴ / {config.OAY_USD} $</b>",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )
    await cb.answer()


@router.message(BuyStates.waiting_amount)
async def process_amount(msg: Message, state: FSMContext):
    text = msg.text.strip().replace(",", ".")
    try:
        amount = float(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await msg.answer(
            "❌ Неверный формат. Введите число больше 0.\nПример: <code>10</code> или <code>25.5</code>",
            parse_mode="HTML",
            reply_markup=cancel_kb()
        )
        return

    rub = amount * config.OAY_RUB
    uah = amount * config.OAY_UAH
    usd = amount * config.OAY_USD

    await state.clear()
    await msg.answer(
        f"💳 <b>Выберите способ оплаты</b>\n\n"
        f"🪙 Количество: <b>{amount} OAY</b>\n"
        f"🔸 Стоимость: <b>{rub:.2f} ₽</b> | <b>{uah:.2f} ₴</b> | <b>{usd:.4f} $</b>",
        parse_mode="HTML",
        reply_markup=payment_kb(amount)
    )


@router.callback_query(F.data.startswith("pay:"))
async def cb_payment(cb: CallbackQuery):
    _, method, amount_str = cb.data.split(":")
    amount = float(amount_str)
    details, _ = _calc_price(amount, method)
    method_names = {"crypto": "₿ Crypto", "bank": "💳 Банковская карта", "intl": "🌐 Международные карты"}

    await cb.message.edit_text(
        f"🧾 <b>Детали оплаты</b>\n\n"
        f"Способ: <b>{method_names[method]}</b>\n"
        f"Количество: <b>{amount} OAY</b>\n\n"
        f"{details}\n\n"
        "После оплаты нажмите кнопку <b>«Подтвердить покупку»</b>.",
        parse_mode="HTML",
        reply_markup=confirm_purchase_kb(amount, method)
    )
    await cb.answer()


@router.callback_query(F.data.startswith("pay_back:"))
async def cb_pay_back(cb: CallbackQuery):
    amount = float(cb.data.split(":")[1])
    rub = amount * config.OAY_RUB
    uah = amount * config.OAY_UAH
    usd = amount * config.OAY_USD
    await cb.message.edit_text(
        f"💳 <b>Выберите способ оплаты</b>\n\n"
        f"🪙 Количество: <b>{amount} OAY</b>\n"
        f"🔸 Стоимость: <b>{rub:.2f} ₽</b> | <b>{uah:.2f} ₴</b> | <b>{usd:.4f} $</b>",
        parse_mode="HTML",
        reply_markup=payment_kb(amount)
    )
    await cb.answer()


@router.callback_query(F.data.startswith("confirm:"))
async def cb_confirm_purchase(cb: CallbackQuery):
    parts = cb.data.split(":")
    amount = float(parts[1])
    method = parts[2]
    price_rub = amount * config.OAY_RUB

    purchase_id = await db.add_purchase(cb.from_user.id, amount, price_rub, method)
    method_names = {"crypto": "Crypto", "bank": "Банковская карта", "intl": "Международные карты"}

    await cb.message.edit_text(
        f"✅ <b>Покупка успешно оформлена!</b>\n\n"
        f"🪙 Куплено: <b>{amount} OAY</b>\n"
        f"💰 Оплачено: <b>{price_rub:.2f} ₽</b>\n"
        f"💳 Способ: {method_names.get(method, method)}\n"
        f"🆔 ID покупки: <code>#{purchase_id}</code>\n\n"
        "Спасибо за покупку! 🎉",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )
    await cb.answer("✅ Покупка оформлена!")


@router.callback_query(F.data == "menu:refund")
async def cb_refund_menu(cb: CallbackQuery, state: FSMContext):
    balance = await db.get_oay_balance(cb.from_user.id)
    has = balance > 0
    text = (
        f"💸 <b>Возврат средств</b>\n\n"
        f"Ваш баланс: <b>{balance:.2f} OAY</b>\n\n"
    )
    if has:
        text += "✅ У вас есть доступные покупки для возврата.\nВыберите покупку для возврата:"
    else:
        text += "❌ Нет доступных покупок для возврата."
    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=refund_menu_kb(has))
    await cb.answer()


@router.callback_query(F.data == "refund:start")
async def cb_refund_start(cb: CallbackQuery, state: FSMContext):
    purchases = await db.get_purchases(cb.from_user.id)
    if not purchases:
        await cb.answer("❌ Нет доступных покупок.", show_alert=True)
        return
    await state.set_state(RefundStates.select_purchase)
    await cb.message.edit_text(
        "📋 <b>Выберите покупку для возврата:</b>",
        parse_mode="HTML",
        reply_markup=refund_purchase_select_kb(purchases)
    )
    await cb.answer()


@router.callback_query(F.data.startswith("refund:select:"), RefundStates.select_purchase)
async def cb_refund_select(cb: CallbackQuery, state: FSMContext):
    purchase_id = int(cb.data.split(":")[2])
    await state.update_data(purchase_id=purchase_id)
    await state.set_state(RefundStates.waiting_card)
    await cb.message.edit_text(
        "💳 <b>Введите реквизиты для возврата</b>\n\n"
        "Укажите номер карты или адрес крипто-кошелька, куда вернуть средства:",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )
    await cb.answer()


@router.message(RefundStates.waiting_card)
async def process_refund_card(msg: Message, state: FSMContext):
    data = await state.get_data()
    purchase_id = data.get("purchase_id")
    card = msg.text.strip()
    await state.clear()

    request_id = await db.create_refund(msg.from_user.id, purchase_id, card)
    info = await db.get_refund_info(request_id)

    admin_text = (
        f"🔔 <b>Заявка на возврат #{request_id}</b>\n\n"
        f"👤 Пользователь: <code>{msg.from_user.id}</code> (@{msg.from_user.username})\n"
        f"🆔 Покупка: #{purchase_id}\n"
        f"🪙 Количество OAY: <b>{info['amount_oay']}</b>\n"
        f"💰 Цена: <b>{info['price_rub']:.2f} ₽</b>\n"
        f"💳 Способ оплаты: {info['payment_method']}\n"
        f"🏦 Реквизиты: <code>{card}</code>"
    )
    from aiogram import Bot
    bot: Bot = msg.bot
    try:
        await bot.send_message(
            config.ADMIN_ID,
            admin_text,
            parse_mode="HTML",
            reply_markup=admin_refund_kb(request_id)
        )
    except Exception:
        pass

    await msg.answer(
        f"✅ <b>Заявка #{request_id} отправлена на рассмотрение!</b>\n\n"
        "Модератор рассмотрит её и вернёт средства в течение нескольких дней.",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )


@router.callback_query(F.data.startswith("admin:refund_done:"))
async def cb_admin_refund_done(cb: CallbackQuery):
    if cb.from_user.id != config.ADMIN_ID:
        await cb.answer("⛔ Нет доступа.", show_alert=True)
        return
    request_id = int(cb.data.split(":")[2])
    row = await db.complete_refund(request_id)
    if row:
        try:
            await cb.bot.send_message(
                row[0],
                f"✅ <b>Ваш возврат по заявке #{request_id} выполнен!</b>\n"
                "Средства переведены на указанные реквизиты. OAY списана с баланса.",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await cb.message.edit_text(
            cb.message.text + f"\n\n✅ <b>Возврат завершён администратором.</b>",
            parse_mode="HTML"
        )
    await cb.answer("✅ Возврат выполнен!")


@router.callback_query(F.data.startswith("admin:refund_reject:"))
async def cb_admin_refund_reject(cb: CallbackQuery):
    if cb.from_user.id != config.ADMIN_ID:
        await cb.answer("⛔ Нет доступа.", show_alert=True)
        return
    request_id = int(cb.data.split(":")[2])
    async with __import__("aiosqlite").connect("data/shop.db") as dbc:
        row = await (await dbc.execute(
            "SELECT user_id FROM refund_requests WHERE request_id=?", (request_id,)
        )).fetchone()
        await dbc.execute("UPDATE refund_requests SET status='rejected' WHERE request_id=?", (request_id,))
        await dbc.commit()
    if row:
        try:
            await cb.bot.send_message(
                row[0],
                f"❌ <b>Заявка на возврат #{request_id} отклонена.</b>\n"
                "Свяжитесь с поддержкой для уточнения деталей.",
                parse_mode="HTML"
            )
        except Exception:
            pass
    await cb.message.edit_text(
        cb.message.text + "\n\n❌ <b>Возврат отклонён администратором.</b>",
        parse_mode="HTML"
    )
    await cb.answer("❌ Отклонено")


@router.callback_query(F.data == "menu:support")
async def cb_support(cb: CallbackQuery):
    await cb.message.edit_text(
        "🆘 <b>Поддержка</b>\n\n"
        "Чтобы связаться с поддержкой — нажмите кнопку ниже.\n\n"
        "⏳ Ответ поступит в течение <b>до 3 дней</b>.",
        parse_mode="HTML",
        reply_markup=support_kb()
    )
    await cb.answer()


@router.callback_query(F.data == "menu:review")
async def cb_review_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text(
        "⭐ <b>Отзывы</b>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=reviews_menu_kb()
    )
    await cb.answer()


@router.callback_query(F.data == "review:write")
async def cb_review_write(cb: CallbackQuery, state: FSMContext):
    await state.set_state(ReviewStates.writing)
    _review_drafts.pop(cb.from_user.id, None)
    await cb.message.edit_text(
        "✍️ <b>Написать отзыв</b>\n\n"
        "Напишите ваш отзыв (максимум 250 символов):",
        parse_mode="HTML",
        reply_markup=cancel_kb("menu:review")
    )
    await cb.answer()


@router.message(ReviewStates.writing)
async def process_review_write(msg: Message, state: FSMContext):
    text = msg.text.strip()
    if len(text) > 250:
        await msg.answer(
            f"❌ Слишком длинный отзыв ({len(text)} символов). Максимум 250.",
            reply_markup=cancel_kb("menu:review")
        )
        return
    _review_drafts[msg.from_user.id] = text
    await state.clear()
    await msg.answer(
        f"📝 <b>Ваш отзыв:</b>\n\n<i>{text}</i>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=review_action_kb()
    )


@router.callback_query(F.data == "review:edit")
async def cb_review_edit(cb: CallbackQuery, state: FSMContext):
    await state.set_state(ReviewStates.editing)
    draft = _review_drafts.get(cb.from_user.id, "")
    await cb.message.edit_text(
        f"✏️ <b>Редактировать отзыв</b>\n\n"
        f"Текущий текст:\n<i>{draft}</i>\n\n"
        "Напишите новый вариант (макс. 250 символов):",
        parse_mode="HTML",
        reply_markup=cancel_kb("menu:review")
    )
    await cb.answer()


@router.message(ReviewStates.editing)
async def process_review_edit(msg: Message, state: FSMContext):
    text = msg.text.strip()
    if len(text) > 250:
        await msg.answer(
            f"❌ Слишком длинный отзыв ({len(text)} символов). Максимум 250.",
            reply_markup=cancel_kb("menu:review")
        )
        return
    _review_drafts[msg.from_user.id] = text
    await state.clear()
    await msg.answer(
        f"📝 <b>Ваш отзыв (обновлён):</b>\n\n<i>{text}</i>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=review_action_kb()
    )


@router.callback_query(F.data == "review:submit")
async def cb_review_submit(cb: CallbackQuery):
    text = _review_drafts.pop(cb.from_user.id, None)
    if not text:
        await cb.answer("❌ Нет сохранённого отзыва.", show_alert=True)
        return
    username = f"@{cb.from_user.username}" if cb.from_user.username else str(cb.from_user.id)
    review_id = await db.add_review(cb.from_user.id, username, text)
    await cb.message.edit_text(
        f"✅ <b>Отзыв #{review_id} успешно опубликован!</b>\n\nСпасибо за обратную связь! 🙏",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )
    await cb.answer("✅ Отзыв опубликован!")


@router.callback_query(F.data.startswith("review:list:"))
async def cb_review_list(cb: CallbackQuery):
    page = int(cb.data.split(":")[2])
    reviews = db.get_all_reviews()
    per = config.ITEMS_PER_PAGE
    total_pages = max(1, math.ceil(len(reviews) / per))
    page = max(0, min(page, total_pages - 1))
    chunk = reviews[page * per:(page + 1) * per]

    if not chunk:
        text = "📭 <b>Отзывов пока нет.</b>"
    else:
        lines = [f"📢 <b>Отзывы</b> — страница {page + 1}/{total_pages}\n"]
        for i, r in enumerate(chunk, start=page * per + 1):
            lines.append(f"{i}. {r['text']}\n    👤 {r['username']}")
        text = "\n".join(lines)

    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=reviews_list_kb(page, total_pages))
    await cb.answer()


@router.callback_query(F.data == "review:mine")
async def cb_my_reviews(cb: CallbackQuery):
    reviews = db.get_user_reviews(cb.from_user.id)
    if not reviews:
        text = "📭 <b>У вас нет опубликованных отзывов.</b>"
    else:
        lines = ["📌 <b>Мои отзывы:</b>\n"]
        for i, r in enumerate(reviews, 1):
            lines.append(f"{i}. {r['text']}")
        text = "\n".join(lines)
    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=cancel_kb("menu:review"))
    await cb.answer()


@router.callback_query(F.data == "menu:purchases")
async def cb_purchases(cb: CallbackQuery):
    await _show_purchases_page(cb, 0)


@router.callback_query(F.data.startswith("purchases:page:"))
async def cb_purchases_page(cb: CallbackQuery):
    page = int(cb.data.split(":")[2])
    await _show_purchases_page(cb, page)


async def _show_purchases_page(cb: CallbackQuery, page: int):
    purchases = await db.get_purchases(cb.from_user.id)
    per = config.ITEMS_PER_PAGE
    total_pages = max(1, math.ceil(len(purchases) / per))
    page = max(0, min(page, total_pages - 1))
    chunk = purchases[page * per:(page + 1) * per]

    if not chunk:
        text = "📭 <b>Список покупок пуст.</b>"
    else:
        lines = [f"🛍 <b>Ваши покупки</b> — страница {page + 1}/{total_pages}\n"]
        for i, p in enumerate(chunk, start=page * per + 1):
            lines.append(
                f"{i}. <b>{p['amount_oay']} OAY</b> | {p['price_rub']:.2f} ₽ | #{p['purchase_id']}"
            )
        text = "\n".join(lines)

    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=purchases_list_kb(page, total_pages))
    await cb.answer()


@router.callback_query(F.data == "menu:reset_purchases")
async def cb_reset_purchases(cb: CallbackQuery):
    await db.reset_purchases(cb.from_user.id)
    await cb.message.edit_text(
        "🗑 <b>Список покупок сброшен.</b>\n\n"
        "Новые покупки будут отображаться в обычном режиме.",
        parse_mode="HTML",
        reply_markup=cancel_kb()
    )
    await cb.answer("✅ Список сброшен!")
